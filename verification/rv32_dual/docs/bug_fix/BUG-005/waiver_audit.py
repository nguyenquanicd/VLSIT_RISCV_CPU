#!/usr/bin/env python3
# AI-GENERATED (Claude Opus 5.6). BUG-005: matches every waiver line with the warning it hides.
# Lints the TOP on the six configurations with the CK-LNT options but WITHOUT the waiver file, then lists per
# waiver: configurations with the warning, message, source text and any warning hidden outside the table's file.
# Usage (from verification/rv32_dual): python docs/bug_fix/BUG-005/waiver_audit.py   -> waiver_audit.json
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from fnmatch import fnmatch
from pathlib import Path

W = Path(__file__).resolve().parent
sys.path.insert(0, str(W.parents[2] / 'scripts/static'))
import static_common as C                              # noqa: E402
LOGS = Path(sys.argv[1]) if len(sys.argv) > 1 else W
MSG = re.compile(r'^%(?:Warning|Error)-(\w+): (.+?):(\d+):(\d+): (.*)$')


def lint(item):
    cfg, (h, p) = item
    argv = [str(C.RD.VERILATOR), '--lint-only', '-Wall', '-Wno-style', '-Wno-fatal', '--timescale', '1ns/1ps', '--timing'] + C.INCDIRS + \
        C.FILELIST_ARG + ['--top-module', C.TOP, '-GPARA_CPU_NUM=%d' % h, '-GPARA_TIMING_PROFILE=%d' % p]
    for _ in range(40):                     # the guard stops a run when host RAM is low: wait, then repeat the run
        t = time.monotonic()
        while C.RD.avail_ram() < C.RD.RAM_FLOOR + 3 * 2**29 and time.monotonic() - t < 900:
            time.sleep(5)
        rc, text, rec = C.tool(argv, LOGS / ('nowaiver_%s.log' % cfg))
        if 'V e r i l a t i o n   R e p o r t' in text and not rec['guard_tripped']:
            break
        print('%s not valid (%s), repeated' % (cfg, rec['guard_tripped']), flush=True)
        time.sleep(20)
    else:
        raise SystemExit('no valid lint run for %s' % cfg)
    out = [(m[1], m[2].replace('\\', '/'), int(m[3]), m[5]) for m in map(MSG.match, text.splitlines()) if m]
    print('%s exit %d, %d messages, %.0f s' % (cfg, rc, len(out), rec['seconds']), flush=True)
    return cfg, out


def main():
    with ThreadPoolExecutor(1) as pool:
        res = dict(pool.map(lint, C.CONFIGS.items()))
    vlt = re.findall(r'lint_off\s+-rule\s+(\S+)\s+-file\s+"([^"]+)"\s+-lines\s+(\d+)', C.RD.WAIVERS.read_text())
    md = [[x.strip() for x in ln.strip().strip('|').split('|')] for ln in (C.RD.WAIVERS.parent / 'rv32_upstream_waivers.md')
          .read_text(encoding='utf-8').splitlines() if re.match(r'\| \d+ ', ln)]
    assert len(vlt) == len(md)
    used, rows = set(), []
    for i, ((rule, pat, line), m) in enumerate(zip(vlt, md), 1):
        hits = {}
        for cfg, msgs in res.items():
            for k in msgs:
                if k[0] == rule and k[2] == int(line) and fnmatch(k[1], pat):
                    hits.setdefault((k[1], k[3]), set()).add(cfg)
                    used.add(k[:3])
        src = C.ROOT / 'rtl/common' / m[2]
        files = sorted({f for f, _ in hits})
        rows.append({'n': i, 'rule': rule, 'file': m[2], 'line': int(line), 'reason': m[4], 'table_match': (m[1], m[3]) == (rule, line),
                     'configs': sorted(set().union(*hits.values())) if hits else [], 'messages': sorted({t for _, t in hits}),
                     'other_files': [f for f in files if not f.endswith(m[2])],
                     'source': src.read_text(encoding='utf-8', errors='replace').splitlines()[int(line) - 1].strip() if src.exists() else None})
    rest = sorted({k[:3] for v in res.values() for k in v} - used)
    (W / 'waiver_audit.json').write_text(json.dumps({'waivers': rows, 'warnings_without_waiver': rest}, indent=1, ensure_ascii=False), encoding='utf-8', newline='\n')
    print('waivers %d, no warning now: %s' % (len(rows), [r['n'] for r in rows if not r['configs']]))
    print('not on all six configurations:', [(r['n'], len(r['configs'])) for r in rows if 0 < len(r['configs']) < 6])
    print('hide a warning in another file:', [(r['n'], r['other_files']) for r in rows if r['other_files']])
    print('source missing:', [r['n'] for r in rows if r['source'] is None], '| table mismatch:', [r['n'] for r in rows if not r['table_match']])
    print('warnings without waiver:', rest)


if __name__ == '__main__':
    main()
