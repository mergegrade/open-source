import numpy as np
import pandas as pd

from j1_analyze import MARGIN, paired_difference, verdict


def synthetic(n=200, seed=1, noise_new=4.0):
    rng = np.random.default_rng(seed)
    lines = rng.integers(40, 900, n)
    quality = rng.normal(size=n)
    expert = np.digitize(quality + rng.normal(0, 0.5, n), [-1.5, -0.5, 0.5])
    base = 70 + 8 * quality + rng.normal(0, 4, n)
    new = 70 + 8 * quality + rng.normal(0, noise_new, n)
    return pd.DataFrame({"lines": lines, "expert": expert, "score": new, "base_score": base})


def test_same_quality_wording_is_not_inferior():
    df = synthetic()
    diff, lo, hi = paired_difference(df, "score", "base_score", np.random.default_rng(0), boot=200)
    assert lo < diff < hi
    assert lo > MARGIN


def test_much_noisier_wording_fails_the_margin():
    df = synthetic(noise_new=40.0)
    _, lo, _ = paired_difference(df, "score", "base_score", np.random.default_rng(0), boot=200)
    assert lo < MARGIN
    assert verdict(0.001, 0.2, 0.7, lo) == "not shown"


def test_verdict_needs_all_three():
    assert verdict(0.001, 0.2, 0.7, -0.01) == "pass"
    assert verdict(0.02, 0.2, 0.7, -0.01) == "not shown"
    assert verdict(0.001, -0.2, 0.7, -0.01) == "not shown"
    assert verdict(0.001, 0.2, 0.6, -0.01) == "not shown"
