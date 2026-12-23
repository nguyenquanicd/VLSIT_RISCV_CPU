# Trial of the proposed RTL fixes on copies in the session folder; the project RTL is not touched.
import sys
from pathlib import Path
sys.path.insert(0, 'C:/HQuan/012_MyGithub/VLSIT_RISCV_CPU/verification/rv32_dual/scripts')
import run_dut as R
S = Path('C:/AIUsage/sessions/2026-12-22_vlsit-riscv-filelist-paths'); T = S / 'data/trial2'; T.mkdir(parents=True, exist_ok=True)
def copy(rel, pairs):
    s = (R.ROOT / rel).read_bytes().decode()
    for a, b, n in pairs:
        assert s.count(a) == n, (rel, s.count(a)); s = s.replace(a, b)
    o = T / Path(rel).name; o.write_bytes(s.encode()); return rel, o.as_posix()
M = 'rtl/common/modified/hpdcache/rtl/src/hpdcache_miss_handler.sv'
s = (R.ROOT / M).read_bytes().decode()
a = "!(mshr_alloc_probe_shared_q &&\n                                   (probe_check_nline_i == mshr_alloc_nline_q)"
b = "!((probe_check_nline_i == mshr_alloc_nline_q)"
if '\r\n' in s: a = a.replace('\n', '\r\n')
assert s.count(a) == 1; (T / 'hpdcache_miss_handler.sv').write_bytes(s.replace(a, b).encode())
swaps = [(M, (T / 'hpdcache_miss_handler.sv').as_posix())]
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
PR = int(sys.argv[2]); R.build_dir = lambda p: T / ('p%d' % p)
sys.exit(R.build(PR, int(sys.argv[1])))
