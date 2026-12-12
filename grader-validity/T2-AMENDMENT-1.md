# T2 preregistration, amendment 1 (2026-12-12, before any answers)

Written and pushed before any judge has seen the prompts or given an answer.

## What changes

- **Who judges.** The owner can't do the blind judging now. The judge is a Grok model instead, run by the owner, who pastes in the prompts and passes back the answers. The model name is recorded as the owner reports it.
- **What it measures.** This is a judgement by another company's LLM, not a human one, so the H6 limit applies: AI judges may share taste with the grader. The result is a reference point only. It does not decide H10 or any other hypothesis.

## What stays the same

- The same 20 pairs, numbers and A/B sides as the judging page. The answer key (`key.json`, SHA-256 `d662b1edb3f2162a89d2139c767a7080da280634d3a20f679597dd8769c97012`) is unchanged.
- The same question: which side would a human developer find easier to read, change and test? "=" means too close to call.
- Hints stay hidden. Only bare file names are shown, with no scores, no clue to which side is the cleanup or the split, and no repository names.

## Prompt format

- The 20 pairs are sent in 8 bundles of about 24,000 to 57,000 characters each, every bundle in a new conversation. Each bundle stands on its own.
- Each pair gets one line, `<n><A|B|=> — <reason>`. The bundle ends with a `RESULT:` line.
- The prompts are built from `judge.html` by a script in the scratchpad. They are not committed because they hold upstream source.

## Analysis

Run `t2_analyze.py` on the combined answer line, as planned for the human judge, and report two figures:
1. Agreement between Grok and the grader's preference, i.e. the side with the higher score change.
2. How often Grok prefers the cleanup over the split.

Both figures are written up as an LLM judge result, not a human one.
