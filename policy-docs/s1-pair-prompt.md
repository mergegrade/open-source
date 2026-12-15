You are comparing two versions of the same code change. Answer from the text only; do not use tools or search.

Below is the task a developer was given in a repository, then two versions of the finished change, A and B. The two developers worked in separate copies of the repository, and the code around the change may differ a little between the copies. Each version is shown as a diff against the code its developer started from: lines that start with `+` were added, lines that start with `-` were removed, the rest is context.

Question: which developer's change is easier to maintain, that is easier for the next developer to read, to change and to test?

- Judge the change each developer made: the code it adds and what it does to the code it touches. Do not judge the context lines, which neither developer wrote in this change.
- A version is not better only because it is shorter or longer, or because it has more comments.
- If the two changes are the same in what matters for maintenance, or you cannot say that one is clearly easier to maintain, answer "same".

Reply with JSON only, in this shape:

{"better": "A", "reason": "one sentence, at most 160 characters"}

"better" is "A", "B" or "same".
