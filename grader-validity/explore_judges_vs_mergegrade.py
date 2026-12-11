"""Exploratory, not preregistered (2026-12-11): judges as graders vs MergeGrade, all runs and V6b subset 2b. uv run --with statsmodels --with pandas --with scipy python3 explore_judges_vs_mergegrade.py"""
import sys
sys.path.insert(0, '.')
from pathlib import Path
from v6_analyze import load, scored, informative, concordance, summarise, DELTAS
from v6b_analyze import judge_flags
data = Path.home() / 'Programming/goodcodebench-data'
df = scored(load(data)); fl = judge_flags(data)
df['behav'] = [fl[(m, t)]['behav'] for m, t in zip(df['model'], df['task'])]
J = sorted(c.split(':', 1)[1] for c in df.columns if c.startswith('pass:'))
def c(d, value, label, higher=True):
    d = d.dropna(subset=[value]); x = summarise(concordance(informative(d, label), value, label, higher_better=higher))
    return f"{x['concordance']:.3f} ({x['ci'][0]:.3f}-{x['ci'][1]:.3f}) {x['tasks']}t/{x['pairs']}p" if x['concordance'] is not None else 'n/a'
for name, d in [('ALL', df), ('2b', df[(df['resolved'] == 1) | ~df['behav']])]:
    print(f'\n##### {name}')
    print(' ref resolved(3/3): MergeGrade', c(d, 'after', 'resolved'), '| judges quality:', {j: c(d, f'quality:{j}', 'resolved')[:5] for j in J})
    for j in J:
        o = [k for k in J if k != j]
        d = d.copy(); d['oth'] = (d[f'pass:{o[0]}'] * d[f'pass:{o[1]}']).astype(int)
        print(f' ref other-two 2/2 (excl {j}): {j} quality', c(d, f'quality:{j}', 'oth'), '| MergeGrade', c(d, 'after', 'oth'))
    for k in J:
        print(f' ref {k} passed: MergeGrade', c(d, 'after', f'pass:{k}'), '|', {j: c(d, f'quality:{j}', f'pass:{k}')[:5] for j in J if j != k},
              '| best static', max((c(d[d['included']], x, f'pass:{k}', False)[:5] for x in DELTAS)))
