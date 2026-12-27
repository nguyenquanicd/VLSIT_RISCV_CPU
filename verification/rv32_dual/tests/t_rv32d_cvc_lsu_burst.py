"""
AI-GENERATED (Claude Opus 5.6, 2026-12-26) testcase source - candidate (R-117, R-231); engineer review pending (R-284).
Coverage-closure test: the need for it came from uncovered code; stimulus classes and every expected value come from the
RISC-V ISA specifications, the RV32 HDS and the independent models only (R-103). Not part of the approved vplan yet.

| Field | Content |
|---|---|
| Test ID and title | t_rv32d_cvc_lsu_burst - Back-to-back translated loads and stores, full store queue and late load errors |
| Priority and rationale | medium; closes reachable code-coverage gaps |
| Requirements and features | REQ-XL-005, REQ-XL-012, REQ-ERR-001 |
| DUT configuration and preconditions | CFG-RV32-2 (any timing profile) |
| Software flow | boot; hart 0 builds an Sv32 table; every burst runs twice, the second time with warm instruction cache and flushed TLB; then loads with an injected memory error run before hit loads at swept distances; hart 1 idles |
| Stimulus | 56 bursts of eight byte, half and word accesses to 24 pages that share page offsets, half of them behind a slow divide; 32 loads of lines with SLVERR read data |
| Expected outcome | every load returns the newest older store or the initial value; an erroneous load traps with cause 5, its own address and pc, and the younger loads return their data |
| Defect/fault targeted | stale data by a missed offset match, access lost or repeated after a TLB miss or a full queue, error assigned to another load |
| Checker/oracle | evaluate_run kinds slots/slots_mask; expected values computed by the generator from the ISA models |
| Reproducibility | deterministic; SEED and plusargs in tests/generated/t_rv32d_cvc_lsu_burst/plusargs.txt |
| Waveform | N/A: outside the ten R-283 priority tests |

| Check ID | Requirement / clause | Expected observation |
|---|---|---|
| CK-CLB-01 | REQ-XL-005 | load-only bursts with TLB hits and misses |
| CK-CLB-02 | REQ-XL-012 | store-only bursts, read back |
| CK-CLB-03 | REQ-XL-012 | mixed bursts with equal page offsets |
| CK-CLB-04 | REQ-XL-012 | final memory image through untranslated loads |
| CK-CLB-05 | REQ-ERR-001 | erroneous load: cause 5, mtval, mepc, one trap; destination register unchanged |
| CK-CLB-06 | REQ-ERR-001 | younger loads return their own data |
"""
TEST = 't_rv32d_cvc_lsu_burst'
SEED = 1
KIND = 'cpu'

from sweep_lib import Sweep, ACC_L
from rv32d_lib import L

V, Rd, W, Xe, G, A, D = 1, 2, 4, 8, 32, 64, 128
NPG, VA, OFF, NERR = 24, 0x00400000, 0x100, 32


def build(p):
    import random
    rng = random.Random(p.seed)
    s = Sweep(p, buf=0x80100000)
    s.pmp_open()
    mem = {}                                                              # byte model: (page, offset) -> value
    p.data += [".align 12", "pt_root:", ".space 4096", "pt_l0:", ".space 4096", "dpg:"]
    for k in range(NPG):
        ws = [rng.getrandbits(32) for _ in range(4)]
        for i, w in enumerate(ws):
            for b in range(4):
                mem[(k, OFF + 4 * i + b)] = (w >> (8 * b)) & 0xFF
        p.data += [".space %d" % OFF, ".word " + ", ".join("0x%x" % w for w in ws), ".space %d" % (4096 - OFF - 16)]
    p.data += [".align 6", "errl:"] + [".space 64"] * NERR
    p.line("goodl", [0x0BADF00D, 0, 0, 0]); p.line("hotl", [0x11111111, 0x22222222, 0x33333333, 0x44444444])
    # ---- tables: root[0x200] = program superpage, root[1] -> pt_l0
    s.a("la t1, pt_root", "li t0, 0x%x" % (((0x80000000 >> 12) << 10) | V | Rd | W | Xe | G | A | D), "li t2, 0x800", "add t2, t2, t1", "sw t0, 0(t2)",
        "la t0, pt_l0", "srli t0, t0, 2", "ori t0, t0, 1", "sw t0, 4(t1)")
    s.a("la t1, pt_l0", "la t0, dpg", "srli t0, t0, 2", "ori t0, t0, 0x%x" % (V | Rd | W | A | D), "li t2, %d" % NPG, "ptl:", "sw t0, 0(t1)", "addi t1, t1, 4", "addi t0, t0, 0x400", "addi t2, t2, -1", "bnez t2, ptl")
    s.a("fence rw, rw", "la t0, pt_root", "srli t0, t0, 12", "li t1, 0x80000000", "or t0, t0, t1", "csrw satp, t0", "sfence.vma")

    def rd(k, o, n, sx):
        v = sum(mem[(k, o + b)] << (8 * b) for b in range(n))
        return (v | (0xFFFFFFFF << (8 * n)) if sx and v >> (8 * n - 1) else v) & 0xFFFFFFFF
    LD = [("lw", 4, 0), ("lh", 2, 1), ("lhu", 2, 0), ("lb", 1, 1), ("lbu", 1, 0)]
    ST = [("sw", 4), ("sh", 2), ("sb", 1)]
    def burst(cid, kind, slow, warm):
        ops, sd = [], [rng.getrandbits(32) for _ in range(3)]
        for i in range(8):
            isl = kind == "l" or (kind == "m" and rng.randrange(2))
            k = rng.randrange(NPG) if rng.randrange(4) else rng.choice(warm)
            m = rng.choice(LD if isl else ST)
            ops.append((isl, k, OFF + rng.randrange(16 // m[1]) * m[1], m, rng.randrange(3)))
        lp = p.label("bst")
        s.a(*["li t%d, 0x%x" % (1 + i, v) for i, v in enumerate(sd)])
        s.a("li s2, 2", "li t5, -1", "li t4, 3", "j %s" % lp, ".align 4", "%s:" % lp)
        for i, o in enumerate(ops):
            s.a("li a%d, 0x%x" % (i, VA + 4096 * o[1] + o[2]))
        s.a("li t0, 0x1800", "csrc mstatus, t0", "sfence.vma", "li t0, 0x20800", "csrs mstatus, t0")          # MPRV with MPP = S
        for k in warm:
            s.a("li t0, 0x%x" % (VA + 4096 * k + OFF), "lw t0, 0(t0)")
        if slow:
            s.a("divu t6, t5, t4")
        got = {}
        for i, o in enumerate(ops):
            s.a("%s %s, 0(a%d)" % (o[3][0], "a%d" % i if o[0] else "t%d" % (1 + o[4]), i))
        for _ in range(2):                                              # the model executes the burst twice as the program does
            for i, (isl, k, off, m, di) in enumerate(ops):
                if isl:
                    got[i] = rd(k, off, m[1], m[2])
                else:
                    for b in range(m[1]):
                        mem[(k, off + b)] = (sd[di] >> (8 * b)) & 0xFF
        s.a("li t0, 0x20000", "csrc mstatus, t0", "addi s2, s2, -1", "bnez s2, %s" % lp)
        for i, v in got.items():
            s.rec(cid, "REQ-XL-005" if kind == "l" else "REQ-XL-012", "a%d" % i, v)
        for i, (isl, k, off, m, di) in enumerate(ops):
            if kind == "s":
                s.a("la t0, dpg", "li t6, %d" % (4096 * k + (off & ~3)), "add t0, t0, t6", "lw t0, 0(t0)"); s.rec(cid, "REQ-XL-012", "t0", rd(k, off & ~3, 4, 0))
    for i in range(56):
        kind = "lsm"[i % 3] if i < 48 else "s"
        burst({"l": "CK-CLB-01", "s": "CK-CLB-02", "m": "CK-CLB-03"}[kind], kind, i % 2 == 1, rng.sample(range(NPG), rng.randrange(0, 4)) or [0])
    for k in range(NPG):
        for i in range(4):
            s.a("la t0, dpg", "li t6, %d" % (4096 * k + OFF + 4 * i), "add t0, t0, t6", "lw t0, 0(t0)"); s.rec("CK-CLB-04", "REQ-XL-012", "t0", rd(k, OFF + 4 * i, 4, 0))
    s.a("csrw satp, zero", "sfence.vma")
    # ---- memory read errors: the young hit loads run while the answer of the erroneous line is on its way
    p.mem_rules.append("ERR R {errl} {errl+%d} 1 1000 2" % (64 * NERR - 1))
    s.a("la t0, hotl", "lw t0, 0(t0)", "la t0, goodl", "lw t0, 0(t0)")
    for j in range(NERR):
        n, d = (j // 8) % 2, 1 << (4 * (j % 8) + 2 * (j // 16))            # n full-length divides, then one of variable length
        q = 0xFFFFFFFF // d
        site, nx, lp = p.label("esite"), p.label("enext"), p.label("eloop")
        a = s.item()
        s.a("la s6, %s" % nx, "li s5, 0", "la a0, goodl", "la a2, errl", "li t0, %d" % (64 * j), "add a2, a2, t0",
            "la s3, hotl", "li t2, 0x%x" % q, "sub s3, s3, t2", "li t5, -1", "li t4, 1", "li t3, 0x%x" % d, "li s2, 2", "j %s" % lp, ".align 4", "%s:" % lp)
        s.a(".align 2", "%s:" % site, "lw a1, 0(a0)", "%s:" % nx, *["divu t5, t5, t4"] * n, "divu t1, t5, t3", "add t1, t1, s3", "lw a3, 0(t1)", "lw a4, 4(t1)", "lw a5, 8(t1)", "lw a6, 12(t1)",
            "mv a0, a2", "addi s2, s2, -1", "bnez s2, %s" % lp)
        s.expect("CK-CLB-05", "REQ-ERR-001", a, ACC_L); s.expect("CK-CLB-05", "REQ-ERR-001", a + 4, L("errl", 64 * j)); s.expect("CK-CLB-05", "REQ-ERR-001", a + 8, L(site)); s.expect("CK-CLB-05", "REQ-ERR-001", a + 12, 1)
        s.rec("CK-CLB-05", "REQ-ERR-001", "a1", 0x0BADF00D)
        for r, v in (("a3", 0x11111111), ("a4", 0x22222222), ("a5", 0x33333333), ("a6", 0x44444444)):
            s.rec("CK-CLB-06", "REQ-ERR-001", r, v)
    s.finish(); p.end(1)
