"""Task text helpers for the reuse list experiment (REUSE-PREREGISTRATION.md): the Copilot original prompt, linked
issues, the first paragraph of a PR body, scrubbing and word matching. No parser dependencies."""
import re


def original_prompt(body):
    """The 'Original prompt' block of a Copilot coding agent PR body, quote markers removed."""
    m = re.search(r"<summary>\s*Original prompt\s*</summary>(.*?)</details>", body or "", re.S)
    if not m:
        return None
    lines = [re.sub(r"^\s*> ?", "", ln) for ln in m.group(1).split("\n")]
    text = "\n".join(ln for ln in lines if ln.strip() not in ("----",)).strip()
    return text or None


FIXES = re.compile(r"(?i)\b(?:fix(?:es|ed)?|close[sd]?|resolve[sd]?)\b:?\s+(?:([\w.-]+/[\w.-]+)?#(\d+)|https://github\.com/([\w.-]+/[\w.-]+)/issues/(\d+))")


def fixed_issues(body, repo):
    """Issue numbers of this repository the body says it fixes, closes or resolves, in order."""
    out = []
    for m in FIXES.finditer(body or ""):
        r, n = (m.group(1) or m.group(3) or repo), int(m.group(2) or m.group(4))
        if r.lower() == repo.lower() and n not in out:
            out.append(n)
    return out


def first_paragraph(body):
    """The first prose paragraph of a PR body: skips headings, comments, check lists and empty lines."""
    text = re.sub(r"<!--.*?-->", "", body or "", flags=re.S)
    for para in re.split(r"\n\s*\n", text):
        p = para.strip()
        if not p or p.startswith("#") or p.startswith("<") or re.match(r"^[-*] \[[ xX]\]", p):
            continue
        return p
    return ""


def scrub(text, names):
    for n in sorted(names, key=len, reverse=True):
        text = re.sub(rf"(?<![\w$]){re.escape(n)}(?![\w$])", "a helper", text)
    return text


def mentions(text, name):
    return re.search(rf"(?<![\w$]){re.escape(name)}(?![\w$])", text or "") is not None
