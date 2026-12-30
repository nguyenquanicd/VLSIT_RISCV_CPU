#!/usr/bin/env python3
# AI-GENERATED (Claude Opus 5.6). BUG-035: runs one test with a wrong +DBG_SW_ENTRIES value; the verdict must be FAIL.
# Usage (from verification/rv32_dual, after "run_dut.py build"): python docs/bug_fix/BUG-035/declare_check.py <run-id prefix> <test> <value> [<value> ...]
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'scripts'))
import run_dut as R                                    # noqa: E402
popen, bad = R.subprocess.Popen, 0
for v in sys.argv[3:]:
    def P(cmd, *a, **k):
        return popen([('+DBG_SW_ENTRIES=' + v) if x.startswith('+DBG_SW_ENTRIES=') else x for x in cmd], *a, **k)
    R.subprocess.Popen, rid = P, '%s_n%s' % (sys.argv[1], v)
    R.run_test(sys.argv[2], 0, None, False, 3600, rid)
    d = R.HERE / 'runs' / rid / sys.argv[2]
    res = json.loads((d / 'results.json').read_text(encoding='utf-8'))
    fails = [(c['id'], c['errors']) for c in res['checks'] if c['status'] != 'pass']
    ok = res['verdict'] == 'FAIL' and [f[0] for f in fails] == ['SVA-ALL'] and 'a_dbg_mode' in str(fails)
    bad += not ok
    print('declared %s: %s %s' % (v, 'DETECTED' if ok else 'NOT AS EXPECTED', fails))
sys.exit(bad)
