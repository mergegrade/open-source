import numpy as np
import pandas as pd

from h15_analyze import analyze, h15_verdict, h16_verdict, report


def synthetic(p_structural, g_structural, improved_by_band, seed=1, per_band=20, p_valid=0.9, g_valid=0.9):
    rng = np.random.default_rng(seed)
    rows = []
    for b, band in enumerate(["low", "middle", "high"]):
        for i in range(per_band):
            for prompt in ("G", "P"):
                valid = int(rng.random() < (p_valid if prompt == "P" else g_valid))
                up = rng.random() < improved_by_band[band]
                rows.append({
                    "file_id": f"{band}-{i}", "band": band, "prompt": prompt, "status": "ok", "changed": 1, "valid": valid,
                    "score_before": 40 + 20 * b, "score_after": 40 + 20 * b + (5 if up else 0.5),
                    "structural": int(rng.random() < (p_structural if prompt == "P" else g_structural)),
                    "s_extract_function": 0, "s_extract_module": 0, "s_flatten": 0,
                    "lines_target": 30, "lines_outside": 0, "output_tokens": 4000,
                })
    return pd.DataFrame(rows)


def audit(agree=1.0, n=40):
    rule = np.arange(n) % 2
    aside = np.where(np.arange(n) < round(agree * n), rule, 1 - rule)
    return pd.DataFrame({"rule": rule, "aside": aside})


def test_clear_effects_pass_and_report_renders():
    runs = synthetic(0.7, 0.2, {"low": 0.1, "middle": 0.8, "high": 0.1})
    df, r = analyze(runs, audit())
    assert r["h16"]["verdict"] == "pass" and r["h16"]["structural"]["lo"] > 0
    assert r["h15"]["verdict"] == "pass"
    text = report(df, r)
    assert "Verdict: pass" in text and "Tercile comparison: pass" in text and "| middle | P | 20 |" in text
    assert "logistic slope" in text


def test_no_effect_is_not_a_pass():
    _, r = analyze(synthetic(0.3, 0.3, {"low": 0.3, "middle": 0.3, "high": 0.3}), audit())
    assert r["h16"]["verdict"] in ("inconclusive", "no difference")
    assert r["h15"]["verdict"] == "not supported"


def test_h16_needs_the_audit_and_validity():
    s, v = {"diff": 0.3, "lo": 0.1, "hi": 0.5}, {"diff": -0.02}
    assert h16_verdict(s, v, None).startswith("pending")
    assert h16_verdict(s, v, 0.8).startswith("no verdict")
    assert h16_verdict(s, v, 0.9) == "pass"
    assert h16_verdict(s, {"diff": -0.1}, 0.9) == "structure at a cost"
    assert h16_verdict({"diff": -0.3, "lo": -0.5, "hi": -0.1}, v, 0.9) == "opposite"
    assert h16_verdict({"diff": 0.02, "lo": -0.05, "hi": 0.08}, v, 0.9) == "no difference"
    assert h16_verdict({"diff": 0.12, "lo": -0.02, "hi": 0.25}, v, 0.9) == "inconclusive"


def test_h15_verdict_rules():
    d = lambda diff, lo: {"diff": diff, "lo": lo, "hi": diff + 0.2}
    assert h15_verdict({"middle_minus_low": d(0.3, 0.05), "middle_minus_high": d(0.2, 0.01)}) == "pass"
    assert h15_verdict({"middle_minus_low": d(0.3, 0.05), "middle_minus_high": d(0.2, -0.01)}) == "direction only"
    assert h15_verdict({"middle_minus_low": d(0.3, 0.05), "middle_minus_high": d(0.1, 0.01)}) == "not supported"


def test_timeouts_and_invalid_runs_are_not_improved():
    runs = synthetic(0.5, 0.5, {"low": 1, "middle": 1, "high": 1}, p_valid=0, g_valid=1)
    runs.loc[runs.index[1], "score_after"] = np.nan
    df, r = analyze(runs)
    assert df.loc[df["prompt"] == "P", "improved"].sum() == 0
    assert r["h16"]["valid"]["diff"] == -1 and r["h16"]["verdict"].startswith("pending")
    assert r["secondary"]["structural_where_both_valid"] is None
