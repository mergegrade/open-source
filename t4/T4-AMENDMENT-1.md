# T4, Amendment 1: all usable files, compared within repositories

Written 2026-12-18, after the premise check and before any outcome was looked at.

## Why

The preregistered analysis needs 120 usable pairs (both files of a pair with at least 3 changes
in each window). The collection gave 67. By the preregistration that is "no verdict" plus the
expansion rule (mine more pairs from new repositories). The owner was shown three options on
12-18 and chose "use all usable files": no new mining, the comparison moves from pairs to
repositories.

**What was known when this was written:** counts only. 762 event files, 304 usable (155
cleanup, 149 control), 67 usable pairs, 37 repositories with usable files of both groups
(139 cleanup and 134 control files there), usable files by set (dt 159, v2c 100, v2b 45), and
the events' years. No size, ratio, slope or any other outcome had been computed:
`t4_analyze.py` had not been run on the collected data, and it was first run together with
this amendment's script, after this file was committed.

## What stays

Everything in `PREREGISTRATION-T4.md` about the sample, the history, windows, families, the
size of a change, `r` (median changed lines per change after over before), the thresholds, the
5,000 repository resamples with seed 20261218, the secondary numbers and the pre-declared
actions. The preregistered paired analysis is run unchanged on the 67 pairs and reported as a
side number; its verdict is "no verdict" whatever it shows.

## What changes

**Unit and sample.** The unit is a usable file (at least 3 changes in each window), not a
pair. Question A uses the usable files of repositories that have usable files of both groups.
Question B uses all usable cleanup files.

**A (amended).** Ordinary least squares of `ln r` on a cleanup flag, with a fixed effect for
each repository and the covariate `ln(lines of the file before the event)`. The pairs had been
matched on repository and file length; these two terms keep that. The number is
`exp(coefficient of the flag)`: the cleanup files' after/before ratio over the control files'
ratio in the same repository. Interval: repositories resampled 5,000 times. Thresholds as
preregistered: "smaller after cleanup" at 0.90 or lower with the upper bound under 1; "no
difference" between 0.90 and 1.10 with the interval inside 0.85 to 1.18; otherwise "not shown".

**B (amended).** The preregistered two models (`ln r` on score gain per 5 points; model 2 adds
the change in ln(lines), ln(lines before) and a Python flag), on all usable cleanup files
instead of the cleanup file of usable pairs. Verdicts as preregistered, and still "reference
only" unless A is "smaller after cleanup".

**Gates.** A needs at least 120 usable cleanup files and 120 usable control files inside
repositories that have both; B needs at least 120 usable cleanup files. Below a gate: "no
verdict" for that question.

**Pre-trend check (amended).** On files with at least 4 changes in the before window: the same
model as A with the outcome `ln(size of the newer half / size of the older half)` of the before
window. It passes when the interval of `exp(coefficient)` contains 1. Fewer than 120 such files
(in repositories with both groups): "not readable", and the verdicts stand as they are with
that noted. On a fail, A and B are read once more on the repositories where the two groups'
median before sizes are within a factor of 2, with the same gates and the same check; a second
fail or a missed gate there is "no verdict".

**Reported next to A, no threshold:** the same model without the length covariate; the mean
over repositories of (mean `ln r` of cleanup files minus mean `ln r` of control files), each
repository counted once; the rework share and the other-files number in the same model; the
numbers by set.

## What this costs

- The pair design compared a cleanup with a non-cleanup change of similar size from the same
  repository and mining run. Within-repository comparison keeps the repository and the file
  length but not the pairing: the two groups' events can sit in different periods of a
  repository's life, and nothing here corrects for that beyond the pre-trend check.
- Usable files are the ones with enough later history, so recent events are under-represented
  (508 of the 762 events are from 2026).
- This is a change of analysis after seeing that the planned sample was too small. It was
  chosen without outcomes, but a result here is weaker than the same result would have been
  under the original plan, and is reported as "amended analysis".
