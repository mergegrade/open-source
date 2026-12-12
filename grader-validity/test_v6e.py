"""Tests for v6e_prepare.py and v6e_analyze.py (made-up patches and scores):
uv run --python 3.12 --with pytest --with pandas --with numpy --with scipy --with statsmodels pytest -q test_v6e.py"""
from v6e_analyze import reading, resolve_scores, run_scores, wmean
from v6e_prepare import apply_section, classify, safe_path, is_source, is_test, language_name, section_info, sections

PATCH = """diff --git a/src/a.rs b/src/a.rs
index 1..2 100644
--- a/src/a.rs
+++ b/src/a.rs
@@ -1,2 +1,2 @@
 fn a() {}
-fn b() {}
+fn c() {}
diff --git a/src/new.ts b/src/new.ts
new file mode 100644
--- /dev/null
+++ b/src/new.ts
@@ -0,0 +1,2 @@
+export const x = 1;
+export const y = 2;
diff --git a/old.go b/old.go
deleted file mode 100644
--- a/old.go
+++ /dev/null
@@ -1 +0,0 @@
-package old
diff --git a/README.md b/README.md
--- a/README.md
+++ b/README.md
@@ -1 +1 @@
-x
+y
"""


def test_sections_and_status():
    secs = sections(PATCH)
    assert len(secs) == 4
    infos = [section_info(s) for s in secs]
    assert [i["status"] for i in infos] == ["modified", "added", "deleted", "modified"]
    assert infos[0]["added"] == ["fn c() {}"] and infos[0]["removed"] == ["fn b() {}"]
    assert infos[1]["old"] is None and infos[2]["new"] is None


def test_rename_header():
    sec = "diff --git a/x/old.java b/x/new.java\nsimilarity index 90%\nrename from x/old.java\nrename to x/new.java\n@@ -1 +1 @@\n-a\n+b\n"
    info = section_info(sec)
    assert (info["old"], info["new"], info["status"]) == ("x/old.java", "x/new.java", "renamed")


def test_classify_and_routes():
    infos = {i["new"] or i["old"]: i for i in map(section_info, sections(PATCH))}
    assert classify("src/a.rs", infos["src/a.rs"]) is None
    assert classify("old.go", infos["old.go"]) == "deleted"
    assert classify("README.md", infos["README.md"]) == "not_source"
    assert classify("vendor/lib.go", infos["src/a.rs"]) == "generated"
    assert classify("api/x.pb.go", infos["src/a.rs"]) == "generated"
    assert classify("src/a.rs", {**infos["src/a.rs"], "added": ["x" * 1000]}) == "generated"
    assert language_name("a.ts") is None and language_name("a.h") == "C++" and language_name("a.c") == "C"
    assert not is_source("types.d.ts") and is_source("a.kt")
    assert is_test("src/__tests__/a.ts") and is_test("pkg/foo_test.go") and is_test("FooTest.java") and not is_test("src/contest.rs")


def test_unsafe_paths_are_left_out():
    assert not safe_path("/etc/x.rs") and not safe_path("a/../../x.rs") and not safe_path("")
    assert safe_path("src/a..b.rs") and safe_path(None)
    info = section_info("diff --git a/../x.rs b/../x.rs\n@@ -1 +1 @@\n-a\n+b\n")
    assert classify("../x.rs", info) == "unsafe_path"
    link = section_info("diff --git a/l.rs b/l.rs\nnew file mode 120000\n--- /dev/null\n+++ b/l.rs\n@@ -0,0 +1 @@\n+/etc/passwd\n")
    assert classify("l.rs", link) == "unsafe_path"


def test_apply_section_modified_and_added():
    secs = sections(PATCH)
    assert apply_section("fn a() {}\nfn b() {}\n", section_info(secs[0]), secs[0]) == "fn a() {}\nfn c() {}\n"
    assert apply_section(None, section_info(secs[1]), secs[1]) == "export const x = 1;\nexport const y = 2;\n"
    assert apply_section("something else\n", section_info(secs[0]), secs[0]) is None


def f(path, outcome="ok", changed=10, lines=100, status="modified", test="0", route="research", old=""):
    return {"path": path, "old_path": old, "outcome": outcome, "changed_lines": str(changed), "after_lines": str(lines),
            "status": status, "test": test, "route": route, "after_sha256": "s" + path, "before_sha256": "b" + path}


def test_wmean_floors_weights():
    assert wmean([]) is None
    assert wmean([(80, 0), (60, 0)]) == 70
    assert wmean([(80, 300), (60, 100)]) == 75


def test_run_scores_patch_coverage_change_nontest():
    files = [f("a.rs", lines=300, changed=40), f("t/a_test.rs", lines=100, changed=10, test="1"), f("n.rs", status="added", lines=100, changed=50),
             f("big.rs", outcome="too_long", changed=10), f("gen/x.rs", outcome="generated", changed=999), f("README.md", outcome="not_source")]
    score = {"after:a.rs:sa.rs": 80.0, "after:t/a_test.rs:st/a_test.rs": 60.0, "after:n.rs:sn.rs": 70.0, "before:a.rs:ba.rs": 76.0}
    r = run_scores(files, score, [])
    assert r["kept_files"] == 4 and r["scored_files"] == 3
    assert r["changed_total"] == 110 and abs(r["coverage"] - 100 / 110) < 1e-9
    assert r["patch"] == (80 * 300 + 60 * 100 + 70 * 100) / 500
    assert r["patch_mean"] == 70 and r["patch_min"] == 60
    assert r["patch_change"] == 4.0  # only a.rs has a before score
    assert r["patch_nontest"] == (80 * 300 + 70 * 100) / 400
    assert "patch_group" not in r  # not a TS/JS run


def test_run_scores_group_replaces_members():
    files = [f("a.ts", route="product", lines=100), f("a_part.ts", status="added", route="product", lines=100), f("z.ts", route="product", lines=100)]
    score = {"after:a.ts:sa.ts": 90.0, "after:a_part.ts:sa_part.ts": 90.0, "after:z.ts:sz.ts": 60.0, "group:a.ts:g1": 70.0}
    groups = [{"source": "a.ts", "members": "a_part.ts", "group_sha256": "g1", "group_lines": "200"}]
    r = run_scores(files, score, groups)
    assert r["patch"] == 80.0
    assert r["patch_group"] == (70 * 200 + 60 * 100) / 300
    # A group too long to score as one file falls back to the separate files.
    assert run_scores(files, {k: v for k, v in score.items() if not k.startswith("group:")}, groups)["patch_group"] == 80.0


def test_resolve_scores_reuses_v6():
    v6 = [{"key": "after:m:t", "status": "scored", "score": 71.5}, {"key": "before:t", "status": "too_large"}]
    rows = [{"key": "after:p:s1", "reused": "after:m:t"}, {"key": "before:p:s0", "reused": "before:t"}, {"key": "after:q:s2", "status": "scored", "score": 64.0}]
    assert resolve_scores(rows, v6) == {"after:p:s1": 71.5, "after:q:s2": 64.0}


def test_reading_rules():
    assert reading({"or_per_10": 1.4, "ci": [1.05, 1.9], "tasks": 60}, {"ci": [0.01, 0.05]}) == {"patch": "pass", "better_than_file": True, "not_worse": True}
    assert reading({"or_per_10": 1.4, "ci": [1.05, 1.9], "tasks": 40}, {"ci": [-0.02, 0.05]})["patch"] == "inconclusive"
    assert reading({"or_per_10": 1.0, "ci": [0.92, 1.1], "tasks": 80}, {"ci": [-0.05, 0.01]}) == {"patch": "no effect", "better_than_file": False, "not_worse": False}
    assert reading({"error": "singular"}, {})["patch"] == "no fit"
