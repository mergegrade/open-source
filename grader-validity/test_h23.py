import math
import random
import unittest

import h23_analyze as analyze
import h23_collect as collect


class Collect(unittest.TestCase):
    def test_source_filter(self):
        self.assertTrue(collect.is_source("src/router/trie.ts"))
        for path in ("src/router/trie.test.ts", "src/__tests__/a.ts", "docs/a.js", "types/a.d.ts", "vite.config.ts", "a.py", "packages/x/dist/a.js"):
            self.assertFalse(collect.is_source(path), path)

    def test_parse_added(self):
        log = "@aaa\n\nsrc/a.ts\nsrc/b.ts\n@bbb\n@ccc\n\nlib/c.js\n"
        self.assertEqual(collect.parse_added(log), [("aaa", "src/a.ts"), ("aaa", "src/b.ts"), ("ccc", "lib/c.js")])

    def test_directory(self):
        self.assertEqual(collect.directory("a.ts"), "")
        self.assertEqual(collect.directory("src/x/a.ts"), "src/x")

    def test_agent_trailer(self):
        self.assertTrue(collect.AGENT.search("fix\n\nCo-authored-by: Claude <noreply@anthropic.com>"))
        self.assertFalse(collect.AGENT.search("fix\n\nCo-authored-by: Jane Doe <jane@example.com>"))


def measured(functions, cc_sum, cc_max=0, status="ok", lines=100):
    return {"status": status, "functions": str(functions), "cc_sum": str(cc_sum), "cc_max": str(cc_max), "lines": str(lines)}


class Values(unittest.TestCase):
    def test_file_value(self):
        self.assertAlmostEqual(analyze.file_value(measured(4, 8), "mean"), math.log1p(2))
        self.assertAlmostEqual(analyze.file_value(measured(4, 8, 5), "max"), math.log1p(5))
        self.assertIsNone(analyze.file_value(measured(0, 0), "mean"))
        self.assertIsNone(analyze.file_value(measured(3, 3, status="parse_error"), "mean"))
        self.assertIsNone(analyze.file_value(None, "mean"))

    def test_unit_needs_three_measured_neighbours(self):
        units = [{"unit": "1", "repo": "r", "agent": "0"}]
        versions = [{"unit": 1, "repo": "r", "role": "new", "rev": "s", "path": "n.ts"}]
        versions += [{"unit": 1, "repo": "r", "role": role, "rev": "p", "path": f"{role}{i}.ts"} for role in ("neighbour", "placebo") for i in range(3)]
        measures = {("r", v["rev"], v["path"]): measured(2, 4) for v in versions}
        self.assertEqual(len(analyze.unit_rows(units, versions, measures, "mean")), 1)
        measures[("r", "p", "neighbour0.ts")] = measured(0, 0)
        self.assertEqual(analyze.unit_rows(units, versions, measures, "mean"), [])


def made(slope, repos=10, per_repo=30, seed=1):
    rnd = random.Random(seed)
    rows = []
    for r in range(repos):
        level = rnd.gauss(0, 2)  # a repository's own level must not count as following
        for _ in range(per_repo):
            x, z = level + rnd.gauss(0, 1), level + rnd.gauss(0, 1)
            rows.append({"repo": f"r{r}", "agent": False, "x": x, "z": z, "size": rnd.gauss(5, 1), "y": level + slope * (x - level) + rnd.gauss(0, 1)})
    return rows


class Fit(unittest.TestCase):
    def test_follows(self):
        result = analyze.fit(made(0.8))
        self.assertEqual(result["verdict"], "follows the neighbours")
        self.assertGreater(result["beta_neighbours"], 0.4)

    def test_repository_level_alone_is_not_following(self):
        self.assertEqual(analyze.fit(made(0.0))["verdict"], "no association of that size")

    def test_too_few(self):
        self.assertEqual(analyze.fit(made(0.8, repos=4))["verdict"], "none (too few units or repositories)")


if __name__ == "__main__":
    unittest.main()
