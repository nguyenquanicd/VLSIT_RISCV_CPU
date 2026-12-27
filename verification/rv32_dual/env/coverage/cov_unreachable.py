#!/usr/bin/env python3
# -----------------------------------------------------------------------------
# AI-GENERATED (Claude Opus 5.6, 2026-12-24) - candidate artifact (R-117, R-231).
# Finds code-coverage points that no stimulus can hit in the built configuration.
# Verilator registers every point (__vlCoverInsert) before constant propagation,
# but emits the counter increment only for code that survives it. A registered
# point without any increment statement in the generated C++ is constant in this
# configuration (parameter off, tied input, constant signal).
# Self-check: a point with a non-zero count must have an increment; one violation
# makes the method invalid and the script fails.
# The result is a list of PROPOSED exclusions; it changes no count (R-205, R-257).
# Usage: python env/coverage/cov_unreachable.py <build/pX_cov/obj> <merged.dat> <out.json>
# -----------------------------------------------------------------------------
import json
import re
import sys
from pathlib import Path

INS = re.compile(r'__vlCoverInsert\((\w+)->__Vcoverage \+ (\d+), first, \w+, "((?:[^"\\]|\\.)*)", (\d+), (\d+), "((?:[^"\\]|\\.)*)", "((?:[^"\\]|\\.)*)", "((?:[^"\\]|\\.)*)"')
TOGI = re.compile(r'__vlCoverToggleInsert\((\d+), (\d+), (\w+), (\w+)->__Vcoverage \+ (\d+), first, \w+, "((?:[^"\\]|\\.)*)", (\d+), (\d+), "((?:[^"\\]|\\.)*)", "((?:[^"\\]|\\.)*)", "((?:[^"\\]|\\.)*)"')
INC = re.compile(r'\b(vlSelf|vlSelfRef|vlSymsp)(?:->|\.)__Vcoverage\[(\w+)\]')
TOG = re.compile(r'VL_COV_TOGGLE_CHG_\w+\((\d+), (\w+)(?:->|\.)__Vcoverage \+ (\d+)')


def rel(f):
    f = f.replace('\\\\', '/').replace('\\', '/')
    return f[f.index('/rtl/'):] if '/rtl/' in f else f


def main():
    obj, dat, out = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
    reg, alive, other = {}, set(), 0
    for p in obj.glob('*.cpp'):
        t = p.read_text(encoding='utf-8', errors='replace')
        cls = re.sub(r'(__\d+)?(__Slow)?$', '', p.stem)      # counters of one generated class form one array
        own = lambda ptr: 'syms' if ptr == 'vlSymsp' else cls
        for m in INS.finditer(t):
            ptr, i, f, l, c, h, page, o = m.groups()
            reg.setdefault((rel(f), int(l), int(c), page, o.replace('\\"', '"').replace('\\\\', '\\')), set()).add((own(ptr), int(i)))
        for m in TOGI.finditer(t):
            b, e, rng, ptr, i, f, l, c, h, page, o = m.groups()
            b, e, i = int(b), int(e), int(i)
            step = 1 if e >= b else -1
            for n, k in enumerate(range(b, e + step, step)):
                nm = o + ('[%d]' % k if rng in ('1', 'true') else '')
                for d, x in enumerate((':1->0', ':0->1')):
                    reg.setdefault((rel(f), int(l), int(c), page, nm + x), set()).add((own(ptr), i + 2 * n + d))
        for m in INC.finditer(t):
            if m.group(2).isdigit():
                alive.add((own(m.group(1)), int(m.group(2))))
            else:
                other += 1
        for m in TOG.finditer(t):
            alive.update((own(m.group(2)), int(m.group(3)) + j) for j in range(2 * int(m.group(1))))
    if other:
        sys.exit('%d increments with a computed index: method not applicable' % other)
    dead, bad, miss, unmatched, n = [], [], [], 0, 0
    for ln in open(dat, encoding='utf-8', errors='replace'):
        if ln[:3] != "C '":
            continue
        body, cnt = ln[3:].rsplit("' ", 1)
        k = dict(x.split('\x02', 1) for x in body.split('\x01') if '\x02' in x)
        f = rel(k['f'])
        if not f.startswith('/rtl/') or '/third_party/' in f:
            continue
        n += 1
        ids = reg.get((f, int(k['l']), int(k['n']), k['page'], k.get('o', '')))
        if ids is None:
            unmatched += 1
            miss.append(ln[:400]) if unmatched < 5 else None
            continue
        if not ids & alive:
            (bad if int(cnt) else dead).append([k['t'], f, int(k['l']), int(k['n']), k.get('o', ''), k['h'], k.get('S', '')])
    print('%d points in scope, %d registered keys, %d live counters; constant points %d; not matched %d; self-check violations %d'
          % (n, len(reg), len(alive), len(dead), unmatched, len(bad)))
    json.dump(dead, open(out, 'w', encoding='utf-8', newline='\n'))
    if bad or unmatched:
        print(bad[:3], miss[:4])
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
