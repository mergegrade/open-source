Unmodified copies of two files from https://github.com/relai-ai/agent-eval-loop at commit
1691cbc59d4053807378768ab4bd4b9a5032f481 (Apache License 2.0, `LICENSE` here):

| file here | source path | sha256 |
|---|---|---|
| judge.py | examples/judge.py | 51e209c941b7083c690a8889dda27bb65f79e8f27ea7da14e2df378b48dbc180 |
| _common.py | skills/start/template/bin/_common.py | e541af02fc7b4f67d22786e40c1736e385489b26ed9021fedd9b59072ae45946 |

`../judge_claude.py` imports the authors' prompt text and prompt-building code from these files so
the pilot's judges see the same prompt; only the model call differs (PREREGISTRATION.md, Amendment 2).
