import pandas as pd

from e2_analyze import CRITERIA, check_passes, comparison_label, order_consistency, pair_orders, pooled_within_sd, reading


def row(key, order, weighted, status="scored", value=None):
    crit = None if status == "identical" else {c: (weighted if value is None else value) for c in CRITERIA}
    return {"key": key, "order": order, "status": status, "weighted": weighted, "criteria": crit}


def test_pair_orders_means_both_orders_and_needs_both():
    df = pair_orders([row("m:t1", "before_first", 0.4), row("m:t1", "after_first", 0.2),
                      row("n:t1", "before_first", 0.3),
                      row("o:t1", "before_first", 0, "identical"), row("o:t1", "after_first", 0, "identical")])
    m = df.set_index("key")
    assert abs(m.loc["m:t1", "e2"] - 0.3) < 1e-9 and m.loc["m:t1", "both"]
    assert not m.loc["n:t1", "both"] and pd.isna(m.loc["n:t1", "e2"])
    assert m.loc["o:t1", "identical"] and m.loc["o:t1", "e2"] == 0 and m.loc["o:t1", "e2:naming"] == 0
    assert m.loc["m:t1", "model"] == "m" and m.loc["m:t1", "task"] == "t1"


def test_order_consistency_skips_identical_and_uses_band():
    df = pair_orders([row("a:t", "before_first", 0.5), row("a:t", "after_first", 0.2),
                      row("b:t", "before_first", 0.05), row("b:t", "after_first", -0.3),
                      row("c:t", "before_first", 0, "identical"), row("c:t", "after_first", 0, "identical")])
    assert order_consistency(df) == {"consistency": 0.5, "runs": 2}


def test_check_passes():
    assert check_passes(row("k", "before_first", 0.05))
    assert not check_passes(row("k", "before_first", 0.05, value=0.3))
    assert not check_passes(row("k", "before_first", 0.2, value=0.0))
    assert not check_passes({"status": "unscored", "weighted": None})


def test_pooled_within_sd_ignores_task_means():
    df = pd.DataFrame({"task": ["a", "a", "b", "b"], "x": [0.0, 2.0, 10.0, 12.0]})
    assert abs(pooled_within_sd(df, "x") - 2 ** 0.5) < 1e-9


def test_readings():
    assert comparison_label([0.01, 0.1]) == "better"
    assert comparison_label([-0.02, 0.1]) == "not worse"
    assert comparison_label([-0.05, 0.1]) == "worse"
    assert reading({"ci": [0.01, 0.1]}, {"pass": True}) == "better grader"
    assert reading({"ci": [-0.05, 0.1]}, {"pass": True}) == "size-robust but not better"
    assert reading({"ci": [0.01, 0.1]}, {"pass": False}) == "no gain"
