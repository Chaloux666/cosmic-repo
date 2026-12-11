"""Check tracked documentation links without following untrusted URL schemes."""
import html
import pathlib
import re
import subprocess
import urllib.parse

ROOT = pathlib.Path(__file__).resolve().parents[1]
ALLOWED_EXTERNAL = frozenset(("https", "http", "mailto"))

def audit(root=ROOT):
    names = set(subprocess.check_output(
        ["git", "ls-files", "-z"], cwd=root
    ).decode("utf-8").split("\0")) - {""}
    errors = []
    checked_links = 0
    for name in sorted(names):
        path = root / name
        if path.is_symlink() or not path.is_file():
            errors.append(name + ": nonregular or missing")
            continue
        if path.suffix.lower() != ".md":
            continue
        try:
            contents = path.read_text(encoding="utf-8")
        except UnicodeError:
            errors.append(name + ": invalid UTF-8")
            continue
        for raw in re.findall(r"\]\(([^)\n]+)\)", contents):
            target = html.unescape(raw).strip()
            if re.search(r"[\x00-\x1f\x7f]", target):
                errors.append(name + ": control character in link")
                continue
            try:
                url = urllib.parse.urlsplit(target)
            except ValueError:
                errors.append(name + ": invalid URL")
                continue
            scheme = url.scheme.lower()
            if scheme and scheme not in ALLOWED_EXTERNAL:
                errors.append(name + ": unsafe scheme: " + scheme)
                continue
            if url.netloc and not scheme:
                errors.append(name + ": scheme-relative URL rejected")
                continue
            if scheme in ("http", "https") and not url.netloc:
                errors.append(name + ": missing external host")
                continue
            if scheme:
                continue
            if not url.path:
                continue
            checked_links += 1
            try:
                rel = (path.parent / urllib.parse.unquote(url.path)).resolve().relative_to(root.resolve()).as_posix()
            except ValueError:
                errors.append(name + ": link escapes repository")
                continue
            if rel not in names and not any(n.startswith(rel.rstrip("/") + "/") for n in names):
                errors.append(name + ": missing local target: " + rel)
    return {"tracked": len(names), "local_links": checked_links, "errors": errors}

def main():
    result = audit()
    print("tracked={tracked} local_links={local_links} errors={number}".format(
        number=len(result["errors"]), **result))
    for issue in result["errors"]:
        print(issue)
    return bool(result["errors"])

if __name__ == "__main__":
    raise SystemExit(main())
