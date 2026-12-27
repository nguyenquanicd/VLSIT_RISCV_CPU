"""
AI-GENERATED (Claude Opus 5.6, 2026-12-26) testcase source - candidate (R-117, R-231); engineer review pending (R-284).
Coverage-closure test: the need for it came from uncovered code; stimulus classes and every expected value come from the
RISC-V ISA specifications, the RV32 HDS and the independent models only (R-103). Not part of the approved vplan yet.

| Field | Content |
|---|---|
| Test ID and title | t_rv32d_cvc_fp_pipeline - Dense floating-point sequences with result collisions between the operation groups |
| Priority and rationale | medium; closes reachable code-coverage gaps |
| Requirements and features | REQ-XL-004; TEST-104; function fp32 |
| DUT configuration and preconditions | CFG-RV32-2 (any timing profile) |
| Software flow | boot; hart 0 runs sequences of 20 F instructions without any other instruction between them, each sequence twice, then stores all results and the accumulated flags; hart 1 idles |
| Stimulus | random mixes of add, multiply, fused, divide, square root, convert, compare, classify and sign injection with independent and dependent operands; a divide or square root followed by every distance of short operations; custom CSR 0x800 access |
| Expected outcome | every result equals the exact-rational model and fflags equal the OR of the flags of the sequence |
| Defect/fault targeted | result lost, swapped or duplicated when two units finish together; flag accrual lost in a stall |
| Checker/oracle | evaluate_run kinds slots/slots_mask; expected values computed by the generator from the ISA models |
| Reproducibility | deterministic; SEED and plusargs in tests/generated/t_rv32d_cvc_fp_pipeline/plusargs.txt |
| Waveform | N/A: outside the ten R-283 priority tests |

| Check ID | Requirement / clause | Expected observation |
|---|---|---|
| CK-CFP-01 | REQ-XL-004 | results in f registers of the random sequences |
| CK-CFP-02 | REQ-XL-004 | results in x registers of the random sequences |
| CK-CFP-03 | REQ-XL-004 | accumulated fflags of every sequence |
| CK-CFP-04 | REQ-XL-004 | divide and square root followed by short operations at every distance |
| CK-CFP-05 | REQ-XL-004 | results and fcsr are unchanged by an access to the custom CSR 0x800 |
"""
TEST = 't_rv32d_cvc_fp_pipeline'
SEED = 1
KIND = 'cpu'

from sweep_lib import Sweep

RMS = ["rne", "rtz", "rdn", "rup", "rmm"]
TWO, ONE_, FMA = ["fadd.s", "fsub.s", "fmul.s"], ["fsqrt.s"], ["fmadd.s", "fmsub.s", "fnmsub.s", "fnmadd.s"]
NC2, F2X, CMP, I2F = ["fsgnj.s", "fsgnjn.s", "fsgnjx.s", "fmin.s", "fmax.s"], ["fcvt.w.s", "fcvt.wu.s"], ["feq.s", "flt.s", "fle.s"], ["fcvt.s.w", "fcvt.s.wu"]


def build(p):
    import random
    import chk_fp_model as F
    rng = random.Random(p.seed)
    R = "REQ-XL-004"
    s = Sweep(p)
    FS = ["fa%d" % i for i in range(8)]                                    # sources
    FD = ["ft%d" % i for i in range(12)] + ["fs%d" % i for i in range(12)]   # destinations of f results
    XD = ["a0", "a1", "a2", "a3", "a4", "a5", "a6", "a7"]                    # destinations of x results
    XS = ["t1", "t2", "t3"]                                                  # integer sources
    def fval():
        r = rng.randrange(12)
        if r == 0:
            return rng.choice([0, 0x80000000, 0x7F800000, 0xFF800000, 0x7FC00000, 0x7F800001, 0x00000003, 0x7F7FFFFF])
        return (rng.getrandbits(1) << 31) | (rng.randrange(118, 138) << 23) | rng.getrandbits(23)
    def sequence(cf, cx, kinds, pre=(), spec=None):
        """kinds: list of operation names executed back to back; every destination is written once."""
        val = {}
        for r in FS:
            val[r] = spec if spec is not None and r == "fa7" else fval(); s.a("li t0, 0x%x" % val[r], "fmv.w.x %s, t0" % r)
        for r in XS:
            val[r] = rng.getrandbits(32); s.a("li %s, 0x%x" % (r, val[r]))
        s.a(*pre)
        w = p.label("seq")                                                  # two passes: the second one has a warm instruction cache
        s.a("li s4, 2", "j %s" % w, ".align 4", "%s:" % w, "csrw fflags, zero")
        fd, xd, flags, res = list(FD), list(XD), 0, []
        for op in kinds:
            isx = op in F2X or op in CMP or op == "fclass.s"
            if (isx and not xd) or (not isx and not fd):
                continue
            d = xd.pop(0) if isx else fd.pop(0)
            done = [r for r, _ in res if r.startswith("f")]
            pick = lambda: rng.choice(done) if done and rng.randrange(5) == 0 else rng.choice(FS)      # one source in five depends on an earlier result
            n = 3 if op in FMA else 1 if op in F2X + ONE_ + I2F + ["fclass.s"] else 2
            src = [rng.choice(XS)] if op in I2F else [pick() for _ in range(n)]
            if spec is not None and op not in I2F:                       # no dependency; only the divide and the root use the special operand
                src = [rng.choice(FS[:7]) for _ in range(n)]
                if op in ("fdiv.s", "fsqrt.s"):
                    src[-1] = "fa7"
            rm = rng.choice(RMS)
            txt = "%s %s, %s" % (op, d, ", ".join(src))
            if op not in NC2 + CMP + ["fclass.s"]:
                txt += ", " + rm
            s.a(txt)
            v, fl = F.fp_op(op, *([val[r] for r in src] + [None] * (3 - n)), rm)
            val[d] = v; flags |= fl; res.append((d, v))
        s.a("csrr s2, fflags", "addi s4, s4, -1", "bnez s4, %s" % w)
        for d, v in res:
            if d.startswith("f"):
                s.a("fmv.x.w s3, %s" % d); s.rec(cf, R, "s3", v)
            else:
                s.rec(cx, R, d, v)
        s.rec("CK-CFP-03", R, "s2", flags)
    fast = TWO + FMA + NC2 + F2X + CMP + I2F + ["fclass.s"]
    for i in range(30):
        w = [rng.choice([TWO, FMA, NC2, F2X, CMP, I2F]) for _ in range(20)]
        sequence("CK-CFP-01", "CK-CFP-02", [rng.choice(["fdiv.s", "fsqrt.s"]) if rng.randrange(8) == 0 else rng.choice(g) for g in w])
    # latency patterns: long pipelines followed by the one-stage group, two divides back to back among short operations
    for a, b in (("fmadd.s", "fsgnj.s"), ("fcvt.w.s", "fmin.s"), ("fcvt.s.w", "fmadd.s"), ("fadd.s", "fle.s"), ("fcvt.s.wu", "fsgnjx.s")):
        sequence("CK-CFP-01", "CK-CFP-02", [a, b] * 8); sequence("CK-CFP-01", "CK-CFP-02", [a, a, b, b] * 4); sequence("CK-CFP-01", "CK-CFP-02", [a, a, a, b, b] * 3)
    for d in ("fdiv.s", "fsqrt.s"):
        for n in range(0, 22):
            g = [rng.choice([TWO, FMA, NC2, I2F]) for _ in range(n)]
            sequence("CK-CFP-04", "CK-CFP-04", [d] + [rng.choice(x) for x in g] + [rng.choice(["fdiv.s", "fsqrt.s"])])
    # divides with a zero, infinite or NaN operand may end early, inside a dense stream of independent operations
    for sp in (0, 0x7F800000, 0x7FC00000):
        for grp in (FMA, I2F, TWO):
            for d in ("fdiv.s", "fsqrt.s"):
                for n in range(0, 3):
                    sequence("CK-CFP-04", "CK-CFP-04", [rng.choice(grp) for _ in range(n)] + [d] + [rng.choice(grp) for _ in range(6)] + [d] + [rng.choice(grp) for _ in range(6)], spec=sp)
    # custom CSR of the implementation (0x800 is in the custom read/write range): it may exist or trap; F results stay IEEE 754 results
    for v in (0, 0x7F, 0x2A):
        s.a("li a1, 0xE1", "csrw fcsr, a1", "li a1, 0x%x" % v)
        s.trap("CK-CFP-05", R, [2, 0], ["csrrw a0, 0x800, a1"]); s.trap("CK-CFP-05", R, [2, 0], ["csrrs a0, 0x800, zero"])
        s.a("csrr a2, fcsr"); s.rec("CK-CFP-05", R, "a2", 0xE1); s.a("csrw fcsr, zero")
        sequence("CK-CFP-05", "CK-CFP-05", ["fdiv.s", "fsqrt.s", "fadd.s", "fmul.s"])
    s.a("li a1, 0", "la s6, ftr_nx", "csrrw zero, 0x800, a1", ".align 2", "ftr_nx:", "csrw fcsr, zero")
    s.finish(); p.end(1)
