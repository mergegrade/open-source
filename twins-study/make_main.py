# Main plan from the tasks the pilot kept: C0, T1, T2 twice each, order shuffled with a fixed seed.
# usage: python3 make_main.py ta tb ... > main.csv
import random, sys
runs = [(t, a, r) for t in sys.argv[1:] for a in ("C0", "T1", "T2") for r in (1, 2)]
random.Random(20261220).shuffle(runs)
print("id,task,arm")
for i, (t, a, r) in enumerate(runs, start=11):
    print(f"q{i:02d},{t},{a}")
