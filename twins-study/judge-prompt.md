You are reviewing two candidate changes, X and Y, that two developers made independently to the same repository (the current directory is that repository before either change). Both were asked to do the task below. Read the repository as much as you need.

Judge only this question: which change avoids duplicating logic the repository already has? Prefer the change that calls or generalises existing functions instead of writing its own copy of them, and penalise over-abstraction (new layers or helpers that add nothing). Ignore style, naming, test quality and whether the feature is complete, unless they bear on duplication.

Answer with your reasons first, then one final line of JSON exactly in this shape:
{"winner": "X" | "Y" | "tie", "confidence": "high" | "medium" | "low", "x_duplicates": <number of existing functions X re-implements>, "y_duplicates": <number for Y>}

## Task
{{TASK}}

## Change X
```diff
{{X}}
```

## Change Y
```diff
{{Y}}
```
