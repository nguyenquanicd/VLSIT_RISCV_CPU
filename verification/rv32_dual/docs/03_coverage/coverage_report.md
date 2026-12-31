# Coverage report - RV32 dual-CPU cluster

| Field | Value |
|---|---|
| Design and revision | `m_vlsit_riscv_cluster_axi_top`, CFG-RV32-2, RTL of commit `746a9a3` (all RTL fixes up to BUG-041), RV32 HDS rev 0.25 |
| Campaign and scope | Verilator 5.055; all 84 planned runs, all PASS: 66 programs with seed 1, and 18 runs with seeds 2 to 4 of six tests, profile 0; run list `coverage_inputs.json`. Functional: also lint and port audit (both PASS) on the same RTL (`20270101_036fix_static`), the 66 tests on profiles 0, 1 and 2 without code coverage, and the formal runs of 2026-12-24 and 2026-12-25 (made before the RTL fixes and the triggers, not repeated) |
| Author | AI agent Claude Opus 5.6 (claude-opus-5-6), 2027-01-01 |
| Decision | G5 pending. No exclusion is approved |

## Result

| Metric | Result |
|---|---|
| Functional bins, blocked bins left out | 159 / 161 = 98.8 % |
| Functional bins, blocked bins counted | 159 / 175 = 90.9 % (14 bins wait for the LLC register table, Q-G0-04) |
| Line, raw | 5174 / 7157 = 72.3 % |
| Expression, raw | 7734 / 10687 = 72.4 % |
| Toggle, raw | 161851 / 308126 = 52.5 % |

The earlier 95 % goal was withdrawn by the owner. The coverage level is an open G5 decision.

## Calculation method

A line or expression point is one source point; it is hit when any instance in any run hits it. `line` includes branches. Toggle points are bits of the source. The scope is the project RTL and the modified licensed RTL; unmodified third-party files are out of scope. Metrics are never averaged.

"Constant points" cannot change value in this configuration according to `env/coverage/cov_unreachable.py`; they are **candidate** exclusions like the groups below.

| Metric | Raw | Without constant points |
|---|---:|---:|
| Line | 5174 / 7157 = 72.3 % | 5174 / 5711 = 90.6 % |
| Expression | 7734 / 10687 = 72.4 % | 7734 / 8744 = 88.4 % |
| Toggle | 161851 / 308126 = 52.5 % | not analysed |

The previous measurement is that of RTL `95dd956`, 81 runs. Without constant points:

| Part | Line, previous | Line, now | Expression, previous | Expression, now |
|---|---:|---:|---:|---:|
| `trigger_module.sv` | 60 / 166 = 36.1 % | 105 / 158 = 66.5 % | 84 / 171 = 49.1 % | 134 / 162 = 82.7 % |
| All other files | 5055 / 5548 = 91.1 % | 5069 / 5553 = 91.3 % | 7545 / 8559 = 88.2 % | 7600 / 8582 = 88.6 % |

The gain comes from the three new tests, `t_rv32d_csr_irq_order`, `t_rv32d_trigger_lsu` and `t_rv32d_trigger_debug`. No line point that was covered before is lost.

Approved exclusions: 0, so the adjusted values equal the raw values.

## Uncovered line points that are not constant (537)

| Group | Points | Reason | Disposition |
|---|---:|---|---|
| A | 62 | Vector FP, FP16/FP8/FP64 formats and CV-X-IF: not configured (RVF only) | candidate |
| B | 46 | Hardware prefetcher: its set inputs are tied to 0 (`cva6.sv:1839`, `:1842`) | candidate |
| C | 29 | Whole-cache invalidate and the FLUSH_ALL path outside FENCE mode: `InvalidateOnFlush` = 0. That FLUSH_ALL always runs in FENCE mode is not proven | candidate, proof open |
| D | 7 | `C23-MON` simulation monitors, no hardware | candidate |
| E | 51 | `default` branches; reachability of each state is not proven | candidate, proof open |
| F | 3 | LLC scratchpad mode, disabled by the project | candidate |
| G | 275 | Reachable or not proven unreachable | open |
| H | 10 | Byte reversal in the load and store units: MBE is read-only 0 since the BUG-025 fix | candidate |
| T | 54 | Hardware triggers: 53 points in `trigger_module.sv`, 1 in `load_unit.sv` | open |

If a human approves the constant points and groups A to F and H, line coverage is 5174 / 5503 = 94.0 %.

Group C is weaker than it looks: a new test reached one point that this group had listed (`hpdcache_cmo.sv:285`). Do not approve group C without a proof for each point.

Group G is mainly back-pressure and error states of `hpdcache_ctrl_pe` (31), `axi_atop_filter` (25), `m_vlsit_riscv_hpd_probe_engine` (18), `hpdcache_uncached` (15), `commit_stage` (12), `m_vlsit_riscv_coh_fabric` (12) and `axi_llc_hit_miss` (11). More seeds of the existing tests will not close it; it needs new directed tests or formal proofs.

Group T: 29 of the 54 points belong to match types that this configuration does not build (`SdtrigSupportedMatch` enables only "equal"). They may be unreachable, but this is not proven, so they stay open. The rest includes trigger matches in S and U mode and data (`select` = 1) compare, which no test uses. The tests cover address match on fetch, load and store in M mode with action 0 (breakpoint exception) and action 1 (Debug Mode).

## Functional bins not hit

| Bin | Reason |
|---|---|
| `cg_proc_authoring` | Human review; not self-credited |
| `cg_proc_replay` | Cold replay in a fresh folder not run |

## Limits of this result

- The work found BUG-024 to BUG-036; BUG-037 to BUG-041 come from an external report. All bugs are closed. BUG-032 and BUG-035 are testbench defects.
- The functional bin catalog was written before the triggers existed and has no bin for them. The functional rate says nothing about the triggers.
- The 35 added coverage tests and the three new tests are not in the approved plan; they add code coverage only, no functional bin.
- Accepted deviations: LR faults and page-walk faults of stores may report the load or the store cause (HDS 14.6, corrected only in the pipeline copies).
- Code coverage is measured on profile 0, two harts. Four harts, 64-bit and pipe profiles are not measured. The build has 11 points that `cov_unreachable.py` could not match; they are not counted as constant.
- The coverage must be measured again after any RTL fix.

## Related files

| File | Purpose |
|---|---|
| `coverage_inputs.json` | Runs and verdicts behind the numbers |
| `uncovered_line_points.json` | The 537 points with their group |
| `functional_coverage.json` | Bin catalog result and contributing runs |
| `../bug_report.md` | BUG-024 to BUG-041 |
| `../bug_fix/BUG-024/fix_plan.md`, `../bug_fix/BUG-030/fix_plan.md`, `../bug_fix/BUG-034/fix_plan.md`, `../bug_fix/BUG-036/fix_plan.md` | Fix plans for BUG-024 to BUG-031, BUG-033, BUG-034 and BUG-036 to BUG-041 |
| `../../env/coverage/` | Scope, merge and constant-point scripts |
