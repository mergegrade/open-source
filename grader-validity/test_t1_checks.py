"""Synthetic patches for T1's checks.

    uv run -q --python 3.12 --with pygments==2.19.2 --with lizard==1.17.31 --with pytest pytest -q test_t1_checks.py
"""
from t1_checks import h8, h9, is_test_path, parse_patch, run_checks

BEFORE = """package p

func Old(a int) int {
\treturn a + 1
}

func Keep(a int) int {
\treturn Old(a)
}
"""

# Renames Old to New in its definition but leaves the call in Keep: one leftover reference.
AFTER_LEFTOVER = """package p

func New(a int) int {
\treturn a + 1
}

func Keep(a int) int {
\treturn Old(a)
}
"""

PATCH_LEFTOVER = """diff --git a/p/x.go b/p/x.go
--- a/p/x.go
+++ b/p/x.go
@@ -1,9 +1,9 @@
 package p

-func Old(a int) int {
+func New(a int) int {
 \treturn a + 1
 }

 func Keep(a int) int {
 \treturn Old(a)
 }
"""


def test_parse_counts_added_and_removed():
    files = parse_patch(PATCH_LEFTOVER)
    assert len(files) == 1 and files[0].path == "p/x.go"
    assert len(files[0].added) == 1 and len(files[0].removed) == 1
    assert files[0].added[0][0] == 3


def test_leftover_and_unused():
    r = run_checks(PATCH_LEFTOVER, "p/x.go", BEFORE, AFTER_LEFTOVER)
    assert r["leftover"] == 1  # Old is gone as a definition, still called
    assert r["unused"] == 1  # New is defined and never used
    assert r["scope"] == 0 and r["dup"] == 0 and r["cc"] == 0


def test_clean_rename_has_no_leftover():
    after = AFTER_LEFTOVER.replace("return Old(a)", "return New(a)")
    patch = PATCH_LEFTOVER.replace(" \treturn Old(a)\n }\n", "-\treturn Old(a)\n+\treturn New(a)\n }\n")
    r = run_checks(patch, "p/x.go", BEFORE, after)
    assert r["leftover"] == 0 and r["unused"] == 0


BODY = "\n".join(f"\tx{i} := a * {i} + b - {i}" for i in range(12))


def test_duplicate_added_block_and_complexity():
    before = "package p\n\nfunc F(a, b int) int {\n" + BODY + "\n\treturn a\n}\n"
    added_fn = "\nfunc G(a, b int) int {\n\tif a > b {\n\t\treturn b\n\t}\n" + BODY + "\n\treturn a\n}\n"
    after = before + added_fn
    n0 = before.count("\n")
    plus = "".join("+" + l + "\n" for l in added_fn.split("\n")[:-1])
    patch = f"diff --git a/p/y.go b/p/y.go\n--- a/p/y.go\n+++ b/p/y.go\n@@ -{n0},1 +{n0},{added_fn.count(chr(10)) + 1} @@\n }}\n{plus}"
    r = run_checks(patch, "p/y.go", before, after)
    assert r["dup"] > 0  # G repeats F's body
    assert r["cc"] == 1  # the if in G
    assert r["unused"] == 1  # G is not called


def test_scope_ignores_tests_and_reviewed_file():
    patch = "".join(
        f"diff --git a/{p} b/{p}\n--- a/{p}\n+++ b/{p}\n@@ -1,1 +1,2 @@\n x\n+y\n"
        for p in ["src/a.go", "src/a_test.go", "other/b.go", "docs/README.md", "tests/test_c.py"]
    )
    r = run_checks(patch, "src/a.go", "x\n", "x\ny\n")
    assert r["scope"] == 2  # other/b.go and docs/README.md


def test_test_paths():
    for p in ["a/tests/x.py", "x_test.go", "src/__tests__/a.ts", "a.spec.ts", "FooTest.java", "test_x.py", "FooSpec.scala"]:
        assert is_test_path(p), p
    for p in ["src/contest.go", "latest.py", "attestation/x.rs"]:
        assert not is_test_path(p), p


def test_scores():
    row = {"dup": 1, "leftover": 0, "unused": 2, "scope": 1, "cc": 0, "added": 30, "deleted": 10}
    assert h8(row, "duplication") == 4  # dup doubled + unused + scope
    assert h8(row, "api_design") == 4  # unused doubled + dup + scope
    assert h8(row, "readability") == 3
    assert h9(row) == 0.75
    assert h9({**row, "added": 0, "deleted": 0}) is None


def test_definitions_across_languages():
    from t1_checks import definitions, tokens_by_line
    cases = {
        "x.go": ("func (c *Cacher) newEvent(e int) int {", {"newEvent"}),
        "y.go": ("\treturn Old(a)", set()),
        "x.cs": ("    public int Old(int a) { return Other(a); }", {"Old"}),
        "x.java": ("  void run() { helper(1); }", {"run"}),
        "x.rs": ("pub fn parse(a: i32) -> i32 { inner(a) }", {"parse"}),
        "x.ts": ("export function load(a) { return call(a) }", {"load"}),
        "x.py": ("class Box(Base):", {"Box"}),
        "x.scala": ("  def size(a: Int): Int = count(a)", {"size"}),
        "x.cpp": ("static int compute(int a) { return g(a); }", {"compute"}),
    }
    for path, (line, want) in cases.items():
        assert set(definitions(tokens_by_line(path, [line])[0])) == want, path
