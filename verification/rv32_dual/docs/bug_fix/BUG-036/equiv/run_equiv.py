#!/usr/bin/env python3
# AI-GENERATED (Claude Opus 5.6, 2027-01-01). BUG-036: sequential equivalence of two trigger_module.sv versions (RV32 build).
# Usage: python run_equiv.py <old trigger_module.sv> <new trigger_module.sv> <work folder>
import os, subprocess, sys
from pathlib import Path
R = Path(__file__).resolve().parents[6]; H = Path(__file__).resolve().parent
T = Path(os.environ.get('VLSIT_TOOLS', 'C:/Tools')) / 'oss-cad-suite'
old, new, w = (Path(x).resolve() for x in sys.argv[1:4]); w.mkdir(parents=True, exist_ok=True)
inc = 'rtl/common/third_party/cva6/core/include/'
fl = (R / 'rtl/rv32_profile/filelists/cva6_rv32.Flist').read_text().splitlines()
pk = [l.strip().replace('${VLSIT_RISCV_ROOT}', R.as_posix()) for l in fl]
want = ('config_pkg.sv', 'riscv_pkg.sv', 'ariane_pkg.sv', 'triggers_pkg.sv', 'build_config_pkg.sv')
pk = [l for l in pk if l.endswith(want) and 'instr_tracer' not in l]
s = 'plugin -i slang\n'
for n, f in (('gold', old), ('gate', new)):
    s += 'read_slang --allow-use-before-declare --top tm_wrap %s %s %s\n' % (' '.join(pk), f.as_posix(), (H / 'tm_wrap.sv').as_posix())
    s += 'hierarchy -top tm_wrap\nproc\nflatten\nmemory_map\nopt -full\nasync2sync\ndffunmap\nopt -full\nrename tm_wrap %s\ndesign -stash %s\n' % (n, n)
s += '''design -copy-from gold -as gold gold
design -copy-from gate -as gate gate
equiv_make gold gate equiv
hierarchy -top equiv
opt_clean
stat
equiv_struct
equiv_simple -undef
equiv_induct -undef -seq 2
equiv_status -assert
'''
(w / 'equiv.ys').write_text(s)
e = dict(os.environ); e['PATH'] = os.pathsep.join([str(T / 'bin'), str(T / 'lib'), os.environ['PATH']]); e['YOSYSHQ_ROOT'] = str(T) + '/'
r = subprocess.run([str(T / 'bin/yosys.exe'), '-l', str(w / 'equiv.log'), str(w / 'equiv.ys')], env=e, cwd=w, capture_output=True, text=True)
print('exit', r.returncode); print('\n'.join((r.stdout + r.stderr).splitlines()[-25:]))
sys.exit(r.returncode)
