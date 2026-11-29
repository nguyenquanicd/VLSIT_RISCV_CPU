import json, os
d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'asic_dist.json')))
for run in ('tp0', 'tp1', 'tp2'):
    r = d[run]
    print('=' * 20, run, 'worst10000 slack range', r['ep_slack_range'], 'celltypes', r['ep_celltype'], 'tiles', r['ep_tile'])
    tot = sum(c for c, w in r['ep_block'].values())
    for b, (c, w) in list(r['ep_block'].items())[:16]:
        print('  %-36s %5d  %5.1f%%  worst %6.3f' % (b, c, 100.0 * c / tot, w))
    for k in ('reg2reg', 'in2reg', 'reg2out', 'in2out', 'violate'):
        g = r[k]
        print('  [%s] n=%s worst=%s median=%s lv_med=%s lv_max=%s bufinv=%s' % (k, g['n'], g['worst'], g['median'], g['levels_med'], g['levels_max'], g['bufinv_share']))
        for p, c in g['top_pairs'][:6]:
            print('       %4d  %s' % (c, p))
