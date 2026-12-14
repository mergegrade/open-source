import numpy as np
import pandas as pd

from h19_analyze import concordance_diff, evaluate, pair_counts, verdict
from h19_collect import DAY, parse_log, window_counts


def test_window_counts_use_half_open_windows_before_the_base():
    t = 1_800_000_000
    commits = [(t, "a@x", 10), (t - 89 * DAY, "b@x", 5), (t - 90 * DAY, "a@x", 7), (t - 200 * DAY, "c@x", 1), (t + 1, "d@x", 99)]
    out = window_counts(commits, t)
    assert (out["commits_90"], out["authors_90"], out["churn_90"]) == (2, 2, 15)
    assert (out["commits_180"], out["authors_180"], out["churn_180"]) == (3, 2, 22)
    assert out["commits_365"] == 4


def test_parse_log_reads_time_author_and_churn():
    text = "\x011700000000\tA@Example.com\n\n3\t2\tsrc/a.ts\n\x011690000000\tb@example.com\n\n-\t-\tsrc/a.ts\n"
    assert parse_log(text) == [(1700000000, "a@example.com", 5), (1690000000, "b@example.com", 0)]
    assert parse_log("") == []


def synthetic(effect, n_prs=150, seed=5):
    rng = np.random.default_rng(seed)
    rows = []
    for p in range(n_prs):
        for _ in range(5):
            score, commits = rng.normal(75, 8), int(rng.poisson(4))
            logit = -1 - 0.5 * (score - 75) / 10 + effect * (np.log1p(commits) - 1.5)
            rows.append({"pr_key": f"r#{p}", "score10": score / 10, "log_lines": rng.normal(5, 0.5), "log_changed": rng.normal(3, 1), "new": int(rng.random() < 0.1), "log_commits_180": np.log1p(commits), "group": int(rng.random() < 1 / (1 + np.exp(-logit)))})
    return pd.DataFrame(rows)


def test_a_real_history_effect_passes_and_none_does_not():
    strong = evaluate(synthetic(1.5), "log_commits_180")
    assert strong["verdict"] == "pass" and strong["lr"]["coef"] > 0 and strong["diff"]["lo"] > 0
    none = evaluate(synthetic(0.0), "log_commits_180")
    assert none["verdict"] == "not supported"


def test_verdict_rules():
    lr = {"p": 0.001, "coef": 0.4}
    assert verdict(150, lr, {"lo": 0.01}) == "pass"
    assert verdict(150, lr, {"lo": -0.01}) == "association only"
    assert verdict(150, {"p": 0.001, "coef": -0.4}, {"lo": 0.01}) == "opposite"
    assert verdict(150, {"p": 0.2, "coef": 0.4}, {"lo": 0.01}) == "not supported"
    assert verdict(80, lr, {"lo": 0.01}).startswith("no verdict")


def test_pair_counts_and_difference():
    df = pd.DataFrame({"pr_key": ["a", "a", "a", "b", "b"], "group": [1, 0, 0, 1, 0], "x": [3, 1, 3, 0, 1], "y": [0, 1, 2, 0, 1]})
    cx, cy = pair_counts(df, "x"), pair_counts(df, "y")
    assert cx.loc["a"].tolist() == [1.5, 2] and cx.loc["b"].tolist() == [0, 1]
    d = concordance_diff(cx, cy, boot=200)
    assert abs(d["a"] - 0.5) < 1e-9 and d["b"] == 0 and d["lo"] <= d["diff"] <= d["hi"]
