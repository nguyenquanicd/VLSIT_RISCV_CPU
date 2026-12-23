# usage: trace_hang.py <profile> <seed> [exe] [tag] ; rerun one litmus seed with the RTL's built-in +C23TRACE monitor
import json, subprocess, sys
from pathlib import Path
V = Path('C:/HQuan/012_MyGithub/VLSIT_RISCV_CPU/verification/rv32_dual')
sys.path.insert(0, str(V / 'scripts'))
import run_dut as R
H = Path('C:/AIUsage/sessions/2026-12-22_vlsit-riscv-filelist-paths/data/hang')
p, s = sys.argv[1:3]
exe = sys.argv[3] if len(sys.argv) > 3 else str(V / f'build/p{p}/Vtb_top.exe')
tag = sys.argv[4] if len(sys.argv) > 4 else f'new_p{p}'
t = 't_rv32d_mesi_random_litmus'
d = H / tag / f'{t}_s{s}'
src = json.load(open(V / f'runs/20261223_bug008_after_p1/{t}/command.json'))['argv'][1:]
av = [('+MMIO_ROM=' + (V / 'env/generated/debug_rom.memh').as_posix()) if x.startswith('+MMIO_ROM') else x
      for x in src if not x.startswith(('+SEED', '+TIMEOUT'))]
r = subprocess.run([exe] + av + [f'+SEED={s}', '+TIMEOUT_CYCLES=80000', '+C23TRACE'], cwd=d, env=R.tool_env(),
                   capture_output=True, text=True, errors='replace')
(d / 'trace.log').write_text(r.stdout + r.stderr)
L = [x for x in r.stdout.splitlines() if 'C23' in x]
print('== P', p, 'seed', s, len(L), 'monitor lines')
print('\n'.join(x[:300] for x in L[-16:]))
