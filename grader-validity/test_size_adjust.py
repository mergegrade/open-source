"""Tests for size_adjust.py (made-up numbers):
uv run --python 3.12 --with pytest --with pandas --with scipy --with statsmodels pytest -q test_size_adjust.py"""
import numpy as np
import pandas as pd

from size_adjust import Adjuster, expert_difference, judge, language, paired, reading, split_gains


def reference(b=-5.0):
    rows = []
    for lang, base in (("TS/JS", 90), ("Python", 70)):
        for n in np.geomspace(20, 1500, 120):
            rows.append({"language": lang, "lines": n, "score": base + b * np.log(n)})
    return pd.DataFrame(rows)


def test_slope_ignores_language_level_and_linear_removes_length():
    adj = Adjuster(reference())
    assert abs(adj.b + 5) < 1e-9
    out = adj.linear([90 - 5 * np.log(50), 90 - 5 * np.log(800)], [50, 800])
    assert abs(out[0] - out[1]) < 1e-9
    assert adj.linear([60], [200])[0] == 60  # unchanged at the centre length
    assert adj.linear([60], [1])[0] == adj.linear([60], [10])[0]  # held to 10 lines


def test_percentile_is_against_files_of_similar_length():
    ref = pd.DataFrame({"language": "Go", "lines": [50] * 100 + [1000] * 100, "score": [80.0] * 100 + [40.0] * 100})
    assert Adjuster(ref).percentile([60, 60, 80], [50, 1000, 50]).tolist() == [0, 100, 50]


def test_language_routes():
    assert language("a/b.tsx") == ("product", "TS/JS") and language("x.py") == ("product", "Python")
    assert language("A.java") == ("research", "Java") and language("a.h") == ("research", "C++")


def test_paired_and_expert_difference_signs():
    a, b = {i: (3, 4) for i in range(5)}, {i: (2, 4) for i in range(5)}
    d = paired(a, b)
    assert d["difference"] == 0.25 and d["ci"] == [0.25, 0.25]
    df = pd.DataFrame({"expert": [1, 2, 3, 4], "score": [4, 3, 2, 1], "adj": [1, 2, 3, 4]})
    e = expert_difference(df, "adj")
    assert (e["adjusted"], e["raw"], e["difference"]) == (1.0, 0.0, 1.0)


def test_split_gain_is_line_weighted():
    e1 = pd.DataFrame([("1", "original", 70, 300), ("1", "S1_main", 72, 200), ("1", "S1_part", 75, 100), ("2", "original", 70, 10)], columns=["id", "version", "score", "lines"])
    assert split_gains(e1, "score") == {"1": 3.0}


def test_reading_rules():
    assert [judge(c) for c in ([0.01, 0.1], [-0.1, -0.01], [-0.02, 0.1], [-0.05, 0.1])] == ["better", "worse", "not worse", "unclear"]
    ok, bad, s = {"ci": [-0.01, 0.02]}, {"ci": [-0.05, -0.01]}, {"ci90": [-0.5, 0.5]}
    assert reading(ok, ok, ok, s, 0.05)["decision"] == "propose for the product"
    assert reading(ok, ok, bad, s, 0.05)["decision"].startswith("leave")
    assert reading(ok, ok, ok, s, 0.2)["decision"].startswith("inconclusive")
    assert reading(ok, ok, ok, {"ci90": [-3, -2]}, 0.05)["removes_length"] is False
