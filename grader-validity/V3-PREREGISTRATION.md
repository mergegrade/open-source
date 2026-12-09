# V3: does the score agree with expert maintainability ratings beyond file size? — preregistration

Registered 2026-12-09, before the dataset was downloaded or opened and before any score.
Plan: Doc "유지보수성 채점기 성능 입증: 추가 실험 계획" (V3).

## Data

Schnappinger et al. (2020), "A Software Maintainability Dataset", figshare 10.6084/m9.figshare.12801215:
304 Java classes from open-source projects, rated by about 70 experts from 17 companies
(about 2,000 ratings). On these files a 275-line rule reached AUC 0.95 (Borg et al. 2024), so
size alone nearly explains the labels; V3 asks what the score adds beyond it.

- **Expert label:** the dataset's consensus overall maintainability rating per class, as an
  ordered level (higher = more maintainable). If the dataset gives a distribution over levels,
  the label is the level with the most probability; if it gives a continuous mean, the label is
  that mean rounded to the scale's levels.
- **Amendment 1 (before any score):** after reading only the dataset's documentation and column
  headers, name the label column, its direction, the source file of each class and the project,
  and commit `v3-files.csv` (file, project, source) and the label table. No score is requested
  before that commit.
- **Lines:** the engine's `lines` for each file.

## Scoring

Every file is scored once with the production engine, `POST /internal/score-file`,
`noCache: true`, `languageName: "Java"` (research path D-125; Java is not a product language,
and results are reported as "Java rubric judgement"), one request at a time (`v3-score.mjs`).
The judge is deterministic (V1). Unscored files (too long, truncated) are dropped and counted.

## Analysis (`v3_analyze.py`)

- **Primary 1:** ordinal logistic regression, expert ~ log(lines) + score; likelihood-ratio
  test for adding the score.
- **Primary 2:** same-size concordance: within quartiles of lines (equal counts), among pairs of
  files with different expert levels, the share in which the file rated more maintainable
  scores higher (score ties count one half). 95% CI by bootstrap over files (1,000, seed
  20261209).
- **Verdict:** **pass** if the score's coefficient is positive with LR p < .01 **and** the
  concordance is ≥ 0.65; otherwise **not shown**.
- **Secondary, no verdict:** the same with the mean of the 8 LLM criteria instead of the total
  (the total includes a file-length criterion); Spearman of score and of lines with the expert
  label; AUC for a below-median expert rating of the score, of lines and of the 275-line rule
  (ceiling about 0.95, so AUC is not the test); per-project Spearman.

Every result is reported whatever the verdict. The rubric is not changed during scoring.

## Amendments

**Amendment 1 (2026-12-09, from the dataset's Readme and the header of `labels.csv` only; no
label value read, no score requested).** The archive holds 304 labelled classes from the five
public projects (ArgoUML, Art of Illusion, Diary Management, JUnit 4, JSweet); the four
commercial systems of the original study are not included. `labels.csv` has columns
projectname, packageandclass, path, readability, understandability, complexity, modularization,
overall. Each rating is an EM-aggregated probability vector [P(Class0) … P(Class3)] over a
4-point Likert answer to "Overall, this code is maintainable", Class0 being the first answer
(agreement).
- **Label:** `overall`, the class with the highest probability, as the level 3 − argmax (higher =
  more maintainable), as preregistered ("the level with the most probability").
- **Files:** `v3-files.mjs` maps each row to its `.java` file under
  `<project>/<project>/sourcefiles/` (by `path`, else the one file ending in the package path)
  and writes `v3-files.csv` (file id, project, source path), which is committed before scoring.
- **Licence:** figshare states no licence for the dataset, so its labels and sources are not
  committed: they stay in `data-v3/` (gitignored), with the labels as `data-v3/v3-labels.csv`
  and the joined table as `data-v3/v3-data.csv` (`v3-join.mjs`). The sha256 of `labels.csv` is
  recorded with `v3-files.csv`. Results cite the dataset and the ICSME 2020 paper as its
  authors ask.
- The dataset's ratings are skewed towards "maintainable" (Readme). The ordinal model and the
  concordance use all levels as observed; no level is merged.
- **Note (2026-12-09):** while fixing the label parser (vectors are written `{a,b,c,d}`), an error
  message printed one label vector (row 1, `overall`) on the Mac mini terminal. No other label
  value and no score was seen; the analysis plan is unchanged.
