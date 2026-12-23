"""TEST-110 (REQ-XL-010): the AXI TOP ports and the cluster CSR map of the RV32 builds equal those of the base cluster.

Usage (from any folder): python test110.py [out_dir]
For the base filelist (rtl/non_coherence_cluster/filelist.f) and the two RV32 filelists (task-start
rtl/rv32_profile/filelist_rv32.f, pipeline rtl/pipe_profile/filelist_pipe_rv32.f) the script
  1. resolves the filelists recursively and finds the source of m_vlsit_riscv_cluster_axi_top, of the cluster CSR block
     m_vlsit_cpucl_csr and of the module that instantiates it;
  2. compares the TOP port list (name, direction, packed range text) of each RV32 build with the base;
  3. proves the CSR map: the CSR block source must be the same file (sha256), and the parameter connections of its
     instance must be equal text;
and writes result.json. Extra TOP ports or parameters of the pipeline build are reported (parameters are not ports).
Exit code 0 when every comparison is equal.
2026-12-02 - Quan Nguyen and Claude - VLSI Technology page: report C.26 A3.
"""
import datetime
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BASE = 'rtl/non_coherence_cluster/filelist.f'
RV32 = {'taskstart': 'rtl/rv32_profile/filelist_rv32.f', 'pipeline': 'rtl/pipe_profile/filelist_pipe_rv32.f'}


def norm(p):
    p = p.strip().replace('\\', '/')
    for pre in ('${VLSIT_RISCV_ROOT}/', 'C:/HQuan/102_MyGithub/VLSIT_RISCV_CPU/', str(ROOT).replace('\\', '/') + '/'):
        if p.startswith(pre):
            p = p[len(pre):]
    return p


def sources(fl, seen=None):
    seen = seen if seen is not None else []
    for line in (ROOT / fl).read_text(errors='replace').splitlines():
        line = line.split('//')[0].strip()
        if not line:
            continue
        if line.startswith('-f ') or line.startswith('-F '):
            sources(norm(line[3:]), seen)
        elif not line.startswith(('+', '-')):
            seen.append(norm(line))
    return seen


def strip_comments(t):
    t = re.sub(r'/\*.*?\*/', '', t, flags=re.S)
    return re.sub(r'//[^\n]*', '', t)


def find_module(srcs, name):
    for s in srcs:
        p = ROOT / s
        if p.suffix in ('.sv', '.v') and p.exists() and re.search(rf'\bmodule\s+{name}\b', p.read_text(errors='replace')):
            return s
    return None


def ports(path):
    t = strip_comments((ROOT / path).read_text(errors='replace'))
    m = re.search(r'\bmodule\s+m_vlsit_riscv_cluster_axi_top\b.*?\)\s*\(\s*(.*?)\)\s*;', t, flags=re.S)
    out = {}
    for d in m.group(1).split(','):
        d = ' '.join(d.split())
        mm = re.match(r'(input|output|inout)\s+(?:wire|logic|reg)?\s*(\[[^\]]*\])?\s*(\w+)$', d)
        if mm:
            out[mm.group(3)] = (mm.group(1), (mm.group(2) or '').replace(' ', ''))
    return out


def csr_instance(srcs):
    for s in srcs:
        p = ROOT / s
        if p.suffix not in ('.sv', '.v') or not p.exists():
            continue
        t = strip_comments(p.read_text(errors='replace'))
        m = re.search(r'(?<!module )\bm_vlsit_cpucl_csr\s*#\s*\((.*?)\)\s*\w+\s*\(', t, flags=re.S)
        if m:
            return s, ' '.join(m.group(1).split())
    return None, None


def sha(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / 'evidence' / datetime.date.today().isoformat()
    out.mkdir(parents=True, exist_ok=True)
    info = {}
    for name, fl in dict({'base': BASE}, **RV32).items():
        srcs = sources(fl)
        top = find_module(srcs, 'm_vlsit_riscv_cluster_axi_top')
        csr = find_module(srcs, 'm_vlsit_cpucl_csr')
        inst_file, inst_params = csr_instance(srcs)
        info[name] = {'filelist': fl, 'top': top, 'ports': ports(top), 'csr': csr, 'csr_sha256': sha(csr),
                      'csr_instance_file': inst_file, 'csr_instance_params': inst_params}
    ok = True
    result = {'test': 'TEST-110', 'date': datetime.datetime.now().isoformat(timespec='seconds'), 'builds': {}}
    b = info['base']
    for name in RV32:
        r = info[name]
        missing = sorted(set(b['ports']) - set(r['ports']))
        extra = sorted(set(r['ports']) - set(b['ports']))
        diff = sorted(p for p in set(b['ports']) & set(r['ports']) if b['ports'][p] != r['ports'][p])
        csr_same = r['csr_sha256'] == b['csr_sha256']
        params_same = r['csr_instance_params'] == b['csr_instance_params']
        good = not missing and not extra and not diff and csr_same and params_same
        ok &= good
        result['builds'][name] = {'top': r['top'], 'ports': len(r['ports']), 'base_ports': len(b['ports']),
                                  'missing': missing, 'extra': extra, 'different': {p: [b['ports'][p], r['ports'][p]]
                                                                                    for p in diff},
                                  'csr_file': r['csr'], 'csr_same_file': csr_same,
                                  'csr_instance_file': r['csr_instance_file'], 'csr_params_same': params_same,
                                  'verdict': 'PASS' if good else 'FAIL'}
        print(f'{name:9s} top={r["top"]} ports={len(r["ports"])}/{len(b["ports"])} missing={len(missing)} '
              f'extra={len(extra)} different={len(diff)} csr_same_file={csr_same} csr_params_same={params_same} '
              f'-> {"PASS" if good else "FAIL"}')
    result['result'] = 'PASS' if ok else 'FAIL'
    (out / 'result.json').write_text(json.dumps(result, indent=2))
    print('RESULT:', result['result'], '->', out / 'result.json')
    return 0 if ok else 1


if __name__ == '__main__':
    raise SystemExit(main())
