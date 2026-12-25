import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
from catalogue import find_problems, load  # noqa: E402


class CatalogueTest(unittest.TestCase):
    def setUp(self):
        self.notices = copy.deepcopy(load("notices"))
        self.revisions = copy.deepcopy(load("revisions"))

    def problems(self):
        return "\n".join(find_problems(self.notices, self.revisions))

    def revision(self, newer, older):
        return next(r for r in self.revisions if (r["newer"], r["older"]) == (newer, older))

    def test_real_catalogue_is_clean(self):
        self.assertEqual(self.problems(), "")

    def test_catches_a_wrong_date_in_a_chain(self):
        self.revision("cuet-pg-extension-2", "cuet-pg-extension-1")["changes"][0]["before"] = "19 Jan 2026"
        self.assertIn("says it was '19 Jan 2026'", self.problems())

    def test_catches_a_skipped_notice(self):
        self.revision("cuet-pg-extension-2", "cuet-pg-extension-1")["older"] = "cuet-pg-apply"
        self.assertIn("should replace cuet-pg-extension-1", self.problems())

    def test_catches_newer_and_older_swapped(self):
        revision = self.revision("cmat-extension", "cmat-apply")
        revision["newer"], revision["older"] = revision["older"], revision["newer"]
        self.assertIn("was not uploaded later", self.problems())

    def test_catches_an_unknown_notice(self):
        self.revisions[0]["older"] = "missing"
        self.assertIn("unknown notice missing", self.problems())

    def test_catches_an_unofficial_link(self):
        self.notices[0]["url"] = "https://nta.ac.in.example.com/a.pdf"
        self.assertIn("url must start with", self.problems())


if __name__ == "__main__":
    unittest.main()
