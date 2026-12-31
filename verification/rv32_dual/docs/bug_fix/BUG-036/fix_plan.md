# Fix plan for BUG-036 to BUG-041

| Field | Value |
|---|---|
| Decision | Approved by the owner in chat ("Duyệt, sửa cả sáu"), 2027-01-01 |
| Author | AI agent Claude Opus 5.6 (claude-opus-5-6), 2026-12-31 |
| RTL baseline | `95dd956` (repository at `fc4e86c`) |
| Input | BUG-036 of the bug report, and the external report `baocao.tar.gz` (another CVA6 project, 2026-12-29, 17 items) |

The results after approval are in the bug report (BUG-036 to BUG-041).

## Result of the 17 report items on this RTL

| Report item | Result here | Bug |
|---|---|---|
| I8a interrupt taken after mie/mip is cleared | Present, reproduced | BUG-037 |
| WFI interrupt taken too late | Present, reproduced: 9 instructions late (2 in the report) | BUG-038 |
| I7 mstatus.FS stays Clean when only fflags change | Present, reproduced | BUG-039 |
| I2 minstret write carries into minstreth | Present, reproduced | BUG-040 |
| I15 load trigger | No hang seen, but the trigger can report the wrong load | BUG-041 |
| ST store trigger | No hang seen, but the trigger can be lost | BUG-041 |
| I16 (two items), B20, I17, I18: trigger action 1, dcsr.cause, dmode, tinfo, disabled trigger | Fixed by commit `301d159`; code read, action 1 not simulated | Test added below |
| I4 pmpaddr bit 0 | Fixed | BUG-026 |
| B13 load bus error cause | Fixed | BUG-009 |
| STEP_STORE | Fixed | BUG-028 |
| EBREAK overwrites trap CSRs | Fixed | BUG-027 |
| STEP_MRET | Fixed | BUG-033 |
| STEP_TRAP | Fixed | BUG-029 |

## Root cause and change

`common` = `rtl/common/modified/cva6/core`, `pipe` = `rtl/pipe_profile/common/modified/cva6/core`.

| Bug | Severity | Root cause | Change | Files |
|---|---|---|---|---|
| BUG-036 | Medium | Trigger module: two drivers on `in_trap_handler_*`, RV64 bit selects and width mismatches in the RV32 build; one waiver names an old line | One driver per variable, 64-bit copies for the RV64 fields, explicit casts, `tdata3_o` default 0; waiver line numbers follow the code (same waivers) | common `trigger_module.sv`; `rv32_upstream_waivers.vlt`, `.md` |
| BUG-037 | High | An interrupt is attached when an instruction is decoded. Writes of mie, mip, mideleg, sie, sip and the hypervisor equivalents do not flush, so younger instructions keep the old interrupt state | Set `flush_o` in the 11 write items | common and pipe `csr_regfile.sv` |
| BUG-038 | Medium | Instructions behind WFI are decoded before the hart sleeps and carry no interrupt; they all commit first. The privileged specification requires mepc = pc + 4 | Flush when WFI commits, and decode nothing while the hart waits | common and pipe `csr_regfile.sv`, `cva6.sv` |
| BUG-039 | Medium | FS becomes Dirty only for a written F register or an FP CSR write, not for flags of an instruction with an integer result | Also set Dirty when the commit stage writes a non-zero flag | common and pipe `csr_regfile.sv` |
| BUG-040 | Low | The increment of the writing instruction is added before one half is replaced, so it can carry into the other half | The write replaces the increment | common and pipe `csr_regfile.sv` (pipe also in the G10 and G20 counters) |
| BUG-041 | High for debug | The trigger compares the operation being issued. It can still wait in `lsu_bypass` behind older ones, while the load or store unit applies the match to the operation it holds | Compare the operation presented by the load/store unit, in its first cycle | common `load_store_unit.sv`, `ex_stage.sv` |

The 64-bit build shares the common files. Triggers are off in the 64-bit and pipe builds.

## Trial on copied RTL (RV32, 2 harts, profile 0, seed 1)

| Check | Present RTL | Trial RTL |
|---|---|---|
| Clear mie or mip right after setting it, 8 cases | 4 traps with the bit already 0 | 0 |
| mepc of the interrupt that ends WFI, 4 cases | pc + 4 + 36 bytes | pc + 4 |
| FS after FCVT.W.S with NX | Clean | Dirty |
| Write minstret at 0xFFFFFFFF, then read minstreth | 1 | 0 |
| Load trigger, action 0, 28 cases | 22 correct, 6 report the load before | 28 correct |
| Store trigger, action 0, 28 cases | 22 correct, 6 not reported | 28 correct |
| Execute trigger, action 0, 28 cases | 28 correct | 28 correct |
| Lint, six RV32 configurations | FAIL, 53 warnings each | PASS, 0 warnings |
| Lint, pipe32, pipe64, rv64 | baseline | no new message on pipe; one on rv64 (`sdtrig_lsu_valid` unused) |
| Campaign regression | 63 of 63 PASS | 63 of 63 PASS |

The rv64 message is removed in the final change by assigning the signal outside the condition.

An external interrupt arriving around a clear of mie.MEIE, 70 delays, did not show BUG-037 on the present RTL. The back-to-back CSR sequence shows it every time.

## Side effects and risk

- **BUG-037, BUG-038, low to medium.** These CSR writes and WFI now cost a pipeline refill. The PMU count of empty fetch cycles can change around them.
- **BUG-041, medium.** The compare moves behind the `lsu_bypass` output, in front of the store unit. Its timing is not measured.
- **BUG-040, medium on pipe.** The counters split by G10 and G20 change. Their shadow comparison must stay clean.
- **BUG-036, low.** No functional change is intended. It is proven by the equivalence check below.

## Verification after approval

1. Three new tests, each shown to fail on the old RTL or, for the third, to cover code not yet simulated:
   - `t_rv32d_csr_irq_order`: BUG-037, 038, 039, 040.
   - `t_rv32d_trigger_lsu`: BUG-041, load and store triggers behind waiting operations.
   - `t_rv32d_trigger_debug`: action 1 into Debug Mode, dcsr.cause, dmode, disabled trigger, tinfo.
2. Equivalence of the old and new `trigger_module.sv` in the RV32 configuration.
3. Lint matrix, port audit, and lint of the rv64, pipe32 and pipe64 branches.
4. Regression on profiles 0, 1 and 2, and the pipe32 suite (13 tests).
5. Coverage measured again if the owner asks for it.

Not covered: 4 harts and 64-bit simulation, synthesis and timing.

## Documents

RV32 HDS: Section on G10 and G20 (the `k` term is removed), WFI and interrupt CSR behavior, trigger compare point, revision row. Bug report: BUG-037 to BUG-041 and the closing of BUG-036.
