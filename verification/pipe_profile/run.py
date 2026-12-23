"""Build the pipeline-profile cluster testbench with Verilator and run the testcases of the pipeline profiles.

The harness, assembler and legacy testcases TC-01 to TC-10 are those of verification/rv32_profile (reused read-only);
only the testbench top (parameter PIPE), the filelists (rtl/pipe_profile) and the new testcases are specific here.

Usage (from any folder):
  python run.py build  --pipe N [--harts 2] [--profile 0] [--xlen 32]
  python run.py run    TC-01 ... FP-LAT ... --pipe N [--harts 2] [--profile 0] [--xlen 32]
  python run.py clean  --pipe N [--harts 2] [--profile 0] [--xlen 32]      # delete the build folder
Each run prints one JSON line per testcase. For the latency testcases (FP-LAT, MUL-LAT, LD-LAT) the measured cycle
counts are in the field "cycles" (name -> value) and are compared across builds by suite.py.
Exit code: 0 when every requested testcase passes, 1 otherwise.
The repository filelists are flattened per build by scripts/flat_filelist.py into <build>/flat.f (absolute paths of this
checkout, read with -f) with <build>/sources_manifest.json (sha256 of every source), so the build does not depend on
the checkout location (report C.26 A9).
"""
from pathlib import Path
import argparse
import concurrent.futures
import json
import os
import re
import shutil
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
os.environ['VLSIT_RISCV_ROOT'] = ROOT.as_posix()  # filelists name paths as ${VLSIT_RISCV_ROOT}/...; Verilator expands it
LEGACY = ROOT / 'verification' / 'rv32_profile'
TOOLS = Path('C:/Users/PC/Tools')
VERILATOR = TOOLS / 'oss-cad-suite/bin/verilator_bin.exe'
VROOT = TOOLS / 'oss-cad-suite/share/verilator'
GXX = TOOLS / 'msys64/ucrt64/bin/g++.exe'
INCLUDE_DIRS = [ROOT / p for p in (
    'rtl/common/third_party/axi_llc_locked/common_cells/include', 'rtl/common/third_party/axi_llc_locked/axi/include',
    'rtl/common/third_party/apb/include', 'rtl/common/third_party/register_interface/include',
    'rtl/common/third_party/tech_cells_generic/include', 'rtl/common/third_party/axi_llc/include')]
FILELIST32 = ROOT / 'rtl/pipe_profile/filelist_pipe_rv32.f'
BASE_FILELIST32 = ROOT / 'rtl/rv32_profile/filelist_rv32.f'            # task-start RTL (baseline), pipe = -1
BASE_WAIVERS = ROOT / 'rtl/rv32_profile/lint/rv32_upstream_waivers.vlt'
BASE_TB = LEGACY / 'tb/tb_rv32_cluster.sv'
FILELIST64 = ROOT / 'rtl/pipe_profile/filelist_pipe.f'
WAIVERS = ROOT / 'rtl/pipe_profile/lint/rv32_upstream_waivers_pipe.vlt'
SVA = LEGACY / 'sva/m_vlsit_riscv_cpu_tile_rv32_sva.sv'
TB = HERE / 'tb/tb_rv32_cluster.sv'
MIN_FREE_BYTES = int(float(os.environ.get('VLSIT_PIPE_MIN_FREE_GB', '1.0')) * 1024 ** 3)   # build stop threshold


def cfg_name(harts, profile, pipe, xlen):
    tag = os.environ.get('VLSIT_PIPE_TAG', '')          # separate build folder for a diagnostic build
    g = ''.join(os.environ.get(f'VLSIT_G{k}', '0') for k in (2, 3, 4, 5, 6, 7, 12, 10, '11D', '11F', '14A', 17, 18, 19, 24, 25, 15, 16, 20, 23, '23R', '8B'))  # ..., G17, G18, G19
    g = g[:19] if g[19:] == '000' else g                 # names of the builds without G23, G23R, G8B unchanged
    g = g[:18] if g[18:] == '0' else g                   # names of the builds without G20 unchanged
    g = g[:17] if g[17:] == '0' else g                   # names of the builds without G16 unchanged
    g = g[:16] if g[16:] == '0' else g                   # names of the builds without G15 unchanged
    g = g[:15] if g[15:] == '0' else g                   # names of the builds without G25 unchanged
    g = g[:14] if g[14:] == '0' else g                   # names of the builds without G24 unchanged
    g = g[:13] if g[13:] == '0' else g                   # names of the builds without G19 unchanged
    g = g[:12] if g[12:] == '0' else g                   # names of the builds without G18 unchanged
    g = g[:11] if g[11:] == '0' else g                   # names of the builds without G17 unchanged
    g = g[:10] if g[10:] == '0' else g                   # names of the builds without G14a unchanged
    g11 = (os.environ.get('VLSIT_G11D_ID', '4'), os.environ.get('VLSIT_G11D_SUB', '2'))
    g11f = (os.environ.get('VLSIT_G11F_ID', '2'), os.environ.get('VLSIT_G11F_SUB', '1'))
    g = g[:9] if g[9:] == '0' else g                     # names of the builds without G11f unchanged
    g = g[:8] if g[8:] == '0' else g                     # names of the builds without G11d unchanged
    g = g[:7] if g[7:] == '0' else g                     # names of the builds without G10 unchanged
    g = g[:6] if g[6:] == '0' else g                     # names of the builds without G12 unchanged
    g = g[:4] if g[4:] == '00' else g                    # names of the builds without G6 and G7 unchanged
    return (f'rv{xlen}_{harts}h_tp{profile}_pipe' + {-1: 'base', -2: 'before'}.get(pipe, str(pipe))
            + (f'_g{g[:2] if g[2:] == "00" else g}' if g != '0000' else '')
            + (f'_id{g11[0]}s{g11[1]}' if len(g) >= 9 and g11 != ('4', '2') else '')
            + (f'_fid{g11f[0]}s{g11f[1]}' if len(g) >= 10 and g11f != ('2', '1') else '') + (f'_{tag}' if tag else ''))


def build(harts, profile, pipe, jobs, xlen):
    if pipe == -2:
        print('pipe -2 is the preserved executable built before the BUG-001 fix: it cannot be built')
        return 2
    free = shutil.disk_usage(ROOT).free
    if free < MIN_FREE_BYTES:
        print(f'STOP: free disk {free / 1e9:.2f} GB is below {MIN_FREE_BYTES / 1e9:.1f} GB')
        return 3
    out = HERE / 'build' / cfg_name(harts, profile, pipe, xlen)
    out.mkdir(parents=True, exist_ok=True)
    mdir = out / ('obj_' + str(time.time_ns()))
    mdir.mkdir()
    env = os.environ.copy()
    env['VERILATOR_ROOT'] = str(VROOT)
    cmd = [str(VERILATOR), '--cc', '--exe', '--main', '--timing', '--assert', '--trace', '--trace-depth', '1',
           '--timescale', '1ns/1ps', '--top-module', 'tb_rv32_cluster', f'-GHARTS={harts}', f'-GPROFILE={profile}',
           '-Wno-fatal', '--output-split', '10000', '--Mdir', str(mdir)]
    base = pipe < 0                      # baseline: original filelist and the testbench without the PIPE parameter
    if not base:
        cmd += [f'-GPIPE={pipe}'] + [f"-GG{k}={os.environ.get(f'VLSIT_G{k}', '0')}" for k in (2, 3, 4, 5, 6, 7, 12, 10, '11D', '11F', '14A', 17, 18, 19, 24, 25, 15, 16, 20, 23, '23R', '8B')]
        cmd += [f"-GG11D_ID={os.environ.get('VLSIT_G11D_ID', '4')}", f"-GG11D_SUB={os.environ.get('VLSIT_G11D_SUB', '2')}"]
        cmd += [f"-GG11F_ID={os.environ.get('VLSIT_G11F_ID', '2')}", f"-GG11F_SUB={os.environ.get('VLSIT_G11F_SUB', '1')}"]
    cmd += [str(BASE_WAIVERS if base else WAIVERS)] if xlen == 32 else ['-DTB_RV64']
    tbdir = LEGACY / 'tb' if base else HERE / 'tb'
    cmd += [f'+incdir+{p.as_posix()}' for p in INCLUDE_DIRS] + [f'+incdir+{tbdir.as_posix()}']
    fl32 = BASE_FILELIST32 if base else FILELIST32
    sys.path.insert(0, str(ROOT / 'scripts'))
    import flat_filelist
    flat = out / 'flat.f'
    flat_filelist.write_flat(fl32 if xlen == 32 else FILELIST64, flat, out / 'sources_manifest.json')
    cmd += ['-f', str(flat), str(SVA), str(BASE_TB if base else TB)] if xlen == 32 else ['-f', str(flat), str(TB)]
    cmd += os.environ.get('VLSIT_PIPE_EXTRA_SV', '').split()      # diagnostic probes bound into the design (no RTL edit)
    log = out / 'verilate.log'
    t0 = time.monotonic()
    with log.open('w') as f:
        res = subprocess.run(cmd, cwd=out, env=env, stdout=f, stderr=subprocess.STDOUT)
    print(f'verilate rc={res.returncode} ({time.monotonic() - t0:.0f}s) {log}', flush=True)
    if res.returncode:
        print(log.read_text(errors='replace')[-6000:])
        return 1
    rt = VROOT / 'include'
    srcs = sorted(mdir.glob('*.cpp')) + [rt / x for x in ('verilated.cpp', 'verilated_timing.cpp', 'verilated_threads.cpp',
                                                          'verilated_dpi.cpp', 'verilated_vcd_c.cpp')]

    def cc(s):
        o = mdir / (s.stem + '.o')
        c = [str(GXX), '-std=gnu++20', '-fcoroutines', '-O1', '-DVL_TIME_CONTEXT', '-DVM_TIMING=1', '-DVM_TRACE=1',
             '-DVM_TRACE_VCD=1', '-DVM_SC=0', '-DVM_COVERAGE=0', '-DVM_VPI=0', '-Wno-attributes', f'-I{mdir}', f'-I{rt}',
             f'-I{rt / "vltstd"}', '-c', str(s), '-o', str(o)]
        r = subprocess.run(c, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, text=True)
        if r.returncode:
            raise RuntimeError(f'{s}: {r.stdout[-3000:]}')
        return o
    objs = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as pool:
        for fut in concurrent.futures.as_completed([pool.submit(cc, s) for s in srcs]):
            objs.append(fut.result())
            if len(objs) % 25 == 0 or len(objs) == len(srcs):
                print(f'compiled {len(objs)}/{len(srcs)} ({time.monotonic() - t0:.0f}s)', flush=True)
    exe = out / 'Vtb_rv32_cluster.exe'
    rsp = mdir / 'link.rsp'
    rsp.write_text(''.join(o.as_posix() + chr(10) for o in objs))
    r = subprocess.run([str(GXX), f'@{rsp.as_posix()}', '-pthread', '-latomic', '-o', str(exe)],
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if r.returncode:
        print(r.stdout[-4000:])
        return 1
    shutil.rmtree(mdir, ignore_errors=True)       # keep only the executable: the object files are about 0.4 GB
    (out / 'build_info.json').write_text(json.dumps({'harts': harts, 'profile': profile, 'pipe': pipe, 'xlen': xlen,
                                                     'seconds': round(time.monotonic() - t0)}, indent=1))
    print(f'built {exe} in {time.monotonic() - t0:.0f}s', flush=True)
    return 0


def parse_cycles(run_dir, text):
    """Map the check names of checks.txt to the value the testbench observed (for the latency testcases)."""
    names = {}
    for ln in (run_dir / 'checks.txt').read_text().splitlines():
        m = re.match(r'h(\d+)#(\d+) (\S+) ', ln)
        if m:
            names[(int(m.group(1)), int(m.group(2)))] = m.group(3)
    got = {}
    for m in re.finditer(r'CHECK h(\d+) #(\d+) (?:PASS|FAIL) (?:got )?([0-9a-fA-F]+)', text):
        key = (int(m.group(1)), int(m.group(2)))
        if key in names:
            got[names[key]] = int(m.group(3), 16)
    return got


def run_case(tc, harts, profile, pipe, xlen, timeout=400000):
    os.environ['VLSIT_TB_XLEN'] = str(xlen)
    sys.path.insert(0, str(HERE))
    sys.path.insert(0, str(LEGACY))
    import tests
    import tests_pipe
    tests.CASES.update(tests_pipe.CASES)
    run_dir = HERE / 'runs' / f'{tc}_{cfg_name(harts, profile, pipe, xlen)}'
    run_dir.mkdir(parents=True, exist_ok=True)
    tests.write_case(tc, harts, run_dir)
    exe = HERE / 'build' / cfg_name(harts, profile, pipe, xlen) / 'Vtb_rv32_cluster.exe'
    t0 = time.monotonic()
    with (run_dir / 'sim.log').open('w') as f:
        res = subprocess.run([str(exe), f'+RUN={run_dir.as_posix()}', '+FAULT=0', '+BOOT_HI=0', f'+TIMEOUT={timeout}',
                              '+EXPERIMENT=0'], stdout=f, stderr=subprocess.STDOUT, timeout=3600,
                             cwd=run_dir)          # commit traces (trace_hart_*.dasm) land in the run folder
    text = (run_dir / 'sim.log').read_text(errors='replace')
    m = re.search(r'checks passed: (\d+), checks failed: (\d+)', text)
    summary = {'tc': tc, 'xlen': xlen, 'harts': harts, 'profile': profile, 'pipe': pipe, 'rc': res.returncode,
               'verdict': 'PASS' if 'RESULT: PASS' in text and res.returncode == 0 else 'FAIL',
               'passed': int(m.group(1)) if m else 0, 'failed': int(m.group(2)) if m else -1,
               'seconds': round(time.monotonic() - t0)}
    if tc in tests_pipe.LATENCY:
        summary['cycles'] = parse_cycles(run_dir, text)
    (run_dir / 'result.json').write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary), flush=True)
    return summary


def main():
    p = argparse.ArgumentParser()
    p.add_argument('cmd', choices=('build', 'run', 'clean'))
    p.add_argument('tcs', nargs='*')
    p.add_argument('--pipe', type=int, default=0, help='PARA_TIMING_PIPE; -1 builds the original RTL as it is now, -2 runs the preserved executable of the original RTL before the BUG-001 fix')
    p.add_argument('--harts', type=int, default=2)
    p.add_argument('--profile', type=int, default=0)
    p.add_argument('--jobs', type=int, default=3)
    p.add_argument('--timeout', type=int, default=400000)
    p.add_argument('--xlen', type=int, choices=(32, 64), default=32)
    a = p.parse_args()
    if a.cmd == 'build':
        return build(a.harts, a.profile, a.pipe, a.jobs, a.xlen)
    if a.cmd == 'clean':
        shutil.rmtree(HERE / 'build' / cfg_name(a.harts, a.profile, a.pipe, a.xlen), ignore_errors=True)
        return 0
    rc = 0
    for tc in a.tcs:
        s = run_case(tc, a.harts, a.profile, a.pipe, a.xlen, a.timeout)
        rc |= s['verdict'] != 'PASS'
    return rc


if __name__ == '__main__':
    raise SystemExit(main())
