"""
AI-GENERATED (Claude Opus 5.6, 2026-12-26) testcase source - candidate (R-117, R-231); engineer review pending (R-284).
Coverage-closure test: the need for it came from uncovered code; stimulus classes and every expected value come from the
RISC-V ISA specifications, the RV32 HDS and the independent models only (R-103). Not part of the approved vplan yet.

| Field | Content |
|---|---|
| Test ID and title | t_rv32d_cvl_fencei_storm - FENCE.I with misses in flight, modified lines and probes of the other hart |
| Priority and rationale | high; FENCE.I must wait for older accesses and must not disturb younger ones |
| Requirements and features | REQ-MEM-018, REQ-MEM-001, REQ-MEM-006, REQ-XL-012, PROTO-RISCV-ZIFENCEI; functions fence_i, mesi_coherence |
| DUT configuration and preconditions | CFG-RV32-2 (any timing profile) |
| Software flow | 40 rounds in each hart: store to new lines, rewrite an own code line, start loads of new lines, FENCE.I, at once more loads of new lines, call the rewritten code; AMOADD on shared lines between the rounds |
| Stimulus | refill data held for 250 clocks; memory READY 80 percent; both harts at the same time |
| Expected outcome | the code called after FENCE.I is the new code; every load returns the stored data; exact atomic sums |
| Defect/fault targeted | old instruction executed after FENCE.I, lost modified line, load result lost or mixed around FENCE.I, deadlock of the clean scan with misses in flight |
| Checker/oracle | evaluate_run kinds slots, sva, tohost |
| Reproducibility | deterministic; SEED and plusargs in tests/generated/t_rv32d_cvl_fencei_storm/plusargs.txt |
| Waveform | N/A: outside the ten R-283 priority tests |

| Check ID | Requirement / clause | Expected observation |
|---|---|---|
| CK-FIS-01 | PROTO-RISCV-ZIFENCEI | rewritten code is executed in every round |
| CK-FIS-02 | REQ-MEM-018 | loads older than FENCE.I return the right data |
| CK-FIS-03 | REQ-MEM-018 | loads younger than FENCE.I return the right data |
| CK-FIS-04 | REQ-MEM-006 | shared atomic sums are exact |
| CK-FIS-05 | REQ-MEM-001 | data stored before each FENCE.I are read by the other hart at the end |
| CK-FIS-06 | REQ-MEM-020 | both harts finish within the budget |
| CK-FIS-07 | PROTO-AXI4-A3.2 | no handshake violation on the memory port |
"""
TEST = 't_rv32d_cvl_fencei_storm'
SEED = 1
KIND = 'cpu'

from rv32d_lib import SLOT

R, NL = 40, 6                                    # rounds; lines of each kind per round


def build(p):
    p.plusargs.update({"MEM_RDY": 80, "TIMEOUT_CYCLES": 1500000})
    p.word("fgo", 0); p.line("fsum")
    D = lambda h: 0x81000000 + 0x1000000 * h     # stores; loads read words never written (0) and words of the previous round
    p.mem_rules.append("HOLD R 81000000 82ffffff 250")
    p.flag_set(1, "fgo", 1); p.flag_wait(0, "fgo", 1)
    base = p.encode("addi a0, a0, 1")
    for h in (0, 1):
        a = lambda *l: p.asm(h, *l)
        a("li s0, 0x%x" % D(h), "li s1, %d" % R, "li s2, 0x100", "li s3, 0", "li s4, 0", "li s5, 0", "li s6, 0x%x" % (D(h) + 0x800000), "la s7, fcode%d" % h, "li s8, 0x%x" % base, "la s9, fsum", "li a7, 0x100000")
        a(".align 4", "ftop%d:" % h)
        for i in range(NL):
            a("addi t0, s2, %d" % i, "sw t0, %d(s0)" % (16 * i))
        a("add s8, s8, a7", "sw s8, 0(s7)")      # next round: addi a0, a0, k+1
        a(*["lw %s, %d(s6)" % (r, 16 * i) for i, r in enumerate(("t0", "t1", "t2"))])
        a("fence.i")
        a(*["lw %s, %d(s6)" % (r, 1024 + 16 * i) for i, r in enumerate(("t3", "t4", "t5"))], "lw t6, 0(s0)", "lw a6, %d(s0)" % (16 * NL - 16))
        a("li a0, 0", "jalr ra, 0(s7)")
        a("li a1, %d" % (R + 2), "sub a1, a1, s1", "xor a1, a1, a0", "or s3, s3, a1")          # code: round number + 2
        a("or s4, s4, t0", "or s4, s4, t1", "or s4, s4, t2", "or s5, s5, t3", "or s5, s5, t4", "or s5, s5, t5")
        a("xor t6, t6, s2", "or s5, s5, t6", "addi a1, s2, %d" % (NL - 1), "xor a6, a6, a1", "or s5, s5, a6")
        a("li a1, 1", "amoadd.w zero, a1, (s9)", "addi a2, s9, 4", "amoadd.w zero, s1, (a2)")
        a("addi s0, s0, 256", "addi s6, s6, 128", "addi s2, s2, 16", "addi s1, s1, -1", "beqz s1, fdone%d" % h, "j ftop%d" % h, "fdone%d:" % h, "fence")
        for r, n in (("s3", "code"), ("s4", "old"), ("s5", "young")):
            p.store_slot(h, r, n)
    p.flag_set(1, "fgo", 2); p.flag_wait(0, "fgo", 2); p.flag_set(0, "fgo", 3); p.flag_wait(1, "fgo", 3)
    for h in (0, 1):
        p.asm(h, "la s9, fsum", "lw t0, 0(s9)", "lw t1, 4(s9)"); p.store_slot(h, "t0", "n"); p.store_slot(h, "t1", "w")
        p.asm(h, "li s0, 0x%x" % D(1 - h), "li s1, %d" % R, "li s2, 0x100", "li s3, 0", "fv%d:" % h)
        for i in range(NL):
            p.asm(h, "lw t0, %d(s0)" % (16 * i), "addi t1, s2, %d" % i, "xor t0, t0, t1", "or s3, s3, t0")
        p.asm(h, "addi s0, s0, 256", "addi s2, s2, 16", "addi s1, s1, -1", "bnez s1, fv%d" % h); p.store_slot(h, "s3", "peer")
        p.end(h)
        p.asm(h, ".align 4", "fcode%d:" % h, "addi a0, a0, 1", "ret", ".align 4")
    z = lambda n, v=0: {str(SLOT(p, h, n)): v for h in (0, 1)}
    p.check("CK-FIS-01", "PROTO-RISCV-ZIFENCEI", "slots", values=z("code"))
    p.check("CK-FIS-02", "REQ-MEM-018", "slots", values=z("old"))
    p.check("CK-FIS-03", "REQ-MEM-018", "slots", values=z("young"))
    p.check("CK-FIS-04", "REQ-MEM-006", "slots", values={**z("n", 2 * R), **z("w", R * (R + 1))})
    p.check("CK-FIS-05", "REQ-MEM-001", "slots", values=z("peer"))
    p.check("CK-FIS-06", "REQ-MEM-020", "tohost", code=1)
    p.check("CK-FIS-07", "PROTO-AXI4-A3.2", "sva", id="a_axi_mem_stable")
