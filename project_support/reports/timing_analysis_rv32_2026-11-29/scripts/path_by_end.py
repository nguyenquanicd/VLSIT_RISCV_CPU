"""path_by_end.py RUN REPORT_SUFFIX SUBSTR [SUBSTR...]
Print the worst path (first in file) whose endpoint contains each SUBSTR, with the module instance that every
cell belongs to, so the logic cone can be read at block level."""
import zipfile, os, sys, re
sys.path.insert(0, '.')
import asic_lib as A

run, suffix = sys.argv[1], sys.argv[2]
wants = sys.argv[3:]
z = zipfile.ZipFile(os.path.join(A.BASE, A.RUNS[run]))
done = {}


def inst(pin):
    p = pin.rsplit('/', 1)[0]
    p = re.sub(r'^.*?gen_active_tile_u_vlsit_riscv_cpu_tile_u_dont_touch_cva6[/_]?', 'cva6/', p)
    p = re.sub(r'^.*?u_vlsit_riscv_coh_fabric[/_]?', 'coh_fabric/', p)
    p = re.sub(r'/U\d+$', '', p)
    p = re.sub(r'\[\d+\]', '', p)
    return p[-70:]


for p in A.iter_paths(z, suffix):
    for w in wants:
        if w in p['end'] and w not in done:
            done[w] = p
    if len(done) == len(wants):
        break
for w, p in done.items():
    n, nb, cd = A.path_stats(p)
    print('=' * 110)
    print('END~%s  slack %.3f  levels %d  cell-delay %.2f  group %s' % (w, p['slack'], n, cd, p['group']))
    print('  start:', p['start'][-140:])
    print('  end  :', p['end'][-140:])
    # collapse consecutive cells of the same instance
    cur, tot, cnt = None, 0.0, 0
    rows = []
    for pin, cell, inc in p['cells']:
        if not pin.rsplit('/', 1)[-1] in ('O', 'Q', 'QB', 'S', 'CO', 'Z'):
            continue
        i = inst(pin)
        if i != cur:
            if cur is not None:
                rows.append((cur, cnt, tot))
            cur, tot, cnt = i, 0.0, 0
        tot += inc
        cnt += 1
    rows.append((cur, cnt, tot))
    for i, c, t in rows:
        print('    %2d cells  %5.3f ns  %s' % (c, t, i))
