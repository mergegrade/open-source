import numpy as np
import pandas as pd

from v3_analyze import concordance, ordinal_lr, verdict


def synthetic(signal, n=200, seed=1):
    rng = np.random.default_rng(seed)
    lines = rng.integers(40, 900, n)
    quality = rng.normal(size=n)
    expert = np.digitize(quality - 0.002 * lines + rng.normal(0, 0.5, n), [-1.5, -0.5, 0.5])
    score = 70 + signal * 8 * quality + rng.normal(0, 4, n)
    return pd.DataFrame({"file": range(n), "project": "p", "lines": lines, "expert": expert, "score": score, "llm": score})


def test_signal_passes_and_noise_does_not():
    good = synthetic(1.0)
    coef, p = ordinal_lr(good, "score")
    assert coef > 0 and p < 0.01
    assert concordance(good, "score") > 0.65
    assert verdict(p, coef, concordance(good, "score")) == "pass"
    noise = synthetic(0.0)
    c = concordance(noise, "score")
    assert 0.4 < c < 0.6


def test_concordance_counts_ties_half():
    df = pd.DataFrame({"lines": [100] * 8, "expert": [1, 2] * 4, "score": [5] * 8})
    assert concordance(df, "score") == 0.5
