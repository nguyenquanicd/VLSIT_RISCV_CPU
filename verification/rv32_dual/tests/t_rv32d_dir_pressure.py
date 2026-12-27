"""
AI-GENERATED (Claude Opus 5.6, 2026-12-24) testcase source - candidate (R-117, R-231); engineer review pending (R-284).
Coverage-closure test: the need for it came from uncovered code; stimulus classes and every expected value come from the
RISC-V ISA specifications, the RV32 HDS and the independent models only (R-103). Not part of the approved vplan yet.

| Field | Content |
|---|---|
| Test ID and title | t_rv32d_dir_pressure - Directory replacement in one set with a slow memory port |
| Priority and rationale | medium; closes reachable code-coverage gaps |
| Requirements and features | REQ-MEM-010, REQ-MEM-019; function dir_replacement |
| DUT configuration and preconditions | CFG-RV32-2 (any timing profile) |
| Software flow | boot; both harts write, read, AMO and flush words of lines that share directory sets; each word has one writer; both harts compare all words at the end |
| Stimulus | 20 lines of one directory set, store-heavy order, READY 35 percent and latency up to 10 on the memory port, slow MMIO port |
| Expected outcome | every read of an own word returns the last own write; after the barrier both harts read the final value of every word |
| Defect/fault targeted | lost dirty data on a directory victim, stale copy after replacement, deadlock of a victim transaction |
| Checker/oracle | evaluate_run kinds slots/slots_mask; expected values computed by the generator from the ISA models |
| Reproducibility | deterministic; SEED and plusargs in tests/generated/t_rv32d_dir_pressure/plusargs.txt |
| Waveform | N/A: outside the ten R-283 priority tests |

| Check ID | Requirement / clause | Expected observation |
|---|---|---|
| CK-DPR-01 | REQ-MEM-010 | hart 0: own words during the run |
| CK-DPR-02 | REQ-MEM-010 | hart 1: own words during the run |
| CK-DPR-03 | REQ-MEM-010 | hart 0 reads the final value of all words |
| CK-DPR-04 | REQ-MEM-010 | hart 1 reads the final value of all words |
| CK-DPR-05 | REQ-MEM-019 | both harts finish: no lost victim or cancel |
"""
TEST = 't_rv32d_dir_pressure'
SEED = 1
KIND = 'cpu'

from sweep_lib import Sweep

BASE, STRIDE, N, OPS = 0x80600000, 0x2000, 20, 700


def build(p):
    import random
    rng = random.Random(1000 + p.seed)
    p.plusargs.update({"MEM_RDY": 35, "MEM_LAT": 10, "MMIO_RDY": 35, "MMIO_LAT": 6, "TIMEOUT_CYCLES": 3000000})
    R, R2 = "REQ-MEM-010", "REQ-MEM-019"
    s = Sweep(p)
    s.pmp_open()
    lines = [BASE + STRIDE * i for i in range(N)]
    p.word("dgo", 0); p.line("derr", [0, 0, 0, 0])
    val = {}
    def addr(h, a):
        p.asm(h, "li a1, 0x%x" % a)
    def compare(h, exp):
        ok = p.label("dpk")
        p.asm(h, "li a3, 0x%x" % exp, "beq a2, a3, %s" % ok, "addi s9, s9, 1", "%s:" % ok)
    p.asm(0, "li s9, 0", "la s6, dtrap", "li s5, 0"); p.asm(1, "li s9, 0")
    for h in (0, 1):
        for a in lines:                                          # word h and word h+2 of a line belong to hart h
            for w in (h, h + 2):
                val[a + 4 * w] = rng.getrandbits(32)
                addr(h, a + 4 * w); p.asm(h, "li a2, 0x%x" % val[a + 4 * w], "sw a2, 0(a1)")
    p.flag_set(1, "dgo", 1); p.flag_wait(0, "dgo", 1); p.flag_set(0, "dgo", 2); p.flag_wait(1, "dgo", 2)
    for h in (0, 1):
        for _ in range(OPS):
            a = rng.choice(lines) + 4 * (h + rng.choice((0, 2))); k = rng.random()
            addr(h, a)
            if k < 0.30:
                p.asm(h, "lw a2, 0(a1)"); compare(h, val[a])
            elif k < 0.80:
                val[a] = rng.getrandbits(32); p.asm(h, "li a2, 0x%x" % val[a], "sw a2, 0(a1)")
            elif k < 0.92:
                d = rng.getrandbits(16); p.asm(h, "li a4, 0x%x" % d, "amoadd.w a2, a4, (a1)"); compare(h, val[a]); val[a] = (val[a] + d) & 0xFFFFFFFF
            else:
                p.asm(h, rng.choice(("cbo.flush (a1)", "cbo.clean (a1)")))
    p.asm(1, "fence"); p.flag_set(1, "dgo", 3); p.flag_wait(0, "dgo", 3); p.asm(0, "mv s4, s9", "li s9, 0", "fence")
    p.asm(1, "la a1, derr", "sw s9, 0(a1)", "li s9, 0", "fence"); p.flag_set(0, "dgo", 4); p.flag_wait(1, "dgo", 4)
    for h in (0, 1):
        for a in sorted(val):
            addr(h, a); p.asm(h, "lw a2, 0(a1)"); compare(h, val[a])
    p.asm(1, "la a1, derr", "sw s9, 4(a1)", "fence"); p.flag_set(1, "dgo", 5); p.flag_wait(0, "dgo", 5)
    s.rec("CK-DPR-01", R, "s4", 0); s.rec("CK-DPR-03", R, "s9", 0)
    s.a("la a1, derr", "lw a2, 0(a1)", "lw a3, 4(a1)", "la a1, dgo", "lw a4, 0(a1)")
    s.rec("CK-DPR-02", R, "a2", 0); s.rec("CK-DPR-04", R, "a3", 0); s.rec("CK-DPR-05", R2, "a4", 5)
    s.finish(); p.end(1)
    # an unexpected trap of hart 0 ends the test: cause, tval and epc are reported as checkpoints, the result records stay 0
    s.a("dtrap:", "lui t6, 0x10000", "csrr t5, mcause", "sw t5, 0x200(t6)", "csrr t5, mtval", "sw t5, 0x200(t6)", "csrr t5, mepc", "sw t5, 0x200(t6)", "li a0, 13", "j test_end")
