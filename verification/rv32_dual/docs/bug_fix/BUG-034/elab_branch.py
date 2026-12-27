#!/usr/bin/env python3
# AI-GENERATED (Claude Opus 5.6). BUG-033 and BUG-034: lint of the four branches (2 harts, profile 0), logs lint_<phase>_<branch>.log.
# Usage (from verification/rv32_dual): python docs/bug_fix/BUG-034/elab_branch.py <before|after>
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
W = Path(__file__).resolve().parent
sys.path.insert(0, str(W.parents[2] / 'scripts/static'))
import static_common as C                              # noqa: E402
B = {'rv32': 'rtl/rv32_profile/filelist_rv32.f', 'rv64': 'rtl/non_coherence_cluster/filelist.f',
     'pipe64': 'rtl/pipe_profile/filelist_pipe.f', 'pipe32': 'rtl/pipe_profile/filelist_pipe_rv32.f'}


def one(b):
    w = [str(C.RD.WAIVERS)] if b.endswith('32') else []
    cmd = [str(C.RD.VERILATOR), '--lint-only', '-Wall', '-Wwarn-USEBEFOREDECL'] + w + ['--timing'] + C.INCDIRS + \
          ['-f', str(C.RD.ROOT / B[b]), '--top-module', C.TOP, '-GPARA_CPU_NUM=2', '-GPARA_TIMING_PROFILE=0']
    rc, text, _ = C.tool(cmd, W / ('lint_%s_%s.log' % (sys.argv[1], b)))
    ls = text.splitlines()
    return b, rc, sum(x.startswith('%Error') and 'Exiting' not in x for x in ls), sum(x.startswith('%Warning') for x in ls)


with ThreadPoolExecutor(2) as ex:
    for r in ex.map(one, B):
        print('%s: exit %s, %d errors, %d warnings' % r, flush=True)
