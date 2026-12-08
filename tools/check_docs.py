"""Check local Markdown links and UTF-8 on the tracked documentary tree."""
import pathlib, re, subprocess, urllib.parse
ROOT=pathlib.Path(__file__).resolve().parents[1]
def main():
    names=set(subprocess.check_output(["git","ls-files","-z"],cwd=ROOT).decode().split("\0"))-{""}
    errors=[]; count=0
    for name in sorted(names):
        path=ROOT/name
        if path.is_symlink() or not path.is_file():errors.append(name+": nonregular");continue
        if path.suffix.lower()!=".md":continue
        for target in re.findall(r"\]\(([^)\n]+)\)",path.read_text(encoding="utf-8")):
            url=urllib.parse.urlsplit(target)
            if url.scheme or url.netloc or not url.path:continue
            count+=1
            try:rel=(path.parent/urllib.parse.unquote(url.path)).resolve().relative_to(ROOT).as_posix()
            except ValueError:errors.append(name+": outside repository");continue
            if rel not in names and not any(n.startswith(rel+"/") for n in names):errors.append(name+": missing "+rel)
    print(f"tracked={len(names)} local_links={count} errors={len(errors)}")
    for e in errors:print(e)
    return bool(errors)
if __name__=="__main__":raise SystemExit(main())
