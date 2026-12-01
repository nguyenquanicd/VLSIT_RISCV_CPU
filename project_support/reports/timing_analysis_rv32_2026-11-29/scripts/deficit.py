"""Cells still missing per endpoint family after all implemented options, for several clock targets.

Usage: python deficit.py [run]      (default tp2)
For every endpoint of the 10,000-worst list the arrival after the implemented options is estimated as
arrival(1.282 ns run) - gain(all options) (gain from margin30_coverage_v2: family model up to G7 with the best share,
path-based gains of G12, G10, G11d, G11f). The deficit for a target period T is (arrival - required(T)) / 0.0404 ns,
with required(T) = T - 0.0404 x (setup and clock-to-Q already inside the reported required/arrival of the 1.282 ns run).
Targets: 1.282 ns at SS (600 MHz, 30 % margin); 1 GHz at TT with 30 % margin (0.769 ns at TT) and 1 GHz at TT without
margin (1.0 ns at TT), both converted to SS-equivalent cells with k = TT/SS speed ratio 1.45 (assumption, no TT library)
plus 50 ps uncertainty and +10 % wire delay (assumptions of `project_support/reports/RV32_TIMING_REPORT.md` Section E.1).
Prints per family: endpoints, endpoints still failing, median / p90 / max deficit in cells, and the number of extra
pipeline cuts needed by the worst path (ceil(path cells / budget) - 1). Exit code 0.
"""
import collections
import math
import os
import re
import sys
import zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asic_lib as A
import categories as C
import margin30_coverage_v2 as V

CELL = 0.0404
CLKQ = 0.092
K = 1.45


def budget_cells(period_tt=None, period_ss=None):
    """Cells of logic that fit one stage (SS-equivalent)."""
    if period_ss is not None:
        return (period_ss - CLKQ) / CELL
    return (period_tt - CLKQ / K - 0.05) / (CELL / K * 1.10)


TARGETS = [('600 MHz SS, 30 % margin (1.282 ns)', budget_cells(period_ss=1.282)),
           ('1 GHz TT, 30 % margin (0.769 ns TT)', budget_cells(period_tt=1.0 / 1.3)),
           ('1 GHz TT, no margin (1.0 ns TT)', budget_cells(period_tt=1.0)),
           ('1 GHz SS, 30 % margin (0.769 ns SS)', budget_cells(period_ss=1.0 / 1.3))]


def main():
    run = sys.argv[1] if len(sys.argv) > 1 else 'tp2'
    z = zipfile.ZipFile(os.path.join(A.BASE, A.RUNS[run]))
    ep = A.parse_endpoints(z)
    best = {}
    for rep in ('synth_timing_reg2reg.rpt', 'synth_timing_violate.rpt', 'synth_timing_in2reg.rpt'):
        for p in A.iter_paths(z, rep):
            if p['end'] not in best or p['slack'] < best[p['end']]['slack']:
                best[p['end']] = p
    base_cells = (1.282 - CLKQ) / CELL                      # cells that fit at 1.282 ns
    fam = collections.defaultdict(list)
    for name, cell, arr, req, s in ep:
        f = C.cat_of(name)
        p = best.get(name.rsplit('/', 1)[0])
        old = max(g for _, g, _ in V.old_gain_list(f, p))
        new = V.new_gain(name, p, f, 4)
        cells_now = base_cells - s / CELL                    # logic cells of the worst path today
        cells_after = cells_now - (old + new) / CELL
        fam[f].append(cells_after)
    print('budgets (SS-equivalent cells per stage): ' + ', '.join(f'{n}: {b:.1f}' for n, b in TARGETS))
    for tname, b in TARGETS:
        print(f'\n== {tname}: budget {b:.1f} cells')
        print('%-58s %6s %7s %6s %6s %6s %6s' % ('family', 'ep', 'fail', 'p50', 'p90', 'max', 'cuts'))
        tot_fail = 0
        for f, v in sorted(fam.items(), key=lambda kv: -len(kv[1])):
            d = sorted(x - b for x in v)
            fail = sum(1 for x in d if x > 0)
            tot_fail += fail
            p50, p90, mx = d[len(d) // 2], d[int(len(d) * 0.9)], d[-1]
            cuts = max(0, math.ceil(max(v) / b) - 1)
            print('%-58s %6d %7d %6.1f %6.1f %6.1f %6d' % (f, len(v), fail, p50, p90, mx, cuts))
        print(f'total failing (of {len(ep)}): {tot_fail}')


if __name__ == '__main__':
    main()
