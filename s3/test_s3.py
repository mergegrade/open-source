"""Tests of s3_analyze.py on made-up rows. Run: python3 -m unittest test_s3"""
import unittest

import s3_analyze as s3


def pr(repo, merged, role="test", **values):
    row = {"repo": repo, "pr": str(id(values)), "role": role, "merged": str(merged), "status": "ok", "agent": "A", "head_rule": "before_feedback",
           "lines": "100", "files": "2", "tests": "0", "score": "80", "gate": "1", "min_delta": "0", "size_warning": "0", "unfinished": "0", "mixed": "0", "review_commits": "0"}
    row.update({key: str(value) for key, value in values.items()})
    return row


def sample(repos, merged, closed, role="test"):
    """`repos` repositories, each with two merged PRs carrying `merged` and two closed ones carrying `closed`."""
    rows = []
    for index in range(repos):
        rows += [pr(f"r{index}", 1, role, **merged), pr(f"r{index}", 1, role, **merged), pr(f"r{index}", 0, role, **closed), pr(f"r{index}", 0, role, **closed)]
    return rows


class Pairs(unittest.TestCase):
    def test_pairs_are_within_a_repository_and_skip_rows_not_graded(self):
        rows = sample(2, {}, {}) + [pr("r0", 0, status="timeout"), pr("lonely", 1)]
        pairs = s3.repo_pairs(rows)
        self.assertEqual({repo: len(found) for repo, found in pairs.items()}, {"r0": 4, "r1": 4})

    def test_outcome_follows_the_signal_direction(self):
        better, worse = pr("r", 1, score=90, lines=50), pr("r", 0, score=70, lines=500)
        self.assertEqual(s3.outcome((better, worse), "score"), 0)
        self.assertEqual(s3.outcome((better, worse), "lines"), 0)
        self.assertEqual(s3.outcome((worse, better), "score"), 1)
        self.assertEqual(s3.outcome((better, better), "score"), 2)

    def test_a_missing_value_leaves_the_pair_out(self):
        self.assertIsNone(s3.outcome((pr("r", 1, min_delta=""), pr("r", 0)), "min_delta"))
        measured = s3.measure(s3.repo_pairs(sample(3, {"min_delta": ""}, {})), "min_delta")
        self.assertEqual(measured["pairs"], 0)
        self.assertEqual(measured["verdict"], "no verdict")

    def test_size_matched_is_within_a_factor_of_two(self):
        self.assertTrue(s3.size_matched((pr("r", 1, lines=100), pr("r", 0, lines=200))))
        self.assertFalse(s3.size_matched((pr("r", 1, lines=100), pr("r", 0, lines=201))))
        self.assertTrue(s3.size_matched((pr("r", 1, lines=0), pr("r", 0, lines=2))))

    def test_share_and_auc(self):
        self.assertEqual(s3.share((3, 1, 4)), 0.75)
        self.assertEqual(s3.auc((3, 1, 4)), 0.625)
        self.assertIsNone(s3.share((0, 0, 5)))


class Verdicts(unittest.TestCase):
    def test_a_score_that_separates_at_equal_size_is_beyond_size(self):
        measured = s3.measure(s3.repo_pairs(sample(30, {"score": 90}, {"score": 70})), "score")
        self.assertEqual((measured["decided"], measured["share"]), (120, 1.0))
        self.assertEqual(measured["verdict"], "separates beyond size")

    def test_a_score_that_only_follows_size_is_not_beyond_size(self):
        measured = s3.measure(s3.repo_pairs(sample(30, {"score": 90, "lines": 50}, {"score": 70, "lines": 900})), "score")
        self.assertEqual(measured["verdict"], "separates, not beyond size")
        self.assertEqual(s3.measure(s3.repo_pairs(sample(30, {"lines": 50}, {"lines": 900})), "lines")["verdict"], "separates")

    def test_too_few_decided_pairs_give_no_verdict(self):
        self.assertEqual(s3.measure(s3.repo_pairs(sample(20, {"score": 90}, {"score": 70})), "score")["verdict"], "no verdict")
        self.assertEqual(s3.measure(s3.repo_pairs(sample(9, {"gate": 1}, {"gate": 0})), "gate")["verdict"], "no verdict")

    def test_an_even_split_is_not_shown(self):
        rows = sample(15, {"score": 90}, {"score": 70}) + [dict(row, repo="x" + row["repo"]) for row in sample(15, {"score": 70}, {"score": 90})]
        measured = s3.measure(s3.repo_pairs(rows), "score")
        self.assertEqual(measured["share"], 0.5)
        self.assertEqual(measured["verdict"], "not shown")

    def test_a_flag_needs_to_hold_among_size_matched_pairs(self):
        matched = s3.measure(s3.repo_pairs(sample(12, {"unfinished": 0}, {"unfinished": 2})), "unfinished")
        self.assertEqual(matched["verdict"], "separates beyond size")
        unmatched = s3.measure(s3.repo_pairs(sample(12, {"unfinished": 0, "lines": 10}, {"unfinished": 2, "lines": 900})), "unfinished")
        self.assertEqual(unmatched["verdict"], "separates, size control not readable")

    def test_the_interval_resamples_repositories_and_is_repeatable(self):
        pairs = s3.repo_pairs(sample(10, {"score": 90}, {"score": 70}) + [dict(row, repo="x" + row["repo"]) for row in sample(5, {"score": 70}, {"score": 90})])
        first, second = s3.measure(pairs, "score"), s3.measure(pairs, "score")
        self.assertEqual(first["share_interval"], second["share_interval"])
        low, high = first["share_interval"]
        self.assertTrue(0.3 < low < first["share"] < high <= 1.0)


class StageB(unittest.TestCase):
    def plant(self, found, false):
        return [{"case": str(i), "kind": "positive", "flagged": "1" if i < found else "0", "status": "ok"} for i in range(30)] + \
               [{"case": f"n{i}", "kind": "negative", "flagged": "1" if i < false else "0", "status": "ok"} for i in range(30)]

    def test_planted_bars(self):
        self.assertEqual(s3.planted(self.plant(24, 3))["verdict"], "pass")
        self.assertEqual(s3.planted(self.plant(23, 0))["verdict"], "fail")
        self.assertEqual(s3.planted(self.plant(30, 4))["verdict"], "fail")
        self.assertEqual(s3.planted(self.plant(30, 0)[:20])["verdict"], "no verdict")

    def test_reading_counts_an_item_only_when_both_readers_say_yes(self):
        items = [{"item": str(i), "rule": "U1" if i % 2 else "U2", "drawn": "1"} for i in range(30)] + [{"item": "m0", "rule": "M", "drawn": "1"}, {"item": "skip", "rule": "U1", "drawn": "0"}]
        answers = {"aside": {str(i): "yes" for i in range(30)}, "codex": {str(i): "yes" if i < 24 else "unsure" for i in range(30)}}
        read = s3.reading(items, answers)
        self.assertEqual((read["unfinished"]["read_by_both"], read["unfinished"]["both_yes"], read["unfinished"]["verdict"]), (30, 24, "pass"))
        self.assertEqual(read["mixed"]["verdict"], "no verdict")
        answers["codex"]["0"] = "no"
        self.assertEqual(s3.reading(items, answers)["unfinished"]["verdict"], "fail")

    def test_a_check_passes_b_only_with_every_part(self):
        read = {"unfinished": {"verdict": "pass"}, "mixed": {"verdict": "no verdict"}}
        self.assertEqual(s3.stage_b({"verdict": "pass"}, read), {"unfinished": "pass", "mixed": "no verdict"})
        self.assertEqual(s3.stage_b({"verdict": "fail"}, read)["unfinished"], "fail")


class Whole(unittest.TestCase):
    def test_analysis_reads_verdicts_from_test_repositories_only(self):
        rows = sample(30, {"score": 90, "unfinished": 0}, {"score": 70, "unfinished": 1}) + sample(30, {"score": 60}, {"score": 95}, role="dev")
        result = s3.analyse(rows, StageB().plant(30, 0), [], {})
        by = {m["signal"]: m["verdict"] for m in result["test"]}
        self.assertEqual(by["score"], "separates beyond size")
        self.assertEqual(by["lines"], "no verdict")
        self.assertIn("triage before review", result["actions"][0])
        self.assertIn("unfinished: not built", result["actions"][1])
        self.assertIn("| score |", s3.report(result))

    def test_size_only_gives_the_size_line(self):
        rows = sample(30, {"score": 90, "lines": 50}, {"score": 70, "lines": 900})
        self.assertIn("lead the first screen with size", s3.analyse(rows, [], [], {})["actions"][0])

    def test_nothing_separating_gives_the_redesign_line(self):
        half = lambda prefix, m, c: [dict(row, repo=prefix + row["repo"]) for row in sample(15, m, c)]
        up, down = {"score": 90, "lines": 50, "files": 1, "gate": 1, "min_delta": 2, "size_warning": 0}, {"score": 70, "lines": 900, "files": 9, "gate": 0, "min_delta": -2, "size_warning": 1}
        self.assertIn("redesign", s3.analyse(half("a", up, down) + half("b", down, up), [], [], {})["actions"][0])


if __name__ == "__main__":
    unittest.main()
