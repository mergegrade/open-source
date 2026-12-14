"""Tests for the R1 path rules and the interval used in the verdict."""
import unittest

from r1_analyze import wilson
from r1_detect import classify


class DetectTest(unittest.TestCase):
    def test_agent_files_at_root(self):
        self.assertEqual(classify("AGENTS.md"), ("agent", "agents_md", "root"))
        self.assertEqual(classify("CLAUDE.md"), ("agent", "claude_md", "root"))
        self.assertEqual(classify(".cursor/rules/style.mdc"), ("agent", "cursor", "root"))
        self.assertEqual(classify(".github/copilot-instructions.md"), ("agent", "copilot", "root"))
        self.assertEqual(classify(".github/instructions/ts.instructions.md"), ("agent", "copilot", "root"))
        self.assertEqual(classify(".clinerules/01-style.md"), ("agent", "cline_roo", "root"))
        self.assertEqual(classify(".kiro/steering/tech.md"), ("agent", "kiro", "root"))

    def test_agent_files_nested_and_excluded(self):
        self.assertEqual(classify("packages/core/AGENTS.md"), ("agent", "agents_md", "nested"))
        self.assertEqual(classify("examples/demo/AGENTS.md")[2], "excluded")
        self.assertEqual(classify("src/templates/CLAUDE.md")[2], "excluded")

    def test_policy_documents(self):
        self.assertEqual(classify("CONTRIBUTING.md"), ("policy", "contributing", "root"))
        self.assertEqual(classify(".github/CONTRIBUTING.rst"), ("policy", "contributing", "root"))
        self.assertEqual(classify("docs/contributing.md"), ("policy", "contributing", "root"))
        self.assertEqual(classify("docs/dev/contributing.md"), ("policy", "contributing", "nested"))
        self.assertEqual(classify("docs/STYLE_GUIDE.md"), ("policy", "style_guide", "root"))
        self.assertEqual(classify("CODING_STANDARDS.md"), ("policy", "style_guide", "root"))
        self.assertEqual(classify("AI_POLICY.md"), ("policy", "ai_policy", "root"))
        self.assertEqual(classify("docs/llm-usage.md"), ("policy", "ai_policy", "root"))
        self.assertEqual(classify(".github/PULL_REQUEST_TEMPLATE.md"), ("policy", "pr_template", "root"))
        self.assertEqual(classify(".github/PULL_REQUEST_TEMPLATE/bug.md"), ("policy", "pr_template", "root"))

    def test_other_files(self):
        for path in ("README.md", "src/style.css", "docs/style.png", "src/ai.ts", "contributing.py", "docs/email.md"):
            self.assertIsNone(classify(path), path)


class WilsonTest(unittest.TestCase):
    def test_known_value(self):
        low, high = wilson(150, 600)
        self.assertAlmostEqual(low, 0.2170, places=3)
        self.assertAlmostEqual(high, 0.2862, places=3)

    def test_empty(self):
        self.assertEqual(wilson(0, 0), (0.0, 0.0))


if __name__ == "__main__":
    unittest.main()
