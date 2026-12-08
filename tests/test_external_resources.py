import re
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
OVERRIDES = ROOT / "overrides"

# Fonts, scripts, styles and images load from the site itself, so a page makes no third-party
# request. Links to other sites (a, rel="canonical") load nothing and stay allowed.
ABSOLUTE = re.compile(r"^\s*(?:https?:)?//", re.IGNORECASE)
TAG = re.compile(r"<([a-zA-Z][\w-]*)\b([^>]*)>")
ATTRIBUTE = re.compile(r"""([\w-]+)\s*=\s*("[^"]*"|'[^']*'|[^\s>]+)""")
SOURCE_ATTRIBUTES = {
    "script": ("src",),
    "img": ("src", "srcset"),
    "source": ("src", "srcset"),
    "iframe": ("src",),
    "embed": ("src",),
    "video": ("src", "poster"),
    "audio": ("src",),
    "object": ("data",),
}
LOADING_RELS = {"stylesheet", "preload", "modulepreload", "prefetch", "preconnect", "dns-prefetch", "icon", "apple-touch-icon", "manifest"}
MARKDOWN_IMAGE = re.compile(r"!\[[^\]]*\]\(\s*<?((?:https?:)?//[^)\s>]*)")
CSS_URL = re.compile(r"""(?:url\(|@import\s+)\s*["']?((?:https?:)?//[^"')\s;]*)""", re.IGNORECASE)
SCRIPT_URL = re.compile(r"""["'\x60]((?:https?:)?//[^"'\x60\s]*)""")


def markup_requests(text):
    """Absolute URLs that markup would load: tag sources, loading links and Markdown images."""
    found = []
    for name, attributes in TAG.findall(text):
        values = {key.lower(): value.strip("\"'") for key, value in ATTRIBUTE.findall(attributes)}
        keys = SOURCE_ATTRIBUTES.get(name.lower(), ())
        if name.lower() == "link" and LOADING_RELS & set(values.get("rel", "").lower().split()):
            keys = ("href",)
        found += [values[key] for key in keys if key in values and ABSOLUTE.match(values[key])]
    return found + MARKDOWN_IMAGE.findall(text)


def css_requests(text):
    return CSS_URL.findall(re.sub(r"/\*.*?\*/", "", text, flags=re.DOTALL))


def script_requests(text):
    return SCRIPT_URL.findall(text)


def config_requests(config):
    return [entry for key in ("extra_css", "extra_javascript") for entry in config.get(key) or [] if ABSOLUTE.match(str(entry))]


class ExternalResourceTests(unittest.TestCase):
    def assertNoRequests(self, paths, scan):
        paths = sorted(paths)
        self.assertTrue(paths)
        for path in paths:
            with self.subTest(path=path.relative_to(ROOT).as_posix()):
                self.assertEqual(scan(path.read_text(encoding="utf-8")), [])

    def test_pages_and_templates_load_nothing_from_other_sites(self):
        pages = [*DOCS.rglob("*.md"), *DOCS.rglob("*.html"), *OVERRIDES.rglob("*.html")]
        self.assertNoRequests(pages, markup_requests)

    def test_stylesheets_load_nothing_from_other_sites(self):
        self.assertNoRequests(DOCS.rglob("*.css"), css_requests)

    def test_scripts_load_nothing_from_other_sites(self):
        self.assertNoRequests(DOCS.rglob("*.js"), script_requests)

    def test_config_adds_no_remote_css_or_javascript(self):
        config = yaml.safe_load((ROOT / "mkdocs.yml").read_text(encoding="utf-8"))
        self.assertEqual(config_requests(config), [])

    def test_remote_resources_are_reported(self):
        template = (
            '<link rel="canonical" href="https://example.com/page/"><a href="https://example.com/">site</a>\n'
            '<link rel="stylesheet" href="https://fonts.example.com/css">\n'
            '<script src="//cdn.example.com/x.js"></script>\n'
            '<img alt="" src="{{ \'assets/x.webp\' | url }}"><img alt="" src="https://example.com/y.webp">\n'
            "![Remote](https://example.com/z.png) ![Local](assets/z.png)\n"
        )
        self.assertEqual(
            markup_requests(template),
            ["https://fonts.example.com/css", "//cdn.example.com/x.js", "https://example.com/y.webp", "https://example.com/z.png"],
        )
        css = "@import url('https://fonts.example.com/a.css');\n@font-face { src: url('../assets/fonts/a.woff2'); }\n.x { background: url(https://example.com/b.png); }"
        self.assertEqual(css_requests(css), ["https://fonts.example.com/a.css", "https://example.com/b.png"])
        self.assertEqual(script_requests("// https://example.com in a comment\nfetch('https://api.example.com/v1');"), ["https://api.example.com/v1"])
        self.assertEqual(config_requests({"extra_css": ["https://cdn.example.com/a.css", "css/local.css"]}), ["https://cdn.example.com/a.css"])


if __name__ == "__main__":
    unittest.main()
