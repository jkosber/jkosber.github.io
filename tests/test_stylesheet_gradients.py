import re
import unittest
from pathlib import Path

CSS = Path(__file__).resolve().parent.parent / "docs" / "stylesheets" / "portfolio.css"
# Fills are flat; the one gradient is the shade at a scrolling table's right edge.
GRADIENT = re.compile(r"(?:repeating-)?(?:linear|radial|conic)-gradient\(")


def gradients_without_edge_shade(css):
    """Each gradient in css, comments aside, whose arguments don't use var(--edge-shade)."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.DOTALL)
    found = []
    for match in GRADIENT.finditer(css):
        depth, end = 0, match.end() - 1
        for end in range(match.end() - 1, len(css)):
            depth += {"(": 1, ")": -1}.get(css[end], 0)
            if depth == 0:
                break
        gradient = css[match.start(): end + 1]
        if "var(--edge-shade)" not in gradient:
            found.append(gradient)
    return found


class StylesheetGradientTests(unittest.TestCase):
    def test_the_edge_shade_is_the_only_gradient(self):
        css = CSS.read_text(encoding="utf-8")
        self.assertRegex(css, GRADIENT)
        self.assertEqual(gradients_without_edge_shade(css), [])

    def test_another_gradient_is_reported(self):
        css = (
            ".table-scroll { background: linear-gradient(to left, var(--edge-shade), transparent 1.5rem) right; }\n"
            "/* .old { background: linear-gradient(red, blue); } */\n"
            ".card { background: radial-gradient(circle, rgb(0 0 0 / .5), var(--surface)); }\n"
        )
        self.assertEqual(gradients_without_edge_shade(css), ["radial-gradient(circle, rgb(0 0 0 / .5), var(--surface))"])


if __name__ == "__main__":
    unittest.main()
