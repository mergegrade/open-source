You are comparing two versions of the same code change. Answer from the text only; do not use tools or search.

Below is the task a developer was given in a repository, then two versions of the finished change, A and B. Both start from the same code and each is shown as a diff against that starting code: lines that start with `+` were added, lines that start with `-` were removed, the rest is context.

Question: once merged, which version leaves the code easier to maintain, that is easier for the next developer to read, to change and to test?

- Judge the code each version leaves behind, not how the diff reads.
- A version is not better only because it is shorter or longer, or because it has more comments.
- If the two versions are the same in what matters for maintenance, or you cannot say that one is clearly easier to maintain, answer "same".

Reply with JSON only, in this shape:

{"better": "A", "reason": "one sentence, at most 160 characters"}

"better" is "A", "B" or "same".
