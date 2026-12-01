"""Timing budget at 1 GHz typical and a first-order performance model for the RV32 CVA6 cluster.

Usage: python arch_model.py      (prints the tables used in `project_support/reports/RV32_TIMING_REPORT.md` (Part E) and writes ../data/arch_model.json)

Inputs measured on the DC run tp2 (SS 0.99 V 125 C cworst, `project_support/reports/RV32_TIMING_REPORT.md` (Part B)):
  cell delay 0.0404 ns (mean on the critical paths), clock-to-Q 0.092 ns, mean setup -0.016 ns.
Assumption (no TT library in the data): typical-corner delay = SS delay / k, k in {1.30, 1.45, 1.60}.
Performance model: CPI = 1 + sum(event rate x penalty); every rate and penalty below is an assumption stated in the
report, not a measurement. Exit code 0.
"""
import json
import os

CELL_SS, CKQ_SS, SETUP_SS = 0.0404, 0.092, -0.016
K = [1.30, 1.45, 1.60]
UNC_POST_CTS = 0.050          # jitter + skew + OCV after clock tree (assumption, ns, does not scale with corner)
WIRE_DERATE = 1.10            # post-layout wire delay on top of WLM (assumption)


def cells_budget(period, k, margin=0.0):
    t = period * (1.0 - margin)
    logic = t - CKQ_SS / k - SETUP_SS / k - UNC_POST_CTS
    return logic / (CELL_SS / k * WIRE_DERATE)


# worst path depth (cells, SS) per function in tp2 and after the options already in the RTL
UNITS = [  # name, worst now, after S/G options (estimate), note
    ('PMP -> TLB fill (PTW)', 36, 22, 'S4 precompute'),
    ('Sharer directory lookup', 45, 36, 'S3/G3 request stage'),
    ('Write-back loop (FPU/AES/MUL -> operands)', 46, 38, 'S2, G2, G4'),
    ('LSU: PMP + translate + HPDcache handshake', 47, 40, 'S4 removes PMP part'),
    ('Frontend: ITLB + PMP + I-cache enable', 40, 30, 'S4'),
    ('LLC read loop via HPDcache', 58, 45, 'G7 ends loop at the register'),
    ('FPU divide/sqrt iteration (radix 16)', 33, 33, 'none'),
    ('HPDcache miss decision -> replay table', 39, 39, 'none'),
    ('Integer multiplier', 22, 12, 'G4 (cells are slow: about 0.08 ns each)'),
    ('Coherence fabric -> bank arbiter', 53, 40, 'S3/G3, G6'),
    ('FPU FMA stage', 49, 33, 'S2'),
    ('ALU -> scoreboard / ICG enable', 37, 37, 'none'),
]
MUL_CELL_FACTOR = {'Integer multiplier': 2.0}   # adder cells are about twice the mean delay

# first-order CPI model (assumptions, integer-dominated application code)
MIX = {'branch': 0.15, 'load': 0.22, 'store': 0.10, 'mul': 0.02, 'fp': 0.03}
BASE = {   # current CVA6 configuration in this repository (assumptions where not measured)
    'mispredict_rate': 0.10,      # BHT 128 entries, 3-bit history, BTB 32
    'mispredict_penalty': 5,      # redirect from execute to PC generation
    'taken_bubble_rate': 0.05,    # taken branches missing the BTB
    'taken_bubble': 1,
    'load_use_dep': 0.35,         # fraction of loads whose result the next instruction needs
    'load_use_extra': 1,          # cycles lost per dependent load (hit)
    'mul_extra': 1,               # dependent MUL (MUL-LAT: 2 cycles per MUL)
    'fp_extra': 2,                # dependent FP op
    'dmiss_rate': 0.02,           # misses per load
    'miss_penalty': 30,           # cycles, LLC hit (LD-LAT: about 40 cycles per miss incl. issue)
    'imiss_per_instr': 0.005,
    'imiss_penalty': 30,
}
DEEP = dict(BASE, **{             # proposed pipeline at 1 GHz typical
    'mispredict_rate': 0.065,     # gshare 1 K entries, BTB 128, RAS 8 (assumption)
    'mispredict_penalty': 7,      # two more front-end stages
    'taken_bubble_rate': 0.02,    # next-line predictor in PC generation
    'load_use_extra': 2,          # address -> TLB/tag -> data/align
    'mul_extra': 2,               # three-stage multiplier
    'fp_extra': 3,                # one more FPU stage
    'miss_penalty': 36,           # cycles: same ns latency at a faster clock plus 2 boundary registers
    'imiss_penalty': 36,
})


def cpi(p):
    c = p.get('base_cpi', 1.0)
    c += MIX['branch'] * (p['mispredict_rate'] * p['mispredict_penalty'] + p['taken_bubble_rate'] * p['taken_bubble'])
    c += MIX['load'] * (p['load_use_dep'] * p['load_use_extra'] + p['dmiss_rate'] * p['miss_penalty'])
    c += MIX['mul'] * 0.5 * p['mul_extra'] + MIX['fp'] * 0.5 * p['fp_extra']
    c += p['imiss_per_instr'] * p['imiss_penalty']
    return c


def main():
    out = {'budget': {}, 'units': [], 'perf': {}}
    print('Cells (SS-equivalent) that fit one stage at 1 GHz typical:')
    for k in K:
        b0, b10 = cells_budget(1.0, k), cells_budget(1.0, k, 0.10)
        out['budget'][k] = [round(b0, 1), round(b10, 1)]
        print(f'  k={k:.2f}: no margin {b0:5.1f}   10 % margin {b10:5.1f}')
    target = round(cells_budget(1.0, 1.45, 0.10))
    print('design target (k=1.45, 10 % margin):', target, 'cells')
    for n, now, after, note in UNITS:
        eff = after * MUL_CELL_FACTOR.get(n, 1.0)
        stages = max(1, -(-int(round(eff)) // target))
        out['units'].append([n, now, after, stages, note])
        print(f'  {n:45s} now {now:3d} after options {after:3d} -> stages needed {stages}')
    # frequency of the current RTL at TT (from the worst arrival 1.77 ns at SS, WLM, no margin)
    arr_now = 1.77
    f_now = {k: round(1000.0 / (arr_now / k + UNC_POST_CTS), 0) for k in K}
    c0, c1 = cpi(BASE), cpi(DEEP)
    print('CPI current %.3f, proposed %.3f' % (c0, c1))
    for k in K:
        speed = (1000.0 / f_now[k]) * c0 / c1    # (f_new / f_now) * (CPI_now / CPI_new) with f_new = 1000 MHz
        out['perf'][k] = {'f_now_MHz': f_now[k], 'speedup': round(speed, 3)}
        print(f'  k={k:.2f}: current RTL at TT about {f_now[k]:.0f} MHz; proposed 1 GHz gives x{speed:.2f} performance')
    # options compared at each k: A current RTL, B current RTL + S/G options (39-cell stages), C deep pipeline 1 GHz,
    # D deep pipeline + dual issue (base CPI 0.75, assumption) 1 GHz
    OPT_B = dict(BASE, fp_extra=3, mul_extra=2)          # S2 and G4 add one cycle to dependent FP and MUL
    DUAL = dict(DEEP, base_cpi=0.75)
    f_b = {k: round(1000.0 / (1.667 / k + UNC_POST_CTS), 0) for k in K}
    table = []
    for k in K:
        perf = {'A': f_now[k] / c0, 'B': f_b[k] / cpi(OPT_B), 'C': 1000.0 / c1, 'D': 1000.0 / cpi(DUAL)}
        rel = {n: round(v / perf['A'], 2) for n, v in perf.items()}
        table.append((k, f_now[k], f_b[k], rel))
        print(f'  k={k:.2f}: f A {f_now[k]:.0f} MHz, B {f_b[k]:.0f} MHz, C/D 1000 MHz; relative performance', rel)
    out['options'] = {'cpi': {'A': round(c0, 3), 'B': round(cpi(OPT_B), 3), 'C': round(c1, 3), 'D': round(cpi(DUAL), 3)},
                      'table': [[k, a, b, r] for k, a, b, r in table]}
    print('CPI A %.3f B %.3f C %.3f D %.3f' % (c0, cpi(OPT_B), c1, cpi(DUAL)))
    # sensitivity: what if only frequency rises (no predictor upgrade)?
    c2 = cpi(dict(DEEP, mispredict_rate=BASE['mispredict_rate'], taken_bubble_rate=BASE['taken_bubble_rate']))
    out['perf']['cpi'] = {'current': round(c0, 3), 'proposed': round(c1, 3), 'proposed_no_predictor': round(c2, 3)}
    print('CPI proposed without the predictor upgrade %.3f' % c2)
    os.makedirs(os.path.join(os.path.dirname(__file__), '..', 'data'), exist_ok=True)
    json.dump(out, open(os.path.join(os.path.dirname(__file__), '..', 'data', 'arch_model.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
