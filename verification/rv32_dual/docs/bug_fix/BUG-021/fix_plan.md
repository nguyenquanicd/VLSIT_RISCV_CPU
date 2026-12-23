# BUG-021 fix plan - deadlock when two harts store to the same Shared line

| Item | Value |
|---|---|
| Bug | BUG-021 in `verification/rv32_dual/docs/bug_report.md` |
| Decision | Approved by the project owner in chat, 2026-12-23: `Fix RTL`. Applied by `apply_fix.py`; commit `514147f`. Results: Resolution row of the bug report |
| Author | AI agent Claude Opus 5.6 (claude-opus-5-6), 2026-12-23 |

## 1. Root cause

1. Harts 0 and 1 hold the line in S and both store to it. A store hit on S invalidates the local copy, replays, and becomes a write miss (`hpdcache_ctrl_pe.sv:1236-1254`).
2. Both caches request M. The CCU accepts one request, here from hart 1, and sends PREPARE to hart 0.
3. Hart 0 has a miss pending on this line, so `hpdcache_miss_handler.sv:678-683` answers "busy" and the tile adapter holds the probe.
4. The CCU keeps a second request for a line out while the first is active (`m_vlsit_riscv_coh_txn_table.sv`, `w_alloc_line_busy`). Hart 0 never gets its grant, and hart 1 never gets its probe answer.

The exception that lets a probe pass while the request has no grant exists only for atomic upgrades (`mshr_alloc_probe_shared_q`).

The defect is older than BUG-008. Before the BUG-008 fix, loads after a store miss took M, so two harts rarely shared a line. The BUG-008 fix must not be committed without this one.

## 2. Minimal change (1 line, line count unchanged)

`rtl/common/modified/hpdcache/rtl/src/hpdcache_miss_handler.sv:680`

| Before | After |
|---|---|
| `!(mshr_alloc_probe_shared_q &&` | `!(  // BUG-021: any request that has no grant yet, not only an atomic upgrade` |

The two conditions that follow stay: same line, and miss FSM in OWN_REQ or OWN_WAIT. The line count must stay the same because a lint waiver names line 841 of this file.

`probe_upgrade_pending_o` (`:685`) stays limited to atomic upgrades. For a normal miss the way holds only the victim tag, so the probe must see I.

## 3. Side effects and risk

| Effect | Risk | Mitigation |
|---|---|---|
| A probe can pass while a load or store miss waits for its grant | Medium: a probe that passed after the grant would lose an invalidation | The CCU releases a transaction only after the tile adapter has taken the grant, and a new probe needs several clocks of directory lookup. This is from reading the RTL; no assertion proves it |
| Shared by the RV32, 64-bit and pipe profiles | Medium | Elaboration and lint-diff in the four branches. No 64-bit or pipe simulation is available in this campaign |
| Performance | Low | Probes wait less |

## 4. Trial result (copies outside the repository; not closing evidence)

| Check | RTL now (BUG-008/009 fixed) | Trial |
|---|---|---|
| Litmus, hanging seeds, P0 / P1 / P2 | 7, 6, 9 of 12 | 0, 0, 0 of 24 |
| Litmus, data verdict of the evaluator | - | PASS on all 72 runs |
| 28 tests, P0 / P1 / P2 | 26, 25, 26 | 26, 26, 26; the 2 failures are BUG-010 |
| 5 other coherence tests, 8 seeds each | P0: 40 of 40 PASS | 120 of 120 PASS |

RTL before BUG-008 (P0): 0 of 12 litmus seeds hang.

## 5. Similar-bug sweep

| Hit | Outcome |
|---|---|
| `rtl/coherence_fix/frozen_ca3f3e5/hpdcache_miss_handler.sv:675` | same defect; left as it is, frozen reproduction snapshot |
| Load miss on a line the CCU still lists for this hart | same wait condition; covered by the same change |

## 6. Verification after approval

1. Elaboration and lint-diff in rv32, rv64, pipe64 and pipe32.
2. Rebuild and run all 28 tests on P0, P1 and P2 as campaign runs. The closing pair is t_rv32d_mesi_random_litmus on P1, seed 1.
3. Repeat the seed sweep (24 litmus seeds per profile) on the real RTL.

Not covered: 4 harts, 64-bit and pipe simulation, formal proof.

## 7. Alternatives

| Option | Effect |
|---|---|
| A. This change (recommended) | Fixes the deadlock and keeps BUG-008 fixed |
| B. Revert the BUG-008 fix | Hides the deadlock again; CK-CBM-05 fails and loads keep taking M |
