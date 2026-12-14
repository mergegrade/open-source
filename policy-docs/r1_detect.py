"""Path rules for R1: which files are agent instruction files or policy documents.

The rules are fixed by PREREGISTRATION-R1-R4A.md; change them only with an amendment.
"""
import re

EXCLUDED_SEGMENTS = {
    "node_modules", "vendor", "vendors", "third_party", "fixture", "fixtures", "__fixtures__",
    "testdata", "example", "examples", "sample", "samples", "template", "templates",
    "snapshot", "snapshots", "dist", "build",
}
TOOL_DIRS = (".github/", ".cursor/", ".claude/", ".windsurf/", ".clinerules/", ".roo/", ".junie/", ".kiro/")
DOC_DIRS = {"", ".github", "docs", "doc"}
TEXT_EXT = {"", ".md", ".rst", ".txt", ".adoc", ".mdx"}

STYLE_NAME = re.compile(
    r"^(style|style[-_ ]?guide|coding[-_ ]?(style|standards?|conventions?|guidelines?)"
    r"|code[-_ ]?style|code[-_ ]?conventions|conventions)$"
)
AI_POLICY_NAME = re.compile(
    r"(^|[-_.])(ai|genai|gen[-_]ai|llm)[-_.]?(policy|policies|usage|use|contributions?|guidelines?|disclosure)$"
)


def split_name(path):
    """Return (directory, lowercase stem, lowercase extension) of a path."""
    directory, _, base = path.rpartition("/")
    base = base.lower()
    dot = base.rfind(".")
    if dot <= 0:
        return directory, base, ""
    return directory, base[:dot], base[dot:]


def is_excluded(path):
    return any(segment.lower() in EXCLUDED_SEGMENTS for segment in path.split("/")[:-1])


def agent_class(path):
    """The agent-instruction class of a path, or None."""
    low = path.lower()
    base = low.rsplit("/", 1)[-1]
    if base in ("agents.md", "agent.md"):
        return "agents_md"
    if base in ("claude.md", "claude.local.md") or "/.claude/rules/" in "/" + low:
        return "claude_md"
    if base == ".cursorrules" or "/.cursor/rules/" in "/" + low:
        return "cursor"
    if low.endswith(".github/copilot-instructions.md"):
        return "copilot"
    if "/.github/instructions/" in "/" + low and low.endswith(".instructions.md"):
        return "copilot"
    if base == "gemini.md":
        return "gemini"
    if base == ".windsurfrules" or "/.windsurf/rules/" in "/" + low:
        return "windsurf"
    if base in (".clinerules", ".roorules") or "/.clinerules/" in "/" + low or "/.roo/rules" in "/" + low:
        return "cline_roo"
    if low.endswith(".junie/guidelines.md"):
        return "junie"
    if "/.kiro/steering/" in "/" + low:
        return "kiro"
    return None


def policy_class(path):
    """The policy-document class of a path, or None."""
    low = path.lower()
    directory, stem, ext = split_name(path)
    if stem == "pull_request_template" and directory.lower() in ("", ".github", "docs"):
        return "pr_template"
    if low.startswith(".github/pull_request_template/"):
        return "pr_template"
    if ext not in TEXT_EXT:
        return None
    if stem == "contributing":
        return "contributing"
    if AI_POLICY_NAME.search(stem):
        return "ai_policy"
    if STYLE_NAME.match(stem):
        return "style_guide"
    return None


def scope_of(path, kind, cls):
    """root, nested or excluded, as the preregistration defines them."""
    if is_excluded(path):
        return "excluded"
    low = path.lower()
    if "/" not in path:
        return "root"
    if kind == "agent":
        return "root" if low.startswith(TOOL_DIRS) else "nested"
    if cls == "pr_template":
        return "root"
    directory = low.rpartition("/")[0]
    return "root" if directory in DOC_DIRS else "nested"


def classify(path):
    """Return (kind, class, scope) for a path, or None when it is neither kind."""
    cls = agent_class(path)
    kind = "agent"
    if cls is None:
        cls = policy_class(path)
        kind = "policy"
    if cls is None:
        return None
    return kind, cls, scope_of(path, kind, cls)
