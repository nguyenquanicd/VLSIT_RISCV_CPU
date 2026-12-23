#!/usr/bin/env python3
# AI-GENERATED (Claude Opus 5.6). BUG-023 work script: 2-hart RV32 builds (profile 0) and runs.
# Usage (from verification/rv32_dual): python docs/bug_fix/BUG-023/trial.py <rv32|pipe32> <tag> <filelist> [jobs]
#   rv32: testbench of verification/rv32_profile; pipe32: verification/pipe_profile with PARA_TIMING_PIPE = 3.
# Builds (skipped when the executable exists), then runs hpm_shadow.py and TC-01 to TC-10.
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path.insert(0, str(HERE.parent / 'BUG-006'))
import sim_flows as S                                  # noqa: E402  (tool paths, RAM gate, extra runtime file)


def main():
    kind, tag, fl = sys.argv[1:4]
    jobs = int(sys.argv[4]) if len(sys.argv) > 4 else 3
    if kind == 'rv32':
        R = S.R
        R.FILELIST, R.FL_TAG, R.BASE64 = Path(fl), tag, False
        exe = R.HERE / 'build' / R.cfg_name(2, 0, 32) / 'Vtb_rv32_cluster.exe'
        build = lambda: R.build(2, 0, jobs, 32)
        run = lambda tc: R.run_case(tc, 2, 0, tag='bug023_%s_%s' % (tag, tc), xlen=32)
    else:
        os.environ['VLSIT_PIPE_TAG'] = tag
        spec = importlib.util.spec_from_file_location('pipe_run', ROOT / 'verification/pipe_profile/run.py')
        R = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(R)
        R.VERILATOR, R.VROOT, R.GXX, R.FILELIST32 = S.R.VERILATOR, S.R.VROOT, S.R.GXX, Path(fl)
        exe = R.HERE / 'build' / R.cfg_name(2, 0, 3, 32) / 'Vtb_rv32_cluster.exe'
        build = lambda: R.build(2, 0, 3, jobs, 32)
        run = lambda tc: R.run_case(tc, 2, 0, 3, 32)
    S.R.subprocess.run = S.gated                       # subprocess is one module: both runners use the gate
    if not exe.exists() and build():
        return 1
    S.R.subprocess.run = S._run
    h = subprocess.run([sys.executable, str(HERE / 'hpm_shadow.py'), str(exe), str(ROOT / 'verification/rv32_dual/runs' / ('bug023_%s_%s' % (kind, tag))), '2'],
                       capture_output=True, text=True)
    print('HPM %s %s exit %d\n%s' % (kind, tag, h.returncode, h.stdout), flush=True)
    bad = [tc for tc in ['TC-%02d' % i for i in range(1, 11)] if (run(tc) or {}).get('verdict') != 'PASS']
    print('TC-01..10 %s %s: %d of 10 PASS, not passing: %s' % (kind, tag, 10 - len(bad), bad), flush=True)
    return h.returncode or bool(bad)


if __name__ == '__main__':
    sys.exit(main())
