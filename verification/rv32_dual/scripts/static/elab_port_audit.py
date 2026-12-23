#!/usr/bin/env python3
# -----------------------------------------------------------------------------
# AI-GENERATED (Claude Opus 5.5, 2026-12-23) - candidate artifact (R-117, R-231).
# Runner of t_rv32d_elab_port_audit (tests/t_rv32d_elab_port_audit.py, STATIC).
#   1 Verilator --json-only of the TOP for PARA_CPU_NUM=2, profile 0; the port list
#     is extracted by chk_static.ports_from_tree (tree deleted after, hash kept).
#   2 CK-ELB-01/02/03/06 compare it with the REF-001 6.2 table (tb/generated/dut_ports.json).
#   3 CK-ELB-04: an elaboration-time probe generated from the RV32 HDS rev 0.4
#     Section 8.2 table prints, per field, whether cva6_config_pkg::cva6_cfg equals it.
#   4 CK-ELB-05: PARA_CPU_NUM=3 and PARA_TIMING_PROFILE=3 must be rejected at
#     elaboration while the legal control (2, 0) elaborates with the same options.
#   5 CK-ELB-07: models/chk_region_table.py accepts the campaign table and rejects
#     the table with entry 4 size + 16 (base + size > 2^34).
# Each tool-based check carries a negative control (a wrong reference that must be
# reported) so a silent extraction failure cannot pass (R-282).
# The interface and package steps demote BUG-002 (USEBEFOREDECL) and lint rules:
# they audit the interface, lint is t_rv32d_elab_lint_matrix.
# Usage (from verification/rv32_dual): python scripts/static/elab_port_audit.py [--run-id ID]
# -----------------------------------------------------------------------------
import argparse
import copy
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import static_common as C                              # noqa: E402
import chk_static as S                                 # noqa: E402

TEST = 't_rv32d_elab_port_audit'
REQS = {'CK-ELB-01': 'REQ-XL-010', 'CK-ELB-02': 'REQ-IF-006', 'CK-ELB-03': 'REQ-SYS-004', 'CK-ELB-04': 'REQ-XL-001',
        'CK-ELB-05': 'REQ-SYS-001', 'CK-ELB-06': 'REQ-IF-003', 'CK-ELB-07': 'REQ-XL-011'}
HDS = C.ROOT / 'doc/specification_32/VLSIT_RISCV32_DUAL_QUAD_CPU_CLUSTER_HDS.md'
PORTS = C.HERE / 'tb/generated/dut_ports.json'
REGION = C.HERE / 'models/configs/region_table_campaign.json'
SPEC_PARAMS = {'PARA_CPU_NUM': 2, 'PARA_AXI_MEM_DATA_W': 64}    # REF-001 8.1 default data width; campaign 2 harts
RELAX = ['-Wno-fatal', '-Wno-lint', '-Wno-style', '-Wwarn-USEBEFOREDECL', '--timing']


def elab(extra, log, rd):
    argv = [str(C.RD.VERILATOR), '--lint-only'] + RELAX + C.INCDIRS + C.FILELIST_ARG + extra
    return C.tool(argv, rd / log)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run-id')
    a = ap.parse_args()
    rd = C.run_dir(TEST, a.run_id)
    cmds, results, details = [], [], {}
    spec_ports = json.loads(PORTS.read_text(encoding='utf-8'))['ports']

    # 1-2 interface
    tree_f = rd / 'top.tree.json'
    argv = [str(C.RD.VERILATOR), '--json-only', '--json-only-output', str(tree_f)] + RELAX + C.INCDIRS + C.FILELIST_ARG + \
           ['--top-module', C.TOP, '-GPARA_CPU_NUM=2', '-GPARA_TIMING_PROFILE=0']
    rc, log, rec = C.tool(argv, rd / 'json_dump.log')
    cmds.append(rec)
    ports = None
    if rc == 0 and tree_f.exists():
        raw = tree_f.read_bytes()
        details['tree_sha256'], details['tree_bytes'] = hashlib.sha256(raw).hexdigest(), len(raw)
        ports = S.ports_from_tree(json.loads(raw), C.TOP)
        tree_f.unlink()                                  # 46 MB; the extracted list is kept
        (rd / 'ports_elaborated.json').write_text(json.dumps(ports, indent=0), encoding='utf-8', newline='\n')
        details['ports_elaborated'] = len(ports)
    if ports is None:
        why = 'interface dump failed (exit %d), see json_dump.log' % rc
        for cid in ('CK-ELB-01', 'CK-ELB-02', 'CK-ELB-03', 'CK-ELB-06'):
            results.append((cid, 'interface', None, why))
    else:
        bad = copy.deepcopy(spec_ports)                  # negative control: one width, one name, one direction wrong
        bad[2]['width'], bad[3]['name'], bad[5]['dir'] = '[31:0]', bad[3]['name'] + '_x', 'output'
        ctl = S.port_table_equal(ports, bad, SPEC_PARAMS)
        details['control_port_table_errors'] = ctl
        e1 = S.port_table_equal(ports, spec_ports, SPEC_PARAMS)
        if len(ctl) < 4:                                 # width + missing + extra + direction
            e1.append('negative control not detected (%d of 4 differences reported)' % len(ctl))
        results.append(('CK-ELB-01', 'port_table_equal', e1, None))
        cpu_ports = [p['name'] for p in spec_ports if 'PARA_CPU_NUM' in p['width']]
        groups = {2: cpu_ports, 7: ['o_axi_mem_awid', 'o_axi_mem_arid', 'i_axi_mem_bid', 'i_axi_mem_rid'],
                  6: ['o_axi_mmio_awid', 'o_axi_mmio_arid', 'i_axi_mmio_bid', 'i_axi_mmio_rid']}
        details['ck_elb_02_groups'] = groups
        e2 = S.vector_widths(ports, groups)
        if not S.vector_widths(ports, {3: cpu_ports[:1]}):
            e2.append('negative control (width 3) not detected')
        results.append(('CK-ELB-02', 'vector_widths', e2, None))
        e3 = S.no_port_matching(ports, 'cvxif')
        if not S.no_port_matching(ports, 'axi_mem'):
            e3.append('negative control (pattern axi_mem) not detected')
        results.append(('CK-ELB-03', 'no_port_matching', e3, None))
        e6 = S.ports_present_absent(ports, ['o_axi_mem_awatop'], ['i_ace_', 'o_ace_', 'i_axi_mem_ac', 'o_axi_mem_cr'])
        if not S.ports_present_absent(ports, ['o_axi_mem_snoop'], ['o_axi_mem_aw']):
            e6.append('negative control not detected')
        results.append(('CK-ELB-06', 'ports_present_absent', e6, None))

    # 3 package
    rows = S.spec_package_table(HDS.read_text(encoding='utf-8'))
    details['hds_8_2_rows'] = len(rows)
    probe = rd / 'cfg_probe.sv'
    probe.write_text('// generated by elab_port_audit.py from RV32 HDS rev 0.4 Section 8.2 (%d rows) + 1 control\n'
                     'module cfg_probe;\n%s\n  $info("CFG __control_XLEN %%0d %%0h", (cva6_config_pkg::cva6_cfg.XLEN == 64), '
                     'cva6_config_pkg::cva6_cfg.XLEN);\nendmodule\n' % (len(rows), '\n'.join(S.probe_lines(rows))),
                     encoding='utf-8', newline='\n')
    rc, log, rec = elab([str(probe), '--top-module', 'cfg_probe'], 'cfg_probe.log', rd)
    cmds.append(rec)
    absent = S.probe_absent(log)
    e4 = S.package_fields_equal(rows, log, absent)
    m = re.search(r'\bCFG __control_XLEN (\d)', log)
    details['package_control'] = m.group(1) if m else None
    if not m or m.group(1) != '0':
        e4.append('negative control (XLEN == 64) not reported as different')
    other = [ln for ln in log.splitlines() if ln.startswith('%Error') and 'not found in structure' not in ln
             and not ln.startswith('%Error: Exiting')]
    e4 += ['probe error: %s' % x[:200] for x in other[:5]]
    results.append(('CK-ELB-04', 'package_fields_equal', e4, None))

    # 4 negative elaboration
    runs, elab_rec = {}, {}
    for tag, extra in (('legal_2_0', ['-GPARA_CPU_NUM=2', '-GPARA_TIMING_PROFILE=0']),
                       ('cpu_num_3', ['-GPARA_CPU_NUM=3', '-GPARA_TIMING_PROFILE=0']),
                       ('profile_3', ['-GPARA_CPU_NUM=2', '-GPARA_TIMING_PROFILE=3'])):
        rc, log, rec = elab(['--top-module', C.TOP] + extra, 'elab_%s.log' % tag, rd)
        cmds.append(rec)
        runs[tag] = (tag, rc, log)
        elab_rec[tag] = {'exit': rc, 'rejections': S.elab_rejections(rc, log)}
    details['negative_elaboration'] = elab_rec
    e5 = S.elab_rejected(runs['legal_2_0'], [runs['cpu_num_3'], runs['profile_3']])
    results.append(('CK-ELB-05', 'elab_rejected', e5, None))

    # 5 region table
    e7 = []
    py = sys.executable
    r1 = subprocess.run([py, str(C.HERE / 'models/chk_region_table.py'), str(REGION)], capture_output=True, text=True)
    cfg = json.loads(REGION.read_text(encoding='utf-8'))
    ent = [e for e in cfg['entries'] if int(str(e['index']), 0) == 4][0]
    key = [k for k in ent if k.startswith('size')][0]
    ent[key] = hex(int(str(ent[key]), 0) + 16)
    mut = rd / 'region_table_mutated.json'
    mut.write_text(json.dumps(cfg, indent=1), encoding='utf-8', newline='\n')
    r2 = subprocess.run([py, str(C.HERE / 'models/chk_region_table.py'), str(mut)], capture_output=True, text=True)
    (rd / 'region_table.log').write_text('campaign:\n%s\nmutated (%s + 16):\n%s' % (r1.stdout, key, r2.stdout), encoding='utf-8')
    cmds.append({'argv': r1.args, 'exit': r1.returncode})
    cmds.append({'argv': r2.args, 'exit': r2.returncode})
    if r1.returncode != 0:
        e7.append('campaign table rejected: %s' % r1.stdout.strip()[-200:])
    if r2.returncode == 0:
        e7.append('mutated table (entry 4 %s + 16) accepted' % key)
    results.append(('CK-ELB-07', 'region_table_script', e7, None))
    return C.write_results(rd, TEST, REQS, results, cmds, details)


if __name__ == '__main__':
    sys.exit(main())
