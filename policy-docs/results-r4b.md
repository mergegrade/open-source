# R4b results: after a rule is written into a document, does new code follow it

Rules mapped to a line pattern: 73; dated since 2025: 73 (dated 73, no_line 1, before_2025 3). Repositories with an event day: ok 23, after_window_incomplete 9, before_window_outside_history 1. Left out of the comparison: treated patterns matched under 5 times 8, under 500 added lines in a window 3.

**Verdict: none.** 12 repositories enter the comparison; the preregistration needs 20. The estimate below is descriptive.

| after / before, per 1,000 added lines | ratio (bootstrap 95%) |
|---|---|
| treated patterns beyond control (ratio of ratios) | 0.77 (0.43 to 1.38), 12 repositories |
| treated patterns alone | 0.85 (0.45 to 1.55), 12 repositories |
| control patterns alone | 1.11 (0.90 to 1.40), 12 repositories |

- Of 23 repositories with 500 or more added lines after their rule, 14 still add lines that match their own rule's pattern; median 0.20 per 1,000 added lines. 9 had no match before the rule either.
- After window, by author: human 34424 matches in 10036354 lines (3.43 per 1,000); agent 11583 matches in 3722986 lines (3.11 per 1,000).

## Repositories

| repository | treated patterns | treated before | treated after | control before | control after | note |
|---|---|---|---|---|---|---|
| Azure/azure-sdk-for-js | js_return_await, ts_any, ts_enum, ts_namespace | 23091 / 4107185 | 42710 / 9012256 | 32675 / 13444586 | 57672 / 29350940 |  |
| CookSleep/gpt_image_playground | js_todo | 0 / 35969 | 0 / 15800 | 468 / 573236 | 225 / 252752 | treated patterns matched under 5 times |
| DetachHead/basedpyright | ts_public_keyword | 0 / 4880 | 0 / 12369 | 111 / 92720 | 377 / 239859 | treated patterns matched under 5 times |
| TransformerLensOrg/TransformerLens | py_type_ignore | 93 / 53811 | 88 / 107421 | 1924 / 645732 | 3915 / 1289052 |  |
| XiaomiMiMo/MiMo-Code | ts_any | 0 / 0 | 480 / 107866 | 0 / 0 | 1472 / 1868372 | under 500 added lines in a window |
| actualbudget/actual | x_ts_strict_ignore | 13 / 67414 | 0 / 47142 | 887 / 1119912 | 490 / 779206 |  |
| bytedance/xgplayer | js_loose_eq | 0 / 4297 | 0 / 3861 | 123 / 64911 | 101 / 66243 | treated patterns matched under 5 times |
| coleam00/Archon | ts_any | 26 / 383265 | 75 / 1815183 | 19609 / 7285665 | 72074 / 34501422 |  |
| cuthbertLab/music21 | py_eval_global | 1 / 14041 | 0 / 6390 | 131 / 154451 | 123 / 70290 | treated patterns matched under 5 times |
| getagentseal/codeburn | ts_any | 10 / 28883 | 29 / 110798 | 1106 / 571622 | 4905 / 2110052 |  |
| huggingface/lerobot | x_is_package_available | 6 / 84745 | 13 / 109665 | 966 / 847450 | 838 / 1096650 |  |
| intel/neural-compressor | py_debug | 0 / 30466 | 0 / 11039 | 305 / 274194 | 185 / 99351 | treated patterns matched under 5 times |
| keepassxreboot/keepassxc-browser | js_var | 0 / 734 | 0 / 759 | 2 / 9635 | 2 / 9867 | treated patterns matched under 5 times |
| metabrainz/picard | py_inline_import | 180 / 73404 | 111 / 30007 | 262 / 880848 | 333 / 360084 |  |
| millionco/expect | x_effect_catchall, x_effect_service, x_effect_tagged_error, x_try_block | 373 / 518496 | 35 / 54428 | 971 / 1424355 | 175 / 149606 |  |
| nodejs/nodejs.org | x_import_react | 1 / 13443 | 0 / 14762 | 88 / 238512 | 142 / 262443 | treated patterns matched under 5 times |
| rohitg00/agentmemory | ts_any | 119 / 44657 | 151 / 29704 | 2050 / 867458 | 1763 / 581641 |  |
| saltstack/salt | py_log_fstring | 7 / 22668 | 24 / 118709 | 342 / 272016 | 2171 / 1424508 |  |
| sandbox-quantum/switch | py_inline_import | 0 / 0 | 263 / 338399 | 0 / 0 | 2446 / 3722389 | under 500 added lines in a window |
| sirmalloc/ccstatusline | eslint_disable | 0 / 7592 | 0 / 3115 | 256 / 144248 | 125 / 59185 | treated patterns matched under 5 times |
| tambo-ai/tambo | eslint_disable, js_default_export, js_let, js_reduce, ts_any, ts_suppress | 1028 / 618268 | 1694 / 1326802 | 586 / 1030068 | 1240 / 2211086 |  |
| vitali87/code-graph-rag | py_argparse, py_print, py_star_import, py_type_ignore | 57 / 243068 | 266 / 142284 | 1263 / 486136 | 756 / 284568 |  |
| zts212653/clowder-ai | ts_any | 0 / 0 | 68 / 340581 | 0 / 0 | 20355 / 11319220 | under 500 added lines in a window |

Cells are matches / added lines in the pattern's files.

## File-length rules (not part of the verdict)

| repository | limit | new files before (over) | new files after (over) |
|---|---|---|---|
| vitali87/code-graph-rag | 700 | 152 (13) | 71 (1) |
