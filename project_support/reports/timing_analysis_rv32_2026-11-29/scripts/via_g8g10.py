"""Endpoints whose worst reported path crosses the probe handshake (G8) or ends in a CSR counter (G10).

Usage: python via_g8g10.py [run]      Prints endpoint groups, worst slack and cell count per group. Exit code 0.
"""
import collections
import os
import re
import sys
import zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asic_lib as A

run = sys.argv[1] if len(sys.argv) > 1 else 'tp2'
z = zipfile.ZipFile(os.path.join(A.BASE, A.RUNS[run]))
best = {}
for rep in ('synth_timing_reg2reg.rpt', 'synth_timing_violate.rpt', 'synth_timing_in2reg.rpt'):
    for p in A.iter_paths(z, rep):
        e = p['end']
        if e not in best or p['slack'] < best[e]['slack']:
            best[e] = p
groups = {'G8 probe handshake': re.compile(r'probe_line_busy|probe_req_ready|probe_pipeline_busy'),
          'G10 counters (end)': None}
for name, rx in groups.items():
    g = collections.defaultdict(list)
    for e, p in best.items():
        t = ' '.join(c[0] for c in p['cells'])
        hit = rx.search(t) if rx else re.search(r'(instret|cycle|minstret|mcycle)\w*_q_reg|perf_counters.*counter', e)
        if hit:
            k = re.sub(r'\d+', '#', e.split('u_dont_touch_cva6/')[-1].split('u_vlsit_riscv_cluster_core/')[-1])[-75:]
            g[k].append((p['slack'], len(p['cells']) // 3))
    print('##', name, sum(len(v) for v in g.values()), 'endpoints with a reported path')
    for k, v in sorted(g.items(), key=lambda kv: min(x[0] for x in kv[1])):
        print('   %3d  worst %.3f  max cells %d  %s' % (len(v), min(x[0] for x in v), max(x[1] for x in v), k))
