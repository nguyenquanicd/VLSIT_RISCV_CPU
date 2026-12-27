"""
AI-GENERATED (Claude Opus 5.6, 2026-12-26) testcase source - candidate (R-117, R-231); engineer review pending (R-284).
Coverage-closure test: the need for it came from uncovered code; stimulus classes and every expected value come from the
RISC-V ISA specifications, the RV32 HDS and the independent models only (R-103). Not part of the approved vplan yet.

| Field | Content |
|---|---|
| Test ID and title | t_rv32d_cvc_fetch_kill - Fetch cancelled during an instruction page walk and during FENCE.I |
| Priority and rationale | medium; closes reachable code-coverage gaps |
| Requirements and features | REQ-XL-005, REQ-MEM-018; Privileged ISA 4.3.2, Zifencei |
| DUT configuration and preconditions | CFG-RV32-2 (any timing profile) |
| Software flow | boot; hart 0 runs 40 branch blocks in S mode under Sv32, first through 40 call pages, then with flushed TLB and the opposite branch direction; then 112 FENCE.I rounds over a chain of code lines; hart 1 idles |
| Stimulus | wrong-path calls into pages without a TLB entry, resolved after 1 to 33 divide cycles; code words patched before each FENCE.I, with a swept delay of 1 to 100 cycles before it, or with 0 to 7 other dirty lines and 0 to 7 instructions before the first jump |
| Expected outcome | wrong-path calls have no architectural effect; after FENCE.I the patched code runs |
| Defect/fault targeted | cancelled fetch returned as valid, fetch lost after a cancelled walk, stale instruction after FENCE.I |
| Checker/oracle | evaluate_run kinds slots/slots_mask; expected values computed by the generator from the ISA models |
| Reproducibility | deterministic; SEED and plusargs in tests/generated/t_rv32d_cvc_fetch_kill/plusargs.txt |
| Waveform | N/A: outside the ten R-283 priority tests |

| Check ID | Requirement / clause | Expected observation |
|---|---|---|
| CK-CFK-01 | REQ-XL-005 | S-mode program ends by its own environment call, no other trap |
| CK-CFK-02 | REQ-XL-005 | number of call-page executions: first pass only |
| CK-CFK-03 | REQ-XL-005 | number of taken branches: second pass only |
| CK-CFK-04 | REQ-MEM-018 | sum of the code chain after each patch and FENCE.I |
| CK-CFK-05 | REQ-MEM-018 | the patched words and the other dirty lines hold the stored data |
"""
TEST = 't_rv32d_cvc_fetch_kill'
SEED = 1
KIND = 'cpu'

from sweep_lib import Sweep, ECALL_S

V, Rd, W, Xe, G, A, D = 1, 2, 4, 8, 32, 64, 128
NB, VA, NC, ROUNDS = 40, 0x00800000, 20, 112


def build(p):
    import random
    rng = random.Random(p.seed)
    s = Sweep(p)
    s.pmp_open()
    p.data += [".align 12", "pt_root:", ".space 4096", "pt_l0:", ".space 4096", "tgt:", "addi a5, a5, 1", "jalr zero, 0(ra)", ".align 12", "kp0:",
               "li a4, 0", "li a5, 0", "li s2, -1", "li s3, 2", "li t5, -1", "kp_loop:", "sfence.vma"]
    for j in range(NB):                                                  # pass 1: s2 = max, branch not taken, call; pass 2: s2 = 0, branch taken after the divide
        k = j % 32
        p.data += ["li t4, 0x%x" % (1 << k), "divu t1, t5, t4", "bltu s2, t1, kp_ok%d" % j, "jal ra, kp0+%d" % (4096 * (j + 1)), "j kp_nx%d" % j, "kp_ok%d:" % j, "addi a4, a4, 1", "kp_nx%d:" % j]
    p.data += ["li s2, 0", "addi s3, s3, -1", "bnez s3, kp_loop", "la_end:", "ecall"]
    s.a("la t1, pt_root", "li t0, 0x%x" % (((0x80000000 >> 12) << 10) | V | Rd | W | Xe | G | A | D), "li t2, 0x800", "add t2, t2, t1", "sw t0, 0(t2)",
        "la t0, pt_l0", "srli t0, t0, 2", "ori t0, t0, 1", "sw t0, 8(t1)")
    s.a("la t1, pt_l0", "la t0, kp0", "srli t0, t0, 2", "ori t0, t0, 0x%x" % (V | Rd | Xe | A | D), "sw t0, 0(t1)",
        "la t0, tgt", "srli t0, t0, 2", "ori t0, t0, 0x%x" % (V | Rd | Xe | A | D), "li t2, %d" % NB, "ptl:", "addi t1, t1, 4", "sw t0, 0(t1)", "addi t2, t2, -1", "bnez t2, ptl")
    s.a("fence rw, rw", "la t0, pt_root", "srli t0, t0, 12", "li t1, 0x80000000", "or t0, t0, t1", "csrw satp, t0", "sfence.vma", "fence.i")
    back = p.label("back")
    a = s.item()
    s.a("li t0, 0x%x" % VA, "csrw mepc, t0", "li t0, 0x1800", "csrc mstatus, t0", "li t0, 0x800", "csrs mstatus, t0", "la s6, %s" % back, "li s5, 0", "mret", ".align 2", "%s:" % back,
        "csrw satp, zero", "sfence.vma", "la t0, la_end", "la t1, kp0", "sub t0, t0, t1", "li t1, 0x%x" % VA, "add t0, t0, t1", "lw t1, 8(s8)", "sub s2, t0, t1")
    s.expect("CK-CFK-01", "REQ-XL-005", a, ECALL_S); s.expect("CK-CFK-01", "REQ-XL-005", a + 12, 1)
    s.rec("CK-CFK-01", "REQ-XL-005", "s2", 0)                               # mepc = address of the final ecall
    s.rec("CK-CFK-02", "REQ-XL-005", "a5", NB); s.rec("CK-CFK-03", "REQ-XL-005", "a4", NB)
    # ---- FENCE.I: a chain of NC code lines in random order, each {addi a0, a0, imm; j next}
    order = list(range(NC)); rng.shuffle(order)
    imm = {k: rng.randrange(1, 2000) for k in range(NC)}
    for k in range(NC):
        i = order.index(k)
        p.data += [".align 4", "chn%d:" % k, "addi a0, a0, %d" % imm[k], "j chn%d" % order[i + 1] if i + 1 < NC else "jalr zero, 0(ra)"]
    p.data += [".align 4", "dirt:"] + [".space 16"] * 8
    for r in range(ROUNDS):
        k, nd, nn = rng.choice(order[:6]), rng.randrange(8) if r >= 96 else 0, r % 8 if r >= 96 else 0     # rounds 0..95 sweep the delay before FENCE.I
        imm[k] = rng.randrange(1, 2000)
        s.a("li a0, 0", "la t1, chn%d" % k, "li t0, 0x%x" % p.encode("addi a0, a0, %d" % imm[k]), "la t2, dirt", "li t3, 0x%x" % (0x1000 + r), "sw t0, 0(t1)")
        s.a(*["sw t3, %d(t2)" % (16 * i) for i in range(nd)])
        if r < 96:                                                        # 0 to 2 full-length divides and one of 1 to 33 cycles
            s.a("li t5, -1", "li t4, 1", "li t6, 0x%x" % (1 << (r % 32)), *["divu t5, t5, t4"] * (r // 32), "divu t5, t5, t6")
        s.a("fence.i", *["addi a0, a0, 1"] * nn, "jal ra, chn%d" % order[0])
        s.rec("CK-CFK-04", "REQ-MEM-018", "a0", sum(imm.values()) + nn)
        if r % 8 == 7:
            s.a("la t1, chn%d" % k, "lw a1, 0(t1)"); s.rec("CK-CFK-05", "REQ-MEM-018", "a1", p.encode("addi a0, a0, %d" % imm[k]))
            if nd:
                s.a("la t2, dirt", "lw a1, %d(t2)" % (16 * (nd - 1))); s.rec("CK-CFK-05", "REQ-MEM-018", "a1", 0x1000 + r)
    s.finish(); p.end(1)
