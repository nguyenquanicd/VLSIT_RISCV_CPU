# BUG-010 and BUG-004 fix plan - precise error of uncached stores, remaining lint warnings

| Item | Value |
|---|---|
| Bugs | BUG-010, BUG-004 in `verification/rv32_dual/docs/bug_report.md` |
| Decision | Approved by the project owner in chat, 2026-12-23: `Fix RTL` for BUG-010 and the waivers of BUG-004. Commits `514147f` (RTL) and `8816ed1` (waivers). Results: Resolution rows of the bug report |
| Author | AI agent Claude Opus 5.6 (claude-opus-5-6), 2026-12-23 |

## 1. Root cause (BUG-010)

A plain store retires when it moves from the speculative queue to the commit queue of the store buffer. The cache adapter sends it without asking for a response (`cva6_hpdcache_if_adapter.sv:287-290`), and `hpdcache_uncached.sv` drops the B error. When the error arrives, no instruction is left to trap.

The answer to Q-G0-06 (option A, 2026-11-27) asks for a precise store/AMO access fault, cause 7.

## 2. Change: an uncached store retires after its response

Three files in `rtl/common/modified/cva6/core/`, no new port. Exact text: `proposed.diff`; applied by `apply_fix.py --in-place`.

| File | Change |
|---|---|
| `store_buffer.sv` | A store outside the cacheable regions stays in the speculative queue. `commit_i` starts the request, `commit_ready_o` rises only after an error-free response. Two new assertions |
| `commit_stage.sv` | The store waits at the commit head once older stores have drained. An error gives cause 7 with mtval = virtual address. An issued store cannot be flushed before its response, as for atomics today |
| `cva6_hpdcache_if_adapter.sv` | Asks for a response on uncached stores and passes the error on. Lines up to 355 keep their numbers because lint waivers name them |

Cached stores are not changed.

## 3. Side effects and risk

| Effect | Risk | Mitigation |
|---|---|---|
| Every MMIO or uncached store holds its hart until B | Medium: slower device writes | Stress program with mostly uncached stores: 58322 cycles against 57009 (+2.3 %, and the new figure includes 7 more traps) |
| A device that never answers a store now stops the hart at that store | Medium | The uncached handler of the cache already blocks on that response today |
| Shared by the 64-bit and pipe profiles | Medium | Four branches elaborate; no 64-bit or pipe simulation exists in this campaign |
| Commit timing: cacheability check of the head address in the commit and store-buffer logic | Medium | Not measured; needs synthesis |

Not solved by this change: a cacheable store whose line refill fails still reports nothing to the hart. No test covers it; the HDS does not define it.

## 4. BUG-004: 12 waiver lines

The 17 warnings that remain in each configuration are on 12 lines. Reading the source shows no functional error.

| Rule | File: lines | Reason |
|---|---|---|
| SELRANGE | `cva6_shared_tlb.sv`: 229, 231, 232, 233 | hypervisor or first-level arm, not selected by constants |
| SELRANGE | `cva6_tlb.sv`: 161 | first-level term replaced by constant 1 |
| SELRANGE | `instr_queue.sv`: 393, 458; `ex_stage.sv`: 338, 339, 554 | inside `if (SuperscalarEn)`, which is 0 |
| MISINDENT | `fpnew_pkg.sv`: 484, 502 | indentation only; the return after the loop is intended |

With these lines on a copy of the waiver file: 0 warnings on 2-hart P0 and 4-hart P2 (`-Wall -Wno-style`). In pipe32 they hide only the same sites. CK-LNT-05 stays open until an engineer records the waiver review (`docs/02_env/waiver_review.json`).

## 5. Trial result (copies outside the repository; not closing evidence)

| Check | RTL now | Trial |
|---|---|---|
| 28 tests, P0 | 26 | 28 |
| 28 tests, P1 / P2 | 26 / 26 | 28 / 28 |
| Stress (`trial_stress.py`): uncached, cached, sub-word and compressed stores, AMO, 19 interrupts, 7 store errors on both ports | P0: 0 of 3 seeds PASS | 36 of 36 PASS (12 seeds on each profile) |
| Litmus, 12 seeds on each profile | 24 of 24 on each profile | 36 of 36 PASS |
| Elaboration and lint, rv32 / rv64 / pipe64 / pipe32 | - | 0 errors; one existing UNUSEDSIGNAL message changes its bit range |

## 6. Verification after approval

1. Apply, elaborate the four branches, lint-diff, rebuild P0, P1 and P2.
2. Run all 28 tests on each profile. Closing pairs: t_rv32d_mmio_error and t_rv32d_region_routing, P0, seed 1. They also close BUG-009.
3. Run the stress and the litmus seed sweep on the real builds; run the lint matrix on six configurations.

## 7. Alternatives

| Option | Effect |
|---|---|
| A. This change (recommended) | Matches the Q-G0-06 answer |
| B. Keep posted stores, report through the fault record and `o_int_fault` | Not precise; new record format and a changed Q-G0-06 answer |
| C. Keep posted stores, document it | No RTL change; device errors stay invisible to software; Q-G0-06 answer becomes B |
