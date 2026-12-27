"""
AI-GENERATED (Claude Opus 5.6, 2026-12-24) testcase source - candidate (R-117, R-231); engineer review pending (R-284).
Coverage-closure test: the need for it came from uncovered code; stimulus classes and every expected value come from the
RISC-V ISA specifications, the RV32 HDS and the independent models only (R-103). Not part of the approved vplan yet.

| Field | Content |
|---|---|
| Test ID and title | t_rv32d_swp_events - Hardware performance event selectors 1 to 22 with known instruction counts |
| Priority and rationale | medium; closes reachable code-coverage gaps |
| Requirements and features | REQ-XL-013, REQ-PMU-007 (Event_Map CVA6 rows); function pmu_counting |
| DUT configuration and preconditions | CFG-RV32-2 (any timing profile) |
| Software flow | boot; hart 0 programs six counters at a time, runs a kernel with a known number of loads, stores, branches, calls, returns, FP operations and exceptions, inhibits the counters and reads them; hart 1 idles |
| Stimulus | selectors 0 to 31 on mhpmcounter3 to 8 with two kernels |
| Expected outcome | counts of architectural events equal the number of executed instructions; undefined selectors count 0; indicator events are at most the number of cycles |
| Defect/fault targeted | wrong selector mapping, count while inhibited, missed or doubled event |
| Checker/oracle | evaluate_run kinds slots/slots_mask; expected values computed by the generator from the ISA models |
| Reproducibility | deterministic; SEED and plusargs in tests/generated/t_rv32d_swp_events/plusargs.txt |
| Waveform | N/A: outside the ten R-283 priority tests |

| Check ID | Requirement / clause | Expected observation |
|---|---|---|
| CK-SEV-01 | REQ-XL-013 | loads, stores, calls, returns, FP operations: exact count |
| CK-SEV-02 | REQ-XL-013 | branches: conditional branches counted, at most all control transfers |
| CK-SEV-03 | REQ-XL-013 | exceptions and exception returns: exact count |
| CK-SEV-04 | REQ-XL-013 | selector 0 and selectors 23 to 31 count nothing |
| CK-SEV-05 | REQ-XL-013 | indicator events are bounded by the cycle count; TLB misses are 0 without translation |
| CK-SEV-06 | REQ-XL-013 | inhibited counters keep their value; event registers read back |
"""
TEST = 't_rv32d_swp_events'
SEED = 1
KIND = 'cpu'

from sweep_lib import Sweep


def build(p):
    R = "REQ-XL-013"
    s = Sweep(p)
    p.line("evd", [1, 2, 3, 4])
    s.pmp_open()
    s.a("li t0, 0x2000", "csrs mstatus, t0", "la s1, evd", "j ev_start", ".align 2", "ev_f1:", "csrr zero, mscratch", "ret", "ev_trap:", "csrr a6, mepc", "addi a6, a6, 4", "csrw mepc, a6", "mret", "ev_start:")
    SEP = "csrr zero, mscratch"                                # a CSR instruction commits alone: at most one counted event per cycle
    def kernel(kind):
        out = []
        if kind == "mix":                                       # 5 loads, 4 stores, 3 conditional branches, 2 calls, 2 returns, 4 FP
            for i in range(5):
                out += ["lw a1, %d(s1)" % (4 * (i % 4)), SEP]
            for i in range(4):
                out += ["sw a1, %d(s1)" % (4 * i), SEP]
            for i in range(3):
                t = p.label("evb"); out += ["%s zero, zero, %s" % (("beq", "bne", "bge")[i], t), SEP, "%s:" % t, SEP]
            out += ["jal ra, ev_f1", SEP, "jal ra, ev_f1", SEP]
            for i in range(4):
                out += ["fadd.s fa0, fa1, fa2", SEP]
        else:                                                   # 3 exceptions, 3 returns, no load or store
            for _ in range(3):
                out += [".align 2", "ecall", SEP]
        return out
    exact = {"mix": {5: 5, 6: 4, 7: 0, 8: 0, 0xC: 2, 0xD: 2, 0x15: 4}, "exc": {5: 0, 6: 0, 7: 3, 8: 3, 0xB: 0, 0xC: 0, 0xD: 0, 0x15: 0}}
    for kind in ("mix", "exc"):
        for base in range(0, 32, 6):
            sel = [x for x in range(base, min(base + 6, 32))]
            s.a("li t0, -1", "csrw mcountinhibit, t0")
            for i, e in enumerate(sel):
                s.a("li t0, %d" % e, "csrw mhpmevent%d, t0" % (3 + i), "csrw mhpmcounter%d, zero" % (3 + i), "csrw mhpmcounter%dh, zero" % (3 + i), "csrr a0, mhpmevent%d" % (3 + i))
                s.rec("CK-SEV-06", R, "a0", e, 0x1F)
            s.a("csrr s2, mtvec", "la t0, ev_trap", "csrw mtvec, t0", "fence", "csrw mcycle, zero", "csrw mcountinhibit, zero")
            s.a(*kernel(kind))
            s.a(".align 2", "li t0, -1", "csrw mcountinhibit, t0", "csrw mtvec, s2", "csrr s3, mcycle", "nop", "lw a1, 0(s1)", "sw a1, 0(s1)")
            for i, e in enumerate(sel):
                s.a("csrr a0, mhpmcounter%d" % (3 + i))
                if e in exact[kind]:
                    s.rec("CK-SEV-03" if e in (7, 8) else "CK-SEV-01", R, "a0", exact[kind][e])
                elif e == 0 or e > 0x16:
                    s.rec("CK-SEV-04", R, "a0", 0)
                elif e in (3, 4):
                    s.rec("CK-SEV-05", R, "a0", 0)
                elif e == 9:
                    lo, hi = (3, 7) if kind == "mix" else (0, 0)
                    s.a("addi a0, a0, %d" % -lo, "sltiu a0, a0, %d" % (hi - lo + 1)); s.rec("CK-SEV-02", R, "a0", 1)
                else:
                    s.a("sltu a0, s3, a0"); s.rec("CK-SEV-05", R, "a0", 0)
    s.a("csrw mcountinhibit, zero")
    s.finish(); p.end(1)
