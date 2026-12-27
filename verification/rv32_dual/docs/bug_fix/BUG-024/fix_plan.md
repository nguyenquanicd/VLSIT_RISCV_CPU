# BUG-024 to BUG-029 fix plan - decoder, MBE, pmpaddr and debug entry

| Item | Value |
|---|---|
| Bugs | BUG-024, 025, 027, 029 (Medium), BUG-026, 028 (Low), `docs/bug_report.md` |
| Decision | Approved by the owner in chat, 2026-12-25, with MBE read-only 0; applied with `apply_fix.py`. Waiver 60 removed with `drop_waiver60.py` |
| Author | AI agent Claude Opus 5.6 (claude-opus-5-6), 2026-12-25 |
| Exact edits | `apply_fix.py` in this folder |

## Files

`rtl/common/modified/cva6/core/decoder.sv` and `store_buffer.sv` (used by all profiles); `csr_regfile.sv` in `rtl/common/modified/cva6/core` and the same edits in its copy in `rtl/pipe_profile/common/modified/cva6/core`.

## Changes

| Bug | Change | Effect on 64-bit |
|---|---|---|
| BUG-024 | The aes64* and one-operand sha512* encodings also need `IS_XLEN64`; on RV32 they trap as illegal | none |
| BUG-025 | `mstatus.MBE` becomes read-only 0, so the byte reversal is never active | **MBE can no longer be set** |
| BUG-026 | `pmpaddr` of a NAPOT entry returns the stored bit 0 | same fix |
| BUG-027 | A breakpoint that enters Debug Mode is not a trap: no write of the trap CSRs, mstatus or the mode | same fix |
| BUG-028 | Assertions only: a store may commit in the clock of a flush when it reaches the commit queue, or is a completed uncached store | same fix |
| BUG-029 | A trap also ends a single step, with dpc = trap vector. dcsr.prv is the mode of the next instruction, also after a stepped mret or sret | same fix |

## Decision needed for BUG-025

The proposal removes big-endian data accesses, which work for loads and stores today. The ISA allows a read-only MBE and the HDS does not ask for big-endian. The other option, correct big-endian AMOs, needs changes in the AMO path of the HPDcache and is much larger.

## Found while preparing the plan

- dcsr.prv after a stepped mret holds the mode before the mret. dret would then resume in the wrong mode. Simulated: the stepped U code continues in M mode (`mret_probe/`). It has the same cause area as BUG-029 and is part of this fix.
- The RV32-only aes32* encodings execute on RV64 (`decoder.sv`, same OP group). Found by reading, not simulated. Not part of this fix; needs its own bug entry if the owner wants it.

## Risk

Low for BUG-024, 026 and 028. Medium for BUG-027 and 029: the trap condition gets one more term, and its timing is not measured. The lint waiver for the old MBE line (`csr_regfile.sv`, line 1676) becomes unnecessary and is removed with the fix, together with its row in the waiver list.

## Verification after approval

1. Fail before, pass after: t_rv32d_swp_illegal, t_rv32d_swp_csr, t_rv32d_swp_debug, t_rv32d_debug_step_mode, t_rv32d_debug_step_store.
2. Lint of the rv32, rv64, pipe32 and pipe64 branches: no new message except the unused parameter `MSTATUSH_MBE`.
3. Campaign regression on profiles 0, 1 and 2; coverage measured again.
4. No 64-bit or pipe simulation is in this campaign.

## Trial on copied RTL, RV32, 2 harts, profile 0

| Check | Present RTL | Trial RTL |
|---|---|---|
| t_rv32d_swp_illegal, swp_csr, swp_debug, debug_step_mode, debug_step_store | all 5 FAIL (`20261225_bug024_before2_p0_a1`; swp_illegal: `_a3`, its first two runs were stopped for low memory) | all 5 PASS |
| All 43 generated tests, seed 1 | 38 of 41 PASS before the two step tests were added | 43 of 43 PASS (`trial_results.txt`) |
| Step over mret to U mode, no stepped trap (`mret_probe/`) | dcsr.prv = 3; the U code then runs in M mode (ecall cause 11) | dcsr.prv = 0, ecall cause 8 |

Lint of the trial copy, four branches (rv32, rv64, pipe32, pipe64), 2 harts, profile 0: 0 errors. One new message in each branch: parameter `MSTATUSH_MBE` in `riscv_pkg.sv` is no longer used. Three more messages only report the changed file names of the copies.

The check CK-SCS-08 of t_rv32d_swp_csr was changed for the proposed BUG-025 decision: it now expects MBE to read 0. If the owner chooses the other option, the check must be changed back.

Not run on the trial RTL: profiles 1 and 2, 4 harts, 64-bit and pipe simulation, other seeds.

## After the fix

Lint of the four branches (`lint_before_*.log`, `lint_after_*.log`): 0 errors, one new message each (unused parameter `MSTATUSH_MBE`), and pipe32 loses one width warning. rv32 and rv64 no longer print one SYNCASYNCNET message; the trial copy with the same RTL still printed it, so this is not counted as an improvement.

Regression of the product RTL, 2 harts, seed 1: 43 of 43 PASS on profiles 0, 1 and 2 (`20261225_bug024r_p0_a1`/`_a2`, `20261225_bug024_p1_a1`, `20261225_bug024_p2_a1`/`_a2`). Fail-before and pass-after pairs: `runs.json`.
