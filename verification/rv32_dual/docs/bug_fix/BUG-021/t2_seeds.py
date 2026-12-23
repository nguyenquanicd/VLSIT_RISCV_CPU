# Extra BFM seeds of the other coherence tests: trial fix (P0/P1/P2) against the RTL now in the repository (P0). Judged by evaluate_run.py.
import json, shutil, subprocess, sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
V = Path('C:/HQuan/012_MyGithub/VLSIT_RISCV_CPU/verification/rv32_dual')
S = Path('C:/AIUsage/sessions/2026-12-22_vlsit-riscv-filelist-paths')
sys.path.insert(0, str(V / 'scripts'))
import run_dut as R
ROM = (V / 'env/generated/debug_rom.memh').as_posix()
EXE = {('fix', p): S / ('data/trial2/p%d/Vtb_top.exe' % p) for p in (0, 1, 2)}
EXE[('now', 0)] = V / 'build/p0/Vtb_top.exe'
TESTS = ['t_rv32d_coh_cmo_amo_stress', 't_rv32d_mesi_dirty_owner', 't_rv32d_cbo_matrix', 't_rv32d_atomics_uncached', 't_rv32d_fencei_smc']


def one(a):
    k, t, s = a
    d = S / 'data/hang' / ('x_%s_p%d' % k) / ('%s_s%d' % (t, s))
    if d.exists():
        shutil.rmtree(d)          # own output of an earlier call of this script
    shutil.copytree(V / 'tests/generated' / t, d)
    pa = [('+MMIO_ROM=' + ROM) if x.startswith('+MMIO_ROM') else x for x in (d / 'plusargs.txt').read_text().split()
          if not x.startswith(('+SEED', '+TIMEOUT_CYCLES'))]
    r = subprocess.run([str(EXE[k])] + pa + ['+SEED=%d' % s, '+TIMEOUT_CYCLES=300000'], cwd=d, env=R.tool_env(), capture_output=True, text=True, errors='replace', timeout=300)
    (d / 'sim.log').write_text(r.stdout + r.stderr)
    subprocess.run([sys.executable, str(V / 'scripts/evaluate_run.py'), str(d)], capture_output=True)
    try:
        j = json.loads((d / 'results.json').read_text())
        bad = [c['id'] for c in j['checks'] if c['status'] not in ('pass', 'blocked')]
        v = j['verdict']
    except Exception:
        v, bad = 'NO RESULT', []
    return k, t, s, 'HANG' if 'WATCHDOG_EXPIRED' in r.stdout else v, bad


jobs = [(k, t, s) for k in EXE for t in TESTS for s in range(2, 10)]
with ThreadPoolExecutor(6) as ex:
    res = list(ex.map(one, jobs))
for k in EXE:
    for t in TESTS:
        rs = [r for r in res if r[0] == k and r[1] == t]
        print('%s P%d %-30s %s %s' % (k[0], k[1], t, dict(Counter(r[3] for r in rs)), [(r[2], r[4][:3]) for r in rs if r[3] != 'PASS'][:4]))
