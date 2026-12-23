# -----------------------------------------------------------------------------
# AI-GENERATED (Claude Opus 5.5, 2026-12-23) - candidate artifact (R-117, R-231).
# Shared part of the static test runners (lint_matrix.py, elab_port_audit.py):
# tool paths, the RTL build inputs (used only as tool input, R-103), run folders
# and results.json in the format of scripts/evaluate_run.py.
# -----------------------------------------------------------------------------
import datetime
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parents[2]            # verification/rv32_dual
ROOT = HERE.parents[1]                                # repository root
os.environ['VLSIT_RISCV_ROOT'] = ROOT.as_posix()       # filelists name paths as ${VLSIT_RISCV_ROOT}/...
sys.path.insert(0, str(HERE / 'env/scoreboards'))
sys.path.insert(0, str(HERE / 'scripts'))
import run_dut as RD                                   # noqa: E402  tool paths, resource guard

TOP = 'm_vlsit_riscv_cluster_axi_top'
FILELIST_ARG = ['-f', '${VLSIT_RISCV_ROOT}/rtl/rv32_profile/filelist_rv32.f']
INCDIRS = ['+incdir+' + p.as_posix() for p in RD.RTL_INCDIRS]
CONFIGS = {'CFG-RV32-2-P0': (2, 0), 'CFG-RV32-2-P1': (2, 1), 'CFG-RV32-2-P2': (2, 2),
           'CFG-RV32-4-P0': (4, 0), 'CFG-RV32-4-P1': (4, 1), 'CFG-RV32-4-P2': (4, 2)}


def run_dir(test, run_id=None):
    RD.admit(HERE)
    rid = run_id or datetime.datetime.now().strftime('%Y%m%d_%H%M%S') + '_static'
    d = HERE / 'runs' / rid / test
    d.mkdir(parents=True, exist_ok=False)
    return d


def tool(argv, log, cwd=None):
    """Run one tool command under the resource guard; returns (exit, log text, record)."""
    env = RD.tool_env()
    t0 = time.monotonic()
    with RD.Guard(HERE) as g, open(log, 'w') as f:
        p = subprocess.Popen(argv, cwd=cwd or HERE, env=env, stdout=f, stderr=subprocess.STDOUT)
        while p.poll() is None:
            if g.tripped:
                p.kill()
            time.sleep(0.2)
        rec = {'argv': argv, 'cwd': str(cwd or HERE), 'exit': p.returncode, 'seconds': round(time.monotonic() - t0, 1),
               'peak_working_set_bytes': RD.peak_ws(p), 'log': Path(log).name}
        rec.update(g.record())
    return p.returncode, Path(log).read_text(errors='replace'), rec


def write_results(rd, test, reqs, results, commands, extra=None):
    """results: [(check id, kind, errors list or None for not_run, note)]; same verdict rule as evaluate_run.py."""
    res = []
    for cid, kind, errs, note in results:
        st = 'not_run' if errs is None else ('pass' if not errs else 'fail')
        res.append({'id': cid, 'req': reqs[cid], 'kind': kind, 'status': st, 'errors': errs if errs else ([note] if note and errs is None else [])})
    ids = {r['id'] for r in res}
    verdict = 'PASS' if res and all(r['status'] == 'pass' for r in res) and len(ids) >= 5 else 'FAIL'
    out = {'test': test, 'seed': 1, 'verdict': verdict, 'distinct_checks': len(ids), 'checks': res}
    if extra:
        out['details'] = extra
    (rd / 'results.json').write_text(json.dumps(out, indent=1), encoding='utf-8', newline='\n')
    (rd / 'command.json').write_text(json.dumps({'test': test, 'tools': RD.versions(RD.tool_env()), 'commands': commands},
                                                indent=1), encoding='utf-8', newline='\n')
    for r in res:
        print('%-10s %-8s %s %s' % (r['id'], r['status'], r['req'], ('; '.join(r['errors'])[:220]) if r['errors'] else ''))
    print('VERDICT: %s (%d distinct checks) -> %s' % (verdict, len(ids), rd.relative_to(HERE).as_posix()))
    return 0 if verdict == 'PASS' else 1
