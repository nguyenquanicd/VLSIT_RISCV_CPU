"""Run the pipeline-profile test plan (basic and feature tests) over builds of PARA_TIMING_PIPE and judge the result.

Usage (from any folder):
  python suite.py run   --pipes 0 1 2 3 [--profile 0] [--harts 2] [--xlen 32] [--keep]   # build, run, delete the build
  python suite.py judge --profile 0 [--harts 2] [--xlen 32]                                   # print the matrix from runs/
Basic tests (TC-01..TC-10, PMP-NAPOT, ASID-SW) must pass on every build. Feature tests: the latency testcases give a
cycle count per build; the PIPE_NONE build is the baseline, and a build with PIPE >= 1 must show exactly the approved
extra latency (FP-LAT +1 per FADD.S, MUL-LAT +1 per MUL, CVT-LAT +1 per conversion, LD-LAT +1 to +2 per cold miss).
Exit code: 0 when every expectation is met, 1 otherwise, 3 when a build was refused for lack of disk space.
"""
import argparse
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run as R
import tests_pipe as T

BASIC = ['TC-01', 'TC-02', 'TC-03', 'TC-04', 'TC-05', 'TC-06', 'TC-07', 'TC-08', 'TC-09', 'TC-10', 'PMP-NAPOT', 'ASID-SW']
LAT = ['FP-LAT', 'MUL-LAT', 'CVT-LAT', 'LD-LAT']
# extra cycles per measured chain for a build with PIPE >= 1 against PIPE_NONE: (minimum, maximum)
# MUL-LAT: stage S6 was withdrawn after the dependent MUL chain deadlocked (issue stage assumes one cycle), so the
# expected extra latency is zero: the test now guards that the MUL latency is unchanged.
# LD-LAT: the plan estimated +1 to +2 cycles per directory lookup (+8..+16 over eight misses); the measured cost is +3. On
# 2026-11-29 the user accepted the measurement and changed the range to 0..+2 cycles per miss, i.e. 0..+16 over eight misses.
EXTRA = {'FP-LAT': (T.N_FP, T.N_FP), 'MUL-LAT': (0, 0), 'CVT-LAT': (2 * T.N_CVT, 2 * T.N_CVT),
         'LD-LAT': (0, 2 * T.N_LD)}
CYC = {'FP-LAT': 'fadd.chain.cycles', 'MUL-LAT': 'mul.chain.cycles', 'CVT-LAT': 'cvt.chain.cycles', 'LD-LAT': 'ld.chain.cycles'}
RES = {'FP-LAT': 'fadd.chain.result', 'MUL-LAT': 'mul.chain.result', 'CVT-LAT': 'cvt.chain.result', 'LD-LAT': 'ld.chain.address'}


def result_file(tc, harts, profile, pipe, xlen):
    return R.HERE / 'runs' / f'{tc}_{R.cfg_name(harts, profile, pipe, xlen)}' / 'result.json'


def load(tc, harts, profile, pipe, xlen):
    f = result_file(tc, harts, profile, pipe, xlen)
    return json.loads(f.read_text()) if f.exists() else None


def functional_ok(tc, res):
    """Latency testcases carry one deliberately failing check (the cycle count); everything else must pass."""
    if res is None:
        return None
    if tc in T.LATENCY:
        return res['failed'] == 1 and res['passed'] >= 1
    return res['verdict'] == 'PASS'


def do_run(a):
    rc = 0
    for pipe in a.pipes:
        b = R.build(a.harts, a.profile, pipe, a.jobs, a.xlen)
        if b == 3:
            return 3
        if b:
            rc = 1
            continue
        for tc in BASIC + LAT:
            R.run_case(tc, a.harts, a.profile, pipe, a.xlen)
        if not a.keep:
            shutil.rmtree(R.HERE / 'build' / R.cfg_name(a.harts, a.profile, pipe, a.xlen), ignore_errors=True)
    return rc or judge(a)


def judge(a):
    ok = True
    tags = {p.name.split('_pipe')[-1] for p in (R.HERE / 'runs').glob(f'TC-01_rv{a.xlen}_{a.harts}h_tp{a.profile}_pipe*')}
    tags = {t for t in tags if t in ('base', 'before') or t.isdigit()}      # ignore diagnostic builds (tagged folders)
    pipes = sorted({'base': -1, 'before': -2}.get(t) if t in ('base', 'before') else int(t) for t in tags)
    print(f'matrix rv{a.xlen} {a.harts} harts TP{a.profile}, builds PIPE {pipes}')
    for tc in BASIC:
        row = []
        for pipe in pipes:
            r = functional_ok(tc, load(tc, a.harts, a.profile, pipe, a.xlen))
            row.append('NOT RUN' if r is None else ('PASS' if r else 'FAIL'))
            ok &= r is True
        print(f'  basic   {tc:10s} ' + '  '.join(f'PIPE{ {-1: "BASE", -2: "BEFORE"}.get(p, p) }={s}' for p, s in zip(pipes, row)))
    base = {tc: load(tc, a.harts, a.profile, 0, a.xlen) for tc in LAT}
    for tc in LAT:
        line = []
        b0 = (base[tc] or {}).get('cycles', {}).get(CYC[tc])
        for pipe in pipes:
            res = load(tc, a.harts, a.profile, pipe, a.xlen)
            if res is None or b0 is None:
                line.append(f'PIPE{pipe}=NOT RUN'); ok = False
                continue
            cyc = res['cycles'].get(CYC[tc])
            func = functional_ok(tc, res)
            lo, hi = EXTRA[tc]
            if pipe <= 0:
                verdict = 'baseline' + ('' if func else ' (functional FAIL)')
                ok &= bool(func)
            else:
                d = None if cyc is None else cyc - b0
                good = bool(func) and d is not None and lo <= d <= hi
                verdict = f'{"PASS" if good else "FAIL"} (+{d} cycles, expected +{lo}..+{hi})'
                ok &= good
            line.append(f'PIPE{ {-1: "BASE", -2: "BEFORE"}.get(pipe, pipe) }={cyc}[{verdict}]')
        print(f'  feature {tc:10s} ' + '  '.join(line))
    print('RESULT:', 'ALL EXPECTATIONS MET' if ok else 'EXPECTATION NOT MET')
    return 0 if ok else 1


def main():
    p = argparse.ArgumentParser()
    p.add_argument('cmd', choices=('run', 'judge'))
    p.add_argument('--pipes', type=int, nargs='+', default=[0, 1, 2, 3])
    p.add_argument('--profile', type=int, default=0)
    p.add_argument('--harts', type=int, default=2)
    p.add_argument('--xlen', type=int, default=32)
    p.add_argument('--jobs', type=int, default=3)
    p.add_argument('--keep', action='store_true')
    a = p.parse_args()
    return do_run(a) if a.cmd == 'run' else judge(a)


if __name__ == '__main__':
    raise SystemExit(main())
