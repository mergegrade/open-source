# S3 stage B: the prompt a reader gets for one flagged item

Fixed before any item exists. The runner fills the `{{…}}` fields and sends one item per call, in a
new session, with no tools. The reader is not told which pull requests were merged. The filled
prompt holds code of a public repository, so it is kept on the Mac mini and never committed; only
the item's id and the answer are committed.

The last line of the answer must be `ANSWER: yes`, `ANSWER: no` or `ANSWER: unsure`. Anything else
is recorded as `unsure`.

## Rule U1 (old function still used elsewhere)

```
You are reviewing one pull request of the repository {{repo}} as a maintainer would.

The pull request adds `{{new_symbol}}` and, in the files below, replaces uses of `{{old_symbol}}`
with it.

Files where the pull request made the replacement:
{{switched_hunks}}

Files the pull request did not touch that still use `{{old_symbol}}` after it:
{{remaining_uses}}

Definition of `{{old_symbol}}` after the pull request:
{{old_definition}}

Definition of `{{new_symbol}}`:
{{new_definition}}

Question: did this pull request leave its own change unfinished? Answer yes only if the remaining
uses do the same job as the replaced ones, so that a maintainer would expect them to be replaced in
this pull request too (or the old one removed). Answer no if the remaining uses have a reason to
stay: a different job, a deliberate step-by-step migration that the code or the pull request states,
a public interface kept for others, tests of the old one, or generated or vendored files. Answer
unsure if what is shown is not enough to tell.

Give your reason in at most three sentences, then end with one line:
ANSWER: yes | no | unsure
```

## Rule U2 (new export nobody uses)

```
You are reviewing one pull request of the repository {{repo}} as a maintainer would.

The pull request adds this exported name, and nothing in the repository refers to it after the pull
request (no import, no call, no mention in tests, docs or configuration that the search found):

{{new_definition}}

File: {{path}}
How this file is reached in the repository (package entry points, index files, framework
conventions that the search found): {{reachability}}

The rest of the pull request's change to this file:
{{file_hunks}}

Question: is this a leftover of the pull request: code it added and then did not use, or a helper
made for a step that was not finished? Answer yes if so. Answer no if the name has a reason to be
exported without a caller here: part of the package's public interface, an entry point or a
handler that a framework finds by name or by file, a type others implement, or something the pull
request's description says is for later use by users of the package. Answer unsure if what is shown
is not enough to tell.

Give your reason in at most three sentences, then end with one line:
ANSWER: yes | no | unsure
```

## Rule M (mixed purpose)

```
You are reviewing one pull request of the repository {{repo}} as a maintainer would.

Title of the pull request: {{title}}

In these files the pull request changes what the code does:
{{behaviour_files_with_hunks}}

In these files the pull request changes only layout, comments, import order or names, and the
files are not otherwise part of the change above:
{{cosmetic_files_with_hunks}}

Question: does this pull request mix a second, unrelated purpose into its main change, so that a
maintainer would ask for it to be split or for the extra edits to be dropped? Answer yes if so.
Answer no if the second group is needed by the first (for example a rename that follows from the
change, or a formatter that the repository runs on every commit and that touched files the change
had to touch). Answer unsure if what is shown is not enough to tell.

Give your reason in at most three sentences, then end with one line:
ANSWER: yes | no | unsure
```

## Limits of what is shown

Each hunk list is cut at 150 lines and each definition at 80 lines, with a line that says how many
lines were left out. At most 5 files per list, the ones with the most changed lines first.
