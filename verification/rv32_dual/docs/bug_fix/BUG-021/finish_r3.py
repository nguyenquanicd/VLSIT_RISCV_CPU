# Resumable end of the BUG-021 regression: build P1/P2 if needed, run only tests without a valid result, then the seed sweep.
# A test is repeated only when the runner itself stopped it (resource_usage.json stop_reason) - never because it FAILED.
import ctypes, json, subprocess, sys, time
from pathlib import Path
V = Path('C:/HQuan/012_MyGithub/VLSIT_RISCV_CPU/verification/rv32_dual')
S = Path('C:/AIUsage/sessions/2026-12-22_vlsit-riscv-filelist-paths')
sys.path.insert(0, str(V / 'scripts'))
import run_dut as R
RTL = [V.parents[1] / 'rtl/common/modified' / p for p in ('hpdcache/rtl/src/hpdcache_miss_handler.sv',
       'hpdcache/rtl/src/hpdcache_ctrl_pe.sv', 'cva6/core/load_unit.sv')]
TESTS = [l.split()[0] for l in (S / 'logs/bug021_r3_p0_a1.txt').read_text().splitlines() if l.startswith('t_')]
assert len(TESTS) == 28


def free_gb():
    m = R.MemStat(); m.dwLength = ctypes.sizeof(m)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.ullAvailPhys / 2**30


def wait_ram():
    while free_gb() < 6:
        print('waiting: %.1f GB free' % free_gb(), flush=True); time.sleep(30)


def result(p, t):
    """(run_id, verdict) of the first run the runner did not stop, else None."""
    for d in sorted((V / 'runs').glob('20261223_bug021_r3_p%d_a*' % p)):
        u, j = d / t / 'resource_usage.json', d / t / 'results.json'
        if u.exists() and j.exists() and not json.loads(u.read_text())['stop_reason']:
            return d.name, json.loads(j.read_text(encoding='utf-8'))['verdict']


def sh(args, log):
    with open(S / 'logs' / log, 'a') as f:
        return subprocess.run([sys.executable, str(V / 'scripts/run_dut.py')] + args, cwd=V, stdout=f, stderr=subprocess.STDOUT).returncode


for p in (0, 1, 2):
    exe = V / ('build/p%d/Vtb_top.exe' % p)
    for k in range(3):
        if exe.exists() and exe.stat().st_mtime > max(f.stat().st_mtime for f in RTL):
            break
        wait_ram()
        t0 = time.time()
        rc = sh(['build', '--profile', str(p), '--jobs', '6'], 'bug021_r3_build_p%d.txt' % p)
        print('build P%d exit %d, %d s' % (p, rc, time.time() - t0), flush=True)
    else:
        sys.exit('P%d: no build after 3 tries' % p)
    for a in range(1, 6):
        todo = [t for t in TESTS if not result(p, t)]
        if not todo:
            break
        rid = '20261223_bug021_r3_p%d_a%d' % (p, a)
        todo = [t for t in todo if not (V / 'runs' / rid / t).exists()]
        if todo:
            wait_ram()
            sh(['run'] + todo + ['--profile', str(p), '--run-id', rid], 'bug021_r3_p%d_a%d.txt' % (p, a))
    res = {t: result(p, t) for t in TESTS}
    print('P%d: %d PASS, no result: %s, FAIL: %s' % (p, sum(bool(r) and r[1] == 'PASS' for r in res.values()),
          [t for t in TESTS if not res[t]], [(t, r[0]) for t, r in res.items() if r and r[1] != 'PASS']), flush=True)
wait_ram()
out = V / 'docs/bug_fix/BUG-021/seed_sweep_after.txt'
r = subprocess.run([sys.executable, str(S / 'scripts/final_seeds.py')], capture_output=True, text=True)
out.write_text(r.stdout + r.stderr[-1500:], encoding='utf-8', newline='\n')
print('seed sweep exit %d\n%s' % (r.returncode, r.stdout + r.stderr[-1500:]), flush=True)
