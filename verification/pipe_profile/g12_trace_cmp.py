"""G12-TRACE / G10-TRACE: compare the committed-instruction traces and the G12-EQ / G10-EQ lines of two builds.

Usage: python g12_trace_cmp.py <cfg_ref> <cfg_new> [test ...]
  cfg_ref, cfg_new: build names as used in runs/ (for example rv32_2h_tp2_pipe3 and rv32_2h_tp2_pipe3_g0000001)
  tests: default = every test that has a run folder for both builds
For each test: the trace_hart_*.dasm files must be identical (same instructions, same order, same cycle stamps if the
trace has them); the G12-EQ and G10-EQ lines of the new build must report 0 mismatches. Prints one line per test and a summary.
Exit code: 0 when every compared test is identical and has no mismatch, 1 otherwise.
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ref, new = sys.argv[1], sys.argv[2]
tests = sys.argv[3:] or sorted({p.name[:-len(ref) - 1] for p in (HERE / 'runs').glob(f'*_{ref}')
                                if (HERE / 'runs' / f'{p.name[:-len(ref) - 1]}_{new}').is_dir()})
bad = 0
for tc in tests:
    a, b = HERE / 'runs' / f'{tc}_{ref}', HERE / 'runs' / f'{tc}_{new}'
    ta, tb = sorted(a.glob('trace_hart_*.dasm')), sorted(b.glob('trace_hart_*.dasm'))
    if not ta or len(ta) != len(tb):
        print(f'{tc:12s} NO TRACE ({len(ta)} / {len(tb)} files)')
        bad += 1
        continue
    same = all(x.read_bytes() == y.read_bytes() for x, y in zip(ta, tb))
    lines = sum(len(x.read_text(errors='replace').splitlines()) for x in ta)
    log = (b / 'sim.log').read_text(errors='replace') if (b / 'sim.log').exists() else ''
    eq = re.findall(r'G(?:1[0-9]|14A)-EQ (?:port \d+ )?mismatches (\d+)', log)
    eq_bad = sum(int(x) for x in eq) + sum(log.count(f'{x}-EQ MISMATCH') for x in ('G12', 'G10', 'G14A', 'G17', 'G18', 'G19', 'G24', 'G25', 'G15'))
    ok = same and eq_bad == 0
    bad += 0 if ok else 1
    print(f'{tc:12s} trace {"IDENTICAL" if same else "DIFFERENT"} ({lines} lines)  EQ '
          f'{"no report" if not eq else str(eq_bad) + " mismatches"}  -> {"PASS" if ok else "FAIL"}')
print('RESULT:', 'ALL IDENTICAL' if bad == 0 else f'{bad} test(s) differ')
raise SystemExit(0 if bad == 0 else 1)
