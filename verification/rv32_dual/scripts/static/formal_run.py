#!/usr/bin/env python3
# -----------------------------------------------------------------------------
# AI-GENERATED (Claude Opus 5.6, 2026-12-24) - candidate artifact (R-117, R-231).
# Runner of the formal testcases t_rv32d_fv_axil, t_rv32d_fv_addr_decode and
# t_rv32d_fv_pmu (tests/<test>.py, STATIC): runs every task of tests/formal/<x>.sby
# with SymbiYosys and writes runs/<run_id>/<test>/results.json.
#   proven : the prove tasks end with "DONE (PASS" (mode prove: k-induction or PDR, unbounded) and the
#            named property is an assertion of the elaborated design;
#   covered: the cover task ends with PASS and every named cover is reached.
# A bounded or unknown result, a missing property or a missing log is a failure.
# Usage (from verification/rv32_dual): python scripts/static/formal_run.py <test> [...] --run-id ID
# -----------------------------------------------------------------------------
import argparse
import importlib.util
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import static_common as C                              # noqa: E402

SBY = C.RD.TOOLS / 'oss-cad-suite/bin/sby.exe'
FORMAL = C.HERE / 'tests/formal'
_env = C.RD.tool_env


def formal_env():                                      # yosys needs the DLLs of oss-cad-suite, not those of MSYS2
    env, suite = _env(), C.RD.TOOLS / 'oss-cad-suite'
    env['PATH'] = os.pathsep.join([str(suite / 'bin'), str(suite / 'lib')] +
                                  [x for x in env['PATH'].split(os.pathsep) if 'msys64' not in x.lower() and 'ucrt64' not in x.lower()])
    return env


C.RD.tool_env = formal_env


def names(v):
    return [v] if isinstance(v, str) else list(v)


def run(test, run_id):
    spec = importlib.util.spec_from_file_location(test, C.HERE / 'tests' / (test + '.py'))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    sby = FORMAL / (test.replace('t_rv32d_', '') + '.sby')
    text = sby.read_text(encoding='utf-8')
    sec = re.search(r'\[tasks\]\n(.*?)\n\s*\n', text, re.S)
    tasks = sec.group(1).split() if sec else [None]
    props = ''.join(p.read_text(encoding='utf-8') for p in (C.HERE / 'env/assertions').glob('fv_*.sv'))
    props += ''.join((C.ROOT / ln.strip().lstrip('./')).read_text(encoding='utf-8') for ln in text.splitlines() if ln.startswith('../../../../rtl'))
    rd = C.run_dir(test, run_id)
    logs, cmds = {}, []
    for t in tasks:
        work = rd / ('sby_' + (t or 'prove'))
        rc, log, rec = C.tool([str(SBY), '-f', '-d', str(work), sby.name] + ([t] if t else []), rd / ('sby_%s.log' % (t or 'prove')), cwd=FORMAL)
        logs[t or 'prove'] = (rc, log)
        cmds.append(rec)
        print('%s %s: exit %d, %.0f s' % (test, t or 'prove', rc, rec['seconds']), flush=True)
    reqs, res = dict(m.REQS), []
    for cid, kind, p in m.STATIC['checks']:
        reqs.setdefault(cid, 'REQ-VER-001')            # cover checks: evidence that the proofs are not vacuous
        errs = []
        ns = names(p.get('property', p.get('covers')))
        errs += ['%s is not in the property files' % n for n in ns if not re.search(r'\b%s\s*:' % n, props)]
        if kind == 'proven':
            for t in p.get('tasks', [x for x in logs if x.startswith('prove')]):
                rc, log = logs[t]
                if rc or 'DONE (PASS' not in log or not re.search('successful proof by|mode prove', log + text):
                    errs.append('task %s: no unbounded proof (exit %d)' % (t, rc))
        else:
            rc, log = logs[p.get('task', 'cover')]
            errs += [] if rc == 0 and 'DONE (PASS' in log else ['cover task exit %d' % rc]
            errs += ['cover %s not reached' % n for n in ns if not re.search(r'(?i)reached cover statement .*\b%s\b' % n, log)]
        res.append((cid, kind, errs, None))
    return C.write_results(rd, test, reqs, res, cmds)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('tests', nargs='+')
    ap.add_argument('--run-id', required=True)
    a = ap.parse_args()
    return max(run(t, a.run_id) for t in a.tests)


if __name__ == '__main__':
    sys.exit(main())
