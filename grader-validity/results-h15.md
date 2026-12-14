# H15 and H16 results: where and how an improvement instruction works

Runs: 120 ({'ok': 120}). Files per band: {'low': 20, 'middle': 20, 'high': 20}. Structural rule against the Aside audit: 65.0%.

## H16: product fix prompt (P) against a generic instruction (G)

- Structural change: P 53.3%, G 30.0%, difference +23.3 points (95% CI +8.3 to +38.3), 60 files.
- Valid (tests, types, same exports): P 86.7%, G 100.0%, difference -13.3 points (95% CI -21.7 to -5.0).
- **Verdict: no verdict (structural rule agrees with the audit on 65%, below 85%)** (pass: +10 points or more with the lower bound above 0, and validity no more than 5 points lower).

## H15: is the middle band where it works?

Bands are terciles of the candidates under 85 (cuts 67.4 and 76.4), because only 2 candidates scored under 50 (Amendment 2). This compares 47–67, 68–76 and 77–84; the under-50 part of H15 is not tested.

- Improved (valid and score +1.7 or more), both prompts: low 72.5%, middle 47.5%, high 47.5%.
- Middle minus low -25.0 points (95% CI -45.0 to -2.5); middle minus high +0.0 points (95% CI -22.5 to +22.5).
- **Tercile comparison: not supported** (pass: both differences +15 points or more with lower bounds above 0). H15 as stated: not testable with these files.
- Improved against the start score, logistic slope per 10 points: -0.53 (95% CI -0.97 to -0.10).

## Secondary (no verdict)

- Improved share, P minus G: +38.3 points (95% CI +25.0 to +51.7).
- Structural change where both runs of a file are valid: +26.9 points (95% CI +11.5 to +42.3), 52 files.
- Valid share by band: low 95.0%, middle 85.0%, high 100.0%.
- Structural rules fired (share of runs): extract_function 34.2%, extract_module 4.2%, flatten 28.3%.
- Improved by band, prompt G: low 55.0%, middle 30.0%, high 25.0%
- Improved by band, prompt P: low 90.0%, middle 65.0%, high 70.0%

| band | prompt | runs | changed | valid | structural | improved | mean score change | median lines changed (target / outside) | median output tokens |
|---|---|---|---|---|---|---|---|---|---|
| low | G | 20 | 100.0% | 100.0% | 50.0% | 55.0% | +2.58 | 36 / 0 | 3337 |
| low | P | 20 | 100.0% | 90.0% | 80.0% | 90.0% | +10.39 | 196 / 0 | 7352 |
| middle | G | 20 | 100.0% | 100.0% | 20.0% | 30.0% | +1.16 | 38 / 0 | 3142 |
| middle | P | 20 | 100.0% | 70.0% | 55.0% | 65.0% | +5.57 | 106 / 0 | 5836 |
| high | G | 20 | 100.0% | 100.0% | 20.0% | 25.0% | +1.05 | 28 / 0 | 2266 |
| high | P | 20 | 100.0% | 100.0% | 25.0% | 70.0% | +2.35 | 36 / 0 | 3662 |
