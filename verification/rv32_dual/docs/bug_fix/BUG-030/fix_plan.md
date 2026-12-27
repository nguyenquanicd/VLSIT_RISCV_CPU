# BUG-030 and BUG-031 fix plan - reload of an evicted own line, and MXR on a TLB hit

| Item | Value |
|---|---|
| Bugs | BUG-030 (Critical), BUG-031 (Medium), `docs/bug_report.md` |
| Decision | Approved by the owner in chat, 2026-12-25; applied with `apply_fix.py` |
| Author | AI agent Claude Opus 5.6 (claude-opus-5-6), 2026-12-24 |

## Part 1: BUG-030

**Root cause.** REQ-MEM-008 lets the directory keep an entry after a dirty L1 eviction. When the same hart loads the line again, `m_vlsit_riscv_coh_fabric.sv:1238` copies the recorded state M into the grant. The HPDcache accepts only S or E for a load and reports an error, which the hart takes as cause 5.

**This is a regression.** The fabric line is older, but before commit `514147f` every load after a store wrongly asked for M, so M was accepted. The BUG-008 line in that commit is correct and exposed this path.

**Change.** Same edit in two files: when the only recorded holder is the requester and the recorded state is M, grant and record E. The requester missed, so it has no copy, and the LLC holds the current data after the eviction.

| File | Line |
|---|---|
| `rtl/common/vlsit/coherence/m_vlsit_riscv_coh_fabric.sv` | 1238 |
| `rtl/pipe_profile/common/vlsit/coherence/m_vlsit_riscv_coh_fabric.sv` | 1366 |

**Rejected options.** Accept M in the miss handler: the clean refill would be installed as dirty and cause an extra writeback. Revert the BUG-008 line: loads would take M ownership again.

**Similar code.** `:1228` returns the recorded state for a FENCE.I transaction with other holders; it is not a load grant: no defect. `rtl/coherence_fix/**` uses the HPDcache from before `514147f` and does not show the symptom; its fabric has the same line and stays unchanged unless the owner asks for it.

**Risk.** Medium. The directory records E while the hart may later hold M; this is the existing E-to-M case (REQ-MEM-001).

## Part 2: BUG-031

**Root cause.** `cva6_mmu.sv:670` tests U/SUM and the address form on a DTLB hit of a load, but not R or X with MXR. The walk tests them only once.

**Change.** Add the read-permission test of the walk (R, or X with MXR, VMXR or HLVX) to the load-hit condition.

| File | Line |
|---|---|
| `rtl/common/modified/cva6/core/cva6_mmu/cva6_mmu.sv` | 148, 565, 670 |
| `rtl/pipe_profile/common/modified/cva6/core/cva6_mmu/cva6_mmu.sv` | 762 and the matching declarations |

**Similar code.** Stores test W and D on a hit: no defect. The upstream copy in `rtl/common/third_party` is a reference source and stays unchanged.

**Risk.** Low for function. One more term in the load exception path; its timing is not measured.

## Trial on copied RTL, RV32, 2 harts, profile 0

| Build | Result |
|---|---|
| Present RTL (`runs/20261224_covF_p0_a1`) | 34 of 39 pass; t_rv32d_evicted_owner and t_rv32d_swp_mmu fail on BUG-030 |
| Present RTL without the BUG-008 line | t_rv32d_evicted_owner passes: the regression is confirmed |
| Part 1 | t_rv32d_evicted_owner passes, no refused grant; t_rv32d_swp_mmu fails only on BUG-031 |
| Part 1 and part 2 | 36 of 39 pass; the other three fail only on BUG-024, 025, 026, 027 and 029 |

The trial is not closing evidence: the runs must be repeated on the committed RTL.

## Verification after approval

1. `t_rv32d_evicted_owner` and `t_rv32d_swp_mmu`: fail before, pass after.
2. `t_rv32d_dir_capacity`, `t_rv32d_mesi_random_litmus`, `t_rv32d_coh_cmo_amo_stress`.
3. Elaboration and lint of the rv32, rv64, pipe32 and pipe64 branches: no new message.
4. Campaign regression on profiles 0, 1 and 2.
5. The 64-bit and pipe profiles have no simulation in this campaign, so their behaviour stays unverified beyond step 3.
