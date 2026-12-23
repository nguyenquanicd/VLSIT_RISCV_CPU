"""TEST-114 (REQ-XL-014): lint of the RV32 cluster for timing profiles 0, 1, 2 and 2 or 4 harts, with an evidence manifest.

Usage (from any folder): python test114.py [out_dir]
Builds linted (Verilator --lint-only, top m_vlsit_riscv_cluster_axi_top):
  - task-start RV32 filelist rtl/rv32_profile/filelist_rv32.f with its waiver file;
  - pipeline RV32 filelist rtl/pipe_profile/filelist_pipe_rv32.f, PIPE 0 (all options 0) and PIPE 3 with every timing
    option on (G2..G7, G10, G11D, G11F, G12, G14A, G17, G18, G19, G24, G25).
Writes one log per build and manifest.json (date, Verilator version, git commit and dirty state, sha256 of every
filelist, exact parameters, warnings, errors, verdict). Exit code 0 when every build has 0 warnings and 0 errors.
2026-12-02 - Quan Nguyen and Claude - VLSI Technology page: report C.26 A4.
"""
import datetime
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
os.environ['VLSIT_RISCV_ROOT'] = ROOT.as_posix()  # filelists name paths as ${VLSIT_RISCV_ROOT}/...; Verilator expands it
sys.path.insert(0, str(ROOT / 'scripts'))
import flat_filelist  # noqa: E402  (report C.26 A9)
VROOT = os.environ.get('VERILATOR_ROOT', 'C:/Users/PC/Tools/oss-cad-suite/share/verilator')
VBIN = os.environ.get('VERILATOR_BIN', 'C:/Users/PC/Tools/oss-cad-suite/bin/verilator_bin.exe')
INC = ['rtl/common/third_party/axi_llc_locked/common_cells/include', 'rtl/common/third_party/axi_llc_locked/axi/include',
       'rtl/common/third_party/apb/include', 'rtl/common/third_party/register_interface/include',
       'rtl/common/third_party/tech_cells_generic/include', 'rtl/common/third_party/axi_llc/include']
BUILDS = {
    'taskstart': ('rtl/rv32_profile/filelist_rv32.f', 'rtl/rv32_profile/lint/rv32_upstream_waivers.vlt', {}),
    'pipe0': ('rtl/pipe_profile/filelist_pipe_rv32.f', 'rtl/pipe_profile/lint/rv32_upstream_waivers_pipe.vlt',
              {'PARA_TIMING_PIPE': 0}),
    'pipe3_all': ('rtl/pipe_profile/filelist_pipe_rv32.f', 'rtl/pipe_profile/lint/rv32_upstream_waivers_pipe.vlt',
                  dict({'PARA_TIMING_PIPE': 3}, **{f'PARA_TIMING_{g}': 1 for g in
                       ('G2', 'G3', 'G4', 'G5', 'G6', 'G7', 'G10', 'G11D', 'G11F', 'G12', 'G14A', 'G17', 'G18', 'G19',
                        'G24', 'G25', 'G15', 'G16', 'G20', 'G23', 'G23R', 'G8B')})),
}


def sha(p):
    return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()


def git(*a):
    return subprocess.run(['git', *a], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / 'evidence' / datetime.date.today().isoformat()
    out.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, VERILATOR_ROOT=VROOT)
    ver = subprocess.run([VBIN, '--version'], capture_output=True, text=True, env=env).stdout.strip()
    rows, ok = [], True
    for name, (fl, waiver, extra) in BUILDS.items():
        for tp in (0, 1, 2):
            for harts in (2, 4):
                params = dict({'PARA_CPU_NUM': harts, 'PARA_TIMING_PROFILE': tp}, **extra)
                log = out / f'{name}_tp{tp}_{harts}h.log'
                cmd = [VBIN, '--lint-only', '--timing', '--timescale', '1ns/1ps', '--top-module',
                       'm_vlsit_riscv_cluster_axi_top'] + [f'-G{k}={v}' for k, v in params.items()]
                flat = out / (Path(fl).stem + '_flat.f')
                flat_filelist.write_flat(ROOT / fl, flat, out / (Path(fl).stem + '_sources.json'))
                cmd += [waiver] + [f'+incdir+{p}' for p in INC] + ['-f', str(flat)]
                with log.open('w') as f:
                    subprocess.run(cmd, cwd=ROOT, env=env, stdout=f, stderr=subprocess.STDOUT)
                text = log.read_text(errors='replace')
                w, e = text.count('%Warning'), text.count('%Error')
                verdict = 'PASS' if (w == 0 and e == 0) else 'FAIL'
                ok &= verdict == 'PASS'
                rows.append({'build': name, 'filelist': fl, 'waiver': waiver, 'parameters': params,
                             'warnings': w, 'errors': e, 'verdict': verdict, 'log': log.name})
                print(f'{name:10s} TP{tp} {harts}h warnings={w} errors={e} {verdict}', flush=True)
    manifest = {'test': 'TEST-114', 'date': datetime.datetime.now().isoformat(timespec='seconds'), 'tool': ver,
                'commit': git('rev-parse', 'HEAD'), 'dirty_files': git('status', '--porcelain', '--', 'rtl').splitlines(),
                'filelists_sha256': {fl: sha(fl) for fl, _, _ in BUILDS.values()}, 'builds': rows,
                'result': 'PASS' if ok else 'FAIL'}
    (out / 'manifest.json').write_text(json.dumps(manifest, indent=2))
    print('RESULT:', manifest['result'], '->', out / 'manifest.json')
    return 0 if ok else 1


if __name__ == '__main__':
    raise SystemExit(main())
