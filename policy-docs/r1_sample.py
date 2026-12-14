"""Write r1-order.csv: the sampling frame in the fixed random order (seed 20261214)."""
import csv
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent
FRAME = HERE.parent / "grader-validity" / "v2c-repos.csv"
SEED = 20261214


def main():
    rows = list(csv.DictReader(FRAME.open()))
    random.Random(SEED).shuffle(rows)
    with (HERE / "r1-order.csv").open("w", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["order", "repo", "language", "stars", "default_branch"])
        for index, row in enumerate(rows, 1):
            writer.writerow([index, row["repo"], row["language"], row["stars"], row["default_branch"]])
    print(len(rows), "repositories ordered")


if __name__ == "__main__":
    main()
