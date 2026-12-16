import unittest
from collections import Counter

import s2_analyze as analyze
import s2_measure as measure
import s2_schedule as schedule

REPOS = ("one", "two", "hub")
TASKS = [{"task": f"{repo[0].upper()}{i:02d}", "repo": repo} for repo in REPOS for i in range(1, 11)]
REPO_OF = {task["task"]: task["repo"] for task in TASKS}


def run(task, arm, status="ok", cost="1.0", tests_ok="1", typecheck_ok="1", added="", deleted=""):
    return {"task": task, "arm": arm, "status": status, "cost_usd": cost, "tests_ok": tests_ok, "typecheck_ok": typecheck_ok,
            "cleanup_added": added, "cleanup_deleted": deleted, "cleanup_cost_usd": "", "added_lines": "10", "deleted_lines": "2", "turns": "9"}


def keyed(rows):
    return {(row["task"], row["arm"]): row for row in rows}


class Schedule(unittest.TestCase):
    def setUp(self):
        self.rows = schedule.schedule_rows(TASKS)

    def test_the_day_block_comes_first_with_two_tasks_a_repository_in_both_old_arms(self):
        day = [row for row in self.rows if row["block"] == "day"]
        self.assertEqual(self.rows[:len(day)], day)
        self.assertEqual(Counter(REPO_OF[row["task"]] for row in day), {repo: 4 for repo in REPOS})
        self.assertEqual(Counter(row["arm"] for row in day), {"N2": 6, "C2": 6})

    def test_the_main_block_runs_every_task_in_both_new_arms_side_by_side(self):
        main = [row for row in self.rows if row["block"] == "main"]
        self.assertEqual(Counter((row["task"], row["arm"]) for row in main), {(task["task"], arm): 1 for task in TASKS for arm in ("G", "GT")})
        self.assertTrue(all(main[i]["task"] == main[i + 1]["task"] for i in range(0, len(main), 2)))
        self.assertEqual([REPO_OF[row["task"]] for row in main], [repo for repo in REPOS for _ in range(20)])

    def test_the_order_is_fixed_by_the_seed(self):
        self.assertEqual(self.rows, schedule.schedule_rows(TASKS))
        self.assertNotEqual(self.rows, schedule.schedule_rows(TASKS, seed=1))
        self.assertEqual([row["seq"] for row in self.rows], list(range(1, 73)))


class Draw(unittest.TestCase):
    def setUp(self):
        self.runs = [run(task["task"], arm) for task in TASKS for arm in ("N", "C", "G", "GT")]

    def test_each_side_stands_first_in_half_of_a_comparison_and_of_a_repository(self):
        items = measure.pair_order(self.runs, lambda task, arm: True, REPO_OF)
        self.assertEqual(len(items), 120)
        for name, (x, y) in measure.COMPARISONS.items():
            mine = [item for item in items if item["comparison"] == name]
            self.assertEqual(Counter(item["first"] for item in mine), {x: 15, y: 15})
            for repo in REPOS:
                self.assertEqual(Counter(item["first"] for item in mine if REPO_OF[item["task"]] == repo), {x: 5, y: 5})

    def test_a_pair_needs_both_runs_and_both_changes(self):
        runs = [row for row in self.runs if (row["task"], row["arm"]) != ("O01", "G")]
        runs.append(run("O01", "G", status="cleanup_invalid"))
        items = measure.pair_order(runs, lambda task, arm: (task, arm) != ("O02", "GT"), REPO_OF)
        pairs = {(item["task"], item["comparison"]) for item in items}
        self.assertNotIn(("O01", "C-G"), pairs)
        self.assertNotIn(("O01", "G-N"), pairs)
        self.assertIn(("O01", "C-GT"), pairs)
        self.assertNotIn(("O02", "GT-N"), pairs)
        self.assertEqual(len(items), 116)
        first = Counter(item["first"] for item in items if item["comparison"] == "C-G")
        self.assertLessEqual(abs(first["C"] - first["G"]), 1)

    def test_each_arm_is_read_from_the_file_and_folder_its_runs_are_in(self):
        files = {"s1-runs.csv": [run("O01", arm) for arm in ("N", "C", "E")], "s2-runs.csv": [run("O01", arm) for arm in ("G", "GT", "N2", "C2")]}
        rows = measure.arm_runs(lambda path: files[path.name])
        self.assertEqual(sorted(row["arm"] for row in rows), ["C", "G", "GT", "N"])
        self.assertEqual(measure.patch_path("/d", "O01", "C").parts[-3:], ("s1-runs", "O01-C", "task.patch"))
        self.assertEqual(measure.patch_path("/d", "O01", "GT").parts[-3:], ("s2-runs", "O01-GT", "task.patch"))


def pairs(outcomes, outside=None):
    """Rows for the tasks in order; `outcomes` and `outside` are strings of one letter per task: x, y, s(ame), -(split)."""
    name = {"x": "C", "y": "G", "s": "same", "-": "split"}
    outside = outside or outcomes
    return [{"task": task["task"], "repo": task["repo"], "outcome": name[o], "outside": name[w]} for task, o, w in zip(TASKS, outcomes, outside)]


RATES = {"tasks": 30, "C": 1.0, "G": 1.0}


class Reading(unittest.TestCase):
    def verdict(self, outcomes, outside=None, rates=RATES):
        return analyze.reading_verdict(pairs(outcomes, outside), "C", "G", rates)

    def test_a_clear_majority_in_every_repository_and_for_the_outside_labeller_wins(self):
        self.assertEqual(self.verdict("xxxxxxxxyy" * 3), "C better")
        self.assertEqual(self.verdict("yyyyyyyyxx" * 3), "G better")

    def test_a_win_with_lower_validity_is_marked(self):
        self.assertEqual(self.verdict("xxxxxxxxyy" * 3, rates={"tasks": 30, "C": 0.9, "G": 1.0}), "C better at a cost")
        self.assertEqual(self.verdict("yyyyyyyyxx" * 3, rates={"tasks": 30, "C": 1.0, "G": 0.9}), "G better at a cost")

    def test_an_even_split_or_one_repository_against_is_not_shown(self):
        self.assertEqual(self.verdict("xxxxxyyyyy" * 3), "not shown")
        self.assertEqual(self.verdict("xxxxxxxxxx" + "xxxxxxxxxx" + "yyyyyyyyyy"), "not shown")

    def test_the_outside_labeller_has_to_agree(self):
        self.assertEqual(self.verdict("xxxxxxxxyy" * 3, "yyyyyyxxxx" * 3), "not shown")
        self.assertEqual(self.verdict("xxxxxxxxyy" * 3, "xsssssssss" * 3), "not shown")

    def test_too_few_pairs_or_too_few_decided_give_no_verdict(self):
        self.assertEqual(analyze.reading_verdict(pairs("x" * 19), "C", "G", RATES), "none (too few pairs read)")
        self.assertEqual(self.verdict("xxxxxx----" * 3), "none (too few decided pairs)")
        self.assertEqual(self.verdict("xxxxxsssss" * 3), "no practical difference")

    def test_pair_rows_take_the_majority_of_two_or_more_readings(self):
        items = [{"item": "1", "task": "O01", "comparison": "C-G"}, {"item": "2", "task": "O02", "comparison": "C-G"}, {"item": "3", "task": "O03", "comparison": "C-GT"},
                 {"item": "4", "task": "O04", "comparison": "C-G"}]
        read = {"claude": {"1": "C", "2": "C", "3": "C", "4": "G"}, "aside": {"1": "C", "2": "G", "3": "C"}, "codex": {"1": "G", "2": "same", "3": "GT"}}
        rows = analyze.pair_rows(items, read, "C-G", REPO_OF)
        self.assertEqual([(row["task"], row["outcome"], row["outside"]) for row in rows], [("O01", "C", "G"), ("O02", "split", "same")])


class DayCheck(unittest.TestCase):
    def rows(self, now_cost="1.0", bad=0):
        tasks = ["O01", "O02", "T01", "T02", "H01", "H02"]
        old = [run(task, arm, cost="1.0", added="100", deleted="50") for task in tasks for arm in ("N", "C")]
        new = [run(task, arm, cost=now_cost, tests_ok="0" if i < bad else "1", added="80", deleted="40") for i, (task, arm) in
               enumerate((task, arm) for task in tasks for arm in ("N2", "C2"))]
        return keyed(old + new + [run("O03", "G")])

    def test_the_same_cost_and_validity_pass(self):
        check = analyze.day_check(self.rows())
        self.assertEqual((check["verdict"], len(check["rows"]), check["priced_pairs"], check["validity_differs"]), ("ok", 12, 12, 0))
        self.assertAlmostEqual(check["cost_ratio"], 1.0)
        self.assertEqual((check["rows"][0]["cleanup_lines_then"], check["rows"][0]["cleanup_lines_now"]), (150.0, 120.0))

    def test_a_cost_outside_the_band_or_two_rows_of_other_validity_flag_the_day(self):
        self.assertEqual(analyze.day_check(self.rows("1.3"))["verdict"], "flagged")
        self.assertEqual(analyze.day_check(self.rows("0.79"))["verdict"], "flagged")
        self.assertEqual(analyze.day_check(self.rows("1.2"))["verdict"], "ok")
        self.assertEqual(analyze.day_check(self.rows(bad=1))["verdict"], "ok")
        self.assertEqual(analyze.day_check(self.rows(bad=2))["verdict"], "flagged")

    def test_without_rows_there_is_no_check(self):
        self.assertEqual(analyze.day_check(keyed([run("O01", "N"), run("O01", "G")]))["verdict"], "not run")


class Size(unittest.TestCase):
    def test_gt_matches_when_its_median_is_half_of_c_or_more(self):
        runs = keyed([run(t, "C", added="300", deleted="100") for t in ("O01", "O02", "O03")] + [run("O01", "GT", added="150", deleted="50"),
                     run("O02", "GT", added="200", deleted="100"), run("O03", "GT", status="cleanup_invalid", added="900", deleted="0")])
        self.assertEqual(analyze.size_match(runs, ["O01", "O02", "O03"]), {"tasks": 2, "median_arm": 250.0, "median_against": 400.0, "matched": True})
        runs[("O02", "GT")] = run("O02", "GT", added="50", deleted="50")
        self.assertFalse(analyze.size_match(runs, ["O01", "O02", "O03"])["matched"])
        self.assertIsNone(analyze.size_match({}, ["O01"])["matched"])

    def test_pairs_are_split_in_thirds_by_how_much_more_x_cleaned(self):
        tasks = [task["task"] for task in TASKS[:9]]
        runs = keyed([run(task, "C", added=str(100 * (i + 1)), deleted="0") for i, task in enumerate(tasks)] + [run(task, "G", added="50", deleted="0") for task in tasks])
        rows = [{"task": task, "repo": "one", "outcome": "G" if i < 3 else "C", "outside": "C"} for i, task in enumerate(tasks)]
        thirds = analyze.size_thirds(rows + [{"task": "T01", "repo": "two", "outcome": "C", "outside": "C"}], runs, "C", "G")
        self.assertEqual([(t["pairs"], t["x_wins"], t["y_wins"]) for t in thirds], [(3, 0, 3), (3, 3, 0), (3, 3, 0)])
        self.assertEqual((thirds[0]["more_low"], thirds[2]["more_high"]), (50.0, 850.0))
        self.assertEqual([t["pairs"] for t in analyze.size_thirds([], runs, "C", "G")], [0, 0, 0])


class Beside(unittest.TestCase):
    def test_kept_summary_counts_cleanups_that_kept_every_export(self):
        base = {"set": "s2", "arm": "G", "status": "ok", "exports_base": "6", "exports_same": "6", "exports_removed": "0", "exports_changed": "0",
                "exports_unverified": "0", "not_compared": "0"}
        rows = [base, {**base, "exports_same": "4", "exports_removed": "1", "exports_changed": "1"}, {**base, "exports_same": "5", "exports_unverified": "1", "not_compared": "2"},
                {**base, "exports_base": "0", "exports_same": "0"}, {**base, "status": "error"}, {**base, "arm": "GT"}, {**base, "set": "s1"}]
        self.assertEqual(analyze.kept_summary(rows, "s2", "G"), {"cleanups": 5, "compared": 4, "with_exports": 3, "all_kept": 1, "lost_some": 1, "exports_base": 18,
                         "exports_same": 15, "exports_removed": 1, "exports_changed": 1, "exports_unverified": 1, "with_files_not_compared": 1})

    def test_runs_come_from_the_file_of_their_arm(self):
        files = {"s1-runs.csv": [run("O01", arm) for arm in ("N", "C", "E")], "s2-runs.csv": [run("O01", arm) for arm in ("G", "GT", "N2", "C2", "N")]}
        self.assertEqual(sorted(arm for _, arm in analyze.load_runs(lambda name: files[name])), ["C", "C2", "G", "GT", "N", "N2"])

    def test_medians_are_over_tasks_valid_in_all_four_arms(self):
        runs = keyed([run(task, arm, cost=str(i + 1)) for i, task in enumerate(("O01", "O02", "O03")) for arm in ("N", "C", "G", "GT")])
        runs[("O03", "GT")] = run("O03", "GT", tests_ok="0")
        m = analyze.medians(runs, ["O01", "O02", "O03"])
        self.assertEqual((m["tasks"], m["cost_usd_G"], m["changed_lines_N"], m["turns_GT"]), (2, 1.5, 12.0, 9.0))

    def test_validity_is_over_tasks_where_both_ran(self):
        runs = keyed([run("O01", "C"), run("O01", "G", tests_ok="0"), run("O02", "C"), run("O02", "G"), run("O03", "C"), run("O03", "G", status="cleanup_empty")])
        self.assertEqual(analyze.validity(runs, "C", "G", ["O01", "O02", "O03"]), {"tasks": 2, "C": 1.0, "G": 0.5})


if __name__ == "__main__":
    unittest.main()
