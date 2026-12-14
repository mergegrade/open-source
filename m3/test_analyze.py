import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unittest
import analyze as a


class Stats(unittest.TestCase):
    def test_t_quantile_known_values(self):
        self.assertAlmostEqual(a.t_quantile(0.975, 10), 2.228, places=3)
        self.assertAlmostEqual(a.t_quantile(0.95, 80), 1.664, places=3)

    def test_interval_symmetric(self):
        lo, hi = a.interval([1.0, 2.0, 3.0], 0.95)
        self.assertAlmostEqual((lo + hi) / 2, 2.0)

    def test_interval_needs_two(self):
        self.assertIsNone(a.interval([1.0], 0.9))

    def test_verdicts(self):
        self.assertEqual(a.verdict([0.1, -0.1, 0.05, -0.05] * 10, 1)[0], "equivalent")
        self.assertEqual(a.verdict([0.5, 0.6, 0.55, 0.45] * 10, 1)[0], "equivalent, small difference")
        self.assertEqual(a.verdict([3.0, 3.2, 2.8, 3.1] * 10, 1)[0], "different")
        self.assertEqual(a.verdict([-5.0, 5.0, -4.0, 4.0], 1)[0], "inconclusive")


class Join(unittest.TestCase):
    def setUp(self):
        pairs = [{"match_id": "x-01", "kind": "agent", "author": "claude[bot]"},
                 {"match_id": "x-01", "kind": "human", "author": "dev"}]
        forks = [{"match_id": "x-01", "repo": "o/x", "kind": "agent", "fork": "u/x", "fork_pr": "3"},
                 {"match_id": "x-01", "repo": "o/x", "kind": "human", "fork": "u/x", "fork_pr": "4"},
                 {"match_id": "x-02", "repo": "o/x", "kind": "agent", "fork": "u/x", "fork_pr": "5"}]
        results = [{"fork": "u/x", "fork_pr": "3", "status": "done", "score": "70", "delta": "1.5", "grade": "C"},
                   {"fork": "u/x", "fork_pr": "4", "status": "done", "score": "60", "delta": "", "grade": "D"},
                   {"fork": "u/x", "fork_pr": "5", "status": "skipped", "score": "", "delta": "", "grade": ""}]
        self.prs = a.build_prs(pairs, forks, results)

    def test_pairs_need_both_sides(self):
        self.assertEqual([x["d"] for x in a.paired(self.prs, "score")], [10.0])
        self.assertEqual(a.paired(self.prs, "delta"), [])

    def test_skip_repo(self):
        self.assertEqual(a.paired(self.prs, "score", skip_repo="o/x"), [])

    def test_bot_carried(self):
        self.assertEqual(a.paired(self.prs, "score")[0]["bot"], "claude[bot]")

    def test_left_out_listed(self):
        text, _ = a.report(self.prs + [dict(self.prs[0], match_id="x-03"), dict(self.prs[1], match_id="x-03", delta=0.5)])
        self.assertIn("x-02 agent: skipped", text)
        self.assertIn("x-01 human: no delta", text)


if __name__ == "__main__":
    unittest.main()
