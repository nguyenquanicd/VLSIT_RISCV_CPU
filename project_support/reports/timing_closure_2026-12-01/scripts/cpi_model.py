"""First-order CPI cost of adding one cycle to each loop of the RV32 core, and the performance of the clock targets.

Usage: python cpi_model.py
Assumptions (the same as project_support/reports/arch_1ghz_2026-11-30/ARCH_1GHZ_STUDY.md Section 5, integer-leaning
application code): base CPI 1.48; per instruction 15 % branches (10 % mispredicted, 60 % taken), 22 % loads (35 % used
by the next instruction, 2 % D-cache miss), 10 % stores, 2 % MUL, 3 % FP (1 % of FP is FDIV/FSQRT), 0.5 % integer DIV,
0.5 % I-cache miss per instruction; about 25 % of ALU instructions are consumed by the next instruction.
Prints the CPI increase per +1 cycle in each loop and the relative performance (instructions per second) of several
design points. Exit code 0.
"""
BASE_CPI = 1.48
EVENTS = [  # (loop, events per instruction, cycles added by one more stage in the loop)
    ('ALU -> ALU bypass (dependent ALU instruction)', 0.55 * 0.25, 1),
    ('load -> use', 0.22 * 0.35, 1),
    ('taken branch / jump fetch redirect (no next-line predictor)', 0.15 * 0.60, 1),
    ('branch mispredict penalty', 0.15 * 0.10, 1),
    ('MUL -> dependent', 0.02 * 0.5, 1),
    ('FP -> dependent', 0.03 * 0.5, 1),
    ('D-cache miss (L1 -> directory -> LLC)', 0.22 * 0.02, 1),
    ('I-cache miss', 0.005, 1),
    ('integer DIV latency', 0.005, 1),
    ('FDIV / FSQRT latency doubled (about +10 cycles)', 0.03 * 0.01, 10),
    ('DTLB / ITLB refill or page-table walk level', 0.002, 1),
]


def main():
    print('CPI increase for one more cycle in each loop (base CPI %.2f):' % BASE_CPI)
    for name, rate, cyc in EVENTS:
        d = rate * cyc
        print('  %-62s +%.4f CPI  (+%.2f %%)' % (name, d, 100 * d / BASE_CPI))
    print()
    points = [
        ('A today, best measured frequency at SS (1.68 ns critical path)', 1000 / 1.68 / 1.0, BASE_CPI),
        ('B 600 MHz SS with margin closed, no CPI cost (plan of Section 4)', 600.0, BASE_CPI),
        ('C 1 GHz TT with margin, deeper pipeline, single issue', 1000.0, BASE_CPI + 0.077 + 0.015 + 0.010 + 0.015 + 0.004),
        ('D C + next-line predictor and larger predictor (mispredict 10 % -> 6.5 %)', 1000.0,
         BASE_CPI + 0.077 + 0.015 * 0.65 + 0.010 + 0.015 + 0.004 - 0.15 * 0.035 * 5),
        ('E D + dual issue (base CPI 1.48 -> 1.15, first order)', 1000.0,
         1.15 + 0.077 + 0.015 * 0.65 + 0.010 + 0.015 + 0.004 - 0.15 * 0.035 * 5),
    ]
    ref = points[1][1] / points[1][2]
    print('design point                                                          MHz    CPI   perf vs B')
    for name, f, cpi in points:
        print('  %-66s %5.0f  %5.2f  %5.2f' % (name, f, cpi, f / cpi / ref))


if __name__ == '__main__':
    main()
