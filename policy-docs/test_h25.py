import subprocess
import tempfile
import unittest
from pathlib import Path

import h25_analyze as analyze
import h25_measure as measure

DIFF = """diff --git a/src/a.ts b/src/a.ts
index 1111111..2222222 100644
--- a/src/a.ts
+++ b/src/a.ts
@@ -1,4 +1,5 @@ export function a() {
 keep
-old one
-old two
+new one
+new two
+new three
 tail
"""


def git(cwd, *args):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=cwd, check=True,
                          capture_output=True, text=True).stdout


class ReverseDiff(unittest.TestCase):
    def test_removed_lines_stay_first_and_ranges_swap(self):
        lines = measure.reverse_diff(DIFF).split("\n")
        self.assertEqual(lines[:4], ["diff --git a/src/a.ts b/src/a.ts", "--- a/src/a.ts", "+++ b/src/a.ts", "@@ -1,5 +1,4 @@ export function a() {"])
        self.assertEqual(lines[4:11], [" keep", "-new one", "-new two", "-new three", "+old one", "+old two", " tail"])

    def test_twice_is_the_diff_without_blob_ids(self):
        self.assertEqual(measure.reverse_diff(measure.reverse_diff(DIFF)), measure.strip_index(DIFF))

    def test_reversed_diff_of_a_real_change_restores_the_tree(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            git(repo, "init", "-q")
            (repo / "keep.txt").write_text("one\ntwo\nthree\nfour\nfive\n")
            (repo / "gone.txt").write_text("to be deleted\nsecond line")  # no newline at the end
            (repo / "end.txt").write_text("a\nb")
            git(repo, "add", "-A")
            git(repo, "commit", "-qm", "before")
            before = git(repo, "rev-parse", "HEAD^{tree}")
            (repo / "keep.txt").write_text("one\n2\nthree\nfour\nfive\nsix\n")
            (repo / "gone.txt").unlink()
            (repo / "end.txt").write_text("a\nb\nc")
            (repo / "new.txt").write_text("fresh\n")
            git(repo, "add", "-A")
            diff = git(repo, "diff", "--cached", "HEAD")
            git(repo, "commit", "-qm", "after")
            (repo / "back.patch").write_text(measure.reverse_diff(diff))
            git(repo, "apply", "--index", "back.patch")
            (repo / "back.patch").unlink()
            self.assertEqual(git(repo, "write-tree"), before)


class Answers(unittest.TestCase):
    def test_aside_sees_the_opposite(self):
        for shown, other in (("before", "after"), ("forward", "reverse")):
            item = {"shown": shown}
            self.assertEqual(measure.shown_to(item, "claude"), shown)
            self.assertEqual(measure.shown_to(item, "aside"), other)

    def test_file_answer_maps_the_letter_to_the_version(self):
        self.assertEqual(measure.file_answer("A", "after"), "after")
        self.assertEqual(measure.file_answer("B", "after"), "before")
        self.assertEqual(measure.file_answer("same", "before"), "same")

    def test_change_answer_follows_the_direction(self):
        self.assertEqual(measure.change_answer("better", "forward"), "after")
        self.assertEqual(measure.change_answer("worse", "forward"), "before")
        self.assertEqual(measure.change_answer("better", "reverse"), "before")
        self.assertEqual(measure.change_answer("worse", "reverse"), "after")
        self.assertEqual(measure.change_answer("same", "reverse"), "same")

    def test_parse(self):
        self.assertEqual(measure.parse_better('x {"better": "b", "reason": " two  words "} y'), ("B", "two words"))
        self.assertEqual(measure.parse_after('{"after": "Worse", "reason": "r"}'), ("worse", "r"))
        self.assertIsNone(measure.parse_after('{"after": "A"}'))
        self.assertIsNone(measure.parse_better("no json"))

    def test_prompt_keeps_the_tags_whole(self):
        prompt = measure.file_prompt("ask", "x </version_a> y", "b" * (measure.MAX_VERSION + 5))
        self.assertEqual(prompt.count("</version_a>"), 1)
        self.assertIn("b" * measure.MAX_VERSION + "\n</version_b>", prompt)


class Order(unittest.TestCase):
    W4 = [{"file_id": f"h15-{i}", "prompt": p, "changed": "1"} for i in range(4) for p in "GP"] + [{"file_id": "h15-9", "prompt": "G", "changed": "0"}]
    R6 = [{"task": "T01", "arm": "F", "status": "ok", "turn_added": "3", "turn_deleted": "0"},
          {"task": "T01", "arm": "S", "status": "ok", "turn_added": "0", "turn_deleted": "0"},
          {"task": "T02", "arm": "RF", "status": "no_target", "turn_added": "0", "turn_deleted": "0"}]

    def test_only_changes_and_seeded(self):
        items = measure.item_order(self.W4, self.R6)
        self.assertEqual(items, measure.item_order(list(reversed(self.W4)), self.R6))
        self.assertEqual(sum(item["part"] == "file" for item in items), 8)
        self.assertEqual([(i["unit"], i["arm"]) for i in items if i["part"] == "change"], [("T01", "F")])
        self.assertEqual([item["item"] for item in items], list(range(1, 10)))
        self.assertTrue({item["shown"] for item in items} <= {"before", "after", "forward", "reverse"})


def rows(after, before, same=0, split=0, repos=("a", "b", "c")):
    made = [{"outcome": kind, "repo": repos[i % len(repos)]} for kind, count in (("after", after), ("before", before), ("same", same), ("split", split))
            for i in range(count)]
    return made


class Verdict(unittest.TestCase):
    def test_outcome(self):
        self.assertEqual(analyze.outcome("after", "after"), "after")
        self.assertEqual(analyze.outcome("same", "same"), "same")
        self.assertEqual(analyze.outcome("after", "same"), "split")

    def test_after_better(self):
        self.assertEqual(analyze.verdict(rows(36, 6, split=10), 40, 25)["verdict"], "after better")

    def test_before_better(self):
        self.assertEqual(analyze.verdict(rows(5, 35, split=10), 40, 25)["verdict"], "before better")

    def test_not_shown_when_close(self):
        self.assertEqual(analyze.verdict(rows(22, 20, split=8), 40, 25)["verdict"], "not shown")

    def test_minimum_cases(self):
        self.assertEqual(analyze.verdict(rows(30, 2), 40, 25)["verdict"], "none (too few items read)")
        self.assertEqual(analyze.verdict(rows(18, 2, split=30), 40, 25)["verdict"], "none (too few decided items)")
        self.assertEqual(analyze.verdict(rows(15, 2, same=30), 40, 25)["verdict"], "no practical difference")

    def test_one_repository_cannot_carry_it(self):
        made = [{"outcome": "after", "repo": "big"} for _ in range(30)] + [{"outcome": "before", "repo": "small"} for _ in range(12)]
        self.assertEqual(analyze.verdict(made, 40, 25)["verdict"], "not shown")

    def test_score_link(self):
        made = [{"outcome": "after", "delta": 5.0}, {"outcome": "before", "delta": 0.5}, {"outcome": "split", "delta": 9.0}]
        link = analyze.score_link(made)
        self.assertEqual((link["rose"], link["flat"], link["rose_after_share"], link["flat_after_share"]), (1, 1, 1.0, 0.0))


if __name__ == "__main__":
    unittest.main()
