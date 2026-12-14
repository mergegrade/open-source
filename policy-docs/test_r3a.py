"""Tests for the R3 A rules."""
import unittest

from r3a_detect import file_evidence, level_of, strip_comments, workflow_evidence


def rules(text):
    return {rule for rule, _, _ in workflow_evidence(text)}


class WorkflowTest(unittest.TestCase):
    def test_level_one(self):
        self.assertEqual(rules("    - run: pnpm lint\n"), {"1"})
        self.assertEqual(rules("    - run: npx eslint .\n"), {"1"})
        self.assertEqual(rules("    - run: uv run mypy src\n"), {"1"})
        self.assertEqual(rules("    - run: pytest --format=json\n"), set())

    def test_gates_and_review(self):
        self.assertEqual(rules("    - uses: SonarSource/sonarqube-scan-action@v5\n"), {"2a"})
        self.assertEqual(rules("    - uses: codecov/codecov-action@v5\n"), {"2b"})
        self.assertEqual(rules("    - uses: anthropics/claude-code-action@v1\n"), {"3"})
        self.assertEqual(rules("    - uses: github/codeql-action/init@v3\n"), {"security"})

    def test_comments_do_not_count(self):
        self.assertEqual(rules("# eslint used to run here\n    - run: echo hi  # codecov later\n"), set())
        self.assertNotIn("eslint", strip_comments("# eslint\nname: ci"))


class FileTest(unittest.TestCase):
    def test_config_files(self):
        found = dict(file_evidence([".coderabbit.yaml", "sonar-project.properties", ".qlty/qlty.toml",
                                    "codecov.yml", ".pre-commit-config.yaml", "src/codecov.yml"]))
        self.assertEqual(found, {"3": ".coderabbit.yaml", "2a": ".qlty/qlty.toml", "2b": "codecov.yml",
                                 "1": ".pre-commit-config.yaml"})

    def test_levels(self):
        self.assertEqual(level_of({"1", "2b"}), 2)
        self.assertEqual(level_of({"1", "2b"}, with_coverage=False), 1)
        self.assertEqual(level_of({"3", "1"}), 3)
        self.assertEqual(level_of({"security"}), 0)


if __name__ == "__main__":
    unittest.main()
