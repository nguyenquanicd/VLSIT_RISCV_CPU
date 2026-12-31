# VLSIT RISC-V RV32 cluster (CFG-RV32-2) - Bug Report

| Item | Value |
|---|---|
| Document | `verification/rv32_dual/docs/bug_report.md` |
| IP | VLSIT RISC-V RV32 dual-CPU cluster, top `m_vlsit_riscv_cluster_axi_top`, CFG-RV32-2 (2 harts); RTL baseline: repository commit `259ce42` plus the uncommitted `${VLSIT_RISCV_ROOT}` filelist conversion of 2026-12-22 |
| Version | 33 |
| Date | 2027-01-01 |
| Commit IDs | The history of `main` was rewritten on 2026-12-30. On 2026-12-31 the commit IDs in this report were replaced by those of the present history; names of run folders keep the earlier ID (`20261227_c86ee47_*` ran RTL commit `92b904c`) |
| Status | Analysis for engineering decision. No row is decided until an engineer fills the Engineer Confirmation column. |
| Author | AI agent Claude Opus 5.5 (claude-opus-5-5) up to version 6, Claude Opus 5.6 (claude-opus-5-6) from version 7; AI-generated (R-117) |
| Companion documents | `docs/00_plan/verification_plan.md`, `docs/00_plan/vplan.csv`, `tests/testlist.yaml`, `docs/02_env/` run records |

**How to read this report.** This is the only list of defects of the IP (R-310): every defect found by a test, a checker, a review or a tool run is here, and the design verification specification and the verification report refer to it by bug ID. Each bug has one table (R-311). The analysis columns are filled by the author; the last four rows (`Engineer Confirmation`, `Engineer`, `Date`, `Resolution`) are filled only by the engineer who decides (R-312). The author writes `Pending` and leaves the other three empty.

Allowed `Engineer Confirmation` values: `Pending` (author), `Fix RTL`, `Update document`, `Ignore (waive)`, `Need more info`.

Allowed `Classification` values: `RTL defect`, `Specification defect`, `Specification ambiguity`, `Testbench defect`, `Tool or flow issue`, `Not a defect`.

Allowed `Status` values: `Open`, `Fixed - awaiting regression`, `Closed`.

---

## 1. Index

| Bug ID | Title | Severity | Classification | Proposed action | Engineer Confirmation | Status |
|---|---|---|---|---|---|---|
| BUG-001 | AXI4-Lite manager BFM uses `pc` before its declaration | Low | Testbench defect | Update document | Update document | Closed |
| BUG-002 | Design RTL references 24 signals before their declaration; fatal under Verilator 5.055 | Medium | Tool or flow issue | Fix RTL | Fix RTL | Closed |
| BUG-006 | coherence_fix RTL variants keep the BUG-002 forward reference in hpdcache_ctrl.sv | Low | RTL defect | Fix RTL | Fix RTL | Closed |
| BUG-007 | coherence_fix flows do not elaborate: the shared HPDcache wrapper passes three parameters the older hpdcache.sv does not have | Low | Tool or flow issue | Update document | Update document | Closed |
| BUG-003 | Static runner treated Verilator exit code as the only elaboration rejection (false CK-ELB-05 fail) | Low | Testbench defect | Update document | Update document | Closed |
| BUG-004 | RTL lint is not clean under -Wall on any of the six configurations | Medium | Specification ambiguity | Update document | Update document | Closed |
| BUG-005 | Lint waiver file and its justification table disagree; no recorded review of the 79 waivers | Low | Specification defect | Update document | Update document | Closed |
| BUG-008 | After a store or AMO miss, every later load miss requests M ownership | High | RTL defect | Fix RTL | Fix RTL | Closed |
| BUG-009 | A load that receives an AXI error traps with cause 19 instead of 5 | Medium | RTL defect | Fix RTL | Fix RTL | Closed |
| BUG-010 | The error response of an uncached or unmapped store is lost | High | RTL defect | Fix RTL | Fix RTL | Closed |
| BUG-011 | Exclusive-access rule and AXI scoreboard mishandle legal uncached atomic traffic | Low | Testbench defect | Update document | Update document | Closed |
| BUG-012 | Fault test reads a data line that is not in the memory dump | Low | Testbench defect | Update document | Update document | Closed |
| BUG-013 | FP event bound leaves out operand and result moves | Low | Testbench defect | Update document | Update document | Closed |
| BUG-014 | Interrupt wait loop polls the wrong address | Low | Testbench defect | Update document | Update document | Closed |
| BUG-015 | Trap subset filter mixes sites that share one cause | Low | Testbench defect | Update document | Update document | Closed |
| BUG-016 | PMU window of the dirty-owner test contains an unrelated store miss | Low | Testbench defect | Update document | Update document | Closed |
| BUG-017 | Counter 11 is checked but never read | Low | Testbench defect | Update document | Update document | Closed |
| BUG-018 | Held-refill tests need hart 1 instruction fetches that the held port cannot serve | Low | Testbench defect | Update document | Update document | Closed |
| BUG-019 | Fatal-eviction test relies on the blocked hart and compares two clock bases | Medium | Testbench defect | Update document | Update document | Closed |
| BUG-020 | MMU test flag lies outside the page mapped for hart 0 | Low | Testbench defect | Update document | Update document | Closed |
| BUG-021 | Deadlock when two harts store to the same Shared line | Critical | RTL defect | Fix RTL | Fix RTL | Closed |
| BUG-022 | TC-09 no longer stalls an MMIO read after the BUG-010 fix | Low | Testbench defect | Update document | Update document | Closed |
| BUG-023 | `hpmcounter3h` always reads 0 on RV32; the other high shadows use an index out of range | Medium | RTL defect | Fix RTL | Fix RTL | Closed |
| BUG-024 | Twelve RV64-only scalar-crypto encodings execute on RV32 instead of trapping | Medium | RTL defect | Fix RTL | Fix RTL | Closed |
| BUG-025 | With mstatush.MBE = 1 an AMO returns its old value without byte reversal | Medium | RTL defect | Fix RTL | Fix RTL | Closed |
| BUG-026 | pmpaddr of a NAPOT entry always reads bit 0 = 1 | Low | RTL defect | Fix RTL | Fix RTL | Closed |
| BUG-027 | An ebreak that enters Debug Mode also overwrites mepc, mcause, mtval and mstatus | Medium | RTL defect | Fix RTL | Fix RTL | Closed |
| BUG-028 | Embedded assertion commit_and_flush stops the simulation when a store is single-stepped | Low | RTL defect | Fix RTL | Fix RTL | Closed |
| BUG-029 | Single step over a trapping instruction stops one instruction too late | Medium | RTL defect | Fix RTL | Fix RTL | Closed |
| BUG-030 | A load of a line that its own hart modified and its L1 evicted ends in an access fault | Critical | RTL defect | Fix RTL | Fix RTL | Closed |
| BUG-031 | A load that hits the TLB ignores a cleared MXR bit | Medium | RTL defect | Fix RTL | Fix RTL | Closed |
| BUG-032 | AXI4-Lite manager BFM silently cuts scripts after 255 operations | Low | Testbench defect | Update document | Update document | Closed |
| BUG-033 | Single step over mret or sret saves the wrong dpc | Medium | RTL defect | Fix RTL | Fix RTL | Closed |
| BUG-034 | FENCE.I never completes when it blocks a waiting younger load | Critical | RTL defect | Fix RTL | Fix RTL | Closed |
| BUG-035 | Assertion a_dbg_mode reports a failure for each Debug Mode entry by ebreak or single step | Low | Testbench defect | Update document | Update document | Closed |
| BUG-036 | RTL lint fails again after the hardware trigger change: 53 warnings in each of the six configurations | Medium | RTL defect | Fix RTL | Fix RTL | Closed |
| BUG-037 | An interrupt is taken after its enable or pending bit is cleared | High | RTL defect | Fix RTL | Fix RTL | Closed |
| BUG-038 | The interrupt that ends WFI is taken several instructions too late | Medium | RTL defect | Fix RTL | Fix RTL | Closed |
| BUG-039 | mstatus.FS stays Clean when an instruction changes only fflags | Medium | RTL defect | Fix RTL | Fix RTL | Closed |
| BUG-040 | A write of minstret can carry into minstreth | Low | RTL defect | Fix RTL | Fix RTL | Closed |
| BUG-041 | A load or store trigger behind waiting operations reports the wrong instruction or nothing | High | RTL defect | Fix RTL | Fix RTL | Closed |

## 2. Summary

| Item | Count |
|---|---|
| Bugs | 41 |
| Critical | 3 |
| High | 4 |
| Medium | 14 |
| Low | 20 |
| Pending confirmation | 0 |
| Engineer confirmed | 41 |
| Closed | 41 |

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
| Log | `work/logs/lint_env_v5055.log` (first `%Error` line: `env/bfm\bfm_axil_mgr.sv:27:25`) |
| Reproduction | From `verification/rv32_dual`: `VERILATOR_ROOT=tools/oss-cad-suite/share/verilator VERILATOR_BIN=tools/oss-cad-suite/bin/verilator_bin.exe bash scripts/lint_env.sh work/logs/lint_env_v5055.log` on the file before the fix |
| Symptom | `%Error-USEBEFOREDECL: env/bfm\bfm_axil_mgr.sv:27:25: Reference to signal 'pc' before its declaration (IEEE 1800-2023 6.5)`; lint part 1 exit 1, overall exit 1. Verilator 5.053 (`docs/02_env/lint_env.log`) did not report it |
| Expected | IEEE 1800-2023 Section 6.5: a net or variable is declared before it is referenced in the module body |
| Root-cause analysis | `env/bfm/bfm_axil_mgr.sv:27` held `assign ops_done = 32'(pc);` while `pc` is declared at `env/bfm/bfm_axil_mgr.sv:33` (`int n_ops, pc, ...`). Verilator 5.053 accepted the forward reference; 5.055 enforces Section 6.5 as an error. The behaviour of the BFM is unchanged by the order: `ops_done` mirrors `pc` in both cases |
| Evidence | Lint log above; after moving the assignment below the declaration (`env/bfm/bfm_axil_mgr.sv:33`), `work/logs/lint_env_v5055_after_fix.log` reports 0 warnings, 0 errors, overall exit 0 |
| Classification | Testbench defect |
| Confidence | FACT (shown by the two lint runs) |
| Severity | Low: blocks the build with Verilator 5.055; no change of BFM behaviour, so no earlier evidence is affected (no simulation had run) |
| Proposed action | Update document: keep the one-line testbench reorder already applied in `env/bfm/bfm_axil_mgr.sv` (assignment moved after the declaration, comment `BUG-001`), and record Verilator 5.055 as the campaign tool baseline in `README.md` and `docs/02_env/`. Fail before / pass after: `scripts/lint_env.sh` part 1, exit 1 before, exit 0 after. The engineer may choose another resolution |
| Conclusion | A declaration-order error in the AXI4-Lite manager BFM became fatal with Verilator 5.055. The author reordered one line; the engineer is asked to confirm the change and the tool-version update |
| Engineer Confirmation | Update document |
| Engineer | Project owner (user), chat decision |
| Date | 2026-12-23 |
| Resolution | Confirmed by the owner in chat, 2026-12-23, recorded by the AI agent. The reorder in `env/bfm/bfm_axil_mgr.sv` is kept (commit `08d939f`). Verilator 5.055 is recorded as the tool baseline in `README.md`, `env/README.md` and `docs/00_plan/verification_plan.md` (5.2). Rerun of `scripts/lint_env.sh`, 2026-12-23: 0 errors, 0 warnings, all parts exit 0 |
| Status | Closed |

### BUG-002 Design RTL references 24 signals before their declaration

| Field | Value |
|---|---|
| ID | BUG-002 |
| Title | 24 forward references to signals in the design RTL (IEEE 1800-2023 Section 6.5) stop the CFG-RV32-2 build under Verilator 5.055 |
| Level | tool |
| Found by | Verilator 5.055 elaboration of `tb_top` with `rtl/rv32_profile/filelist_rv32.f` (`scripts/run_dut.py build --profile 0`), rule `USEBEFOREDECL` |
| Testcase | Not a testcase: pilot build of CFG-RV32-2 profile 0 |
| Seed | not random |
| Log | `work/logs/pilot_build_p0_attempt1_verilate.log:15` (first of 24 `%Error-USEBEFOREDECL` lines, then `%Error: Exiting due to 24 error(s)`) |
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
| Resolution | Recorded by the AI agent from the owner's Fix RTL decision, for engineer confirmation: 11 declaration moves in 9 files (7 in `rtl/common/modified`, plus the pipe fork `rtl/pipe_profile/common/modified/cva6/core/cva6.sv` and `cva6_mmu/cva6_mmu.sv` found by the similar-bug sweep); every hunk is a pure move. Fail-before/pass-after pair: elab_before_rv32 FAIL -> elab_after_rv32 PASS (same for rv64, pipe64, pipe32); pilot_build_p0_attempt1 FAIL -> build_p0_after_bug002 PASS. `scripts/run_dut.py` no longer demotes USEBEFOREDECL. Same pattern in the coherence_fix variants: BUG-006. Commit: 9f5f346 on branch fix/BUG-002 (not pushed) |
| Status | Closed |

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
| Engineer Confirmation | Update document |
| Engineer | Project owner (user), chat decision |
| Date | 2026-12-23 |
| Resolution | Confirmed by the owner in chat, 2026-12-23, recorded by the AI agent. The fixed checker is kept: `env/scoreboards/chk_static.py` and `scripts/static/elab_port_audit.py`, commit `08d939f`. Fail before: `runs/20261223_smoke_p0`; pass after: `runs/20261223_smoke_p0_r2`. Rerun of `scripts/static/selftest_static.py`: 37 cases, 0 wrong |
| Status | Closed |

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
| Resolution | Recorded by the AI agent from the owner's decision (warning set `-Wall -Wno-style`): applied to `docs/00_plan/verification_plan.md` (CK-LNT-01 row), `tests/t_rv32d_elab_lint_matrix.py` (software flow) and `scripts/static/lint_matrix.py`. Rerun after BUG-002 (`runs/20261223_bug002_after/t_rv32d_elab_lint_matrix/`): 0 errors and 206 warnings on each of the six configurations - TIMESCALEMOD 189 (lint runs without `--timescale`, the build uses `--timescale 1ns/1ps`), SELRANGE 15 (not waived; listed in Root-cause analysis), MISINDENT 2. Note: `-Wno-style` also hides UNDRIVEN (36 items) - the engineer may want `-Wwarn-UNDRIVEN` added. CK-LNT-01..04 still fail. Second rerun (`runs/20261223_lint_ts/t_rv32d_elab_lint_matrix/`) with `--timescale 1ns/1ps` as in the build command: 0 errors and 17 warnings on each configuration, the same set on 2-hart P0 and 4-hart P2. Open for the RTL owner: SELRANGE 15 (`cva6_shared_tlb.sv:229`, `:231-233`; `cva6_tlb.sv:161`; `instr_queue.sv:393`, `:458`; `ex_stage.sv:338`, `:339`, `:554`; from reading the source these indices sit in branches that this configuration does not select) and MISINDENT 2 (`fpnew_pkg.sv:484`, `:502`, indentation only): fix or waive with a reason. Closed by the owner's approval of `docs/bug_fix/BUG-010/fix_plan.md` section 4: 12 waiver lines with reasons added (rows 69 to 80 of `rv32_upstream_waivers.md`), commit `08d939f`. Rerun `runs/20261223_bug010_after_lint/t_rv32d_elab_lint_matrix/`: 0 errors and 0 warnings on all six configurations, CK-LNT-01..04 pass. The missing review record of the waivers is BUG-005 |
| Status | Closed |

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
| Resolution | Recorded by the AI agent from the owner's decision: row 3 of `rtl/rv32_profile/lint/rv32_upstream_waivers.md` corrected from line 834 to 841 (one-line diff, CRLF kept). Rerun (`runs/20261223_bug002_after/t_rv32d_elab_lint_matrix/results.json`): the justification mismatch is gone; CK-LNT-05 now reports only the missing human review record (`docs/02_env/waiver_review.json`: reviewer, date, waiver indices), which only the reviewing engineer can write. With the 12 lines of BUG-004 there are now 80 waivers to review. Row 3 and the new rows: commit `08d939f`. 2026-12-23, preparation by the AI agent: lint without the waivers on six configurations shows 79 waivers that each match their warning and one, 23, that hides nothing now; 16 reasons that did not describe the waived line were corrected in the `.md`; advisory verdicts for the reviewer are in `docs/bug_fix/BUG-005/waiver_review_sheet.md`. 2026-12-24: waiver 23 (`cva6_icache.sv:167`) removed because it hid nothing; later rows moved up by one, 79 waivers left. Audit repeated: all 79 match a warning on six configurations, no warning without a waiver. Lint matrix `20261224_bug005_79waivers_r2`: CK-LNT-01 to 04 pass, 0 errors and 0 warnings on six configurations (the first run, without `_r2`, lost CFG-RV32-4-P2 to the RAM guard). CK-LNT-05 failed there only for the missing review record. 2026-12-24: the project owner accepted all 79 waivers in chat after the review sheet was presented; recorded by the AI agent in `docs/02_env/waiver_review.json` (no personal name given). Lint matrix `20261224_bug005_reviewed`: CK-LNT-01 to 05 pass |
| Status | Closed |

---

### BUG-006 coherence_fix RTL variants keep the forward reference in hpdcache_ctrl.sv

| Field | Value |
|---|---|
| ID | BUG-006 |
| Title | `rtl/coherence_fix/hpdcache/hpdcache_ctrl.sv` and `rtl/coherence_fix/pre_merge/hpdcache/hpdcache_ctrl.sv` reference `st2_flush_alloc_nline_q` before its declaration |
| Level | review |
| Found by | Similar-bug sweep of BUG-002 (`docs/bug_fix/BUG-002/fix_plan.md` section 5) |
| Testcase | elab_strict (`docs/bug_fix/BUG-006/elab_branch.py`), configurations cf_fix and cf_pre (64-bit cluster, 2 harts, timing profile 0) |
| Seed | not random |
| Log | `docs/bug_fix/BUG-006/strict_before_cf_fix.log:1195`, `docs/bug_fix/BUG-006/strict_before_cf_pre.log:1195`; sites in `elab_before_cf_*.json` |
| Reproduction | From `verification/rv32_dual`: `python docs/bug_fix/BUG-006/elab_branch.py cf_fix before` and `python docs/bug_fix/BUG-006/elab_branch.py cf_pre before` |
| Symptom | First use before the declaration: `rtl/coherence_fix/hpdcache/hpdcache_ctrl.sv:393` (declared at 404) and `rtl/coherence_fix/pre_merge/hpdcache/hpdcache_ctrl.sv:389` (declared at 400) |
| Expected | IEEE 1800-2023 Section 6.5, as for BUG-002 |
| Root-cause analysis | `rtl/coherence_fix/hpdcache/hpdcache_ctrl.sv:404` and `rtl/coherence_fix/pre_merge/hpdcache/hpdcache_ctrl.sv:400` declare `st2_flush_alloc_nline_q` after its first reader (`:393`, `:389`). Same pattern as BUG-002 row 5 (`rtl/common/modified/hpdcache/rtl/src/hpdcache_ctrl.sv:426` before the fix), in the older coherence_fix variants, which were not changed by the BUG-002 fix. A Verilator 5.055 build of those flows will stop on it |
| Evidence | Both flows elaborated with Verilator 5.055 on the unmodified RTL: exit 1, one USEBEFOREDECL each at the lines above, plus three PINNOTFOUND errors that are not this defect (BUG-007). Trial on copies outside the repository: moving the declaration removes the USEBEFOREDECL error in both flows; the three PINNOTFOUND errors remain. After the fix (`docs/bug_fix/BUG-006/elab_after_cf_*.json`): USEBEFOREDECL 1 -> 0 in both flows; strict exit is still 1 with only the three BUG-007 errors, so the ledger `runs.json` has no passing after-fix run (`runs check`: FAIL). `lint-diff`: 0 added, 1 fixed in both flows (compared up to the point where elaboration stops) |
| Classification | RTL defect |
| Confidence | FACT: elaboration of both flows |
| Severity | Low: affects only the coherence_fix flows (cf_pre is also used by `verification/rv32_profile/run.py --base-64`), not the RV32, 64-bit or pipe builds |
| Proposed action | Fix RTL: move the declaration as in BUG-002, or retire the variants if those flows are archived. Fail before / pass after: strict elaboration of the coherence_fix filelist |
| Conclusion | Two older RTL variants keep the BUG-002 pattern; the owner decides whether they are still maintained |
| Engineer Confirmation | Fix RTL |
| Engineer | Project owner (user), chat decision |
| Date | 2026-12-23 |
| Resolution | Recorded by the AI agent from the owner's Fix RTL decision and plan approval (2026-12-23): declaration moved above its first use in both files (one moved line each, `docs/bug_fix/BUG-006/apply_fix.py`); `pre_merge_sha256.txt` updated from 4589e227... to d92f0cda...; `rtl/coherence_fix/README.md` records the difference and the original hash. With the BUG-007 change in place both flows elaborate: ledger pairs `elab_before_cf_*` FAIL and `elab_after7_cf_*` PASS. `runs check` still reports FAIL because the ledger keeps the two intermediate runs `elab_after_cf_*` (BUG-006 fixed, BUG-007 not yet); they are kept on purpose. Commit `40fb0bc`. Final check on RTL `7f37087`, which also holds the later BUG-009 and BUG-010 changes: strict elaboration `elab_before_cf_fix` and `elab_before_cf_pre` FAIL -> `elab_after_head_cf_fix` and `elab_after_head_cf_pre` PASS; ledger `docs/bug_fix/BUG-006/runs_final.json` (`runs check` PASS), made for the closing pair because `runs.json` keeps the two intermediate FAIL runs. Simulation, 64-bit cluster, 4 harts, profile 0 (`docs/bug_fix/BUG-006/sim_results.txt`, script `sim_flows.py`): cf_fix passes TC-04, 05, 06, 07, 09 and 10, and TC-07 with 2 and 3 harts; TC-09 needed the test change of BUG-022. cf_pre still hangs in TC-07 with 4 harts (5 checks pass, 7 fail, as recorded before the change) and passes with 2 and 3 harts. Not run: 2-hart builds, profiles 1 and 2, the suites of `verification/coherence_fix` |
| Status | Closed |

---

### BUG-007 coherence_fix flows do not elaborate against the current shared HPDcache wrapper

| Field | Value |
|---|---|
| ID | BUG-007 |
| Title | `cva6_hpdcache_wrapper.sv` passes LrscHoldCycles, VlsitG15 and VlsitG8b, which the older `hpdcache.sv` in the coherence_fix flows does not declare |
| Level | integration |
| Found by | Reproduction of BUG-006 |
| Testcase | elab_strict (`docs/bug_fix/BUG-006/elab_branch.py`), configurations cf_fix and cf_pre |
| Seed | not random |
| Log | `docs/bug_fix/BUG-006/strict_before_cf_fix.log:1203`, `docs/bug_fix/BUG-006/strict_before_cf_pre.log:1203` |
| Reproduction | From `verification/rv32_dual`: `python docs/bug_fix/BUG-006/elab_branch.py cf_pre before` |
| Symptom | `Parameter not found` at `rtl/common/modified/cva6/core/cache_subsystem/cva6_hpdcache_wrapper.sv:406`, `:407` and `:408` |
| Expected | The filelists `rtl/coherence_fix/filelist_fix.f` and `rtl/coherence_fix/filelists/pre_merge/filelist_pre.f` elaborate; `rtl/coherence_fix/README.md` describes the second as the reproduction of the TC-07 hang |
| Root-cause analysis | The filelists mix the older coherence_fix `hpdcache.sv` with the current shared wrapper. The parameters connected at `rtl/common/modified/cva6/core/cache_subsystem/cva6_hpdcache_wrapper.sv:406` were added there by commits d6c8f81 (LrscHoldCycles, 2026-12-02), ac8821a (VlsitG15, 2026-12-03) and 259ce42 (VlsitG8b, 2026-12-03), after the coherence_fix copies were taken |
| Evidence | The two logs above; the same three errors remain after the BUG-006 change is applied to copies. After the change: `elab_after7_cf_fix.json` and `elab_after7_cf_pre.json` report strict exit 0 and 0 errors. Ledger `docs/bug_fix/BUG-007/runs.json`: `runs check` PASS. `lint-diff` against the current 64-bit build: 0 added, 7 fixed in both flows (`docs/bug_fix/BUG-006/lint_diff_after7_*.txt`); a comparison with the logs before the fix is not meaningful, because elaboration stopped early there |
| Classification | Tool or flow issue |
| Confidence | FACT: elaboration of both flows; commit attribution from `git log -S` |
| Severity | Low: record and reproduction flows only, not needed to build either cluster (`rtl/coherence_fix/README.md`) |
| Proposed action | Update document: confirm the change already applied under the request to fix all bugs - `rtl/coherence_fix/frozen_ca3f3e5/` holds 8 files byte for byte from commit ca3f3e5 (with `frozen_sha256.txt`) and the 6 coherence_fix filelists use them (`docs/bug_fix/BUG-006/apply_fix_bug007.py`); `rtl/common` is not changed. Fail before / pass after: elab_strict cf_fix and cf_pre. The alternative is to retire the flows |
| Conclusion | The flows elaborate again, and a simulation of filelist_pre.f still reproduces the TC-07 hang; its LLC, PMU and address-decode files are the current versions |
| Engineer Confirmation | Update document |
| Engineer | Project owner (user), chat decision |
| Date | 2026-12-23 |
| Resolution | Confirmed by the owner in chat, 2026-12-23, recorded by the AI agent. The frozen files and the 6 filelists are kept: `rtl/coherence_fix/README.md`, commit `40fb0bc`. Fail before / pass after: `docs/bug_fix/BUG-007/runs.json`. Simulated on 2026-12-23: cf_fix passes and `filelist_pre.f` still reproduces the TC-07 hang (`docs/bug_fix/BUG-006/sim_results.txt`) |
| Status | Closed |

---

### BUG-008 After a store or AMO miss, every later load miss requests M ownership

| Field | Value |
|---|---|
| ID | BUG-008 |
| Title | HPDcache load misses inherit the exclusive request flag of the last store or AMO miss, so loads are granted M and invalidate the other hart |
| Level | block |
| Found by | First full functional run on profile 0 (`runs/20261223_full_p0`), t_rv32d_cbo_matrix |
| Testcase | t_rv32d_cbo_matrix, CFG-RV32-2-P0 |
| Seed | 1 |
| Log | `runs/20261223_full_p0/t_rv32d_cbo_matrix/results.json:43` |
| Reproduction | From `verification/rv32_dual`: `python scripts/run_dut.py run t_rv32d_cbo_matrix --run-id repro` |
| Symptom | CK-CBM-05: CBO.CLEAN and CBO.FLUSH of lines that both harts only loaded write unmodified data to external memory (AW 0x80040040 at cycle 25203, AW 0x80040100 at cycle 25349) |
| Expected | HDS 10.2.2: a read miss is granted E without a holder and S with a holder; only write and AMO misses invalidate the peers. HDS 10.2.3 and REQ-MEM-016: maintenance of a clean line writes nothing |
| Root-cause analysis | `rtl/common/modified/hpdcache/rtl/src/hpdcache_ctrl_pe.sv:380` defaults `st2_mshr_alloc_exclusive_o` to its registered value. The load-miss branch (`:929-942`) sets it to 1 for an AMO but never to 0 for a load, unlike `st2_mshr_alloc_dirty_o` at `:933`. The register keeps the 1 of the last store miss (`:1160`) or AMO, `hpdcache_miss_handler.sv:370` turns it into a unique request, and `:719` installs the line dirty |
| Evidence | Debug build with bound monitors: `docs/bug_fix/BUG-008/probe_trace_before.txt` shows hart 1 and then hart 0 holding 0x80040040 in state 3 (M) after loads only, each followed by an owner writeback. Trial of the one-line fix on a copy outside the repository: t_rv32d_cbo_matrix PASS, external writes 7 -> 5, and no other profile 0 test regresses (28 tests, `docs/bug_fix/BUG-008/fix_plan.md`) |
| Classification | RTL defect |
| Confidence | FACT: source line, probe trace and trial fix agree |
| Severity | High: read sharing is lost after the first store miss of a hart (loads invalidate peer copies and cause extra writebacks). No wrong data was seen in any test. The file is shared by the RV32, 64-bit and pipe profiles |
| Proposed action | Fix RTL: add `st2_mshr_alloc_exclusive_o = 1'b0;` before the AMO test in the load-miss branch. Plan: `docs/bug_fix/BUG-008/fix_plan.md`. Fail before / pass after: t_rv32d_cbo_matrix (CK-CBM-05) |
| Conclusion | A missing default makes loads request exclusive ownership. One line fixes it; the plan needs approval before the RTL is changed |
| Engineer Confirmation | Fix RTL |
| Engineer | Project owner (user), chat decision |
| Date | 2026-12-23 |
| Resolution | Recorded by the AI agent from the owner's approval of `docs/bug_fix/BUG-008/fix_plan.md`: one line added in `hpdcache_ctrl_pe.sv`. Fail before: t_rv32d_cbo_matrix, P0, seed 1, `runs/20261223_full_p0`; pass after: `runs/20261223_bug008_after`. It also passes on P1 (`runs/20261223_bug008_after_p1`) and P2 (`runs/20261223_full_p2`, built after the change). The change makes the deadlock BUG-021 frequent, so both fixes must be in the same commit. With the BUG-021 fix the test also passes on P0, P1 and P2 (`runs/20261223_bug021_r3_p0_a1`, `..._p1_a1`, `..._p2_a1`). Regression with all four RTL fixes: 28 of 28 tests PASS on each of P0, P1 and P2 (`runs/20261223_bug010_after_p0_a1`, `..._p1_a1`, `..._p2_a1`). Commit `c9a36f2`, together with BUG-021 |
| Status | Closed |

---

### BUG-009 A load that receives an AXI error traps with cause 19 instead of 5

| Field | Value |
|---|---|
| ID | BUG-009 |
| Title | Load error responses (external R error and unmapped address) raise hardware error (19), not load access fault (5) |
| Level | block |
| Found by | First full functional run on profile 0 (`runs/20261223_full_p0`), t_rv32d_mmio_error, t_rv32d_region_routing |
| Testcase | t_rv32d_mmio_error, t_rv32d_region_routing, CFG-RV32-2-P0 |
| Seed | 1 |
| Log | `runs/20261223_full_p0/t_rv32d_mmio_error/results.json:8`, `runs/20261223_full_p0/t_rv32d_region_routing/results.json:8` |
| Reproduction | From `verification/rv32_dual`: `python scripts/run_dut.py run t_rv32d_mmio_error --run-id repro` |
| Symptom | CK-MER-01 and CK-REG-01: mcause = 19 at the load, with the right mepc and mtval |
| Expected | Q-G0-06 answer A (`docs/00_plan/spec_gaps.md:81`): load R error -> precise load access fault, cause 5, mtval = address |
| Root-cause analysis | `rtl/common/modified/cva6/core/load_unit.sv:500` and `:511` select `riscv::HARDWARE_ERROR` (19) for every `data_error`; upstream CVA6 has the same lines |
| Evidence | Trap records of both runs. Trial with `riscv::LD_ACCESS_FAULT` on a copy: CK-MER-01 and CK-REG-01 pass |
| Classification | RTL defect |
| Confidence | FACT: trap records and trial |
| Severity | Medium: software that handles cause 5 does not recognise the fault. The HDS itself gives no cause number; the number comes from the Q-G0-06 answer |
| Proposed action | Fix RTL: use `riscv::LD_ACCESS_FAULT` at both lines (plan: `docs/bug_fix/BUG-008/fix_plan.md`), or keep 19 and change the Q-G0-06 answer. Note: an uncorrectable cache error uses the same path. Fail before / pass after: CK-MER-01, CK-REG-01 |
| Conclusion | The RTL keeps the upstream cause; the campaign answer asks for 5 |
| Engineer Confirmation | Fix RTL |
| Engineer | Project owner (user), chat decision |
| Date | 2026-12-23 |
| Resolution | Recorded by the AI agent from the owner's approval of `docs/bug_fix/BUG-008/fix_plan.md`: two lines changed in `load_unit.sv`. CK-MER-01 and CK-REG-01 pass on P0, P1 and P2 (same runs as BUG-008, and again with the BUG-021 fix: `runs/20261223_bug021_r3_p0_a1`, `..._p1_a1`, `..._p2_a1`). With the BUG-010 fix in place, both tests, P0, seed 1: fail before: `runs/20261223_full_p0`; pass after: `runs/20261223_bug010_after_p0_a1` (the ledger `docs/bug_fix/BUG-009/runs.json` lists t_rv32d_mmio_error, because it accepts a run ID once). Regression with all four RTL fixes: 28 of 28 tests PASS on each of P0, P1 and P2 (`runs/20261223_bug010_after_p0_a1`, `..._p1_a1`, `..._p2_a1`). Commit `c9a36f2` |
| Status | Closed |

---

### BUG-010 The error response of an uncached or unmapped store is lost

| Field | Value |
|---|---|
| ID | BUG-010 |
| Title | A plain store that receives a B error (MMIO or unmapped address) retires with no trap and no fault record |
| Level | block |
| Found by | First full functional run on profile 0 (`runs/20261223_full_p0`), t_rv32d_mmio_error, t_rv32d_region_routing |
| Testcase | t_rv32d_mmio_error, t_rv32d_region_routing, CFG-RV32-2-P0 |
| Seed | 1 |
| Log | `runs/20261223_full_p0/t_rv32d_mmio_error/results.json:17`, `runs/20261223_full_p0/t_rv32d_region_routing/results.json:31` |
| Reproduction | From `verification/rv32_dual`: `python scripts/run_dut.py run t_rv32d_mmio_error --run-id repro` |
| Symptom | CK-MER-02: DECERR on the store to 0x10000910, no trap. CK-REG-03: store to unmapped 0x20000000, no trap |
| Expected | REQ-ERR-001: the error returns to the originating request path. Q-G0-06 answer A: store B error -> store access fault (cause 7, precise) |
| Root-cause analysis | `rtl/common/modified/cva6/core/cache_subsystem/cva6_hpdcache_if_adapter.sv:287-290` sends plain stores with `need_rsp = 0`; `rtl/common/modified/hpdcache_cva6_pinned/rtl/src/hpdcache_uncached.sv:471` drops the write error when no response is needed. The store has already retired from the CVA6 store buffer, so a precise trap has no path |
| Evidence | AXI log of t_rv32d_mmio_error: B id 15 resp 3 at cycle 25164, no later trap record; still failing in the trial build. Trial of option A on copies outside the repository: 28 of 28 tests PASS on P0, P1 and P2, and a stress program with 7 store errors and interrupts passes 36 of 36 runs; the RTL now in the repository fails it on 3 of 3 seeds (P0) |
| Classification | RTL defect |
| Confidence | FACT: AXI log, trap records and source |
| Severity | High: a failed device or unmapped store is silent to software and hardware |
| Proposed action | Fix RTL, option A of Q-G0-06: an uncached store waits at commit for its response and an error traps with cause 7. Three files, no new port. Plan, exact change and alternatives: `docs/bug_fix/BUG-010/fix_plan.md`. Fail before / pass after: t_rv32d_mmio_error (CK-MER-02) and t_rv32d_region_routing (CK-REG-03) |
| Conclusion | A missing function. The trial shows that it fits the existing commit handshake; the plan needs approval before the RTL is changed |
| Engineer Confirmation | Fix RTL |
| Engineer | Project owner (user), chat decision |
| Date | 2026-12-23 |
| Resolution | Recorded by the AI agent from the owner's approval of `docs/bug_fix/BUG-010/fix_plan.md` (option A): `store_buffer.sv`, `commit_stage.sv` and `cva6_hpdcache_if_adapter.sv` changed. t_rv32d_mmio_error and t_rv32d_region_routing, P0, seed 1: fail before: `runs/20261223_bug021_r3_p0_a1`; pass after: `runs/20261223_bug010_after_p0_a1` (the ledger `docs/bug_fix/BUG-010/runs.json` lists t_rv32d_mmio_error, because it accepts a run ID once). Regression with all four RTL fixes: 28 of 28 tests PASS on each of P0, P1 and P2 (`runs/20261223_bug010_after_p0_a1`, `..._p1_a1`, `..._p2_a1`). Store-error stress: 36 of 36 PASS (`docs/bug_fix/BUG-010/stress_after.txt`); litmus: 72 of 72 PASS. Elaboration of the rv32, rv64, pipe64 and pipe32 branches: 0 errors, 0 new lint warnings. Not covered: 4 harts, 64-bit and pipe simulation, synthesis timing, and a cacheable store whose line refill fails (still not reported to the hart; the HDS does not define it). Commit `c9a36f2` |
| Status | Closed |

---

### BUG-011 Exclusive-access rule and AXI scoreboard mishandle legal uncached atomic traffic

| Field | Value |
|---|---|
| ID | BUG-011 |
| Title | Exclusive-access rule and AXI scoreboard mishandle legal uncached atomic traffic |
| Level | block |
| Found by | First full functional run on profile 0 (`runs/20261223_full_p0`), t_rv32d_atomics_uncached |
| Testcase | t_rv32d_atomics_uncached, CFG-RV32-2-P0 |
| Seed | 1 |
| Log | `runs/20261223_full_p0/t_rv32d_atomics_uncached/results.json:8` |
| Reproduction | From `verification/rv32_dual`: `python scripts/run_dut.py run t_rv32d_atomics_uncached --run-id repro` |
| Symptom | CK-UAT-01: "AxLOCK not signalled"; CK-UAT-04: R beats without an outstanding read |
| Expected | AXI A7.2 for the LR/SC pair only; AXI5 atomics: AtomicLoad, Swap and Compare return R data on the AW ID |
| Root-cause analysis | `tests/t_rv32d_atomics_uncached.py:54` (version before the change). The rule window also contained the ordinary init store to the same word, and `env/scoreboards/axi_sb_core.py` did not expect R beats for AWATOP transactions |
| Evidence | Failing result above; after the change `runs/20261223_tbfix1/t_rv32d_atomics_uncached/results.json` is PASS on the unchanged RTL. The scoreboard change is requalified: `docs/02_env/chk_axi_mem_sb`, 12/12 injected faults detected. |
| Classification | Testbench defect |
| Confidence | FACT: failing and passing runs on the same RTL build |
| Severity | Low: false failure of the check; no RTL effect |
| Proposed action | Update document: confirm the applied testbench change - checkpoint 0xE2 starts the window after the init store; the scoreboard tracks atomic R data (`env/scoreboards/axi_sb_core.py:50`). Fail before / pass after: t_rv32d_atomics_uncached, runs 20261223_full_p0 and 20261223_tbfix1 |
| Conclusion | The testbench, not the RTL, caused the failure; the change is applied and awaits confirmation |
| Engineer Confirmation | Update document |
| Engineer | Project owner (user), chat decision |
| Date | 2026-12-23 |
| Resolution | Confirmed by the owner in chat, 2026-12-23, recorded by the AI agent. Testbench change: commit `08d939f`. Fail before: `runs/20261223_full_p0`; pass after: `runs/20261223_tbfix1` (t_rv32d_atomics_uncached, P0, seed 1). Regression on the final RTL: PASS on P0, P1 and P2 (`runs/20261223_bug010_after_p0_a1`, `..._p1_a1`, `..._p2_a1`). |
| Status | Closed |

---

### BUG-012 Fault test reads a data line that is not in the memory dump

| Field | Value |
|---|---|
| ID | BUG-012 |
| Title | Fault test reads a data line that is not in the memory dump |
| Level | block |
| Found by | First full functional run on profile 0 (`runs/20261223_full_p0`), t_rv32d_cbo_fault_llc |
| Testcase | t_rv32d_cbo_fault_llc, CFG-RV32-2-P0 |
| Seed | 1 |
| Log | `runs/20261223_full_p0/t_rv32d_cbo_fault_llc/results.json:50` |
| Reproduction | From `verification/rv32_dual`: `python scripts/run_dut.py run t_rv32d_cbo_fault_llc --run-id repro` |
| Symptom | CK-CBF-07: word not present in the memory dump |
| Expected | REQ-MEM-016: the retried flush reaches memory |
| Root-cause analysis | `scripts/generators/rv32d_lib.py:56` (version before the change). Only the signature and trap areas were dumped; line fa was not |
| Evidence | Failing result above; after the change `runs/20261223_tbfix1/t_rv32d_cbo_fault_llc/results.json` is PASS on the unchanged RTL. |
| Classification | Testbench defect |
| Confidence | FACT: failing and passing runs on the same RTL build |
| Severity | Low: false failure of the check; no RTL effect |
| Proposed action | Update document: confirm the applied testbench change - line fa added to the dump ranges (`tests/t_rv32d_cbo_fault_llc.py:52`). Fail before / pass after: t_rv32d_cbo_fault_llc, runs 20261223_full_p0 and 20261223_tbfix1 |
| Conclusion | The testbench, not the RTL, caused the failure; the change is applied and awaits confirmation |
| Engineer Confirmation | Update document |
| Engineer | Project owner (user), chat decision |
| Date | 2026-12-23 |
| Resolution | Confirmed by the owner in chat, 2026-12-23, recorded by the AI agent. Testbench change: commit `08d939f`. Fail before: `runs/20261223_full_p0`; pass after: `runs/20261223_tbfix1` (t_rv32d_cbo_fault_llc, P0, seed 1). Regression on the final RTL: PASS on P0, P1 and P2 (`runs/20261223_bug010_after_p0_a1`, `..._p1_a1`, `..._p2_a1`). |
| Status | Closed |

---

### BUG-013 FP event bound leaves out operand and result moves

| Field | Value |
|---|---|
| ID | BUG-013 |
| Title | FP event bound leaves out operand and result moves |
| Level | block |
| Found by | First full functional run on profile 0 (`runs/20261223_full_p0`), t_rv32d_fp32_divsqrt |
| Testcase | t_rv32d_fp32_divsqrt, CFG-RV32-2-P0 |
| Seed | 1 |
| Log | `runs/20261223_full_p0/t_rv32d_fp32_divsqrt/results.json:50` |
| Reproduction | From `verification/rv32_dual`: `python scripts/run_dut.py run t_rv32d_fp32_divsqrt --run-id repro` |
| Symptom | CK-FP-05: counters 0 and 1 = 65, limit 34 |
| Expected | CSR workbook Event_Map 0x0015: committed floating-point operation; plan: count <= FP operations per hart |
| Root-cause analysis | `tests/t_rv32d_fp32_divsqrt.py:78` (version before the change). The limit 2 x 17 ignored fmv.w.x and fmv.x.w. Each hart commits 65 FP operations |
| Evidence | Failing result above; after the change `runs/20261223_tbfix1/t_rv32d_fp32_divsqrt/results.json` is PASS on the unchanged RTL. |
| Classification | Testbench defect |
| Confidence | FACT: failing and passing runs on the same RTL build |
| Severity | Low: false failure of the check; no RTL effect |
| Proposed action | Update document: confirm the applied testbench change - limit computed from the vector list (65). Fail before / pass after: t_rv32d_fp32_divsqrt, runs 20261223_full_p0 and 20261223_tbfix1 |
| Conclusion | The testbench, not the RTL, caused the failure; the change is applied and awaits confirmation |
| Engineer Confirmation | Update document |
| Engineer | Project owner (user), chat decision |
| Date | 2026-12-23 |
| Resolution | Confirmed by the owner in chat, 2026-12-23, recorded by the AI agent. Testbench change: commit `08d939f`. Fail before: `runs/20261223_full_p0`; pass after: `runs/20261223_tbfix1` (t_rv32d_fp32_divsqrt, P0, seed 1). Regression on the final RTL: PASS on P0, P1 and P2 (`runs/20261223_bug010_after_p0_a1`, `..._p1_a1`, `..._p2_a1`). |
| Status | Closed |

---

### BUG-014 Interrupt wait loop polls the wrong address

| Field | Value |
|---|---|
| ID | BUG-014 |
| Title | Interrupt wait loop polls the wrong address |
| Level | block |
| Found by | First full functional run on profile 0 (`runs/20261223_full_p0`), t_rv32d_irq_matrix |
| Testcase | t_rv32d_irq_matrix, CFG-RV32-2-P0 |
| Seed | 1 |
| Log | `runs/20261223_full_p0/t_rv32d_irq_matrix/results.json:8` |
| Reproduction | From `verification/rv32_dual`: `python scripts/run_dut.py run t_rv32d_irq_matrix --run-id repro` |
| Symptom | Watchdog expired; no signature published |
| Expected | Plan CK-IRQ-01..05 |
| Root-cause analysis | `scripts/generators/rv32d_lib.py:94` and `tests/t_rv32d_irq_matrix.py:53`, `:75` (version before the change). `Prog.irq()` clobbers t5 and t6, and the loop used t5 as its poll address |
| Evidence | Failing result above; after the change `runs/20261223_tbfix1/t_rv32d_irq_matrix/results.json` is PASS on the unchanged RTL. |
| Classification | Testbench defect |
| Confidence | FACT: failing and passing runs on the same RTL build |
| Severity | Low: false failure of the check; no RTL effect |
| Proposed action | Update document: confirm the applied testbench change - the poll address is kept in s6 (`tests/t_rv32d_irq_matrix.py:51`, `:73`). Fail before / pass after: t_rv32d_irq_matrix, runs 20261223_full_p0 and 20261223_tbfix1 |
| Conclusion | The testbench, not the RTL, caused the failure; the change is applied and awaits confirmation |
| Engineer Confirmation | Update document |
| Engineer | Project owner (user), chat decision |
| Date | 2026-12-23 |
| Resolution | Confirmed by the owner in chat, 2026-12-23, recorded by the AI agent. Testbench change: commit `08d939f`. Fail before: `runs/20261223_full_p0`; pass after: `runs/20261223_tbfix1` (t_rv32d_irq_matrix, P0, seed 1). Regression on the final RTL: PASS on P0, P1 and P2 (`runs/20261223_bug010_after_p0_a1`, `..._p1_a1`, `..._p2_a1`). |
| Status | Closed |

---

### BUG-015 Trap subset filter mixes sites that share one cause

| Field | Value |
|---|---|
| ID | BUG-015 |
| Title | Trap subset filter mixes sites that share one cause |
| Level | block |
| Found by | First full functional run on profile 0 (`runs/20261223_full_p0`), t_rv32d_isa_rv32_traps |
| Testcase | t_rv32d_isa_rv32_traps, CFG-RV32-2-P0 |
| Seed | 1 |
| Log | `runs/20261223_full_p0/t_rv32d_isa_rv32_traps/results.json:8` |
| Reproduction | From `verification/rv32_dual`: `python scripts/run_dut.py run t_rv32d_isa_rv32_traps --run-id repro` |
| Symptom | CK-I32-01..03: unexpected traps of cause 2 |
| Expected | Each check covers its own instruction group |
| Root-cause analysis | `scripts/evaluate_run.py:80` (version before the change). The evaluator selected records by cause, and all 13 sites use cause 2 |
| Evidence | Failing result above; after the change `runs/20261223_tbfix1/t_rv32d_isa_rv32_traps/results.json` is PASS on the unchanged RTL. Requalified: `docs/02_env/evaluate_run`, 11/11 injected faults detected. |
| Classification | Testbench defect |
| Confidence | FACT: failing and passing runs on the same RTL build |
| Severity | Low: false failure of the check; no RTL effect |
| Proposed action | Update document: confirm the applied testbench change - opt-in `match=epc` selects records by program site, whatever their cause (`scripts/evaluate_run.py:80`); also used by t_rv32d_mmio_error and t_rv32d_region_routing. Fail before / pass after: t_rv32d_isa_rv32_traps, runs 20261223_full_p0 and 20261223_tbfix1 |
| Conclusion | The testbench, not the RTL, caused the failure; the change is applied and awaits confirmation |
| Engineer Confirmation | Update document |
| Engineer | Project owner (user), chat decision |
| Date | 2026-12-23 |
| Resolution | Confirmed by the owner in chat, 2026-12-23, recorded by the AI agent. Testbench change: commit `08d939f`. Fail before: `runs/20261223_full_p0`; pass after: `runs/20261223_tbfix1` (t_rv32d_isa_rv32_traps, P0, seed 1). Regression on the final RTL: PASS on P0, P1 and P2 (`runs/20261223_bug010_after_p0_a1`, `..._p1_a1`, `..._p2_a1`). |
| Status | Closed |

---

### BUG-016 PMU window of the dirty-owner test contains an unrelated store miss

| Field | Value |
|---|---|
| ID | BUG-016 |
| Title | PMU window of the dirty-owner test contains an unrelated store miss |
| Level | block |
| Found by | First full functional run on profile 0 (`runs/20261223_full_p0`), t_rv32d_mesi_dirty_owner |
| Testcase | t_rv32d_mesi_dirty_owner, CFG-RV32-2-P0 |
| Seed | 1 |
| Log | `runs/20261223_full_p0/t_rv32d_mesi_dirty_owner/results.json:29` |
| Reproduction | From `verification/rv32_dual`: `python scripts/run_dut.py run t_rv32d_mesi_dirty_owner --run-id repro` |
| Symptom | CK-DOW-03: grant count 2, expected 1 |
| Expected | Q-G0-11: exactly one grant in an isolated window |
| Root-cause analysis | `tests/t_rv32d_mesi_dirty_owner.py:60` (version before the change). The signature stores of hart 1 ran before the snapshot, and the first one misses and gets its own grant |
| Evidence | Failing result above; after the change `runs/20261223_tbfix1/t_rv32d_mesi_dirty_owner/results.json` is PASS on the unchanged RTL. |
| Classification | Testbench defect |
| Confidence | FACT: failing and passing runs on the same RTL build |
| Severity | Low: false failure of the check; no RTL effect |
| Proposed action | Update document: confirm the applied testbench change - the signature stores moved after the snapshot (`tests/t_rv32d_mesi_dirty_owner.py:61`). Fail before / pass after: t_rv32d_mesi_dirty_owner, runs 20261223_full_p0 and 20261223_tbfix1 |
| Conclusion | The testbench, not the RTL, caused the failure; the change is applied and awaits confirmation |
| Engineer Confirmation | Update document |
| Engineer | Project owner (user), chat decision |
| Date | 2026-12-23 |
| Resolution | Confirmed by the owner in chat, 2026-12-23, recorded by the AI agent. Testbench change: commit `08d939f`. Fail before: `runs/20261223_full_p0`; pass after: `runs/20261223_tbfix1` (t_rv32d_mesi_dirty_owner, P0, seed 1). Regression on the final RTL: PASS on P0, P1 and P2 (`runs/20261223_bug010_after_p0_a1`, `..._p1_a1`, `..._p2_a1`). |
| Status | Closed |

---

### BUG-017 Counter 11 is checked but never read

| Field | Value |
|---|---|
| ID | BUG-017 |
| Title | Counter 11 is checked but never read |
| Level | block |
| Found by | First full functional run on profile 0 (`runs/20261223_full_p0`), t_rv32d_pmu_scope_snapshot |
| Testcase | t_rv32d_pmu_scope_snapshot, CFG-RV32-2-P0 |
| Seed | 1 |
| Log | `runs/20261223_full_p0/t_rv32d_pmu_scope_snapshot/results.json:22` |
| Reproduction | From `verification/rv32_dual`: `python scripts/run_dut.py run t_rv32d_pmu_scope_snapshot --run-id repro` |
| Symptom | CK-PMS-03: counter 11 = -1 (no read in the log) |
| Expected | The disabled counter reads zero |
| Root-cause analysis | `tests/t_rv32d_pmu_scope_snapshot.py:59` (version before the change). The snapshot read counters 0 to 10 only |
| Evidence | Failing result above; after the change `runs/20261223_tbfix1/t_rv32d_pmu_scope_snapshot/results.json` is PASS on the unchanged RTL. |
| Classification | Testbench defect |
| Confidence | FACT: failing and passing runs on the same RTL build |
| Severity | Low: false failure of the check; no RTL effect |
| Proposed action | Update document: confirm the applied testbench change - the snapshot reads 12 counters (`tests/t_rv32d_pmu_scope_snapshot.py:59`). Fail before / pass after: t_rv32d_pmu_scope_snapshot, runs 20261223_full_p0 and 20261223_tbfix1 |
| Conclusion | The testbench, not the RTL, caused the failure; the change is applied and awaits confirmation |
| Engineer Confirmation | Update document |
| Engineer | Project owner (user), chat decision |
| Date | 2026-12-23 |
| Resolution | Confirmed by the owner in chat, 2026-12-23, recorded by the AI agent. Testbench change: commit `08d939f`. Fail before: `runs/20261223_full_p0`; pass after: `runs/20261223_tbfix1` (t_rv32d_pmu_scope_snapshot, P0, seed 1). Regression on the final RTL: PASS on P0, P1 and P2 (`runs/20261223_bug010_after_p0_a1`, `..._p1_a1`, `..._p2_a1`). |
| Status | Closed |

---

### BUG-018 Held-refill tests need hart 1 instruction fetches that the held port cannot serve

| Field | Value |
|---|---|
| ID | BUG-018 |
| Title | Held-refill tests need hart 1 instruction fetches that the held port cannot serve |
| Level | block |
| Found by | First full functional run on profile 0 (`runs/20261223_full_p0`), t_rv32d_no_timeout_hold |
| Testcase | t_rv32d_no_timeout_hold, CFG-RV32-2-P0 |
| Seed | 1 |
| Log | `runs/20261223_full_p0/t_rv32d_no_timeout_hold/results.json:8` |
| Reproduction | From `verification/rv32_dual`: `python scripts/run_dut.py run t_rv32d_no_timeout_hold --run-id repro` |
| Symptom | CK-HLD-01: hart 1 finishes 9084 cycles after the hold ends. The same cause gives CK-RST-05 in t_rv32d_reset_inflight (`runs/20261223_full_p0/t_rv32d_reset_inflight/results.json:50`): reset comes after the hold |
| Expected | REQ-MEM-013: independent lines progress only with independent resources |
| Root-cause analysis | `tests/t_rv32d_no_timeout_hold.py:57` and `tests/t_rv32d_reset_inflight.py:58` (version before the change). External refills share AXI ID 9, so AXI ordering also holds the instruction refill of hart 1 at 0x80000360. This is allowed by the specification |
| Evidence | Failing result above; after the change `runs/20261223_tbfix1/t_rv32d_no_timeout_hold/results.json` is PASS on the unchanged RTL. |
| Classification | Testbench defect |
| Confidence | FACT: failing and passing runs on the same RTL build |
| Severity | Low: false failure of the check; no RTL effect |
| Proposed action | Update document: confirm the applied testbench change - hart 1 runs its code once to fill its caches before the port is held (`scripts/generators/rv32d_lib.py:92`); t_rv32d_reset_inflight also passes in 20261223_tbfix1. Fail before / pass after: t_rv32d_no_timeout_hold, runs 20261223_full_p0 and 20261223_tbfix1 |
| Conclusion | The testbench, not the RTL, caused the failure; the change is applied and awaits confirmation |
| Engineer Confirmation | Update document |
| Engineer | Project owner (user), chat decision |
| Date | 2026-12-23 |
| Resolution | Confirmed by the owner in chat, 2026-12-23, recorded by the AI agent. Testbench change: commit `08d939f`. Fail before: `runs/20261223_full_p0`; pass after: `runs/20261223_tbfix1` (t_rv32d_no_timeout_hold, P0, seed 1). Regression on the final RTL: PASS on P0, P1 and P2 (`runs/20261223_bug010_after_p0_a1`, `..._p1_a1`, `..._p2_a1`). |
| Status | Closed |

---

### BUG-019 Fatal-eviction test relies on the blocked hart and compares two clock bases

| Field | Value |
|---|---|
| ID | BUG-019 |
| Title | Fatal-eviction test relies on the blocked hart and compares two clock bases |
| Level | block |
| Found by | First full functional run on profile 0 (`runs/20261223_full_p0`), t_rv32d_fatal_llc_eviction |
| Testcase | t_rv32d_fatal_llc_eviction, CFG-RV32-2-P0 |
| Seed | 1 |
| Log | `runs/20261223_tbfix1/t_rv32d_fatal_llc_eviction/results.json:61` |
| Reproduction | From `verification/rv32_dual`: `python scripts/run_dut.py run t_rv32d_fatal_llc_eviction --run-id repro` |
| Symptom | First run stopped by hand after hart 0 made no progress; the next version reported a retry (CK-FAT-06) and one error instead of two |
| Expected | REQ-ERR-003: the failed line stays locked until reset; no automatic retry |
| Root-cause analysis | `tests/t_rv32d_fatal_llc_eviction.py:59` and `scripts/evaluate_run.py:236` (version before the change). Hart 0 drove the checkpoints although it can stay blocked by the failed line. The LLC then admits only a few more misses, so the 5th writeback never came. The retry check compared the BFM cycle count with the monitor count, which is about 17 cycles ahead, and so matched the failed write itself |
| Evidence | Failing result above; after the change `runs/20261223_tbfix2/t_rv32d_fatal_llc_eviction/results.json` is PASS on the unchanged RTL. Four errors were injected and no retry was seen. That version still failed on P1 (`runs/20261223_full_p1`: one error only), because the 17th writeback came before the sweep filled the 256 KiB LLC; with the 400th writeback the test passes on P0, P1 and P2 (`runs/20261223_fatfix_p0`, `runs/20261223_bug008_after_p1`, `runs/20261223_fatfix_p2`), and again after the BUG-021 fix (`runs/20261223_bug021_r3_p0_a1`, `..._p1_a1`, `..._p2_a1`). |
| Classification | Testbench defect |
| Confidence | FACT: failing and passing runs on the same RTL build |
| Severity | Medium: false failure of the check; no RTL effect |
| Proposed action | Update document: confirm the applied testbench change - hart 1 drives the checkpoints from warm caches, errors start at the 400th writeback, and the retry check uses the monitor log only and fails when no error occurs (`scripts/evaluate_run.py:237`). Fail before / pass after: t_rv32d_fatal_llc_eviction, runs 20261223_full_p1 and 20261223_bug008_after_p1 |
| Conclusion | The testbench, not the RTL, caused the failure; the change is applied and awaits confirmation |
| Engineer Confirmation | Update document |
| Engineer | Project owner (user), chat decision |
| Date | 2026-12-23 |
| Resolution | Confirmed by the owner in chat, 2026-12-23, recorded by the AI agent. Test and evaluator change: commit `08d939f`. Fail before: `runs/20261223_full_p1`; pass after: `runs/20261223_bug008_after_p1` (t_rv32d_fatal_llc_eviction, P1, seed 1). Regression on the final RTL: PASS on P0, P1 and P2 (`runs/20261223_bug010_after_p0_a1`, `..._p1_a1`, `..._p2_a1`). |
| Status | Closed |

---

### BUG-020 MMU test flag lies outside the page mapped for hart 0

| Field | Value |
|---|---|
| ID | BUG-020 |
| Title | MMU test flag lies outside the page mapped for hart 0 |
| Level | block |
| Found by | First full functional run on profile 0 (`runs/20261223_full_p0`), t_rv32d_sv32_mmu |
| Testcase | t_rv32d_sv32_mmu, CFG-RV32-2-P0 |
| Seed | 1 |
| Log | `runs/20261223_full_p0/t_rv32d_sv32_mmu/results.json:15` |
| Reproduction | From `verification/rv32_dual`: `python scripts/run_dut.py run t_rv32d_sv32_mmu --run-id repro` |
| Symptom | CK-SV-02, -03, -05, -05b and watchdog expired: endless page faults on 0x80400010 |
| Expected | The flag is reachable in S mode |
| Root-cause analysis | `tests/t_rv32d_sv32_mmu.py:70` (version before the change). The flag was placed after `.org 0x80400000`, outside the 4 MiB identity page |
| Evidence | Failing result above; after the change `runs/20261223_tbfix1/t_rv32d_sv32_mmu/results.json` is PASS on the unchanged RTL. |
| Classification | Testbench defect |
| Confidence | FACT: failing and passing runs on the same RTL build |
| Severity | Low: false failure of the check; no RTL effect |
| Proposed action | Update document: confirm the applied testbench change - the flag is defined before that section (`tests/t_rv32d_sv32_mmu.py:65`). Fail before / pass after: t_rv32d_sv32_mmu, runs 20261223_full_p0 and 20261223_tbfix1 |
| Conclusion | The testbench, not the RTL, caused the failure; the change is applied and awaits confirmation |
| Engineer Confirmation | Update document |
| Engineer | Project owner (user), chat decision |
| Date | 2026-12-23 |
| Resolution | Confirmed by the owner in chat, 2026-12-23, recorded by the AI agent. Testbench change: commit `08d939f`. Fail before: `runs/20261223_full_p0`; pass after: `runs/20261223_tbfix1` (t_rv32d_sv32_mmu, P0, seed 1). Regression on the final RTL: PASS on P0, P1 and P2 (`runs/20261223_bug010_after_p0_a1`, `..._p1_a1`, `..._p2_a1`). |
| Status | Closed |

---

### BUG-021 Deadlock when two harts store to the same Shared line

| Field | Value |
|---|---|
| ID | BUG-021 |
| Title | A cache with a miss that has no grant yet refuses the probe of the peer, and the CCU waits for that probe before it serves the miss |
| Level | block |
| Found by | Profile 1 regression after the BUG-008 fix |
| Testcase | t_rv32d_mesi_random_litmus, CFG-RV32-2-P1 (also P0 and P2 with other seeds) |
| Seed | 1 (P1); 2 (P0 and P2) |
| Log | `runs/20261223_bug008_after_p1/t_rv32d_mesi_random_litmus/watchdog.ndjson:1`; `docs/bug_fix/BUG-021/probe_trace_new_p0.txt:13` |
| Reproduction | From `verification/rv32_dual`, with the BUG-008 fix in the RTL: `python scripts/run_dut.py run t_rv32d_mesi_random_litmus --profile 1 --run-id repro` |
| Symptom | Both harts stop retiring near cycle 43800, no AXI traffic follows, and the watchdog expires at 8000000 cycles. With 12 BFM seeds 7 hang on P0, 6 on P1 and 9 on P2 |
| Expected | REQ-MEM-020: freedom from deadlock, seen as completion within the cycle budget (CK-RND-06) |
| Root-cause analysis | `rtl/common/modified/hpdcache/rtl/src/hpdcache_miss_handler.sv:678` reports the line busy while a miss is pending; the exception at `:680` for a request without a grant covers atomic upgrades only. Two stores to a Shared line then wait for each other: the CCU holds the second request until the probe of the first is answered |
| Evidence | Built-in monitor: PREPARE for line 0x800401c held on hart 0 with `busy: mshr=1 pipeline=0 uc_atomic=0`. RTL before the BUG-008 fix, same 12 seeds on P0: no hang, because loads after a store miss took M and lines were rarely shared. Trial of the one-line fix on a copy: 72 litmus runs (24 seeds on each profile) PASS |
| Classification | RTL defect |
| Confidence | FACT: monitor trace, RTL source and trial agree |
| Severity | Critical: both harts stop until reset. The file is shared by the RV32, 64-bit and pipe profiles; only RV32 was simulated |
| Proposed action | Fix RTL: let the probe pass for any request without a grant. Plan: `docs/bug_fix/BUG-021/fix_plan.md`. Fail before / pass after: t_rv32d_mesi_random_litmus on P1, seed 1 |
| Conclusion | An older defect that the BUG-008 fix makes frequent; both fixes belong together |
| Engineer Confirmation | Fix RTL |
| Engineer | Project owner (user), chat decision |
| Date | 2026-12-23 |
| Resolution | Recorded by the AI agent from the owner's approval of `docs/bug_fix/BUG-021/fix_plan.md`: one line changed in `hpdcache_miss_handler.sv:680`. Fail before: t_rv32d_mesi_random_litmus on P1, seed 1, `runs/20261223_bug008_after_p1`; pass after: the same test and seed, `runs/20261223_bug021_r3_p1_a1` (`docs/bug_fix/BUG-021/runs.json`). Full regression with the fixes of BUG-008, BUG-009 and BUG-021: 26 of 28 tests PASS on each of P0, P1 and P2 (`runs/20261223_bug021_r3_p0_a1`, `..._p1_a1`, `..._p2_a1`); t_rv32d_mmio_error and t_rv32d_region_routing fail only on the BUG-010 checks. Litmus with 24 seeds on each profile: 72 of 72 PASS (`docs/bug_fix/BUG-021/seed_sweep_after.txt`). Elaboration of the rv32, rv64, pipe64 and pipe32 branches: 0 errors, 0 new lint warnings. Runs `20261223_bug021_after_p0` and `20261223_bug021_r2_p0` are not evidence: the runner stopped 10 and 12 of their tests because host RAM was low. Not covered: 4 harts, 64-bit and pipe simulation, and a proof that no probe can pass after a grant. Later regression with the BUG-010 fix: 28 of 28 on each profile and 72 of 72 litmus runs (`docs/bug_fix/BUG-010/seed_sweep_after.txt`). Commit `c9a36f2` |
| Status | Closed |

---

### BUG-022 TC-09 no longer stalls an MMIO read after the BUG-010 fix

| Field | Value |
|---|---|
| ID | BUG-022 |
| Title | The NOPs of TC-09 no longer move the MMIO reads to the other clock parity, so the required assertion MMIO-03 is never exercised |
| Level | block |
| Found by | Simulation of the coherence_fix flows for BUG-006 |
| Testcase | TC-09 of `verification/rv32_profile` (`tests.py`), 64-bit cluster, 4 harts, profile 0 |
| Seed | not random |
| Log | `docs/bug_fix/BUG-006/sim_results.txt:9` (TC-09 with the test before `b82c9af`) |
| Reproduction | With `verification/rv32_profile/tests.py` of commit `7f37087`, from `verification/rv32_dual`: `python docs/bug_fix/BUG-006/sim_flows.py build now64`, then `... run now64 TC-09` |
| Symptom | 11 of 11 value and order checks pass, 0 assertion failures, but MMIO-03 (AR stable while ARREADY is low) has 0 hits and the test reports FAIL |
| Expected | At least one MMIO read waits for ARREADY, so that MMIO-03 is exercised (test plan of TC-09) |
| Root-cause analysis | `verification/rv32_profile/tests.py:596` placed 0 to 3 NOPs before four reads to change their clock parity. Since the BUG-010 fix an MMIO store retires only after its response; the NOPs fit in the 8-entry scoreboard and finish while the store waits. Waveform: all six reads of hart 0 start exactly 10 cycles after the response of the store before them, always on a cycle with ARREADY high |
| Evidence | Control build that differs only in the three RTL files of BUG-010: the old test passes with 7 hits; with the BUG-010 files it has 0 hits on cf_fix and on the current 64-bit cluster. The new test passes on all three with 5, 2 and 2 hits, and on the current RV32 cluster (4 harts) |
| Classification | Testbench defect |
| Confidence | FACT: control build, waveform and trial agree |
| Severity | Low: false failure; no RTL effect. The `rv32_profile` tests were not run before BUG-010 was pushed, so `main` had this failure from `c9a36f2` until `b82c9af` |
| Proposed action | Update document: confirm the applied test change - 8 more NOPs before each of the four reads; checks and expected values unchanged. Fail before / pass after: TC-09 on now64 and cf_fix |
| Conclusion | The RTL behaves as intended; the test stimulus depended on the old store timing. The change was made on the owner's request in chat and is in commit `b82c9af` |
| Engineer Confirmation | Update document |
| Engineer | Project owner (user), chat decision |
| Date | 2026-12-23 |
| Resolution | Confirmed by the owner in chat, 2026-12-23, recorded by the AI agent. Test change: commit `b82c9af`. TC-09, 4 harts, profile 0: fail before and pass after on cf_fix and on the current 64-bit cluster; pass after on the current RV32 cluster (`docs/bug_fix/BUG-006/sim_results.txt`). The other tests run on these clusters also pass. Not run: 2 harts, profiles 1 and 2 |
| Status | Closed |

---

### BUG-023 hpmcounter3h always reads 0 on RV32

| Field | Value |
|---|---|
| ID | BUG-023 |
| Title | The read-only shadow `hpmcounter3h` (0xC83) returns 0 instead of the high half of counter 3; `hpmcounter4h` to `8h` use an array index out of range |
| Level | block |
| Found by | Source review of the 80 lint waivers for BUG-005 |
| Testcase | `docs/bug_fix/BUG-023/hpm_shadow.py` (new), RV32 cluster, profile 0 |
| Seed | not random |
| Log | `runs/bug023_before_4h/sim.log:11` (first failing check: hart 1, check 3, `uhi3`) |
| Reproduction | From `verification/rv32_dual`: `python docs/bug_fix/BUG-023/hpm_shadow.py ../rv32_profile/build/rv32_4h_p0_now32/Vtb_rv32_cluster.exe runs/bug023_before_4h 4` |
| Symptom | After 0xA0000003 is written to `mhpmcounter3h`, `mhpmcounter3h` reads it back but `hpmcounter3h` reads 0; same on all four harts (92 checks pass, 4 fail) |
| Expected | REQ-XL-013 and FEAT-102 (Zihpm) of the RV32 HDS; RISC-V privileged specification: `hpmcounterNh` is the read-only shadow of `mhpmcounterNh` |
| Root-cause analysis | `rtl/common/modified/cva6/core/perf_counters.sv:211` compares with `>` where the other ranges use `>=`, so 0xC83 matches no branch. Line 213 subtracts the base 0xB83 instead of 0xC83: the index becomes 0x102 to 0x106 for a 6-entry array. Verilator drops the upper bits and returns the right counter; a simulator may return X. Same code in `rtl/pipe_profile/common/modified/cva6/core/perf_counters.sv:227` and `:229`, and in the CVA6 upstream reference copy |
| Evidence | Log above. Trial fix on copied sources, RV32 cluster, 2 harts: `runs/bug023_rv32_trial/sim.log` 48 of 48 checks pass, TC-01 to TC-10 pass. RV32 pipe cluster (PIPE = 3, optional timing groups off, 2 harts, profile 0): current RTL `runs/bug023_pipe32_before/sim.log` 2 of 48 checks fail (`uhi3` on both harts), trial fix `runs/bug023_pipe32_trial/sim.log` 48 of 48 pass; TC-01 to TC-10 pass on both. t_rv32d_counters_pmu does not read the user shadows, so the campaign did not see the defect |
| Classification | RTL defect |
| Confidence | FACT: simulated on the RV32 and the RV32 pipe cluster; the wrong index is found by source reading |
| Severity | Medium: user software reads a wrong 64-bit value of counter 3 once its high half is not 0; no effect on the 64-bit clusters, which have no high-half CSRs |
| Proposed action | Fix RTL: two lines in each of the two files (`docs/bug_fix/BUG-023/fix_plan.md`). Fail before / pass after: `hpm_shadow.py`; also read `hpmcounter3h` in t_rv32d_counters_pmu |
| Conclusion | Real defect inherited from upstream; the fix is small and local |
| Engineer Confirmation | Fix RTL |
| Engineer | Project owner (user), chat decision |
| Date | 2026-12-24 |
| Resolution | Plan approved by the owner in chat, 2026-12-24, recorded by the AI agent. Two lines changed in each of the two `perf_counters.sv` files. t_rv32d_counters_pmu, extended with a read of `hpmcounter3h`, 2 harts, profile 0: `20261224_bug023_before_p0` FAIL (CK-CNT-03 only), `20261224_bug023_after_p0` PASS; t_rv32d_smoke, t_rv32d_boot_identity and t_rv32d_pmu_scope_snapshot PASS. The fixed files are byte-identical to the trial copies, so the trial results above apply to both clusters. Lint: no new message on the rv32, rv64, pipe32 and pipe64 branches; lint matrix 0 errors, 0 warnings on six configurations. Full regression, 28 tests, 2 harts: 28 of 28 PASS on profiles 0, 1 and 2 (`20261224_bug023_full_p0_a1`, `_p1_a1` and `_a2`, `_p2_a1` and `_a2`; `_a2` holds the tests that the RAM guard or a pause stopped in `_a1`). Not run: 4 harts and 64-bit simulation after the fix. Commit `bdaadee` |
| Status | Closed |

---

### BUG-024 Twelve RV64-only scalar-crypto encodings execute on RV32 instead of trapping

| Field | Value |
|---|---|
| ID | BUG-024 |
| Title | The decoder accepts aes64es, aes64esm, aes64ds, aes64dsm, aes64ks2, aes64ks1i, aes64im, sha512sum0, sha512sum1, sha512sig0 and sha512sig1 with XLEN = 32 |
| Level | block |
| Found by | Directed sweep written for the code-coverage review, 2026-12-24 |
| Testcase | t_rv32d_swp_illegal, check CK-SIL-02; CFG-RV32-2, profile 0 |
| Seed | 1 |
| Log | `runs/20261224_swpC_p0_a1/t_rv32d_swp_illegal/results.json`, first failing record slot 0x80060340 |
| Reproduction | From `verification/rv32_dual`: `VLSIT_COV=1 python scripts/run_dut.py` with test `t_rv32d_swp_illegal`, profile 0, seed 1 |
| Symptom | 12 encodings (aes64ks1i with two round numbers) write a result and raise no exception; the 20 other RV64-only bit-manipulation encodings and all RV64-only I/M/A encodings of the test trap correctly |
| Expected | REQ-XL-003 of the RV32 HDS: RV64-only instructions raise an illegal-instruction exception. The scalar cryptography extension defines aes64* and the one-operand sha512* instructions for RV64 only |
| Root-cause analysis | `rtl/common/modified/cva6/core/decoder.sv:913`, `:921`, `:929`, `:993`, `:1001` (OP group) and `:1194`, `:1197`, `:1212` to `:1221` (OP-IMM group) test only `CVA6Cfg.ZKN`; the RV32-only neighbours test `IS_XLEN32`. The RV32 and the pipeline builds use the same file |
| Evidence | Run above; expected cause 2 with tval = encoding, got no trap in all 12 records. Software effect: code built for RV64 or a wrong binary runs with undefined results instead of trapping |
| Classification | RTL defect |
| Confidence | FACT: simulated, and the condition is read in the source |
| Severity | Medium: architectural non-conformance; legal RV32 code never contains these encodings |
| Proposed action | Fix RTL: add `CVA6Cfg.IS_XLEN64` to the conditions. Fail before / pass after: t_rv32d_swp_illegal. A fix plan needs the approval of the owner. Trial on copied RTL, 2026-12-25: 43 of 43 tests PASS on profile 0; plan `docs/bug_fix/BUG-024/fix_plan.md` |
| Conclusion | Real defect in the shared decoder; local change without timing effect expected |
| Engineer Confirmation | Fix RTL |
| Engineer | Project owner (user), chat decision |
| Date | 2026-12-25 |
| Resolution | Plan approved by the owner in chat, 2026-12-25, recorded by the AI agent. Fail before, pass after: t_rv32d_swp_illegal, `20261225_bug024_before2_p0_a3` FAIL, `20261225_bug024r_p0_a1` PASS. Regression on the fixed RTL, 43 tests, 2 harts, seed 1: 43 of 43 PASS on profiles 0, 1 and 2 (`20261225_bug024r_p0_a1`/`_a2`, `20261225_bug024_p1_a1`, `20261225_bug024_p2_a1`/`_a2`; an `_a2` run repeats tests that the runner stopped in `_a1` for low memory). Lint of the rv32, rv64, pipe32 and pipe64 branches: 0 errors, one new message (unused parameter `MSTATUSH_MBE`). Pipe profile, 32-bit, 2 harts, PIPE 0: general suite 13 of 13 PASS, no test aimed at this bug. Regression repeated on the present RTL (HEAD `92b904c`, which changed `load_unit.sv` after the builds of 2026-12-26, plus the fixes of BUG-024 to BUG-031, BUG-033 and BUG-034): 63 of 63 PASS on profile 0 (`20261227_c86ee47_p0_a1`), profile 1 (`20261227_c86ee47_p1_a1`) and profile 2 (`20261227_c86ee47_p2_a1`, `_a2`, `20261227_c86ee47r_p2_a4`), 2 harts, seed 1; the other attempts were stopped by the runner for low memory. Lint of the four branches: no new message. Lint matrix and port audit PASS (`20261227_c86ee47_static2`), after two accepted waivers of `load_unit.sv` were moved to their new line numbers (686 to 747, 691 to 752). Not run: 4 harts, 64-bit simulation, PIPE 1 to 3. Commits `c9181ff` (RTL) and `bdccab3` (tests, records) |
| Status | Closed |

---

### BUG-025 With mstatush.MBE = 1 an AMO returns its old value without byte reversal

| Field | Value |
|---|---|
| ID | BUG-025 |
| Title | In big-endian M mode the write data of an AMO is byte-reversed but the value returned in rd is not |
| Level | block |
| Found by | Directed sweep written for the code-coverage review, 2026-12-24 |
| Testcase | t_rv32d_swp_csr, check CK-SCS-08; CFG-RV32-2, profile 0. Since 2026-12-25 the check expects MBE = 0, as proposed |
| Seed | 1 |
| Log | `runs/20261224_swpC_p0_a1/t_rv32d_swp_csr/results.json`, slot 0x80061e80 |
| Reproduction | From `verification/rv32_dual`: `VLSIT_COV=1 python scripts/run_dut.py` with test `t_rv32d_swp_csr`, profile 0, seed 1 |
| Symptom | After `sw` of 0x11223344 with MBE = 1, `amoadd.w rd, zero` returns 0x44332211; `lw`, `lh`, `lhu`, `sw`, `sh` in the same mode are correct |
| Expected | RISC-V privileged specification, mstatush.MBE: controls the endianness of all explicit M-mode data accesses, which includes AMOs. The CSR reads back 1, so the mode is implemented |
| Root-cause analysis | `rtl/common/modified/cva6/core/store_unit.sv:298` to `:309` reverses the AMO operand; the result path `rtl/common/modified/cva6/core/commit_stage.sv:341` takes `amo_resp_i.result` unchanged. The cache also performs the arithmetic on the reversed operand and memory word, so AMOADD, AMOMIN and AMOMAX with a carry or an ordering compute a wrong sum or choice (from reading the source; not simulated) |
| Evidence | Run above |
| Classification | RTL defect |
| Confidence | FACT for the returned value (simulated); HYPOTHESIS for the arithmetic |
| Severity | Medium: only software that sets MBE is affected; the HDS does not mention big-endian operation |
| Proposed action | Owner decision: either `Fix RTL` (reverse in the AMO path and compute on native order) or make MBE read-only 0, which the ISA allows and which is the smaller change. Trial on copied RTL, 2026-12-25: 43 of 43 tests PASS on profile 0; plan `docs/bug_fix/BUG-024/fix_plan.md` |
| Conclusion | Big-endian mode is only partly implemented; making MBE read-only 0 removes the case |
| Engineer Confirmation | Fix RTL |
| Engineer | Project owner (user), chat decision |
| Date | 2026-12-25 |
| Resolution | Plan approved by the owner in chat, 2026-12-25, recorded by the AI agent (MBE read-only 0). Fail before, pass after: t_rv32d_swp_csr, `20261225_bug024_before2_p0_a1` FAIL, `20261225_bug024r_p0_a1` PASS. Regression on the fixed RTL, 43 tests, 2 harts, seed 1: 43 of 43 PASS on profiles 0, 1 and 2 (`20261225_bug024r_p0_a1`/`_a2`, `20261225_bug024_p1_a1`, `20261225_bug024_p2_a1`/`_a2`; an `_a2` run repeats tests that the runner stopped in `_a1` for low memory). Lint of the rv32, rv64, pipe32 and pipe64 branches: 0 errors, one new message (unused parameter `MSTATUSH_MBE`). Pipe profile, 32-bit, 2 harts, PIPE 0: general suite 13 of 13 PASS, no test aimed at this bug. Regression repeated on the present RTL (HEAD `92b904c`, which changed `load_unit.sv` after the builds of 2026-12-26, plus the fixes of BUG-024 to BUG-031, BUG-033 and BUG-034): 63 of 63 PASS on profile 0 (`20261227_c86ee47_p0_a1`), profile 1 (`20261227_c86ee47_p1_a1`) and profile 2 (`20261227_c86ee47_p2_a1`, `_a2`, `20261227_c86ee47r_p2_a4`), 2 harts, seed 1; the other attempts were stopped by the runner for low memory. Lint of the four branches: no new message. Lint matrix and port audit PASS (`20261227_c86ee47_static2`), after two accepted waivers of `load_unit.sv` were moved to their new line numbers (686 to 747, 691 to 752). Not run: 4 harts, 64-bit simulation, PIPE 1 to 3. Commits `c9181ff` (RTL) and `bdccab3` (tests, records) |
| Status | Closed |

---

### BUG-026 pmpaddr of a NAPOT entry always reads bit 0 = 1

| Field | Value |
|---|---|
| ID | BUG-026 |
| Title | A NAPOT entry programmed for 8 bytes (pmpaddr bit 0 = 0) reads back as a 16-byte entry |
| Level | block |
| Found by | Directed sweep written for the code-coverage review, 2026-12-24 |
| Testcase | t_rv32d_swp_csr, check CK-SCS-06m; CFG-RV32-2, profile 0 |
| Seed | 1 |
| Log | `runs/20261224_swpC_p0_a1/t_rv32d_swp_csr/results.json`, slot 0x800619d0 |
| Reproduction | From `verification/rv32_dual`: `VLSIT_COV=1 python scripts/run_dut.py` with test `t_rv32d_swp_csr`, profile 0, seed 1 |
| Symptom | Written 0x20010404, read 0x20010405; the match itself uses 8 bytes (the permission items of the same entry pass) |
| Expected | Privileged specification, PMP: with grain G >= 2 the bits G-2:0 of a NAPOT entry read as ones. The implementation has an 8-byte grain (G = 1), for which no bit is read-only one |
| Root-cause analysis | `rtl/common/modified/cva6/core/csr_regfile.sv:1016` to `:1022` forces bit 0 to 1 for NA4 and NAPOT on a read; the same code is in `rtl/pipe_profile/common/modified/cva6/core/csr_regfile.sv:1073` to `:1078` |
| Evidence | Run above |
| Classification | RTL defect |
| Confidence | FACT: simulated |
| Severity | Low: only a read-modify-write of an 8-byte NAPOT entry silently doubles its size; the protection itself is correct |
| Proposed action | Fix RTL: return the stored bit for NAPOT. Fail before / pass after: t_rv32d_swp_csr. Trial on copied RTL, 2026-12-25: 43 of 43 tests PASS on profile 0; plan `docs/bug_fix/BUG-024/fix_plan.md` |
| Conclusion | Inherited from upstream; small read-path error |
| Engineer Confirmation | Fix RTL |
| Engineer | Project owner (user), chat decision |
| Date | 2026-12-25 |
| Resolution | Plan approved by the owner in chat, 2026-12-25, recorded by the AI agent. Fail before, pass after: t_rv32d_swp_csr, `20261225_bug024_before2_p0_a1` FAIL, `20261225_bug024r_p0_a1` PASS. Regression on the fixed RTL, 43 tests, 2 harts, seed 1: 43 of 43 PASS on profiles 0, 1 and 2 (`20261225_bug024r_p0_a1`/`_a2`, `20261225_bug024_p1_a1`, `20261225_bug024_p2_a1`/`_a2`; an `_a2` run repeats tests that the runner stopped in `_a1` for low memory). Lint of the rv32, rv64, pipe32 and pipe64 branches: 0 errors, one new message (unused parameter `MSTATUSH_MBE`). Pipe profile, 32-bit, 2 harts, PIPE 0: general suite 13 of 13 PASS, no test aimed at this bug. Regression repeated on the present RTL (HEAD `92b904c`, which changed `load_unit.sv` after the builds of 2026-12-26, plus the fixes of BUG-024 to BUG-031, BUG-033 and BUG-034): 63 of 63 PASS on profile 0 (`20261227_c86ee47_p0_a1`), profile 1 (`20261227_c86ee47_p1_a1`) and profile 2 (`20261227_c86ee47_p2_a1`, `_a2`, `20261227_c86ee47r_p2_a4`), 2 harts, seed 1; the other attempts were stopped by the runner for low memory. Lint of the four branches: no new message. Lint matrix and port audit PASS (`20261227_c86ee47_static2`), after two accepted waivers of `load_unit.sv` were moved to their new line numbers (686 to 747, 691 to 752). Not run: 4 harts, 64-bit simulation, PIPE 1 to 3. Commits `c9181ff` (RTL) and `bdccab3` (tests, records) |
| Status | Closed |

---

### BUG-027 An ebreak that enters Debug Mode also overwrites mepc, mcause, mtval and mstatus

| Field | Value |
|---|---|
| ID | BUG-027 |
| Title | With dcsr.ebreakm = 1 an M-mode ebreak enters Debug Mode and performs a trap to M mode at the same time |
| Level | block |
| Found by | Directed sweep written for the code-coverage review, 2026-12-24 |
| Testcase | t_rv32d_swp_debug, check CK-SDB-04; CFG-RV32-2, profile 0 |
| Seed | 1 |
| Log | `runs/20261224_diag_step_store/results.json`, slots 0x80060220 to 0x80060240 |
| Reproduction | From `verification/rv32_dual`: `VLSIT_COV=1 python scripts/run_dut.py` with test `t_rv32d_swp_debug`, profile 0, seed 1 |
| Symptom | mepc, mcause and mtval were 0 before the ebreak; after dret they hold the ebreak address, 3 and the ebreak address |
| Expected | RISC-V Debug Specification 0.13.2 (REF-007), Debug Mode entry: the hart saves pc and mode in dpc and dcsr; no trap is taken, so the trap CSRs keep their value. REQ-DBG-001 |
| Root-cause analysis | `rtl/common/modified/cva6/core/csr_regfile.sv`: the trap branch (M-mode part `:2220` to `:2245`) runs for every valid exception outside Debug Mode, also for a BREAKPOINT that `:2286` to `:2313` turns into a Debug Mode entry; same structure in `rtl/pipe_profile/common/modified/cva6/core/csr_regfile.sv:2417` and `:2483` |
| Evidence | Run above; mstatus.MIE/MPIE/MPP are written by the same branch (from reading the source) |
| Classification | RTL defect |
| Confidence | FACT for mepc, mcause, mtval; INFERENCE for mstatus |
| Severity | Medium: a software breakpoint inside a trap handler destroys the state of the handler; code without a debugger is not affected |
| Proposed action | Fix RTL: do not write the trap CSRs when the breakpoint enters Debug Mode. Fail before / pass after: t_rv32d_swp_debug. Trial on copied RTL, 2026-12-25: 43 of 43 tests PASS on profile 0; plan `docs/bug_fix/BUG-024/fix_plan.md` |
| Conclusion | Real defect of the debug entry |
| Engineer Confirmation | Fix RTL |
| Engineer | Project owner (user), chat decision |
| Date | 2026-12-25 |
| Resolution | Plan approved by the owner in chat, 2026-12-25, recorded by the AI agent. Fail before, pass after: t_rv32d_swp_debug, `20261225_bug024_before2_p0_a1` FAIL, `20261225_bug024r_p0_a1` PASS. Regression on the fixed RTL, 43 tests, 2 harts, seed 1: 43 of 43 PASS on profiles 0, 1 and 2 (`20261225_bug024r_p0_a1`/`_a2`, `20261225_bug024_p1_a1`, `20261225_bug024_p2_a1`/`_a2`; an `_a2` run repeats tests that the runner stopped in `_a1` for low memory). Lint of the rv32, rv64, pipe32 and pipe64 branches: 0 errors, one new message (unused parameter `MSTATUSH_MBE`). Pipe profile, 32-bit, 2 harts, PIPE 0: general suite 13 of 13 PASS, no test aimed at this bug. Regression repeated on the present RTL (HEAD `92b904c`, which changed `load_unit.sv` after the builds of 2026-12-26, plus the fixes of BUG-024 to BUG-031, BUG-033 and BUG-034): 63 of 63 PASS on profile 0 (`20261227_c86ee47_p0_a1`), profile 1 (`20261227_c86ee47_p1_a1`) and profile 2 (`20261227_c86ee47_p2_a1`, `_a2`, `20261227_c86ee47r_p2_a4`), 2 harts, seed 1; the other attempts were stopped by the runner for low memory. Lint of the four branches: no new message. Lint matrix and port audit PASS (`20261227_c86ee47_static2`), after two accepted waivers of `load_unit.sv` were moved to their new line numbers (686 to 747, 691 to 752). Not run: 4 harts, 64-bit simulation, PIPE 1 to 3. Commits `c9181ff` (RTL) and `bdccab3` (tests, records) |
| Status | Closed |

---

### BUG-028 Embedded assertion commit_and_flush stops the simulation when a store is single-stepped

| Field | Value |
|---|---|
| ID | BUG-028 |
| Title | `store_buffer.sv` asserts that commit and flush never coincide; a single-stepped store does both and is correct |
| Level | block |
| Found by | Directed sweep written for the code-coverage review, 2026-12-24 |
| Testcase | t_rv32d_swp_debug, first version with a stepped `sw`; CFG-RV32-2, profile 0 |
| Seed | 1 |
| Log | `runs/20261224_swpC_p0_a1/t_rv32d_swp_debug/sim.log`, line with `store_buffer.sv:366` |
| Reproduction | From `verification/rv32_dual`: `VLSIT_COV=1 python scripts/run_dut.py` with test `t_rv32d_swp_debug`, profile 0, seed 1 |
| Symptom | Simulation stops with `$stop` at the first stepped store |
| Expected | The debug specification lets a store be stepped; the store completes |
| Root-cause analysis | `rtl/common/modified/cva6/core/csr_regfile.sv:2331` requests Debug Mode in the clock in which the stepped instruction commits, the controller flushes in the same clock (`controller.sv:240`), and `rtl/common/modified/cva6/core/store_buffer.sv:364` to `:366` forbids this. The logic moves the committed entry to the commit queue before it clears the speculative queue (`:176` to `:201`), so no store is lost. `uc_store_not_flushed` has the same limit for an uncached store (from reading the source; not simulated) |
| Evidence | Diagnostic run `runs/20261224_diag_step_store` with the same binary and program and `+verilator+error+limit+50`: one assertion message, the stepped store is in memory (value 41 read back). t_rv32d_debug_step_store stops at the same assertion in `runs/20261225_bug024_before2_p0_a1` |
| Classification | RTL defect |
| Confidence | FACT: simulated |
| Severity | Low: simulation only; synthesis ignores the assertion |
| Proposed action | Fix RTL (assertion only): allow the coincidence when the flush comes from the single-step entry. Trial on copied RTL, 2026-12-25: 43 of 43 tests PASS on profile 0; plan `docs/bug_fix/BUG-024/fix_plan.md` |
| Conclusion | The data path is right, the assertion is too strict; it blocks any simulation with a debugger that steps stores |
| Engineer Confirmation | Fix RTL |
| Engineer | Project owner (user), chat decision |
| Date | 2026-12-25 |
| Resolution | Plan approved by the owner in chat, 2026-12-25, recorded by the AI agent. Fail before, pass after: t_rv32d_debug_step_store, `20261225_bug024_before2_p0_a1` FAIL, `20261225_bug024r_p0_a1` PASS. Regression on the fixed RTL, 43 tests, 2 harts, seed 1: 43 of 43 PASS on profiles 0, 1 and 2 (`20261225_bug024r_p0_a1`/`_a2`, `20261225_bug024_p1_a1`, `20261225_bug024_p2_a1`/`_a2`; an `_a2` run repeats tests that the runner stopped in `_a1` for low memory). Lint of the rv32, rv64, pipe32 and pipe64 branches: 0 errors, one new message (unused parameter `MSTATUSH_MBE`). Pipe profile, 32-bit, 2 harts, PIPE 0: general suite 13 of 13 PASS, no test aimed at this bug. Regression repeated on the present RTL (HEAD `92b904c`, which changed `load_unit.sv` after the builds of 2026-12-26, plus the fixes of BUG-024 to BUG-031, BUG-033 and BUG-034): 63 of 63 PASS on profile 0 (`20261227_c86ee47_p0_a1`), profile 1 (`20261227_c86ee47_p1_a1`) and profile 2 (`20261227_c86ee47_p2_a1`, `_a2`, `20261227_c86ee47r_p2_a4`), 2 harts, seed 1; the other attempts were stopped by the runner for low memory. Lint of the four branches: no new message. Lint matrix and port audit PASS (`20261227_c86ee47_static2`), after two accepted waivers of `load_unit.sv` were moved to their new line numbers (686 to 747, 691 to 752). Not run: 4 harts, 64-bit simulation, PIPE 1 to 3. Commits `c9181ff` (RTL) and `bdccab3` (tests, records). Supplement, 2026-12-28, plan approved by the owner in chat: the corrected assertion checks only that the store is not lost, no longer that commit and flush coincide only in a single step. New assertion `store_commit_flush_only_in_step` in `rtl/common/modified/cva6/core/cva6.sv:2259` and `rtl/pipe_profile/common/modified/cva6/core/cva6.sv:2362`, simulation only, no logic change. Lint of the rv32, rv64, pipe32 and pipe64 branches: 0 errors, no new message (`docs/bug_fix/BUG-028/lint_after_*.log`, local files, not in git). PASS on profile 0, 2 harts, seed 1: t_rv32d_debug_step_store, t_rv32d_swp_debug and t_rv32d_smoke (`20261228_b028_rv32_t1`); t_rv32d_debug_step_store with the 32-bit pipe RTL, PIPE 0 (`20261228_b028_pipe_t1`). Deliberate fault on a scratch copy (step flag held at 0, `docs/bug_fix/BUG-028/assert_check.py`): the assertion stops the simulation in both RTL sets (`20261228_b028_rv32_mut_t1`, `20261228_b028_pipe_mut_t1`); the same binaries without the fault PASS (`20261228_b028_rv32_ctl_t1`, `20261228_b028_pipe_ctl_t1`). Not run for the supplement: the other tests, profiles 1 and 2, 4 harts, 64-bit simulation, PIPE 1 to 3. Supplement commit `0530212` |
| Status | Closed |

---

### BUG-029 Single step over a trapping instruction stops one instruction too late

| Field | Value |
|---|---|
| ID | BUG-029 |
| Title | With dcsr.step = 1 a stepped ecall enters Debug Mode only after the first instruction of the trap handler has executed |
| Level | block |
| Found by | Directed sweep written for the code-coverage review, 2026-12-24 |
| Testcase | t_rv32d_swp_debug, check CK-SDB-03; CFG-RV32-2, profile 0 |
| Seed | 1 |
| Log | `runs/20261224_diag_step_store/results.json`, slot 0x80060178 |
| Reproduction | From `verification/rv32_dual`: `VLSIT_COV=1 python scripts/run_dut.py` with test `t_rv32d_swp_debug`, profile 0, seed 1 |
| Symptom | dpc = handler + 4 instead of the handler address |
| Expected | RISC-V Debug Specification 0.13.2, single step: if the instruction causes an exception, Debug Mode is entered again immediately after the pc is changed to the trap handler and the cause registers are updated. REQ-DBG-001 |
| Root-cause analysis | `rtl/common/modified/cva6/core/csr_regfile.sv:2331` starts the entry only with `commit_ack_i[0]`; an instruction with an exception is not acknowledged as committed, so the branch for `ex_i.valid` (`:2342`) is not reached and the next committed instruction ends the step; same code in `rtl/pipe_profile/common/modified/cva6/core/csr_regfile.sv:2528`. Second symptom: dcsr.prv takes the mode before the stepped instruction, not the mode after it |
| Evidence | Run above; the seven other stepped instructions (ALU, taken branch, load, store, call, mul, CSR) give the right dpc. t_rv32d_debug_step_mode FAIL in `runs/20261225_bug024_before2_p0_a1`. Second symptom, simulated 2026-12-25 (`docs/bug_fix/BUG-024/mret_probe`): after a stepped mret to U mode dcsr.prv = 3 instead of 0, and after dret the U code runs in M mode (its ecall gives cause 11 instead of 8) |
| Classification | RTL defect |
| Confidence | FACT for the symptom; INFERENCE for the cause |
| Severity | Medium: the debugger misses the first handler instruction; no effect without a debugger |
| Proposed action | Fix RTL: enter Debug Mode also when the stepped instruction raises an exception. Fail before / pass after: t_rv32d_swp_debug. Trial on copied RTL, 2026-12-25: 43 of 43 tests PASS on profile 0; plan `docs/bug_fix/BUG-024/fix_plan.md` |
| Conclusion | Real defect of the single-step function. The dpc after a stepped mret or sret was still wrong after this fix: BUG-033 |
| Engineer Confirmation | Fix RTL |
| Engineer | Project owner (user), chat decision |
| Date | 2026-12-25 |
| Resolution | Plan approved by the owner in chat, 2026-12-25, recorded by the AI agent. Fail before, pass after: t_rv32d_swp_debug, `20261225_bug024_before2_p0_a1` FAIL, `20261225_bug024r_p0_a1` PASS. Fail before, pass after: t_rv32d_debug_step_mode, `20261225_bug024_before2_p0_a1` FAIL, `20261225_bug024r_p0_a1` PASS. Regression on the fixed RTL, 43 tests, 2 harts, seed 1: 43 of 43 PASS on profiles 0, 1 and 2 (`20261225_bug024r_p0_a1`/`_a2`, `20261225_bug024_p1_a1`, `20261225_bug024_p2_a1`/`_a2`; an `_a2` run repeats tests that the runner stopped in `_a1` for low memory). Lint of the rv32, rv64, pipe32 and pipe64 branches: 0 errors, one new message (unused parameter `MSTATUSH_MBE`). Pipe profile, 32-bit, 2 harts, PIPE 0: general suite 13 of 13 PASS, no test aimed at this bug. Regression repeated on the present RTL (HEAD `92b904c`, which changed `load_unit.sv` after the builds of 2026-12-26, plus the fixes of BUG-024 to BUG-031, BUG-033 and BUG-034): 63 of 63 PASS on profile 0 (`20261227_c86ee47_p0_a1`), profile 1 (`20261227_c86ee47_p1_a1`) and profile 2 (`20261227_c86ee47_p2_a1`, `_a2`, `20261227_c86ee47r_p2_a4`), 2 harts, seed 1; the other attempts were stopped by the runner for low memory. Lint of the four branches: no new message. Lint matrix and port audit PASS (`20261227_c86ee47_static2`), after two accepted waivers of `load_unit.sv` were moved to their new line numbers (686 to 747, 691 to 752). Not run: 4 harts, 64-bit simulation, PIPE 1 to 3. Commits `c9181ff` (RTL) and `bdccab3` (tests, records) |
| Status | Closed |

---

### BUG-030 A load of a line that its own hart modified and its L1 evicted ends in an access fault

| Field | Value |
|---|---|
| ID | BUG-030 |
| Title | After store, dirty L1 eviction and reload, the fabric grants the stale directory state M to the load; the HPDcache refuses it and the hart takes a load access fault (cause 5) on normal memory |
| Level | block |
| Found by | t_rv32d_dir_capacity, written for the code-coverage work, 2026-12-24 |
| Testcase | t_rv32d_evicted_owner (minimal reproducer); also t_rv32d_dir_capacity and t_rv32d_swp_mmu; CFG-RV32-2, profile 0 |
| Seed | 1 |
| Log | `runs/20261224_swpD_p0_a4/t_rv32d_dir_capacity`; coverage campaign `runs/20261224_covF_p0_a*/t_rv32d_evicted_owner` |
| Reproduction | From `verification/rv32_dual`: `python scripts/run_dut.py` with test `t_rv32d_evicted_owner`, profile 0, seed 1 |
| Symptom | mcause 5, mtval = the address of the load, no error response on any bus. The line stays unreadable for that hart until it is stored to again or another hart takes it |
| Expected | REQ-MEM-008: a dirty L1 eviction may leave a stale-positive holder bit; base 10.2.2: a read miss completes with the data of the LLC, and with no other holder the grant is E |
| Root-cause analysis | `rtl/common/vlsit/coherence/m_vlsit_riscv_coh_fabric.sv:1238` copies the recorded state into the grant when the requester is the only recorded holder, so a load gets M. `hpdcache_miss_handler.sv:373-376` accepts only S or E for a load and goes to MISS_REQ_OWN_ERROR. **Regression:** the defect in the fabric is older, but before commit `c9a36f2` (BUG-008) every load after a store wrongly asked for M and accepted it. The one-line BUG-008 change made the loads correct and exposed this path. The 28 tests of that campaign never reloaded an evicted own line |
| Evidence | Grant monitor on an unmodified build: request kind 1 and grant M at 277665 ns, load request at 284325 ns, grant M refused at 284455 ns (line 0x80226040). t_rv32d_evicted_owner: 20 refused grants. Trial builds on copied RTL: without the BUG-008 line the test passes; with E granted instead of the stale M it passes and no grant is refused |
| Classification | RTL defect |
| Confidence | FACT |
| Severity | Critical: a normal load of the own data faults after an ordinary cache eviction; every program whose data exceed the L1 can hit it. Present on `main` since `c9a36f2` |
| Proposed action | Fix RTL: grant E when the recorded state is M and the requester is the only holder; plan `docs/bug_fix/BUG-030/fix_plan.md`. Fail before / pass after: t_rv32d_evicted_owner |
| Conclusion | Real defect, exposed by the BUG-008 fix; to be fixed before any use of `main` |
| Engineer Confirmation | Fix RTL |
| Engineer | Project owner (user), chat decision |
| Date | 2026-12-25 |
| Resolution | Plan approved by the owner in chat, 2026-12-25, recorded by the AI agent. The fabric grants E instead of a recorded M to a load of the only holder, in the shared and the pipe copy. t_rv32d_evicted_owner: `20261224_covF_p0_a1` FAIL, `20261225_bug030_p0_a1` PASS. Regression on the changed RTL, 41 tests, 2 harts: 38 of 41 PASS on profiles 0, 1 and 2 (`20261225_bug030_p0_a1`, `_p1_a1`, `_p2_a1`); t_rv32d_swp_csr, t_rv32d_swp_debug and t_rv32d_swp_illegal fail only on BUG-024 to BUG-027 and BUG-029. Lint of the rv32, rv64, pipe32 and pipe64 branches: same number of warnings, one message changed (fewer unused bits of `dtlb_pte_q`). Later regression with BUG-024 to BUG-029 also fixed: 43 of 43 PASS on profiles 0, 1 and 2 (`20261225_bug024r_p0_a1`/`_a2`, `20261225_bug024_p1_a1`, `20261225_bug024_p2_a1`/`_a2`). Pipe profile, 32-bit, 2 harts, PIPE 0: general suite 13 of 13 PASS, no test aimed at this bug. Regression repeated on the present RTL (HEAD `92b904c`, which changed `load_unit.sv` after the builds of 2026-12-26, plus the fixes of BUG-024 to BUG-031, BUG-033 and BUG-034): 63 of 63 PASS on profile 0 (`20261227_c86ee47_p0_a1`), profile 1 (`20261227_c86ee47_p1_a1`) and profile 2 (`20261227_c86ee47_p2_a1`, `_a2`, `20261227_c86ee47r_p2_a4`), 2 harts, seed 1; the other attempts were stopped by the runner for low memory. Lint of the four branches: no new message. Lint matrix and port audit PASS (`20261227_c86ee47_static2`), after two accepted waivers of `load_unit.sv` were moved to their new line numbers (686 to 747, 691 to 752). Not run: 4 harts, 64-bit simulation, PIPE 1 to 3. Commits `c9181ff` (RTL) and `bdccab3` (tests, records) |
| Status | Closed |

---

### BUG-031 A load that hits the TLB ignores a cleared MXR bit

| Field | Value |
|---|---|
| ID | BUG-031 |
| Title | An execute-only page that entered the DTLB while mstatus.MXR = 1 stays readable after MXR is cleared |
| Level | block |
| Found by | Sv32 permission sweep written for the code-coverage work, 2026-12-24 |
| Testcase | t_rv32d_swp_mmu, check CK-SMM-01; CFG-RV32-2 |
| Seed | 1 |
| Log | trial run with the BUG-030 fix, `work/data/trial4/fixA/runs/r1/t_rv32d_swp_mmu/results.json`, slots 0x801009d0 and 0x80100a10; on the present RTL BUG-030 ends the test earlier |
| Reproduction | From `verification/rv32_dual`: `python scripts/run_dut.py` with test `t_rv32d_swp_mmu`, profile 0, seed 1, after the BUG-030 fix |
| Symptom | U-mode load of an execute-only user page with MXR = 0 returns data; expected cause 13 |
| Expected | RISC-V Privileged ISA, supervisor chapter: changes of SUM and MXR take effect immediately, without SFENCE.VMA; with MXR = 0 only loads from readable pages succeed. REQ-XL-005 |
| Root-cause analysis | `rtl/common/modified/cva6/core/cva6_mmu/cva6_mmu.sv:670`: the hit path of a load tests U/SUM and the address form but not R or X/MXR; the read permission is tested only in the page table walk (`cva6_ptw.sv`). The same code is in `rtl/pipe_profile`; it comes from upstream CVA6 |
| Evidence | The two failing probes of page 7 (8 record words); the other 1930 of the 1938 record words of the test are right |
| Classification | RTL defect |
| Confidence | FACT |
| Severity | Medium: loss of the execute-only protection until the TLB entry is replaced; only software that switches MXR is affected |
| Proposed action | Fix RTL: repeat the read-permission test of the walk on a DTLB hit; plan `docs/bug_fix/BUG-030/fix_plan.md`, part 2. Fail before / pass after: t_rv32d_swp_mmu |
| Conclusion | Real defect against the privileged ISA |
| Engineer Confirmation | Fix RTL |
| Engineer | Project owner (user), chat decision |
| Date | 2026-12-25 |
| Resolution | Plan approved by the owner in chat, 2026-12-25, recorded by the AI agent. The load path tests R, or X with MXR, also on a DTLB hit, in the shared and the pipe copy. t_rv32d_swp_mmu: FAIL on the trial build with only the BUG-030 fix (see Log), `20261225_bug030_p0_a1` PASS. Regression on the changed RTL, 41 tests, 2 harts: 38 of 41 PASS on profiles 0, 1 and 2 (`20261225_bug030_p0_a1`, `_p1_a1`, `_p2_a1`); t_rv32d_swp_csr, t_rv32d_swp_debug and t_rv32d_swp_illegal fail only on BUG-024 to BUG-027 and BUG-029. Lint of the rv32, rv64, pipe32 and pipe64 branches: same number of warnings, one message changed (fewer unused bits of `dtlb_pte_q`). Later regression with BUG-024 to BUG-029 also fixed: 43 of 43 PASS on profiles 0, 1 and 2 (`20261225_bug024r_p0_a1`/`_a2`, `20261225_bug024_p1_a1`, `20261225_bug024_p2_a1`/`_a2`). Pipe profile, 32-bit, 2 harts, PIPE 0: general suite 13 of 13 PASS, no test aimed at this bug. Regression repeated on the present RTL (HEAD `92b904c`, which changed `load_unit.sv` after the builds of 2026-12-26, plus the fixes of BUG-024 to BUG-031, BUG-033 and BUG-034): 63 of 63 PASS on profile 0 (`20261227_c86ee47_p0_a1`), profile 1 (`20261227_c86ee47_p1_a1`) and profile 2 (`20261227_c86ee47_p2_a1`, `_a2`, `20261227_c86ee47r_p2_a4`), 2 harts, seed 1; the other attempts were stopped by the runner for low memory. Lint of the four branches: no new message. Lint matrix and port audit PASS (`20261227_c86ee47_static2`), after two accepted waivers of `load_unit.sv` were moved to their new line numbers (686 to 747, 691 to 752). Not run: 4 harts, 64-bit simulation, PIPE 1 to 3. Commits `c9181ff` (RTL) and `bdccab3` (tests, records) |
| Status | Closed |

---

### BUG-032 AXI4-Lite manager BFM silently cuts scripts after 255 operations

| Field | Value |
|---|---|
| ID | BUG-032 |
| Title | `bfm_axil_mgr` stops reading its script at 255 operations without a message |
| Level | tool |
| Found by | t_rv32d_llc_window (272 operations) ended in the watchdog, 2026-12-24 |
| Testcase | t_rv32d_llc_window; CFG-RV32-2, profile 0 |
| Seed | 1 |
| Log | `runs/20261224_swpE_p0_a1/t_rv32d_llc_window`: the last access is operation 255 |
| Reproduction | Run a test whose `axil_script.txt` has more than 255 lines on the BFM before the change |
| Symptom | The remaining accesses are not issued and hart 0 waits for ever |
| Expected | The BFM executes the complete script or stops the run with a message |
| Root-cause analysis | `env/bfm/bfm_axil_mgr.sv:47` (commit b3d0539): loop condition `n_ops < 255`; arrays of 256 entries at `env/bfm/bfm_axil_mgr.sv:28` to `:31` |
| Evidence | Failing run: the script has 273 lines. The last access is `R 50d8`, line 255; the DUT answers it at cycle 31896 (DECERR). All 132 writes and 121 reads that were issued have a response, so no request waits for the DUT. The BFM never raises ARVALID for line 256 (`R 50dc`). With the 1024-entry BFM the same test passes in `20261224_covF_p0_a1`, which still ran on the RTL without the BUG-030 fix. Longest script of the earlier tests is shorter than the limit, so no earlier result is affected |
| Classification | Testbench defect |
| Confidence | FACT |
| Severity | Low: testbench only |
| Proposed action | Update the BFM: 1024 entries, `$fatal` when a script is longer |
| Conclusion | Testbench limit, no effect on earlier results |
| Engineer Confirmation | Update document |
| Engineer | Project owner (user), chat decision |
| Date | 2026-12-27 |
| Resolution | Confirmed by the owner in chat as a testbench defect, 2026-12-27, recorded by the AI agent. `env/bfm/bfm_axil_mgr.sv`: 1024 entries, `$fatal` when a script is longer. t_rv32d_llc_window, profile 0, seed 1: `20261224_swpE_p0_a1` FAIL, `20261224_covF_p0_a1` PASS; also PASS on profiles 0, 1 and 2 in the 63-test regression on the present RTL (`20261227_c86ee47_p0_a1`, `_p1_a1`, `_p2_*`). Commit `bdccab3` |
| Status | Closed |

---

### BUG-033 Single step over mret or sret saves the wrong dpc

| Field | Value |
|---|---|
| ID | BUG-033 |
| Title | After a single step over mret or sret, dpc = address of the xRET + 4 instead of the return target |
| Level | block |
| Found by | Directed test of a sub-agent for the code-coverage review, 2026-12-26 |
| Testcase | t_rv32d_cvc_debug_xret, checks CK-CDX-03, -04, -05; CFG-RV32-2, profile 0 (also FAIL on profiles 1 and 2) |
| Seed | 1 |
| Log | `runs/20261226_cvc_p0_a1/t_rv32d_cvc_debug_xret/results.json`, first failing slot 0x80060028 |
| Reproduction | From `verification/rv32_dual`: `python scripts/run_dut.py run t_rv32d_cvc_debug_xret --profile 0 --run-id rerun1` |
| Symptom | All 7 cases (4 mret, 3 sret) store xRET + 4 in dpc: first case 0x80000370, expected 0x80000378. After resume the hart runs the instructions behind the xRET in the new mode. dcsr.prv and dcsr.cause are correct |
| Expected | REQ-DBG-001; RISC-V Debug 0.13.2, single step and dpc: dpc holds the address of the next instruction to be executed |
| Root-cause analysis | `rtl/common/modified/cva6/core/csr_regfile.sv:2363` tests `eret_o`, which is still at its default 0 there: mret and sret assign it later in the same block (`:2440`, `:2464`). The branch that loads the return target never runs. The pipe copy has the same code (`:2560`). The code was the same before the BUG-029 fix |
| Evidence | Run above. t_rv32d_debug_step_mode of BUG-029 did not see it, because its mret returns to the next address |
| Classification | RTL defect |
| Confidence | FACT: simulated, and the order of the assignments is read in the source |
| Severity | Medium: wrong result in a debugger, no effect without single step |
| Proposed action | Fix RTL: test `mret` and `sret` instead of `eret_o`. Trial on copied RTL: 63 of 63 tests PASS on profile 0. Plan `docs/bug_fix/BUG-034/fix_plan.md` |
| Conclusion | Real defect; the BUG-029 fix corrected the mode but not the address |
| Engineer Confirmation | Fix RTL |
| Engineer | Project owner (user), chat decision |
| Date | 2026-12-26 |
| Resolution | Plan approved by the owner in chat, 2026-12-26, recorded by the AI agent. Fail before, pass after: t_rv32d_cvc_debug_xret, `20261226_cvc_p0_a1` FAIL, `20261226_bug034_p0_a1` PASS. Regression on the fixed RTL, 63 tests, 2 harts, seed 1: 63 of 63 PASS on profile 0 (`20261226_bug034_p0_a1`), profile 1 (`20261226_bug034_p1_a1` to `_a5`, `20261226_bug034r_p1_a1`, `20261226_bug034s2_p1_a1`) and profile 2 (`20261226_bug034_p2_a1` to `_a3`). Repeats are for tests that the runner stopped for low memory. Six of the 63 programs were generated again from their current sources and pass on the three profiles (`20261226_bug034g_p0_a1`, `_p1_a1`, `_p2_a1`). Lint of four branches: 0 errors, no new message caused by the fix (`docs/bug_fix/BUG-034/fix_plan.md`). Lint matrix and port audit PASS (`20261226_bug034_static`). Pipe profile, 32-bit, 2 harts, PIPE 0: ASID-SW and ASID-BACK with non-global pages, TC-01 to TC-10 and PMP-NAPOT PASS. ASID-BACK is no proof for BUG-001b: it also passes with the original arbiter, so it no longer reaches that case. BUG-001b and BUG-034 are proven absent in the arbiter by formal (N = 2, 3, 5; `docs/bug_fix/BUG-034/formal/results.json`); the original arbiter and the BUG-001b version fail one property each. Regression repeated on the present RTL (HEAD `92b904c`, which changed `load_unit.sv` after the builds of 2026-12-26, plus the fixes of BUG-024 to BUG-031, BUG-033 and BUG-034): 63 of 63 PASS on profile 0 (`20261227_c86ee47_p0_a1`), profile 1 (`20261227_c86ee47_p1_a1`) and profile 2 (`20261227_c86ee47_p2_a1`, `_a2`, `20261227_c86ee47r_p2_a4`), 2 harts, seed 1; the other attempts were stopped by the runner for low memory. Lint of the four branches: no new message. Lint matrix and port audit PASS (`20261227_c86ee47_static2`), after two accepted waivers of `load_unit.sv` were moved to their new line numbers (686 to 747, 691 to 752). Not run: 4 harts and 64-bit simulation, synthesis. Commits `c9181ff` (RTL) and `bdccab3` (tests, records) |
| Status | Closed |

---

### BUG-034 FENCE.I never completes when it blocks a waiting younger load

| Field | Value |
|---|---|
| ID | BUG-034 |
| Title | The HPDcache arbiter keeps waiting for a load that FENCE.I has blocked; the hart stops for ever |
| Level | block |
| Found by | Directed tests of a sub-agent for the code-coverage review, 2026-12-26 |
| Testcase | t_rv32d_cvl_fencei_younger_load (one hart), t_rv32d_cvl_fencei_storm, t_rv32d_cvl_probe_race; CFG-RV32-2, profile 0. The first test also hangs on profiles 1 and 2 |
| Seed | 1 |
| Log | `runs/20261226_cvl_p0_a1/t_rv32d_cvl_fencei_younger_load/results.json`; the other two tests are in the same run folder; the watchdog ends each run |
| Reproduction | From `verification/rv32_dual`: `python scripts/run_dut.py run t_rv32d_cvl_fencei_younger_load --profile 0 --run-id rerun1` |
| Symptom | A FENCE.I with misses in flight and younger loads behind it never retires. No bus error is involved. Hart 0, hart 1 or both stop |
| Expected | REQ-MEM-018: FENCE.I completes or takes cause 24. REQ-MEM-020: no circular wait |
| Root-cause analysis | 1. A younger load waits at port 1 and `rtl/common/modified/hpdcache/rtl/src/common/hpdcache_fxarb.sv` stores its grant. 2. FENCE.I masks the load (`rtl/rv32_profile/hpdcache/hpdcache.sv:580`). 3. `gnt_o = wait_q ? (gnt_q & req_i) : gnt` becomes 0. 4. `ready` needs a granted request (`rtl/common/modified/hpdcache/rtl/src/hpdcache_ctrl_pe.sv:1398`), so `wait_q` never clears and the FENCE.I request on port 3 gets no grant. The `gnt_q & req_i` term is the BUG-001b fix (commit `47b76b3`, DEC-049) |
| Evidence | Monitor on copied present RTL, `docs/bug_fix/BUG-034/observation/obs_present_rtl.txt`: in all four hangs held = 00010, req = 01000, gnt_o = 00000, ready = 0 for 2000 clocks |
| Classification | RTL defect |
| Confidence | FACT: simulated and observed inside the arbiter. That the BUG-001b fix introduced it is read in the source, not simulated |
| Severity | Critical: ordinary software that uses FENCE.I can stop a hart; only reset recovers it. The shared file is also used by the 64-bit and pipe profiles, not simulated there |
| Proposed action | Fix RTL: choose again when the holder of the grant has withdrawn. Trial on copied RTL: 63 of 63 tests PASS on profile 0. Plan `docs/bug_fix/BUG-034/fix_plan.md` |
| Conclusion | Real deadlock, side effect of an earlier fix |
| Engineer Confirmation | Fix RTL |
| Engineer | Project owner (user), chat decision |
| Date | 2026-12-26 |
| Resolution | Plan approved by the owner in chat, 2026-12-26, recorded by the AI agent. Fail before, pass after: t_rv32d_cvl_fencei_younger_load, t_rv32d_cvl_fencei_storm and t_rv32d_cvl_probe_race, `20261226_cvl_p0_a1` FAIL, `20261226_bug034_p0_a1` PASS. HDS 0.52 and RV32 HDS 0.23 describe the new behavior. Regression on the fixed RTL, 63 tests, 2 harts, seed 1: 63 of 63 PASS on profile 0 (`20261226_bug034_p0_a1`), profile 1 (`20261226_bug034_p1_a1` to `_a5`, `20261226_bug034r_p1_a1`, `20261226_bug034s2_p1_a1`) and profile 2 (`20261226_bug034_p2_a1` to `_a3`). Repeats are for tests that the runner stopped for low memory. Six of the 63 programs were generated again from their current sources and pass on the three profiles (`20261226_bug034g_p0_a1`, `_p1_a1`, `_p2_a1`). Lint of four branches: 0 errors, no new message caused by the fix (`docs/bug_fix/BUG-034/fix_plan.md`). Lint matrix and port audit PASS (`20261226_bug034_static`). Pipe profile, 32-bit, 2 harts, PIPE 0: ASID-SW and ASID-BACK with non-global pages, TC-01 to TC-10 and PMP-NAPOT PASS. ASID-BACK is no proof for BUG-001b: it also passes with the original arbiter, so it no longer reaches that case. BUG-001b and BUG-034 are proven absent in the arbiter by formal (N = 2, 3, 5; `docs/bug_fix/BUG-034/formal/results.json`); the original arbiter and the BUG-001b version fail one property each. Regression repeated on the present RTL (HEAD `92b904c`, which changed `load_unit.sv` after the builds of 2026-12-26, plus the fixes of BUG-024 to BUG-031, BUG-033 and BUG-034): 63 of 63 PASS on profile 0 (`20261227_c86ee47_p0_a1`), profile 1 (`20261227_c86ee47_p1_a1`) and profile 2 (`20261227_c86ee47_p2_a1`, `_a2`, `20261227_c86ee47r_p2_a4`), 2 harts, seed 1; the other attempts were stopped by the runner for low memory. Lint of the four branches: no new message. Lint matrix and port audit PASS (`20261227_c86ee47_static2`), after two accepted waivers of `load_unit.sv` were moved to their new line numbers (686 to 747, 691 to 752). Not run: 4 harts and 64-bit simulation, synthesis. Commits `c9181ff` (RTL) and `bdccab3` (tests, records) |
| Status | Closed |

---

### BUG-035 Assertion a_dbg_mode reports a failure for each Debug Mode entry by ebreak or single step

| Field | Value |
|---|---|
| ID | BUG-035 |
| Title | The testbench assertion accepts only an entry caused by the external debug request; the message does not change the verdict |
| Level | block |
| Found by | Log review of the BUG-028 supplement runs, 2026-12-28 |
| Testcase | t_rv32d_debug_step_store, t_rv32d_debug_step_mode, t_rv32d_swp_debug, t_rv32d_cvc_debug_dcsr, t_rv32d_cvc_debug_xret; CFG-RV32-2, profile 0 |
| Seed | 1 |
| Log | `runs/20261228_b028_rv32_t1/t_rv32d_debug_step_store/sim.log:3`, `ASSERTION a_dbg_mode FAILED` |
| Reproduction | From `verification/rv32_dual`: `python scripts/run_dut.py run t_rv32d_debug_step_store --profile 0 --run-id rerun1` |
| Symptom | One failure message for each entry by ebreak or single step, but the verdict is PASS |
| Expected | RISC-V Debug Specification 0.13.2: with dcsr.step = 1 the hart enters Debug Mode again after one instruction, without an external request; with dcsr.ebreakm/s/u = 1 an ebreak enters Debug Mode. REQ-DBG-001 |
| Root-cause analysis | 1. `env/assertions/sva_top_bind.sv:140` accepts an entry only after `i_hart_debug_req` of this hart; `:143` clears the stored request when the hart leaves Debug Mode, so an entry by a step or an ebreak has none. 2. `scripts/evaluate_run.py:140` reads an assertion record only when the test lists that assertion; these five tests do not list it |
| Evidence | `runs/20261227_c86ee47_p0_a1`, 63 tests: only these five tests report a failure of `a_dbg_mode` (4 of 5, 4 of 5, 15 of 16, 5 of 6 and 14 of 15 entries, in the order of the Testcase row). The only other failing record is `a_boot_hi_zero` in t_rv32d_boot_addr_hi_nonzero, a test that drives a nonzero high boot address |
| Classification | Testbench defect |
| Confidence | FACT for the messages and the counts; the cause is read from the source |
| Severity | Low: no effect on the RTL. The checks of the five tests on dpc, dcsr and memory are separate and PASS. Risk: a failure of an assertion that a test does not list is not seen in the verdict |
| Proposed action | Update document (testbench): accept an entry by ebreak or single step, and let the evaluator report FAIL for each failing assertion that the test does not expect. Then run the five tests, t_rv32d_debug_halt and t_rv32d_boot_addr_hi_nonzero |
| Conclusion | False message of the testbench; no sign of an RTL defect |
| Engineer Confirmation | Update document |
| Engineer | Project owner (user), chat decision |
| Date | 2026-12-28 |
| Resolution | Plan approved by the owner in chat, 2026-12-28, recorded by the AI agent. 1. `env/assertions/sva_top_bind.sv`: a test declares with `+DBG_SW_ENTRIES` how often hart 0 enters Debug Mode by ebreak or single step; one entry more, one entry less, or such an entry of another hart is a failure. 2. `scripts/evaluate_run.py`: a failing assertion that the test does not list, or a missing assertion log, gives FAIL (check SVA-ALL); evaluator self-test 19 of 19 faults detected, one of them new. 3. The five tests declare 4, 4, 15, 5 and 14 entries, in the order of the Testcase row, counted in their programs. Before: 4, 4, 15, 5 and 14 failure messages in `20261227_c86ee47_p0_a1`. After: the five tests, t_rv32d_debug_halt and t_rv32d_boot_addr_hi_nonzero PASS, profile 0, 2 harts, seed 1, without a failure of `a_dbg_mode` (`20261228_bug035_p0_a1`). Wrong declarations 0, 3 and 5 instead of 4 give FAIL (`20261228_bug035_neg_n0`, `_n3`, `_n5`; `docs/bug_fix/BUG-035/declare_check.py`). The 281 earlier regression and coverage runs of 2026-12-27 and 2026-12-28 that have an assertion log show no other unlisted failure. Regression with the new testbench, 2026-12-31, RTL `95dd956` (it has the hardware triggers and the `store_unit.sv` change of 2026-12-30), 2 harts, seed 1: 63 of 63 PASS on profile 0 (`20261231_95dd956_p0_a1` to `_a3`; `_a2` and `_a3` repeat tests that the runner stopped for low memory), profile 1 (`20261231_95dd956_p1_a1`) and profile 2 (`20261231_95dd956_p2_a1`). Not run: a fault that sends hart 1 into Debug Mode, 4 harts, 64-bit simulation, the pipe profile. No RTL change. Commit `f0fe55c` |
| Status | Closed |

---

### BUG-036 RTL lint fails again after the hardware trigger change

| Field | Value |
|---|---|
| ID | BUG-036 |
| Title | Commit `301d159` (2026-12-30) puts `trigger_module.sv` into the RV32 build without clean lint, and shifts a waived line |
| Level | block |
| Found by | Lint repeated for the coverage measurement, 2026-12-31 |
| Testcase | t_rv32d_elab_lint_matrix, checks CK-LNT-01 to CK-LNT-04; 2 and 4 harts, profiles 0, 1 and 2 |
| Seed | not random |
| Log | `runs/20261231_95dd956_static/t_rv32d_elab_lint_matrix/lint_CFG-RV32-2-P0.log:211` (MULTIDRIVEN) |
| Reproduction | From `verification/rv32_dual`: `python scripts/static/lint_matrix.py --run-id rerun1` |
| Symptom | 53 warnings, the same in each configuration: SELRANGE 30, WIDTHEXPAND 12, WIDTHTRUNC 9, MULTIDRIVEN 2. 51 are in `trigger_module.sv`, 2 in `csr_regfile.sv:432` |
| Expected | REQ-XL-014: lint without unwaived warnings under `-Wall -Wno-style` (BUG-004 decision). IEEE 1800-2023 9.2.2.2 and 9.2.2.4: a variable written in always_comb or always_ff has no other driver |
| Root-cause analysis | 1. MULTIDRIVEN: `trigger_module.sv:1096` and `:1097` assign `in_trap_handler_q` and `in_trap_handler_d` when `SdtrigIcount` = 0, but the always_ff (`:1042`, `:1071`) and the always_comb (`:247` to `:249`) also write them; the constant `if` around these writes does not remove the second driver. 2. SELRANGE: the XLEN = 64 branches (`:902` to `:993`) are elaborated on RV32. 3. WIDTH: 64-bit branches, the unused napot matches (`:100`, `:126`), the unused icount logic (`:330` to `:379`) and the read path (`:1001` to `:1021`). 4. `csr_regfile.sv:432` is the line waived as line 421 in `rv32_upstream_waivers.vlt:59` and `:60`; the change moved it by 11 lines |
| Evidence | `runs/20261227_c86ee47_static2/t_rv32d_elab_lint_matrix` PASS before the change; `runs/20261231_95dd956_static/t_rv32d_elab_lint_matrix` FAIL on RTL `95dd956`. The regression and the 81 coverage runs on the same RTL PASS |
| Classification | RTL defect |
| Confidence | FACT for the warnings and their origin; that the function is not affected is an inference from reading the code |
| Severity | Medium: no wrong function found. Both drivers of the two MULTIDRIVEN signals give 0 here and the 64-bit branches are not selected. Risk: a synthesis or lint tool may reject the double driver; no synthesis was run |
| Proposed action | Fix RTL: remove the double driver, put the XLEN = 64 code under generate or size it by XLEN, and correct the width of the read path. Update the waiver line 421 to 432; a waiver for any rest needs human approval. Fail before / pass after: CK-LNT-01 to CK-LNT-04, then t_rv32d_swp_csr and t_rv32d_smoke |
| Conclusion | The trigger change was merged without the lint check; six functional bins (`cg_lint_cfg`) are lost until it is fixed |
| Engineer Confirmation | Fix RTL |
| Engineer | Project owner (user), chat decision |
| Date | 2027-01-01 |
| Resolution | Plan approved by the owner in chat ("Duyệt, sửa cả sáu"), 2027-01-01, recorded by the AI agent. 1. `trigger_module.sv`: one driver per variable, 64-bit copies for the RV64 fields, explicit casts, `tdata3_o` default 0. 2. The waivers of `csr_regfile.sv` and `cva6.sv` follow the moved lines (421 to 432, 1394 to 1399); no waiver is added. Before: CK-LNT FAIL, 53 warnings in each configuration (`20261231_95dd956_static`). After: PASS, 0 warnings in six configurations (`20270101_036fix_static`). The old and the new module are proven equivalent in the RV32 configuration for all outputs except `tdata3_o`, which the old module does not drive (`docs/bug_fix/BUG-036/equiv/result.txt`; a deliberate change is detected). Regression: 66 of 66 PASS on each of the profiles 0, 1 and 2, 2 harts, seed 1 (`20270101_036fix_p0_*`, `_p1_*`, `_p2_*`; runs stopped by the memory guard were repeated). Pipe32 build: 15 of 15 PASS with the default options and with PIPE 3, G10 and G20; the G10 and G20 shadow comparisons report 0 mismatches. Lint of pipe32, pipe64 and rv64: no new message. Not run: 4 harts and 64-bit simulation, synthesis, timing. Commit: `746a9a3` |
| Status | Closed |

---

### BUG-037 An interrupt is taken after its enable or pending bit is cleared

| Field | Value |
|---|---|
| ID | BUG-037 |
| Title | An instruction right behind a write of mie, mip, mideleg, sie or sip still traps with the interrupt that the write disabled |
| Level | block |
| Found by | External report of another CVA6 project (item I8a), checked on this RTL by a directed probe, 2026-12-31 |
| Testcase | t_rv32d_csr_irq_order, checks CK-CIO-01 to CK-CIO-03; CFG-RV32-2, profile 0 |
| Seed | 1 |
| Log | `runs/20270101_old_rtl_p0_r2/t_rv32d_csr_irq_order/evaluate.log:1`, CK-CIO-01 fail |
| Reproduction | From `verification/rv32_dual`, on RTL `fc4e86c`: `python scripts/run_dut.py run t_rv32d_csr_irq_order --profile 0 --run-id rerun1` |
| Symptom | The trap comes when the bit is already 0 (slot = 0x8, expected 0), and it is not taken directly after the write that sets the bit |
| Expected | RISC-V Privileged specification, mip and mie: an interrupt traps only while its bits in mip and mie are set, and the conditions are evaluated right after a write of these registers. REQ-IRQ-001 |
| Root-cause analysis | The decoder attaches an interrupt when it decodes an instruction. In `csr_regfile.sv` the write items of mie, mip, mideleg, sie, sip and of vsie, vsip, hie, hip, hvip, hideleg do not raise `flush_o`, for example `csr_regfile.sv:1439` (sie), `csr_regfile.sv:1746` (mie) and `csr_regfile.sv:1808` (mip), so younger instructions already decoded keep the old interrupt state (lines of RTL `fc4e86c`) |
| Evidence | Clear mie or mip after setting it, 8 cases: 4 traps with the bit already 0. An external interrupt around a clear of mie.MEIE, 70 delays, did not show it |
| Classification | RTL defect |
| Confidence | FACT for the wrong result, reproduced by the test; the cause is read from the source and confirmed by the fix |
| Severity | High: software that masks an interrupt and enters a critical section can still be interrupted there |
| Proposed action | Fix RTL: raise `flush_o` in the 11 write items of `csr_regfile.sv` (common and pipe) |
| Conclusion | RTL defect of the CVA6 core; the test fails before and passes after the fix |
| Engineer Confirmation | Fix RTL |
| Engineer | Project owner (user), chat decision |
| Date | 2027-01-01 |
| Resolution | Plan approved by the owner in chat ("Duyệt, sửa cả sáu"), 2027-01-01, recorded by the AI agent. Change: raise `flush_o` in the 11 write items of `csr_regfile.sv` (common and pipe). Before: CK-CIO-01, CK-CIO-02 and CK-CIO-03 FAIL (`runs/20270101_old_rtl_p0_r2`). After: PASS on profiles 0, 1 and 2. Regression: 66 of 66 PASS on each of the profiles 0, 1 and 2, 2 harts, seed 1 (`20270101_036fix_p0_*`, `_p1_*`, `_p2_*`; runs stopped by the memory guard were repeated). Pipe32 build: 15 of 15 PASS with the default options and with PIPE 3, G10 and G20; the G10 and G20 shadow comparisons report 0 mismatches. Lint of pipe32, pipe64 and rv64: no new message. Not run: 4 harts and 64-bit simulation, synthesis, timing. Commit: `746a9a3` |
| Status | Closed |

---

### BUG-038 The interrupt that ends WFI is taken several instructions too late

| Field | Value |
|---|---|
| ID | BUG-038 |
| Title | Instructions behind WFI execute before the waking interrupt traps |
| Level | block |
| Found by | External report of another CVA6 project (item WFI), checked on this RTL by a directed probe, 2026-12-31 |
| Testcase | t_rv32d_csr_irq_order, check CK-CIO-04; CFG-RV32-2, profile 0 |
| Seed | 1 |
| Log | `runs/20270101_old_rtl_p0_r2/t_rv32d_csr_irq_order/evaluate.log:4`, CK-CIO-04 fail |
| Reproduction | From `verification/rv32_dual`, on RTL `fc4e86c`: `python scripts/run_dut.py run t_rv32d_csr_irq_order --profile 0 --run-id rerun1` |
| Symptom | mepc is 36 bytes (9 instructions) behind the instruction after WFI; younger instructions have changed registers |
| Expected | RISC-V Privileged specification, Wait for Interrupt: the interrupt is taken on the instruction after WFI, mepc = pc + 4. REQ-IRQ-003 |
| Root-cause analysis | Instructions behind WFI are decoded before the hart sleeps and carry no interrupt. When the hart wakes, all of them commit before the interrupt reaches the commit stage. `csr_regfile.sv:2759` stops the hart without a flush, and `cva6.sv:905` still gives instructions to the decoder (lines of RTL `fc4e86c`) |
| Evidence | Four cases, each mepc = pc + 4 + 36 |
| Classification | RTL defect |
| Confidence | FACT for the wrong result, reproduced by the test; the cause is read from the source and confirmed by the fix |
| Severity | Medium: the interrupt is taken, but code that relies on mepc = pc + 4 or on no work after WFI is wrong |
| Proposed action | Fix RTL: flush when WFI commits (`csr_regfile.sv`) and give no instruction to the decoder while the hart waits (`cva6.sv`), common and pipe |
| Conclusion | RTL defect of the CVA6 core; the test fails before and passes after the fix |
| Engineer Confirmation | Fix RTL |
| Engineer | Project owner (user), chat decision |
| Date | 2027-01-01 |
| Resolution | Plan approved by the owner in chat ("Duyệt, sửa cả sáu"), 2027-01-01, recorded by the AI agent. Change: flush when WFI commits (`csr_regfile.sv`) and give no instruction to the decoder while the hart waits (`cva6.sv`), common and pipe. Before: CK-CIO-04 FAIL (`runs/20270101_old_rtl_p0_r2`). After: PASS on profiles 0, 1 and 2. Regression: 66 of 66 PASS on each of the profiles 0, 1 and 2, 2 harts, seed 1 (`20270101_036fix_p0_*`, `_p1_*`, `_p2_*`; runs stopped by the memory guard were repeated). Pipe32 build: 15 of 15 PASS with the default options and with PIPE 3, G10 and G20; the G10 and G20 shadow comparisons report 0 mismatches. Lint of pipe32, pipe64 and rv64: no new message. Not run: 4 harts and 64-bit simulation, synthesis, timing. Commit: `746a9a3` |
| Status | Closed |

---

### BUG-039 mstatus.FS stays Clean when an instruction changes only fflags

| Field | Value |
|---|---|
| ID | BUG-039 |
| Title | FS is not set to Dirty by an FP instruction with an integer result that raises a flag |
| Level | block |
| Found by | External report of another CVA6 project (item I7), checked on this RTL by a directed probe, 2026-12-31 |
| Testcase | t_rv32d_csr_irq_order, check CK-CIO-06; CFG-RV32-2, profile 0 |
| Seed | 1 |
| Log | `runs/20270101_old_rtl_p0_r2/t_rv32d_csr_irq_order/evaluate.log:6`, CK-CIO-06 fail |
| Reproduction | From `verification/rv32_dual`, on RTL `fc4e86c`: `python scripts/run_dut.py run t_rv32d_csr_irq_order --profile 0 --run-id rerun1` |
| Symptom | mstatus.FS = 2 (Clean) after FCVT.W.S raises NX; expected 3 (Dirty) |
| Expected | RISC-V Privileged specification, FS field: Dirty when the FP state, which includes fcsr, was changed since the last save. REQ-XL-004 |
| Root-cause analysis | `csr_regfile.sv` sets Dirty for a written F register (`dirty_fp_state_i`) and for a write of an FP CSR, but not for a flag write of the commit stage (`csr_write_fflags_i`): `csr_regfile.sv:2089` (lines of RTL `fc4e86c`) |
| Evidence | The flag itself is correct in fflags; only FS is wrong |
| Classification | RTL defect |
| Confidence | FACT for the wrong result, reproduced by the test; the cause is read from the source and confirmed by the fix |
| Severity | Medium: an operating system that saves the FP state only when FS is Dirty loses the flags at a context switch |
| Proposed action | Fix RTL: also set Dirty when the commit stage writes a non-zero flag (`csr_regfile.sv`, common and pipe) |
| Conclusion | RTL defect of the CVA6 core; the test fails before and passes after the fix |
| Engineer Confirmation | Fix RTL |
| Engineer | Project owner (user), chat decision |
| Date | 2027-01-01 |
| Resolution | Plan approved by the owner in chat ("Duyệt, sửa cả sáu"), 2027-01-01, recorded by the AI agent. Change: also set Dirty when the commit stage writes a non-zero flag (`csr_regfile.sv`, common and pipe). Before: CK-CIO-06 FAIL (`runs/20270101_old_rtl_p0_r2`). After: PASS on profiles 0, 1 and 2. Regression: 66 of 66 PASS on each of the profiles 0, 1 and 2, 2 harts, seed 1 (`20270101_036fix_p0_*`, `_p1_*`, `_p2_*`; runs stopped by the memory guard were repeated). Pipe32 build: 15 of 15 PASS with the default options and with PIPE 3, G10 and G20; the G10 and G20 shadow comparisons report 0 mismatches. Lint of pipe32, pipe64 and rv64: no new message. Not run: 4 harts and 64-bit simulation, synthesis, timing. Commit: `746a9a3` |
| Status | Closed |

---

### BUG-040 A write of minstret can carry into minstreth

| Field | Value |
|---|---|
| ID | BUG-040 |
| Title | The increment of the writing instruction is added before one half of the counter is replaced |
| Level | block |
| Found by | External report of another CVA6 project (item I2), checked on this RTL by a directed probe, 2026-12-31 |
| Testcase | t_rv32d_csr_irq_order, check CK-CIO-07; CFG-RV32-2, profile 0 |
| Seed | 1 |
| Log | `runs/20270101_old_rtl_p0_r2/t_rv32d_csr_irq_order/evaluate.log:7`, CK-CIO-07 fail |
| Reproduction | From `verification/rv32_dual`, on RTL `fc4e86c`: `python scripts/run_dut.py run t_rv32d_csr_irq_order --profile 0 --run-id rerun1` |
| Symptom | minstreth = 1 after minstret, holding 0xFFFFFFFF, is written; expected 0 |
| Expected | RISC-V specification, Zicsr and Zicntr: a write of a counter CSR takes the place of its increment by the writing instruction. REQ-XL-013 |
| Root-cause analysis | `csr_regfile.sv:1076` adds the increment to the 64-bit counter, and `csr_regfile.sv:1849` and `csr_regfile.sv:1851` then replace 32 bits (lines of RTL `fc4e86c`), so a carry or an increment stays in the other half. The G10 and G20 counters of the pipe copy reproduce the same behavior on purpose (`k` term) |
| Evidence | The pipe test CNT-RW expected the old behavior; its expected values are changed with this fix |
| Classification | RTL defect |
| Confidence | FACT for the wrong result, reproduced by the test; the cause is read from the source and confirmed by the fix |
| Severity | Low: an error of one count in 2^32 states, only for software that writes the counter |
| Proposed action | Fix RTL: a write starts from the counter without the increment (`csr_regfile.sv`, common and pipe, with the G10 and G20 counters) |
| Conclusion | RTL defect of the CVA6 core; the test fails before and passes after the fix |
| Engineer Confirmation | Fix RTL |
| Engineer | Project owner (user), chat decision |
| Date | 2027-01-01 |
| Resolution | Plan approved by the owner in chat ("Duyệt, sửa cả sáu"), 2027-01-01, recorded by the AI agent. Change: a write starts from the counter without the increment (`csr_regfile.sv`, common and pipe, with the G10 and G20 counters). Before: CK-CIO-07 FAIL (`runs/20270101_old_rtl_p0_r2`). After: PASS on profiles 0, 1 and 2. Regression: 66 of 66 PASS on each of the profiles 0, 1 and 2, 2 harts, seed 1 (`20270101_036fix_p0_*`, `_p1_*`, `_p2_*`; runs stopped by the memory guard were repeated). Pipe32 build: 15 of 15 PASS with the default options and with PIPE 3, G10 and G20; the G10 and G20 shadow comparisons report 0 mismatches. Lint of pipe32, pipe64 and rv64: no new message. Not run: 4 harts and 64-bit simulation, synthesis, timing. Commit: `746a9a3` |
| Status | Closed |

---

### BUG-041 A load or store trigger behind waiting operations reports the wrong instruction or nothing

| Field | Value |
|---|---|
| ID | BUG-041 |
| Title | The trigger compares the operation being issued, not the one that the load or store unit works on |
| Level | block |
| Found by | External report of another CVA6 project (item I15 and ST), checked on this RTL by a directed probe, 2026-12-31 |
| Testcase | t_rv32d_trigger_lsu, checks CK-TLS-01, CK-TLS-02 and CK-TLS-04; t_rv32d_trigger_debug, checks CK-TDB-01 and CK-TDB-02; CFG-RV32-2, profile 0 |
| Seed | 1 |
| Log | `runs/20270101_old_rtl_p0_r3/t_rv32d_trigger_lsu/evaluate.log:1`, CK-TLS-01 fail |
| Reproduction | From `verification/rv32_dual`, on RTL `fc4e86c`: `python scripts/run_dut.py run t_rv32d_trigger_lsu --profile 0 --run-id rerun1` |
| Symptom | With older loads or stores waiting, a load trigger reports the load before the matching one, and a store trigger is lost |
| Expected | RISC-V Debug Specification, Sdtrig, mcontrol6: the trigger fires on the instruction whose address matches. REQ-XL-003, REQ-DBG-001 |
| Root-cause analysis | The compare inputs come from the issued operation in `ex_stage.sv:660` to `ex_stage.sv:663` (lines of RTL `fc4e86c`). The operation can still wait in `lsu_bypass` (`load_store_unit.sv:923`), while the load or store unit applies the match to the operation at its output |
| Evidence | Load trigger 22 of 28 cases correct, store trigger 22 of 28, execute trigger 28 of 28 |
| Classification | RTL defect |
| Confidence | FACT for the wrong result, reproduced by the test; the cause is read from the source and confirmed by the fix |
| Severity | High for debug: watchpoints are missed or stop at the wrong instruction. No effect while no trigger is set |
| Proposed action | Fix RTL: compare the operation presented by the load/store unit, in its first cycle (`load_store_unit.sv`, `ex_stage.sv`, common only; the pipe and 64-bit builds have Sdtrig = 0) |
| Conclusion | RTL defect of the CVA6 core; the test fails before and passes after the fix |
| Engineer Confirmation | Fix RTL |
| Engineer | Project owner (user), chat decision |
| Date | 2027-01-01 |
| Resolution | Plan approved by the owner in chat ("Duyệt, sửa cả sáu"), 2027-01-01, recorded by the AI agent. Change: compare the operation presented by the load/store unit, in its first cycle (`load_store_unit.sv`, `ex_stage.sv`, common only; the pipe and 64-bit builds have Sdtrig = 0). Before: CK-TLS-01, CK-TLS-02, CK-TLS-04, CK-TDB-01 and CK-TDB-02 FAIL (`runs/20270101_old_rtl_p0_r3`, the last two in `runs/20270101_old_rtl_p0`). After: PASS on profiles 0, 1 and 2. Regression: 66 of 66 PASS on each of the profiles 0, 1 and 2, 2 harts, seed 1 (`20270101_036fix_p0_*`, `_p1_*`, `_p2_*`; runs stopped by the memory guard were repeated). Pipe32 build: 15 of 15 PASS with the default options and with PIPE 3, G10 and G20; the G10 and G20 shadow comparisons report 0 mismatches. Lint of pipe32, pipe64 and rv64: no new message. Not run: 4 harts and 64-bit simulation, synthesis, timing. Commit: `746a9a3` |
| Status | Closed |

---

## 4. Closing rules

- `Fix RTL`: the bug closes when the Resolution names the commit and the run IDs of the test failing before and passing after the fix (R-311, R-312).
- `Update document`: the bug closes when the Resolution names the document and its new revision.
- `Ignore (waive)`: the bug closes when the Resolution names the waiver ID with its reason, risk and the condition that would reopen it (R-115).
- `Need more info`: the bug stays open; the Resolution states the question and to whom it was asked.
