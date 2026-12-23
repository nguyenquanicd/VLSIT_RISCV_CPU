#!/usr/bin/env python3
# -----------------------------------------------------------------------------
# AI-GENERATED (Claude Opus 5.5, 2026-12-23) - candidate artifact (R-117, R-231).
# Qualification of env/scoreboards/chk_static.py (R-241): every checker is run on a
# known-good input (must pass) and on injected faults (each must be reported).
# Inputs are synthetic or the specification references; no tool and no RTL.
# Usage (from verification/rv32_dual): python scripts/static/selftest_static.py [log]
# Exit 0 only if every case behaves as expected.
# -----------------------------------------------------------------------------
import copy
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[2]
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE / 'env/scoreboards'))
import chk_static as S                                 # noqa: E402

CASES = []


def case(name, errs, expect_fail):
    ok = bool(errs) == expect_fail
    CASES.append((name, 'expect ' + ('fail' if expect_fail else 'pass'), 'OK' if ok else 'WRONG', errs[:2]))


def main():
    spec = json.loads((HERE / 'tb/generated/dut_ports.json').read_text(encoding='utf-8'))['ports']
    params = {'PARA_CPU_NUM': 2, 'PARA_AXI_MEM_DATA_W': 64}
    # spec_width known answers
    kat = [('', 1), ('[63:0]', 64), ('[PARA_CPU_NUM-1:0]', 2), ('[PARA_AXI_MEM_DATA_W/8-1:0]', 8), ('[0:7]', 8)]
    case('spec_width known answers', [t for t, w in kat if S.spec_width(t, params) != w], False)
    good = [(p['name'], p['dir'], S.spec_width(p['width'], params)) for p in spec]
    # ports_from_tree on a minimal synthetic tree
    tree = {'typeTablep': [{'type': 'BASICDTYPE', 'addr': '(A)'}, {'type': 'BASICDTYPE', 'addr': '(B)', 'range': '6:0'}],
            'miscsp': [], 'modulesp': [{'origName': 'top', 'stmtsp': [
                {'type': 'VAR', 'name': 'clk', 'isPrimaryIO': True, 'direction': 'INPUT', 'dtypep': '(A)'},
                {'type': 'VAR', 'name': 'id', 'isPrimaryIO': True, 'direction': 'OUTPUT', 'dtypep': '(B)'},
                {'type': 'VAR', 'name': 'internal', 'direction': 'NONE', 'dtypep': '(A)'}]}]}
    got = S.ports_from_tree(tree, 'top')
    case('ports_from_tree known answer', [] if got == [('clk', 'input', 1), ('id', 'output', 7)] else [str(got)], False)
    # CK-ELB-01
    case('port_table_equal good', S.port_table_equal(good, spec, params), False)
    for label, mut in (('width', lambda g: g.__setitem__(3, (g[3][0], g[3][1], 3))),
                       ('direction', lambda g: g.__setitem__(0, (g[0][0], 'output', g[0][2]))),
                       ('missing', lambda g: g.pop(10)),
                       ('extra', lambda g: g.append(('o_cvxif_req', 'output', 1))),
                       ('renamed', lambda g: g.__setitem__(5, (g[5][0] + 'x', g[5][1], g[5][2])))):
        g = copy.deepcopy(good)
        mut(g)
        case('port_table_equal fault: %s' % label, S.port_table_equal(g, spec, params), True)
    # CK-ELB-02/03/06
    cpu = [p['name'] for p in spec if 'PARA_CPU_NUM' in p['width']]
    groups = {2: cpu, 7: ['o_axi_mem_awid', 'o_axi_mem_arid', 'i_axi_mem_bid', 'i_axi_mem_rid'],
              6: ['o_axi_mmio_awid', 'o_axi_mmio_arid', 'i_axi_mmio_bid', 'i_axi_mmio_rid']}
    case('vector_widths good (%d cpu ports)' % len(cpu), S.vector_widths(good, groups), False)
    g = [(n, d, 4 if n == 'i_int_mtip' else w) for n, d, w in good]
    case('vector_widths fault: 4-hart width', S.vector_widths(g, groups), True)
    g = [(n, d, 6 if n == 'o_axi_mem_arid' else w) for n, d, w in good]
    case('vector_widths fault: mem ID 6', S.vector_widths(g, groups), True)
    case('no_port_matching good', S.no_port_matching(good, 'cvxif'), False)
    case('no_port_matching fault', S.no_port_matching(good + [('i_CVXIF_resp', 'input', 1)], 'cvxif'), True)
    pa = (['o_axi_mem_awatop'], ['i_ace_', 'o_ace_', 'i_axi_mem_ac', 'o_axi_mem_cr'])
    case('ports_present_absent good', S.ports_present_absent(good, *pa), False)
    case('ports_present_absent fault: no awatop',
         S.ports_present_absent([x for x in good if x[0] != 'o_axi_mem_awatop'], *pa), True)
    case('ports_present_absent fault: snoop port', S.ports_present_absent(good + [('i_axi_mem_acvalid', 'input', 1)], *pa), True)
    # CK-ELB-04
    hds = (ROOT / 'doc/specification_32/VLSIT_RISCV32_DUAL_QUAD_CPU_CLUSTER_HDS.md').read_text(encoding='utf-8')
    rows = S.spec_package_table(hds)
    case('spec_package_table parses HDS 8.2 (%d rows, XLEN=32, RVD=0)' % len(rows),
         [] if len(rows) >= 100 and dict(rows).get('XLEN') == '32' and dict(rows).get('RVD') == '0' else ['parse'], False)
    out = '\n'.join('-Info: probe.sv:%d:3: CFG %s 1 0' % (i, f) for i, (f, _) in enumerate(rows, 2))
    case('package_fields_equal good', S.package_fields_equal(rows, out), False)
    case('package_fields_equal fault: one unequal', S.package_fields_equal(rows, out.replace('CFG RVD 1', 'CFG RVD 0')), True)
    case('package_fields_equal fault: one missing output',
         S.package_fields_equal(rows, '\n'.join(ln for ln in out.splitlines() if 'CFG XLEN ' not in ln)), True)
    absent = S.probe_absent("%Error: probe.sv:9:59: Member 'FetchUserEn' not found in structure")
    case('package_fields_equal fault: absent field', S.package_fields_equal(rows, out, absent), True)
    src_echo = out + '\n    5 |   $info("CFG RVD 0 0", x);'
    case('package_fields_equal ignores source echo lines', S.package_fields_equal(rows, src_echo), False)
    # CK-ELB-05
    ue = '%Warning-USERERROR: top.sv:222:5: PARA_CPU_NUM must be 2 or 4\n'
    ok_log = '%Warning-TIMESCALEMOD: a.sv:1:8: x\n%Warning-USEBEFOREDECL: b.sv:2:3: y\n'
    case('elab_rejected good (USERERROR under -Wno-fatal)', S.elab_rejected(('legal', 0, ok_log), [('cpu3', 0, ue), ('p3', 1, '')]), False)
    case('elab_rejected fault: illegal accepted', S.elab_rejected(('legal', 0, ok_log), [('cpu3', 0, ok_log)]), True)
    case('elab_rejected fault: control rejected', S.elab_rejected(('legal', 0, ue), [('cpu3', 0, ue)]), True)
    case('elab_rejected fault: control has %Error', S.elab_rejected(('legal', 0, '%Error: x.sv:1:1: bad\n'), [('cpu3', 0, ue)]), True)
    case('elab_rejected ignores "Exiting due to"', S.elab_rejections(0, '%Error: Exiting due to 0 error(s)\n'), False)
    # CK-LNT-01..04
    clean = '- V e r i l a t i o n   R e p o r t: Verilator 5.055\n'
    case('lint_clean good', S.lint_clean(0, clean), False)
    case('lint_clean fault: warning', S.lint_clean(0, '%Warning-WIDTHTRUNC: a.sv:3:5: x\n' + clean), True)
    case('lint_clean fault: error', S.lint_clean(1, '%Error-USEBEFOREDECL: a.sv:3:5: x\n%Error: Exiting due to 1 error(s)\n'), True)
    case('lint_clean fault: nonzero exit only', S.lint_clean(1, clean), True)
    e, w, r = S.lint_summary('%Warning-A: f:1:1: m\n%Warning-A: f:2:1: m\n%Error: f:3:1: m\n%Error: Exiting due to 1 error(s)\n')
    case('lint_summary counts', [] if (e, w, r) == (1, 2, {'Warning-A': 2, 'Error-GENERIC': 1}) else [str((e, w, r))], False)
    # CK-LNT-05
    vlt = '`verilator_config\nlint_off -rule SELRANGE -file "*a.sv" -lines 10\nlint_off -rule WIDTHTRUNC -file "*b.sv" -lines 20\n'
    md = '| # | Rule | File | Line | Reason |\n|---|---|---|---|---|\n| 1 | SELRANGE | x/a.sv | 10 | why |\n| 2 | WIDTHTRUNC | y/b.sv | 20 | why |\n'
    rev = {'reviewer': 'Engineer', 'date': '2026-12-23', 'waivers': [1, 2]}
    case('waivers_reviewed good', S.waivers_reviewed(vlt, md, rev), False)
    case('waivers_reviewed fault: no review', S.waivers_reviewed(vlt, md, None), True)
    case('waivers_reviewed fault: partial review', S.waivers_reviewed(vlt, md, dict(rev, waivers=[1])), True)
    case('waivers_reviewed fault: line differs', S.waivers_reviewed(vlt.replace('-lines 20', '-lines 21'), md, rev), True)
    case('waivers_reviewed fault: no reason', S.waivers_reviewed(vlt, md.replace('| 20 | why |', '| 20 |  |'), rev), True)

    bad = [c for c in CASES if c[2] != 'OK']
    lines = ['%-62s %-12s %s %s' % (n, e, r, '' if r == 'OK' else d) for n, e, r, d in CASES]
    lines.append('RESULT: %s (%d cases, %d wrong)' % ('PASS' if not bad else 'FAIL', len(CASES), len(bad)))
    text = '\n'.join(lines) + '\n'
    print(text, end='')
    if len(sys.argv) > 1:
        Path(sys.argv[1]).write_text(text, encoding='utf-8', newline='\n')
    return 0 if not bad else 1


if __name__ == '__main__':
    sys.exit(main())
