"""Feature tests feat_param_accept and feat_param_range_error (elaboration only).

feat_param_accept      : the TOP accepts PARA_TIMING_PIPE 0..3 on the pipeline build (expected pass) and the baseline
                         TOP, which has no such parameter, rejects it (expected fail).
feat_param_range_error : PARA_TIMING_PIPE=4 stops elaboration on the pipeline build with the range error (expected pass);
                         the baseline has no parameter, so the same command fails for the wrong reason (expected fail).
Usage (from the repository root): python verification/pipe_profile/feat_param.py
Prints one TB_RESULT line per check. Exit code: 0 when every expectation is met, 1 otherwise, 3 when Verilator is missing.
"""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
os.environ['VLSIT_RISCV_ROOT'] = ROOT.as_posix()  # filelists name paths as ${VLSIT_RISCV_ROOT}/...; Verilator expands it
V = Path('C:/Users/PC/Tools/oss-cad-suite/bin/verilator_bin.exe')
VROOT = 'C:/Users/PC/Tools/oss-cad-suite/share/verilator'
INC = [f'+incdir+rtl/common/third_party/{p}' for p in (
    'axi_llc_locked/common_cells/include', 'axi_llc_locked/axi/include', 'apb/include', 'register_interface/include',
    'tech_cells_generic/include', 'axi_llc/include')]


def lint(filelist, pipe):
    cmd = [str(V), '--lint-only', '--timing', '--timescale', '1ns/1ps', '--top-module', 'm_vlsit_riscv_cluster_axi_top',
           '-GPARA_CPU_NUM=2', '-GPARA_TIMING_PROFILE=0', f'-GPARA_TIMING_PIPE={pipe}'] + INC + ['-f', filelist]
    env = dict(os.environ, VERILATOR_ROOT=VROOT)
    r = subprocess.run(cmd, cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    return r.returncode, r.stdout


def main():
    if not V.exists():
        print('Verilator not found: NOT RUN')
        return 3
    ok = True

    def report(name, passed, detail=''):
        nonlocal ok
        ok &= passed
        print(f'TB_RESULT: {"PASS" if passed else "FAIL"} {name} {detail}')

    for pipe in range(4):
        rc, out = lint('rtl/pipe_profile/filelist_pipe.f', pipe)
        report(f'feat_param_accept.modified.PIPE{pipe}', rc == 0 and '%Warning' not in out and '%Error' not in out)
    rc, out = lint('rtl/non_coherence_cluster/filelist.f', 0)
    report('feat_param_accept.baseline_rejects', rc != 0 and 'PARA_TIMING_PIPE' in out, '(expected: baseline has no such parameter)')
    rc, out = lint('rtl/pipe_profile/filelist_pipe.f', 4)
    report('feat_param_range_error.modified', rc != 0 and 'PARA_TIMING_PIPE must be 0, 1, 2, or 3' in out)
    return 0 if ok else 1


if __name__ == '__main__':
    raise SystemExit(main())
