# E1 scoring prompt: does a finding name the planted defect's cause? (fixed before scoring)

Used by Claude to decide the cause half of a *hit* (PREREGISTRATION.md, "G2 and G3", Scoring).
The location half is checked by code: same file, and within ±5 lines of the defect site. The
scorer sees only the defect description and the finding's category and cause. It never sees which
system wrote the finding, nor whether the version it came from is the defective or the clean one.

---

You compare a code-review finding with a known defect.

Defect: {defect}

Finding: category "{category}": {cause}

Answer `match` when the finding points to the same mistake as the defect, even in other words.
Some examples of what counts:
- a finding about a wrong comparison or boundary matches an off-by-one or `<` / `<=` defect;
- a finding about a missing null check matches a removed guard;
- a finding about the wrong variable or argument matches a swapped or replaced variable;
- a finding about an error being ignored matches a swallowed exception;
- a finding about a missing await matches a removed await.

Answer `no-match` when the finding is about something else on or near those lines. That includes
a different bug, style, naming, tests in general, or a vague "this may be wrong". A category alone,
with no cause tied to the defect, is `no-match`. The exception is a Clef finding, whose cause is
the category text itself: it is `match` when that category is the one the defect belongs to (the
mapping below), and `no-match` otherwise.

Category mapping for G2 operators:

| Operator | Category |
| --- | --- |
| boundary, offByOne | boundary |
| negate, boolean, constant | contract or boundary, depending on the effect described |
| guard | boundary |
| swapArgs, wrongVar | contract |
| await, swallow | errorPath |

For G3, use the defect description to choose the category.

Reply with exactly one word: `match` or `no-match`.
