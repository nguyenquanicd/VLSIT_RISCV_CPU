#!/usr/bin/env python3
# -----------------------------------------------------------------------------
# AI-GENERATED (Claude Opus 5.5, 2026-12-23) - candidate artifact (R-117, R-231).
# Integration runner of the rv32_dual campaign: builds tb/tb_top.sv with the real
# DUT (rtl/rv32_profile/filelist_rv32.f) under Verilator and runs generated tests.
# The DUT RTL is used here only as a build input (R-103): no expected value, check
# or bin comes from it. Results come only from scripts/evaluate_run.py (R-282).
# Resource guard (env/resource_budget.json, R-277..R-280): one job, disk stop
# threshold, host-RAM floor; peak RAM and output size are recorded per stage in
# resource_usage.json.
#
# Usage (from verification/rv32_dual, any shell):
#   python scripts/run_dut.py build [--profile 0] [--jobs 2] [--resume]
#   python scripts/run_dut.py run <test> [<test> ...] [--profile 0] [--seed N] [--wave] [--timeout-s 3600]
# Tools: VLSIT_TOOLS (default C:/Tools) holding oss-cad-suite/; VLSIT_GXX (default
# C:/msys64/ucrt64/bin/g++.exe). VLSIT_RISCV_ROOT is set to the repository root.
# Code coverage (line, toggle, expression): set VLSIT_COV=1 for build and run.
# Outputs: build/p<profile>/ (Verilator objects, executable, build.json, ignored by
# git) and runs/<run_id>/<test>/ (inputs copied from tests/generated/<test>,
# command.json, sim.log, NDJSON logs, results.json, resource_usage.json).
# -----------------------------------------------------------------------------
import argparse
import concurrent.futures
import ctypes
import datetime
import hashlib
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]           # verification/rv32_dual
ROOT = HERE.parents[1]                               # repository root
os.environ['VLSIT_RISCV_ROOT'] = ROOT.as_posix()      # filelists name paths as ${VLSIT_RISCV_ROOT}/...
TOOLS = Path(os.environ.get('VLSIT_TOOLS', 'C:/Tools'))
VERILATOR = TOOLS / 'oss-cad-suite/bin/verilator_bin.exe'
VROOT = TOOLS / 'oss-cad-suite/share/verilator'
GXX = Path(os.environ.get('VLSIT_GXX', 'C:/msys64/ucrt64/bin/g++.exe'))
TMP = os.environ.get('VLSIT_TMP', 'C:/AIUsage/tmp')
FILELIST = ROOT / 'rtl/rv32_profile/filelist_rv32.f'
WAIVERS = ROOT / 'rtl/rv32_profile/lint/rv32_upstream_waivers.vlt'
RTL_INCDIRS = [ROOT / p for p in (
    'rtl/common/third_party/axi_llc_locked/common_cells/include', 'rtl/common/third_party/axi_llc_locked/axi/include',
    'rtl/common/third_party/apb/include', 'rtl/common/third_party/register_interface/include',
    'rtl/common/third_party/tech_cells_generic/include', 'rtl/common/third_party/axi_llc/include')]
ENV_SOURCES = ['env/bfm/bfm_axi_sub.sv', 'env/bfm/bfm_axil_mgr.sv', 'env/bfm/drv_sideband.sv',
               'env/monitors/mon_axi.sv', 'env/monitors/mon_axil.sv', 'env/monitors/mon_sideband.sv',
               'env/assertions/sva_top_bind.sv', 'env/scoreboards/chk_stale_resp.sv',
               'env/scoreboards/chk_watchdog.sv', 'tb/tb_top.sv']
BUDGET = json.loads((HERE / 'env/resource_budget.json').read_text(encoding='utf-8'))
DISK_STOP = BUDGET['limits']['disk_stop_free_bytes']
COV = os.environ.get('VLSIT_COV') == '1'     # code coverage model: build/p<profile>_cov, coverage.dat in the run folder
COV_OFF = HERE / 'env/coverage/code_cov_scope.vlt'
RAM_FLOOR = 1 << 30            # stop a stage when host available RAM falls below 1 GiB


class MemStat(ctypes.Structure):
    _fields_ = [('dwLength', ctypes.c_ulong), ('dwMemoryLoad', ctypes.c_ulong), ('ullTotalPhys', ctypes.c_ulonglong),
                ('ullAvailPhys', ctypes.c_ulonglong), ('ullTotalPageFile', ctypes.c_ulonglong),
                ('ullAvailPageFile', ctypes.c_ulonglong), ('ullTotalVirtual', ctypes.c_ulonglong),
                ('ullAvailVirtual', ctypes.c_ulonglong), ('ullAvailExtendedVirtual', ctypes.c_ulonglong)]


def avail_ram():
    m = MemStat()
    m.dwLength = ctypes.sizeof(MemStat)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.ullAvailPhys


class PMC(ctypes.Structure):
    _fields_ = [('cb', ctypes.c_ulong), ('PageFaultCount', ctypes.c_ulong)] + \
               [(n, ctypes.c_size_t) for n in ('PeakWorkingSetSize', 'WorkingSetSize', 'QuotaPeakPagedPoolUsage',
                                               'QuotaPagedPoolUsage', 'QuotaPeakNonPagedPoolUsage',
                                               'QuotaNonPagedPoolUsage', 'PagefileUsage', 'PeakPagefileUsage')]


def peak_ws(proc):
    """Peak working set of one child process (Windows), or None."""
    try:
        c = PMC()
        c.cb = ctypes.sizeof(PMC)
        if ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(int(proc._handle)), ctypes.byref(c), c.cb):
            return int(c.PeakWorkingSetSize)
    except Exception:
        pass
    return None


class Guard:
    """Samples host RAM and disk during a stage; sets .tripped when a limit is crossed."""
    def __init__(self, path):
        self.path, self.tripped, self.min_ram, self.min_disk = path, None, avail_ram(), shutil.disk_usage(path).free
        self.start_ram, self._stop = self.min_ram, threading.Event()
        self._t = threading.Thread(target=self._loop, daemon=True)

    def _loop(self):
        while not self._stop.wait(0.5):
            r, d = avail_ram(), shutil.disk_usage(self.path).free
            self.min_ram, self.min_disk = min(self.min_ram, r), min(self.min_disk, d)
            if d < DISK_STOP:
                self.tripped = 'free disk %d below stop threshold %d' % (d, DISK_STOP)
            elif r < RAM_FLOOR:
                self.tripped = 'available RAM %d below floor %d' % (r, RAM_FLOOR)

    def __enter__(self):
        self._t.start()
        return self

    def __exit__(self, *a):
        self._stop.set()
        self._t.join()

    def record(self):
        return {'host_ram_available_start_bytes': self.start_ram, 'host_ram_available_min_bytes': self.min_ram,
                'host_ram_drop_bytes': self.start_ram - self.min_ram, 'disk_free_min_bytes': self.min_disk,
                'guard_tripped': self.tripped}


def tool_env():
    env = os.environ.copy()
    env['VERILATOR_ROOT'] = str(VROOT)
    env['PATH'] = os.pathsep.join([str(GXX.parent), str(TOOLS / 'oss-cad-suite/bin'), str(TOOLS / 'oss-cad-suite/lib'),
                                   env.get('PATH', '')])
    env['TEMP'] = env['TMP'] = env['TMPDIR'] = TMP
    return env


def dir_bytes(p):
    return sum(f.stat().st_size for f in Path(p).rglob('*') if f.is_file())


def admit(path):
    free = shutil.disk_usage(path).free
    if free < DISK_STOP:
        sys.exit('ADMISSION REFUSED: free disk %d below stop threshold %d (resource_budget.json)' % (free, DISK_STOP))


def versions(env):
    out = {}
    for name, argv in (('verilator', [str(VERILATOR), '--version']), ('g++', [str(GXX), '--version'])):
        r = subprocess.run(argv, env=env, capture_output=True, text=True)
        out[name] = (r.stdout or r.stderr).splitlines()[0] if (r.stdout or r.stderr) else 'unknown'
    return out


def build_dir(profile):
    return HERE / 'build' / ('p%d%s' % (profile, '_cov' if COV else ''))


def runtime_sources(mdir):
    """Verilator runtime files named by the generated <prefix>_classes.mk (VM_GLOBAL_FAST/SLOW): follows the tool version."""
    names, take = [], False
    for ln in next(mdir.glob('*_classes.mk')).read_text().splitlines():
        if ln.startswith('VM_GLOBAL_FAST') or ln.startswith('VM_GLOBAL_SLOW'):
            take = True
        elif take and ln.strip().endswith('\\'):
            names.append(ln.strip().rstrip('\\').strip())
        else:
            take = False
    return [VROOT / 'include' / (n + '.cpp') for n in names if n]


def model_defines(mdir):
    """-DVM_<feature>=<0/1> as the generated <prefix>_classes.mk declares them (VM_PARALLEL_BUILDS is make-only)."""
    out = []
    for ln in next(mdir.glob('*_classes.mk')).read_text().splitlines():
        k, _, v = ln.partition(' = ')
        if k.startswith('VM_') and v.strip().isdigit() and k != 'VM_PARALLEL_BUILDS':
            out.append('-D%s=%s' % (k, v.strip()))
    return out


def build(profile, jobs, resume=False):
    out = build_dir(profile)
    admit(HERE)
    mdir = out / 'obj'
    if resume and (out / 'build.json').exists() and list(mdir.glob('*_classes.mk')):
        return compile_link(out, mdir, json.loads((out / 'build.json').read_text(encoding='utf-8')), jobs, tool_env())
    if out.exists():
        shutil.rmtree(out)                  # a build folder is regenerable; run records are kept in runs/
    mdir.mkdir(parents=True)
    env = tool_env()
    cmd = [str(VERILATOR), '--cc', '--exe', '--main', '--timing', '--assert', '--trace', '--trace-depth', '1',
           '--timescale', '1ns/1ps', '--top-module', 'tb_top', '+define+RV32D_PROFILE=%d' % profile,
           '-Wno-fatal', '--output-split', '10000', '--Mdir', str(mdir), str(WAIVERS)]
    if COV:
        cmd += ['--coverage-line', '--coverage-toggle', '--coverage-expr', str(COV_OFF)]
    # BUG-002 fixed in the RTL (declarations moved, 2026-12-23): no rule is demoted, so a new forward reference fails the build.
    cmd += ['+incdir+' + p.as_posix() for p in RTL_INCDIRS] + ['+incdir+tb', '+incdir+tb/generated']
    cmd += ['-f', '${VLSIT_RISCV_ROOT}/rtl/rv32_profile/filelist_rv32.f'] + ENV_SOURCES
    rec = {'profile': profile, 'started': datetime.datetime.now().astimezone().isoformat(timespec='seconds'),
           'cwd': HERE.as_posix(), 'environment': {k: env[k] for k in ('VLSIT_RISCV_ROOT', 'VERILATOR_ROOT', 'TEMP')},
           'tools': versions(env), 'verilate_argv': cmd, 'jobs': jobs}
    t0 = time.monotonic()
    with Guard(HERE) as g, (out / 'verilate.log').open('w') as log:
        p = subprocess.Popen(cmd, cwd=HERE, env=env, stdout=log, stderr=subprocess.STDOUT)
        while p.poll() is None:
            if g.tripped:
                p.kill()
            time.sleep(0.5)
        rec['verilate'] = {'exit': p.returncode, 'seconds': round(time.monotonic() - t0),
                           'peak_working_set_bytes': peak_ws(p)}
        rec['verilate_guard'] = g.record()
    if p.returncode:
        return finish_build(out, rec, 'verilate failed (exit %d), see %s' % (p.returncode, out / 'verilate.log'))
    return compile_link(out, mdir, rec, jobs, env)


def compile_link(out, mdir, rec, jobs, env):
    rt = VROOT / 'include'
    srcs = sorted(mdir.glob('*.cpp')) + runtime_sources(mdir)
    rec['runtime_sources'] = [s.name for s in runtime_sources(mdir)]
    cflags = ['-std=gnu++20', '-fcoroutines', '-O1', '-DVL_TIME_CONTEXT', '-DVM_SC=0'] + model_defines(mdir) + \
             ['-Wno-attributes', '-I' + mdir.as_posix(), '-I' + rt.as_posix(), '-I' + (rt / 'vltstd').as_posix()]
    if rec.get('cxx_flags') not in (None, cflags):
        for o in mdir.glob('*.o'):          # flags changed: every object is stale
            o.unlink()
    rec['cxx_flags'] = cflags
    peaks, errs, lock = [], [], threading.Lock()

    def cc(s):
        o = mdir / (s.stem + '.o')
        if o.exists() and o.stat().st_mtime >= s.stat().st_mtime:
            return o                        # --resume: object already compiled from this source
        p = subprocess.Popen([str(GXX)] + cflags + ['-c', str(s), '-o', str(o)], env=env,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        txt, _ = p.communicate()
        with lock:
            if p.returncode:
                errs.append('%s: %s' % (s.name, txt[-3000:]))
        return o

    t1 = time.monotonic()
    with Guard(HERE) as g:
        with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as pool:
            objs = list(pool.map(cc, srcs))
        key = 'compile_resume' if 'compile' in rec else 'compile'
        rec[key] = {'sources': len(srcs), 'errors': len(errs), 'seconds': round(time.monotonic() - t1)}
        rec[key + '_guard'] = g.record()
    if errs:
        (out / 'compile_errors.log').write_text('\n\n'.join(errs), encoding='utf-8')
        return finish_build(out, rec, 'C++ compile failed for %d source(s), see %s' % (len(errs), out / 'compile_errors.log'))
    exe = out / 'Vtb_top.exe'
    rsp = mdir / 'link.rsp'
    rsp.write_text(''.join(o.as_posix() + '\n' for o in objs))
    r = subprocess.run([str(GXX), '@' + rsp.as_posix(), '-pthread', '-latomic', '-o', str(exe)], env=env,
                       capture_output=True, text=True)
    rec['link'] = {'exit': r.returncode}
    if r.returncode:
        (out / 'link.log').write_text(r.stdout + r.stderr, encoding='utf-8')
        return finish_build(out, rec, 'link failed, see %s' % (out / 'link.log'))
    rec['executable'] = exe.as_posix()
    rec['executable_sha256'] = hashlib.sha256(exe.read_bytes()).hexdigest()
    return finish_build(out, rec, None)


def finish_build(out, rec, error):
    rec['seconds_total'] = sum(rec.get(k, {}).get('seconds', 0) for k in ('verilate', 'compile'))
    rec['build_output_bytes'] = dir_bytes(out)
    rec['status'] = 'fail' if error else 'pass'
    rec['error'] = error
    (out / 'build.json').write_text(json.dumps(rec, indent=1), encoding='utf-8', newline='\n')
    print(('BUILD FAIL: ' + error) if error else 'BUILD PASS: %s (%d s, %.0f MiB)' % (
        rec['executable'], rec['seconds_total'], rec['build_output_bytes'] / 2**20))
    return 1 if error else 0


def run_test(test, profile, seed, wave, timeout_s, run_id):
    exe = build_dir(profile) / 'Vtb_top.exe'
    if not exe.exists():
        sys.exit('no executable %s: run "build" first' % exe)
    src = HERE / 'tests/generated' / test
    if not (src / 'plusargs.txt').exists():
        sys.exit('no generated test %s' % src)
    admit(HERE)
    rd = HERE / 'runs' / run_id / test
    rd.mkdir(parents=True)
    for f in src.iterdir():
        if f.is_file():
            shutil.copy2(f, rd / f.name)
    args = [ln.strip() for ln in (src / 'plusargs.txt').read_text(encoding='utf-8').splitlines() if ln.strip()]
    if seed is not None:
        args = [a for a in args if not a.startswith('+SEED=')] + ['+SEED=%d' % seed]
    if wave:
        args += ['+WAVE=wave.vcd', '+WAVE_SCOPE=ports']
    argv = [exe.as_posix()] + args
    env = tool_env()
    rec = {'test': test, 'run_id': run_id, 'profile': profile, 'cwd': rd.relative_to(HERE).as_posix(),
           'argv': argv, 'timeout_s': timeout_s, 'build': json.loads((build_dir(profile) / 'build.json').read_text()),
           'started': datetime.datetime.now().astimezone().isoformat(timespec='seconds')}
    rec['build'] = {k: rec['build'].get(k) for k in ('tools', 'executable', 'executable_sha256', 'verilate_argv')}
    (rd / 'command.json').write_text(json.dumps(rec, indent=1), encoding='utf-8', newline='\n')
    t0, reason = time.monotonic(), None
    with Guard(HERE) as g, (rd / 'sim.log').open('w') as log:
        p = subprocess.Popen(argv, cwd=rd, env=env, stdout=log, stderr=subprocess.STDOUT)
        while p.poll() is None:
            if g.tripped:
                reason = g.tripped
                p.kill()
            elif time.monotonic() - t0 > timeout_s:
                reason = 'wall-clock timeout %d s' % timeout_s
                p.kill()
            time.sleep(0.5)
        usage = {'stage': 'simulate', 'exit': p.returncode, 'stop_reason': reason,
                 'seconds': round(time.monotonic() - t0, 1), 'peak_working_set_bytes': peak_ws(p)}
        usage.update(g.record())
    usage['run_output_bytes'] = dir_bytes(rd)
    (rd / 'resource_usage.json').write_text(json.dumps(usage, indent=1), encoding='utf-8', newline='\n')
    ev = subprocess.run([sys.executable, str(HERE / 'scripts/evaluate_run.py'), str(rd)], capture_output=True, text=True)
    (rd / 'evaluate.log').write_text(ev.stdout + ev.stderr, encoding='utf-8')
    end = [ln for ln in (rd / 'sim.log').read_text(errors='replace').splitlines() if 'tb_top: END' in ln]
    verdict = 'unknown'
    if (rd / 'results.json').exists():
        verdict = json.loads((rd / 'results.json').read_text(encoding='utf-8')).get('verdict', 'unknown')
    print('%-34s sim exit %s %s | end: %s | evaluator: %s | %.0f s, peak %.0f MiB | %s' % (
        test, p.returncode, ('(' + reason + ')') if reason else '', end[-1].split('END ')[-1] if end else 'none',
        verdict, usage['seconds'], (usage['peak_working_set_bytes'] or 0) / 2**20, rd.relative_to(HERE).as_posix()))
    return 0 if verdict == 'PASS' else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest='cmd', required=True)
    b = sub.add_parser('build')
    b.add_argument('--profile', type=int, default=0, choices=(0, 1, 2))
    b.add_argument('--jobs', type=int, default=BUDGET['limits'].get('pilot_compile_jobs', 1))
    b.add_argument('--resume', action='store_true', help='keep the verilated model and compiled objects; compile the rest and link')
    r = sub.add_parser('run')
    r.add_argument('tests', nargs='+')
    r.add_argument('--profile', type=int, default=0, choices=(0, 1, 2))
    r.add_argument('--seed', type=int)
    r.add_argument('--wave', action='store_true')
    r.add_argument('--timeout-s', type=int, default=3600)
    r.add_argument('--run-id')
    a = ap.parse_args()
    if a.cmd == 'build':
        return build(a.profile, a.jobs, a.resume)
    run_id = a.run_id or datetime.datetime.now().strftime('%Y%m%d_%H%M%S') + '_p%d' % a.profile
    rc = 0
    for t in a.tests:                                   # serial: one job at a time (resource_budget.json)
        rc |= run_test(t, a.profile, a.seed, a.wave, a.timeout_s, run_id)
    return rc


if __name__ == '__main__':
    sys.exit(main())
