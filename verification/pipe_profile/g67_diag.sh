#!/usr/bin/env bash
# G6/G7 checking runs: diagnostic builds with the probes of diag_g6 (profile 2, PIPE 3), options off (00) and on (11).
# Usage (from any folder): verification/pipe_profile/g67_diag.sh <test list>
# Output: per build and test the verdict and the VBCHK and LLCRCHK lines of the probes.
cd "$(dirname "$0")"
TCS="$*"
for g in 0 1; do
  export VLSIT_G6=$g VLSIT_G7=$g VLSIT_PIPE_TAG=diag67
  B=$([ $g = 1 ] && echo on || echo off)
  export VLSIT_PIPE_EXTRA_SV="$(pwd -W)/diag_g6/probe_vbmatch.sv $(pwd -W)/diag_g6/bind_g6_$B.sv"
  python run.py build --profile 2 --pipe 3 --jobs 4 || { echo "BUILD FAILED G6=G7=$g"; continue; }
  python run.py run $TCS --profile 2 --pipe 3 > /dev/null
  N=$( [ $g = 1 ] && echo rv32_2h_tp2_pipe3_g000011_diag67 || echo rv32_2h_tp2_pipe3_diag67 )
  for tc in $TCS; do
    L=runs/${tc}_$N/sim.log
    v=$(python -c "import json,sys; print(json.load(open('runs/${tc}_$N/result.json'))['verdict'])" 2>/dev/null)
    echo "G6=G7=$g $tc verdict=$v $(grep -h 'VBCHK G6' $L | tr -d '\r') | $(grep -h 'LLCRCHK in' $L | tr -d '\r') | mism_lines=$(grep -c 'MISMATCH' $L)"
  done
done
