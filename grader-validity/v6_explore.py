"""V6 exploratory (not preregistered): why the primary interval is wide. uv run --with statsmodels --with pandas --with scipy python3 v6_explore.py <data-dir>"""
import sys, math
sys.path.insert(0, '.')
import numpy as np
from v6_analyze import load, scored, informative, clogit
from pathlib import Path
df = load(Path(sys.argv[1]).expanduser()); s = scored(df)
s["after10"] = s["after"]/10; s["log_lines"] = np.log(s["after_lines"].clip(lower=1)); s["log_changed"] = np.log1p(s["changed"])
inf = informative(s)
inf = inf.assign(dev=inf["after"] - inf.groupby("task")["after"].transform("mean"))
print("within-task SD of after score", round(inf["dev"].std(), 2), "IQR", inf["dev"].quantile([.25,.75]).round(2).tolist())
for cols in (["after10"], ["after10","log_lines"], ["after10","log_changed"], ["after10","log_lines","log_changed"]):
    f = clogit(inf, cols); b, e = f.params["after10"], f.bse["after10"]
    print(cols, "OR/10", round(math.exp(b),2), "CI", round(math.exp(b-1.96*e),2), round(math.exp(b+1.96*e),2), "p", round(f.pvalues["after10"],4))
print("corr within task: after vs log_lines", round(np.corrcoef(inf["dev"], inf["log_lines"]-inf.groupby("task")["log_lines"].transform("mean"))[0,1],2))
print("corr within task: after vs log_changed", round(np.corrcoef(inf["dev"], inf["log_changed"]-inf.groupby("task")["log_changed"].transform("mean"))[0,1],2))
