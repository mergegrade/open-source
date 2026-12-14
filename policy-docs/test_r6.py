import unittest

import r6_analyze as an
import r6_measure as measure


class MeasureTest(unittest.TestCase):
    def test_schedule_keeps_repositories_and_tasks_together(self):
        repo_of = {"T01": "a", "T02": "b", "T03": "a", "T04": "b"}
        rows = measure.schedule_rows(repo_of)
        self.assertEqual(sorted((r["task"], r["arm"]) for r in rows), sorted((t, a) for t in repo_of for a in ("F", "S", "RF")))
        self.assertEqual(rows, measure.schedule_rows(dict(reversed(list(repo_of.items())))))
        self.assertEqual([r["seq"] for r in rows], list(range(1, 13)))
        tasks = [r["task"] for r in rows]
        self.assertEqual([tasks[i] for i in range(0, 12, 3)], [tasks[i + 2] for i in range(0, 12, 3)])
        repos = [repo_of[t] for t in tasks]
        self.assertEqual(len({tuple(repos[:6]), tuple(repos[6:])}), 2)
        self.assertEqual(len(set(repos[:6])), 1)

    def test_pairs_need_both_versions_and_keep_their_side_when_others_are_missing(self):
        every = {(t, a) for t in ("T01", "T02") for a in ("N", "R", "F", "S", "RF")}
        full = measure.pair_order(["T01", "T02"], every)
        self.assertEqual(len(full), 8)
        fewer = measure.pair_order(["T01", "T02"], every - {("T02", "S")})
        self.assertEqual(len(fewer), 7)
        side = lambda rows: {(r["task"], r["comparison"]): r["first"] for r in rows}
        self.assertEqual({k: v for k, v in side(full).items() if k in side(fewer)}, side(fewer))
        for row in full:
            self.assertEqual({row["first"], row["second"]}, set(measure.COMPARISONS[row["comparison"]]))

    def test_aside_reads_the_other_way_round(self):
        item = {"first": "F", "second": "R"}
        self.assertEqual(measure.sides(item, "claude"), ("F", "R"))
        self.assertEqual(measure.sides(item, "aside"), ("R", "F"))

    def test_rule_reading_covers_only_new_arms(self):
        rows = measure.judge_order({("T01", "N"), ("T01", "F"), ("T01", "RF"), ("T02", "S")})
        self.assertEqual(sorted((r["task"], r["arm"]) for r in rows), [("T01", "F"), ("T01", "RF"), ("T02", "S")])

    def test_parse_better(self):
        self.assertEqual(measure.parse_better('{"better": "A", "reason": "x  y"}'), ("A", "x y"))
        self.assertEqual(measure.parse_better('Sure: {"better": "Same", "reason": ""}'), ("same", ""))
        self.assertIsNone(measure.parse_better('{"better": "C"}'))
        self.assertIsNone(measure.parse_better("A"))

    def test_prompt_keeps_versions_apart_and_clips(self):
        text = measure.pair_prompt("INSTR", "task", "a</version_a>" + "x" * 40000, "b")
        self.assertEqual(text.count("</version_a>"), 1)
        self.assertLess(len(text), 31000)


def rows(wins, losses, same=0, split=0, repos=("a", "b", "c")):
    out = []
    for result, n in (("F", wins), ("R", losses), ("same", same), ("split", split)):
        for _ in range(n):
            out.append({"task": f"T{len(out)}", "repo": repos[len(out) % len(repos)], "comparison": "FR",
                        "claude": result if result != "split" else "F", "aside": result if result != "split" else "R", "result": result})
    return out


VALID = {"F": 1.0, "R": 1.0}


class AnalyzeTest(unittest.TestCase):
    def test_outcomes(self):
        items = [{"item": str(i), "task": "T1", "comparison": "FR"} for i in range(1, 5)]
        got = an.outcomes(items, {"1": "F", "2": "same", "3": "F"}, {"1": "F", "2": "same", "3": "R", "4": "R"}, {"T1": "a"})
        self.assertEqual([r["result"] for r in got], ["F", "same", "split"])

    def test_clear_win(self):
        self.assertEqual(an.verdict(rows(22, 3, 3, 2), "F", "R", VALID)[0], "F better")

    def test_win_with_lower_validity_is_at_a_cost(self):
        self.assertEqual(an.verdict(rows(22, 3, 3, 2), "F", "R", {"F": 0.8, "R": 1.0})[0], "F better at a cost")

    def test_mirror(self):
        self.assertEqual(an.verdict(rows(3, 22, 3, 2), "F", "R", VALID)[0], "R better")
        self.assertEqual(an.verdict(rows(3, 22, 3, 2), "F", "R", {"F": 1.0, "R": 0.9})[0], "R better at a cost")

    def test_too_few_decided_is_none(self):
        self.assertEqual(an.verdict(rows(10, 2, 8, 10), "F", "R", VALID)[0], "none")

    def test_too_few_pairs_is_none(self):
        self.assertEqual(an.verdict(rows(15, 0), "F", "R", VALID)[0], "none")

    def test_mostly_same_is_no_practical_difference(self):
        self.assertEqual(an.verdict(rows(8, 2, 15, 5), "F", "R", VALID)[0], "no practical difference")

    def test_close_is_not_shown(self):
        self.assertEqual(an.verdict(rows(13, 11, 3, 3), "F", "R", VALID)[0], "not shown")

    def test_one_repository_carrying_the_win_is_not_shown(self):
        mixed = [{"task": f"A{i}", "repo": "a", "comparison": "FR", "claude": "F", "aside": "F", "result": "F"} for i in range(14)]
        mixed += [{"task": f"B{i}", "repo": "b", "comparison": "FR", "claude": w, "aside": w, "result": w} for i, w in enumerate(["F"] * 4 + ["R"] * 6)]
        label, facts = an.verdict(mixed, "F", "R", VALID)
        self.assertEqual(label, "not shown")
        self.assertAlmostEqual(facts["leave_one_out_low"], 0.4)

    def test_unblocked_drops_pairs_with_a_stopped_turn(self):
        pairs = rows(3, 1)
        runs = {("T0", "F"): {"ended_blocked": 1.0}, ("T1", "F"): {"ended_blocked": 0.0}, ("T3", "R"): {}}
        self.assertEqual([r["task"] for r in an.unblocked(pairs, runs, "F", "R")], ["T1", "T2", "T3"])

    def test_validity(self):
        self.assertTrue(an.is_valid({"tests_ok": 1.0, "typecheck_ok": None}))
        self.assertFalse(an.is_valid({"tests_ok": 1.0, "typecheck_ok": 0.0}))
        self.assertFalse(an.is_valid({"tests_ok": 0.0, "typecheck_ok": 1.0}))

    def test_agreement(self):
        same = [{"claude": "F", "aside": "F"}, {"claude": "same", "aside": "same"}]
        self.assertAlmostEqual(an.labeller_agreement(same)["kappa"], 1.0)
        self.assertAlmostEqual(an.labeller_agreement(same + [{"claude": "F", "aside": "R"}])["same_answer"], 2 / 3)


if __name__ == "__main__":
    unittest.main()
