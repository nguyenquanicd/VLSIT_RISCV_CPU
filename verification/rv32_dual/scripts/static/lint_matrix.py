#!/usr/bin/env python3
# -----------------------------------------------------------------------------
# AI-GENERATED (Claude Opus 5.5, 2026-12-23) - candidate artifact (R-117, R-231).
# Runner of t_rv32d_elab_lint_matrix (tests/t_rv32d_elab_lint_matrix.py, STATIC):
# Verilator --lint-only -Wall -Wno-style (owner decision 2026-12-23, BUG-004) of the TOP with the approved waiver file for the six
# configurations (2/4 harts x profile 0/1/2), then chk_lint (CK-LNT-01..04) and the
# waiver review check (CK-LNT-05). --timescale equals the build command (scripts/run_dut.py), so the lint sees the simulated design. Strict: no rule is demoted (BUG-002 stays an
# error here). The TOP address-region parameters keep their REF-001 defaults.
# Usage (from verification/rv32_dual): python scripts/static/lint_matrix.py [--run-id ID] [--diag-bug002]
# --diag-bug002: diagnostic only, never evidence for CK-LNT: demotes USEBEFOREDECL (BUG-002) so the rest of
# the elaboration-dependent lint is visible; written to <test>_diag_bug002 with verdict DIAGNOSTIC.
# -----------------------------------------------------------------------------
import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import static_common as C                              # noqa: E402
import chk_static as S                                 # noqa: E402

TEST = 't_rv32d_elab_lint_matrix'
REQS = {'CK-LNT-01': 'REQ-XL-014', 'CK-LNT-02': 'REQ-XL-014', 'CK-LNT-03': 'REQ-XL-014',
        'CK-LNT-04': 'REQ-XL-014', 'CK-LNT-05': 'REQ-XL-014'}
CHECK_CFGS = [('CK-LNT-01', ['CFG-RV32-2-P0']), ('CK-LNT-02', ['CFG-RV32-2-P1']), ('CK-LNT-03', ['CFG-RV32-2-P2']),
              ('CK-LNT-04', ['CFG-RV32-4-P0', 'CFG-RV32-4-P1', 'CFG-RV32-4-P2'])]
WAIVER_MD = C.ROOT / 'rtl/rv32_profile/lint/rv32_upstream_waivers.md'
REVIEW = C.HERE / 'docs/02_env/waiver_review.json'     # written only by the reviewing engineer


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run-id')
    ap.add_argument('--diag-bug002', action='store_true')
    a = ap.parse_args()
    rd = C.run_dir(TEST + ('_diag_bug002' if a.diag_bug002 else ''), a.run_id)
    demote = ['-Wwarn-USEBEFOREDECL'] if a.diag_bug002 else []
    commands, per_cfg = [], {}
    def lint(item):
        cfg, (harts, prof) = item
        argv = [str(C.RD.VERILATOR), '--lint-only', '-Wall', '-Wno-style', '--timescale', '1ns/1ps'] + demote + ['--timing', str(C.RD.WAIVERS)] + C.INCDIRS + C.FILELIST_ARG + \
               ['--top-module', C.TOP, '-GPARA_CPU_NUM=%d' % harts, '-GPARA_TIMING_PROFILE=%d' % prof]
        return cfg, C.tool(argv, rd / ('lint_%s.log' % cfg))

    with ThreadPoolExecutor(2) as pool:                # independent read-only lint jobs, about 0.7 GB each
        done = list(pool.map(lint, C.CONFIGS.items()))
    for cfg, (rc, log, rec) in done:
        e, w, rules = S.lint_summary(log)
        rec.update({'config': cfg, 'errors': e, 'warnings': w, 'rules': rules})
        commands.append(rec)
        per_cfg[cfg] = (rc, log)
        print('%s exit %d: %d error(s), %d warning(s) (%.0f s)' % (cfg, rc, e, w, rec['seconds']), flush=True)
    results = []
    for cid, cfgs in CHECK_CFGS:
        errs = []
        for cfg in cfgs:
            errs += ['%s: %s' % (cfg, x) for x in S.lint_clean(*per_cfg[cfg])]
        results.append((cid, 'lint_clean', errs, None))
    review = json.loads(REVIEW.read_text(encoding='utf-8')) if REVIEW.exists() else None
    results.append(('CK-LNT-05', 'waivers_reviewed',
                    S.waivers_reviewed(C.RD.WAIVERS.read_text(), WAIVER_MD.read_text(encoding='utf-8'), review), None))
    if a.diag_bug002:
        (rd / 'results.json').write_text(json.dumps({'test': TEST, 'verdict': 'DIAGNOSTIC', 'note': 'USEBEFOREDECL demoted (BUG-002); '
            'not evidence for CK-LNT', 'details': {c['config']: {k: c[k] for k in ('exit', 'errors', 'warnings', 'rules', 'seconds')}
                                                    for c in commands}}, indent=1), encoding='utf-8', newline='\n')
        print('DIAGNOSTIC written to %s' % rd.relative_to(C.HERE).as_posix())
        return 0
    return C.write_results(rd, TEST, REQS, results, commands,
                           {c['config']: {'exit': c['exit'], 'errors': c['errors'], 'warnings': c['warnings'],
                                          'rules': c['rules']} for c in commands})


if __name__ == '__main__':
    sys.exit(main())
