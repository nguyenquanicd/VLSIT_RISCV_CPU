"""Endpoints whose worst reported path crosses a PMP check (G11): which PMP instance, which family, slack and the
cells spent inside the PMP instance. Usage: python via_g11.py [run]. Exit code 0."""
import collections
import os
import re
import sys
import zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asic_lib as A
import categories as C

run = sys.argv[1] if len(sys.argv) > 1 else 'tp2'
z = zipfile.ZipFile(os.path.join(A.BASE, A.RUNS[run]))
best = {}
for rep in ('synth_timing_reg2reg.rpt', 'synth_timing_violate.rpt', 'synth_timing_in2reg.rpt'):
    for p in A.iter_paths(z, rep):
        e = p['end']
        if e not in best or p['slack'] < best[e]['slack']:
            best[e] = p
inst = collections.defaultdict(list)
for e, p in best.items():
    cells = [c[0] for c in p['cells'] if c[1] != 'net']
    outs = [c for c in cells if re.search(r'/(O|Q|QB|CO|S|ZN)$', c)]
    tags = set()
    k = {}
    for c in outs:
        m = re.search(r'(i_pmp_data_if|i_pmp_if|pmp_ptw|i_pmp_\w+|pmp_data_if|pmp_if)', c)
        if m:
            tags.add(m.group(1))
            k[m.group(1)] = k.get(m.group(1), 0) + 1
    start_pmp = 'pmpaddr_q' in p['start']
    if tags or start_pmp:
        key = ','.join(sorted(tags)) or 'start pmpaddr only'
        inst[key].append((C.cat_of(e), p['slack'], len(outs), max(k.values()) if k else 0, start_pmp))
for key, v in sorted(inst.items(), key=lambda kv: -len(kv[1])):
    fam = collections.Counter(x[0] for x in v)
    print('## %s: %d endpoints, worst %.3f, cells in PMP max %d, start at pmpaddr %d' %
          (key, len(v), min(x[1] for x in v), max(x[3] for x in v), sum(x[4] for x in v)))
    for f, n in fam.most_common(6):
        sub = [x for x in v if x[0] == f]
        print('     %-55s %4d  worst %.3f  mean PMP cells %.1f' % (f[:55], n, min(x[1] for x in sub),
                                                                sum(x[3] for x in sub) / len(sub)))
