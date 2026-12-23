# Trial of the proposed RTL fixes on copies in the session folder; the project RTL is not touched.
import sys
from pathlib import Path
sys.path.insert(0, 'C:/HQuan/012_MyGithub/VLSIT_RISCV_CPU/verification/rv32_dual/scripts')
import run_dut as R
S = Path('C:/AIUsage/sessions/2026-12-22_vlsit-riscv-filelist-paths'); T = S / 'data/trial'; T.mkdir(parents=True, exist_ok=True)
def copy(rel, pairs):
    s = (R.ROOT / rel).read_bytes().decode()
    for a, b, n in pairs:
        assert s.count(a) == n, (rel, s.count(a)); s = s.replace(a, b)
    o = T / Path(rel).name; o.write_bytes(s.encode()); return rel, o.as_posix()
nl = '\r\n' if b'\r\n' in (R.ROOT / 'rtl/common/modified/hpdcache/rtl/src/hpdcache_ctrl_pe.sv').read_bytes() else '\n'
a = '                                st2_mshr_alloc_dirty_o = 1\'b0;' + nl + '                                if (st1_req_is_amo_i) begin'
swaps = [copy('rtl/common/modified/hpdcache/rtl/src/hpdcache_ctrl_pe.sv', [(a, a.replace(nl, nl + '                                st2_mshr_alloc_exclusive_o = 1\'b0;' + nl, 1), 1)]),
         copy('rtl/common/modified/cva6/core/load_unit.sv', [('riscv::HARDWARE_ERROR', 'riscv::LD_ACCESS_FAULT', 2)])]
pre = '${VLSIT_RISCV_ROOT}/'
def flat(f):
    s = (R.ROOT / f).read_text()
    for rel, o in swaps: s = s.replace(pre + rel, o)
    o = T / Path(f).name; o.write_text(s); return o.as_posix()
c = [flat('rtl/rv32_profile/filelists/cva6_rv32.Flist'), flat('rtl/rv32_profile/filelists/hpdcache_rv32.Flist')]
p = T / 'cva6_rv32.Flist'; s = p.read_text(); q = pre + 'rtl/rv32_profile/filelists/hpdcache_rv32.Flist'
print('nested hpdcache list references:', s.count(q)); s = s.replace(q, c[1]); p.write_text(s)
top = (R.ROOT / 'rtl/rv32_profile/filelist_rv32.f').read_text().replace(pre + 'rtl/rv32_profile/filelists/cva6_rv32.Flist', c[0]).replace(q, c[1])
(T / 'filelist_rv32.f').write_text(top)
real = R.subprocess.Popen
def popen(cmd, *a, **k):
    return real([(T / 'filelist_rv32.f').as_posix() if x == pre + 'rtl/rv32_profile/filelist_rv32.f' else x for x in cmd], *a, **k)
R.subprocess.Popen = popen
R.build_dir = lambda p: T / 'p0'
sys.exit(R.build(0, int(sys.argv[1])))
