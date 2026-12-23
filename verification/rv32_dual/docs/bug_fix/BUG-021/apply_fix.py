# AI-GENERATED (Claude Opus 5.6, 2026-12-23). Applies fix_plan.md section 2 (approved by the project owner, chat, 2026-12-23).
from pathlib import Path
p = Path(__file__).resolve().parents[5] / 'rtl/common/modified/hpdcache/rtl/src/hpdcache_miss_handler.sv'
s = p.read_bytes().decode()
a = '!(mshr_alloc_probe_shared_q &&'
assert s.count(a) == 1
p.write_bytes(s.replace(a, '!(  // BUG-021: any request that has no grant yet, not only an atomic upgrade').encode())
