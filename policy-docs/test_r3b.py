"""Tests for R3 B parsing and for combining the two labellers."""
import unittest

from r3b_analyze import combine
from r3b_run import parse_labels, parse_screen, second_person, thread_text, title_has

YES = dict.fromkeys(("concluded", "document", "agent_file", "automation", "ban", "manual"), "yes")
NO = dict.fromkeys(YES, "no")


class ParseTest(unittest.TestCase):
    def test_screen_lines(self):
        found = parse_screen("1 | relevant\n2 | not relevant\n**3** | Relevant\n9 | relevant\nnoise", 3)
        self.assertEqual(found, {1: "yes", 2: "no", 3: "yes"})

    def test_labels(self):
        reply = 'Here: {"concluded": "Yes", "document": "yes", "agent_file": "no", "automation": "no", "ban": "no", "manual": "no", "evidence": "We  merged it."}'
        parsed = parse_labels(reply)
        self.assertEqual((parsed["concluded"], parsed["agent_file"], parsed["evidence"]), ("yes", "no", "We merged it."))
        self.assertIsNone(parse_labels('{"concluded": "maybe"}'))
        self.assertIsNone(parse_labels("no json"))

    def test_thread_text_and_second_person(self):
        posts = [("ann", "x" * 30_000), ("ann", "y" * 30_000), ("bob", "the end")]
        text = thread_text("issue", "AI slop", "closed (completed)", posts, ["- Add AI policy (merged)"])
        self.assertLess(len(text), 41_000)
        self.assertIn("middle of the thread left out", text)
        self.assertTrue(text.rstrip().endswith("the end"))
        self.assertTrue(second_person(posts))
        self.assertFalse(second_person(posts[:2]))
        self.assertTrue(title_has("Policy on AI-Generated PRs", "AI-generated"))


class CombineTest(unittest.TestCase):
    def test_documents_need_both_and_automation_either(self):
        one = {**NO, "concluded": "yes", "document": "yes", "automation": "yes"}
        other = {**NO, "concluded": "yes"}
        self.assertEqual(combine(one, other), {"concluded": True, "document": False, "agent_file": False,
                                               "automation": True, "ban": False, "manual": False})
        self.assertTrue(all(combine(YES, YES).values()))


if __name__ == "__main__":
    unittest.main()
