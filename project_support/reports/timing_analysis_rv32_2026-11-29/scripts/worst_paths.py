"""Print the worst full path of each (start block -> end block) pair from the 'violate' report of a run,
plus the per-stage delay breakdown, so the logic cone behind each group can be named."""
import zipfile, os, sys, re, collections
sys.path.insert(0, '.')
import asic_lib as A

run = sys.argv[1]
want = sys.argv[2:]  # optional substrings of "start -> end" to print
z = zipfile.ZipFile(os.path.join(A.BASE, A.RUNS[run]))
seen = {}
for p in A.iter_paths(z, 'synth_timing_violate.rpt'):
    s = A.classify(p['start'])[1]
    e = A.classify(p['end'])[1]
    if p['start'].startswith('i_') and '/' not in p['start']:
        s = 'PORT ' + p['start'].split('[')[0]
    k = '%s -> %s' % (s, e)
    if k in seen:
        continue
    seen[k] = p
for k, p in sorted(seen.items(), key=lambda kv: kv[1]['slack']):
    if want and not any(w in k for w in want):
        continue
    n, nb, cd = A.path_stats(p)
    print('=' * 100)
    print('%s   slack %.3f  levels %d  cell-delay %.2f  bufinv %d' % (k, p['slack'], n, cd, nb))
    print('  start:', p['start'])
    print('  end  :', p['end'])
    # compress the cell list: show cells with incr >= 0.04
    big = [c for c in p['cells'] if c[2] >= 0.04]
    for pin, cell, inc in big[:14]:
        print('    %5.3f  %-14s %s' % (inc, cell, pin[-110:]))
