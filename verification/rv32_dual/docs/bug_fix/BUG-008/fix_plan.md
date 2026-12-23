# BUG-008 and BUG-009 fix plan - load miss ownership and load error cause

| Item | Value |
|---|---|
| Bugs | BUG-008, BUG-009 in `verification/rv32_dual/docs/bug_report.md` |
| Decision | Approved by the project owner in chat, 2026-12-23: `Fix RTL` for both bugs. Applied by `apply_fix.py`; commit `514147f`. Results: Resolution rows of the bug report |
| Author | AI agent Claude Opus 5.6 (claude-opus-5-6), 2026-12-23 |

## 1. Root cause

- **BUG-008.** `hpdcache_ctrl_pe.sv:380` holds the previous value of `st2_mshr_alloc_exclusive_o`. The load-miss branch (`:929-942`) never clears it, so a load miss after a store or AMO miss requests M. The peer copy is invalidated and the line is installed dirty (`hpdcache_miss_handler.sv:370`, `:719`).
- **BUG-009.** `load_unit.sv:500` and `:511` report cause 19 for every load error; the Q-G0-06 answer asks for 5.

## 2. Minimal change

| # | File | Change |
|---|---|---|
| 1 | `rtl/common/modified/hpdcache/rtl/src/hpdcache_ctrl_pe.sv` | after `:933` (`st2_mshr_alloc_dirty_o = 1'b0;`) add `st2_mshr_alloc_exclusive_o = 1'b0;` |
| 2 | `rtl/common/modified/cva6/core/load_unit.sv` | `:500`, `:511`: `riscv::HARDWARE_ERROR` becomes `riscv::LD_ACCESS_FAULT` |

The two changes are independent and can be approved separately.

## 3. Side effects and risk

| Effect | Risk | Mitigation |
|---|---|---|
| Loads now get E and S grants after a store miss, so S-to-M upgrades and shared probes become much more frequent | Medium: these paths were rarely used before | all 28 profile 0 tests, including litmus, CMO/AMO stress, dirty owner and atomics; the 64-bit and pipe profiles need their own regression |
| Both files are shared by the RV32, 64-bit and pipe profiles | Medium | strict elaboration and lint-diff in the four branches rv32, rv64, pipe64, pipe32 |
| An uncorrectable cache error on a load also reports cause 5 | Low | same signal `data_error`; to keep 19 for that case the cache must send a separate flag |
| Waivers address lines of `load_unit.sv` (686, 691) | None | change 2 keeps the line count; `hpdcache_ctrl_pe.sv` has no waiver |
| `-Wall` reports one new UNUSEDPARAM (`HARDWARE_ERROR` in `riscv_pkg.sv`) | None | caused by change 2; style category, off in the approved warning set `-Wall -Wno-style` |

## 4. Trial result (copies outside the repository, `trial_rtl_build.py`, `trial_run.py`)

| Item | Before | Trial |
|---|---|---|
| t_rv32d_cbo_matrix, CK-CBM-05 | FAIL | PASS |
| External writes in t_rv32d_cbo_matrix | 7 | 5 |
| t_rv32d_mmio_error CK-MER-01, t_rv32d_region_routing CK-REG-01 | FAIL (19) | PASS (5) |
| All 28 profile 0 tests | - | 26 PASS; 2 FAIL only on CK-MER-02 and CK-REG-03, which are BUG-010 |

The trial is not evidence for closing the bugs: the runs must be repeated on the committed RTL.

## 5. Similar-bug sweep

| Hit | Outcome |
|---|---|
| `hpdcache_ctrl_pe.sv:803`, `:1158` (the other two miss allocations) | not a defect: both set the flag to 1 on purpose |
| `rtl/coherence_fix/frozen_ca3f3e5/hpdcache_ctrl_pe.sv:918` | same defect; left as it is, because the folder is a frozen reproduction snapshot |
| `rtl/common/third_party/*/hpdcache_ctrl_pe.sv` | not affected: no ownership flag |
| `rtl/common/third_party/cva6/core/load_unit.sv:498`, `:509` | upstream copy, used only by the `subtop_*` filelists; not changed |

## 6. Verification after approval (at most 5 testcases)

t_rv32d_cbo_matrix, t_rv32d_mmio_error, t_rv32d_mesi_random_litmus, t_rv32d_coh_cmo_amo_stress, t_rv32d_mesi_dirty_owner on CFG-RV32-2-P0; then the full profile 0, 1 and 2 regressions as campaign runs. t_rv32d_mmio_error stays FAIL on CK-MER-02 until BUG-010 is decided.
