"""Run and judge the test plan of the timing options G2 and G3 (plan version 1, section 12 of `project_support/reports/RV32_TIMING_REPORT.md` (Part C)).

Usage (from any folder):
  python suite_g.py run   --profile 2 --pipe 3 --options 00 10 01 11 [--keep]   # build, run, delete each build
  python suite_g.py judge --profile 2 --pipe 3 --options 00 10 01 11             # print the matrix from runs/
An option string is G2 G3 [G4 G5 [G6 G7 [G12 [G10 [G11d]]]]] ("10" = G2 on; "0010" = G4 on; "000001" = G7 on; "0000001" = G12 on;
"00000001" = G10 on; "000000001" = G11d on, page-cache sizes from VLSIT_G11D_ID / VLSIT_G11D_SUB). The reference build is
"0000" of the same profile and PIPE.
Basic and feature tests that check values must pass on every build. Latency tests are judged against the reference
build: FP-LAT, MUL-LAT, CVT-LAT unchanged; AES-LAT +N..+2N with G2 and unchanged without it; LD-LAT 0..+2 cycles per miss
with G3 and unchanged without it; MUL-LAT +N with G4; MUL-STREAM 0..+2N with G4; all unchanged by G5 and G6; G7 may
lower a count (no added cycle), so with G7 the lower bound is removed. G11d: LD-LAT 0..+5 cycles (one page whose PMP
result is not cached yet), the others unchanged (G11f adds no range: code pages are cached before the chains); every run of a G11d build must report "G11D-EQ mismatches 0" for each hart.
Exit code: 0 when every expectation is met, 1 otherwise, 3 when a build was refused for lack of disk space.
"""
import argparse
import json
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run as R
import tests_pipe as T
import tests_g as G
import suite as S

FUNC = S.BASIC + ['ZKN-FUNC', 'ZKN-HAZ', 'DIR-SET', 'DIR-PING', 'MUL-FUNC', 'MUL-HAZ', 'SBOX-ALL', 'VIC-BUSY', 'FWD-ALL', 'CNT-RW',
        'PMP-PAGE', 'PMP-MMODE', 'PMP-FLUSH', 'PMP-FETCH', 'PTW-PMP', 'PTW-PMP-WR', 'PF-PRIO', 'PF-AMO', 'TC-11', 'FDIV-RAND', 'FLUSH-UC', 'HPM-RW', 'LLC-MIX', 'PRB-RACE']
LAT = S.LAT + ['AES-LAT', 'MUL-STREAM', 'FDIV-LAT']
CYC = dict(S.CYC, **{'AES-LAT': 'aes.chain.cycles', 'MUL-STREAM': 'stream.cycles', 'FDIV-LAT': 'fdiv.chain.cycles'})


def setopt(opt):
    opt = (opt + '0000000000000000000000')[:22]
    for k, v in zip((2, 3, 4, 5, 6, 7, 12, 10, '11D', '11F', '14A', 17, 18, 19, 24, 25, 15, 16, 20, 23, '23R', '8B'), opt):
        os.environ[f'VLSIT_G{k}'] = v


def load(tc, a, opt):
    setopt(opt)
    f = R.HERE / 'runs' / f'{tc}_{R.cfg_name(a.harts, a.profile, a.pipe, a.xlen)}' / 'result.json'
    return json.loads(f.read_text()) if f.exists() else None


def do_run(a):
    rc = 0
    for opt in a.options:
        setopt(opt)
        b = R.build(a.harts, a.profile, a.pipe, a.jobs, a.xlen)
        if b == 3:
            return 3
        if b:
            rc = 1
            continue
        for tc in FUNC + LAT:
            R.run_case(tc, a.harts, a.profile, a.pipe, a.xlen)
        if not a.keep:
            shutil.rmtree(R.HERE / 'build' / R.cfg_name(a.harts, a.profile, a.pipe, a.xlen), ignore_errors=True)
    return rc or judge(a)


def eq_g11d(tc, a, opt):
    """G11d builds: the G11D-EQ line of every hart reports 0 mismatches; None when the run has no G11d."""
    import re
    o = (opt + '0000000000000000000000')[:22]
    if '1' not in (o[8], o[10], o[11], o[12], o[13], o[14], o[15], o[16], o[18], o[19], o[21]):
        return None
    setopt(opt)
    f = R.HERE / 'runs' / f'{tc}_{R.cfg_name(a.harts, a.profile, a.pipe, a.xlen)}' / 'sim.log'
    if not f.exists():
        return False
    text = f.read_text(errors='replace')
    if 'G11D-EQ MISMATCH' in text:                      # printed at once for every early mismatch
        return False
    if any(f'{x}-EQ MISMATCH' in text for x in ('G11F', 'G14A', 'G17', 'G18', 'G19', 'G24', 'G25', 'G15', 'G20', 'G20B', 'G23A', 'G8B')) or \
            'G25-USE MISMATCH' in text or 'G24-WR MISMATCH' in text:
        return False
    if tc not in LAT:                                   # latency tests stop with $stop by design: no final summary
        for flag, tag, n in ((o[10], 'G14A', 1), (o[11], 'G17', a.harts), (o[12], 'G18', 2 * a.harts),
                             (o[13], 'G19', a.harts), (o[14], 'G24', a.harts), (o[15], 'G25', a.harts), (o[16], 'G15', a.harts),
                             (o[18], 'G20', 2 * a.harts), (o[18], 'G20B', a.harts),
                             (o[19], 'G23A', 1), (o[21], 'G8B', a.harts)):
            m = re.findall(tag + r'-EQ (?:csr |perf )?mismatches (\d+)', text)
            if flag == '1' and not (len(m) == n and all(x == '0' for x in m)):
                return False
    if o[8] != '1':
        return True
    eq = re.findall(r'G11D-EQ mismatches (\d+)', text)
    eqf = re.findall(r'G11F-EQ mismatches (\d+)', text)
    if not eq and tc in LAT:                            # latency tests stop with $stop by design: no final summary
        return True
    okf = o[9] != '1' or (len(eqf) == a.harts and all(x == '0' for x in eqf))
    return okf and len(eq) == a.harts and all(x == '0' for x in eq)


def judge(a):
    ok = True
    print(f'matrix rv{a.xlen} {a.harts} harts TP{a.profile} PIPE{a.pipe}, options (G2..G7, G12, G10, G11d, G11f, G14a, G17, G18, G19, G24, G25, G15, G16, G20, G23, G23R, G8b) {a.options}')
    for tc in FUNC:
        row = []
        for opt in a.options:
            r = load(tc, a, opt)
            v = None if r is None else (r['verdict'] == 'PASS')
            if v and eq_g11d(tc, a, opt) is False:
                v = False                                   # G11D-EQ line missing or a mismatch
            row.append(f'G{opt}=' + ('NOT RUN' if v is None else ('PASS' if v else 'FAIL')))
            ok &= v is True
        print(f'  func    {tc:10s} ' + '  '.join(row))
    ref = {tc: (load(tc, a, '0000') or {}).get('cycles', {}).get(CYC[tc]) for tc in LAT}
    for tc in LAT:
        line = []
        for opt in a.options:
            r = load(tc, a, opt)
            if r is None or ref[tc] is None:
                line.append(f'G{opt}=NOT RUN')
                ok = False
                continue
            cyc = r['cycles'].get(CYC[tc])
            func = r['failed'] == 1 and r['passed'] >= 1
            d = None if cyc is None else cyc - ref[tc]
            o4 = (opt + '000000000000')[:14]
            full = (opt + '0000000000000000000000')[:22]
            if full == '0000000000000000000000':
                good, exp = bool(func), 'reference'
            else:
                g2, g3, g4 = o4[0] == '1', o4[1] == '1', o4[2] == '1'
                if tc == 'AES-LAT' and g2:
                    lo, hi = G.N_AES, 2 * G.N_AES
                elif tc == 'LD-LAT' and (g3 or full[19] == '1' or full[20] == '1'):
                    lo, hi = 0, 2 * T.N_LD                 # G3; G23 +1 per LLC miss, G23R +1 per read (report C.29)
                elif tc == 'MUL-LAT' and g4:
                    lo, hi = T.N_MUL, T.N_MUL
                elif tc == 'MUL-STREAM' and g4:
                    lo, hi = 0, 2 * G.N_STREAM
                elif tc == 'FDIV-LAT' and full[17] == '1':
                    lo, hi = 0, 2 * G.N_FDL * 12           # G16: about +8 clocks per FDIV/FSQRT (report C.27)
                else:
                    lo, hi = 0, 0
                if tc == 'LD-LAT' and o4[8] == '1':
                    hi += 5                             # G11d: one page whose PMP result is not cached yet
                if o4[5] == '1':
                    lo = -10 ** 9                       # G7: no added cycle, a lower count is allowed
                good = bool(func) and d is not None and lo <= d <= hi and eq_g11d(tc, a, opt) is not False
                exp = f'expected +{lo}..+{hi}' if lo > -10 ** 9 else f'expected at most +{hi}'
            ok &= good
            line.append(f'G{opt}={cyc}[{"PASS" if good else "FAIL"} ({"" if d is None else f"{d:+d} cycles, "}{exp})]')
        print(f'  latency {tc:10s} ' + '  '.join(line))
    print('RESULT:', 'ALL EXPECTATIONS MET' if ok else 'EXPECTATION NOT MET')
    return 0 if ok else 1


def main():
    p = argparse.ArgumentParser()
    p.add_argument('cmd', choices=('run', 'judge'))
    p.add_argument('--profile', type=int, default=2)
    p.add_argument('--pipe', type=int, default=3)
    p.add_argument('--options', nargs='+', default=['0000', '0010', '0001', '1011', '1111'])
    p.add_argument('--harts', type=int, default=2)
    p.add_argument('--xlen', type=int, default=32)
    p.add_argument('--jobs', type=int, default=3)
    p.add_argument('--keep', action='store_true')
    a = p.parse_args()
    return do_run(a) if a.cmd == 'run' else judge(a)


if __name__ == '__main__':
    raise SystemExit(main())
