"""Tests for R4b counting and event selection."""
import unittest
from datetime import date

from r4b_dates import rule_line
from r4b_measure import MARK, count_log, events, language_of, who_of

PATTERNS = [{"pattern": "ts_any", "languages": "ts", "regex": r"(:\s*any\b|\bas\s+any\b)"},
            {"pattern": "js_foreach", "languages": "ts+js", "regex": r"\.forEach\("}]


def commit(sha, day, author, message, diff):
    return f"{MARK}{sha}\x02{day}T10:00:00+00:00\x02{author}\n{message}\x03\n{diff}"


DIFF = ("diff --git a/src/a.ts b/src/a.ts\nnew file mode 100644\n--- /dev/null\n+++ b/src/a.ts\n@@ -0,0 +1,3 @@\n"
        "+const x: any = 1;\n+\n+list.forEach((y) => y);\n"
        "diff --git a/dist/b.js b/dist/b.js\n--- a/dist/b.js\n+++ b/dist/b.js\n@@ -1 +1 @@\n+list.forEach(z);\n"
        "diff --git a/c.js b/c.js\n--- a/c.js\n+++ b/c.js\n@@ -1 +1 @@\n-old.forEach(q);\n+const value: any = 2;\n")


class CountTest(unittest.TestCase):
    def test_counts_by_window_and_author(self):
        log = (commit("a1", "2026-03-01", "Dev <d@x.io>", "feat", DIFF)
               + commit("a2", "2026-05-20", "Dev <d@x.io>", "fix\n\nCo-authored-by: Claude <noreply@anthropic.com>", DIFF)
               + commit("a3", "2026-04-01", "Dev <d@x.io>", "the event day itself", DIFF)
               + commit("a4", "2026-03-02", "dependabot[bot] <b@x.io>", "bump", DIFF)
               + commit("a5", "2026-03-03", "Dev <d@x.io>", "boundary", DIFF))
        counts = count_log(log, date(2026, 4, 1), PATTERNS, {"a5"}, 2)
        self.assertEqual(counts[("before", "human", "lines:ts")], 2)
        self.assertEqual(counts[("before", "human", "lines:js")], 1)
        self.assertEqual(counts[("before", "human", "match:ts_any")], 1)  # the .js line is outside the pattern's language
        self.assertEqual(counts[("before", "human", "match:js_foreach")], 1)
        self.assertEqual(counts[("after", "agent", "match:ts_any")], 1)
        self.assertEqual(counts[("before", "human", "new_files")], 1)
        self.assertEqual(counts[("before", "human", "new_files_over")], 1)
        self.assertEqual(sum(v for k, v in counts.items() if k[2] == "lines:ts"), 4)

    def test_paths_and_authors(self):
        self.assertEqual(language_of("src/a.tsx"), "ts")
        self.assertIsNone(language_of("node_modules/x/a.js"))
        self.assertIsNone(language_of("types/a.d.ts"))
        self.assertIsNone(who_of("renovate[bot] <r@x.io>", ""))
        self.assertEqual(who_of("Dev <d@x.io>", "x\n\n🤖 Generated with [Claude Code](https://claude.com/claude-code)"), "agent")
        self.assertEqual(who_of("Dev <d@x.io>", "plain"), "human")

    def test_event_is_the_day_with_most_rules(self):
        rules = [{"rule": str(n), "repo": "o/r", "pattern": "ts_any", "file_length_limit": ""} for n in (1, 2, 3)]
        dates = [{"rule": "1", "date": "2026-02-01", "note": ""}, {"rule": "2", "date": "2026-03-01", "note": ""},
                 {"rule": "3", "date": "2026-03-01", "note": ""}]
        found = events(rules, dates, {"o/r": "2026-11-01T00:00:00+00:00"})["o/r"]
        self.assertEqual((found["day"], [r["rule"] for r in found["rules"]], found["status"]), (date(2026, 3, 1), ["2", "3"], "ok"))
        late = events(rules[:1], [{"rule": "1", "date": "2026-09-01", "note": ""}], {"o/r": "2026-11-01T00:00:00+00:00"})["o/r"]
        self.assertEqual(late["status"], "after_window_incomplete")

    def test_rule_line(self):
        self.assertEqual(rule_line("Avoid using the `any` type", "# Rules\n- **Avoid using the `any` type** always\n"),
                         "- **Avoid using the `any` type** always")
        self.assertIsNone(rule_line("Something else entirely", "# Rules\n- one\n"))


if __name__ == "__main__":
    unittest.main()
