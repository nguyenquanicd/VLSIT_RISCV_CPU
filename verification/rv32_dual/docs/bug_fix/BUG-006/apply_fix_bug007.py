#!/usr/bin/env python3
# AI-GENERATED (Claude Opus 5.6, 2026-12-23). BUG-007: give the coherence_fix flows HPDcache files of matching age.
# Copies the files byte for byte from commit ca3f3e5 (the commit that added coherence_fix) into rtl/coherence_fix/frozen_ca3f3e5
# and points only the coherence_fix filelists to them. No file under rtl/common is written.
import hashlib
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
GIT = 'C:/Program Files/Git/cmd/git.exe'
CACHE = 'rtl/common/modified/cva6/core/cache_subsystem/'
HPD = 'rtl/common/modified/hpdcache/rtl/src/'
FILES = [CACHE + 'cva6_hpdcache_subsystem.sv', CACHE + 'cva6_hpdcache_wrapper.sv', HPD + 'hpdcache_ctrl_pe.sv',
         HPD + 'hpdcache_flush.sv', HPD + 'hpdcache_memctrl.sv', HPD + 'hpdcache_miss_handler.sv',
         'rtl/common/modified/hpdcache_cva6_pinned/rtl/src/hpdcache_uncached.sv',
         'rtl/common/vlsit/coherence/m_vlsit_riscv_tile_coh_adapter.sv']
CF = ROOT / 'rtl/coherence_fix'
LISTS = [CF / 'filelists' / x for x in ('cva6_fix.Flist', 'hpdcache_fix.Flist', 'filelist_vlsit_cluster_fix.f',
         'pre_merge/cva6_pre.Flist', 'pre_merge/hpdcache_pre.Flist', 'pre_merge/filelist_vlsit_cluster_pre.f')]


def main():
    dst = CF / 'frozen_ca3f3e5'
    dst.mkdir()
    sums = []
    for f in FILES:
        data = subprocess.run([GIT, 'show', 'ca3f3e5:' + f], cwd=ROOT, capture_output=True, check=True).stdout
        new = dst / Path(f).name
        new.write_bytes(data)
        sums.append('%s *%s' % (hashlib.sha256(data).hexdigest(), new.relative_to(ROOT).as_posix()))
        for fl in LISTS:
            raw = fl.read_bytes()
            old = ('${VLSIT_RISCV_ROOT}/' + f).encode()
            if old in raw:
                assert raw.count(old) == 1
                fl.write_bytes(raw.replace(old, ('${VLSIT_RISCV_ROOT}/' + new.relative_to(ROOT).as_posix()).encode()))
                print(fl.relative_to(CF).as_posix(), '->', new.name)
    (dst / 'frozen_sha256.txt').write_text('\n'.join(sums) + '\n', newline='\n')


if __name__ == '__main__':
    main()
