"""S3b, a check made after the results were seen (not part of the preregistered verdict).

The gate fails larger PRs more often, and smaller PRs are merged more often. Does the gate lean to
the merged PR more than "it picks the smaller PR" explains? Among decided pairs with unequal
changed lines, the gate picks the smaller PR at some rate; if it knew nothing but size, that rate
would be the same whether the smaller PR is the merged one or the closed one.

  python3 s3b_posthoc.py     prints, and writes results-s3b-posthoc.md
"""
import random
from pathlib import Path

import s3_analyze as s3

HERE = Path(__file__).resolve().parent


def counts(pairs):
    """[smaller merged: gate picks smaller, gate picks larger; smaller closed: picks smaller, picks larger]."""
    out = [0, 0, 0, 0]
    for pair in pairs:
        gate, lines = s3.outcome(pair, "gate"), s3.outcome(pair, "lines")
        if gate in (0, 1) and lines in (0, 1):
            picks_smaller = gate == lines          # lines 0: the merged PR is the smaller one
            out[2 * lines + (0 if picks_smaller else 1)] += 1
    return out


def gap(units):
    a, b, c, d = (sum(u[i] for u in units) for i in range(4))
    if not (a + b and c + d):
        return None
    return a / (a + b) - c / (c + d)


def measure(rows):
    units = [counts(pairs) for pairs in s3.repo_pairs(rows).values()]
    a, b, c, d = (sum(u[i] for u in units) for i in range(4))
    rnd = random.Random(s3.SEED)
    draws = sorted(v for v in (gap([rnd.choice(units) for _ in units]) for _ in range(s3.ROUNDS)) if v is not None)
    low, high = draws[round(0.025 * (len(draws) - 1))], draws[round(0.975 * (len(draws) - 1))]
    return (f"smaller PR merged: gate picks the smaller in {a} of {a + b} ({100 * a / (a + b):.1f}%); smaller PR closed: in {c} of {c + d} "
            f"({100 * c / (c + d):.1f}%); difference {100 * gap(units):+.1f} points ({100 * low:+.1f} to {100 * high:+.1f}, repositories resampled)")


def main():
    new = [row for row in s3.read_csv("s3b-prs.csv") if row["role"] == "test"]
    old = [row for row in s3.read_csv("s3-prs.csv") if row["role"] == "test"]
    lines = ["# S3b: a check after the fact (size and the gate)", "", "Written by `s3b_posthoc.py`. Not part of the preregistered verdict.", "",
             "If the gate knew nothing but size, it would pick the smaller PR of a pair equally often whether that PR was merged or closed.", "",
             f"- S3b (new sample): {measure(new)}", f"- S3 (test repositories): {measure(old)}", f"- Both: {measure(new + old)}", ""]
    (HERE / "results-s3b-posthoc.md").write_text("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
