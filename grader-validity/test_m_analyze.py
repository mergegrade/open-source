"""Tests for m_analyze.py's decision helpers (made-up numbers)."""
import unittest

from m_analyze import boot, equivalence, wilson


class Helpers(unittest.TestCase):
    def test_equivalence_passes_near_zero(self):
        xs = [0.1, -0.2, 0.0, 0.3, -0.1, 0.2, -0.3, 0.1] * 5
        self.assertTrue(equivalence(xs)["pass"])

    def test_equivalence_fails_on_a_rise(self):
        xs = [1.5, 1.2, 1.8, 1.4, 1.6] * 8
        self.assertFalse(equivalence(xs)["pass"])

    def test_equivalence_fails_when_too_noisy(self):
        xs = [3.0, -3.0, 2.5, -2.5, 0.0, 4.0, -4.0, 0.2]
        r = equivalence(xs)
        self.assertLessEqual(abs(r["mean"]), 0.5)
        self.assertFalse(r["pass"])

    def test_wilson(self):
        lo, hi = wilson(95, 100)
        self.assertAlmostEqual(lo, 0.8883, places=3)
        self.assertGreater(hi, 0.95)
        self.assertEqual(wilson(0, 0), [None, None])

    def test_boot_is_seeded(self):
        xs = [1, 2, 3, 4, 5]
        self.assertEqual(boot(xs), boot(xs))


if __name__ == "__main__":
    unittest.main()
