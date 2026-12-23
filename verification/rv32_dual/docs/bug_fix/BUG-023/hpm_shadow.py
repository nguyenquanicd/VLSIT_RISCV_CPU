#!/usr/bin/env python3
# AI-GENERATED (Claude Opus 5.6). BUG-023: the user shadows hpmcounterN / hpmcounterNh must return the value of
# mhpmcounterN / mhpmcounterNh (RISC-V privileged specification, Zihpm; RV32 high halves). Uses the unchanged RV32
# testbench of verification/rv32_profile; every hart writes counters 3 to 8 with events off and reads all four CSRs.
# Usage (from verification/rv32_dual): python docs/bug_fix/BUG-023/hpm_shadow.py <Vtb_rv32_cluster.exe> <run folder> [harts]
import os
import subprocess
import sys
from pathlib import Path

os.environ['VLSIT_TB_XLEN'] = '32'
os.environ['PATH'] = 'C:\\msys64\\ucrt64\\bin;' + os.environ['PATH']
sys.path.insert(0, str(Path(__file__).resolve().parents[4] / 'rv32_profile'))
import asm_rv32                                        # noqa: E402
import tests                                           # noqa: E402

for n in range(3, 9):
    asm_rv32.CSR.update({'x_mlo%d' % n: 0xB00 + n, 'x_mhi%d' % n: 0xB80 + n, 'x_ulo%d' % n: 0xC00 + n, 'x_uhi%d' % n: 0xC80 + n,
                         'x_evt%d' % n: 0x320 + n})


def tc(p, harts):
    tests.prologue(p, harts)
    for h in range(harts):
        p.label('main_h%d' % h)
        for n in range(3, 9):
            p.csrw('x_evt%d' % n, 'zero')              # event 0: the counter stands still
            p.li('a0', 0xA0000000 + (h << 8) + n); p.csrw('x_mhi%d' % n, 'a0')
            p.li('a0', 0x50000000 + (h << 8) + n); p.csrw('x_mlo%d' % n, 'a0')
        for n in range(3, 9):
            for csr, v in (('x_mhi', 0xA0000000), ('x_mlo', 0x50000000), ('x_ulo', 0x50000000), ('x_uhi', 0xA0000000)):
                p.csrr('a0', csr + str(n)); p.check(h, '%s%d' % (csr[2:], n), 'a0', v + (h << 8) + n)
        p.done()


def main():
    exe, run, harts = sys.argv[1], Path(sys.argv[2]).resolve(), int(sys.argv[3]) if len(sys.argv) > 3 else 4
    run.mkdir(parents=True, exist_ok=True)
    tests.CASES['HPM'] = tc
    tests.write_case('HPM', harts, run)
    out = subprocess.run([exe, '+RUN=' + run.as_posix(), '+FAULT=0', '+BOOT_HI=0', '+TIMEOUT=100000', '+EXPERIMENT=0'], cwd=run,
                         capture_output=True, text=True, timeout=600).stdout
    (run / 'sim.log').write_text(out)
    names = {ln.split()[0]: ln.split()[1] for ln in (run / 'checks.txt').read_text().splitlines()}
    for ln in out.splitlines():
        w = ln.split()
        if ln.startswith('CHECK h') and 'FAIL' in ln:
            print(names.get(w[1] + w[2], ''), ln)
        elif ln.startswith(('checks', 'RESULT', 'assertion failures', 'CHECK watchdog')):
            print(ln)
    return 0 if 'RESULT: PASS' in out else 1


if __name__ == '__main__':
    sys.exit(main())
