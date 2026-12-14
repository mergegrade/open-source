"""Tests for h22_analyze.py's pure parts: placing a comment from its diff hunk, and the null."""
import numpy as np

import h22_analyze as h
import h20_analyze as h20

FILE = ["import a", "", "def f():", "    x = 1", "    return x", "", "def g():", "    return 2"]


def test_header_and_tail_agree():
    hunk = "@@ -1,4 +3,3 @@ x\n def f():\n-    y = 0\n+    x = 1\n     return x"
    assert h.locate(hunk, FILE) == (5, "matched")


def test_tail_without_header():
    assert h.locate(" def g():\n+    return 2", FILE) == (8, "matched")


def test_left_side_dropped():
    assert h.locate("@@ -1,2 +1,1 @@\n def f():\n-    y = 0", FILE) == (None, "left_side")


def test_ambiguous_uses_header():
    lines = ["a", "", "b", ""]
    assert h.locate("@@ -3,2 +3,2 @@\n b\n+", lines) == (4, "matched")
    assert h.locate("@@ -1,1 +2,1 @@\n+", lines) == (2, "header")
    assert h.locate("+", lines) == (None, "ambiguous")


def test_null_all_lines_hit_when_findings_cover_file():
    rng = np.random.default_rng(1)
    s = h.null_shares([(5, [1, 2, 3, 4, 5], [3])], 1, 0, rng)
    assert (s == 1).all()


def test_file_values():
    assert h20.file_values([3, 20, 18]) == {"cc_max": 20, "cc_excess": 8, "cc_total": 41, "functions": 3}
    assert h20.file_values([]) == {"cc_max": 0, "cc_excess": 0, "cc_total": 0, "functions": 0}
