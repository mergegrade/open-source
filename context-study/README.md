# Context-size study

Does a long earlier conversation make a coding agent skip "check your code against existing functions"? See `PREREGISTRATION.md`.

```
export REPO=<mergegrade-app clone> WROOT=<empty folder> LOGS=<output folder> CAP=30
python3 ctx.py setup
python3 ctx.py fill app-1        # and app-2; app-4 for the size check
python3 ctx.py probe app-1
python3 ctx.py lane pilot.csv app-1   # and app-2, side by side
python3 pilot.py "$LOGS"
```

Diffs and stream logs hold private code and stay on the machine that ran them.
