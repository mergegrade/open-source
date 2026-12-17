# S3, Amendment 1: what the GoodCodeBench step may fetch

Written 2026-12-17 10:43 KST, before the freeze and before any pull request of a test repository has
been fetched. Asked by the Mac mini before running the step; nothing of the step has run.

**What the preregistration says.** "The frozen checks are run on the TypeScript and JavaScript
patches already at `~/Programming/goodcodebench-data` (7 tasks, about 90 patches; nothing is
downloaded)."

**What was found.** That folder holds, per task, only the files a patch touched. Rules U1 and U2
ask whether a name is still used, or used at all, elsewhere in the repository, so they need the
repository at the task's starting commit.

**Clarification.** "Nothing is downloaded" meant no new GoodCodeBench data (no Hugging Face
download, no patches beyond those already on the Mac). For this step the Mac may fetch the 7
public repositories at each task's starting commit from GitHub, blobless and read-only, the same
way as for the sample's pull requests, and removes them when the step is done. A task whose
repository or commit cannot be fetched gets rule M only, and its U1 and U2 fields stay empty.

**What does not change.** The step runs after the freeze, with the frozen scripts, is descriptive
and gives no verdict. Nothing of the patches or the repositories is committed; `s3-gcb.csv` holds
the task, the patch id, whether it was approved, and the counts of findings.

**Also noted, not a change.** The field "The rest of the pull request's change to this file" of
rule U2's prompt is filled from the same local diff as the other fields of an item.
