"""Tests for the R4a citation rules."""
import unittest

from r4a_analyze import match, share


class MatchTest(unittest.TestCase):
    def test_strict_classes(self):
        self.assertEqual(match("Please see CONTRIBUTING.md for naming.")[0], "file_name")
        self.assertEqual(match("This goes against our style guide.")[0], "named_guide")
        self.assertEqual(match("Per the coding conventions, use early returns.")[0], "named_guide")
        self.assertEqual(match("See https://example.org/docs/contributing/#tests")[0], "link")
        self.assertEqual(match("AGENTS.md says not to add helpers here")[0], "file_name")

    def test_code_blocks_are_ignored(self):
        self.assertEqual(match("```suggestion\nopen('CONTRIBUTING.md')\n```\nnit")[0], "")

    def test_broad_and_external_are_not_strict(self):
        strict, external, broad, _ = match("We usually name these with a use prefix, PEP 8 aside.")
        self.assertEqual((strict, external, broad), ("", True, True))
        self.assertEqual(match("Can you rename this?")[:3], ("", False, False))

    def test_share(self):
        rows = [{"label": "M", "strict": "link"}, {"label": "M", "strict": ""}, {"label": "O", "strict": ""}]
        self.assertEqual(share(rows, "M", "strict"), (1, 2, 50.0))


if __name__ == "__main__":
    unittest.main()
