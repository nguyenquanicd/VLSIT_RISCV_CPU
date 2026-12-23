"""TEST-111 (REQ-XL-011): an address-region table of the RV32 cluster must end at or below 2^34.

Usage (from any folder): python test111.py [log_dir]
Lints (Verilator --lint-only) the cluster TOP through test111_wrap.sv with region 1 set per case, and checks that the
elaboration error gen_bad_region_table of m_vlsit_riscv_addr_decode appears exactly when the case is illegal.
Cases: RV32 pipeline filelist (PLEN 34): legal region, end exactly 2^34 (accepted), end 2^34 + 16 (rejected),
base at 2^34 (rejected), base + size overflowing 64 bits (rejected); 64-bit pipeline filelist (PLEN 56): end 2^40
(accepted). Exit code 0 when every case meets its expectation.
2026-12-02 - Quan Nguyen and Claude - VLSI Technology page: report C.26 A1-T.
"""
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
os.environ['VLSIT_RISCV_ROOT'] = ROOT.as_posix()  # filelists name paths as ${VLSIT_RISCV_ROOT}/...; Verilator expands it
sys.path.insert(0, str(ROOT / 'scripts'))
import flat_filelist  # noqa: E402  (report C.26 A9)
VROOT = os.environ.get('VERILATOR_ROOT', 'C:/Users/PC/Tools/oss-cad-suite/share/verilator')
VBIN = os.environ.get('VERILATOR_BIN', 'C:/Users/PC/Tools/oss-cad-suite/bin/verilator_bin.exe')
INC = ['rtl/common/third_party/axi_llc_locked/common_cells/include', 'rtl/common/third_party/axi_llc_locked/axi/include',
       'rtl/common/third_party/apb/include', 'rtl/common/third_party/register_interface/include',
       'rtl/common/third_party/tech_cells_generic/include', 'rtl/common/third_party/axi_llc/include']
FL32 = 'rtl/pipe_profile/filelist_pipe_rv32.f'
FL64 = 'rtl/pipe_profile/filelist_pipe.f'
WAIVER32 = 'rtl/pipe_profile/lint/rv32_upstream_waivers_pipe.vlt'
MARK = 'Invalid PARA_ADDR_REGION_* table'

CASES = [  # name, filelist, (base_hi, base_lo, size_hi, size_lo), expect_error
    ('rv32_legal', FL32, (0, 0x1000_0000, 0, 0x0001_0000), False),
    ('rv32_end_at_2p34', FL32, (3, 0xFFFF_F000, 0, 0x0000_1000), False),
    ('rv32_end_above_2p34', FL32, (3, 0xFFFF_F000, 0, 0x0000_1010), True),
    ('rv32_base_at_2p34', FL32, (4, 0x0000_0000, 0, 0x0000_0010), True),
    ('rv32_overflow_64', FL32, (0xFFFF_FFFF, 0xFFFF_FFF0, 0, 0x0000_0020), True),
    ('rv64_end_2p40', FL64, (0xFF, 0xFFFF_F000, 0, 0x0000_1000), False),
]


def main():
    log_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / 'logs'
    log_dir.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, VERILATOR_ROOT=VROOT)
    ok = True
    for name, fl, (bh, bl, sh, sl), expect in CASES:
        cmd = [VBIN, '--lint-only', '--timing', '--timescale', '1ns/1ps', '--top-module', 'test111_wrap',
               '-Wno-PINMISSING', f'-GR1_BASE_HI=32\'h{bh:x}', f'-GR1_BASE_LO=32\'h{bl:x}',
               f'-GR1_SIZE_HI=32\'h{sh:x}', f'-GR1_SIZE_LO=32\'h{sl:x}']
        cmd += [WAIVER32] if fl == FL32 else []
        flat = log_dir / (Path(fl).stem + '_flat.f')
        flat_filelist.write_flat(ROOT / fl, flat)
        cmd += [f'+incdir+{p}' for p in INC] + ['-f', str(flat), str(HERE / 'test111_wrap.sv')]
        log = log_dir / f'{name}.log'
        with log.open('w') as f:
            subprocess.run(cmd, cwd=ROOT, env=env, stdout=f, stderr=subprocess.STDOUT)
        text = log.read_text(errors='replace')
        got = MARK in text
        other = [l for l in text.splitlines() if l.startswith('%Error') and 'Exiting due to' not in l and MARK not in l]
        verdict = (got == expect) and not other
        ok &= verdict
        print(f'{name:22s} expect_error={expect!s:5s} got_error={got!s:5s} other_errors={len(other)} -> '
              f'{"PASS" if verdict else "FAIL"}')
    print('RESULT:', 'PASS' if ok else 'FAIL')
    return 0 if ok else 1


if __name__ == '__main__':
    raise SystemExit(main())
