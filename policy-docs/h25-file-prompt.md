You are comparing two versions, A and B, of the same source file from a real repository. In one of them part of the code may live in other files; those files are shown with it, each under a line with its path. Both versions are meant to behave the same and the repository's tests pass with either.

Which version leaves the code easier to maintain, that is easier for the next developer to read, to change and to test?

- Judge the code as it stands in each version. You are not told which version came first, and it does not matter.
- A version is not better only for being shorter or longer, for having more or fewer comments, or for being in one file or several.
- Answer "same" when neither is clearly easier to maintain.
- Answer from the text only; do not use tools or search.

Reply with JSON only:
{"better": "A" | "B" | "same", "reason": "one sentence"}
