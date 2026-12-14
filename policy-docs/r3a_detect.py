"""Rules for R3 A: which automated means a repository's tree and workflows show.

The rules are fixed by PREREGISTRATION-R2-R3A.md; change them only with an amendment.
"""
import re

RUNNERS = r"(run|npm|pnpm|yarn|bun|make|just|tox|nox|hatch|uv|poe|task|turbo|nx)"
WORKFLOW_RULES = {
    "1": re.compile(
        r"\b(eslint|prettier|biome|oxlint|stylelint|ruff|flake8|pylint|black|isort|mypy|pyright|pyrefly|tsc"
        r"|type-?check|super-linter|reviewdog|pre-commit)\b"
        r"|\b" + RUNNERS + r"\b[^\n]*(?<![-=\w])(lint|format|fmt)\b", re.I),
    "2a": re.compile(
        r"sonar(source|cloud|qube)|sonar-scanner|codeclimate|\bqlty\b|codacy|deepsource|codescene"
        r"|\bjscpd\b|\bradon\b|\bxenon\b|\blizard\b|mergegrade", re.I),
    "2b": re.compile(r"codecov|coveralls|cov-fail-under|fail[_-]under|coverage[-_ ]?threshold", re.I),
    "3": re.compile(
        r"anthropics/claude-code|openai/codex-action|run-gemini-cli|copilot[- ]?(code[- ]?)?review|pr-agent"
        r"|coderabbit|sourcery-ai|cursor-agent|greptile", re.I),
    "security": re.compile(r"codeql|semgrep|\bsnyk\b|\bbandit\b|\btrivy\b", re.I),
}
FILE_RULES = {
    "1": (".pre-commit-config.yaml", ".pre-commit-config.yml"),
    "2a": ("sonar-project.properties", ".sonarcloud.properties", ".codeclimate.yml", ".codeclimate.json",
           ".qlty/", ".codacy.yml", ".codacy.yaml", ".codacy/", ".deepsource.toml", ".codescene/",
           ".scrutinizer.yml", ".jscpd.json", ".mergegrade/"),
    "2b": ("codecov.yml", ".codecov.yml", "codecov.yaml", ".codecov.yaml", ".github/codecov.yml",
           ".github/codecov.yaml", ".coveralls.yml"),
    "3": (".coderabbit.yaml", ".coderabbit.yml", ".cursor/bugbot.md", "greptile.json", ".greptile/",
          ".sourcery.yaml", ".pr_agent.toml", ".ellipsis.yaml", "ellipsis.yaml", ".korbit/"),
}


def strip_comments(text):
    """Drop YAML comments so a tool named only in a comment is not counted."""
    kept = []
    for line in text.splitlines():
        if line.lstrip().startswith("#"):
            continue
        kept.append(re.sub(r"\s#.*$", "", line))
    return "\n".join(kept)


def file_evidence(paths):
    """Yield (rule, path) for config files at the repository root (or the listed directories)."""
    for path in paths:
        low = path.lower()
        for rule, names in FILE_RULES.items():
            for name in names:
                if low == name or (name.endswith("/") and low.startswith(name)):
                    yield rule, path
                    break


def workflow_evidence(text):
    """Yield (rule, matched term, line) for the first match of each rule in one workflow."""
    clean = strip_comments(text)
    for rule, pattern in WORKFLOW_RULES.items():
        found = pattern.search(clean)
        if found:
            start = clean.rfind("\n", 0, found.start()) + 1
            end = clean.find("\n", found.end())
            line = clean[start:end if end != -1 else len(clean)].strip()
            yield rule, found.group(0), line[:160]


def level_of(rules, with_coverage=True):
    """Highest level among the rule names found."""
    if "3" in rules:
        return 3
    if "2a" in rules or (with_coverage and "2b" in rules):
        return 2
    return 1 if "1" in rules else 0
