import math
import unittest
from datetime import datetime, timedelta, timezone

import t4_analyze as analyze
import t4_history as history

START = datetime(2025, 6, 1, tzinfo=timezone.utc)


def commit(day, files, sha=None, bot=False, fix=False, revert=False):
    return {"sha": sha or f"c{day}", "date": START + timedelta(days=day), "bot": bot, "fix": fix,
            "revert": revert, "files": [(lines, old, new) for lines, old, new in files]}


def one(day, lines, path="src/a.ts", **flags):
    return commit(day, [(lines, path, path)], **flags)


class ParseLog(unittest.TestCase):
    RAW = ("\x01aaa\tppp\t2026-01-02T10:00:00+01:00\tdev@example.com\tDev\tfix: a bug\0\n"
           "3\t1\tsrc/a.ts\x005\t0\t\0src/old.ts\0src/new.ts\0-\t-\timg.png\0"
           "\x01bbb\tqqq\t2026-01-01T10:00:00+00:00\t1+dependabot[bot]@users.noreply.github.com\tdependabot[bot]\tbump\0\n"
           "1\t1\tpackage.json\0")

    def test_reads_plain_renamed_and_binary_entries(self):
        first = history.parse_log(self.RAW)[0]
        self.assertEqual(first["files"], [(4, "src/a.ts", "src/a.ts"), (5, "src/old.ts", "src/new.ts"),
                                          (0, "img.png", "img.png")])
        self.assertTrue(first["fix"])
        self.assertFalse(first["bot"])

    def test_flags_bots_and_keeps_order(self):
        commits = history.parse_log(self.RAW)
        self.assertEqual([c["sha"] for c in commits], ["aaa", "bbb"])
        self.assertTrue(commits[1]["bot"])

    def test_a_commit_without_files(self):
        commits = history.parse_log("\x01aaa\t\t2026-01-02T10:00:00+00:00\ta@b.c\tA\tRevert \"x\"\0\n")
        self.assertEqual(commits[0]["files"], [])
        self.assertTrue(commits[0]["revert"])


class Family(unittest.TestCase):
    def test_member_needs_ten_lines_and_half_of_the_file(self):
        moved = "\n".join(f"const value{i} = compute({i});" for i in range(12))
        deleted = moved + "\nconst other = 1;"
        added = {"src/part.ts": moved + "\nexport {};", "src/fresh.ts": "\n".join(f"let fresh{i} = {i} * 2;" for i in range(30)),
                 "src/small.ts": "\n".join(f"const value{i} = compute({i});" for i in range(5))}
        self.assertEqual(history.family_members(deleted, added), ["src/part.ts"])

    def test_short_lines_do_not_count(self):
        deleted = "\n".join(["}"] * 40)
        self.assertEqual(history.family_members(deleted, {"src/x.ts": "\n".join(["}"] * 40)}), [])

    def test_follows_renames_both_ways_and_counts_members(self):
        commits = [
            one(0, 4, "lib/a.ts"),
            commit(10, [(2, "lib/a.ts", "src/a.ts")]),
            commit(20, [(30, "src/a.ts", "src/a.ts"), (20, "src/part.ts", "src/part.ts")]),   # the event
            commit(30, [(5, "src/part.ts", "src/part.ts"), (1, "src/b.ts", "src/b.ts")]),
            commit(40, [(3, "src/a.ts", "src/core.ts")]),
            one(50, 7, "src/core.ts"),
            one(60, 9, "src/unrelated.ts"),
        ]
        touched = history.family_touches(commits, 2, "src/a.ts", ["src/part.ts"])
        self.assertEqual({index: lines for index, (lines, _) in touched.items()}, {0: 4, 1: 2, 3: 5, 4: 3, 5: 7})
        self.assertEqual(touched[3][1], 1)  # src/b.ts changed together

    def test_before_the_event_only_the_file_counts(self):
        commits = [one(0, 4, "src/part.ts"), one(10, 2), one(20, 30), one(30, 5, "src/part.ts")]
        touched = history.family_touches(commits, 2, "src/a.ts", ["src/part.ts"])
        self.assertEqual(sorted(touched), [1, 3])


class Windows(unittest.TestCase):
    def test_nearest_ten_within_a_year_without_bots_and_large_changes(self):
        big = commit(-5, [(1, f"f{i}", f"f{i}") for i in range(50)] + [(3, "src/a.ts", "src/a.ts")])
        commits = ([one(-400, 1), one(-300, 2)] + [one(-20 - i, 3, sha=f"old{i}") for i in range(11, -1, -1)]
                   + [big, one(-2, 1, bot=True), one(0, 50, sha="event"), one(5, 6), one(380, 8)])
        event = next(i for i, c in enumerate(commits) if c["sha"] == "event")
        touched = history.family_touches(commits, event, "src/a.ts", [])
        before, after = history.windows(commits, event, touched)
        self.assertEqual(len(before), 10)
        self.assertEqual(commits[before[0]]["sha"], "old0")
        self.assertEqual([commits[i]["date"] for i in after], [START + timedelta(days=5)])

    def test_rework_needs_a_fix_within_fourteen_days_on_the_same_side(self):
        commits = [one(0, 1), one(10, 2), one(20, 30, fix=True, sha="event"), one(25, 4), one(30, 2, fix=True), one(60, 1)]
        touched = history.family_touches(commits, 2, "src/a.ts", [])
        rows = history.window_rows(commits, 2, touched)
        rework = {(row["window"], row["sha"]): row["rework"] for row in rows}
        self.assertEqual(rework[("before", "c10")], 0)   # the event is a fix but does not count
        self.assertEqual(rework[("after", "c25")], 1)
        self.assertEqual(rework[("after", "c30")], 0)


def window(before, after, others=0):
    def rows(values):
        return [{"lines": str(v), "rework": "0", "revert": "0", "other_sources": str(others), "order": str(i + 1)}
                for i, v in enumerate(values)]
    return {"before": rows(before), "after": rows(after)}


def sample(repos, ratio, control=1.0, gains=None, pairs=10):
    """Pairs whose cleanup file shrinks by `ratio` and control by `control`; returns events and windows."""
    events, windows = [], {}
    for r in range(repos):
        for p in range(pairs):
            pair = f"p{r}-{p}"
            gain = gains[(r * pairs + p) % len(gains)] if gains else 2.0
            factor = ratio(gain) if callable(ratio) else ratio
            for group, after in (("refactor", 100 * factor), ("control", 100 * control)):
                events.append({"set": "s", "pair": pair, "group": group, "repo": f"o/r{r}", "path": "a.ts",
                               "score_before": "60", "score_after": str(60 + gain if group == "refactor" else 60),
                               "lines_before": "200", "lines_after": "200"})
                windows[("s", pair, group)] = window([100, 100, 100, 100], [after] * 3)
    return events, windows


class Analysis(unittest.TestCase):
    ROUNDS = 300

    def judge(self, events, windows):
        return analyze.judge(analyze.pair_rows(events, windows), self.ROUNDS)

    def test_size_is_the_median_and_r_the_ratio(self):
        self.assertAlmostEqual(analyze.log_ratio(window([10, 30, 20], [5, 100, 10])), math.log(10 / 20))

    def test_a_file_needs_three_changes_in_each_window(self):
        self.assertFalse(analyze.usable(window([1, 2], [1, 2, 3])))
        self.assertFalse(analyze.usable(None))
        events, windows = sample(1, 0.8, pairs=1)
        windows[("s", "p0-0", "control")] = window([1, 2, 3], [1, 2])
        self.assertEqual(analyze.pair_rows(events, windows), [])

    def test_smaller_after_cleanup(self):
        judged = self.judge(*sample(15, 0.7))
        self.assertAlmostEqual(judged["a"]["value"], 0.7)
        self.assertEqual(judged["verdict_a"], "smaller after cleanup")

    def test_the_control_is_divided_out(self):
        judged = self.judge(*sample(15, 0.7, control=0.7))
        self.assertAlmostEqual(judged["a"]["value"], 1.0)
        self.assertEqual(judged["verdict_a"], "no difference")

    def test_too_few_pairs_is_no_verdict(self):
        judged = self.judge(*sample(5, 0.7))
        self.assertEqual((judged["verdict_a"], judged["verdict_b"]), ("no verdict", "no verdict"))

    def test_a_wide_interval_is_not_shown(self):
        result = {"value": 0.92, "low": 0.80, "high": 1.05, "n": 150}
        self.assertEqual(analyze.verdict_a(result), "not shown")
        self.assertEqual(analyze.verdict_a({**result, "value": 0.95, "low": 0.86, "high": 1.04}), "no difference")
        self.assertEqual(analyze.verdict_a({**result, "value": 0.88, "low": 0.80, "high": 0.97}), "smaller after cleanup")

    def test_b_recovers_the_factor_per_five_points(self):
        events, windows = sample(15, lambda gain: 0.9 ** (gain / 5), gains=[0, 5, 10, 15])
        judged = self.judge(events, windows)
        self.assertAlmostEqual(judged["b_plain"]["value"], 0.9, places=6)
        self.assertAlmostEqual(judged["b_controlled"]["value"], 0.9, places=6)
        self.assertEqual(judged["verdict_b"], "score gain goes with lower cost, beyond size")

    def test_b_verdicts(self):
        good, weak = {"value": 0.9, "high": 0.97, "n": 150}, {"value": 0.97, "high": 1.02, "n": 150}
        self.assertEqual(analyze.verdict_b(good, weak), "explained by size")
        self.assertEqual(analyze.verdict_b(weak, good), "not shown")

    def test_halves_drop_the_middle_change(self):
        rows = window([1, 2, 3, 4, 5], [1, 1, 1])["before"]  # nearest first
        older, newer = analyze.halves(rows)
        self.assertEqual(([r["lines"] for r in older], [r["lines"] for r in newer]), (["4", "5"], ["1", "2"]))

    def test_trend_check_fails_when_cleanup_files_were_already_shrinking(self):
        events, windows = sample(15, 0.7)
        for key in windows:
            if key[2] == "refactor":
                windows[key]["before"] = window([50, 50, 100, 100], [1])["before"]
        rows = analyze.pair_rows(events, windows)
        self.assertEqual(analyze.trend_check(rows, self.ROUNDS)["status"], "fail")
        flat = analyze.pair_rows(*sample(15, 0.7))
        self.assertEqual(analyze.trend_check(flat, self.ROUNDS)["status"], "pass")
        self.assertEqual(analyze.trend_check(flat[:30], self.ROUNDS)["status"], "not readable")

    def test_b_is_a_reference_when_a_is_not_smaller(self):
        events, windows = sample(15, lambda gain: 1.2 * 0.9 ** (gain / 5), gains=[0, 5, 10, 15])
        commits = [{"set": k[0], "pair": k[1], "group": k[2], "window": w, **row}
                   for k, both in windows.items() for w in ("before", "after") for row in both[w]]
        result = analyze.analyse(events, commits, [{"status": "ok"}] * len(events), self.ROUNDS)
        self.assertNotEqual(result["verdict_a"], "smaller after cleanup")
        self.assertTrue(result["verdict_b"].startswith("reference only"))
        self.assertIn("Verdict A", analyze.report(result))


if __name__ == "__main__":
    unittest.main()
