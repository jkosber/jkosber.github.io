import gzip
import re
import tempfile
import unittest
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from mkdocs.commands.build import build
from mkdocs.config import load_config

ROOT = Path(__file__).resolve().parent.parent
# Budgets in bytes as GitHub Pages sends them (gzip for text), a little above the heaviest page of
# December 2026. Raise one only for a page that is meant to weigh more.
CODE_BUDGET = 65_000
IMAGE_BUDGET = 60_000
REQUEST_BUDGET = 10

FONT_FACE = re.compile(r"@font-face\s*{([^}]*)}")
FONT_URL = re.compile(r"""url\(\s*["']?([^"')]+\.woff2)""")
TAG = re.compile(r"<(link|script|img)\b[^>]*>")


def attribute(tag, name):
    match = re.search(rf'\s{name}="([^"]*)"', tag)
    return match.group(1) if match else None


def sent(path):
    data = path.read_bytes()
    return len(data) if path.suffix in {".woff2", ".webp", ".png", ".jpg", ".avif"} else len(gzip.compress(data, 6))


def font_problems(sheet, preloaded):
    """A face with a unicode-range loads on demand and belongs in a fallback family; the others carry the page's
    text. Late, they move it, and with a unicode-range Chrome takes about 1.5 times as long to lay it out."""
    found = []
    for face in FONT_FACE.findall(sheet.read_text(encoding="utf-8")):
        path = (sheet.parent / FONT_URL.search(face).group(1)).resolve()
        if "unicode-range" in face and path in preloaded:
            found.append(f"{path.name} is preloaded and has a unicode-range")
        elif "unicode-range" not in face and path not in preloaded:
            found.append(f"{path.name} is not preloaded")
    return found


def over_budget(site, page):
    """What a built page loads beyond the budgets, and what would move its text or images after first paint."""
    site = site.resolve()
    html = page.read_text(encoding="utf-8")
    base = "/" + page.resolve().relative_to(site).as_posix()
    local = lambda url: site / urlsplit(urljoin(base, url)).path.lstrip("/")
    tags = [(match.group(1), match.group(0)) for match in TAG.finditer(html)]
    code = {local(attribute(tag, "href")) for name, tag in tags if name == "link" and attribute(tag, "rel") in {"preload", "stylesheet"}}
    found = [f"{base}: {problem}" for sheet in sorted(path for path in code if path.suffix == ".css") for problem in font_problems(sheet, code)]
    code |= {local(attribute(tag, "src")) for name, tag in tags if name == "script" and attribute(tag, "src")}
    images = [tag for name, tag in tags if name == "img"]
    eager = {local(attribute(tag, "src")) for tag in images if attribute(tag, "loading") != "lazy"}
    if (size := sent(page) + sum(map(sent, code))) > CODE_BUDGET:
        found.append(f"{base}: {size} bytes of page, CSS, JavaScript and fonts")
    if (count := 1 + len(code | eager)) > REQUEST_BUDGET:
        found.append(f"{base}: {count} requests before scrolling")
    for path in sorted({local(attribute(tag, "src")) for tag in images}):
        if (size := sent(path)) > IMAGE_BUDGET:
            found.append(f"{base}: {path.name} is {size} bytes")
    found += [f"{base}: no width and height on {tag}" for tag in images if not (attribute(tag, "width") and attribute(tag, "height"))]
    return found


class PageWeightTests(unittest.TestCase):
    def test_built_pages_stay_within_budget(self):
        with tempfile.TemporaryDirectory() as folder:
            build(load_config(str(ROOT / "mkdocs.yml"), site_dir=folder))
            site = Path(folder)
            pages = [page for page in sorted(site.rglob("*.html")) if 'http-equiv="refresh"' not in page.read_text(encoding="utf-8")]
            self.assertGreater(len(pages), 10)
            self.assertEqual([problem for page in pages for problem in over_budget(site, page)], [])

    def test_a_heavy_page_is_reported(self):
        with tempfile.TemporaryDirectory() as folder:
            site = Path(folder)
            (site / "big.webp").write_bytes(b"\0" * (IMAGE_BUDGET + 1))
            (site / "big.woff2").write_bytes(b"\0" * CODE_BUDGET)
            (site / "late.woff2").write_bytes(b"\0")
            (site / "a.css").write_text(
                "@font-face { font-family: Big; src: url('big.woff2'); unicode-range: U+0020-007E; }\n"
                "@font-face { font-family: Late; src: url(late.woff2); }\n"
                "@font-face { font-family: Rest; src: url(rest.woff2); unicode-range: U+00A1-00FF; }\n", encoding="utf-8")
            icons = "".join(f'<img src="{number}.webp" width="1" height="1">' for number in range(REQUEST_BUDGET))
            for number in range(REQUEST_BUDGET):
                (site / f"{number}.webp").write_bytes(b"\0")
            page = site / "index.html"
            page.write_text(f'<link rel="stylesheet" href="a.css?v=1"><link rel="preload" href="big.woff2">{icons}<img src="big.webp" loading="lazy">', encoding="utf-8")
            self.assertEqual([re.sub(r"\d+ bytes of", "N bytes of", problem) for problem in over_budget(site, page)], [
                "/index.html: big.woff2 is preloaded and has a unicode-range",
                "/index.html: late.woff2 is not preloaded",
                "/index.html: N bytes of page, CSS, JavaScript and fonts",
                "/index.html: 13 requests before scrolling",
                f"/index.html: big.webp is {IMAGE_BUDGET + 1} bytes",
                '/index.html: no width and height on <img src="big.webp" loading="lazy">',
            ])


if __name__ == "__main__":
    unittest.main()
