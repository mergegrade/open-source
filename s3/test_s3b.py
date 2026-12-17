"""Tests of s3b_analyze.py on made-up rows. Run: python3 -m unittest test_s3b"""
import unittest

import s3b_analyze as s3b
from test_s3 import pr, sample


def with_parts(rows):
    return [dict(row, gate_new=row["gate"], gate_changed="1") for row in rows]


class Gate(unittest.TestCase):
    def test_a_gate_that_separates_at_equal_size_is_confirmed(self):
        result = s3b.analyse(with_parts(sample(12, {"gate": 1}, {"gate": 0})), [])
        self.assertEqual((result["primary"]["decided"], result["verdict"]), (48, "confirmed"))
        self.assertIn("mock-up", result["action"])

    def test_a_gate_that_only_follows_size_is_not_confirmed_beyond_it(self):
        rows = sample(12, {"gate": 1, "lines": 10}, {"gate": 0, "lines": 900})
        self.assertEqual(s3b.analyse(with_parts(rows), [])["verdict"], "holds, size control not readable")
        mixed = rows + [dict(row, repo="x" + row["repo"]) for row in sample(12, {"gate": 0}, {"gate": 1})]
        self.assertIn(s3b.analyse(with_parts(mixed), [])["verdict"], ("not confirmed", "holds, not beyond size"))

    def test_an_even_split_is_not_confirmed_and_stops_the_line(self):
        rows = sample(12, {"gate": 1}, {"gate": 0}) + [dict(row, repo="x" + row["repo"]) for row in sample(12, {"gate": 0}, {"gate": 1})]
        result = s3b.analyse(with_parts(rows), [])
        self.assertEqual(result["verdict"], "not confirmed")
        self.assertIn("stops", result["action"])

    def test_few_pairs_give_no_verdict(self):
        self.assertEqual(s3b.analyse(with_parts(sample(5, {"gate": 1}, {"gate": 0})), [])["verdict"], "no verdict")

    def test_parts_and_pool(self):
        new = with_parts(sample(12, {"gate": 1, "lines": 300}, {"gate": 0, "lines": 100}))
        old = [dict(row, repo="old" + row["repo"]) for row in sample(10, {"gate": 1}, {"gate": 0})] + sample(3, {"gate": 0}, {"gate": 1}, role="dev")
        result = s3b.analyse(new, old)
        parts = result["gate_in_parts"]
        self.assertEqual(parts["pairs where changed lines favour the closed PR"]["pairs"], 48)
        self.assertEqual(parts["pooled with S3's test repositories (a summary, not a test)"]["repos"], 22)
        self.assertEqual([m["signal"] for m in result["beside"]], [*s3b.BESIDE, *s3b.PARTS])
        halves = {m["signal"]: m for m in result["beside"]}
        self.assertEqual((halves["gate_new"]["agree"], halves["gate_changed"]["ties"]), (48, 48))
        self.assertIn(f"**{result['verdict']}**", s3b.report(result))
        self.assertNotIn("gate_new", s3b.s3.SIGNALS)


if __name__ == "__main__":
    unittest.main()
