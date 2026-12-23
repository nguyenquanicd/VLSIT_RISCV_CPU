#!/usr/bin/env python3
# AI-GENERATED (Claude Opus 5.5, 2026-12-23). BUG-008 copy of the BUG-002 work script (vlsit-rtl-bug-fix).
# Elaborates the cluster TOP of one profile branch with Verilator and writes:
#   strict_<tag>_<branch>.log : build options of scripts/run_dut.py WITHOUT -Wwarn-USEBEFOREDECL (exit = test result)
#   lint_<tag>_<branch>.log   : -Wall with USEBEFOREDECL demoted, for lint-diff (R-012)
# Usage (from verification/rv32_dual): python docs/bug_fix/BUG-002/elab_branch.py <branch> <tag:before|after>
# Branches: rv32, rv64, pipe64, pipe32, cf_merged, cf_pre (coherence_fix variants, sweep only).
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'scripts' / 'static'))
import static_common as C                              # noqa: E402

BRANCHES = {'rv32': 'rtl/rv32_profile/filelist_rv32.f', 'rv64': 'rtl/non_coherence_cluster/filelist.f',
            'pipe64': 'rtl/pipe_profile/filelist_pipe.f', 'pipe32': 'rtl/pipe_profile/filelist_pipe_rv32.f'}
WORK = Path(__file__).resolve().parent


def main():
    br, tag = sys.argv[1], sys.argv[2]
    fl = ['-f', '${VLSIT_RISCV_ROOT}/' + BRANCHES[br]]
    base = [str(C.RD.VERILATOR), '--lint-only', '--timing'] + C.INCDIRS + fl + ['--top-module', C.TOP,
                                                                                 '-GPARA_CPU_NUM=2', '-GPARA_TIMING_PROFILE=0']
    waiv = [str(C.RD.WAIVERS)] if br in ('rv32', 'pipe32') else []
    out = {}
    for kind, extra in (('strict', ['-Wno-fatal']), ('lint', ['-Wall', '-Wwarn-USEBEFOREDECL'])):
        log = WORK / ('%s_%s_%s.log' % (kind, tag, br))
        rc, text, rec = C.tool(base[:2] + extra + waiv + base[2:], log)
        ubd = sorted(set(re.findall(r"USEBEFOREDECL: .*?VLSIT_RISCV_CPU[/\\](\S+?):(\d+):\d+: Reference to signal '(\w+)'", text)))
        out[kind] = {'exit': rc, 'usebeforedecl': len(ubd), 'sites': ['%s:%s %s' % (f.replace('\\', '/'), n, s) for f, n, s in ubd],
                     'errors': sum(1 for ln in text.splitlines() if ln.startswith('%Error') and 'Exiting' not in ln),
                     'seconds': rec['seconds']}
    (WORK / ('elab_%s_%s.json' % (tag, br))).write_text(json.dumps(out, indent=1), encoding='utf-8', newline='\n')
    print('%-7s %-6s strict exit %d (USEBEFOREDECL %d, errors %d) | lint exit %d' % (
        br, tag, out['strict']['exit'], out['strict']['usebeforedecl'], out['strict']['errors'], out['lint']['exit']))
    return out['strict']['exit']


if __name__ == '__main__':
    sys.exit(main())
