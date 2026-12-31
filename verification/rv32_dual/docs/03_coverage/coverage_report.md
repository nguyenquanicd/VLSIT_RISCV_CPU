# Coverage report - RV32 dual-CPU cluster

| Field | Value |
|---|---|
| Design and revision | `m_vlsit_riscv_cluster_axi_top`, CFG-RV32-2, RTL of commit `95dd956` (fixes of BUG-024 to BUG-031, BUG-033 and BUG-034, and the hardware triggers of 2026-12-30), RV32 HDS rev 0.23 |
| Campaign and scope | Verilator 5.055; all 81 planned runs, all PASS: 63 programs with seed 1, and 18 runs with seeds 2 to 4 of six tests, profile 0; run list `coverage_inputs.json`. Functional: also lint (FAIL, BUG-036) and port audit (PASS) on the same RTL (`20261231_95dd956_static`), the 63 tests on profiles 0, 1 and 2 without code coverage, and the formal runs of 2026-12-24 and 2026-12-25 (made before the RTL fixes and the triggers, not repeated) |
| Author | AI agent Claude Opus 5.6 (claude-opus-5-6), 2026-12-31 |
| Decision | G5 pending. No exclusion is approved |

## Result

| Metric | Result |
|---|---|
| Functional bins, blocked bins left out | 153 / 161 = 95.0 % |
| Functional bins, blocked bins counted | 153 / 175 = 87.4 % (14 bins wait for the LLC register table, Q-G0-04) |
| Line, raw | 5115 / 7168 = 71.4 % |
| Expression, raw | 7629 / 10682 = 71.4 % |
| Toggle, raw | 161293 / 307860 = 52.4 % |

The earlier 95 % goal was withdrawn by the owner. The coverage level is an open G5 decision.

## Calculation method

A line or expression point is one source point; it is hit when any instance in any run hits it. `line` includes branches. Toggle points are bits of the source. The scope is the project RTL and the modified licensed RTL; unmodified third-party files are out of scope. Metrics are never averaged.

"Constant points" cannot change value in this configuration according to `env/coverage/cov_unreachable.py`; they are **candidate** exclusions like the groups below.

| Metric | Raw | Without constant points |
|---|---:|---:|
| Line | 5115 / 7168 = 71.4 % | 5115 / 5714 = 89.5 % |
| Expression | 7629 / 10682 = 71.4 % | 7629 / 8730 = 87.4 % |
| Toggle | 161293 / 307860 = 52.4 % | not analysed |

The rates are lower than in the previous measurement (RTL `c9181ff`, 79 of 81 runs) because `trigger_module.sv` is now in the scope and enabled. Without constant points:

| Part | Line | Expression |
|---|---:|---:|
| `trigger_module.sv` | 60 / 166 = 36.1 % | 84 / 171 = 49.1 % |
| All other files | 5055 / 5548 = 91.1 % | 7545 / 8559 = 88.2 % |
| Previous measurement, all files | 5041 / 5530 = 91.2 % | 7525 / 8505 = 88.5 % |

The six line points that the previous measurement had lost (`axi_llc_w_master.sv:153`, `:244`, `m_vlsit_riscv_fault_record.sv:71`, `:72`, `:90`, `hpdcache_ctrl_pe.sv:1166`) are covered again, now that `t_rv32d_cvl_miss_storm` and `t_rv32d_fatal_llc_eviction` have valid coverage runs.

Approved exclusions: 0, so the adjusted values equal the raw values.

## Uncovered line points that are not constant (599)

| Group | Points | Reason | Disposition |
|---|---:|---|---|
| A | 62 | Vector FP, FP16/FP8/FP64 formats and CV-X-IF: not configured (RVF only) | candidate |
| B | 46 | Hardware prefetcher: its set inputs are tied to 0 (`cva6.sv:1834`, `:1837`) | candidate |
| C | 29 | Whole-cache invalidate and the FLUSH_ALL path outside FENCE mode: `InvalidateOnFlush` = 0. That FLUSH_ALL always runs in FENCE mode is not proven | candidate, proof open |
| D | 7 | `C23-MON` simulation monitors, no hardware | candidate |
| E | 51 | `default` branches; reachability of each state is not proven | candidate, proof open |
| F | 3 | LLC scratchpad mode, disabled by the project | candidate |
| G | 275 | Reachable or not proven unreachable | open |
| H | 10 | Byte reversal in the load and store units: MBE is read-only 0 since the BUG-025 fix | candidate |
| T | 116 | Hardware triggers: 106 points in `trigger_module.sv`, 10 in `load_unit.sv`, `store_unit.sv` and `decoder.sv`. No test of this campaign makes a trigger match | open |

If a human approves the constant points and groups A to F and H, line coverage is 5115 / 5506 = 92.9 %.

Group C is weaker than it looks: a new test reached one point that this group had listed (`hpdcache_cmo.sv:285`). Do not approve group C without a proof for each point.

Group G is mainly back-pressure and error states of `hpdcache_ctrl_pe` (31), `axi_atop_filter` (25), `m_vlsit_riscv_hpd_probe_engine` (18), `hpdcache_uncached` (15), `commit_stage` (12), `m_vlsit_riscv_coh_fabric` (12) and `axi_llc_hit_miss` (11). More seeds of the existing tests will not close it; it needs new directed tests or formal proofs.

Group T is a real gap of this campaign. `t_rv32d_swp_csr` checks only the trigger CSRs. Address match on fetch, load and store, the breakpoint exception (action 0) and Debug Mode entry (action 1) are not tested here. Some points belong to match types that this configuration does not build (`SdtrigSupportedMatch` enables only "equal"); they may be unreachable, but this is not proven, so they stay open.

## Functional bins not hit

| Bin | Reason |
|---|---|
| `cg_lint_cfg`, 6 bins (2 and 4 harts, profiles 0, 1 and 2) | Hit before; lint now fails with 53 warnings in each configuration, from the trigger change of 2026-12-30 (BUG-036) |
| `cg_proc_authoring` | Human review; not self-credited |
| `cg_proc_replay` | Cold replay in a fresh folder not run |

## Limits of this result

- The work found BUG-024 to BUG-036. BUG-024 to BUG-035 are closed; BUG-032 and BUG-035 of them are testbench defects. BUG-036 (lint fails on the measured RTL) is open and waits for a decision.
- The functional bin catalog was written before the triggers existed and has no bin for them. The functional rate says nothing about the triggers.
- The 35 added coverage tests are not in the approved plan; they add code coverage only, no functional bin.
- Accepted deviations: LR faults and page-walk faults of stores may report the load or the store cause (HDS 14.6, corrected only in the pipeline copies).
- Code coverage is measured on profile 0, two harts. Four harts, 64-bit and pipe profiles are not measured. The build has 11 points that `cov_unreachable.py` could not match; they are not counted as constant.
- The coverage must be measured again after any RTL fix.

## Related files

| File | Purpose |
|---|---|
| `coverage_inputs.json` | Runs and verdicts behind the numbers |
| `uncovered_line_points.json` | The 599 points with their group |
| `functional_coverage.json` | Bin catalog result and contributing runs |
| `../bug_report.md` | BUG-024 to BUG-036 |
| `../bug_fix/BUG-024/fix_plan.md`, `../bug_fix/BUG-030/fix_plan.md`, `../bug_fix/BUG-034/fix_plan.md` | Fix plans for BUG-024 to BUG-031, BUG-033 and BUG-034 |
| `../../env/coverage/` | Scope, merge and constant-point scripts |
