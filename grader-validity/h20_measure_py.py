"""H20/H22 Python part, called by h20-measure.mjs: per-function cognitive complexity
(complexipy, every function) and the analyzer's line findings (file_metrics.py's rules, all of
them, not only the first 15), for file versions under the data root.

    python h20_measure_py.py <analyzer dir> <data root>  < versions.json  > lines.jsonl

stdin: a JSON list of {repo, sha, path, rel}. stdout: one JSON line per version, the same shape
as h20-measure.mjs prints for JS/TS. No source text is printed.
"""
import json
import sys
from pathlib import Path

NO_PLACE = {"max-lines", "parse-error"}


def line_count(text):
    """Lines of the text, a final newline adding none (same rule as h20-measure.mjs)."""
    if not text:
        return 0
    t = text.replace("\r\n", "\n")
    if t.endswith("\n"):
        t = t[:-1]
    return len(t.split("\n"))


def measure(fm, mio, root, version, ruff):
    path = root / version["rel"]
    text = mio.read_source(path)
    report = fm.Report()
    fm.structure(text, report)
    base = {k: version[k] for k in ("repo", "sha", "path")}
    if report.counts["parseErrors"]:
        return {**base, "lang": "py", "status": "parse_error"}
    functions = mio.complexipy_complexity(path)
    fm.cognitive(functions, report)
    fm.count_ruff(ruff.get(version["rel"], []), report)
    findings = [{"rule": i["rule"], "line": i["line"], "endLine": i["line"]} for i in report.issues if i["rule"] not in NO_PLACE]
    return {**base, "lang": "py", "status": "ok", "lines": line_count(text), "cc": [f["complexity"] for f in functions], "findings": findings}


def main():
    analyzer, root = Path(sys.argv[1]), Path(sys.argv[2]).resolve()
    sys.path.insert(0, str(analyzer / "src" / "python"))
    import file_metrics as fm
    import measure_io as mio

    versions = json.load(sys.stdin)
    ruff = fm.ruff_findings(root, [v["rel"] for v in versions], mio.ruff_output)
    for v in versions:
        print(json.dumps(measure(fm, mio, root, v, ruff)))


if __name__ == "__main__":
    main()
