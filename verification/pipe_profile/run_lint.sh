#!/usr/bin/env bash
# Lint the pipeline-profile builds with Verilator, one build at a time.
# Usage (from the repository root):
#   verification/pipe_profile/run_lint.sh <log_dir> <core: 64|32> <tp list> <pipe list> [cpu_num]
# Example:
#   verification/pipe_profile/run_lint.sh /tmp/lint 64 "0 1 2" "0 1 2 3" 2
# Optional environment: G2 .. G7, G12, G10, G11D = 0|1 select the timing options PARA_TIMING_G2 .. PARA_TIMING_G7, PARA_TIMING_G12, PARA_TIMING_G10, PARA_TIMING_G11D (default 0);
# G11D_ID (1|2|4|8, default 4) and G11D_SUB (1|2|4, default 2) select the G11d page-cache sizes; G11F = 0|1 selects
# PARA_TIMING_G11F, G11F_ID (1|2|4, default 2) and G11F_SUB (1|2, default 1) its fetch page-cache sizes; G14A, G17, G18, G19, G24, G25, G15, G16, G20, G23, G23R, G8B = 0|1 (G25 needs G11D=G11F=1; G20 needs pipe 3; G23R needs G7=1).
# Output: one line per build, "<core> TP<tp> PIPE<pipe> warnings=<n> errors=<n>", and a log file per build.
# Exit code: 0 when every build has 0 warnings and 0 errors, 1 otherwise, 3 when Verilator is missing.
set -u
LOG="$1"; CORE="$2"; TPS="$3"; PIPES="$4"; CPU="${5:-2}"
export VERILATOR_ROOT="C:/Users/PC/Tools/oss-cad-suite/share/verilator"
V="C:/Users/PC/Tools/oss-cad-suite/bin/verilator_bin.exe"
[ -x "$V" ] || { echo "Verilator not found at $V"; exit 3; }
mkdir -p "$LOG"
INC="+incdir+rtl/common/third_party/axi_llc_locked/common_cells/include +incdir+rtl/common/third_party/axi_llc_locked/axi/include +incdir+rtl/common/third_party/apb/include +incdir+rtl/common/third_party/register_interface/include +incdir+rtl/common/third_party/tech_cells_generic/include +incdir+rtl/common/third_party/axi_llc/include"
if [ "$CORE" = "32" ]; then
  FL="rtl/pipe_profile/filelist_pipe_rv32.f"
  WAIVER="rtl/pipe_profile/lint/rv32_upstream_waivers_pipe.vlt"
else
  FL="rtl/pipe_profile/filelist_pipe.f"
  WAIVER=""
fi
# Report C.26 A9: flatten the repository filelist into a checkout-independent flat filelist read with -f.
FLAT="$LOG/flat_${CORE}.f"
python scripts/flat_filelist.py "$FL" "$FLAT" --manifest "$LOG/flat_${CORE}_manifest.json" > /dev/null || { echo "filelist flattening failed"; exit 3; }
rc=0
for tp in $TPS; do
  for pipe in $PIPES; do
    out="$LOG/p${CORE}_tp${tp}_pipe${pipe}_g${G2:-0}${G3:-0}${G4:-0}${G5:-0}${G6:-0}${G7:-0}${G12:-0}${G10:-0}${G11D:-0}${G11F:-0}${G14A:-0}${G17:-0}${G18:-0}${G19:-0}${G24:-0}${G25:-0}${G15:-0}${G16:-0}${G20:-0}${G23:-0}${G23R:-0}${G8B:-0}_id${G11D_ID:-4}s${G11D_SUB:-2}f${G11F_ID:-2}s${G11F_SUB:-1}.log"
    "$V" --lint-only --timing --timescale 1ns/1ps --top-module m_vlsit_riscv_cluster_axi_top \
      -GPARA_CPU_NUM=$CPU -GPARA_TIMING_PROFILE=$tp -GPARA_TIMING_PIPE=$pipe -GPARA_TIMING_G2=${G2:-0} -GPARA_TIMING_G3=${G3:-0} -GPARA_TIMING_G4=${G4:-0} -GPARA_TIMING_G5=${G5:-0} -GPARA_TIMING_G6=${G6:-0} -GPARA_TIMING_G7=${G7:-0} -GPARA_TIMING_G12=${G12:-0} -GPARA_TIMING_G10=${G10:-0} -GPARA_TIMING_G11D=${G11D:-0} -GPARA_TIMING_G11D_ID_ENTRIES=${G11D_ID:-4} -GPARA_TIMING_G11D_SUB_ENTRIES=${G11D_SUB:-2} -GPARA_TIMING_G11F=${G11F:-0} -GPARA_TIMING_G11F_ID_ENTRIES=${G11F_ID:-2} -GPARA_TIMING_G11F_SUB_ENTRIES=${G11F_SUB:-1} -GPARA_TIMING_G14A=${G14A:-0} -GPARA_TIMING_G17=${G17:-0} -GPARA_TIMING_G18=${G18:-0} -GPARA_TIMING_G19=${G19:-0} -GPARA_TIMING_G24=${G24:-0} -GPARA_TIMING_G25=${G25:-0} -GPARA_TIMING_G15=${G15:-0} -GPARA_TIMING_G16=${G16:-0} -GPARA_TIMING_G20=${G20:-0} -GPARA_TIMING_G23=${G23:-0} -GPARA_TIMING_G23R=${G23R:-0} -GPARA_TIMING_G8B=${G8B:-0} $WAIVER $INC -f "$FLAT" > "$out" 2>&1
    w=$(grep -c "%Warning" "$out"); e=$(grep -c "%Error" "$out")
    echo "$CORE TP$tp PIPE$pipe G2=${G2:-0} G3=${G3:-0} G4=${G4:-0} G5=${G5:-0} G6=${G6:-0} G7=${G7:-0} G12=${G12:-0} G10=${G10:-0} G11D=${G11D:-0} ID=${G11D_ID:-4} SUB=${G11D_SUB:-2} G11F=${G11F:-0} FID=${G11F_ID:-2} FSUB=${G11F_SUB:-1} G14A=${G14A:-0} G17=${G17:-0} G18=${G18:-0} G19=${G19:-0} G24=${G24:-0} G25=${G25:-0} G15=${G15:-0} G16=${G16:-0} G20=${G20:-0} G23=${G23:-0} G23R=${G23R:-0} G8B=${G8B:-0} warnings=$w errors=$e"
    if [ "$w" != "0" ] || [ "$e" != "0" ]; then rc=1; fi
  done
done
exit $rc
