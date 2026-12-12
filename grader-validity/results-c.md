# C results: the import-cycle check (offline validation)

Preregistered in `C-PREREGISTRATION.md` (72efffb). Amendment 1 (c1a28b5) fixed a symlinked
checkout path in the C2 script and reran C2. Amendment 2 records one retried grimp call. The
check, the samples and the pass marks did not change.
- **Setup:** analyzer mergegrade-analyzer `b20c2dc`, in its own folder on the Mac mini.
- **Cost:** offline, $0, no production calls.

**Verdict: C1, C2 and C3 pass; C5 fails on the maximum time.** By the preregistered decision,
stage 3 (the app showing the result) does not start. The user decides what to change. A changed
check needs a new amendment and a fresh sample for what it changes.

| | pass mark | result | verdict |
|---|---|---|---|
| **C1** recall on E1 splits | ≥ 95% of 35 mutual pairs | 35 / 35 (100%) | **pass** |
| C1 false alarms on controls | 0 over N1, N2, identity | 0 over 169 runs | |
| C1 cycle on "not mutual" pairs | ≤ 1 | 0 of 12 | |
| **C2** agreement with ESLint import-x / grimp | ≥ 90% of compared files | 611 / 659 (92.7%), κ 0.71 | **pass** |
| C2 unexplained disagreements (f) | ≤ 2% of compared files | 1 (0.15%) | |
| **C3** flag rate on ordinary merged PRs | ≤ 5% | 1 / 300 (0.33%) | **pass** |
| C3 false cycles | ≤ 1 (fewer than 20 reported) | 0 of 1 | |
| C3 errors | ≤ 5% | 0 / 300 | |
| **C5** check time, checkout excluded | median ≤ 5 s and max ≤ 30 s | median 3.3 s, max **112 s** | **fail** |

## C1: E1's mechanical splits (offline, two-commit repositories)

- **Labels:** written in `c1-labels.csv` from the import lines alone, and committed (8421a42)
  before the check ran.
  - 35 pairs are mutual: the two files import each other at load time.
  - 12 are not: the main file imports the part, but the part does not import the main file.
- **Result:** the check reported the pair's cycle in all 35 mutual pairs and in none of the 12
  others. The 169 controls (N1 reformat 60, N2 reorder 49, original against itself 60) gave no new
  cycle and no error. Each run took about 0.1 s.
- **Label caveats:**
  - In 5 TypeScript pairs (f01, f30, f38, f52, f58), the part imports only names that look like
    types, using value-import syntax. The compiler would drop those imports, but the definition
    counts syntax.
  - The Python splits import their sibling by a bare module name (`from v2_part import …`). The
    check resolves that from the package directory.

## C2: agreement with established tools (120 PRs, 659 compared files)

| group | files | agreement | κ | ours: cycle | theirs: cycle |
|---|---|---|---|---|---|
| TypeScript (ESLint) | 242 | 100% | 1.00 | 18 | 18 |
| JavaScript (ESLint) | 138 | 100% | 1.00 | 11 | 11 |
| Python (grimp) | 279 | 82.8% | 0.54 | 41 | 89 |

- **Not compared (42 files):** the other tool could not place the file (category e). 40 were
  Python files outside a package (`examples/`, `tools/`, scripts) and 2 were JavaScript files with
  parse errors.
- **Categories (`c2-review.csv`):**
  - **(a) function-level import, 47:** all 47 are Python files that grimp puts in a cycle and the
    check does not. In each, grimp's chain back runs through at least one import inside a function
    body. Examples: rich's `console.py` imports `.status` inside a method, and Agent-Reach's
    runtime modules import each other lazily. The review removed every edge that exists only
    inside function bodies from grimp's graph. None of the 47 files is then in a cycle of 8 or
    fewer modules. So the check and grimp disagree only by design: the check counts load-time
    imports, while grimp counts every import.
  - **(f) a fault of ours, 1:** odysseus-dev/odysseus `static/js/ui.js` imports
    `./theme.js?v=…`, and `theme.js` imports `./ui.js?v=…`, with cache-busting query suffixes. The
    TypeScript resolver strips the `?v=` and finds the cycle; ours does not resolve a specifier
    with a query. In a browser, the two URLs with different queries load as separate module
    instances, so whether the cycle runs is debatable. It is still counted against us.
- **Agreement apart from Python's lazy imports:** the check never reported a cycle that the other
  tool did not. Every disagreement is the other tool seeing a cycle that the check missed or leaves
  out by design.

## C3: 300 recently merged PRs (100 TypeScript, 100 JavaScript, 100 Python)

- **One PR flagged:** Fission-AI/OpenSpec#2394, a new cycle of 3 files
  (`src/core/presets/project.ts > src/core/references.ts > src/core/root-selection.ts`). The review
  read the code at both commits (`c3-review.csv`): the cycle is **true**. The PR added
  `presets/project.ts`, which imports `../references.js`. It also added
  `root-selection.ts → ./presets/project.js`. `references.ts → ./root-selection.js` already existed.
  All three are top-level value imports.
- **No errors; 14 runs `incomplete`:** each passed the 300-file search limit. These came from 7
  large monorepos, including openclaw, litellm, LibreChat and cline. An incomplete run reports
  what it found and is not judged.

## C5: speed (from the C3 runs)

- **Time spent in the check** (`importCycles`, checkout excluded):
  - median **3.3 s**; p75 5.1 s, p90 11.1 s, p95 18.3 s;
  - maximum **112 s**.
  - 80 of 300 runs took over 5 s, and 5 took over 30 s.
- **Checkout:** median 1.8 s, maximum 4.5 s.
- **The slow cases:**
  - 4 openclaw/openclaw PRs took 104–112 s; they touch 137–300 files of the graph.
  - 1 python/cpython PR took 32.7 s.
- **By group, median / max:** TypeScript 4.7 s / 112 s, JavaScript 2.4 s / 14.9 s, Python 3.6 s /
  32.7 s.
- **Where the time goes** (not measured here): the check reads the base commit's files through
  the blobless checkout, so a wide PR in a large repository likely spends most of its time
  fetching blobs over the network. Fixing that is a change to the check and is not made here.

## C4 (exploratory)

Not run. It is optional and not cheap: it needs V4's PRs checked out and the reviewer comments
matched by hand.

## Limits

- **Reviewer:** the C2 and C3 reviews and the C1 labels were done by the agent that ran the steps
  (Claude), which is the same kind of reader that wrote the check. The evidence is in the review
  notes, with file and line numbers, so a person can check each row.
- **Few positives in C3:** C3 had a single positive. The false-cycle rate rests on one reviewed
  cycle, and recall on real PRs is not measured. C1 measures recall only on made-up splits.
- **Python comparison:** grimp counts lazy imports, so Python agreement depends on which
  definition of "cycle" you want. The check's definition (load time) is deliberate, but a
  maintainer might also want lazy cycles shown.
- **Network:** speed was measured on one machine and one network.

## Files

- **Results:** `c-results.jsonl` (all runs: paths, line numbers, timings), `results-c.json`.
- **Labels and reviews:** `c1-labels.csv`, `c2-review.csv`, `c3-review.csv`.
- **Sample:** `c3-sample.csv`, `c3-paths.jsonl`.
- **First C2 run:** `c2-run1-symlink-bug.jsonl`, the run made invalid by the symlink bug and not
  analysed.
- **Not committed:** no source code from E1 or from the sampled repositories.
