"""
AI-GENERATED (Claude Opus 5.6, 2026-12-24) testcase source - candidate (R-117, R-231); engineer review pending (R-284).
Coverage-closure test: the need for it came from uncovered code; stimulus classes and every expected value come from the
RISC-V ISA specifications, the RV32 HDS and the independent models only (R-103). Not part of the approved vplan yet.

| Field | Content |
|---|---|
| Test ID and title | t_rv32d_swp_fp - Single-precision operations over operand classes and rounding modes |
| Priority and rationale | medium; closes reachable code-coverage gaps |
| Requirements and features | REQ-XL-004; TEST-104; function fp32 |
| DUT configuration and preconditions | CFG-RV32-2 (any timing profile) |
| Software flow | boot; hart 0 runs every F instruction and stores result and flags; hart 1 idles |
| Stimulus | every OP-FP single-precision operation and the four fused operations on zeros, subnormals, normals, infinities and NaNs with all five static rounding modes and the dynamic mode |
| Expected outcome | result and fflags equal the exact-rational model chk_fp_model |
| Defect/fault targeted | wrong rounding, special-case result, flag, conversion bound or operand negation |
| Checker/oracle | evaluate_run kinds slots/slots_mask; expected values computed by the generator from the ISA models |
| Reproducibility | deterministic; SEED and plusargs in tests/generated/t_rv32d_swp_fp/plusargs.txt |
| Waveform | N/A: outside the ten R-283 priority tests |

| Check ID | Requirement / clause | Expected observation |
|---|---|---|
| CK-SFP-01 | REQ-XL-004 | arithmetic and fused results |
| CK-SFP-02 | REQ-XL-004 | conversion results |
| CK-SFP-03 | REQ-XL-004 | compare, classify, sign-injection and min/max results |
| CK-SFP-04 | REQ-XL-004 | fflags of every operation |
| CK-SFP-05 | REQ-XL-004 | fcsr/frm/fflags fields read back |
"""
TEST = 't_rv32d_swp_fp'
SEED = 1
KIND = 'cpu'

from sweep_lib import Sweep


def build(p):
    import random
    import chk_fp_model as F
    rng = random.Random(p.seed)
    R = "REQ-XL-004"
    s = Sweep(p)
    Z, NZ, ONE, MONE, INF, NINF, QN, SN = 0, 0x80000000, 0x3F800000, 0xBF800000, 0x7F800000, 0xFF800000, 0x7FC00000, 0x7F800001
    SUB, MIN, MAX = 0x00000003, 0x00800000, 0x7F7FFFFF
    cls = [Z, NZ, ONE, MONE, INF, NINF, QN, SN, SUB, 0x807FFFFF, MIN, MAX, 0x40490FDB]
    RMS = ["rne", "rtz", "rdn", "rup", "rmm"]
    rnd = lambda: (rng.getrandbits(1) << 31) | (rng.randrange(100, 156) << 23) | rng.getrandbits(23)
    X = {"fcvt.w.s", "fcvt.wu.s", "fclass.s", "feq.s", "flt.s", "fle.s"}
    I2F = {"fcvt.s.w", "fcvt.s.wu"}
    NORM = {"fsgnj.s", "fsgnjn.s", "fsgnjx.s", "fmin.s", "fmax.s", "feq.s", "flt.s", "fle.s", "fclass.s"}
    k = [0]
    def one(cid, op, a, b=None, c=None, rm=None):
        """rm None: dynamic rounding through frm (every fifth vector) or the static mode in rotation."""
        k[0] += 1
        mode = rm or RMS[k[0] % 5]
        s.a("li t1, 0x%x" % a, ("mv a1, t1" if op in I2F else "fmv.w.x fa1, t1"))
        n = 1 + (b is not None) + (c is not None)
        for i, v in enumerate((b, c)):
            if v is not None:
                s.a("li t1, 0x%x" % v, "fmv.w.x fa%d, t1" % (2 + i))
        src = ["a1" if op in I2F else "fa1", "fa2", "fa3"][:n]
        dst = "a0" if op in X else "fa0"
        s.a("csrw fflags, zero")
        if op in NORM:
            s.a("%s %s, %s" % (op, dst, ", ".join(src)))
        elif k[0] % 4 == 0:
            s.a("csrwi frm, %d" % RMS.index(mode), "%s %s, %s" % (op, dst, ", ".join(src)))
        else:
            s.a("%s %s, %s, %s" % (op, dst, ", ".join(src), mode))
        if op not in X:
            s.a("fmv.x.w a0, fa0")
        s.a("csrr a3, fflags")
        res, fl = F.fp_op(op, a, b, c, mode)
        s.rec(cid, R, "a0", res)
        s.rec("CK-SFP-04", R, "a3", fl)
    for op in ("fadd.s", "fsub.s", "fmul.s"):
        for a in cls:
            for b in (Z, NZ, ONE, NINF, QN, SN, SUB, MAX):
                if rng.randrange(3) == 0 or a in (INF, NINF) or b == NINF:
                    one("CK-SFP-01", op, a, b)
        for rm in RMS:
            one("CK-SFP-01", op, 0x3DCCCCCD, 0xBE4CCCCD, None, rm); one("CK-SFP-01", op, ONE, ONE, None, rm); one("CK-SFP-01", op, MAX, MAX, None, rm)
        for _ in range(16):
            one("CK-SFP-01", op, rnd(), rnd())
    for a, b in ((ONE, 0x40400000), (MONE, 0x40400000), (MAX, SUB), (SUB, MAX), (INF, INF), (INF, ONE), (ONE, INF), (Z, NZ), (ONE, NZ), (SN, ONE), (rnd(), rnd()), (rnd(), rnd())):
        one("CK-SFP-01", "fdiv.s", a, b)
    for a in cls + [rnd() & 0x7FFFFFFF, rnd() & 0x7FFFFFFF]:
        one("CK-SFP-01", "fsqrt.s", a)
    for op in ("fmadd.s", "fmsub.s", "fnmsub.s", "fnmadd.s"):
        for a, b, c in ((INF, Z, ONE), (Z, NINF, QN), (INF, ONE, NINF), (INF, ONE, INF), (ONE, ONE, NINF), (ONE, ONE, INF), (QN, ONE, ONE), (ONE, SN, ONE), (ONE, ONE, MONE), (ONE, ONE, ONE),
                        (Z, ONE, NZ), (MAX, MAX, ONE), (MIN, MIN, SUB), (SUB, ONE, 0x00800000), (0x3F800001, 0x3F800001, 0xBF800002), (0x20000000, 0x20000000, ONE)):
            one("CK-SFP-01", op, a, b, c)
        for rm in RMS:
            one("CK-SFP-01", op, ONE, ONE, MONE, rm)
        for _ in range(10):
            one("CK-SFP-01", op, rnd(), rnd(), rnd())
    f = lambda x: __import__("struct").unpack("<I", __import__("struct").pack("<f", x))[0]
    fv = cls + [f(x) for x in (0.4, 0.5, 0.6, 1.5, 2.5, -0.4, -0.5, -0.6, -1.5, -2.5, 2147483648.0, -2147483648.0, 2147483520.0, 4294967040.0, 4294967296.0, -2147483904.0, 3e9, 16777217.0, 123456.7)]
    for op in ("fcvt.w.s", "fcvt.wu.s"):
        for a in fv:
            one("CK-SFP-02", op, a)
        for rm in RMS:
            for x in (2.5, -2.5, -0.75, 0.25):
                one("CK-SFP-02", op, f(x), None, None, rm)
    for op in ("fcvt.s.w", "fcvt.s.wu"):
        for a in (0, 1, 0xFFFFFFFF, 0x80000000, 0x7FFFFFFF, 0x01000001, 0x01000003, 0xFEFFFFFF, rng.getrandbits(32)):
            one("CK-SFP-02", op, a)
        for rm in RMS:
            one("CK-SFP-02", op, 0x02000003, None, None, rm); one("CK-SFP-02", op, 0x82000005, None, None, rm)
    for op in ("fmin.s", "fmax.s", "feq.s", "flt.s", "fle.s", "fsgnj.s", "fsgnjn.s", "fsgnjx.s"):
        for a, b in ((ONE, MONE), (MONE, ONE), (Z, NZ), (NZ, Z), (QN, ONE), (ONE, QN), (SN, ONE), (ONE, SN), (QN, QN), (INF, NINF), (SUB, MIN), (ONE, ONE), (0xC0000000, MONE), (rnd(), rnd())):
            one("CK-SFP-03", op, a, b)
    for a in cls + [0xFFC00001, 0xFF800001, 0x80800000]:
        one("CK-SFP-03", "fclass.s", a)
    # result move into both kinds of registers and FP loads/stores
    p.line("fmem", [0x40490FDB, SN, 0, 0])
    s.a("la s1, fmem", "flw fs0, 0(s1)", "flw fs1, 4(s1)", "fsw fs1, 8(s1)", "fsw fs0, 12(s1)", "lw a0, 8(s1)", "lw a1, 12(s1)")
    s.rec("CK-SFP-03", R, "a0", SN); s.rec("CK-SFP-03", R, "a1", 0x40490FDB)
    # back-to-back operations of different latency (FPU busy, hold and write-back arbitration)
    s.a("li t1, 0x40400000", "fmv.w.x fa1, t1", "li t1, 0x3f800000", "fmv.w.x fa2, t1", "li a4, 9", "li a5, 7")
    s.a("fdiv.s ft0, fa2, fa1, rne", "fadd.s ft1, fa1, fa2, rne", "fcvt.w.s a0, fa1, rne", "div a1, a4, a5", "fmul.s ft2, fa1, fa1, rne", "fsqrt.s ft3, fa2, rne",
        "fsqrt.s ft4, fa2, rne", "fdiv.s ft5, fa1, fa1, rne", "feq.s a2, fa1, fa1", "fmadd.s ft6, fa1, fa1, fa2, rne", "rem a3, a4, a5", "fsgnjn.s ft7, fa1, fa1")
    for i, v in enumerate((0x3EAAAAAB, 0x40800000, 0x41100000, ONE, ONE, ONE, 0x41200000, 0xC0400000)):
        s.a("fmv.x.w a6, ft%d" % i)
        s.rec("CK-SFP-01", R, "a6", v)
    for r, v in (("a0", 3), ("a1", 1), ("a2", 1), ("a3", 2)):
        s.rec("CK-SFP-01", R, r, v)
    # CSR fields
    for v in (0x1F, 0xE0, 0x55):
        s.a("li a1, 0x%x" % v, "csrw fcsr, a1", "csrr a0, fcsr", "csrr a2, frm", "csrr a3, fflags")
        s.rec("CK-SFP-05", R, "a0", v); s.rec("CK-SFP-05", R, "a2", v >> 5); s.rec("CK-SFP-05", R, "a3", v & 0x1F)
    s.a("csrw fcsr, zero", "csrrsi a0, frm, 3", "csrrci a1, frm, 1", "csrrwi a2, fflags, 9", "csrr a3, fcsr")
    for r, v in (("a0", 0), ("a1", 3), ("a2", 0), ("a3", 0x49)):
        s.rec("CK-SFP-05", R, r, v)
    s.a("csrw fcsr, zero")
    s.finish(); p.end(1)
