#!/usr/bin/env python3
# -----------------------------------------------------------------------------
# AI-GENERATED (Claude Opus 5.6, 2026-12-24) - candidate artifact (R-117, R-231).
# Code coverage summary of a merged Verilator database (verilator_coverage --write).
# Metrics: line (Verilator "line" and "branch" points), expr, toggle, each
# reported separately and never averaged (R-206). Two raw counts per metric:
#   source  : one point per file/line/column/comment, covered when any instance covers it
#   instance: one point per elaborated instance
# No point is excluded here: exclusions are proposed in coverage/coverage_report.md
# and need a human approval (R-205, R-257).
# Usage: python env/coverage/code_cov.py <merged.dat> [--json out] [--uncovered out.txt]
# -----------------------------------------------------------------------------
import argparse
import collections
import json
import re
import sys

GROUPS = [('vlsit', re.compile(r'/rtl/(common/vlsit|non_coherence_cluster|rv32_profile/(coherence|cpu))/')),
          ('hpdcache (modified)', re.compile(r'/hpdcache')), ('axi_llc (modified)', re.compile(r'/axi_llc')),
          ('cvfpu (modified)', re.compile(r'/cvfpu/')), ('cva6 (modified)', re.compile(r'.'))]


def points(path):
    for ln in open(path, encoding='utf-8', errors='replace'):
        if ln[:3] != "C '":
            continue
        body, cnt = ln[3:].rsplit("' ", 1)
        k = dict(x.split('\x02', 1) for x in body.split('\x01') if '\x02' in x)
        f = k['f'].replace('\\', '/')
        yield f[f.index('/rtl/'):] if '/rtl/' in f else f, k, int(cnt)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('dat')
    ap.add_argument('--json')
    ap.add_argument('--uncovered')
    a = ap.parse_args()
    src, inst, info = {}, collections.Counter(), {}
    for f, k, n in points(a.dat):
        if '/third_party/' in f or not f.startswith('/rtl/'):
            continue
        t = k['t']
        m = 'line' if t in ('line', 'branch') else t
        key = (m, f, int(k['l']), int(k['n']), k.get('o', ''))
        src[key] = max(src.get(key, 0), n)
        g = next(g for g, r in GROUPS if r.search(f))
        inst[(m, g, n > 0)] += 1
        info[key] = (g, k.get('S', ''))
    tab, files = collections.defaultdict(lambda: [0, 0]), collections.defaultdict(lambda: [0, 0])
    for key, n in src.items():
        for g in (info[key][0], 'TOTAL'):
            tab[(key[0], g)][0] += n > 0
            tab[(key[0], g)][1] += 1
        files[(key[0], key[1])][0] += n > 0
        files[(key[0], key[1])][1] += 1
    out = {'metrics': {}, 'files': {'%s %s' % k: v for k, v in sorted(files.items())}}
    for m in ('line', 'expr', 'toggle'):
        for g in [x[0] for x in GROUPS] + ['TOTAL']:
            h, t = tab[(m, g)]
            ih = sum(v for (mm, gg, c), v in inst.items() if mm == m and c and g in (gg, 'TOTAL'))
            it = sum(v for (mm, gg, c), v in inst.items() if mm == m and g in (gg, 'TOTAL'))
            if t:
                out['metrics']['%s | %s' % (m, g)] = {'source': [h, t], 'instance': [ih, it]}
                print('%-7s %-22s source %6d/%6d %6.2f %% | instance %7d/%7d %6.2f %%' % (m, g, h, t, 100 * h / t, ih, it, 100 * ih / it))
    if a.json:
        json.dump(out, open(a.json, 'w', encoding='utf-8', newline='\n'), indent=1)
    if a.uncovered:
        with open(a.uncovered, 'w', encoding='utf-8', newline='\n') as w:
            for key in sorted(k for k, n in src.items() if not n):
                w.write('%s\t%s:%d:%d\t%s\t%s\n' % (key[0], key[1], key[2], key[3], key[4], info[key][1]))
    return 0


if __name__ == '__main__':
    sys.exit(main())
