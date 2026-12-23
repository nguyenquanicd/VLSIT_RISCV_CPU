# usage: seed_sweep.py <exe> <profile> <tag> <seeds a-b> ; reruns the litmus program with other BFM seeds, short watchdog, outside campaign runs
import json,subprocess,sys,shutil
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
V=Path('C:/HQuan/012_MyGithub/VLSIT_RISCV_CPU/verification/rv32_dual'); W=Path('C:/AIUsage/sessions/2026-12-22_vlsit-riscv-filelist-paths/data/hang')
sys.path.insert(0,str(V/'scripts')); import run_dut as R
exe,prof,tag,rng=sys.argv[1:5]; test=sys.argv[5] if len(sys.argv)>5 else 't_rv32d_mesi_random_litmus'; a,b=map(int,rng.split('-'))
src=json.load(open(V/f'runs/20261223_bug008_after_p1/{test}/command.json'))['argv'][1:]
def one(s):
    d=W/tag/f'{test}_s{s}'; d.mkdir(parents=True,exist_ok=True)
    for f in (V/'tests/generated'/test).iterdir(): shutil.copy(f,d)
    av=[x for x in src if not x.startswith(('+SEED','+TIMEOUT_CYCLES'))]
    av=[('+MMIO_ROM='+(V/'env/generated/debug_rom.memh').as_posix()) if x.startswith('+MMIO_ROM') else x for x in av]
    r=subprocess.run([exe]+av+[f'+SEED={s}','+TIMEOUT_CYCLES=300000'],cwd=d,env=R.tool_env(),capture_output=True,text=True,errors='replace',timeout=400)
    (d/'sim.log').write_text(r.stdout+r.stderr); return s,('HANG' if 'WATCHDOG_EXPIRED' in r.stdout else 'done' if 'TOHOST' in r.stdout else 'OTHER')
with ThreadPoolExecutor(3) as p: res=list(p.map(one,range(a,b+1)))
print(tag,'P'+prof,test,'hang seeds:',[s for s,x in res if x=='HANG'],'done:',sum(x=='done' for _,x in res),'other:',[s for s,x in res if x=='OTHER'])
