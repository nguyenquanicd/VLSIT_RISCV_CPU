"""Classify fabric-family paths (endpoint in coh_fabric/coh_tile_array, not in the directory) by whether they pass
through the directory, the victim-line compare, or start in the HPDcache. Prints short cell lists for non-directory ones.
Usage: python -I fabric_cones.py <scripts_dir> <run>"""
import sys, os, zipfile, re, collections
sys.path.insert(0, sys.argv[1])
import asic_lib as A
import categories as C
run = sys.argv[2]
z = zipfile.ZipFile(os.path.join(A.BASE, A.RUNS[run]))
best = {}
for rep in ('synth_timing_reg2reg.rpt', 'synth_timing_violate.rpt', 'synth_timing_in2reg.rpt'):
    for p in A.iter_paths(z, rep):
        if p['slack'] >= -0.385:
            continue
        if C.cat_of(p['end']) != 'CCU fabric (txn table, arb)':
            continue
        if p['end'] not in best or p['slack'] < best[p['end']]['slack']:
            best[p['end']] = p
cnt = collections.Counter()
ex = {}
for p in best.values():
    t = p['start'] + ' ' + ' '.join(c[0] for c in p['cells'])
    if 'sharer_directory' in t:
        k = 'through directory'
    elif 'victim_line' in t:
        k = 'victim_line'
    elif 'hpdcache' in t:
        k = 'from HPDcache/tile'
    elif 'txn_table' in p['start']:
        k = 'from txn_table'
    else:
        k = 'fabric other'
    cnt[k] += 1
    ex.setdefault(k, []).append(p)
print(run, 'fabric endpoints below -0.385 with a path:', len(best), dict(cnt))
for k, ps in ex.items():
    ps.sort(key=lambda p: p['slack'])
    for p in ps[:2]:
        nets = [c[0].split('/')[-1] for c in p['cells'] if not re.search(r'/U\d+/|/n\d+$|/N\d+$', '/' + c[0])]
        print('---', k, p['slack'], p['start'].split('/')[-1], '->', p['end'].split('/')[-1], 'cells', len(p['cells']))
        print('    named:', ' | '.join(nets[:40]))
