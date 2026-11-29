"""Clock-gating latch endpoints (cell GCK*): group by gated register and show how many stay below -0.385."""
import zipfile, os, sys, re, collections
sys.path.insert(0, '.')
import asic_lib as A

for run in ('tp0', 'tp1', 'tp2'):
    z = zipfile.ZipFile(os.path.join(A.BASE, A.RUNS[run]))
    ep = A.parse_endpoints(z)
    g = collections.defaultdict(lambda: [0, 0, 9.0])
    tot = [0, 0]
    for name, cell, arr, req, sl in ep:
        if not cell.startswith('GCK'):
            continue
        m = re.search(r'clk_gate_(.*?)/latch', name)
        k = m.group(1) if m else name[-60:]
        k = re.sub(r'\d+', '#', k)[:90]
        row = g[k]
        row[0] += 1
        row[1] += 1 if sl < -0.385 else 0
        row[2] = min(row[2], sl)
        tot[0] += 1
        tot[1] += 1 if sl < -0.385 else 0
    print('=' * 20, run, 'ICG endpoints in worst 10000:', tot[0], ' below -0.385:', tot[1])
    for k, (n, nb, w) in sorted(g.items(), key=lambda kv: -kv[1][0])[:14]:
        print('  %4d  <-0.385: %4d  worst %.3f  %s' % (n, nb, w, k))
