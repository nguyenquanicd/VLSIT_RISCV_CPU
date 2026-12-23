#!/usr/bin/env bash
# Validation chain of the BUG-001b fix (modified hpdcache_fxarb). Run from the repository root:
#   verification/pipe_profile/bug001b_chain.sh <scratch_log_dir>
# Prerequisite: the executable of the RTL before the fix is in verification/pipe_profile/build/rv32_2h_tp0_pipebase_prefix.
# Steps: lint (originals and 24 pipeline builds), rebuild of the original RTL, regression and non-global ASID tests on the
# before and after executables, diagnostic probe run, pipeline-profile suite and non-global ASID tests on PIPE 0 to 3.
# Output: log files in verification/pipe_profile and the file bug001b_chain.done when finished.
set -u
LOG="$1"; mkdir -p "$LOG"
PY="C:/Users/PC/AppData/Local/Programs/Python/Python312/python.exe"
export VERILATOR_ROOT="C:/Users/PC/Tools/oss-cad-suite/share/verilator"
V="C:/Users/PC/Tools/oss-cad-suite/bin/verilator_bin.exe"
INC="+incdir+rtl/common/third_party/axi_llc_locked/common_cells/include +incdir+rtl/common/third_party/axi_llc_locked/axi/include +incdir+rtl/common/third_party/apb/include +incdir+rtl/common/third_party/register_interface/include +incdir+rtl/common/third_party/tech_cells_generic/include +incdir+rtl/common/third_party/axi_llc/include"
P=verification/pipe_profile
# Filelists name paths as ${VLSIT_RISCV_ROOT}/...; Verilator expands it. Windows form (C:/...) for the native Verilator.
export VLSIT_RISCV_ROOT="$(pwd -W 2>/dev/null || pwd)"
TCS="TC-01 TC-02 TC-03 TC-04 TC-05 TC-06 TC-07 TC-08 TC-09 TC-10 PMP-NAPOT ASID-SW FP-LAT MUL-LAT CVT-LAT LD-LAT"
rm -f $P/bug001b_chain.done

# 1. lint of the two original builds and of the 24 pipeline builds
{ echo "original 64-bit:"; "$V" --lint-only --timing --timescale 1ns/1ps --top-module m_vlsit_riscv_cluster_axi_top -GPARA_CPU_NUM=2 -GPARA_TIMING_PROFILE=0 $INC -f rtl/non_coherence_cluster/filelist.f 2>&1 | grep -c "%Warning\|%Error"
  echo "original 32-bit:"; "$V" --lint-only --timing --timescale 1ns/1ps --top-module m_vlsit_riscv_cluster_axi_top -GPARA_CPU_NUM=2 -GPARA_TIMING_PROFILE=0 rtl/rv32_profile/lint/rv32_upstream_waivers.vlt $INC -f rtl/rv32_profile/filelist_rv32.f 2>&1 | grep -c "%Warning\|%Error"; } > $P/lint_bug001b_original.log 2>&1
( $P/run_lint.sh "$LOG/lint" 32 "0 1 2" "0 1 2 3" 2; $P/run_lint.sh "$LOG/lint" 64 "0 1 2" "0 1 2 3" 2 ) > $P/lint_bug001b.log 2>&1

# 2. rebuild the original RTL with the fix and run before/after
"$PY" $P/run.py build --pipe -1 --jobs 3 > $P/build_after_b.log 2>&1
VLSIT_PIPE_TAG=prefix "$PY" $P/run.py run $TCS --pipe -1 > $P/regress_prefix_b.log 2>&1
"$PY" $P/run.py run $TCS --pipe -1 > $P/regress_after_b.log 2>&1
ASID_NONGLOBAL=1 VLSIT_PIPE_TAG=prefix "$PY" $P/run.py run ASID-SW ASID-BACK --pipe -1 > $P/nonglobal_prefix_b.log 2>&1
ASID_NONGLOBAL=1 "$PY" $P/run.py run ASID-SW ASID-BACK --pipe -1 > $P/nonglobal_after_b.log 2>&1

# 3. diagnostic probe build of the fixed RTL: the probe must stay silent
VLSIT_PIPE_TAG=diagb VLSIT_PIPE_EXTRA_SV="$VLSIT_RISCV_ROOT/$P/diag_bug001b/probe.sv" "$PY" $P/run.py build --pipe -1 --jobs 3 > $P/build_diag_b.log 2>&1
ASID_NONGLOBAL=1 VLSIT_PIPE_TAG=diagb "$PY" $P/run.py run ASID-BACK --pipe -1 > $P/nonglobal_diag_b.log 2>&1
grep -h "PROBE" $P/runs/ASID-BACK_rv32_2h_tp0_pipebase_diagb/sim.log > $P/evidence/bug001b_probe_after_fix.log 2>&1

# 4. pipeline profiles
"$PY" $P/suite.py run --pipes 0 1 2 3 --keep > $P/suite_run_bug001b.log 2>&1
for p in 0 1 2 3; do ASID_NONGLOBAL=1 "$PY" $P/run.py run ASID-SW ASID-BACK --pipe $p 2>&1 | cut -c1-170; done > $P/nonglobal_pipes_b.log 2>&1
echo done > $P/bug001b_chain.done
