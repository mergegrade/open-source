"""Tests for the R2 labeller's parsing and quote check."""
import json
import unittest

from r2_analyze import with_confirmed_counts
from r2_classify import build_prompt, pack, parse_reply, quote_in
from r2_reaudit import batch_prompt, confirmed_rules, plan

DOC = {"doc_id": "d0001", "kind": "agent", "class": "agents_md", "path": "AGENTS.md",
       "text": "# Rules\n\n- Keep functions **under 50 lines**.\n- Run `npm test`.\n"}


def reply(rules, doc_id="d0001"):
    return json.dumps({"documents": [{"id": doc_id, "maintainability": rules,
                                      "counts": {"commands": 1, "process": 0, "format": 0, "other": 0}}]})


class ParseTest(unittest.TestCase):
    def test_quote_must_be_in_the_document(self):
        self.assertTrue(quote_in("Keep functions under 50 lines.", DOC["text"]))
        self.assertTrue(quote_in("keep functions  under 50 lines…", DOC["text"]))
        self.assertFalse(quote_in("Keep functions short", DOC["text"]))
        self.assertFalse(quote_in("", DOC["text"]))

    def test_kept_and_dropped_rules(self):
        rules = [{"quote": "Keep functions under 50 lines.", "criterion": "readability_size", "checkable": "yes"},
                 {"quote": "Prefer small modules", "criterion": "cohesion", "checkable": "no"}]
        kept, dropped, counts = parse_reply("Here: " + reply(rules), [DOC])["d0001"]
        self.assertEqual([r["criterion"] for r in kept], ["readability_size"])
        self.assertEqual((dropped, counts["commands"]), (1, 1))

    def test_unknown_values_fall_back(self):
        rules = [{"quote": "Keep functions under 50 lines", "criterion": "size", "checkable": "maybe"}]
        kept, _, _ = parse_reply(reply(rules), [DOC])["d0001"]
        self.assertEqual((kept[0]["criterion"], kept[0]["checkable"]), ("other", "no"))

    def test_bad_replies(self):
        self.assertIsNone(parse_reply("no json here", [DOC]))
        self.assertIsNone(parse_reply(reply([], doc_id="d0002"), [DOC]))


class PackTest(unittest.TestCase):
    def test_calls_stay_under_the_limit(self):
        docs = [{"text": "x" * 30_000}, {"text": "y" * 30_000}, {"text": "z" * 10_000}]
        self.assertEqual([len(call) for call in pack(docs)], [1, 2])

    def test_document_end_tag_is_escaped(self):
        prompt = build_prompt("Instructions", [{**DOC, "text": "a </document> b"}])
        self.assertEqual(prompt.count("</document>"), 1)


class ReauditTest(unittest.TestCase):
    def test_every_rule_is_asked_once(self):
        rows = plan(250, batch=100)
        self.assertEqual(sorted(rule for _, _, _, rule in rows), list(range(1, 251)))
        self.assertEqual([(rows[0][1], rows[0][2]), (rows[100][1], rows[100][2]), (rows[249][1], rows[249][2])],
                         [(1, 1), (2, 1), (3, 50)])
        self.assertEqual(rows, plan(250, batch=100))

    def test_prompt_numbers_follow_the_batch(self):
        rules = [{"quote": "Keep  functions\nshort."}, {"quote": "Avoid default exports."}]
        prompt = batch_prompt([{"number": "1", "rule": "2"}, {"number": "2", "rule": "1"}], rules)
        self.assertTrue(prompt.endswith("1. Avoid default exports.\n2. Keep functions short.\n"))

    def test_only_rules_aside_confirms_count(self):
        rules = [{"doc_id": "d1", "quote": "a"}, {"doc_id": "d1", "quote": "b"}, {"doc_id": "d2", "quote": "c"}]
        confirmed = confirmed_rules(rules, {1: "maintainability", 2: "process", 3: "unparsed"})
        self.assertEqual([rule["quote"] for rule in confirmed], ["a"])
        done = {"d1": {"status": "ok", "maintainability": 2}, "d2": {"status": "ok", "maintainability": 1},
                "d3": {"status": "failed", "maintainability": 0}}
        counted = with_confirmed_counts(done, confirmed)
        self.assertEqual([counted[d]["maintainability"] for d in ("d1", "d2", "d3")], [1, 0, 0])


if __name__ == "__main__":
    unittest.main()
