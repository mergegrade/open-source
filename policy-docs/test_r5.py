import unittest

import r5_analyze as an
import r5_docs as docs
import r5_measure as measure
import r5_tasks as tasks


class DocsTest(unittest.TestCase):
    TEXT = "# Rules\n\n- Never use `any`; prefer **unknown** and narrow it.\n- Keep functions short:\n  no more than 40 lines each.\n- Run `npm test` before a PR.\n"

    def test_rule_on_one_line_is_found_through_markdown_marks(self):
        lines = self.TEXT.splitlines()
        self.assertEqual(docs.rule_line_indexes("Never use any; prefer unknown and narrow it.", lines), [2])

    def test_wrapped_rule_takes_the_lines_it_runs_over(self):
        lines = self.TEXT.splitlines()
        self.assertEqual(docs.rule_line_indexes("Keep functions short: no more than 40 lines each.", lines), [3, 4])

    def test_a_list_item_goes_with_its_indented_continuation(self):
        lines = ["- Throw `AppError` for expected failures. If the cause is a broken precondition (e.g. a", "  missing flag), say which one.",
                 "  - A nested item is its own rule.", "- Next rule."]
        self.assertEqual(docs.rule_line_indexes("Throw AppError for expected failures. If the cause is a broken precondition (e.g. a…", lines), [0, 1])

    def test_unknown_rule_matches_nothing(self):
        self.assertEqual(docs.rule_line_indexes("Prefer composition over inheritance in services.", self.TEXT.splitlines()), [])

    def test_strip_rules_deletes_only_the_matched_lines(self):
        kept, removed, matched = docs.strip_rules(self.TEXT, ["Never use any; prefer unknown and narrow it.", "No such rule in this text at all."])
        self.assertEqual(removed, 1)
        self.assertEqual(matched, [0])
        self.assertNotIn("any", kept)
        self.assertIn("Run `npm test` before a PR.", kept)
        self.assertTrue(kept.endswith("\n"))

    def test_imports_cover_files_claude_code_does_not_read(self):
        texts = {"AGENTS.md": "a", "CLAUDE.md": "@AGENTS.md\n", ".cursor/rules/x.mdc": "c", ".claude/rules/y.md": "d", "GEMINI.md": "g"}
        self.assertEqual(docs.imports_needed("@AGENTS.md\n", texts), [".cursor/rules/x.mdc", "GEMINI.md"])

    def test_a_copy_of_claude_md_is_not_imported(self):
        self.assertEqual(docs.imports_needed("same", {"AGENTS.md": "same", "CLAUDE.md": "same"}), [])

    def test_without_claude_md_every_agent_file_is_imported(self):
        self.assertEqual(docs.imports_needed(None, {"AGENTS.md": "a"}), ["AGENTS.md"])
        self.assertEqual(docs.with_imports(None, ["AGENTS.md"]), f"{docs.IMPORT_NOTE}\n@AGENTS.md\n")

    def test_with_imports_keeps_the_existing_text(self):
        self.assertEqual(docs.with_imports("Hello\n", []), "Hello\n")
        self.assertTrue(docs.with_imports("Hello\n", ["GEMINI.md"]).startswith("Hello\n\n"))

    def test_judged_rules_drop_repeats_and_cap_at_thirty(self):
        quotes = {n: f"Rule number {n}" for n in range(1, 41)}
        quotes[41] = "rule  number 1"
        chosen = docs.judged_rules("T01", quotes, quotes)
        self.assertEqual(len(chosen), 30)
        self.assertEqual(chosen, sorted(chosen))
        self.assertEqual(chosen, docs.judged_rules("T01", quotes, quotes))
        self.assertEqual(docs.judged_rules("T01", [1, 41], quotes), [1])


def changed(path, added=30, deleted=0, status="M"):
    return {"path": path, "side": tasks.side_of(path), "status": status, "added": added, "deleted": deleted}


class TasksTest(unittest.TestCase):
    def commit(self, files, body="feat: add retry to the uploader (#12)", parents=("p",), author="Ann <ann@example.com>"):
        return {"sha": "s", "parents": list(parents), "author": author, "when": "2026-12-01T00:00:00+00:00", "body": body, "files": files}

    def test_sides(self):
        self.assertEqual(tasks.side_of("src/upload.ts"), "source")
        self.assertEqual(tasks.side_of("src/upload.test.ts"), "test")
        self.assertEqual(tasks.side_of("tests/test_upload.py"), "test")
        self.assertEqual(tasks.side_of("tests/data/sample.json"), "support")
        self.assertEqual(tasks.side_of("src/__snapshots__/a.snap"), "support")
        self.assertEqual(tasks.side_of("e2e/login.spec.ts"), "heavy")
        self.assertEqual(tasks.side_of("package.json"), "blocked")
        self.assertEqual(tasks.side_of("AGENTS.md"), "blocked")
        self.assertEqual(tasks.side_of("docs/guide.md"), "prose")
        self.assertEqual(tasks.side_of("src/styles.css"), "other")

    def test_a_small_change_with_tests_is_a_candidate(self):
        self.assertIsNone(tasks.why_not(self.commit([changed("src/upload.ts"), changed("src/upload.test.ts", 25), changed("docs/guide.md", 3)])))

    def test_merge_commits_count_against_their_first_parent(self):
        files = [changed("src/upload.ts"), changed("src/upload.test.ts", 25)]
        body = "Merge pull request #7 from ann/retry\n\nAdd retry to the uploader"
        self.assertIsNone(tasks.why_not(self.commit(files, body=body, parents=("a", "b"))))
        self.assertEqual(tasks.message_of(body), "Add retry to the uploader")

    def test_reasons_a_commit_is_left_out(self):
        source, test = changed("src/upload.ts"), changed("src/upload.test.ts", 25)
        self.assertEqual(tasks.why_not(self.commit([source, test, changed("package.json", 1)])), "blocked")
        self.assertEqual(tasks.why_not(self.commit([source, test, changed("src/styles.css", 1)])), "other")
        self.assertEqual(tasks.why_not(self.commit([source])), "tests")
        self.assertEqual(tasks.why_not(self.commit([changed("src/upload.ts", 500), test])), "source size")
        self.assertEqual(tasks.why_not(self.commit([changed("src/upload.ts", status="D"), test])), "deleted or renamed file")
        self.assertEqual(tasks.why_not(self.commit([source, test], author="dependabot[bot] <x@y>")), "bot author")
        self.assertEqual(tasks.why_not(self.commit([source, test], body="Revert \"feat: add retry to the uploader\"")), "message")
        self.assertEqual(tasks.why_not(self.commit([source, test], parents=())), "root or octopus commit")

    def test_message_drops_trailers(self):
        body = "fix: keep the cursor in view\n\nLong explanation.\n\nCo-authored-by: Bo <bo@example.com>\nSigned-off-by: Ann <ann@example.com>\n"
        self.assertEqual(tasks.message_of(body), "fix: keep the cursor in view\n\nLong explanation.")

    def test_parse_log_reads_status_and_line_counts(self):
        text = (f"{tasks.MARK}abc{tasks.FIELD}p1{tasks.FIELD}Ann{tasks.FIELD}ann@example.com{tasks.FIELD}2026-12-01T00:00:00+00:00{tasks.FIELD}feat: x{tasks.END}\n"
                ":100644 100644 111 222 M\tsrc/a.ts\n:000000 100644 000 333 A\tsrc/a.test.ts\n12\t3\tsrc/a.ts\n40\t0\tsrc/a.test.ts\n")
        commit = tasks.parse_log(text)[0]
        self.assertEqual(commit["parents"], ["p1"])
        self.assertEqual([(f["path"], f["status"], f["added"], f["side"]) for f in commit["files"]],
                         [("src/a.ts", "M", 12, "source"), ("src/a.test.ts", "A", 40, "test")])

    def test_run_order_holds_every_task_twice_and_repeats(self):
        order = tasks.run_order(["T01", "T02", "T03"])
        self.assertEqual(len(order), 6)
        self.assertEqual({(r["task"], r["condition"]) for r in order}, {(t, c) for t in ("T01", "T02", "T03") for c in ("with", "without")})
        self.assertEqual(order, tasks.run_order(["T03", "T01", "T02"]))


class MeasureTest(unittest.TestCase):
    DIFF = ("diff --git a/src/a.ts b/src/a.ts\n--- a/src/a.ts\n+++ b/src/a.ts\n@@ -1 +1,3 @@\n-const a = 1;\n"
            "+const a: any = 1;\n+const b = a as any;\n+\ndiff --git a/README.md b/README.md\n+++ b/README.md\n+any text\n")

    def test_pattern_counts_use_added_code_lines_only(self):
        patterns = [{"pattern": "ts_any", "languages": "ts", "regex": r"(:\s*any\b|\bas\s+any\b)"}]
        self.assertEqual(measure.pattern_counts(self.DIFF, patterns), (2, {"ts_any": 2}))

    def test_parse_violations(self):
        reply = 'Here you go:\n{"violations": [{"rule": 2, "evidence": "const a: any = 1;"}, {"rule": 9, "evidence": "x"}, {"rule": "2", "evidence": "again"}]}'
        self.assertEqual(measure.parse_violations(reply, 5), {2: "const a: any = 1;"})
        self.assertEqual(measure.parse_violations('{"violations": []}', 5), {})
        self.assertIsNone(measure.parse_violations("no json", 5))
        self.assertIsNone(measure.parse_violations('{"violations": [{"rule": "two"}]}', 5))

    def test_prompt_numbers_the_rules_and_cuts_the_diff(self):
        prompt = measure.judge_prompt("INSTRUCTIONS", ["First\nrule", "Second rule"], "x" * (measure.MAX_DIFF + 10))
        self.assertIn("1. First rule\n2. Second rule", prompt)
        self.assertEqual(prompt.count("x"), measure.MAX_DIFF)

    def test_reading_order_hides_task_order_and_repeats(self):
        runs = [{"task": t, "condition": c} for t in ("T01", "T02", "T03", "T04") for c in ("with", "without")]
        order = measure.reading_order(runs)
        self.assertEqual([r["item"] for r in order], list(range(1, 9)))
        self.assertEqual(order, measure.reading_order(list(reversed(runs))))
        self.assertNotEqual([(r["task"], r["condition"]) for r in order], [(r["task"], r["condition"]) for r in runs])


def pair(repo, with_count, without_count, tests_with=1.0, tests_without=1.0):
    side = lambda count, tests: {"both": count, "tests_ok": tests}
    return {"task": "t", "repo": repo, "with": side(with_count, tests_with), "without": side(without_count, tests_without)}


class AnalyzeTest(unittest.TestCase):
    def test_judged_keeps_read_items_with_no_violation(self):
        rows = [{"item": "1", "rule": "", "evidence": "", "status": "ok"}, {"item": "2", "rule": "", "evidence": "", "status": "ok"},
                {"item": "2", "rule": "4", "evidence": "x", "status": "ok"}, {"item": "3", "rule": "", "evidence": "", "status": "failed"}]
        self.assertEqual(an.judged(rows), {"1": set(), "2": {4}})

    def test_reduction(self):
        self.assertAlmostEqual(an.reduction([pair("a", 1, 2), pair("b", 2, 4)]), 0.5)
        self.assertIsNone(an.reduction([pair("a", 1, 0)]))

    def test_clear_drop_in_every_repository_is_effective(self):
        pairs = [pair(repo, 0 if i % 2 else 1, 2) for repo in "abcde" for i in range(5)]
        name, facts = an.verdict(pairs)
        self.assertEqual(name, "effective")
        self.assertGreater(facts["low"], 0)
        self.assertGreater(facts["leave_one_out"], 0)

    def test_too_few_pairs_or_violations_gives_no_verdict(self):
        self.assertEqual(an.verdict([pair("a", 0, 2)] * 10)[0], "none")
        self.assertEqual(an.verdict([pair(repo, 0, 0) for repo in "abcd" for _ in range(6)])[0], "none")

    def test_no_difference_is_not_shown(self):
        pairs = [pair(repo, 2, 2) for repo in "abcde" for _ in range(5)]
        self.assertEqual(an.verdict(pairs)[0], "not shown")

    def test_one_repository_carrying_the_drop_is_not_shown(self):
        pairs = [pair("a", 0, 6) for _ in range(5)] + [pair(repo, 1, 1) for repo in "bcde" for _ in range(5)]
        name, facts = an.verdict(pairs)
        self.assertEqual(facts["leave_one_out_repo"], "a")
        self.assertEqual(name, "not shown")

    def test_fewer_violations_with_failing_tests_is_named(self):
        pairs = [pair(repo, 0 if i % 2 else 1, 2, tests_with=0.0 if i < 2 else 1.0) for repo in "abcde" for i in range(5)]
        self.assertEqual(an.verdict(pairs)[0], "fewer violations, tests pass less often")


if __name__ == "__main__":
    unittest.main()
