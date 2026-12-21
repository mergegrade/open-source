Add `parseHumanRatingsCsv(text)` to `@verdict-ai/core`, exported from the package index, so teams can import human ratings they collected in a spreadsheet.

Input: CSV text with a header row. Required columns are `subject`, `criterion` and `score`; `rater` is optional; columns may come in any order. Fields are plain (no quoting). It returns `{ subject: string; criterion: string; score: number; rater?: string }[]` in file order. Add tests.
