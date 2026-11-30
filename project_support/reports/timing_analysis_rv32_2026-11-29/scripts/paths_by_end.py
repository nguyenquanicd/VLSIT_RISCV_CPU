"""Print the worst reported paths whose endpoint matches a regex, with the named nets they cross (for RTL tracing).

Usage: python paths_by_end.py <run> <endpoint_regex> [n_paths] [startpoint_regex]
Prints: number of matching endpoints, start-point groups, and for the n worst paths the slack, start, end and the
named (non-generated) nets in order. Exit code 0.
"""
import collections
import os
import re
import sys
import zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asic_lib as A

run, rx = sys.argv[1], re.compile(sys.argv[2])
n = int(sys.argv[3]) if len(sys.argv) > 3 else 2
srx = re.compile(sys.argv[4]) if len(sys.argv) > 4 else None
z = zipfile.ZipFile(os.path.join(A.BASE, A.RUNS[run]))
best = {}
for rep in ('synth_timing_reg2reg.rpt', 'synth_timing_violate.rpt', 'synth_timing_in2reg.rpt'):
    for p in A.iter_paths(z, rep):
        if not rx.search(p['end']) or (srx and not srx.search(p['start'])):
            continue
        if p['end'] not in best or p['slack'] < best[p['end']]['slack']:
            best[p['end']] = p
ps = sorted(best.values(), key=lambda p: p['slack'])
print('endpoints', len(ps))
g = collections.Counter(re.sub(r'\d+', '#', p['start'].split('/')[-1])[:70] for p in ps)
print('start groups:', g.most_common(6))
gen = re.compile(r'/(U\d+|n\d+|N\d+|DP_OP\S*|C\d+)(/|$)')
for p in ps[:n]:
    print('=' * 8, p['slack'], len(p['cells']) // 3, 'cells')
    print('  S', p['start'][-140:])
    print('  E', p['end'][-140:])
    last = None
    for c in p['cells']:
        name = c[0]
        if gen.search('/' + name.split('/')[-1] + '/') or name.endswith(('/CK', '/Q', '/D', '/I', '/O', '/A1', '/B1')):
            continue
        short = re.sub(r'.*u_dont_touch_cva6/', 'cva6/', name)
        short = re.sub(r'.*u_vlsit_riscv_cluster_core/', '', short)[-120:]
        if short != last:
            print('     ', short)
            last = short
