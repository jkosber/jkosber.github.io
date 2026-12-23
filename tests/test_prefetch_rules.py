import json
import re
import unittest
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent.parent / "overrides" / "main.html"


class PrefetchRuleTests(unittest.TestCase):
    def test_pages_prefetch_on_hover_and_leave_files_alone(self):
        """A browser ignores rules it cannot parse without failing the page, so parse them here."""
        rules = re.findall(r'<script type="speculationrules">(.*?)</script>', TEMPLATE.read_text(encoding="utf-8"), re.DOTALL)
        self.assertEqual([json.loads(rule) for rule in rules], [{
            "prefetch": [{
                "where": {"and": [{"href_matches": "/*"}, {"not": {"href_matches": "/assets/*"}}]},
                "eagerness": "moderate",
            }],
        }])


if __name__ == "__main__":
    unittest.main()
