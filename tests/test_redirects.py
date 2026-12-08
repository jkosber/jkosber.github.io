import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
CHECK_SITE = ROOT / ".claude" / "skills" / "verifying-portfolio-changes" / "check-site.js"
REFRESH = re.compile(r"""http-equiv\s*=\s*["']?refresh""", re.IGNORECASE)
REDIRECTS = re.compile(r"const REDIRECTS = \[(.*?)\n\s*\];", re.DOTALL)


def redirect_files(docs):
    """The old address of each docs/<old path>/index.html that forwards with a meta refresh."""
    return {
        "/" + path.parent.relative_to(docs).as_posix() + "/"
        for path in docs.rglob("index.html")
        if REFRESH.search(path.read_text(encoding="utf-8"))
    }


def listed_redirects(script):
    """The old addresses in check-site.js's REDIRECTS list, which the rendered checks follow."""
    match = REDIRECTS.search(script)
    return set(re.findall(r"\[\s*'([^']+)'", match.group(1))) if match else set()


def unmatched(files, listed):
    """(redirect files missing from REDIRECTS, REDIRECTS entries without a file)."""
    return sorted(files - listed), sorted(listed - files)


class RedirectTests(unittest.TestCase):
    def test_every_redirect_file_is_in_the_rendered_checks(self):
        files = redirect_files(DOCS)
        self.assertTrue(files)
        self.assertEqual(unmatched(files, listed_redirects(CHECK_SITE.read_text(encoding="utf-8"))), ([], []))

    def test_a_redirect_without_an_entry_is_reported(self):
        script = "  const REDIRECTS = [\n    ['/old-page/', '/new-page/', '#part'],\n    ['/gone/', '/', ''],\n  ];\n"
        self.assertEqual(listed_redirects(script), {"/old-page/", "/gone/"})
        self.assertEqual(unmatched({"/old-page/", "/renamed/"}, listed_redirects(script)), (["/renamed/"], ["/gone/"]))


if __name__ == "__main__":
    unittest.main()
