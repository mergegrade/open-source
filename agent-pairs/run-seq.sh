#!/bin/sh
# Sequential preparation (one process at a time): task checks, then the remaining calibration.
cd "$(dirname "$0")"
E="env -i PATH=$PATH HOME=$HOME USER=$USER LOGNAME=$LOGNAME"
$E CI=true node 4-check-tasks.mjs >> logs/check-seq.log 2>&1
$E node 5-calibrate.mjs >> logs/calib-seq.log 2>&1
echo SEQ-DONE >> logs/calib-seq.log
