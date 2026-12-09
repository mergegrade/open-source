import numpy as np
import pandas as pd

from mi_index import CRITERIA, concordance_within, criteria_frame, fit_weights, index, lopo, size_quartile
from mi_v4 import compare


def synthetic(n=300, seed=5):
    rng = np.random.default_rng(seed)
    df = pd.DataFrame({k: rng.uniform(1, 5, n).round(1) for k in CRITERIA})
    df["lines"] = rng.integers(40, 900, n)
    df["project"] = [f"p{i % 5}" for i in range(n)]
    latent = 1.2 * df["cohesion"] + 0.8 * df["analysability"] - 0.6 * np.log(df["lines"]) + rng.logistic(0, 1, n)
    df["expert"] = pd.qcut(latent, 4, labels=False)
    df["score"] = 20 * df[CRITERIA].mean(axis=1)
    return df


def test_weights_follow_signal_and_stay_non_negative():
    w = fit_weights(synthetic())
    assert all(v >= 0 for v in w.values())
    assert w["cohesion"] > w["naming"] and w["analysability"] > w["comments"]


def test_index_scale_and_criteria_frame():
    crit = criteria_frame([{k: {"score": 5} for k in CRITERIA}, {k: 0 for k in CRITERIA}, None])
    w = {k: 1.0 for k in CRITERIA}
    s = index(crit, w)
    assert s[0] == 100 and s[1] == 0 and np.isnan(s[2])


def test_lopo_index_beats_equal_weights_when_signal_is_concentrated():
    df = synthetic(n=500)
    pooled, per = lopo(df, ["score"])
    assert len(per) == 5 and pooled["index"] > pooled["score"]
    g, t = concordance_within(df, "score", size_quartile(df))
    assert t > 0 and 0 <= g / t <= 1


def test_compare_rule():
    assert compare(0.01, 0.05) == "index better"
    assert compare(-0.05, -0.01) == "index worse"
    assert compare(-0.015, 0.018) == "same"
    assert compare(-0.04, 0.03) == "inconclusive"
