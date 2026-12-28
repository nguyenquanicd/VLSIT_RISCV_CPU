# Coverage report - RV32 dual-CPU cluster

| Field | Value |
|---|---|
| Design and revision | `m_vlsit_riscv_cluster_axi_top`, CFG-RV32-2, RTL of commit `009dae1` (includes `c86ee47` and the fixes of BUG-024 to BUG-031, BUG-033 and BUG-034), RV32 HDS rev 0.23 |
| Campaign and scope | Verilator 5.055; 79 of 81 planned runs, all PASS: 61 of 63 programs with seed 1, and 18 runs with seeds 2 to 4 of six tests, profile 0. Two programs are missing, see "Limits of this result"; run list `coverage_inputs.json`. Functional: also lint, port audit, the 63 tests on profiles 0, 1 and 2 without code coverage, and the formal runs of 2026-12-24 and 2026-12-25 (made before these RTL fixes, not repeated) |
| Author | AI agent Claude Opus 5.6 (claude-opus-5-6), 2026-12-28 |
| Decision | G5 pending. No exclusion is approved |

## Result

| Metric | Result |
|---|---|
| Functional bins, blocked bins left out | 159 / 161 = 98.8 % |
| Functional bins, blocked bins counted | 159 / 175 = 90.9 % (14 bins wait for the LLC register table, Q-G0-04) |
| Line, raw | 5041 / 6717 = 75.0 % |
| Expression, raw | 7525 / 10155 = 74.1 % |
| Toggle, raw | 158543 / 301878 = 52.5 % |

The earlier 95 % goal was withdrawn by the owner. The coverage level is an open G5 decision.

## Calculation method

A line or expression point is one source point; it is hit when any instance in any run hits it. `line` includes branches. Toggle points are bits of the source. The scope is the project RTL and the modified licensed RTL; unmodified third-party files are out of scope. Metrics are never averaged.

"Constant points" cannot change value in this configuration according to `env/coverage/cov_unreachable.py`; they are **candidate** exclusions like the groups below.

| Metric | Raw | Without constant points |
|---|---:|---:|
| Line | 5041 / 6717 = 75.0 % | 5041 / 5530 = 91.2 % |
| Expression | 7525 / 10155 = 74.1 % | 7525 / 8505 = 88.5 % |
| Toggle | 158543 / 301878 = 52.5 % | not analysed |

The previous measurement, on the RTL before `c86ee47` with all 81 runs, gave line 5045 / 6711, expression 7530 / 10132 and toggle 159699 / 301740. Six line points were covered then and are not covered now: `axi_llc_w_master.sv:153`, `:244`, `m_vlsit_riscv_fault_record.sv:71`, `:72`, `:90` and `hpdcache_ctrl_pe.sv:1166`.

Approved exclusions: 0, so the adjusted values equal the raw values.

## Uncovered line points that are not constant (489)

| Group | Points | Reason | Disposition |
|---|---:|---|---|
| A | 62 | Vector FP, FP16/FP8/FP64 formats and CV-X-IF: not configured (RVF only) | candidate |
| B | 46 | Hardware prefetcher: its set inputs are tied to 0 (`cva6.sv:1834`, `:1837`) | candidate |
| C | 29 | Whole-cache invalidate and the FLUSH_ALL path outside FENCE mode: `InvalidateOnFlush` = 0. That FLUSH_ALL always runs in FENCE mode is not proven | candidate, proof open |
| D | 7 | `C23-MON` simulation monitors, no hardware | candidate |
| E | 51 | `default` branches; reachability of each state is not proven | candidate, proof open |
| F | 3 | LLC scratchpad mode, disabled by the project | candidate |
| G | 281 | Reachable or not proven unreachable | open |
| H | 10 | Byte reversal in the load and store units: MBE is read-only 0 since the BUG-025 fix | candidate |

If a human approves the constant points and groups A to F and H, line coverage is 5041 / 5322 = 94.7 %.

Group C is weaker than it looks: a new test reached one point that this group had listed (`hpdcache_cmo.sv:285`). Do not approve group C without a proof for each point.

Group G is mainly back-pressure and error states of `hpdcache_ctrl_pe` (32), `axi_atop_filter` (25), `m_vlsit_riscv_hpd_probe_engine` (18), `hpdcache_uncached` (15), `commit_stage` (12), `m_vlsit_riscv_coh_fabric` (12) and `axi_llc_hit_miss` (11). More seeds of the existing tests will not close it; it needs new directed tests or formal proofs.

## Functional bins not hit

| Bin | Reason |
|---|---|
| `cg_proc_authoring` | Human review; not self-credited |
| `cg_proc_replay` | Cold replay in a fresh folder not run |

## Limits of this result

- The work found BUG-024 to BUG-034. All except BUG-032 are fixed in the measured RTL; BUG-032 is a testbench defect, confirmed by the owner on 2026-12-27.
- Two programs have no valid coverage run: `t_rv32d_cvl_miss_storm` and `t_rv32d_fatal_llc_eviction`. The runner stopped every attempt because the free memory of the shared machine fell below 1 GiB. Both pass on the same RTL without code coverage on profiles 0, 1 and 2, so the functional result includes them. The code coverage numbers are therefore a lower value for the planned run list. The six points listed above fit what these two programs target; this is not confirmed until they run.
- The 35 added coverage tests are not in the approved plan; they add code coverage only, no functional bin.
- Accepted deviations: LR faults and page-walk faults of stores may report the load or the store cause (HDS 14.6, corrected only in the pipeline copies).
- The debug assertion `a_dbg_mode` prints FAILED for legal ebreak and step entries; it knows only request entries. `t_rv32d_swp_debug` does not use it.
- Code coverage is measured on profile 0, two harts. Four harts, 64-bit and pipe profiles are not measured. The build has 11 points that `cov_unreachable.py` could not match; they are not counted as constant.
- The coverage must be measured again after any RTL fix.

## Related files

| File | Purpose |
|---|---|
| `coverage_inputs.json` | Runs and verdicts behind the numbers |
| `uncovered_line_points.json` | The 489 points with their group |
| `functional_coverage.json` | Bin catalog result and contributing runs |
| `../bug_report.md` | BUG-024 to BUG-034 |
| `../bug_fix/BUG-024/fix_plan.md`, `../bug_fix/BUG-030/fix_plan.md`, `../bug_fix/BUG-034/fix_plan.md` | Fix plans for BUG-024 to BUG-031, BUG-033 and BUG-034 |
| `../../env/coverage/` | Scope, merge and constant-point scripts |
