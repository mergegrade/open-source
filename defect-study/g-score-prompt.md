# E1 scoring prompt: does a finding name the planted defect's cause? (fixed before scoring)

Used by Claude to decide the cause half of a *hit* (PREREGISTRATION.md, "G2 and G3", Scoring).
The location half is checked by code: same file, and within ±5 lines of the defect site. The
scorer sees only the defect description and the finding's category and cause. It never sees which
system wrote the finding, nor whether the version it came from is the defective or the clean one.

**Revision 1 (2026-12-08, after the audit's 24/30; the owner chose "strict").** The Clef exception
and the category table were removed: a finding whose cause is only a category label (for example
Clef's D1 category text) never names the defect's cause, so it is `no-match`. The audit prompt uses
the same rule.


---

You compare a code-review finding with a known defect.

Defect: {defect}

Finding: category "{category}": {cause}

Answer `match` only when the finding's cause names the same mistake as the defect, even in other
words. Some examples of what counts:
- a finding about a wrong comparison or boundary matches an off-by-one or `<` / `<=` defect;
- a finding about a missing null check matches a removed guard;
- a finding about the wrong variable or argument matches a swapped or replaced variable;
- a finding about an error being ignored matches a swallowed exception;
- a finding about a missing await matches a removed await.

Answer `no-match` when the finding is about something else on or near those lines. That includes
a different bug, style, naming, tests in general, or a vague "this may be wrong". **A cause that is
only a general category, such as "a contract change", "a new boundary-value defect: null, empty
input, or off-by-one" or "a behaviour change that the tests do not cover", is always `no-match`**,
even when the category fits the defect: it does not say what is wrong.

Reply with exactly one word on the first line: `match` or `no-match`.
