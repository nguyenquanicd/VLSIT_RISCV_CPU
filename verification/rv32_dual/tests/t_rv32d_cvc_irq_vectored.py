"""
AI-GENERATED (Claude Opus 5.6, 2026-12-26) testcase source - candidate (R-117, R-231); engineer review pending (R-284).
Coverage-closure test: the need for it came from uncovered code; stimulus classes and every expected value come from the
RISC-V ISA specifications, the RV32 HDS and the independent models only (R-103). Not part of the approved vplan yet.

| Field | Content |
|---|---|
| Test ID and title | t_rv32d_cvc_irq_vectored - Vectored interrupt entry in M and S mode, priority of simultaneous interrupts |
| Priority and rationale | medium; closes reachable code-coverage gaps |
| Requirements and features | REQ-IRQ-001, REQ-IRQ-003, REQ-XL-005; Privileged ISA 3.1.7, 3.1.9, 4.1.2, 4.1.3 |
| DUT configuration and preconditions | CFG-RV32-2 (any timing profile) |
| Software flow | boot; hart 0 installs vectored mtvec and stvec tables, raises its own interrupt lines one by one and together; hart 1 idles |
| Stimulus | six interrupt sources taken in M mode, three delegated sources taken in S mode, one synchronous exception per mode, all sources pending at once |
| Expected outcome | interrupts enter at BASE + 4 * cause, exceptions at BASE; simultaneous interrupts are taken in the order MEI MSI MTI SEI SSI STI |
| Defect/fault targeted | vector offset ignored or applied to exceptions, wrong delegation table, wrong priority |
| Checker/oracle | evaluate_run kinds slots/slots_mask; expected values computed by the generator from the ISA models |
| Reproducibility | deterministic; SEED and plusargs in tests/generated/t_rv32d_cvc_irq_vectored/plusargs.txt |
| Waveform | N/A: outside the ten R-283 priority tests |

| Check ID | Requirement / clause | Expected observation |
|---|---|---|
| CK-CIV-01 | REQ-IRQ-001 | mtvec and stvec hold base and mode 1 |
| CK-CIV-02 | REQ-IRQ-001 | M mode: vector number, mcause and mepc of each of the six sources |
| CK-CIV-03 | REQ-IRQ-001 | M mode: synchronous exception enters at BASE |
| CK-CIV-04 | REQ-IRQ-001 | M mode: order of six simultaneous interrupts |
| CK-CIV-05 | REQ-IRQ-003 | S mode: vector number, scause and sepc of each delegated source |
| CK-CIV-06 | REQ-IRQ-003 | S mode: delegated exception enters at BASE; order of three simultaneous interrupts |
"""
TEST = 't_rv32d_cvc_irq_vectored'
SEED = 1
KIND = 'cpu'

from sweep_lib import Sweep, BRK
from rv32d_lib import L

SRC = {"msip": 3, "mtip": 7, "meip": 11, "ssip": 1, "stip": 5, "seip": 9}      # standard interrupt codes


def table(pre, tvec):
    """Vector table: entry k loads k into s9 and enters the common handler of the mode ('m' or 's')."""
    t = [".align 8", "%s:" % tvec] + ["j %s_v%d" % (tvec, k) for k in range(16)]
    for k in range(16):
        t += ["%s_v%d:" % (tvec, k), "li s9, %d" % k, "j %s_h" % tvec]
    # record {vector, cause, epc inside [s5, s6), count}; append the vector to the order word s4; drop the level of the source
    t += ["%s_h:" % tvec, "sw s9, 0(s8)", "csrr s7, %scause" % pre, "sw s7, 4(s8)", "slli s4, s4, 4", "or s4, s4, s9",
          "csrr s9, %sepc" % pre, "sltu gp, s9, s5", "sltu tp, s9, s6", "xori tp, tp, 1", "or gp, gp, tp", "sw gp, 8(s8)",
          "lw gp, 12(s8)", "addi gp, gp, 1", "sw gp, 12(s8)", "bge s7, zero, %s_ex" % tvec,
          "andi s7, s7, 0x3f", "la gp, irq_index_map", "slli tp, s7, 2", "add gp, gp, tp", "lw gp, 0(gp)", "lui tp, 0x10000", "sw gp, 0x100(tp)", "lw gp, 0x600(tp)",
          "li tp, 1", "sll tp, tp, s7", "%s_w:" % tvec, "csrr gp, %sip" % pre, "and gp, gp, tp", "bnez gp, %s_w" % tvec, "%sret" % pre,
          "%s_ex:" % tvec, "csrw %sepc, s6" % pre, "%sret" % pre]
    return t


def build(p):
    s = Sweep(p)
    s.pmp_open()
    s.a("li t0, 0xAAA", "csrw mie, t0", "csrw mideleg, zero")
    s.a("la t0, mtab", "ori t0, t0, 1", "csrw mtvec, t0", "csrr a0, mtvec"); s.rec("CK-CIV-01", "REQ-IRQ-001", "a0", L("mtab", 1))
    s.a("la t0, stab", "ori t0, t0, 1", "csrw stvec, t0", "csrr a0, stvec"); s.rec("CK-CIV-01", "REQ-IRQ-001", "a0", L("stab", 1))

    def one(cid, req, name, st):
        """Raise one line and wait until the handler has written its record."""
        a, lo, hi = s.item(), p.label("wl"), p.label("wh")
        code = SRC[name]
        s.a("la s5, %s" % lo, "la s6, %s" % hi)
        s.a("%s:" % lo); p.irq(0, 0, name, 1)
        w = p.label("w"); s.a("%s:" % w, "lw t0, 12(s8)", "beqz t0, %s" % w, "%s:" % hi)
        s.expect(cid, req, a, code); s.expect(cid, req, a + 4, 0x80000000 | code); s.expect(cid, req, a + 8, 0); s.expect(cid, req, a + 12, 1)

    def exc(cid, req):
        a, lo, hi = s.item(), p.label("xl"), p.label("xh")
        s.a("la s5, %s" % lo, "la s6, %s" % hi, ".align 2", "%s:" % lo, "ebreak", ".align 2", "%s:" % hi)
        s.expect(cid, req, a, 0); s.expect(cid, req, a + 4, BRK); s.expect(cid, req, a + 8, 0); s.expect(cid, req, a + 12, 1)

    def together(cid, req, names, ip, on, order):
        """All lines pending first, then one global enable: the order word shows the priority."""
        s.item(); s.a("li s4, 0", "la s5, _start", "li s6, -1")
        for n in names:
            p.irq(0, 0, n, 1)
        w = p.label("tw"); m = sum(1 << SRC[n] for n in names)
        s.a("li t1, 0x%x" % m, "%s:" % w, "csrr t0, %s" % ip, "and t0, t0, t1", "bne t0, t1, %s" % w, on)
        w = p.label("tw"); s.a("%s:" % w, "lw t0, 12(s8)", "li t1, %d" % len(names), "bne t0, t1, %s" % w)
        s.rec(cid, req, "s4", order)

    # ---- M mode
    s.a("csrsi mstatus, 8")
    for n in SRC:
        one("CK-CIV-02", "REQ-IRQ-001", n, 0)
    exc("CK-CIV-03", "REQ-IRQ-001")
    s.a("csrci mstatus, 8")
    together("CK-CIV-04", "REQ-IRQ-001", ["stip", "ssip", "seip", "mtip", "msip", "meip"], "mip", "csrsi mstatus, 8", 0xB37915)
    # ---- S mode: supervisor sources and the breakpoint delegated; the environment call returns through swp_trap
    s.a("csrci mstatus, 8", "la t0, swp_trap", "csrw mtvec, t0", "li t0, 0x222", "csrw mideleg, t0", "li t0, 8", "csrw medeleg, t0")
    s.enter(1)
    s.a("csrsi sstatus, 2")
    for n in ("ssip", "stip", "seip"):
        one("CK-CIV-05", "REQ-IRQ-003", n, 1)
    exc("CK-CIV-06", "REQ-IRQ-003")
    s.a("csrci sstatus, 2")
    together("CK-CIV-06", "REQ-IRQ-003", ["stip", "ssip", "seip"], "sip", "csrsi sstatus, 2", 0x915)
    s.leave("CK-CIV-05", "REQ-IRQ-003", 1)
    s.a("csrw medeleg, zero", "csrw mideleg, zero", "csrw mie, zero")
    s.a("j vt_skip", *table("m", "mtab"), *table("s", "stab"), ".align 2", "vt_skip:", "nop")
    s.finish(); p.end(1)
