import json, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
V = Path('C:/HQuan/012_MyGithub/VLSIT_RISCV_CPU/verification/rv32_dual'); S = Path('C:/AIUsage/sessions/2026-12-22_vlsit-riscv-filelist-paths')
T = S / 'data/trial'; (T / 'env').mkdir(exist_ok=True); shutil.copytree(V / 'env/generated', T / 'env/generated', dirs_exist_ok=True)
def one(d):
    r = T / 'runs' / sys.argv[1] / d.name
    if r.exists(): shutil.rmtree(r)
    shutil.copytree(d, r); t = time.time()
    pa = (r / 'plusargs.txt').read_text().split()
    try: rc = subprocess.run([str(T / 'p0/Vtb_top.exe')] + pa, cwd=r, stdout=(r / 'sim.log').open('w'), stderr=subprocess.STDOUT, timeout=500).returncode
    except subprocess.TimeoutExpired: rc = 'TIMEOUT'
    subprocess.run([sys.executable, str(V / 'scripts/evaluate_run.py'), str(r)], capture_output=True)
    try: j = json.loads((r / 'results.json').read_text())
    except Exception: j = {'verdict': 'NO RESULT', 'checks': []}
    bad = [(c['id'], c['errors'][:1]) for c in j['checks'] if c['status'] not in ('pass', 'blocked')]
    return '%-32s exit %s %-5s %3ds %s' % (d.name, rc, j['verdict'], time.time() - t, bad)
tests = sorted((V / 'tests/generated').glob('t_*'))
with ThreadPoolExecutor(4) as p:
    for l in p.map(one, tests): print(l[:330], flush=True)
