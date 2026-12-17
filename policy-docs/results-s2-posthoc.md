# S2: checks after the fact

Written by s2_posthoc.py. Descriptive, made after the results were known; not verdicts.

## Does cleaning first help more where the files scored lower?

Tasks in thirds by the mean score of the task's files before any cleanup; majority of the three labellers.

- CN, start score 45.6 to 59.2: C 7, N 3, same or split 0.
- CN, start score 59.3 to 69.9: C 8, N 1, same or split 1.
- CN, start score 72.8 to 77.9: C 7, N 3, same or split 0.
- GT-N, start score 45.6 to 59.2: GT 7, N 1, same or split 2.
- GT-N, start score 59.3 to 69.9: GT 6, N 4, same or split 0.
- GT-N, start score 72.8 to 77.9: GT 8, N 2, same or split 0.
- G-N, start score 45.6 to 59.2: G 4, N 4, same or split 2.
- G-N, start score 59.3 to 69.9: G 6, N 4, same or split 0.
- G-N, start score 72.8 to 77.9: G 5, N 5, same or split 0.

## Does the cleanup that gained more score read better?

- CN, smaller score gain of C's cleanup (-1.0 to 6.4): C 10, N 5, same or split 0.
- CN, larger score gain of C's cleanup (6.4 to 14.9): C 12, N 2, same or split 1.
- GT-N, smaller score gain of GT's cleanup (-0.3 to 1.5): GT 12, N 3, same or split 0.
- GT-N, larger score gain of GT's cleanup (1.6 to 8.0): GT 9, N 4, same or split 2.
- G-N, smaller score gain of G's cleanup (-1.0 to 0.4): G 7, N 8, same or split 0.
- G-N, larger score gain of G's cleanup (0.5 to 4.7): G 8, N 5, same or split 2.
- C against GT: C's cleanup gained more score in 28 of 30 tasks; the cleanup that gained more was preferred in 13 pairs and the other in 17.
