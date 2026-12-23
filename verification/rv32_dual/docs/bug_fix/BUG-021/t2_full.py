# Full 28-test run plus evaluator on the trial2 models (3 profiles), and evaluator verdicts of the earlier seed sweeps. Not campaign evidence.
import json, shutil, subprocess, sys, time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
V = Path('C:/HQuan/012_MyGithub/VLSIT_RISCV_CPU/verification/rv32_dual')
S = Path('C:/AIUsage/sessions/2026-12-22_vlsit-riscv-filelist-paths')
sys.path.insert(0, str(V / 'scripts'))
import run_dut as R
ROM = (V / 'env/generated/debug_rom.memh').as_posix()


def judge(d):
    subprocess.run([sys.executable, str(V / 'scripts/evaluate_run.py'), str(d)], capture_output=True)
    try:
        j = json.loads((d / 'results.json').read_text())
    except Exception:
        return 'NO RESULT', []
    return j['verdict'], [(c['id'], str(c['errors'][:1])[:110]) for c in j['checks'] if c['status'] not in ('pass', 'blocked')]


def one(a):
    p, t = a
    d = S / 'data/trial2/runs' / ('p%d' % p) / t
    if d.exists():
        shutil.rmtree(d)          # own output of an earlier call of this script
    shutil.copytree(V / 'tests/generated' / t, d)
    pa = [('+MMIO_ROM=' + ROM) if x.startswith('+MMIO_ROM') else x for x in (d / 'plusargs.txt').read_text().split()]
    t0 = time.time()
    try:
        r = subprocess.run([str(S / ('data/trial2/p%d/Vtb_top.exe' % p))] + pa, cwd=d, env=R.tool_env(), capture_output=True, text=True, errors='replace', timeout=500)
        (d / 'sim.log').write_text(r.stdout + r.stderr)
    except subprocess.TimeoutExpired:
        return p, t, 'TIMEOUT', [], 500
    v, bad = judge(d)
    return p, t, v, bad, time.time() - t0


tests = sorted(x.name for x in (V / 'tests/generated').glob('t_*'))
tests.sort(key=lambda t: 'fatal' not in t)      # longest first
with ThreadPoolExecutor(5) as ex:
    res = list(ex.map(one, [(p, t) for t in tests for p in (0, 1, 2)]))
    for p in (0, 1, 2):
        rs = [r for r in res if r[0] == p]
        print('P%d %d/%d PASS' % (p, sum(r[2] == 'PASS' for r in rs), len(rs)))
        for r in rs:
            if r[2] != 'PASS':
                print('   ', r[1], r[2], r[3][:3])
    for tag in ('fix_p0', 'fix_p1', 'fix_p2', 'old_p0'):
        ds = sorted((S / 'data/hang' / tag).iterdir())
        vs = list(ex.map(judge, ds))
        print(tag, 'litmus seeds, evaluator:', dict(Counter(v for v, _ in vs)), [(d.name[-3:], b[:2]) for d, (v, b) in zip(ds, vs) if v != 'PASS'][:3])
