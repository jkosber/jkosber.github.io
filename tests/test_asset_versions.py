import tempfile
import unittest
from pathlib import Path

from hooks import asset_versions

SOURCE = """/* A note
   over two lines. */
:root {
  --a: 1px; /* why */
  --b: calc(1px + 2px);
}

@media (min-width: 40rem) {
  .x > .y { content: 'a  b'; }
  /* anti-slop-allow: a rule's reason */
}
"""
PUBLISHED = """:root {
--a: 1px;
--b: calc(1px + 2px);
}
@media (min-width: 40rem) {
.x > .y { content: 'a  b'; }
}
"""


class PublishedStylesheetTests(unittest.TestCase):
    def test_comments_and_indentation_stay_in_the_source(self):
        with tempfile.TemporaryDirectory() as folder:
            sheet = Path(folder) / "stylesheets" / "portfolio.css"
            sheet.parent.mkdir()
            sheet.write_text(SOURCE, encoding="utf-8")
            asset_versions.on_post_build(config={"site_dir": folder})
            self.assertEqual(sheet.read_text(encoding="utf-8"), PUBLISHED)


if __name__ == "__main__":
    unittest.main()
