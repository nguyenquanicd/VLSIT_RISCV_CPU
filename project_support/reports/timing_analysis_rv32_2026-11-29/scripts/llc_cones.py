"""Classify LLC-family violating paths by where they start and which named nets they cross.
Usage: python -I llc_cones.py <scripts_dir> <run> [n_examples]"""
import sys, os, zipfile, re, collections
sys.path.insert(0, sys.argv[1])
import asic_lib as A
import categories as C
run = sys.argv[2]
nex = int(sys.argv[3]) if len(sys.argv) > 3 else 3
z = zipfile.ZipFile(os.path.join(A.BASE, A.RUNS[run]))
best = {}
for rep in ('synth_timing_reg2reg.rpt', 'synth_timing_violate.rpt', 'synth_timing_in2reg.rpt'):
    for p in A.iter_paths(z, rep):
        if p['slack'] >= -0.385 or C.cat_of(p['end']) != 'LLC':
            continue
        if p['end'] not in best or p['slack'] < best[p['end']]['slack']:
            best[p['end']] = p


def named(p):
    return [c[0] for c in p['cells'] if not re.search(r'/U\d+/[A-Z0-9]+$|/n\d+$|/N\d+$', c[0])]


cnt = collections.Counter()
ex = collections.defaultdict(list)
for p in best.values():
    t = p['start'] + ' ' + ' '.join(c[0] for c in p['cells'])
    if 'hpdcache' in t or 'cpu_tile' in t:
        k = 'crosses tile/HPDcache'
    elif re.search(r'axi_xbar|xbar|router|axi_mux|axi_demux', t) and 'llc' in p['start'].lower():
        k = 'LLC -> xbar/router -> LLC'
    elif 'llc' not in p['start'].lower():
        k = 'starts outside LLC'
    else:
        k = 'inside LLC'
    cnt[k] += 1
    ex[k].append(p)
print(run, 'LLC endpoints with a path:', len(best), dict(cnt))
for k, ps in ex.items():
    ps.sort(key=lambda p: p['slack'])
    for p in ps[:nex]:
        nm = [re.sub(r'.*u_vlsit_riscv_cluster_core/', '', x) for x in named(p)]
        nm = [x[-90:] for x in nm if not x.endswith(('/CK', '/Q', '/D'))]
        print('---', k, p['slack'], 'cells', len(p['cells']) // 3)
        print('   S', p['start'][-110:])
        print('   E', p['end'][-110:])
        for x in nm:
            print('     ', x)
