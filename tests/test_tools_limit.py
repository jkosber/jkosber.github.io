import re
import unittest
from pathlib import Path

import yaml

DOCS = Path(__file__).resolve().parent.parent / "docs"
FRONTMATTER = re.compile(r"\A---\n(.*?)\n---\n", re.DOTALL)
# The homepage feature panel lists up to four tools. The template caps only the built_with
# fallback, so an explicit tools list longer than this would show whole.
MAX_TOOLS = 4


def over_limit(pages):
    """(page, count) for each (page, markdown) whose tools frontmatter names more than MAX_TOOLS."""
    found = []
    for page, markdown in pages:
        match = FRONTMATTER.match(markdown)
        meta = (yaml.safe_load(match.group(1)) or {}) if match else {}
        tools = meta.get("tools") or []
        if len(tools) > MAX_TOOLS:
            found.append((page, len(tools)))
    return found


class ToolsLimitTests(unittest.TestCase):
    def test_pages_list_at_most_four_tools(self):
        pages = [(path.relative_to(DOCS).as_posix(), path.read_text(encoding="utf-8")) for path in sorted(DOCS.rglob("*.md"))]
        self.assertTrue(pages)
        self.assertEqual(over_limit(pages), [])

    def test_a_fifth_tool_is_reported(self):
        page = "---\ntitle: A project\ntools: [One, Two, Three, Four, Five]\n---\n\nBody.\n"
        self.assertEqual(over_limit([("technical-labs/x.md", page)]), [("technical-labs/x.md", 5)])
        self.assertEqual(over_limit([("technical-labs/x.md", page.replace(", Five", ""))]), [])


if __name__ == "__main__":
    unittest.main()
