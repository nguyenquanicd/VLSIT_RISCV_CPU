"""Build and run the stand-alone G7 register check tb_ft_equiv.sv (Verilator + g++, same tool setup as run.py).
Usage: python run_ft_equiv.py <work_dir>    Prints the FTEQ line; exit code 0 on PASS, 1 otherwise."""
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import run as R

work = Path(sys.argv[1])
work.mkdir(parents=True, exist_ok=True)
C = R.ROOT / 'rtl/common/third_party/axi_llc_locked/common_cells'
env = os.environ.copy()
env['VERILATOR_ROOT'] = str(R.VROOT)
os.environ['PATH'] = str(R.GXX.parent) + os.pathsep + os.environ['PATH']      # DLLs of the linker
cmd = [str(R.VERILATOR), '--cc', '--exe', '--main', '--timing', '-Wno-fatal', '-Wno-lint', '--top-module', 'tb_ft_equiv',
       f'+incdir+{(C / "include").as_posix()}', str(C / 'src/fifo_v3.sv'), str(C / 'src/fall_through_register.sv'),
       str(HERE / 'tb_ft_equiv.sv'), '--Mdir', str(work)]
r = subprocess.run(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
if r.returncode:
    print(r.stdout[:3000])
    raise SystemExit(1)
rt = R.VROOT / 'include'
objs = []
for s in sorted(work.glob('*.cpp')) + [rt / x for x in ('verilated.cpp', 'verilated_timing.cpp', 'verilated_threads.cpp')]:
    o = work / (s.stem + '.o')
    c = [str(R.GXX), '-std=gnu++20', '-fcoroutines', '-O1', '-DVL_TIME_CONTEXT', '-DVM_TIMING=1', '-DVM_TRACE=0', '-DVM_SC=0',
         '-DVM_COVERAGE=0', '-Wno-attributes', f'-I{work}', f'-I{rt}', f'-I{rt / "vltstd"}', '-c', str(s), '-o', str(o)]
    r = subprocess.run(c, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if r.returncode:
        print(r.stdout[:3000])
        raise SystemExit(1)
    objs.append(o)
exe = work / 'Vtb_ft_equiv.exe'
r = subprocess.run([str(R.GXX)] + [str(o) for o in objs] + ['-pthread', '-latomic', '-o', str(exe)],
                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
if r.returncode:
    print(r.stdout[:3000])
    raise SystemExit(1)
out = subprocess.run([str(exe)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True).stdout
line = [x for x in out.splitlines() if x.startswith('FTEQ')]
print(line[0] if line else out[-2000:])
raise SystemExit(0 if line and ' PASS ' in line[0] else 1)
