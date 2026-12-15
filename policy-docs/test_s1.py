import math
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest import mock

import s1_analyze as analyze
import s1_measure as measure
import s1_tasks as tasks


def changed(path, status="M", added=10, side=None):
    return {"path": path, "status": status, "added": added, "deleted": 0, "side": side or tasks.side_of(path)}


TREE = ["src/a.ts", "src/a.test.ts", "src/__tests__/b.spec.ts", "src/b.ts", "src/c.ts", "src/d.ts", "src/e.ts", "src/deep/f.ts", "lib/a.test.ts"]
SIZES = {"src/a.ts": 300, "src/b.ts": 80, "src/c.ts": 120, "src/d.ts": 49, "src/e.ts": 120, "src/new.ts": 0, "src/deep/f.ts": 500}


class Offer(unittest.TestCase):
    def test_targets_are_modified_source_files_by_added_lines(self):
        files = [changed("src/a.ts", added=5), changed("src/b.ts", added=50), changed("src/new.ts", "A", 90), changed("src/a.test.ts", added=40),
                 changed("src/c.ts", added=5), changed("src/e.ts", added=1)]
        self.assertEqual(tasks.targets_of(files), ["src/b.ts", "src/a.ts", "src/c.ts"])

    def test_tests_named_after_a_file_sit_beside_it_or_in_a_test_folder(self):
        self.assertEqual(tasks.tests_named_after("src/a.ts", TREE), ["src/a.test.ts"])
        self.assertEqual(tasks.tests_named_after("src/b.ts", TREE), ["src/__tests__/b.spec.ts"])
        self.assertEqual(tasks.tests_named_after("src/c.ts", TREE), [])

    def test_guard_tests_join_modified_and_named_tests(self):
        files = [changed("src/b.ts"), changed("lib/a.test.ts"), changed("src/x.test.ts", "A")]
        self.assertEqual(tasks.guard_tests(files, ["src/b.ts"], TREE), ["lib/a.test.ts", "src/__tests__/b.spec.ts"])

    def test_neighbours_are_untouched_files_of_the_folder_largest_first(self):
        self.assertEqual(tasks.neighbours_of("src/a.ts", {"src/a.ts", "src/b.ts"}, SIZES), ["src/c.ts", "src/e.ts"])

    def test_offer_gives_the_row_or_the_first_reason(self):
        files = [changed("src/a.ts", added=70), changed("src/a.test.ts", added=30)]
        sizes = {**SIZES, "src/g.ts": 60}
        row = tasks.offer({"files": files}, TREE, sizes)
        self.assertEqual((row["source_added"], row["targets"], row["target_lines"], row["guard_tests"], row["neighbours"], row["test_paths"]),
                         (70, "src/a.ts", "300", "src/a.test.ts", "src/c.ts src/e.ts src/b.ts src/g.ts", "src/a.test.ts"))
        self.assertEqual(tasks.offer({"files": files}, TREE, {k: v for k, v in SIZES.items() if k != "src/b.ts"}), "fewer than 3 neighbours")
        self.assertEqual(tasks.offer({"files": [changed("src/a.ts", added=59)]}, TREE, sizes), "source lines outside 60 to 200")
        self.assertEqual(tasks.offer({"files": [changed("src/b.ts", added=70)]}, TREE, sizes), "no existing file of 200 lines")
        self.assertEqual(tasks.offer({"files": [changed("src/a.ts", added=70), changed("src/z.test.ts", "A")]}, [p for p in TREE if p != "src/a.test.ts"], sizes),
                         "no test at the base")


def candidate(name, repo, main):
    return {"candidate": name, "repo": repo, "targets": f"{main} other.ts"}


class Pick(unittest.TestCase):
    def test_passed_candidates_in_order_two_per_main_file_thirty_in_all(self):
        rows = [candidate(f"a{i}", "one", "same.ts") for i in range(4)] + [candidate(f"b{i}", "one", f"f{i}.ts") for i in range(12)]
        rows += [candidate(f"c{i}", "two", f"g{i}.ts") for i in range(10)] + [candidate(f"d{i}", "three", f"h{i}.ts") for i in range(6)]
        rows += [candidate(f"e{i}", "four", f"k{i}.ts") for i in range(10)]
        checks = [{"candidate": row["candidate"], "status": "failed" if row["candidate"] in ("a0", "c3") else "passed"} for row in rows]
        picked = tasks.pick_tasks(rows, checks, ("one", "two", "three", "four"))
        self.assertEqual([row["candidate"] for row in picked[:4]], ["a1", "a2", "b0", "b1"])
        self.assertEqual(Counter(row["repo"] for row in picked), Counter({"one": 10, "two": 9, "three": 6, "four": 5}))
        self.assertEqual([picked[0]["task"], picked[-1]["task"]], ["U01", "U30"])

    def test_schedule_keeps_a_task_together_and_a_repository_together(self):
        chosen = [{"task": f"U{i:02d}", "repo": "one" if i <= 3 else "two"} for i in range(1, 7)]
        rows = tasks.schedule_rows(chosen)
        self.assertEqual(len(rows), 18)
        self.assertEqual({row["task"] for row in rows[:9]}, {"U01", "U02", "U03"})
        for start in range(0, 18, 3):
            self.assertEqual(len({row["task"] for row in rows[start:start + 3]}), 1)
            self.assertEqual({row["arm"] for row in rows[start:start + 3]}, {"N", "C", "E"})
        self.assertEqual(rows, tasks.schedule_rows(chosen))

    def test_the_committed_candidates_are_unique_and_in_the_window(self):
        rows = tasks.read_csv("s1-task-candidates.csv")
        self.assertEqual(len({row["commit"] for row in rows}), len(rows))
        self.assertTrue(all("2026-08-15" <= row["day"] <= "2026-12-13" and 60 <= int(row["source_added"]) <= 200 for row in rows))
        self.assertTrue(all(max(map(int, row["target_lines"].split())) >= 200 and len(row["neighbours"].split()) >= 3 and row["guard_tests"] for row in rows))


class Reading(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        patch = mock.patch.object(measure, "HERE", self.root)
        patch.start()
        self.addCleanup(patch.stop)

    def put(self, task, arm, text):
        folder = self.root / "s1-runs" / f"{task}-{arm}"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "task.patch").write_text(text)
        (folder / "task-prompt.txt").write_text("the task")

    def test_pairs_need_both_runs_and_both_changes(self):
        runs = [{"task": "U01", "arm": arm, "status": "ok"} for arm in "NCE"] + [{"task": "U02", "arm": "N", "status": "ok"},
                {"task": "U02", "arm": "C", "status": "cleanup_invalid"}, {"task": "U02", "arm": "E", "status": "timeout"}]
        rows = measure.pair_order(runs, lambda task, arm: (task, arm) != ("U01", "E"))
        self.assertEqual(sorted((row["task"], row["comparison"]) for row in rows), [("U01", "CN"), ("U02", "EN")])
        self.assertTrue(all({row["first"], row["second"]} == set(measure.COMPARISONS[row["comparison"]]) for row in rows))

    def test_aside_sees_the_other_order(self):
        item = {"first": "C", "second": "N"}
        self.assertEqual([measure.sides(item, who) for who in ("claude", "codex", "aside")], [("C", "N"), ("C", "N"), ("N", "C")])

    def test_an_answer_names_the_arm_and_the_call_is_logged(self):
        self.put("U01", "C", "diff with cleanup")
        self.put("U01", "N", "diff without")
        seen = {}

        def fake(prompt, _item):
            seen["c_first"] = prompt.index("diff with cleanup") < prompt.index("diff without")
            return '{"better": "A", "reason": "smaller functions"}', 0.02

        item = {"item": "1", "task": "U01", "comparison": "CN", "first": "C", "second": "N"}
        with mock.patch.dict(measure.CALLS, {"claude": fake, "aside": fake}):
            self.assertEqual(measure.read_item("claude", item, self.root, "Pick."), ("C", "A", "smaller functions", 0))
            self.assertTrue(seen["c_first"])
            self.assertEqual(measure.read_item("aside", item, self.root, "Pick.")[0], "N")
        logged = measure.h25.read_csv(self.root / "s1-pair-calls-claude.csv")
        self.assertEqual([(row["model"], row["status"], row["cost_usd"]) for row in logged], [("claude-sonnet-5-5", "ok", "0.02")])

    def test_identical_changes_are_same_without_a_call(self):
        self.put("U01", "E", "same")
        self.put("U01", "N", "same")
        item = {"item": "2", "task": "U01", "comparison": "EN", "first": "N", "second": "E"}
        with mock.patch.dict(measure.CALLS, {"codex": mock.Mock(side_effect=AssertionError("no call expected"))}):
            self.assertEqual(measure.read_item("codex", item, self.root, "Pick."), ("same", "identical", "identical diffs", 0))

    def test_long_changes_are_cut_and_flagged(self):
        self.put("U01", "C", "x" * (measure.MAX_DIFF + 5))
        self.put("U01", "N", "short")
        item = {"item": "3", "task": "U01", "comparison": "CN", "first": "C", "second": "N"}
        with mock.patch.dict(measure.CALLS, {"codex": lambda prompt, _item: ('{"better": "same", "reason": "r"}', 0.0)}):
            self.assertEqual(measure.read_item("codex", item, self.root, "Pick.")[3], 1)


def run(task, arm, cost="1.0", status="ok", tests="1", types="1"):
    return {"task": task, "arm": arm, "status": status, "tests_ok": tests, "typecheck_ok": types, "cost_usd": cost, "cleanup_cost_usd": "0.5" if arm != "N" else "",
            "added_lines": "10", "deleted_lines": "2", "turns": "20", "output_tokens": "100", "seconds": "60", "failed_test_runs": "1"}


def study(ratio, n=24, repos=3):
    repo_of = {f"U{i:02d}": f"r{i % repos}" for i in range(n)}
    runs = {}
    for task in repo_of:
        runs[(task, "N")] = run(task, "N", "1.0")
        runs[(task, "C")] = run(task, "C", str(ratio))
    return runs, repo_of


class Cost(unittest.TestCase):
    def test_a_clearly_lower_cost_is_cheaper(self):
        runs, repo_of = study(0.7)
        result = analyze.cost_result(runs, "C", repo_of)
        self.assertEqual((result["verdict"], result["pairs"]), ("next change cheaper", 24))
        self.assertAlmostEqual(result["ratio"], 0.7)

    def test_the_mirror_is_more_expensive_and_the_middle_is_not_shown(self):
        self.assertEqual(analyze.cost_result(*(lambda s: (s[0], "C", s[1]))(study(1.3)))["verdict"], "next change more expensive")
        self.assertEqual(analyze.cost_result(*(lambda s: (s[0], "C", s[1]))(study(0.9)))["verdict"], "not shown")

    def test_invalid_runs_leave_the_pairs_and_can_take_the_verdict(self):
        runs, repo_of = study(0.7)
        for task in list(repo_of)[:5]:
            runs[(task, "C")]["tests_ok"] = "0"
        result = analyze.cost_result(runs, "C", repo_of)
        self.assertEqual((result["pairs"], result["verdict"]), (19, "none (too few valid pairs)"))
        runs, repo_of = study(0.7, n=30)
        for task in list(repo_of)[:3]:
            runs[(task, "C")]["typecheck_ok"] = "0"
        result = analyze.cost_result(runs, "C", repo_of)
        self.assertEqual((result["pairs"], result["verdict"]), (27, "next change cheaper, validity lower"))
        self.assertAlmostEqual(result["validity"]["arm"], 0.9)

    def test_a_cleanup_that_stopped_the_task_is_not_in_the_validity_count(self):
        runs, repo_of = study(0.7)
        runs[("U00", "C")]["status"] = "cleanup_invalid"
        self.assertEqual(analyze.validity(runs, "C", list(repo_of)), {"tasks": 23, "arm": 1.0, "none": 1.0})

    def test_geometric_mean(self):
        self.assertAlmostEqual(analyze.geometric_mean([{"log_ratio": math.log(0.5)}, {"log_ratio": math.log(2)}]), 1.0)


def reading(outcomes, outside=None, repos=3):
    return [{"task": str(i), "repo": f"r{i % repos}", "outcome": outcome, "outside": (outside or outcomes)[i]} for i, outcome in enumerate(outcomes)]


RATES = {"arm": 1.0, "none": 1.0}


class ReadingVerdict(unittest.TestCase):
    def test_majority_of_three(self):
        self.assertEqual([analyze.majority(a) for a in (["C", "C", "N"], ["same", "same", "C"], ["C", "N", "same"], ["C", "N"], ["E", "E"])],
                         ["C", "same", "split", "split", "E"])

    def test_a_clear_majority_with_the_outside_labeller_is_better(self):
        self.assertEqual(analyze.reading_verdict(reading(["C"] * 18 + ["N"] * 4 + ["split"] * 2), "C", RATES), "C better")

    def test_the_outside_labeller_can_withhold_it(self):
        rows = reading(["C"] * 18 + ["N"] * 4, outside=["N"] * 12 + ["C"] * 10)
        self.assertEqual(analyze.reading_verdict(rows, "C", RATES), "not shown")

    def test_lower_validity_makes_it_at_a_cost(self):
        self.assertEqual(analyze.reading_verdict(reading(["C"] * 20 + ["N"] * 2), "C", {"arm": 0.9, "none": 1.0}), "C better at a cost")

    def test_mirror_same_and_minimums(self):
        self.assertEqual(analyze.reading_verdict(reading(["N"] * 18 + ["C"] * 4), "C", RATES), "N better")
        self.assertEqual(analyze.reading_verdict(reading(["same"] * 12 + ["C"] * 10), "C", RATES), "no practical difference")
        self.assertEqual(analyze.reading_verdict(reading(["C"] * 19), "C", RATES), "none (too few pairs read)")
        self.assertEqual(analyze.reading_verdict(reading(["C"] * 14 + ["split"] * 8), "C", RATES), "none (too few decided pairs)")
        self.assertEqual(analyze.reading_verdict(reading(["C", "N"] * 12), "C", RATES), "not shown")

    def test_pair_rows_need_two_labellers(self):
        items = [{"item": "1", "task": "U01", "comparison": "CN"}, {"item": "2", "task": "U02", "comparison": "CN"}, {"item": "3", "task": "U01", "comparison": "EN"}]
        read = {"claude": {"1": "C", "2": "C"}, "aside": {"1": "C"}, "codex": {"1": "N"}}
        self.assertEqual(analyze.pair_rows(items, read, "CN", {"U01": "r", "U02": "r"}), [{"task": "U01", "repo": "r", "outcome": "C", "outside": "N"}])


class Secondary(unittest.TestCase):
    def test_medians_count_the_cleanup_in_the_total(self):
        runs, repo_of = study(0.7)
        result = analyze.medians(runs, "C", list(repo_of))
        self.assertEqual((result["tasks"], result["changed_lines_arm"], result["total_cost_arm"], result["total_cost_none"]), (24, 12, 1.2, 1.0))

    def test_complexity_change_per_function(self):
        rows = [{"task": "U01", "arm": arm, "side": side, "status": "ok", "cc_sum": cc, "functions": fn}
                for arm, side, cc, fn in (("N", "start", "10", "5"), ("N", "end", "18", "6"), ("C", "start", "5", "5"), ("C", "end", "6", "6"))]
        rows.append({"task": "U01", "arm": "C", "side": "end", "status": "parse_error", "cc_sum": "", "functions": ""})
        change = analyze.complexity_change(rows)
        self.assertAlmostEqual(change[("U01", "N")], 1.0)
        self.assertAlmostEqual(change[("U01", "C")], 0.0)
        runs = {("U01", "N"): run("U01", "N"), ("U01", "C"): run("U01", "C")}
        self.assertAlmostEqual(analyze.complexity_result(change, runs, "C", ["U01"])["difference"], -1.0)


if __name__ == "__main__":
    unittest.main()
