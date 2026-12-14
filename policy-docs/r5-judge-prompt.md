You are checking a code change against a list of written rules. Answer from the text only; do not use tools or search.

Below are numbered rules quoted from a repository's contributor documents, then a diff. In the diff, lines that start with `+` are code the change added, lines that start with `-` are code it removed, and the rest is context.

For each rule, decide whether the ADDED code breaks it.

- Count a rule as broken only when you can point to one added line that breaks it. Copy that line as the evidence.
- A rule the change does not touch is not broken. A rule that cannot be judged from this diff alone is not broken.
- Removed lines and context lines never break a rule.
- Judge every rule on its own; several rules can be broken, or none.

Reply with JSON only, in this shape:

{"violations": [{"rule": 3, "evidence": "the added line, at most 160 characters"}]}

Use an empty list when no rule is broken.
