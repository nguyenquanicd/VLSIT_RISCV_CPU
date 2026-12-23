# BUG-023 fix plan - high half of the user counter shadows (RV32)

| Item | Value |
|---|---|
| Bug | BUG-023, `docs/bug_report.md` |
| Decision | `Fix RTL`; plan approved by the project owner in chat, 2026-12-24 |
| Author | AI agent Claude Opus 5.6, 2026-12-23 |

## Root cause

`rtl/common/modified/cva6/core/perf_counters.sv:211` tests `addr_i > CSR_HPM_COUNTER_3H`, so 0xC83 (`hpmcounter3h`) matches no branch and reads 0.
Line 213 subtracts `CSR_MHPM_COUNTER_3H` (0xB83) instead of `CSR_HPM_COUNTER_3H` (0xC83): the index of a 6-entry array becomes 0x102 to 0x106. Verilator drops the upper index bits, so `hpmcounter4h` to `8h` look right; IEEE 1800-2023 7.4.5 returns X for an index out of range.
The pipe copy has the same code at lines 227 and 229.

## Change

| File | Line | From | To |
|---|---|---|---|
| `rtl/common/modified/cva6/core/perf_counters.sv` | 211 | `>` | `>=` |
| same | 213 | `CSR_MHPM_COUNTER_3H` | `CSR_HPM_COUNTER_3H` |
| `rtl/pipe_profile/common/modified/cva6/core/perf_counters.sv` | 227 | `>` | `>=` |
| same | 229 | `CSR_MHPM_COUNTER_3H` | `CSR_HPM_COUNTER_3H` |

## Similar code

The other five read and write ranges of both files use `>=` and their own base. The upstream copies in `rtl/common/third_party/cva6` and `culsans_cva6_pinned` are reference sources and stay unchanged.

## Side effects and risk

Low. Only the read data of 0xC83 to 0xC88 changes, and only for XLEN = 32; with XLEN = 64 the branch raises an exception as before, now also inside `perf_counters` for 0xC83 (`csr_regfile` already rejects it). No timing-relevant logic is added.

## Trial result, 2026-12-23

The change was tried on copied sources, 2 harts, profile 0. RV32 cluster: `hpm_shadow.py` 48 of 48, TC-01 to TC-10 pass. RV32 pipe cluster (PIPE = 3, optional timing groups off): 2 of 48 checks fail before, 48 of 48 pass with the change, TC-01 to TC-10 pass before and after.

## Verification

1. `docs/bug_fix/BUG-023/hpm_shadow.py`: fail before, pass after, on the RV32 cluster and on the RV32 pipe cluster.
2. TC-01 to TC-10 on both clusters.
3. t_rv32d_counters_pmu, extended with a read of `hpmcounter3h`, on profile 0.
4. Elaboration and lint of the rv32, rv64, pipe32 and pipe64 branches: no new message.
