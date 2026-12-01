"""Estimate which endpoints the implemented fixes close at the real target: 600 MHz WITH the 30 % margin (1.282 ns).

Usage: python margin30_coverage.py [run]      (default tp2)
For every endpoint of the endpoint list (the 10,000 worst, slack -0.48 .. -0.30 ns at 1.282 ns) the script adds the
estimated gain of the fixes that act on its family (cells removed x 0.0404 ns, or a share of the family when only part
of its paths is affected) and counts the endpoints whose slack becomes >= 0. Gains are estimates from the path analysis
(`project_support/reports/RV32_TIMING_REPORT.md` Sections A.5, 11, 12 and `project_support/reports/RV32_TIMING_REPORT.md` Sections C.12 to 15), not synthesis results.
The endpoints with slack between -0.30 ns and 0 are not in the list; QoR reports 39,242 violating paths in total.
Exit code 0.
"""
import collections
import os
import sys
import zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asic_lib as A
import categories as C

CELL = 0.0404
# family -> list of (share of the family's endpoints, gain in ns, fix)
GAIN = {
    'PMP->TLB entries': [(1.0, 14 * CELL, 'S4')],
    'Directory (PLRU/lookup/read regs)': [(1.0, 9 * CELL, 'S3/G3/S8')],
    'Directory ICG enable': [(1.0, 9 * CELL, 'S3/G3')],
    'AES result loop (scoreboard result, operands, flush addr)': [(1.0, 8 * CELL, 'S2/G2/G4')],
    'FPU FMA': [(1.0, 16 * CELL, 'S2')],
    'Multiplier / divider': [(0.7, 0.80, 'G4 (multiplier paths)'), (0.3, 0.0, 'divider: none')],
    'LSU bypass / load pipe': [(0.85, 7 * CELL, 'S4 (paths through PMP)'), (0.15, 0.0, 'none')],
    'Frontend / I-cache / commit / CSR regfile': [(0.26, 10 * CELL, 'S4 (paths through PMP)'), (0.74, 0.0, 'none')],
    'LLC': [(0.35, 14 * CELL, 'G7 (R loop)'), (0.65, 0.0, 'LLC internal: none')],
    'CCU fabric (txn table, arb)': [(0.21, 9 * CELL, 'S3/G3'), (0.15, 7 * CELL, 'G6'), (0.64, 0.0, 'probe-busy (G8, not built)')],
    'CSR block (AXI4-Lite rsp fifo)': [(1.0, 0.60, 'S5')],
    'HPDcache (rtab/probe lock ICG)': [(0.25, 7 * CELL, 'S4 (paths through PMP)'), (0.75, 0.0, 'none')],
    'FPU div/sqrt': [(1.0, 0.0, 'none')],
    'Scoreboard other (rd, cause)': [(0.4, 8 * CELL, 'S2 (FPU paths)'), (0.6, 0.0, 'ALU: none')],
    'PMU counters': [(1.0, 0.0, 'none')],
    'other': [(1.0, 0.0, 'none')],
}


def main():
    run = sys.argv[1] if len(sys.argv) > 1 else 'tp2'
    z = zipfile.ZipFile(os.path.join(A.BASE, A.RUNS[run]))
    ep = A.parse_endpoints(z)
    fam = collections.defaultdict(list)
    for name, cell, arr, req, sl in ep:
        fam[C.cat_of(name)].append(sl)
    tot = len(ep)
    closed_all = 0.0
    rows = []
    for f, sls in sorted(fam.items(), key=lambda kv: -len(kv[1])):
        closed = 0.0
        for share, gain, _ in GAIN.get(f, [(1.0, 0.0, 'none')]):
            closed += share * sum(1 for s in sls if s + gain >= 0.0)
        worst_after = max((min(sls) + g) for _, g, _ in GAIN.get(f, [(1.0, 0.0, '')]))
        rows.append((f, len(sls), round(closed), round(100.0 * closed / len(sls), 1), round(min(sls), 3), round(worst_after, 3)))
        closed_all += closed
    print(f'{run}: endpoints in the list {tot} (slack {ep[0][4]:.3f} .. {ep[-1][4]:.3f} ns at 1.282 ns)')
    print('%-58s %6s %7s %6s %8s %12s' % ('family', 'ep', 'closed', '%', 'worst', 'best after'))
    for r in rows:
        print('%-58s %6d %7d %5.1f%% %8.3f %12.3f' % r)
    print(f'closed by the implemented fixes: {closed_all:.0f} of {tot} ({100.0 * closed_all / tot:.1f} %)')
    need = collections.Counter()
    for f, sls in fam.items():
        best = max(g for _, g, _ in GAIN.get(f, [(1.0, 0.0, '')]))
        need[f] = round(-(min(sls) + best) / CELL, 1)
    print('cells still to remove on the worst path of each family (after the best fix):')
    for f, n in sorted(need.items(), key=lambda kv: -kv[1]):
        print(f'   {f:58s} {n:5.1f}')


if __name__ == '__main__':
    main()
