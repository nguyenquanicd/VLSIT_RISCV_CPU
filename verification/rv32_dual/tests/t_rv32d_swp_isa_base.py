"""
AI-GENERATED (Claude Opus 5.6, 2026-12-24) testcase source - candidate (R-117, R-231); engineer review pending (R-284).
Coverage-closure test: the need for it came from uncovered code; stimulus classes and every expected value come from the
RISC-V ISA specifications, the RV32 HDS and the independent models only (R-103). Not part of the approved vplan yet.

| Field | Content |
|---|---|
| Test ID and title | t_rv32d_swp_isa_base - RV32IM, sub-word memory access, control flow and compressed forms by known answers |
| Priority and rationale | medium; closes reachable code-coverage gaps |
| Requirements and features | REQ-XL-003; function rv32_isa_mode |
| DUT configuration and preconditions | CFG-RV32-2 (any timing profile) |
| Software flow | boot; hart 0 runs each instruction on edge and seeded operands and stores rd; hart 1 idles |
| Stimulus | every RV32IM register/immediate operation on 12 operand pairs; every load/store width at every byte offset; misaligned accesses; every branch taken and not taken; every compressed form |
| Expected outcome | every result equals the ISA model; every misaligned access raises the address-misaligned exception (CVA6 has no misaligned support) with tval = address |
| Defect/fault targeted | wrong decode, sign extension, shift, division corner case, byte lane or branch condition |
| Checker/oracle | evaluate_run kinds slots/slots_mask; expected values computed by the generator from the ISA models |
| Reproducibility | deterministic; SEED and plusargs in tests/generated/t_rv32d_swp_isa_base/plusargs.txt |
| Waveform | N/A: outside the ten R-283 priority tests |

| Check ID | Requirement / clause | Expected observation |
|---|---|---|
| CK-SIB-01 | REQ-XL-003 | RV32I/M register operations equal chk_isa_kat |
| CK-SIB-02 | REQ-XL-003 | immediate operations equal chk_isa_kat |
| CK-SIB-03 | REQ-XL-003 | loads of every width, sign and offset return the bytes of the line |
| CK-SIB-04 | REQ-XL-003 | stores of every width change only their bytes |
| CK-SIB-05 | REQ-XL-003 | misaligned load cause 4, store/AMO cause 6, LR cause 4 or 6 (HDS 14.6 F4: not corrected in rv32_profile), tval = address |
| CK-SIB-06 | REQ-XL-003 | branches and jumps follow the ISA condition and link value |
| CK-SIB-07 | REQ-XL-003 | compressed forms equal their base instruction |
"""
TEST = 't_rv32d_swp_isa_base'
SEED = 1
KIND = 'cpu'

from sweep_lib import Sweep, MIS_L, MIS_S


def build(p):
    import random
    import chk_isa_kat as K
    rng = random.Random(p.seed)
    R = "REQ-XL-003"
    s = Sweep(p)
    M = 0xFFFFFFFF
    pairs = [(0x80000000, M), (7, 0), (0x80000000, 1), (0xFFFFFFF9, 2), (7, 0xFFFFFFFE), (M, M), (0x80000000, 0x80000000), (3, 0x7FFFFFFF)]
    pairs += [(rng.getrandbits(32), rng.getrandbits(32) >> rng.randrange(0, 28)) for _ in range(4)]
    ops = ["add", "sub", "sll", "slt", "sltu", "xor", "srl", "sra", "or", "and", "mul", "mulh", "mulhsu", "mulhu", "div", "divu", "rem", "remu"]
    for op in ops:
        for a, b in pairs:
            s.a("li a1, 0x%x" % a, "li a2, 0x%x" % b, "%s a0, a1, a2" % op)
            s.rec("CK-SIB-01", R, "a0", K.isa_op(op, a, b))
    imm = {"addi": "add", "slti": "slt", "sltiu": "sltu", "xori": "xor", "ori": "or", "andi": "and"}
    for op, ref in imm.items():
        for a in (0, M, 0x80000000, rng.getrandbits(32)):
            for i in (-1, 5, 2047, -2048):
                s.a("li a1, 0x%x" % a, "%s a0, a1, %d" % (op, i))
                s.rec("CK-SIB-02", R, "a0", K.isa_op(ref, a, i & M))
    for op, ref in (("slli", "sll"), ("srli", "srl"), ("srai", "sra"), ("rori", "ror")):
        for sh in (0, 1, 17, 31):
            a = rng.getrandbits(32) | 0x80000000
            s.a("li a1, 0x%x" % a, "%s a0, a1, %d" % (op, sh))
            s.rec("CK-SIB-02", R, "a0", K.isa_op(ref, a, sh))
    # ctz/clz/cpop of non-zero operands: priority-encoder corners
    for op in ("ctz", "clz", "cpop"):
        for a in (1, 0x80000000, 0x00010000, 0):
            s.a("li a1, 0x%x" % a, "%s a0, a1" % op)
            s.rec("CK-SIB-02", R, "a0", K.isa_op(op, a))
    # loads and stores of every width at every offset
    by = [0x81, 0x7F, 0xFE, 0x03, 0x10, 0x92, 0xA5, 0x5C]
    p.line("ldat", [sum(by[4 * w + i] << (8 * i) for i in range(4)) for w in range(2)] + [0, 0])
    p.line("sdat", [0x11111111, 0x22222222, 0x33333333, 0x44444444])
    s.a("la s1, ldat", "la s2, sdat")
    for off in range(8):
        for op, n, sg in (("lb", 1, 1), ("lbu", 1, 0), ("lh", 2, 1), ("lhu", 2, 0), ("lw", 4, 0)):
            if off % n == 0:
                v = sum(by[off + i] << (8 * i) for i in range(n))
                if sg and v >> (8 * n - 1):
                    v |= M << (8 * n)
                s.a("%s a0, %d(s1)" % (op, off))
                s.rec("CK-SIB-03", R, "a0", v & M)
            else:
                s.trap("CK-SIB-05", R, MIS_L, ["%s a0, %d(s1)" % (op, off)], tval={"label": "ldat", "off": off})
    mem = [0x11] * 4 + [0x22] * 4 + [0x33] * 4 + [0x44] * 4
    for off in range(12):
        for op, n in (("sb", 1), ("sh", 2), ("sw", 4)):
            v = rng.getrandbits(32)
            s.a("li a1, 0x%x" % v)
            if off % n == 0:
                for i in range(n):
                    mem[off + i] = (v >> (8 * i)) & 0xFF
                s.a("%s a1, %d(s2)" % (op, off), "lw a0, %d(s2)" % (off & ~3))
                s.rec("CK-SIB-04", R, "a0", sum(mem[(off & ~3) + i] << (8 * i) for i in range(4)))
            else:
                s.trap("CK-SIB-05", R, MIS_S, ["%s a1, %d(s2)" % (op, off)], tval={"label": "sdat", "off": off})
    s.a("addi a3, s2, 2")
    # HDS 14.6 F4 and the change table of the HDS: the load cause is fixed in the pipeline copies only; rtl/rv32_profile keeps the store cause
    s.trap("CK-SIB-05", R, [MIS_L, MIS_S], ["lr.w a0, (a3)"], tval={"label": "sdat", "off": 2})
    for op in ("amoadd.w", "amoswap.w", "sc.w"):
        s.trap("CK-SIB-05", R, MIS_S, ["%s a0, a1, (a3)" % op], tval={"label": "sdat", "off": 2})
    for k in range(4):
        s.a("lw a0, %d(s2)" % (4 * k))
        s.rec("CK-SIB-04", R, "a0", sum(mem[4 * k + i] << (8 * i) for i in range(4)))
    # branches: a0 = 1 when taken
    cond = {"beq": lambda a, b: a == b, "bne": lambda a, b: a != b, "blt": lambda a, b: K.s32(a) < K.s32(b), "bge": lambda a, b: K.s32(a) >= K.s32(b),
            "bltu": lambda a, b: a < b, "bgeu": lambda a, b: a >= b}
    for op, f in cond.items():
        for a, b in ((1, 1), (M, 1), (1, M), (0x80000000, 0x7FFFFFFF)):
            t = p.label("bt")
            s.a("li a1, 0x%x" % a, "li a2, 0x%x" % b, "li a0, 1", "%s a1, a2, %s" % (op, t), "li a0, 0", "%s:" % t)
            s.rec("CK-SIB-06", R, "a0", int(f(a, b)))
    # calls through ra and t0 (both link registers), returns, indirect jumps, loops and nested calls for the RAS
    for depth in (1, 2, 3, 4):
        end = p.label("cend")
        fs = [p.label("fn") for _ in range(depth)]
        s.a("li a0, 0", "jal ra, %s" % fs[0], "j %s" % end)
        for i, fn in enumerate(fs):
            s.a("%s:" % fn, "addi a0, a0, %d" % (1 << i), "addi sp, sp, -16", "sw ra, 0(sp)")
            if i + 1 < depth:
                s.a("la t0, %s" % fs[i + 1], "jalr t0")
            s.a("lw ra, 0(sp)", "addi sp, sp, 16", "ret")
        s.a("%s:" % end)
        s.rec("CK-SIB-06", R, "a0", (1 << depth) - 1)
    l1, l2 = p.label("jl"), p.label("jl")
    s.a("la a1, %s" % l1, "jalr a0, 0(a1)", "%s:" % l1, "la a2, %s" % l1, "sub a0, a0, a2")
    s.rec("CK-SIB-06", R, "a0", 0)
    s.a("li a0, 0", "li a1, 40", "%s:" % l2, "andi a2, a1, 3", "bnez a2, 8", "addi a0, a0, 1", "addi a1, a1, -1", "bnez a1, %s" % l2)
    s.rec("CK-SIB-06", R, "a0", 10)
    a, b = 0x8F0F1234, 0x0000FF31
    s.a("auipc a0, 1", "auipc a1, 1", "sub a0, a1, a0")
    s.rec("CK-SIB-06", R, "a0", 4)
    # compressed forms
    def c2(op, ref):
        s.a("li a0, 0x%x" % a, "li a1, 0x%x" % b, "%s a0, a1" % op)
        s.rec("CK-SIB-07", R, "a0", K.isa_op(ref, a, b) if ref else b)
    for op, ref in (("c.sub", "sub"), ("c.xor", "xor"), ("c.or", "or"), ("c.and", "and"), ("c.add", "add"), ("c.mv", None), ("c.mul", "mul")):
        c2(op, ref)
    for op, ref, i in (("c.addi", "add", -7), ("c.andi", "and", -3), ("c.srli", "srl", 9), ("c.srai", "sra", 9), ("c.slli", "sll", 9)):
        s.a("li a0, 0x%x" % a, "%s a0, %d" % (op, i))
        s.rec("CK-SIB-07", R, "a0", K.isa_op(ref, a, i & M))
    s.a("c.li a0, -5"); s.rec("CK-SIB-07", R, "a0", -5 & M)
    s.a("c.lui a0, -4"); s.rec("CK-SIB-07", R, "a0", 0xFFFFC000)
    s.a("mv a4, sp", "c.addi16sp sp, -64", "c.addi4spn a0, sp, 32", "sub a0, a0, a4", "c.addi16sp sp, 64")
    s.rec("CK-SIB-07", R, "a0", -32 & M)
    s.a("addi sp, sp, -32", "li a0, 0x%x" % a, "c.swsp a0, 12(sp)", "c.lwsp a1, 12(sp)", "fmv.w.x fa0, a0", "c.fswsp fa0, 16(sp)", "c.flwsp fa1, 16(sp)",
        "fmv.x.w a2, fa1", "addi sp, sp, 32")
    s.rec("CK-SIB-07", R, "a1", a); s.rec("CK-SIB-07", R, "a2", a)
    s.a("la a3, sdat", "li a0, 0x%x" % a, "c.sw a0, 4(a3)", "c.lw a1, 4(a3)", "c.sb a0, 1(a3)", "c.lbu a2, 1(a3)", "c.sh a0, 2(a3)", "c.lhu a4, 2(a3)", "c.lh a5, 2(a3)")
    s.rec("CK-SIB-07", R, "a1", a); s.rec("CK-SIB-07", R, "a2", a & 0xFF); s.rec("CK-SIB-07", R, "a4", a & 0xFFFF); s.rec("CK-SIB-07", R, "a5", a & 0xFFFF)
    for op, v, tk in (("c.beqz", 0, 1), ("c.beqz", 1, 0), ("c.bnez", 0, 0), ("c.bnez", 1, 1)):
        t = p.label("cb")
        s.a("li a1, %d" % v, "li a0, 1", "%s a1, %s" % (op, t), "li a0, 0", "%s:" % t)
        s.rec("CK-SIB-07", R, "a0", tk)
    f1, f2, f3 = p.label("cj"), p.label("cj"), p.label("cj")
    s.a("li a0, 0", "c.jal %s" % f1, "addi a0, a0, 1", "la a1, %s" % f1, "c.jalr a1", "c.j %s" % f2, "%s:" % f1, "addi a0, a0, 16", "c.jr ra", "%s:" % f2)
    s.rec("CK-SIB-07", R, "a0", 33)
    s.a("fence", "fence rw, w", "fence.i", "nop", "c.nop", "li a0, 1")
    s.rec("CK-SIB-06", R, "a0", 1)
    s.finish(); p.end(1)
