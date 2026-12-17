# S3b: a check after the fact (size and the gate)

Written by `s3b_posthoc.py`. Not part of the preregistered verdict.

If the gate knew nothing but size, it would pick the smaller PR of a pair equally often whether that PR was merged or closed.

- S3b (new sample): smaller PR merged: gate picks the smaller in 84 of 103 (81.6%); smaller PR closed: in 36 of 60 (60.0%); difference +21.6 points (+2.1 to +40.6, repositories resampled)
- S3 (test repositories): smaller PR merged: gate picks the smaller in 83 of 101 (82.2%); smaller PR closed: in 41 of 61 (67.2%); difference +15.0 points (-3.4 to +33.9, repositories resampled)
- Both: smaller PR merged: gate picks the smaller in 167 of 204 (81.9%); smaller PR closed: in 77 of 121 (63.6%); difference +18.2 points (+5.0 to +31.7, repositories resampled)
