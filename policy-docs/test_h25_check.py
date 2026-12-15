import os
import stat
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest import mock

import h25_check as check
import h25_check_analyze as analyze

MANIFEST = [{"id": "f1", "kind": "D1", "applicable": "1"}, {"id": "f1", "kind": "I1", "applicable": "1"},
            {"id": "f2", "kind": "D1", "applicable": "0"}, {"id": "f3", "kind": "D1", "applicable": "1"},
            {"id": "f1", "kind": "I2", "applicable": "1"}]
SAMPLE = [{"id": "f1", "path": "src/a.ts"}, {"id": "f2", "path": "src/b.ts"}, {"id": "f3", "path": "lib/c.py"}]
W4_RUNS = [{"file_id": "h1", "repo": "hono"}, {"file_id": "h2", "repo": "app"}]
H25_ITEMS = [{"item": "1", "part": "file", "unit": "h1", "arm": "P"}, {"item": "2", "part": "file", "unit": "h2", "arm": "P"},
             {"item": "3", "part": "change", "unit": "T01", "arm": "F"}]
R6_PAIRS = [{"task": "T01", "comparison": "FR"}, {"task": "T01", "comparison": "FS"}]


def reply(text):
    return lambda _prompt, _item: (text, 0.0)


class Draw(unittest.TestCase):
    def test_control_takes_applicable_javascript_variants_of_the_used_kinds(self):
        self.assertEqual(check.control_units(MANIFEST, SAMPLE), {"D1": ["f1"], "I2": ["f1"]})

    def test_order_keeps_public_files_every_turn_and_the_feedback_pairs(self):
        rows = check.check_order(MANIFEST, SAMPLE, W4_RUNS, H25_ITEMS, R6_PAIRS)
        self.assertEqual(Counter((row["part"], row["unit"], row["arm"]) for row in rows),
                         Counter([("control", "f1", "D1"), ("control", "f1", "I2"), ("file", "h1", "P"), ("change", "T01", "F"), ("pair", "T01", "FR")]))
        self.assertEqual(rows, check.check_order(MANIFEST, SAMPLE, W4_RUNS, H25_ITEMS, R6_PAIRS))
        self.assertEqual([row["item"] for row in rows], [1, 2, 3, 4, 5])

    def test_the_committed_order_is_the_drawn_one(self):
        committed = check.h25.read_csv(check.HERE / "h25-check-items.csv")
        again = check.check_order(*(check.h25.read_csv(path) for path in (
            check.GRADER / "manifest.csv", check.GRADER / "sample.csv", check.GRADER / "h15-runs.csv",
            check.HERE / "h25-items.csv", check.HERE / "r6-pair-items.csv")))
        self.assertEqual(committed, [{key: str(value) for key, value in row.items()} for row in again])

    def test_only_aside_sees_the_other_side(self):
        item = {"shown": "variant"}
        self.assertEqual([check.shown_to(item, who) for who in ("claude", "codex", "aside")], ["variant", "variant", "original"])

    def test_outside_labeller_reads_the_verdict_parts_first(self):
        items = [{"item": "1", "part": "change", "arm": "F"}, {"item": "2", "part": "file", "arm": "G"}, {"item": "3", "part": "pair", "arm": "FR"},
                 {"item": "4", "part": "file", "arm": "P"}, {"item": "5", "part": "control", "arm": "D1"}]
        self.assertEqual([item["item"] for item in check.reading_order(items, "codex")], ["5", "4", "3", "2", "1"])
        self.assertEqual([item["item"] for item in check.reading_order(items, "claude")], ["5"])


class Reading(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        patch = mock.patch.object(check, "HERE", self.root)
        patch.start()
        self.addCleanup(patch.stop)

    def calls(self, **fakes):
        patch = mock.patch.dict(check.CALLS, fakes)
        patch.start()
        self.addCleanup(patch.stop)

    def test_a_control_answer_names_the_text_whichever_side_it_was_on(self):
        (self.root / "src").mkdir()
        (self.root / "variants" / "f1").mkdir(parents=True)
        (self.root / "src" / "f1.ts").write_text("original text")
        (self.root / "variants" / "f1" / "D1.ts").write_text("variant text")
        seen = {}

        def fake(prompt, _item):
            seen["a_is_variant"] = prompt.index("variant text") < prompt.index("original text")
            return '{"better": "B", "reason": "clearer names"}', 0.0

        self.calls(claude=fake, aside=fake)
        item = {"item": "7", "part": "control", "unit": "f1", "arm": "D1", "shown": "variant"}
        data = {"v1": self.root}
        self.assertEqual(check.read_control("claude", item, data, {"file": "Pick."}), ("original", "B", "clearer names", 0))
        self.assertTrue(seen["a_is_variant"])
        self.assertEqual(check.read_control("aside", item, data, {"file": "Pick."})[0], "variant")
        self.assertFalse(seen["a_is_variant"])
        logged = check.h25.read_csv(self.root / "h25-check-calls-claude.csv")
        self.assertEqual([(row["labeller"], row["item"], row["status"]) for row in logged], [("claude", "7", "ok")])

    def test_a_reversed_change_called_better_means_before(self):
        folder = self.root / "r6-runs" / "T01-F"
        folder.mkdir(parents=True)
        (folder / "turn.patch").write_text("diff --git a/a.ts b/a.ts\n--- a/a.ts\n+++ b/a.ts\n@@ -1,1 +1,1 @@\n-old\n+new\n")
        self.calls(codex=reply('{"after": "better", "reason": "r"}'))
        item = {"item": "3", "part": "change", "unit": "T01", "arm": "F", "shown": "reverse"}
        self.assertEqual(check.read_change("codex", item, {"r6": self.root}, {"change": "Judge."})[:2], ("before", "better"))

    def test_identical_pair_diffs_are_same_without_a_call(self):
        for folder in (self.root / "r6-runs" / "T01-F", self.root / "runs" / "T01-with"):
            folder.mkdir(parents=True)
            (folder / "diff.patch").write_text("same diff\n")
        self.calls(codex=mock.Mock(side_effect=AssertionError("no call expected")))
        item = {"item": "9", "part": "pair", "unit": "T01", "arm": "FR", "shown": "F"}
        self.assertEqual(check.read_pair("codex", item, {"r6": self.root}, {"pair": "Pick."}), ("same", "identical", "identical diffs", 0))

    def test_two_unreadable_replies_give_none_and_two_failed_calls(self):
        self.calls(codex=reply("no json here"))
        self.assertIsNone(check.asked_twice("codex", "4", "prompt", check.h25.parse_better))
        self.assertEqual([row["status"] for row in check.h25.read_csv(self.root / "h25-check-calls-codex.csv")], ["failed", "failed"])

    def test_codex_reply_is_read_from_the_last_message_file(self):
        bin_dir = self.root / "bin"
        bin_dir.mkdir()
        fake = bin_dir / "codex"
        fake.write_text('#!/bin/sh\nwhile [ "$#" -gt 1 ]; do\n  if [ "$1" = "--output-last-message" ]; then out="$2"; fi\n  shift\ndone\n'
                        'printf \'{"better": "A", "reason": "from file"}\' > "$out"\necho noise\n')
        fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
        with mock.patch.dict(os.environ, {"PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}"}):
            text, cost = check.ask_codex("prompt", "1")
        self.assertEqual((check.h25.parse_better(text), cost), (("A", "from file"), 0.0))


def control(original=0, variant=0, same=0):
    return {"read": original + variant + same, "original": original, "variant": variant, "same": same}


def rows(answers, repos=("x", "y")):
    return [{"answer": answer, "repo": repos[i % len(repos)], "unit": str(i)} for i, answer in enumerate(answers)]


class Control(unittest.TestCase):
    def test_passes_when_worse_versions_lose_and_neutral_edits_are_not_credited(self):
        self.assertEqual(analyze.control_verdict(control(original=45, variant=3, same=4), control(original=10, variant=5, same=25)), "passes")

    def test_fails_name_each_miss(self):
        verdict = analyze.control_verdict(control(original=30, variant=20, same=2), control(original=0, variant=20, same=20))
        self.assertEqual(verdict, "fails: does not reliably turn down a worse-made version; calls neutral edits an improvement")

    def test_too_few_items_is_no_verdict(self):
        self.assertEqual(analyze.control_verdict(control(original=39), control(same=40)), "none (too few control items read)")

    def test_counts_only_the_asked_kinds_and_read_items(self):
        items = [{"item": "1", "part": "control", "arm": "D1"}, {"item": "2", "part": "control", "arm": "I2"},
                 {"item": "3", "part": "control", "arm": "D5"}, {"item": "4", "part": "file", "arm": "P"}]
        read = {"1": {"answer": "original", "raw": "A"}, "2": {"answer": "same", "raw": "same"}, "4": {"answer": "after", "raw": "B"}}
        self.assertEqual(analyze.control_counts(items, read, analyze.WORSE), control(original=1))
        self.assertEqual(analyze.first_side_share(items, read), 1.0)


class Groups(unittest.TestCase):
    def test_a_clear_majority_in_every_repository_holds(self):
        result = analyze.group_verdict("W4-P", rows(["after"] * 30 + ["before"] * 4 + ["same"] * 2), True)
        self.assertEqual((result["verdict"], result["win"], result["lose"], result["same"]), ("H25 holds with an outside reader", 30, 4, 2))

    def test_the_mirror_reverses(self):
        self.assertEqual(analyze.group_verdict("W4-P", rows(["before"] * 30 + ["after"] * 4), True)["verdict"], "H25 reversed with an outside reader")

    def test_an_even_split_is_not_confirmed(self):
        self.assertEqual(analyze.group_verdict("W4-P", rows(["after", "before"] * 18), True)["verdict"], "not confirmed")

    def test_one_repository_against_is_not_confirmed(self):
        answers = [{"answer": "after", "repo": "x", "unit": str(i)} for i in range(28)] + [{"answer": "before", "repo": "y", "unit": str(i)} for i in range(8)]
        self.assertEqual(analyze.group_verdict("W4-P", answers, True)["verdict"], "not confirmed")

    def test_mostly_same_is_no_practical_difference(self):
        self.assertEqual(analyze.group_verdict("W4-P", rows(["same"] * 20 + ["after"] * 15), True)["verdict"], "no practical difference")

    def test_minimums_come_before_the_share(self):
        self.assertEqual(analyze.group_verdict("W4-P", rows(["after"] * 29), True)["verdict"], "none (too few items read)")
        self.assertEqual(analyze.group_verdict("W4-P", rows(["after"] * 24 + ["same"] * 10), True)["verdict"],
                         "none (too few answers that are not same)")

    def test_a_failed_control_withholds_the_verdict_and_keeps_the_count(self):
        result = analyze.group_verdict("R6-FR", rows(["R"] * 20 + ["F"] * 2), False)
        self.assertEqual((result["verdict"], result["by_rule"]), ("none (the outside reader did not pass the control)", "R6's verdict holds with an outside reader"))

    def test_rows_carry_the_repository_of_the_unit(self):
        items = [{"item": "1", "part": "file", "unit": "h1", "arm": "P"}, {"item": "2", "part": "file", "unit": "h1", "arm": "G"},
                 {"item": "3", "part": "file", "unit": "h9", "arm": "P"}]
        read = {"1": {"answer": "after"}, "2": {"answer": "before"}}
        self.assertEqual(analyze.group_rows("W4-P", items, read, {("file", "h1"): "hono"}), [{"answer": "after", "repo": "hono", "unit": "h1"}])

    def test_difference_of_two_groups(self):
        result = analyze.share_difference(rows(["after"] * 30), rows(["after"] * 15 + ["before"] * 15))
        self.assertAlmostEqual(result["difference"], 0.5)
        self.assertTrue(result["low"] <= 0.5 <= result["high"])

    def test_agreement_counts_items_both_read(self):
        items = [{"item": "1", "part": "file", "unit": "h1", "arm": "P"}, {"item": "2", "part": "file", "unit": "h2", "arm": "P"},
                 {"item": "3", "part": "pair", "unit": "T01", "arm": "FR"}]
        read = {"1": {"answer": "after"}, "2": {"answer": "before"}, "3": {"answer": "R"}}
        first = {"claude": {("file", "h1", "P"): "after", ("file", "h2", "P"): "after", ("pair", "T01", "FR"): "R"}, "aside": {("file", "h1", "P"): "after"}}
        result = analyze.agreement(items, read, first)
        self.assertEqual((result["file"]["claude"], result["file"]["aside"], result["pair"]["claude"], result["change"]["items"]), (0.5, 1.0, 1.0, 0))


if __name__ == "__main__":
    unittest.main()
