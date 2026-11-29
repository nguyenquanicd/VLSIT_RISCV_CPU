"""Group the 10,000 worst endpoints of each run by register name (indices stripped), print the top groups
overall and for selected blocks, and dump JSON for the report."""
import zipfile, os, sys, re, json, collections
sys.path.insert(0, '.')
import asic_lib as A


def short(name):
    n = re.sub(r'gen_tile_\d__', '', name)
    n = n.replace('u_vlsit_riscv_cluster_core_', '').replace('u_vlsit_riscv_cpu_tile_array_', '')
    n = re.sub(r'_u_dont_touch_cva\d*', '', n)
    n = n.replace('gen_active_tile_u_vlsit_riscv_cpu_tile', 'tile')
    n = re.sub(r'\[\d+\]', '', n)
    n = re.sub(r'_\d+_(?=_|$)', '_#', n)
    n = re.sub(r'(?<=_)\d+(?=_|/|$)', '#', n)
    n = re.sub(r'(_#)+', '_#', n)
    n = re.sub(r'/(D|Q|CK|RB|E)$', '', n)
    return n[-100:]


out = {}
sel = sys.argv[1:] or ['tp0', 'tp1', 'tp2']
for run in sel:
    z = zipfile.ZipFile(os.path.join(A.BASE, A.RUNS[run]))
    ep = A.parse_endpoints(z)
    g = collections.defaultdict(lambda: {'n': 0, 'worst': 9.0, 'blk': ''})
    for name, cell, arr, req, sl in ep:
        k = short(name)
        d = g[k]
        d['n'] += 1
        d['worst'] = min(d['worst'], sl)
        d['blk'] = A.classify(name)[1]
    rows = sorted(g.items(), key=lambda kv: -kv[1]['n'])
    out[run] = [(k, v['n'], round(v['worst'], 3), v['blk']) for k, v in rows[:80]]
    print('=' * 30, run, 'groups', len(rows))
    for k, v in rows[:30]:
        print('%5d %7.3f  [%-26s] %s' % (v['n'], v['worst'], v['blk'], k))
    for blk in ('CVA6 MMU/TLB', 'CCU sharer directory', 'CVA6 scoreboard', 'CVA6 LSU / store buffer'):
        print('  --', blk)
        for k, v in [r for r in rows if r[1]['blk'] == blk][:8]:
            print('   %5d %7.3f  %s' % (v['n'], v['worst'], k))
json.dump(out, open('../data/ep_groups_%s.json' % '_'.join(sel), 'w'), indent=1)
