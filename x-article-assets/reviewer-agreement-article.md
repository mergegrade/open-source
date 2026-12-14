# MergeGrade flags the files reviewers will call hard to read, before the review.

What if you knew, before review, which files a reviewer would call hard to read? The longer the file, the more review comments it gets, so we took size out of the picture and compared only files of the same size. About 1 in 4 files got a "hard to read" comment. Files 10 points higher on MergeGrade got it about 1 in 6 times. MergeGrade points at the files reviewers will get stuck on, before they do.

Last time we checked against 70 experts rating Java files. 8 out of 10. But that was research data, and it was Java. The product grades TypeScript, JavaScript and Python.

## The answer key was already in the reviews

Some PRs have a reviewer comment like "this part is hard to read, can you clean it up like this?" We used those as the answer key.

28 repos with busy reviews: React, Next.js, Vite, Vue, Django, FastAPI, pandas, transformers and more. 26 of them gave us 597 PRs merged between June 2025 and November 2026. From those:

1. Only PRs with inline review comments from someone other than the author (no bots).
2. We scored each file as the reviewer saw it, at the commit where they first commented.
3. We sorted 2,336 comments by one question: not a bug report, but a request to make the code easier to read and change?

## Of course big files get flagged more

Some repos review harder. Some PRs are big and draw a pile of comments. Big files have more places to flag. Mix all that and you've measured the repo or the size, not the score.

So we only compared files inside the same PR, seen by the same reviewer. File length and lines changed in the PR went into the model too. 154 PRs had both a flagged and an unflagged file. 745 files.

## The bar

Before collecting a single PR, we committed a preregistration to the public repo.

- Pass: odds ratio per 10 points at most 0.80, upper end of the 95% CI below 1.
- CI inside 0.90 to 1.11: recorded as no effect.
- At least 100 comparable PRs.
- If the label check fails, stop with no result.

## The numbers

- Odds ratio per 10 points, size held constant: 0.596 (95% CI 0.403 to 0.881), p = 0.0095. Bar was 0.80. No effect is 1.
- Without size: 0.678 (0.550 to 0.836).
- JS/TS only (98 PRs): 0.608 (0.394 to 0.937).
- Comparable PRs: 154. Needed 100.

Every preregistered condition passed.

In plain terms: 188 of the 745 files were flagged, about 1 in 4. An odds ratio of 0.596 takes that to about 1 in 6 for a file 10 points higher.

Same size, same PR, and the lower-scoring file still got more "hard to read" and "hard to maintain" comments.

The score lines up with the answers maintainers left in their own reviews.

## Go look

Preregistration, collection, labeling and scoring scripts, analysis code, results. All public.

- Preregistration: https://github.com/mergegrade/open-source/blob/0ea8e9009fcf48b30a4c9e97037aef8a7e5f7540/grader-validity/V4-PREREGISTRATION.md
- Results: https://github.com/mergegrade/open-source/blob/0ea8e9009fcf48b30a4c9e97037aef8a7e5f7540/grader-validity/results-v4.md
- Analysis code: https://github.com/mergegrade/open-source/blob/0ea8e9009fcf48b30a4c9e97037aef8a7e5f7540/grader-validity/v4_analyze.py

Before a reviewer has to say it, check your lowest-scoring files.

Free score on a public repo: https://app.mergegrade.dev/start?ref=x-article
