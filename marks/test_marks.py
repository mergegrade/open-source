"""Tests of the mark tracker. Run from this folder: python3 -m unittest test_marks
(needs ruff and complexipy importable, node, and ANALYZER_DIR for the script extractor)."""

from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

import marks
import marks_git
import py_marks
from marks import FILE_SCOPE, TOP_SCOPE, added_lines, introduced, state_later


def fn(name: str, start: int, end: int, digest: str = "h") -> dict:
    return {"name": name, "start": start, "end": end, "hash": digest}


def mk(rule: str, name: str, line: int, end: int | None = None, detail: str = "") -> dict:
    return {"rule": rule, "fn": name, "detail": detail, "line": line, "endLine": end or line}


def version(functions: list[dict], found: list[dict]) -> dict:
    return {"parseError": False, "functions": functions, "marks": found}


def long_python(name: str, lines: int = 70) -> str:
    body = "\n".join(f"    total += {i}" for i in range(lines))
    return f"def {name}(total):\n{body}\n    return total\n"


def wide_python(name: str, first: int = 0, last: int = 70, note: str = "") -> str:
    """A function whose lines are long enough to be searched for; `note` changes its body."""
    body = "\n".join(f"    running_total = running_total + {i} * 1000  # step {i}" for i in range(first, last))
    return f"def {name}(running_total):\n{body}\n    return running_total{note}\n"


class Diff(unittest.TestCase):
    def test_added_lines(self) -> None:
        diff = "@@ -1,2 +1,3 @@\n a\n+b\n@@ -10 +12 @@ fn\n-x\n+y\n@@ -20,2 +22,0 @@\n-gone\n"
        self.assertEqual(added_lines(diff), {1, 2, 3, 12})


class Introduced(unittest.TestCase):
    def test_new_mark_on_added_lines(self) -> None:
        after = version([fn("big", 2, 75)], [mk("longFunctions", "big", 2)])
        found = introduced(version([], []), after, set(range(2, 76)))
        self.assertEqual(found, [{"rule": "longFunctions", "fn": "big", "detail": "", "count": 1, "before": 0, "moved": False, "line": 2, "start": 2, "end": 75, "hash": "h", "local": ""}])

    def test_new_file_has_no_parent(self) -> None:
        after = version([fn("big", 1, 70)], [mk("longFunctions", "big", 1)])
        self.assertEqual(len(introduced(None, after, set(range(1, 71)))), 1)

    def test_mark_the_parent_had_is_not_introduced(self) -> None:
        before = version([fn("big", 1, 70)], [mk("longFunctions", "big", 1)])
        after = version([fn("big", 1, 71)], [mk("longFunctions", "big", 1)])
        self.assertEqual(introduced(before, after, {60, 61}), [])

    def test_point_mark_needs_its_own_line_changed(self) -> None:
        after = version([fn("f", 1, 5)], [mk("explicitAny", "f", 1)])
        self.assertEqual(introduced(version([fn("f", 1, 5)], []), after, {4}), [])
        self.assertEqual(len(introduced(version([fn("f", 1, 5)], []), after, {1})), 1)

    def test_whole_function_mark_counts_any_changed_line_of_the_function(self) -> None:
        after = version([fn("big", 1, 72)], [mk("longFunctions", "big", 1)])
        self.assertEqual(len(introduced(version([fn("big", 1, 52)], []), after, {40})), 1)
        self.assertEqual(introduced(version([fn("big", 1, 52)], []), after, {90}), [])

    def test_file_mark_counts_any_changed_line(self) -> None:
        after = version([], [mk("longFiles", FILE_SCOPE, 1)])
        self.assertEqual(len(introduced(version([], []), after, {300})), 1)
        self.assertEqual(introduced(version([], []), after, set()), [])

    def test_count_is_the_smaller_of_increase_and_touched(self) -> None:
        before = version([fn("f", 1, 3)], [mk("explicitAny", "f", 1)])
        after = version([fn("f", 1, 3)], [mk("explicitAny", "f", 1), mk("explicitAny", "f", 2), mk("explicitAny", "f", 3)])
        self.assertEqual(introduced(before, after, {2, 3})[0]["count"], 2)
        self.assertEqual(introduced(before, after, {3})[0]["count"], 1)
        self.assertEqual(introduced(before, after, {2, 3})[0]["before"], 1)

    def test_unused_names_are_told_apart_by_name(self) -> None:
        before = version([], [mk("unusedVars", TOP_SCOPE, 1, detail="os")])
        after = version([], [mk("unusedVars", TOP_SCOPE, 1, detail="os"), mk("unusedVars", TOP_SCOPE, 2, detail="re")])
        self.assertEqual([r["detail"] for r in introduced(before, after, {1, 2})], ["re"])

    def test_moved_function_is_flagged(self) -> None:
        after = version([fn("renamed", 1, 70, "abc")], [mk("longFunctions", "renamed", 1)])
        self.assertTrue(introduced(None, after, set(range(1, 71)), {"abc"})[0]["moved"])
        self.assertFalse(introduced(None, after, set(range(1, 71)), {"other"})[0]["moved"])

    def test_renamed_detail_is_no_new_mark(self) -> None:
        def unused(name: str) -> dict:
            return {"rule": "unusedVars", "fn": "f", "detail": name, "line": 2, "endLine": 2}
        before = version([fn("f", 1, 5)], [unused("left")])
        self.assertEqual(introduced(before, version([fn("f", 1, 5)], [unused("_left")]), {2}), [])
        both = introduced(before, version([fn("f", 1, 5)], [unused("_left"), unused("more")]), {2})
        self.assertEqual([record["count"] for record in both], [1])

    def test_unused_function_name_is_not_moved_with_its_body(self) -> None:
        after = version([fn("helper", 1, 3, "abc")], [mk("unusedVars", "helper", 1, detail="helper")])
        self.assertFalse(introduced(None, after, {1, 2, 3}, {"abc"})[0]["moved"])


class Later(unittest.TestCase):
    record = {"rule": "longFunctions", "fn": "big", "detail": "", "count": 1, "before": 0, "moved": False}

    def test_remains_fixed_deleted(self) -> None:
        same = version([fn("big", 1, 70)], [mk("longFunctions", "big", 1)])
        shorter = version([fn("big", 1, 10)], [])
        removed = version([fn("other", 1, 3)], [])
        self.assertEqual(state_later(self.record, same), {"remains": 1, "fixed": 0, "deleted": 0, "elsewhere": 0})
        self.assertEqual(state_later(self.record, shorter), {"remains": 0, "fixed": 1, "deleted": 0, "elsewhere": 0})
        self.assertEqual(state_later(self.record, removed), {"remains": 0, "fixed": 0, "deleted": 1, "elsewhere": 0})
        self.assertEqual(state_later(self.record, None), {"remains": 0, "fixed": 0, "deleted": 1, "elsewhere": 0})

    def test_earlier_marks_stand_first(self) -> None:
        record = {"rule": "explicitAny", "fn": "f", "detail": "", "count": 2, "before": 1, "moved": False}
        two = version([fn("f", 1, 3)], [mk("explicitAny", "f", 1), mk("explicitAny", "f", 2)])
        self.assertEqual(state_later(record, two), {"remains": 1, "fixed": 1, "deleted": 0, "elsewhere": 0})
        self.assertEqual(state_later(record, version([fn("f", 1, 3)], [])), {"remains": 0, "fixed": 2, "deleted": 0, "elsewhere": 0})

    def test_file_and_top_marks_are_not_deleted_with_a_function(self) -> None:
        record = {"rule": "longFiles", "fn": FILE_SCOPE, "detail": "", "count": 1, "before": 0, "moved": False}
        self.assertEqual(state_later(record, version([], [])), {"remains": 0, "fixed": 1, "deleted": 0, "elsewhere": 0})


class PythonExtractor(unittest.TestCase):
    def rules(self, text: str) -> list[str]:
        return sorted(f"{m['rule']}@{m['fn']}" for m in py_marks.marks_of(text)["marks"])

    def test_names_are_qualified(self) -> None:
        text = "def top():\n    def inner():\n        pass\n\nclass Box:\n    def size(self):\n        pass\n    async def load(self):\n        pass\n"
        names = [f["name"] for f in py_marks.marks_of(text)["functions"]]
        self.assertEqual(names, ["top", "top.inner", "Box.size", "Box.load"])

    def test_each_rule_is_tied_to_its_function(self) -> None:
        text = "\n".join([
            "import os",
            "from typing import Any, cast",
            "",
            long_python("big"),
            "class Box:",
            "    def loose(self, value: Any):",
            "        unused = cast(int, value)",
            "        return value",
        ])
        self.assertEqual(self.rules(text), sorted([
            f"unusedVars@{TOP_SCOPE}", "longFunctions@big", "explicitAny@Box.loose", "explicitAny@Box.loose", "unusedVars@Box.loose",
        ]))
        details = {m["detail"] for m in py_marks.marks_of(text)["marks"] if m["rule"] == "unusedVars"}
        self.assertEqual(details, {"os", "unused"})

    def test_nesting_and_cognitive_complexity(self) -> None:
        nest = "\n".join("    " * (i + 2) + "if a:" for i in range(5)) + "\n" + "    " * 7 + "a += 1\n"
        text = "class Runner:\n    def go(self, a):\n" + nest * 3 + "        return a\n"
        found = self.rules(text)
        self.assertIn("deepNesting@Runner.go", found)
        self.assertIn("cognitiveViolations@Runner.go", found)

    def test_long_file_and_parse_error(self) -> None:
        text = "\n".join(f"v{i} = {i}" for i in range(410))
        self.assertEqual(self.rules(text), [f"longFiles@{FILE_SCOPE}"])
        self.assertEqual(py_marks.marks_of("def ("), {"parseError": True, "functions": [], "marks": []})

    def test_moved_body_keeps_its_hash(self) -> None:
        a = py_marks.marks_of(long_python("big"))["functions"][0]["hash"]
        b = py_marks.marks_of("\n\n# moved\n" + long_python("renamed"))["functions"][0]["hash"]
        self.assertEqual(a, b)
        self.assertNotEqual(a, py_marks.marks_of(long_python("big", 71))["functions"][0]["hash"])


class EndToEnd(unittest.TestCase):
    """Two versions of a file through the real extractors, then the comparison."""

    def write(self, folder: str, name: str, text: str) -> str:
        path = Path(folder) / name
        path.write_text(text, encoding="utf-8")
        return str(path)

    def test_script_file(self) -> None:
        body = "\n".join(f"  total += {i};" for i in range(70))
        old = "export const one = 1;\n"
        new = f"export const one = 1;\nexport function big(total: number) {{\n{body}\n  return total;\n}}\n"
        with tempfile.TemporaryDirectory() as folder, marks.ScriptMarks() as script:
            before = marks.marks_of_file(self.write(folder, "old.ts", old), "src/a.ts", script)
            after = marks.marks_of_file(self.write(folder, "new.ts", new), "src/a.ts", script)
            self.assertIsNone(marks.marks_of_file(self.write(folder, "x.go", "package x"), "x.go", script))
        found = introduced(before, after, set(range(2, 75)))
        self.assertEqual([(r["rule"], r["fn"], r["count"]) for r in found], [("longFunctions", "big", 1)])
        self.assertEqual(state_later(found[0], before), {"remains": 0, "fixed": 0, "deleted": 1, "elsewhere": 0})

    def test_python_file(self) -> None:
        with tempfile.TemporaryDirectory() as folder, marks.ScriptMarks() as script:
            before = marks.marks_of_file(self.write(folder, "old.py", long_python("big", 50)), "a.py", script)
            after = marks.marks_of_file(self.write(folder, "new.py", long_python("big", 70)), "a.py", script)
        found = introduced(before, after, set(range(52, 72)))
        self.assertEqual([(r["rule"], r["fn"]) for r in found], [("longFunctions", "big")])
        self.assertEqual(state_later(found[0], before), {"remains": 0, "fixed": 1, "deleted": 0, "elsewhere": 0})


def run(folder: str, *args: str) -> str:
    done = subprocess.run(["git", "-C", folder, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false", *args], capture_output=True, text=True, check=True)
    return done.stdout.strip()


class GitLayer(unittest.TestCase):
    """A small repository: a commit adds a long function and an unused import, a later one
    moves the function to a new file, a last one shortens it."""

    def commit(self, folder: str, files: dict[str, str | None], message: str) -> str:
        for name, text in files.items():
            path = Path(folder) / name
            if text is None:
                path.unlink()
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
        run(folder, "add", "-A")
        run(folder, "commit", "-q", "-m", message)
        return run(folder, "rev-parse", "HEAD")

    def test_history(self) -> None:
        filler = "\n".join(f"v{i} = {i}" for i in range(30)) + "\n"
        with tempfile.TemporaryDirectory() as folder, marks.ScriptMarks() as script:
            run(folder, "init", "-q")
            self.commit(folder, {"a.py": filler}, "start")
            added = self.commit(folder, {"a.py": "import os\n" + filler + long_python("big")}, "add")
            moved = self.commit(folder, {"a.py": "import os\n" + filler, "b.py": long_python("big")}, "move")
            copied = self.commit(folder, {"c.py": long_python("big")}, "copy")
            fixed = self.commit(folder, {"b.py": long_python("big", 10)}, "shorten")

            records = marks_git.commit_marks(folder, added, script)
            self.assertEqual(sorted((r["path"], r["rule"], r["fn"], r["moved"]) for r in records), [("a.py", "longFunctions", "big", False), ("a.py", "unusedVars", "<top>", False)])
            self.assertEqual([(r["path"], r["moved"]) for r in marks_git.commit_marks(folder, moved, script)], [("b.py", True)])
            self.assertEqual([(r["path"], r["moved"]) for r in marks_git.commit_marks(folder, copied, script)], [("c.py", False)])
            self.assertEqual(marks_git.commit_marks(folder, fixed, script), [])

            long_one = next(r for r in records if r["rule"] == "longFunctions")
            unused = next(r for r in records if r["rule"] == "unusedVars")
            # Its lines are too short to search for, so a move to another file reads as deleted.
            self.assertEqual(marks_git.record_state(folder, added, moved, long_one, script), {"remains": 0, "fixed": 0, "deleted": 1, "elsewhere": 0})
            self.assertEqual(marks_git.record_state(folder, added, fixed, unused, script), {"remains": 1, "fixed": 0, "deleted": 0, "elsewhere": 0})
            in_b = marks_git.commit_marks(folder, moved, script)[0]
            self.assertEqual(marks_git.record_state(folder, moved, copied, in_b, script), {"remains": 1, "fixed": 0, "deleted": 0, "elsewhere": 0})
            self.assertEqual(marks_git.record_state(folder, moved, fixed, in_b, script), {"remains": 0, "fixed": 1, "deleted": 0, "elsewhere": 0})

    def test_renamed_file_is_followed(self) -> None:
        with tempfile.TemporaryDirectory() as folder, marks.ScriptMarks() as script:
            run(folder, "init", "-q")
            self.commit(folder, {"a.py": "x = 1\n"}, "start")
            added = self.commit(folder, {"a.py": "x = 1\n" + long_python("big")}, "add")
            renamed = self.commit(folder, {"a.py": None, "pkg.py": "x = 1\n" + long_python("big")}, "rename")
            removed = self.commit(folder, {"pkg.py": None, "other.py": "y = 2\n"}, "remove")
            record = marks_git.commit_marks(folder, added, script)[0]
            self.assertEqual(marks_git.path_at(folder, added, renamed, "a.py"), "pkg.py")
            self.assertEqual(marks_git.record_state(folder, added, renamed, record, script), {"remains": 1, "fixed": 0, "deleted": 0, "elsewhere": 0})
            self.assertEqual(marks_git.record_state(folder, added, removed, record, script), {"remains": 0, "fixed": 0, "deleted": 1, "elsewhere": 0})

    def test_probes(self) -> None:
        lines = ["x = 1", "    " + "a" * 30, "b" * 26, "b" * 26, "c" * 201, "d" * 40, "e" * 28]
        self.assertEqual(marks_git.probes_of(lines), ["d" * 40, "a" * 30, "e" * 28])
        self.assertEqual(marks_git.holders(".", "HEAD", ["only one"], lambda rev, path: []), [])

    def test_code_is_followed_under_another_name(self) -> None:
        """A function is renamed and edited in one commit, moved to another file and edited
        again, shortened there, and at last removed."""
        with tempfile.TemporaryDirectory() as folder, marks.ScriptMarks() as script:
            run(folder, "init", "-q")
            self.commit(folder, {"a.py": "x = 1\n", "node_modules/pkg/copy.py": wide_python("vendored")}, "start")
            added = self.commit(folder, {"a.py": "x = 1\n" + wide_python("big")}, "add")
            renamed = self.commit(folder, {"a.py": "x = 1\n" + wide_python("large", note=" + 1")}, "rename and edit")
            moved = self.commit(folder, {"a.py": "x = 1\n", "b.py": wide_python("huge", note=" + 2")}, "move and edit")
            short = self.commit(folder, {"b.py": wide_python("huge", 5, 25)}, "shorten")
            gone = self.commit(folder, {"b.py": "y = 2\n"}, "remove")

            record = marks_git.commit_marks(folder, added, script)[0]
            self.assertFalse(record["moved"])
            self.assertEqual([r["moved"] for r in marks_git.commit_marks(folder, renamed, script)], [True])
            self.assertEqual([r["moved"] for r in marks_git.commit_marks(folder, moved, script)], [True])

            state, where = marks_git.locate_later(folder, added, moved, record, script)
            self.assertEqual(state, {"remains": 0, "fixed": 0, "deleted": 0, "elsewhere": 1})
            self.assertEqual((where["via"], where["path"], where["start"]), ("code", "b.py", 1))
            state, where = marks_git.locate_later(folder, added, short, record, script)
            self.assertEqual((state, where["via"]), ({"remains": 0, "fixed": 1, "deleted": 0, "elsewhere": 0}, "code"))
            state, where = marks_git.locate_later(folder, added, gone, record, script)
            self.assertEqual((state, where["via"]), ({"remains": 0, "fixed": 0, "deleted": 1, "elsewhere": 0}, "none"))
            probes = marks_git.function_probes(folder, added, "a.py", record["start"], record["end"])
            self.assertEqual(list(marks_git.probe_hits(folder, moved, probes)), ["b.py"])

    def test_copy_is_new_code_and_a_sibling_is_no_destination(self) -> None:
        with tempfile.TemporaryDirectory() as folder, marks.ScriptMarks() as script:
            run(folder, "init", "-q")
            self.commit(folder, {"a.py": wide_python("big")}, "start")
            copied = self.commit(folder, {"c.py": wide_python("twin", note=" + 1")}, "copy and edit")
            removed = self.commit(folder, {"c.py": "y = 2\n"}, "remove the copy")
            record = marks_git.commit_marks(folder, copied, script)[0]
            self.assertFalse(record["moved"])
            # `big` held the same lines when the copy was made: the copy did not go there.
            self.assertEqual(marks_git.record_state(folder, copied, removed, record, script), {"remains": 0, "fixed": 0, "deleted": 1, "elsewhere": 0})

    def test_mark_moved_out_into_a_helper(self) -> None:
        nest = "    for a in items_of_the_first_collection:\n        for b in items_of_the_second_collection:\n            for c in items_of_the_third_collection:\n                for d in items_of_the_fourth_collection:\n                    for e in items_of_the_fifth_collection:\n                        print(a, b, c, d, e)\n"
        args = "(items_of_the_first_collection, items_of_the_second_collection, items_of_the_third_collection, items_of_the_fourth_collection, items_of_the_fifth_collection)"
        with tempfile.TemporaryDirectory() as folder, marks.ScriptMarks() as script:
            run(folder, "init", "-q")
            self.commit(folder, {"a.py": "x = 1\n"}, "start")
            added = self.commit(folder, {"a.py": f"def work{args}:\n{nest}"}, "add")
            split = self.commit(folder, {"a.py": f"def work{args}:\n    helper{args}\n\n\ndef helper{args}:\n{nest}"}, "extract")
            flat = self.commit(folder, {"a.py": f"def work{args}:\n    helper{args}\n\n\ndef helper{args}:\n    print(1)\n"}, "flatten")
            record = next(r for r in marks_git.commit_marks(folder, added, script) if r["rule"] == "deepNesting")
            self.assertEqual(marks_git.record_state(folder, added, split, record, script), {"remains": 0, "fixed": 0, "deleted": 0, "elsewhere": 1})
            self.assertEqual(marks_git.record_state(folder, added, flat, record, script), {"remains": 0, "fixed": 1, "deleted": 0, "elsewhere": 0})
            self.assertEqual([r for r in marks_git.commit_marks(folder, split, script) if r["rule"] == "deepNesting" and not r["moved"]], [])

    def test_positional_name_is_checked_against_the_code(self) -> None:
        def callback(tag: str) -> str:
            return f"  run(() => {{\n    const value_of_{tag}: any = load_the_{tag}_configuration();\n    return normalise_the_{tag}_configuration(value_of_{tag});\n  }});\n"
        def typed(tag: str) -> str:
            return callback(tag).replace(": any", ": Settings")
        with tempfile.TemporaryDirectory() as folder, marks.ScriptMarks() as script:
            run(folder, "init", "-q")
            self.commit(folder, {"a.ts": "export function main() {\n" + typed("first") + "}\n"}, "start")
            added = self.commit(folder, {"a.ts": "export function main() {\n" + typed("first") + callback("second") + "}\n"}, "add a second callback")
            shifted = self.commit(folder, {"a.ts": "export function main() {\n" + typed("zeroth") + typed("first") + callback("second") + "}\n"}, "add one in front")
            record = next(r for r in marks_git.commit_marks(folder, added, script) if r["rule"] == "explicitAny")
            self.assertEqual(record["fn"], "main.run()#2")
            state, where = marks_git.locate_later(folder, added, shifted, record, script)
            self.assertEqual((state, where["via"], where["start"]), ({"remains": 0, "fixed": 0, "deleted": 0, "elsewhere": 1}, "code", 10))

    def test_own_name_alone_in_the_file(self) -> None:
        with tempfile.TemporaryDirectory() as folder, marks.ScriptMarks() as script:
            run(folder, "init", "-q")
            self.commit(folder, {"a.py": "x = 1\n"}, "start")
            added = self.commit(folder, {"a.py": "class A:\n    def f(self):\n        left = 1\n        return 2\n"}, "add")
            scoped = self.commit(folder, {"a.py": "class B:\n    def f(self):\n        left = 1\n        return 3\n"}, "rename the class")
            record = next(r for r in marks_git.commit_marks(folder, added, script) if r["rule"] == "unusedVars")
            state, where = marks_git.locate_later(folder, added, scoped, record, script)
            self.assertEqual((state, where["via"]), ({"remains": 1, "fixed": 0, "deleted": 0, "elsewhere": 0}, "local"))


if __name__ == "__main__":
    unittest.main()
