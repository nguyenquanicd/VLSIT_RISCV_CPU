# VLSIT RISC-V RV32 cluster (CFG-RV32-2) - Bug Report

| Item | Value |
|---|---|
| Document | `verification/rv32_dual/docs/bug_report.md` |
| IP | VLSIT RISC-V RV32 dual-CPU cluster, top `m_vlsit_riscv_cluster_axi_top`, CFG-RV32-2 (2 harts); RTL baseline: repository commit `c80a1de` plus the uncommitted `${VLSIT_RISCV_ROOT}` filelist conversion of 2026-12-22 |
| Version | 5 |
| Date | 2026-12-23 |
| Status | Analysis for engineering decision. No row is decided until an engineer fills the Engineer Confirmation column. |
| Author | AI agent Claude Opus 5.5 (claude-opus-5-5), AI-generated (R-117) |
| Companion documents | `docs/00_plan/verification_plan.md`, `docs/00_plan/vplan.csv`, `tests/testlist.yaml`, `docs/02_env/` run records |

**How to read this report.** This is the only list of defects of the IP (R-310): every defect found by a test, a checker, a review or a tool run is here, and the design verification specification and the verification report refer to it by bug ID. Each bug has one table (R-311). The analysis columns are filled by the author; the last four rows (`Engineer Confirmation`, `Engineer`, `Date`, `Resolution`) are filled only by the engineer who decides (R-312). The author writes `Pending` and leaves the other three empty.

Allowed `Engineer Confirmation` values: `Pending` (author), `Fix RTL`, `Update document`, `Ignore (waive)`, `Need more info`.

Allowed `Classification` values: `RTL defect`, `Specification defect`, `Specification ambiguity`, `Testbench defect`, `Tool or flow issue`, `Not a defect`.

Allowed `Status` values: `Open`, `Fixed - awaiting regression`, `Closed`.

---

## 1. Index

| Bug ID | Title | Severity | Classification | Proposed action | Engineer Confirmation | Status |
|---|---|---|---|---|---|---|
| BUG-001 | AXI4-Lite manager BFM uses `pc` before its declaration | Low | Testbench defect | Update document | Pending | Fixed - awaiting regression |
| BUG-002 | Design RTL references 24 signals before their declaration; fatal under Verilator 5.055 | Medium | Tool or flow issue | Fix RTL | Fix RTL | Fixed - awaiting regression |
| BUG-006 | coherence_fix RTL variants keep the BUG-002 forward reference in hpdcache_ctrl.sv | Low | RTL defect | Fix RTL | Pending | Open |
| BUG-003 | Static runner treated Verilator exit code as the only elaboration rejection (false CK-ELB-05 fail) | Low | Testbench defect | Update document | Pending | Fixed - awaiting regression |
| BUG-004 | RTL lint is not clean under -Wall on any of the six configurations | Medium | Specification ambiguity | Update document | Update document | Open |
| BUG-005 | Lint waiver file and its justification table disagree; no recorded review of the 68 waivers | Low | Specification defect | Update document | Update document | Open |

## 2. Summary

| Item | Count |
|---|---|
| Bugs | 6 |
| Critical | 0 |
| High | 0 |
| Medium | 2 |
| Low | 4 |
| Pending confirmation | 3 |
| Engineer confirmed | 3 |
| Closed | 0 |

---

## 3. Bugs

### BUG-001 AXI4-Lite manager BFM uses `pc` before its declaration

| Field | Value |
|---|---|
| ID | BUG-001 |
| Title | `bfm_axil_mgr` references signal `pc` in a continuous assignment before the line that declares it |
| Level | tool |
| Found by | Verilator 5.055 lint (`scripts/lint_env.sh`, rule `USEBEFOREDECL`) after the tool update from 5.053 to 5.055 on 2026-12-22 |
| Testcase | Not a testcase: environment lint of `tb/tb_top.sv` and every SV component (part 1 of `scripts/lint_env.sh`) |
| Seed | not random |
| Log | `C:/AIUsage/sessions/2026-12-22_vlsit-riscv-filelist-paths/logs/lint_env_v5055.log` (first `%Error` line: `env/bfm\bfm_axil_mgr.sv:27:25`) |
| Reproduction | From `verification/rv32_dual`: `VERILATOR_ROOT=C:/Tools/oss-cad-suite/share/verilator VERILATOR_BIN=C:/Tools/oss-cad-suite/bin/verilator_bin.exe bash scripts/lint_env.sh C:/AIUsage/sessions/2026-12-22_vlsit-riscv-filelist-paths/logs/lint_env_v5055.log` on the file before the fix |
| Symptom | `%Error-USEBEFOREDECL: env/bfm\bfm_axil_mgr.sv:27:25: Reference to signal 'pc' before its declaration (IEEE 1800-2023 6.5)`; lint part 1 exit 1, overall exit 1. Verilator 5.053 (`docs/02_env/lint_env.log`) did not report it |
| Expected | IEEE 1800-2023 Section 6.5: a net or variable is declared before it is referenced in the module body |
| Root-cause analysis | `env/bfm/bfm_axil_mgr.sv:27` held `assign ops_done = 32'(pc);` while `pc` is declared at `env/bfm/bfm_axil_mgr.sv:33` (`int n_ops, pc, ...`). Verilator 5.053 accepted the forward reference; 5.055 enforces Section 6.5 as an error. The behaviour of the BFM is unchanged by the order: `ops_done` mirrors `pc` in both cases |
| Evidence | Lint log above; after moving the assignment below the declaration (`env/bfm/bfm_axil_mgr.sv:33`), `C:/AIUsage/sessions/2026-12-22_vlsit-riscv-filelist-paths/logs/lint_env_v5055_after_fix.log` reports 0 warnings, 0 errors, overall exit 0 |
| Classification | Testbench defect |
| Confidence | FACT (shown by the two lint runs) |
| Severity | Low: blocks the build with Verilator 5.055; no change of BFM behaviour, so no earlier evidence is affected (no simulation had run) |
| Proposed action | Update document: keep the one-line testbench reorder already applied in `env/bfm/bfm_axil_mgr.sv` (assignment moved after the declaration, comment `BUG-001`), and record Verilator 5.055 as the campaign tool baseline in `README.md` and `docs/02_env/`. Fail before / pass after: `scripts/lint_env.sh` part 1, exit 1 before, exit 0 after. The engineer may choose another resolution |
| Conclusion | A declaration-order error in the AXI4-Lite manager BFM became fatal with Verilator 5.055. The author reordered one line; the engineer is asked to confirm the change and the tool-version update |
| Engineer Confirmation | Pending |
| Engineer |  |
| Date |  |
| Resolution |  |
| Status | Fixed - awaiting regression |

### BUG-002 Design RTL references 24 signals before their declaration

| Field | Value |
|---|---|
| ID | BUG-002 |
| Title | 24 forward references to signals in the design RTL (IEEE 1800-2023 Section 6.5) stop the CFG-RV32-2 build under Verilator 5.055 |
| Level | tool |
| Found by | Verilator 5.055 elaboration of `tb_top` with `rtl/rv32_profile/filelist_rv32.f` (`scripts/run_dut.py build --profile 0`), rule `USEBEFOREDECL` |
| Testcase | Not a testcase: pilot build of CFG-RV32-2 profile 0 |
| Seed | not random |
| Log | `C:/AIUsage/sessions/2026-12-22_vlsit-riscv-filelist-paths/logs/pilot_build_p0_attempt1_verilate.log:15` (first of 24 `%Error-USEBEFOREDECL` lines, then `%Error: Exiting due to 24 error(s)`) |
| Reproduction | From `verification/rv32_dual`: `python scripts/run_dut.py build --profile 0 --jobs 2` with the `-Wwarn-USEBEFOREDECL` line removed from `scripts/run_dut.py` |
| Symptom | Verilate exit 1 after 17 s. Errors per file: `rtl/common/modified/axi_llc/src/hit_miss_detect/axi_llc_tag_store.sv` 11, `rtl/common/modified/cva6/core/commit_stage.sv` 3 (first at line 173), `rtl/common/modified/cva6/core/cva6.sv` 3 (first at line 497), `rtl/common/modified/axi_llc/src/axi_llc_top.sv` 2 (first at line 701), `rtl/common/modified/axi_llc_locked/axi/src/axi_demux_simple.sv` 2 (lines 284, 405), `rtl/common/modified/cva6/core/store_unit.sv` 2 (lines 143, 144), `rtl/common/modified/hpdcache/rtl/src/hpdcache_ctrl.sv` 1 (line 415) |
| Expected | IEEE 1800-2023 Section 6.5: a net or variable is declared before it is referenced. The plan's tool baseline is Verilator 5.053 (`docs/00_plan/verification_plan.md:405`), which accepted these references |
| Root-cause analysis | The listed RTL lines use a signal whose declaration appears later in the same module (for example `rtl/common/modified/cva6/core/cva6.sv:497` uses `debug_mode`). Verilator 5.055 reports this as an error, 5.053 did not. Whether other tools (commercial simulators, synthesis) accept it was not checked. The verification flow does not edit RTL |
| Evidence | Log above. Fix work folder `docs/bug_fix/BUG-002/`: `fix_plan.md` (approved 2026-12-23), `apply_fix.py`, cross-references `xref_*.txt`, ledger `runs.json` (`runs check`: PASS, 5 testcases, 5 before/after pairs). Strict elaboration (`elab_branch.py`): before FAIL with 24/24/27/27 USEBEFOREDECL errors (rv32/rv64/pipe64/pipe32, `elab_before_*.json`), after exit 0 with none (`elab_after_*.json`). `lint-diff` in the four branches: 0 added warnings, 24/24/27/27 fixed (`lint_diff_*.txt`). RV32 build without the demotion: `pilot_build_p0_attempt1` FAIL, `build_p0_after_bug002` PASS. `runs/20261223_bug002_after/`: t_rv32d_smoke and t_rv32d_boot_identity PASS with NDJSON logs, CPU traces and `wave.vcd` byte-identical to the runs before the fix; t_rv32d_elab_port_audit PASS 7/7 |
| Classification | Tool or flow issue |
| Confidence | FACT for the occurrences and the tool difference; INFERENCE that behaviour is unaffected (Verilator resolves the names module-wide in both versions) |
| Severity | Medium: blocks every build with Verilator 5.055 or later; a portability risk for other tools; no functional effect shown |
| Proposed action | Need more info: the engineer chooses between (a) fixing the declaration order in the 7 RTL files (Fix RTL, through the RTL owner), (b) keeping the flow option `-Wwarn-USEBEFOREDECL` as a reviewed waiver, or (c) pinning Verilator 5.053. Fail before / pass after: the pilot build without the option, exit 1 before, exit 0 after |
| Conclusion | The design RTL has 24 forward references that newer Verilator rejects. The pilot continues with the rule demoted to a warning; the engineer decides the permanent resolution |
| Engineer Confirmation | Fix RTL |
| Engineer | Project owner (user), chat decision |
| Date | 2026-12-23 |
| Resolution | Recorded by the AI agent from the owner's Fix RTL decision, for engineer confirmation: 11 declaration moves in 9 files (7 in `rtl/common/modified`, plus the pipe fork `rtl/pipe_profile/common/modified/cva6/core/cva6.sv` and `cva6_mmu/cva6_mmu.sv` found by the similar-bug sweep); every hunk is a pure move. Fail-before/pass-after pair: elab_before_rv32 FAIL -> elab_after_rv32 PASS (same for rv64, pipe64, pipe32); pilot_build_p0_attempt1 FAIL -> build_p0_after_bug002 PASS. `scripts/run_dut.py` no longer demotes USEBEFOREDECL. Same pattern in the coherence_fix variants: BUG-006. Commit: not yet made (awaiting the owner's approval) |
| Status | Fixed - awaiting regression |

---

### BUG-003 Static runner treated the exit code as the only elaboration rejection

| Field | Value |
|---|---|
| ID | BUG-003 |
| Title | `scripts/static/elab_port_audit.py` (first version) reported CK-ELB-05 as failed although the RTL rejected both illegal configurations |
| Level | tool |
| Found by | Author triage of the first `t_rv32d_elab_port_audit` run before reporting (R-243) |
| Testcase | t_rv32d_elab_port_audit, CFG-RV32-2-P0, check CK-ELB-05 |
| Seed | not random |
| Log | `runs/20261223_smoke_p0/t_rv32d_elab_port_audit/elab_cpu_num_3.log:1431` (`%Warning-USERERROR ... PARA_CPU_NUM must be 2 or 4`, exit 0) |
| Reproduction | From `verification/rv32_dual`: `python scripts/static/elab_port_audit.py --run-id 20261223_smoke_p0` with the first version of the runner, which required a nonzero exit (run kept) |
| Symptom | CK-ELB-05 `fail`: "cpu_num_3 accepted at elaboration (exit 0, no error); profile_3 accepted at elaboration (exit 0, no error)" (`runs/20261223_smoke_p0/t_rv32d_elab_port_audit/results.json`) |
| Expected | Plan CK-ELB-05 (`docs/00_plan/verification_plan.md:824`): PARA_CPU_NUM=3 and profile 3 are rejected at elaboration. The design does reject them: `rtl/non_coherence_cluster/m_vlsit_riscv_cluster_axi_top.sv:222` and `:225` call `$error` in a generate block |
| Root-cause analysis | Verilator reports an elaboration-time `$error` as `%Warning-USERERROR`; the runner passes `-Wno-fatal` to audit the interface despite BUG-002, so the run exits 0. The first runner used only the exit code (its CK-ELB-05 block, now replaced by the call at `scripts/static/elab_port_audit.py:131`). Fix: `env/scoreboards/chk_static.py:111` `elab_rejections`/`elab_rejected` count USERERROR/USERFATAL and `%Error` lines as a rejection and require the legal control (2, 0) to have none; qualified by five added cases in `scripts/static/selftest_static.py` (`docs/01_qualification/static_checkers_selftest.log`, 37 cases, PASS) |
| Evidence | Failing run kept at `runs/20261223_smoke_p0/t_rv32d_elab_port_audit/`; rerun `runs/20261223_smoke_p0_r2/t_rv32d_elab_port_audit/results.json`: CK-ELB-05 pass, `negative_elaboration` lists the USERERROR of each illegal configuration and none for the control |
| Classification | Testbench defect |
| Confidence | FACT (two runs and the RTL `$error` lines) |
| Severity | Low: false fail, caught before reporting; no false pass |
| Proposed action | Update document: keep the fixed checker; the engineer reviews `chk_static.py` and the self-test. Fail before / pass after: CK-ELB-05 in `runs/20261223_smoke_p0/t_rv32d_elab_port_audit` (fail) and `runs/20261223_smoke_p0_r2` (pass) |
| Conclusion | An author defect in the new runner, not in the RTL. The RTL rejects both illegal configurations as the plan requires |
| Engineer Confirmation | Pending |
| Engineer |  |
| Date |  |
| Resolution |  |
| Status | Fixed - awaiting regression |

---

### BUG-004 RTL lint is not clean under -Wall on any configuration

| Field | Value |
|---|---|
| ID | BUG-004 |
| Title | `verilator --lint-only -Wall` with `rtl/rv32_profile/lint/rv32_upstream_waivers.vlt` reports errors and warnings on all six configurations (CK-LNT-01..04) |
| Level | block |
| Found by | t_rv32d_elab_lint_matrix (`scripts/static/lint_matrix.py`), checker chk_lint |
| Testcase | t_rv32d_elab_lint_matrix, CFG-RV32-2-P0/P1/P2, CFG-RV32-4-P0/P1/P2 |
| Seed | not random |
| Log | `runs/20261223_smoke_p0_r2/t_rv32d_elab_lint_matrix/lint_CFG-RV32-2-P0.log:3427` (first `%Error-USEBEFOREDECL`) |
| Reproduction | From `verification/rv32_dual`: `python scripts/static/lint_matrix.py --run-id 20261223_smoke_p0_r2`; diagnostic view: the same with `--diag-bug002` |
| Symptom | Strict run: every configuration exit 1, 24 errors (BUG-002) and 855 warnings; elaboration stops at the errors, so the counts do not depend on the configuration. Diagnostic run with USEBEFOREDECL demoted (`runs/20261223_smoke_p0_r2/t_rv32d_elab_lint_matrix_diag_bug002/results.json`): 0 errors and 1496 to 1526 warnings per configuration. Main rules on CFG-RV32-2-P0: UNUSEDSIGNAL 470, PINCONNECTEMPTY 318, GENUNNAMED 263, TIMESCALEMOD 189, UNUSEDPARAM 118, DECLFILENAME 71, UNDRIVEN 36, USEBEFOREDECL 24, SELRANGE 15, PROCASSINIT 7; WIDTHTRUNC/WIDTHEXPAND 0 (all waived) |
| Expected | Plan CK-LNT-01..04 (`docs/00_plan/verification_plan.md:832-835`): "elaboration + lint clean (approved waivers only)". The plan does not define the warning set beyond `-Wall`, and the waiver file covers only width and range rules |
| Root-cause analysis | Most warnings are style and unused-signal categories in vendored CVA6, PULP and cvfpu code (for example 318 PINCONNECTEMPTY, 263 GENUNNAMED). Items that may matter functionally and need an owner's look: 36 UNDRIVEN (first: `rtl/common/third_party/cva6/core/id_stage.sv:105`, `rtl/common/modified/cvfpu/src/fpnew_opgroup_multifmt_slice.sv:97`) and 15 SELRANGE not covered by a waiver (`rtl/common/modified/cva6/core/cva6_mmu/cva6_shared_tlb.sv:231-233`, `rtl/common/third_party/cva6/core/frontend/instr_queue.sv:393`, `:458`, `rtl/common/modified/cva6/core/ex_stage.sv:554`); the waiver for `cva6_shared_tlb.sv` names line 246, not 231-233 |
| Evidence | Both result files above; per-configuration logs `lint_CFG-*.log` in each run folder |
| Classification | Specification ambiguity |
| Confidence | FACT for the counts; INFERENCE that most categories are style-only (not traced one by one) |
| Severity | Medium: CK-LNT-01..04 cannot pass as written; UNDRIVEN and unwaived SELRANGE items are unreviewed |
| Proposed action | Need more info: the engineer defines the lint rule set of CK-LNT (for example `-Wall` minus style categories, or `-Wno-style`), decides BUG-002, and has the RTL owner review the UNDRIVEN and SELRANGE items (fix or waive with reason). Fail before / pass after: CK-LNT-01..04 of `lint_matrix.py` |
| Conclusion | Lint is not clean under the plan's wording; the dominant cause is the undefined warning set on vendored code, plus BUG-002 and 51 items that need a design owner |
| Engineer Confirmation | Update document |
| Engineer | Project owner (user), chat decision |
| Date | 2026-12-23 |
| Resolution | Recorded by the AI agent from the owner's decision (warning set `-Wall -Wno-style`): applied to `docs/00_plan/verification_plan.md` (CK-LNT-01 row), `tests/t_rv32d_elab_lint_matrix.py` (software flow) and `scripts/static/lint_matrix.py`. Rerun after BUG-002 (`runs/20261223_bug002_after/t_rv32d_elab_lint_matrix/`): 0 errors and 206 warnings on each of the six configurations - TIMESCALEMOD 189 (lint runs without `--timescale`, the build uses `--timescale 1ns/1ps`), SELRANGE 15 (not waived; listed in Root-cause analysis), MISINDENT 2. Note: `-Wno-style` also hides UNDRIVEN (36 items) - the engineer may want `-Wwarn-UNDRIVEN` added. CK-LNT-01..04 still fail; open items: the TIMESCALEMOD handling and the 15 SELRANGE for the RTL owner |
| Status | Open |

---

### BUG-005 Lint waiver file and its justification table disagree; no recorded review

| Field | Value |
|---|---|
| ID | BUG-005 |
| Title | `rv32_upstream_waivers.vlt` waiver 3 has no matching justification row, and none of the 68 waivers has a recorded reviewer and date (CK-LNT-05) |
| Level | review |
| Found by | t_rv32d_elab_lint_matrix, check CK-LNT-05 (`chk_static.waivers_reviewed`) |
| Testcase | t_rv32d_elab_lint_matrix |
| Seed | not random |
| Log | `runs/20261223_smoke_p0_r2/t_rv32d_elab_lint_matrix/results.json:46` (CK-LNT-05 entry) |
| Reproduction | From `verification/rv32_dual`: `python scripts/static/lint_matrix.py --run-id 20261223_smoke_p0_r2` |
| Symptom | "waiver 3 (WIDTHEXPAND hpdcache_miss_handler.sv:841) has no justification row; 68 waiver(s): no human review recorded (reviewer, date)" |
| Expected | Plan CK-LNT-05 (`docs/00_plan/verification_plan.md:836`): every waiver reviewed with owner; R-113 (human review) |
| Root-cause analysis | `rtl/rv32_profile/lint/rv32_upstream_waivers.vlt:4` waives WIDTHEXPAND at `hpdcache_miss_handler.sv` line 841, while row 3 at `rtl/rv32_profile/lint/rv32_upstream_waivers.md:9` gives line 834 (same rule and file). The `.md` says the list was made "after a line-by-line review" but names no reviewer or date; the campaign has no review record (`docs/02_env/waiver_review.json` absent) |
| Evidence | Results file above; the two waiver files |
| Classification | Specification defect |
| Confidence | FACT |
| Severity | Low: documentation and review record; no functional effect shown |
| Proposed action | Update document: the RTL owner corrects row 3 (or the waiver line), and the reviewing engineer writes `docs/02_env/waiver_review.json` with reviewer, date and the waiver indices reviewed. Fail before / pass after: CK-LNT-05 |
| Conclusion | One waiver line disagrees with its justification and no waiver has a recorded human review |
| Engineer Confirmation | Update document |
| Engineer | Project owner (user), chat decision |
| Date | 2026-12-23 |
| Resolution | Recorded by the AI agent from the owner's decision: row 3 of `rtl/rv32_profile/lint/rv32_upstream_waivers.md` corrected from line 834 to 841 (one-line diff, CRLF kept). Rerun (`runs/20261223_bug002_after/t_rv32d_elab_lint_matrix/results.json`): the justification mismatch is gone; CK-LNT-05 now reports only the missing human review record (`docs/02_env/waiver_review.json`: reviewer, date, waiver indices), which only the reviewing engineer can write |
| Status | Open |

---

### BUG-006 coherence_fix RTL variants keep the forward reference in hpdcache_ctrl.sv

| Field | Value |
|---|---|
| ID | BUG-006 |
| Title | `rtl/coherence_fix/hpdcache/hpdcache_ctrl.sv` and `rtl/coherence_fix/pre_merge/hpdcache/hpdcache_ctrl.sv` reference `st2_flush_alloc_nline_q` before its declaration |
| Level | review |
| Found by | Similar-bug sweep of BUG-002 (`docs/bug_fix/BUG-002/fix_plan.md` section 5) |
| Testcase | Not run: the files are used only by the `verification/coherence_fix/*` flows (`rtl/coherence_fix/filelists/hpdcache_fix.Flist:44`) |
| Seed | not random |
| Log | `docs/bug_fix/BUG-002/fix_plan.md:66` (sweep table row) |
| Reproduction | From the repository root: `grep -n st2_flush_alloc_nline_q rtl/coherence_fix/hpdcache/hpdcache_ctrl.sv rtl/coherence_fix/pre_merge/hpdcache/hpdcache_ctrl.sv` |
| Symptom | First use before the declaration: `rtl/coherence_fix/hpdcache/hpdcache_ctrl.sv:393` (declared at 404) and `rtl/coherence_fix/pre_merge/hpdcache/hpdcache_ctrl.sv:389` (declared at 400) |
| Expected | IEEE 1800-2023 Section 6.5, as for BUG-002 |
| Root-cause analysis | `rtl/coherence_fix/hpdcache/hpdcache_ctrl.sv:404` and `rtl/coherence_fix/pre_merge/hpdcache/hpdcache_ctrl.sv:400` declare `st2_flush_alloc_nline_q` after its first reader (`:393`, `:389`). Same pattern as BUG-002 row 5 (`rtl/common/modified/hpdcache/rtl/src/hpdcache_ctrl.sv:426` before the fix), in the older coherence_fix variants, which were not changed by the BUG-002 fix. A Verilator 5.055 build of those flows will stop on it |
| Evidence | The grep above; not elaborated with the coherence_fix flows |
| Classification | RTL defect |
| Confidence | INFERENCE that the flows fail under Verilator 5.055 (pattern identical to the reproduced one; not run) |
| Severity | Low: affects only the coherence_fix verification flows, not the RV32, 64-bit or pipe builds |
| Proposed action | Fix RTL: move the declaration as in BUG-002, or retire the variants if those flows are archived. Fail before / pass after: strict elaboration of the coherence_fix filelist |
| Conclusion | Two older RTL variants keep the BUG-002 pattern; the owner decides whether they are still maintained |
| Engineer Confirmation | Pending |
| Engineer |  |
| Date |  |
| Resolution |  |
| Status | Open |

---

## 4. Closing rules

- `Fix RTL`: the bug closes when the Resolution names the commit and the run IDs of the test failing before and passing after the fix (R-311, R-312).
- `Update document`: the bug closes when the Resolution names the document and its new revision.
- `Ignore (waive)`: the bug closes when the Resolution names the waiver ID with its reason, risk and the condition that would reopen it (R-115).
- `Need more info`: the bug stays open; the Resolution states the question and to whom it was asked.
