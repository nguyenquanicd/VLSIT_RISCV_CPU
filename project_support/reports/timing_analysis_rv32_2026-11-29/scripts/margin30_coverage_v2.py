"""Estimate how many of the 10,000 worst endpoints reach slack >= 0 at 1.282 ns (600 MHz with the 30 % margin) for
cumulative sets of timing options, including G12, G10, G11d and G11f.

Usage: python margin30_coverage_v2.py [run] [threshold_ns]      (default tp2, 0.0)
  threshold_ns: slack an endpoint must reach; 0.0 = 1.282 ns (600 MHz with the margin), -0.385 = 1.667 ns (600 MHz
  without margin; only the endpoints below the threshold are counted).
Method:
  * Options implemented up to G7 (S2..S11, G2..G7): the family model of margin30_coverage.py (share of a family x
    estimated gain), except that in the write-back families an endpoint with a reported path gets, from S2/G2/G4, the
    cells of its path after the output of the FPU, the AES unit or the multiplier that it crosses (none if it crosses
    none of them; these options register the unit output).
  * G12, G10, G11d, G11f: gain per endpoint from its worst reported path (synth_timing_reg2reg/violate/in2reg):
      G11d  path crosses the PMP data interface (not the fetch side): gain = (PMP cells - 2) x 0.0404 ns;
            path starts at pmpaddr_q and runs through PMP logic merged in the LSU: gain = 14 cells [estimate]
      G11f  path crosses the PMP data interface on the fetch side (frontend / I-cache family, or fetch nets):
            gain = (PMP cells - 2) x 0.0404 ns
      G12   path crosses resolved_branch / flush_unissued and ends at a scoreboard payload field or its clock gate:
            closed (the enable loses the branch term); path crosses the operand forwarding of issue_read_operands:
            8 cells; path starts at alu_valid_q / crosses the one-cycle operand gating: +4 cells
      G10   endpoint instret_q: closed (about 28 cells of commit logic leave the path)
    Endpoints without a reported path get the increase in closure rate observed on the endpoints of the same group
    (family and endpoint register name) that have a path; a group without any reported path gets no new gain except
    the name-based G10 rule (extrapolation).
Gains are estimates from the path analysis, not synthesis results. Exit code 0.
"""
import collections
import os
import re
import sys
import zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asic_lib as A
import categories as C
from margin30_coverage import GAIN, CELL

STEPS = ['up to G7', '+G12', '+G10', '+G11d', '+G11f']
THR = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0


def new_gain(e, p, fam, step):
    """Gain in ns of the options of STEPS[1..step] for endpoint e with worst path p (or None)."""
    g = 0.0
    if step >= 2 and re.search(r'instret_q', e):
        g += 1.0
    if p is None:
        return g
    cells = [c[0] for c in p['cells'] if re.search(r'/(O|Q|QB|CO|S|ZN)$', c[0])]
    text = ' '.join(c[0] for c in p['cells'])
    if step >= 1:
        if re.search(r'resolved_branch|flush_unissued', text) and re.search(r'i_scoreboard.*mem_q', e):
            g += 1.0
        else:
            # forwarding cells: combinational cells of issue_read_operands after the start flip-flop
            fwd = sum(1 for c in cells[1:] if 'i_issue_read_operands' in c and not re.search(r'_reg', c))
            if fwd >= 3 and re.search(r'fu_data_q|to_be_flushed', e):
                g += min(8, fwd) * CELL
            if 'alu_valid_q' in p['start']:
                g += 4 * CELL                                # G12c: valid fan-out gating of the operands
            elif 'fu_data_q' in p['start'] and re.search(r'ex_stage_i', text):
                g += 1 * CELL                                # G12c: the AND of the operand data
    n_pmp = sum(1 for c in cells if 'i_pmp_data_if' in c)
    # fetch side: the path starts at the ITLB or the I-cache address register; data side: anything else
    fetch = bool(re.search(r'i_itlb|icache_vaddr_q|i_cva6_icache', p['start']))
    if n_pmp:
        if step >= 3 and not fetch:
            g += max(n_pmp - 2, 0) * CELL
        if step >= 4 and fetch:
            g += max(n_pmp - 2, 0) * CELL
    elif step >= 3 and 'pmpaddr_q' in p['start'] and 'ptw' not in e and 'ptw' not in text:
        g += 14 * CELL
    return g


WB_FAMS = ('AES result loop (scoreboard result, operands, flush addr)', 'Scoreboard other (rd, cause)')


def old_gain_list(fam, p):
    """Family model, except for the write-back families when the path is known: S2/G2/G4 cut only paths that
    cross the FPU, the AES unit or the multiplier; a path from the ALU gets no gain from them."""
    if p is not None and fam in WB_FAMS:
        # S2, G2 and G4 register the output of the FPU, the AES unit and the multiplier: a path that crosses one of
        # them loses every cell after the unit output (the cells up to the unit end at the new register)
        cells = [c[0] for c in p['cells'] if re.search(r'/(O|Q|QB|CO|S|ZN)$', c[0])]
        last = max((i for i, c in enumerate(cells) if re.search(r'aes_gen_aes_i|fpu_gen|i_mult|mult_i', c)), default=-1)
        g = (len(cells) - 1 - last) * CELL if last >= 0 else 0.0
        return [(1.0, g, 'S2/G2/G4: cells after the unit output')]
    return GAIN.get(fam, [(1.0, 0.0, '')])


def closed_weight(s, fam, extra, p=None):
    return sum(share for share, gain, _ in old_gain_list(fam, p) if s + gain + extra >= THR)


def group(name, fam):
    """Extrapolation group: family + endpoint register name without indices."""
    k = re.sub(r'.*u_dont_touch_cva6/', '', name).split('_reg')[0]
    return fam, re.sub(r'\d+', '#', k)


def main():
    run = sys.argv[1] if len(sys.argv) > 1 else 'tp2'
    z = zipfile.ZipFile(os.path.join(A.BASE, A.RUNS[run]))
    ep = [e for e in A.parse_endpoints(z) if e[4] < THR]
    best = {}
    for rep in ('synth_timing_reg2reg.rpt', 'synth_timing_violate.rpt', 'synth_timing_in2reg.rpt'):
        for p in A.iter_paths(z, rep):
            if p['end'] not in best or p['slack'] < best[p['end']]['slack']:
                best[p['end']] = p
    grp = collections.defaultdict(lambda: {'n': 0, 'np': 0, 'cp': [0.0] * len(STEPS), 'cn': [0.0] * len(STEPS)})
    fam_of = {}
    for name, cell, arr, req, s in ep:
        inst = name.rsplit('/', 1)[0]
        fam = C.cat_of(name)
        p = best.get(inst)
        g = grp[group(name, fam)]
        fam_of[group(name, fam)] = fam
        g['n'] += 1
        if p is not None:
            g['np'] += 1
            for k in range(len(STEPS)):
                g['cp'][k] += closed_weight(s, fam, new_gain(name, p, fam, k), p)
        else:
            for k in range(len(STEPS)):
                g['cn'][k] += closed_weight(s, fam, new_gain(name, None, fam, k))
    # endpoints without a reported path: the closure-rate increase of the endpoints of the same group that have a path
    fam_rows = collections.defaultdict(lambda: {'n': 0, 'np': 0, 'est': [0.0] * len(STEPS)})
    for key, g in grp.items():
        nn = g['n'] - g['np']
        r = fam_rows[fam_of[key]]
        r['n'] += g['n']
        r['np'] += g['np']
        for k in range(len(STEPS)):
            est = g['cp'][k] + g['cn'][k]
            if g['np'] and nn and k:
                inc = (g['cp'][k] - g['cp'][0]) / g['np'] * nn          # extrapolated new closures
                done = g['cn'][k] - g['cn'][0]                          # already counted by name (G10)
                est = g['cp'][k] + g['cn'][0] + min(nn - g['cn'][0], max(inc, done))
            r['est'][k] += est
    tot = [0.0] * len(STEPS)
    out = []
    for fam, r in fam_rows.items():
        for k in range(len(STEPS)):
            tot[k] += r['est'][k]
        out.append((fam, r['n'], r['np'], r['est']))
    print(f'{run}: {len(ep)} endpoints (slack {ep[0][4]:.3f} .. {ep[-1][4]:.3f} ns at 1.282 ns), with a reported path: '
          f'{sum(r["np"] for r in fam_rows.values())}')
    print('%-58s %6s %6s ' % ('family', 'ep', 'path') + ' '.join('%10s' % s for s in STEPS))
    for fam, n, np_, est in sorted(out, key=lambda x: -x[1]):
        print('%-58s %6d %6d ' % (fam, n, np_) + ' '.join('%10.0f' % x for x in est))
    print('%-58s %6d %6s ' % ('TOTAL', len(ep), '') + ' '.join('%10.0f' % x for x in tot))
    print('%-58s %6s %6s ' % ('share', '', '') + ' '.join('%9.1f%%' % (100.0 * x / len(ep)) for x in tot))


if __name__ == '__main__':
    main()
