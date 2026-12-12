#!/usr/bin/env python3
"""T2 (T2-PREREGISTRATION.md): draw 30 E1 files, make one cleanup of each with `claude -p`, validate it,
and build the blind judging page.

    uv run -q --python 3.12 --with pygments==2.19.2 --with lizard==1.17.31 python3 t2_prepare.py ~/Programming/e1-data clean
    uv run -q --python 3.12 --with pygments==2.19.2 --with lizard==1.17.31 python3 t2_prepare.py ~/Programming/e1-data judge
      clean → <data>/t2/clean/<id>/<path> and t2-cleanups.csv (numbers and statuses only)
      judge → <data>/t2/judge.html, <data>/t2/key.json; prints the key's SHA-256 (committed before judging)
"""
import ast
import csv
import hashlib
import html
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path, PurePosixPath

from e1_transform import permutation, syntax_ok
from t1_checks import WINDOW, definitions, names, significant, tokens_by_line, window_hashes

HERE = Path(__file__).resolve().parent
SEED = 20261216
SAMPLE, JUDGE = 30, 20
OUT = HERE / "t2-cleanups.csv"
FIELDS = ["id", "language", "status", "attempts", "lines_before", "lines_after", "dup_before", "dup_after",
          "unused_before", "unused_after", "detail"]
CLAUDE = ["claude", "-p", "--no-session-persistence", "--tools", "", "--restricted", "--strict-mcp-config",
          "--mcp-config", '{"mcpServers":{}}', "--output-format", "json"]
PROMPT = """You are cleaning up one source file. Make it easier to maintain without changing its behaviour: remove duplicated code, dead code and needless code, and simplify where the result is clearly simpler.

Rules:
- Do not change behaviour.
- Keep every exported or public name exactly as it is, with the same signature.
- Do not move code to other files and do not add imports of new modules or dependencies.
- Do not rename exported or public names.

Reply with the complete new file only, inside one fenced code block, and nothing else.

Path: {path}

```
{source}
```
"""


def sample(data: Path) -> list[dict]:
    """30 of the files whose S1 split succeeded in E1, in a seeded order (seed 20261216)."""
    files = {r["id"]: r for r in csv.DictReader(open(HERE / "e1-files.csv"))}
    ok = sorted(r["id"] for r in csv.DictReader(open(HERE / "e1-transforms.csv")) if r["transform"] == "S1" and r["status"] == "ok")
    order = permutation(len(ok), SEED)
    return [files[ok[i]] for i in order[:SAMPLE]]


def py_public(text: str) -> list[str]:
    """__all__ if the module sets it, else top-level defs, classes and assignments not starting with _."""
    tree = ast.parse(text)
    for s in tree.body:
        if isinstance(s, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "__all__" for t in s.targets):
            try:
                return sorted(ast.literal_eval(s.value))
            except ValueError:
                break
    out = set()
    for s in tree.body:
        if isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            out.add(s.name)
        elif isinstance(s, (ast.Assign, ast.AnnAssign)):
            for t in (s.targets if isinstance(s, ast.Assign) else [s.target]):
                out.update(n.id for n in ast.walk(t) if isinstance(n, ast.Name))
    return sorted(n for n in out if not n.startswith("_"))


def validate(path: str, original: str, cleaned: str, orig_file: Path, clean_file: Path) -> tuple[bool, str]:
    if cleaned.strip() == original.strip():
        return False, "unchanged"
    if path.endswith(".py"):
        if not syntax_ok(cleaned):
            return False, "syntax"
        a, b = py_public(original), py_public(cleaned)
        return (a == b, "" if a == b else f"public names changed: -{sorted(set(a) - set(b))} +{sorted(set(b) - set(a))}")
    r = json.loads(subprocess.run(["node", str(HERE / "t2-validate.mjs"), path, str(orig_file), str(clean_file)],
                                  capture_output=True, text=True, check=True).stdout)
    if not r["syntax_ok"]:
        return False, "syntax"
    return (r["exports_same"], "" if r["exports_same"] else f"exports changed: -{r['removed']} +{r['added']}")


def extract(reply: str) -> str | None:
    blocks = re.findall(r"```[^\n]*\n(.*?)\n```", reply, re.S)
    return max(blocks, key=len) + "\n" if blocks else None


def file_measures(path: str, text: str) -> tuple[int, int]:
    """Duplicate 50-token windows (windows seen at least twice) and definitions seen only once, within one file."""
    toks = tokens_by_line(path, text.split("\n"))
    seq = [v for lt in toks for t, v in lt if significant(t, v)]
    counts: dict[str, int] = {}
    for h in window_hashes(seq):
        counts[h] = counts.get(h, 0) + 1
    dup = sum(1 for c in counts.values() if c >= 2)
    seen: dict[str, int] = {}
    for lt in toks:
        for n in names(lt):
            seen[n] = seen.get(n, 0) + 1
    defs = {d for lt in toks for d in definitions(lt)}
    return dup, sum(1 for d in defs if seen.get(d, 0) <= 1)


def clean(data: Path) -> None:
    done = {r["id"] for r in csv.DictReader(open(OUT))} if OUT.exists() else set()
    new = not OUT.exists()
    with open(OUT, "a", newline="") as fh, tempfile.TemporaryDirectory() as cwd:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        if new:
            w.writeheader()
        for f in sample(data):
            if f["id"] in done:
                continue
            src = data / "src" / f["id"] / f["path"]
            dest = data / "t2" / "clean" / f["id"] / f["path"]
            dest.parent.mkdir(parents=True, exist_ok=True)
            original = src.read_text()
            row = {"id": f["id"], "language": f["language"], "status": "failed", "lines_before": original.count("\n")}
            row["dup_before"], row["unused_before"] = file_measures(f["path"], original)
            for attempt in (1, 2):
                res = subprocess.run(CLAUDE, input=PROMPT.format(path=f["path"], source=original), capture_output=True,
                                     text=True, cwd=cwd)
                try:
                    reply = json.loads(res.stdout).get("result") or ""
                except json.JSONDecodeError:
                    reply = ""
                cleaned = extract(reply)
                row["attempts"] = attempt
                if cleaned is None:
                    row["detail"] = "no code block"
                    continue
                dest.write_text(cleaned)
                ok, why = validate(f["path"], original, cleaned, src, dest)
                row["detail"] = why
                if ok:
                    row["status"] = "ok"
                    row["lines_after"] = cleaned.count("\n")
                    row["dup_after"], row["unused_after"] = file_measures(f["path"], cleaned)
                    break
            if row["status"] != "ok" and dest.exists():
                dest.unlink()
            w.writerow(row)
            fh.flush()
            print(f["id"], row["status"], row.get("detail", ""), flush=True)


def judge(data: Path) -> None:
    """Blind pairs: the cleanup (one file) and the S1 split (two files), A/B in a seeded order."""
    files = {r["id"]: r for r in csv.DictReader(open(HERE / "e1-files.csv"))}
    ok = [r["id"] for r in csv.DictReader(open(OUT)) if r["status"] == "ok"]
    order = permutation(len(ok), SEED + 1)
    picked = [ok[i] for i in order[:JUDGE]]
    flips = permutation(len(picked) * 2, SEED + 2)
    from e1_transform import part_path  # same naming as the JS side
    key, cards = {}, []
    for n, fid in enumerate(picked, 1):
        f = files[fid]
        cleaned = (data / "t2" / "clean" / fid / f["path"]).read_text()
        main = (data / "variants" / fid / "S1" / "main" / f["path"]).read_text()
        ppath = part_path(f["path"]) if f["path"].endswith(".py") else None
        if ppath is None:
            part_dir = data / "variants" / fid / "S1" / "part"
            ppath = str(next(p for p in part_dir.rglob("*") if p.is_file()).relative_to(part_dir))
        part = (data / "variants" / fid / "S1" / "part" / ppath).read_text()
        clean_side = [(f["path"], cleaned)]
        split_side = [(f["path"], main), (ppath, part)]
        a_is_clean = flips[n - 1] % 2 == 0
        key[str(n)] = {"id": fid, "A": "clean" if a_is_clean else "split"}
        sides = (clean_side, split_side) if a_is_clean else (split_side, clean_side)
        cards.append((n, sides))
    blob = json.dumps(key, sort_keys=True)
    (data / "t2" / "key.json").write_text(blob)
    (data / "t2" / "judge.html").write_text(render(cards))
    print("key sha256", hashlib.sha256(blob.encode()).hexdigest(), "pairs", len(cards))


def render(cards) -> str:
    def side(label, files):
        body = "".join(f'<div class="fname">{html.escape(PurePosixPath(p).name)}</div><pre>{html.escape(t)}</pre>' for p, t in files)
        return f'<div class="side"><h3>{label}</h3>{body}</div>'
    parts = []
    for n, (a, b) in cards:
        parts.append(f'<section data-n="{n}"><h2>Pair {n} of {len(cards)}</h2><div class="pair">{side("A", a)}{side("B", b)}</div>'
                     f'<div class="btns"><button data-v="A">A easier</button><button data-v="=">Same</button>'
                     f'<button data-v="B">B easier</button></div></section>')
    return """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>T2 blind judging</title>
<meta name="claude:search" content="A blind judging page: pairs of source code shown side by side as A and B, with buttons to pick which side is easier to maintain or call them the same. A line of answers to copy builds up at the bottom. Plain grey code panels on a white page.">
<style>
:root{color-scheme:light dark;--bg:light-dark(#fafafa,#121417);--ink:light-dark(#1a1a1a,#e8e8e8);--card:light-dark(#fff,#1b1e23);--code:light-dark(#f4f4f4,#23272e);--line:light-dark(#ddd,#3a3f47)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{font:15px/1.5 system-ui,sans-serif;margin:0;padding:16px;background:var(--bg);color:var(--ink);overflow-x:clip}
h1{font-size:18px}h2{font-size:15px;margin:24px 0 8px}h3{margin:0 0 6px;font-size:14px}
.pair{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:12px}@media(max-width:800px){.pair{grid-template-columns:minmax(0,1fr)}}
.side{background:var(--card);border:1px solid var(--line);border-radius:6px;padding:8px;min-width:0}
.fname{font:13px ui-monospace,monospace;opacity:.75;margin:8px 0 2px}
pre{font:13px/1.4 ui-monospace,monospace;max-height:520px;overflow:auto;background:var(--code);padding:8px;margin:0;white-space:pre}
.btns{display:grid;grid-template-columns:1fr 1fr 1fr;gap:8px;margin:10px 0 0}.btns button{min-height:56px;font-weight:600}button{min-height:44px;padding:8px 12px;border:1px solid #888;border-radius:6px;background:var(--card);color:var(--ink);cursor:pointer;font:inherit}
button.on{background:var(--ink);color:var(--bg)}#out{position:sticky;bottom:0;background:var(--card);border-top:1px solid var(--line);padding:10px;margin:16px -16px -16px}
code{font:13px ui-monospace,monospace}</style></head><body>
<h1>Which version is easier to maintain?</h1>
<p>Each pair shows the same code in two forms. One side is a single file; the other may be two files. Judge which side you would rather maintain. Code panels scroll sideways. Your answers are kept on this device if you reload.</p>
""" + "".join(parts) + """
<div id="out">Answered <b id="cnt">0</b>. Copy this into the thread when done: <code id="res"></code> <button id="copy">Copy</button></div>
<script>
let ans={};try{ans=JSON.parse(localStorage.getItem('t2-judge')||'{}')}catch(e){}const secs=[...document.querySelectorAll('section')];
function upd(){const s=secs.map(x=>x.dataset.n+(ans[x.dataset.n]||'?')).join(' ');document.getElementById('res').textContent=s;
document.getElementById('cnt').textContent=Object.keys(ans).length+' / '+secs.length;}
secs.forEach(sec=>sec.querySelectorAll('button').forEach(b=>b.onclick=()=>{ans[sec.dataset.n]=b.dataset.v;
sec.querySelectorAll('button').forEach(x=>x.classList.toggle('on',x===b));try{localStorage.setItem('t2-judge',JSON.stringify(ans))}catch(e){}upd();}));
secs.forEach(sec=>{const v=ans[sec.dataset.n];if(v)sec.querySelectorAll('button').forEach(x=>x.classList.toggle('on',x.dataset.v===v))});
document.getElementById('copy').onclick=async()=>{try{await navigator.clipboard.writeText(document.getElementById('res').textContent);document.getElementById('copy').textContent='Copied'}catch(e){document.getElementById('copy').textContent='Select the line and copy it'}};upd();
</script></body></html>"""


if __name__ == "__main__":
    data, step = Path(sys.argv[1]).expanduser(), sys.argv[2]
    {"clean": clean, "judge": judge, "sample": lambda d: print([f["id"] for f in sample(d)])}[step](data)
