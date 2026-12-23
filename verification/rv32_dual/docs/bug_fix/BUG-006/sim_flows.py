#!/usr/bin/env python3
# AI-GENERATED (Claude Opus 5.6, 2026-12-23). BUG-006 work script (vlsit-rtl-bug-fix).
# Simulates the two coherence_fix flows with the unchanged testbench and tests of verification/rv32_profile
# (64-bit cluster, 4 harts, timing profile 0). Only tool paths and the filelist choice are set here.
#   cf_fix: rtl/coherence_fix/filelist_fix.f                  every test must PASS
#   cf_pre: rtl/coherence_fix/filelists/pre_merge/filelist_pre.f  TC-07 with 4 harts must hang (recorded defect 1)
# Usage: python sim_flows.py build <cf_fix|cf_pre> [jobs]   |   relink <cf_fix|cf_pre>   |   python sim_flows.py run <cf_fix|cf_pre> <TC-xx[:part]> ...
import ctypes
import importlib.util
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
PROF = ROOT / 'verification/rv32_profile'
os.environ['PATH'] = 'C:\\msys64\\ucrt64\\bin;' + os.environ['PATH']
sys.path.insert(0, str(PROF))
spec = importlib.util.spec_from_file_location('rv32_profile_run', PROF / 'run.py')
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)
R.VERILATOR = Path('C:/Tools/oss-cad-suite/bin/verilator_bin.exe')
R.VROOT = Path('C:/Tools/oss-cad-suite/share/verilator')
R.GXX = Path('C:/msys64/ucrt64/bin/g++.exe')
FLOWS = {'cf_ctrl': 'C:/AIUsage/sessions/2026-12-22_vlsit-riscv-filelist-paths/data/bug006_ctrl/filelist_ctrl.f',      # control: cf_fix with the three BUG-010 files of 514147f~1
         'now64': 'rtl/non_coherence_cluster/filelist.f',       # current 64-bit product cluster
         'cf_fix': 'rtl/coherence_fix/filelist_fix.f', 'cf_pre': 'rtl/coherence_fix/filelists/pre_merge/filelist_pre.f'}


class Mem(ctypes.Structure):
    _fields_ = [('n', ctypes.c_ulong), ('load', ctypes.c_ulong)] + [(x, ctypes.c_ulonglong) for x in 'tp ap tf af tv av ax'.split()]


def free_gib():
    m = Mem()
    m.n = ctypes.sizeof(Mem)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.ap / 2**30


_run = R.subprocess.run


def gated(cmd, **kw):                       # wait before each compiler process while free RAM is below 3 GiB
    if '-c' in cmd:
        while free_gib() < 3:
            time.sleep(3)
    rsp = [c for c in cmd if c.startswith('@')]
    if rsp:                                 # link: Verilator 5.055 has one more runtime file than the list in run.py
        obj = Path(rsp[0][1:]).parent / 'verilated_rtmd.o'
        inc = R.VROOT / 'include'
        _run([str(R.GXX), '-std=gnu++20', '-O1', '-DVM_TRACE=1', '-DVM_TRACE_VCD=1', '-DVL_TIME_CONTEXT', f'-I{inc}', f'-I{inc / "vltstd"}',
              '-c', str(inc / 'verilated_rtmd.cpp'), '-o', str(obj)], check=True)
        cmd = cmd[:2] + [obj.as_posix()] + cmd[2:]
    return _run(cmd, **kw)


def relink(xlen):                           # link again from the objects of the newest build folder
    out = PROF / 'build' / R.cfg_name(4, 0, xlen)
    rsp = max(out.glob('obj_*/link.rsp'), key=lambda x: x.stat().st_mtime)
    return gated([str(R.GXX), '@' + rsp.as_posix(), '-pthread', '-latomic', '-o', str(out / 'Vtb_rv32_cluster.exe')]).returncode


def main():
    act, flow = sys.argv[1], sys.argv[2]
    xlen = 32 if flow == 'now32' else 64     # now32: current RV32 product cluster, filelist and waivers of run.py
    R.FL_TAG, R.BASE64 = flow, False
    if xlen == 64:
        R.FILELIST64 = ROOT / FLOWS[flow]
    if act == 'build':
        R.subprocess.run = gated
        return R.build(4, 0, int(sys.argv[3]) if len(sys.argv) > 3 else 4, xlen)
    if act == 'relink':
        return relink(xlen)
    rc = 0
    for t in sys.argv[3:]:
        tc, _, part = t.partition(':')
        os.environ['TC07_PART'] = part or '4'
        rc |= R.run_case(tc, 4, 0, tag='bug006_%s_%s%s' % (flow, tc, '_part' + part if part else ''), xlen=xlen)['verdict'] != 'PASS'
    return rc


if __name__ == '__main__':
    sys.exit(main())
