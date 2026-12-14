"""Tests for the R2 labeller's parsing and quote check."""
import json
import unittest

from r2_classify import build_prompt, pack, parse_reply, quote_in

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


if __name__ == "__main__":
    unittest.main()
