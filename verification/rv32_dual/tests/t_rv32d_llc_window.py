"""
AI-GENERATED (Claude Opus 5.6, 2026-12-24) testcase source - candidate (R-117, R-231); engineer review pending (R-284).
Coverage-closure test: the need for it came from uncovered code; stimulus classes and every expected value come from the
RISC-V ISA specifications, the RV32 HDS and the independent models only (R-103). Not part of the approved vplan yet.

| Field | Content |
|---|---|
| Test ID and title | t_rv32d_llc_window - LLC service window: one response per access and no data loss for any access |
| Priority and rationale | medium; closes reachable code-coverage gaps |
| Requirements and features | REQ-IF-010, REQ-IF-008, REQ-IF-007, REQ-MEM-003, REQ-MEM-004; functions llc_service, axil_csr |
| DUT configuration and preconditions | CFG-RV32-2 (any timing profile) |
| Software flow | boot; both harts leave dirty lines; the AXI4-Lite port reads, writes 0 and writes all ones to every word of the first 256 bytes and to the last words of the window, with AW/W skew; both harts then rewrite and read back their data |
| Stimulus | all word offsets 0x5000-0x50FC, 0x5800, 0x5FFC; three AW/W orders; misaligned addresses; dirty data before the accesses |
| Expected outcome | each access gets exactly one response; an unassigned offset answers DECERR and reads 0; the reads after the writes are not an error that was OKAY before; memory data are unchanged. The register map of the window is not in the specification (Q-G0-04): register values are not checked and the bins of t_rv32d_llc_service_bist stay blocked |
| Defect/fault targeted | lost or duplicated bridge response, write without its data, data loss by a flush started from the window |
| Checker/oracle | evaluate_run kinds slots/slots_mask; expected values computed by the generator from the ISA models |
| Reproducibility | deterministic; SEED and plusargs in tests/generated/t_rv32d_llc_window/plusargs.txt |
| Waveform | N/A: outside the ten R-283 priority tests |

| Check ID | Requirement / clause | Expected observation |
|---|---|---|
| CK-LWN-01 | REQ-IF-010 | every access of the window has exactly one response of a legal type |
| CK-LWN-02 | REQ-IF-008 | a read answered with DECERR returns zero; last word of the window is reserved: DECERR |
| CK-LWN-03 | REQ-MEM-004 | data written before the window accesses are intact |
| CK-LWN-04 | REQ-MEM-003 | the cluster works after the attempted reconfiguration: new data read back by the other hart |
| CK-LWN-05 | REQ-IF-007 | misaligned accesses: SLVERR |
"""
TEST = 't_rv32d_llc_window'
SEED = 1
KIND = 'cpu'

from sweep_lib import Sweep


def build(p):
    import random
    rng = random.Random(p.seed)
    s = Sweep(p)
    s.pmp_open()
    W = 0x5000
    words = [W + 4 * i for i in range(64)] + [W + 0x800, W + 0xFFC]
    p.word("lgo", 0)
    for h in (0, 1):                                             # 64 dirty lines per hart, 4 KiB apart in groups: more than one LLC way
        p.asm(h, "li a1, 0x%x" % (0x80300000 + 0x40000 * h), "li a2, 64", "li a3, 0x%x" % (0x51000000 + (h << 20)), "lwf%d:" % h, "add a4, a3, a2", "sw a4, 0(a1)", "li a5, 0x810", "add a1, a1, a5", "addi a2, a2, -1", "bnez a2, lwf%d" % h, "fence")
    p.flag_set(1, "lgo", 1); p.flag_wait(0, "lgo", 1)
    ops = [p.axr(a) for a in words]
    ops += [p.axw(a, 0, skew=rng.choice((-3, 0, 3))) for a in words]
    ops += [p.axw(a, 0xFFFFFFFF, skew=rng.choice((-3, 0, 3))) for a in words]
    ops += ["WAIT 4000"] + [p.axr(a) for a in words]
    mis = [W + 1, W + 2, W + 0x13]
    ops += [p.axr(a) for a in mis] + [p.axw(a, 0) for a in mis]
    p.axil_block(0, 0x140, ops)
    def verify(h, own, tag, reg):                                # hart h sums the mismatches of the lines of hart 'own'
        l, k = p.label("lwv"), p.label("lwk")
        p.asm(h, "li a1, 0x%x" % (0x80300000 + 0x40000 * own), "li a2, 64", "li a3, 0x%x" % (tag + (own << 20)), "li %s, 0" % reg, "%s:" % l, "add a4, a3, a2", "lw a6, 0(a1)", "beq a6, a4, %s" % k,
              "addi %s, %s, 1" % (reg, reg), "%s:" % k, "li a5, 0x810", "add a1, a1, a5", "addi a2, a2, -1", "bnez a2, %s" % l)
    verify(0, 0, 0x51000000, "s1"); verify(0, 1, 0x51000000, "s2")
    s.rec("CK-LWN-03", "REQ-MEM-004", "s1", 0); s.rec("CK-LWN-03", "REQ-MEM-004", "s2", 0)
    p.flag_set(0, "lgo", 2); p.flag_wait(1, "lgo", 2)                 # hart 1 writes new data only after both checks
    p.asm(1, "li a1, 0x80340000", "li a2, 64", "li a3, 0x62100000", "lwg:", "add a4, a3, a2", "sw a4, 0(a1)", "li a5, 0x810", "add a1, a1, a5", "addi a2, a2, -1", "bnez a2, lwg", "fence")
    p.flag_set(1, "lgo", 3); p.flag_wait(0, "lgo", 3)
    verify(0, 1, 0x62000000, "s3")
    s.rec("CK-LWN-04", "REQ-MEM-003", "s3", 0)
    p.check("CK-LWN-01", "REQ-IF-010", "axil_window", counts=dict((str(a), 4) for a in words), resps=["OKAY", "SLVERR", "DECERR"], decerr_zero=False)
    p.check("CK-LWN-02", "REQ-IF-008", "axil_window", counts={str(W + 0xFFC): 4, str(W + 0x800): 4}, resps=["DECERR"], decerr_zero=True)
    p.check("CK-LWN-02b", "REQ-IF-008", "axil_window", counts=dict((str(a), 4) for a in words), resps=["OKAY", "SLVERR", "DECERR"], decerr_zero=True)
    p.check("CK-LWN-05", "REQ-IF-007", "axil_window", counts=dict((str(a), 2) for a in mis), resps=["SLVERR"], decerr_zero=False)
    s.finish(); p.end(1)
