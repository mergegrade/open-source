"""Exploratory, not preregistered (2026-12-11): MergeGrade after-score by agent model (v6-scores-by-run.csv). python3 explore_models.py"""
import csv, statistics as st, collections
runs = {(r['model_id'], r['task_id']): r for r in csv.DictReader(open('v6-runs.csv'))}
rows = [r for r in csv.DictReader(open('v6-scores-by-run.csv')) if r['after_status'] == 'scored']
for r in rows:
    r['a'] = float(r['after_score']); r['d'] = r['a'] - float(r['before_score'])
tm = collections.defaultdict(list)
for r in rows: tm[r['task_id']].append(r['a'])
by = collections.defaultdict(list)
for r in rows: by[r['model_id']].append(r)
n_all = collections.Counter(k[0] for k in runs)
print('| model | vs task mean | after mean | rise | share raised | resolved |\n|---|---|---|---|---|---|')
for m, v in sorted(by.items(), key=lambda kv: -st.mean(x['a'] - st.mean(tm[x['task_id']]) for x in kv[1])):
    res = 100 * sum(runs[k]['resolved'] == '1' for k in runs if k[0] == m) / n_all[m]
    print(f"| {m} | {st.mean(x['a'] - st.mean(tm[x['task_id']]) for x in v):+.2f} | {st.mean(x['a'] for x in v):.1f} | {st.mean(x['d'] for x in v):+.2f} | {100 * sum(x['d'] > 0 for x in v) / len(v):.0f}% | {res:.0f}% |")
