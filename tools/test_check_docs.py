"""Regression cases for unsafe Markdown links and repository escapes."""
import pathlib
import subprocess
import tempfile
import unittest
from tools.check_docs import audit

class DocumentationGuardTests(unittest.TestCase):
    def check(self, link, extra=None):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            (root / "README.md").write_text("[test](" + link + ")\n", encoding="utf-8")
            (root / "LICENSE").write_text("MIT\n", encoding="utf-8")
            if extra:
                (root / "extra.md").write_text(extra, encoding="utf-8")
            subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
            return audit(root)
    def test_known_local_path(self):
        self.assertFalse(self.check("LICENSE")["errors"])
    def test_https_external(self):
        self.assertFalse(self.check("https://example.org/a")["errors"])
    def test_mailto_external(self):
        self.assertFalse(self.check("mailto:security@example.org")["errors"])
    def test_javascript_scheme(self):
        self.assertTrue(self.check("javascript:alert(1")["errors"])
    def test_html_entity_encoded_scheme(self):
        self.assertTrue(self.check("java&#x73;cript:alert(1")["errors"])
    def test_data_and_file_schemes(self):
        for link in ("data:text/html,abc", "file:///etc/passwd", "vbscript:msgbox"):
            with self.subTest(link=link):
                self.assertTrue(self.check(link)["errors"])
    def test_scheme_relative_url(self):
        self.assertTrue(self.check("//example.org/path")["errors"])
    def test_escape_encoded_parent(self):
        self.assertTrue(self.check("../outside.md")["errors"])
        self.assertTrue(self.check("%2e%2e/outside.md")["errors"])
    def test_missing_local_file(self):
        self.assertTrue(self.check("MISSING.md")["errors"])


class ArchiveTests(unittest.TestCase):
    def test_relative_links_from_nested_documentation(self):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            subprocess.run(["git", "init", "-q", d], check=True)
            page = root / "docs/audits/README.md"
            page.parent.mkdir(parents=True)
            (root / "LICENSE").write_text("MIT\n")
            page.write_text("[License](../../LICENSE) [Record](record.json)\n")
            subprocess.run(["git", "add", "-A"], cwd=d, check=True)
            self.assertEqual(audit(root)["errors"], ["docs/audits/README.md: missing local target: docs/audits/record.json"])
            (page.parent / "record.json").write_text("{}\n")
            subprocess.run(["git", "add", "-A"], cwd=d, check=True)
            self.assertEqual(audit(root)["errors"], [])


if __name__ == "__main__":
    unittest.main()
