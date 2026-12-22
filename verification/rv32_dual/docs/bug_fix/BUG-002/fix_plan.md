# BUG-002 fix plan - forward references in the design RTL

| Item | Value |
|---|---|
| Bug | BUG-002, `verification/rv32_dual/docs/bug_report.md` |
| Decision | Fix RTL (project owner, chat, 2026-12-23) |
| Author | AI agent Claude Opus 5.5 (claude-opus-5-5); plan for engineer approval (R-009) |
| Work folder | `verification/rv32_dual/docs/bug_fix/BUG-002/` |

## 1. Root cause

A signal is referenced before the line that declares it in the same module scope. IEEE 1800-2023 Section 6.5 requires the declaration first. Verilator 5.053 resolved the name module-wide; Verilator 5.055 rejects it as `USEBEFOREDECL` (error). Behaviour in the accepting tool equals the behaviour after the declaration is moved, because every referenced name already resolved to the one later declaration (no implicit net of a different width: all reads and port connections are to the declared signal).

Reproduction on the unmodified RTL (ledger `runs.json`, test `elab_strict`, FAIL in every branch):

| Branch | Filelist | USEBEFOREDECL errors | Run ID |
|---|---|---|---|
| rv32 | `rtl/rv32_profile/filelist_rv32.f` | 24 | elab_before_rv32 |
| rv64 | `rtl/non_coherence_cluster/filelist.f` | 24 | elab_before_rv64 |
| pipe64 | `rtl/pipe_profile/filelist_pipe.f` | 27 | elab_before_pipe64 |
| pipe32 | `rtl/pipe_profile/filelist_pipe_rv32.f` | 27 | elab_before_pipe32 |

## 2. Minimal change - move a declaration (or one assign) above the first use; no expression, width or name changes

| # | File | Signal(s) | First use | Declaration | Change |
|---|---|---|---|---|---|
| 1 | `rtl/common/modified/cva6/core/cva6.sv` | debug_mode | 497 | 742 | move `logic debug_mode;` to after line 493 |
| 2 | same | dcache_flush_ack_cache_ctrl | 651, 663 | 802 | move `logic dcache_flush_ack_cache_ctrl;` to after line 648 |
| 3 | `rtl/common/modified/cva6/core/commit_stage.sv` | cmo_complete_q, cmo_error_q, cmo_eligible | 173, 177 | 183, 184 | move lines 183-184 (`logic cmo_busy_q, cmo_complete_q, cmo_error_q, cmo_offer_q;`, `logic cmo_eligible;`) to before line 172 |
| 4 | `rtl/common/modified/cva6/core/store_unit.sv` | amo_op_q, st_vaddr_q | 143-144 | 165, 162 | move the `assign result_o = ...` statement and its 2 comment lines (141-144) to after the declaration block (after line 166, `cbo_t cbo_op_d, cbo_op_q;`) |
| 5 | `rtl/common/modified/hpdcache/rtl/src/hpdcache_ctrl.sv` | st2_flush_alloc_nline_q | 415 | 426 | move `hpdcache_nline_t st2_flush_alloc_nline_q;` to before line 403 (start of the DEC-036/A-03 block) |
| 6 | `rtl/common/modified/axi_llc/src/axi_llc_top.sv` | wb_tag_commit, wb_tag_error | 700, 701 | 735, 736 | move lines 735-736 to before line 688 (`axi_llc_hit_miss #(`) |
| 7 | `rtl/common/modified/axi_llc/src/hit_miss_detect/axi_llc_tag_store.sv` | maint_finish, maint_pending_q, maint_index_q, maint_result_q (11 uses) | 200-226 | 312-317 | move the six declaration lines 312-317 to before line 196; the assigns at 318-320 stay |
| 8 | `rtl/common/modified/axi_llc_locked/axi/src/axi_demux_simple.sv` | selected_b_valid | 284 | 289 | move `logic selected_b_valid;` to before line 269 |
| 9 | same | selected_r_valid | 405 | 410 | move `logic selected_r_valid;` to before line 390 |
| 10 | `rtl/pipe_profile/common/modified/cva6/core/cva6.sv` (pipe fork) | debug_mode, dcache_flush_ack_cache_ctrl | 555; 709, 721 | 800; 865 | same as rows 1-2 |
| 11 | `rtl/pipe_profile/common/modified/cva6/core/cva6_mmu/cva6_mmu.sv` (pipe only) | w_va_q | 956, 957, 963 | 980 | move `logic [CVA6Cfg.VLEN-3:0] w_va_q;` to after line 933 (same module scope, before `gen_g18_cmp`) |

Rows 10-11 come from the similar-bug sweep (section 5) and are proposed as part of this fix.

## 3. Touched signals and cross-reference

`xref_rtl_common_modified.txt` and `xref_rtl_pipe_profile_common_modified.txt` list every declaration, assignment, read and connection. Each signal has exactly one declaration in its module (axi_llc_top.sv:450 declares a different `maint_pending_q` in another module). No signal is inside a parameter-dependent generate branch except `w_va_q`, whose readers are in both arms of `gen_g18_cmp` / `gen_g18_cmp_off`; the declaration moves to the enclosing scope, visible to both.

## 4. Side effects and risk

| Effect | Risk | Mitigation |
|---|---|---|
| Name resolution unchanged; no logic, width or reset change | Low | strict elaboration in 4 branches; lint-diff in 4 branches (no new warning); RV32 build and simulation smoke |
| Line numbers shift inside the moved ranges of 9 files | Low | `rtl/rv32_profile/lint/rv32_upstream_waivers.vlt` waives by line. Two patterns match edited files: `*cva6.sv` line 1394 and `*cva6_mmu.sv` line 408. Every move takes a line from later in the file to earlier, so lines after the original position keep their number (1394 > 802 and 865) and lines before the insertion point are unchanged (408 < 933). Verified again by lint-diff (a stale waiver would show as a NEW warning) |
| Sealed packages `verification/p1|p2|sim/dut/source` and archived `verification/*/reports/**` snapshots hold old copies | None for this fix | not modified: they are frozen evidence of earlier baselines (R-011 applies to live copies; there are none for rows 1-9 outside `rtl/common/modified`) |

## 5. Similar-bug sweep (R-008)

The sweep is the tool itself, run strict on every live profile branch (`elab_before_*.json`), plus `similar` for the assign pattern (`similar_assign_forward.txt`, 1 hit = row 1).

| Hit | Outcome |
|---|---|
| pipe fork `cva6.sv` 555/709/721, `cva6_mmu.sv` 956/957/963 | proposed in this fix (rows 10-11) |
| `rtl/coherence_fix/hpdcache/hpdcache_ctrl.sv` (use 393, decl 404) and `rtl/coherence_fix/pre_merge/hpdcache/hpdcache_ctrl.sv` (389/400) | not in this fix: coherence_fix variants used only by `verification/coherence_fix/*` flows; recorded as new bug BUG-006, Pending |

## 6. Requirement clauses (R-007)

| Clause | Verdict |
|---|---|
| IEEE 1800-2023 6.5: declare before reference | covered by rows 1-11 |
| REQ-XL-014 / CK-LNT-01..04: elaboration + lint clean on six configurations | elaboration part covered; the lint part stays open in BUG-004 (warning set decided: `-Wall -Wno-style`) |
| Same RTL in the 64-bit and pipe profiles | covered: strict elaboration and lint-diff in rv64, pipe64, pipe32 |

## 7. Specification and README impact

None: no behaviour, port, parameter or register changes. Bug report BUG-002 Evidence, Resolution and Status are updated; `scripts/run_dut.py` keeps `-Wwarn-USEBEFOREDECL` until this fix is committed, then the line is removed (it would hide a regression).

## 8. Testcases (at most five, R-013)

| # | Testcase | Configurations | Purpose |
|---|---|---|---|
| 1 | elab_strict (`elab_branch.py`) | rv32, rv64, pipe64, pipe32 | fail-before / pass-after pair (R-014) |
| 2 | RV32 build (`scripts/run_dut.py build --profile 0`, without the demotion) | CFG-RV32-2-P0 | the original reproduction of BUG-002 |
| 3 | t_rv32d_smoke | CFG-RV32-2-P0, seed 1 | simulation unchanged after the edit (passed before: `runs/20261223_040608_p0`) |
| 4 | t_rv32d_boot_identity | CFG-RV32-2-P0, seed 1 | as above (`runs/20261223_smoke_p0`) |
| 5 | t_rv32d_elab_port_audit | CFG-RV32-2-P0 | interface and package unchanged |

Not run: 64-bit and pipe simulations (their runners name tools under `C:/Users/PC/Tools`); those branches are covered by elaboration and lint-diff only.

## 9. Files to change

Rows 1-11: the 9 RTL files above. Bug report. `scripts/run_dut.py` (remove the BUG-002 demotion line after the fix passes). New `BUG-006` entry in the bug report.
