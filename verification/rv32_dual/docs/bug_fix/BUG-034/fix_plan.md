# Fix plan for BUG-033 and BUG-034

| Field | Value |
|---|---|
| Decision | Approved by the owner in chat, 2026-12-26; applied with `apply_fix.py` |
| Author | AI agent Claude Opus 5.6 (claude-opus-5-6), 2026-12-26 |
| Exact edits | `apply_fix.py` in this folder (BUG-034) and in `../BUG-033` |

## Changes

| Bug | File | Change |
|---|---|---|
| BUG-034 | `rtl/common/modified/hpdcache/rtl/src/common/hpdcache_fxarb.sv` | When the requester that holds the grant has withdrawn, the arbiter chooses again at once. Before, it waited for `ready_i`, which only rises for a granted request |
| BUG-033 | `csr_regfile.sv` in `rtl/common/modified/cva6/core` and in its copy in `rtl/pipe_profile/common/modified/cva6/core` | The step logic tests `mret \|\| sret` instead of `eret_o`, which is assigned later in the same block. The upper bits of dpc are sign-extended like in the other branches (no effect on RV32) |

All profiles, 32-bit, 64-bit and pipe, use the arbiter file.

## Side effects and risk

- **BUG-034, medium.** The arbiter is in the path of every L1 data access. A requester that keeps its request sees no change. The BUG-001b fix stays valid: a grant always needs a present request. One OR over the held grant is added in the grant path; its timing is not measured. The free-entry arbiter in `hpdcache_flush.sv` uses the same module; its requests are not withdrawn while it waits.
- **BUG-033, low.** Only the dpc value of a stepped mret or sret changes.

## Documents to change with the fix

HDS (64-bit) Section 14.9 and DEC-049, and the file table of the RV32 HDS: they say that the arbiter waits for `ready_i` after a withdrawal.

## Verification after approval

1. Fail before, pass after: t_rv32d_cvl_fencei_younger_load, t_rv32d_cvl_fencei_storm, t_rv32d_cvl_probe_race (BUG-034), t_rv32d_cvc_debug_xret (BUG-033).
2. Lint of the rv32, rv64, pipe32 and pipe64 branches: no new message.
3. Campaign regression, 63 tests, on profiles 0, 1 and 2; coverage measured again.
4. No 64-bit or pipe simulation is in this campaign.

## Trial on copied RTL, RV32, 2 harts, profile 0, seed 1

| Check | Present RTL | Trial RTL |
|---|---|---|
| The three FENCE.I tests | FAIL, watchdog (`20261226_cvl_p0_a1`) | PASS |
| t_rv32d_cvc_debug_xret | FAIL (`20261226_cvc_p0_a1`) | PASS |
| All 63 tests | 59 PASS, the 4 tests above FAIL | 63 PASS (`trial_results.txt`) |

Observation on the present RTL (`observation/obs_present_rtl.txt`): in all four hangs the arbiter holds port 1, only port 3 requests, and the grant and ready are 0 for 2000 clocks.

Lint of the trial copy, four branches: 0 errors, and no new message from the changed code. New messages come only from the file names of the copies, plus one SYNCASYNCNET message on rv32 and rv64 that earlier trial copies also printed and the product RTL did not.

Not run on the trial RTL: profiles 1 and 2, other seeds, 4 harts, 64-bit and pipe simulation, the test of BUG-001b (ASID-BACK, pipe profile), synthesis.

## Lint of the product RTL after the fix, 2026-12-26

| Branch | Errors | Difference to `lint_before_*` |
|---|---|---|
| pipe32, pipe64 | 0 | none |
| rv32, rv64 | 0 | one more message, SYNCASYNCNET on the tile reset |

The message is old and not caused by this fix. It names `cva6.sv` and `hpdcache_memctrl.sv`, which this work did not change, and it is in the logs of the RTL before the BUG-024 fix (`../BUG-024/lint_before_rv32.log`) and before the BUG-002 fix. Verilator did not print it only for the RTL state between the two fixes, which is the baseline here. Why it was missing there is not known.

Lint matrix 5 of 5 and port audit 7 of 7 checks PASS: `runs/20261226_bug034_static`.

## Check that BUG-001b does not return, 2026-12-26

ASID-BACK, the original test of BUG-001b, passes on the pipe profile (`pipe_check/asid_back_present.log`). The same test also passes on a scratch build with the original arbiter (`pipe_check/asid_back_original_arbiter.log`). It no longer reaches the case, so its PASS is no evidence. No simulation test in either campaign is known to detect BUG-001b.

The evidence is a formal proof of the arbiter alone, without constraints on the requests or on ready (`formal/run_formal.py`, engine PDR, unbounded, N = 2, 3 and 5; the core arbiter has 5 ports here):

| Property | Original | After BUG-001b | Present |
|---|---|---|---|
| Only an active request is granted (BUG-001b) | FAIL | PASS | PASS |
| While a request is active, one is granted (BUG-034) | PASS | FAIL | PASS |
| At most one grant | PASS | PASS | PASS |
| A grant not yet accepted stays while its request stays | PASS | PASS | PASS |

A cover run reaches the withdrawal of a held request in all three versions. Not proven: other values of N (replay table and flush unit instances), and the behavior of the logic around the arbiter.

## Regression of the product RTL

63 of 63 PASS on profiles 0, 1 and 2, seed 1; run IDs are in the bug report. Pipe profile, 32-bit, PIPE 0: 13 of 13 PASS. Not run: 4 harts, 64-bit simulation, synthesis.
