import math
import random
import unittest

import t4_amend1 as amend


def row(repo, cleanup, ratio, lines=200, gain=2.0, trend=0.0, before=40.0):
    return {"set": "v2c", "repo": repo, "cleanup": float(cleanup), "ln_r": math.log(ratio), "before": before, "gain": gain,
            "d_ln_lines": -0.1 * cleanup, "ln_lines": math.log(lines), "python": 0.0, "trend": trend,
            "rework": 0.0, "others": 0.0, "reverts": 0}


def sample(repos, effect, per_group=5, noise=0.05, seed=1):
    """Repositories with their own level (a fixed effect); cleanup files' ratio is `effect` times the control's."""
    rng = random.Random(seed)
    rows = []
    for index in range(repos):
        level = 0.5 + index * 0.1
        for _ in range(per_group):
            rows.append(row(f"o/r{index}", 1, level * effect * math.exp(rng.gauss(0, noise)), lines=rng.randint(100, 400)))
            rows.append(row(f"o/r{index}", 0, level * math.exp(rng.gauss(0, noise)), lines=rng.randint(100, 400)))
    return rows


class Within(unittest.TestCase):
    def test_recovers_the_effect_under_repository_levels(self):
        rows = sample(30, 0.8)
        self.assertAlmostEqual(math.exp(amend.within(rows, "ln_r", amend.COVARIATE)), 0.8, delta=0.02)

    def test_repository_levels_alone_give_no_effect(self):
        rows = [row("o/a", 1, 0.5), row("o/a", 0, 0.5), row("o/b", 1, 2.0), row("o/b", 0, 2.0), row("o/c", 1, 3.0)]
        self.assertAlmostEqual(amend.within(amend.both_groups(rows), "ln_r"), 0.0)

    def test_only_repositories_with_both_groups_count(self):
        rows = [row("o/a", 1, 1.0), row("o/a", 0, 1.0), row("o/b", 1, 1.0), row("o/c", 0, 1.0)]
        self.assertEqual(amend.counts(amend.both_groups(rows)), {"cleanup": 1, "control": 1, "repos": 1})

    def test_length_is_held_fixed(self):
        rows = []
        for index in range(20):
            for lines in (100, 200, 400, 800):
                rows.append(row(f"o/r{index}", lines >= 400, lines / 200, lines=lines))
        self.assertAlmostEqual(amend.within(rows, "ln_r", amend.COVARIATE), 0.0, places=6)
        self.assertGreater(amend.within(rows, "ln_r"), 0.5)

    def test_repository_means_count_each_repository_once(self):
        rows = [row("o/a", 1, 0.5), row("o/a", 0, 1.0)] + [row("o/b", 1, 1.0)] * 9 + [row("o/b", 0, 1.0)]
        self.assertAlmostEqual(amend.repo_mean_difference(rows), math.log(0.5) / 2)


class Verdicts(unittest.TestCase):
    def test_smaller_after_cleanup(self):
        judged = amend.judge(sample(30, 0.8), 300)
        self.assertEqual(judged["verdict_a"], "smaller after cleanup")
        self.assertEqual(judged["files"], {"cleanup": 150, "control": 150, "repos": 30})

    def test_no_difference(self):
        self.assertEqual(amend.judge(sample(30, 1.0), 300)["verdict_a"], "no difference")

    def test_below_the_gate_is_no_verdict(self):
        judged = amend.judge(sample(20, 0.8), 200)
        self.assertEqual(judged["files"]["cleanup"], 100)
        self.assertEqual(judged["verdict_a"], "no verdict")
        self.assertEqual(judged["verdict_b"], "no verdict")

    def test_b_is_a_reference_when_a_is_not_smaller(self):
        result = {"trend": {"status": "pass"}, "main": {"verdict_a": "not shown", "verdict_b": "explained by size"}}
        self.assertEqual(amend.final_verdicts(result), ("not shown", "reference only (explained by size)"))

    def test_trend_check(self):
        flat = sample(30, 0.8)
        self.assertEqual(amend.trend_check(flat, 200)["status"], "pass")
        for item in flat:
            item["trend"] = -0.3 * item["cleanup"]
        self.assertEqual(amend.trend_check(flat, 200)["status"], "fail")
        self.assertEqual(amend.trend_check(flat[:40], 200)["status"], "not readable")

    def test_a_failed_trend_twice_is_no_verdict(self):
        result = {"trend": {"status": "fail"}, "matched_trend": {"status": "fail"}, "main": {}, "matched": {"verdict_a": "smaller after cleanup", "verdict_b": "not shown"}}
        self.assertEqual(amend.final_verdicts(result), ("no verdict", "no verdict"))

    def test_matched_keeps_repositories_with_like_before_sizes(self):
        rows = [row("o/a", 1, 1.0, before=40), row("o/a", 0, 1.0, before=70), row("o/b", 1, 1.0, before=40), row("o/b", 0, 1.0, before=90)]
        self.assertEqual({r["repo"] for r in amend.matched(rows)}, {"o/a"})


if __name__ == "__main__":
    unittest.main()
