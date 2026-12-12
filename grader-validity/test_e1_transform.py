"""Tests for e1_transform.py:  uv run --python 3.12 --with pytest pytest -q test_e1_transform.py"""
import ast

from e1_transform import movable, n1, n2, p1, permutation, public_names, s1, top_level_functions, transform_all

SRC = '''"""Module docstring."""
from .base import Base

LIMIT = 3


def add(a, b):
    total = a + b
    return total


# Doubles.
def twice(x):
    return add(x, x)


def clamp(value, *, upper=LIMIT):
    biggest = upper
    return value if value < biggest else biggest


def describe(name):
    parts = [p.strip() for p in name.split(",")]
    def inner():
        return len(parts)
    return f"{name}:{inner()}:{twice(LIMIT)}"


REGISTRY = {"add": add}
'''


def test_permutation_never_identity():
    for n in range(2, 8):
        assert permutation(n) != list(range(n))
    assert permutation(5, 1) == permutation(5, 1)


def test_counts_and_movable_excludes_module_level_users():
    assert top_level_functions(SRC) == 4
    assert [m["name"] for m in movable(SRC)] == ["twice", "clamp", "describe"]


def test_n1_reformats():
    r = n1(SRC)
    ast.parse(r["text"])
    assert r["width"] in (80, 120)
    assert public_names(r["text"]) == public_names(SRC)


def test_n2_reorders_and_keeps_text():
    r = n2(SRC)
    ast.parse(r["text"])
    assert r["text"] != SRC
    assert "# Doubles.\ndef twice(x):" in r["text"]
    assert r["text"].index("def add") < r["text"].index("REGISTRY")


def test_s1_moves_bottom_half_and_keeps_public_names():
    r = s1("pkg/mod.py", SRC)
    assert r["part_path"] == "pkg/mod_part.py"
    assert r["moved"] == 1
    assert "def describe" not in r["main"]
    assert "from .mod_part import describe" in r["main"]
    assert "from .mod import LIMIT, twice" in r["part"]
    ast.parse(r["main"]); ast.parse(r["part"])
    assert public_names(r["main"]) == public_names(SRC)


def test_p1_renames_locals_and_params_only():
    r = p1(SRC)
    t = r["text"]
    ast.parse(t)
    assert "total" not in t and "biggest" not in t
    assert "def add(v" in t  # comprehension variables are their own scope and stay
    assert ".split(" in t and ".strip()" in t
    assert "upper=LIMIT" not in t and "=LIMIT" in t
    assert public_names(t) == public_names(SRC)


def test_transform_all_ok():
    report, _ = transform_all("pkg/mod.py", SRC)
    for tid in ("N1", "N2", "S1", "P1"):
        assert report[tid]["status"] == "ok", report[tid]
