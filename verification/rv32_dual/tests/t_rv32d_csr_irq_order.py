"""
AI-GENERATED (Claude Opus 5.6, 2027-01-01) testcase source - candidate (R-117, R-231); engineer review pending (R-284).
Regression test of approved bug fixes (BUG-037, BUG-038, BUG-039, BUG-040). Stimulus and expected values come from the RISC-V specifications and the
RV32 HDS only (R-103). Not part of the approved vplan yet.

| Field | Content |
|---|---|
| Test ID and title | t_rv32d_csr_irq_order - order of interrupts, WFI, FP state and counters with CSR writes |
| Priority and rationale | high; fails on the RTL before the fix or covers behaviour that no other test simulates |
| Requirements and features | REQ-IRQ-001, REQ-IRQ-003, REQ-XL-003, REQ-XL-004, REQ-XL-013; Privileged ISA 3.1.6.6, 3.1.9, 3.1.10, 3.3.3 |
| DUT configuration and preconditions | CFG-RV32-2 (any timing profile) |
| Software flow | boot; hart 0 runs all items with its own trap handlers; hart 1 raises MEIP[0] while hart 0 sleeps |
| Stimulus | an interrupt enable or pending bit is set and cleared by neighbouring CSR writes; WFI ended by an external interrupt; FP instructions with an integer result that raise a flag; counter writes at the wrap of the low half |
| Expected outcome | the trap is taken directly after the enabling write; mepc of a WFI interrupt is pc + 4; FS is Dirty; a counter write replaces the increment of its own instruction |
| Defect/fault targeted | BUG-037, BUG-038, BUG-039, BUG-040 |
| Checker/oracle | evaluate_run kind slots; expected values written by the generator |
| Reproducibility | deterministic; SEED and plusargs in tests/generated/t_rv32d_csr_irq_order/plusargs.txt |
| Waveform | N/A: outside the ten R-283 priority tests |

| Check ID | Requirement / clause | Expected observation |
|---|---|---|
| CK-CIO-01 | REQ-IRQ-001 | M mode, mie or mip set and cleared 0 to 3 instructions later: one trap, epc = instruction after the setting write, both bits still 1 |
| CK-CIO-02 | REQ-IRQ-001 | clearing mideleg makes a pending interrupt trap to M mode directly after the write |
| CK-CIO-03 | REQ-IRQ-001 | S mode, the same as CK-CIO-01 with sie and sip and a trap to S mode |
| CK-CIO-04 | REQ-IRQ-003 | WFI ended by an enabled interrupt: mepc = pc + 4, no younger instruction executed before the trap |
| CK-CIO-05 | REQ-IRQ-003 | WFI with mstatus.MIE = 0: execution continues without a trap |
| CK-CIO-06 | REQ-XL-004 | mstatus.FS = Dirty after an instruction that only changes fflags |
| CK-CIO-07 | REQ-XL-013 | minstret and minstreth writes do not carry into the other half |
"""
TEST = 't_rv32d_csr_irq_order'
SEED = 1
KIND = 'cpu'

from rv32d_lib import SLOT


def build(p):
    vals, reqs = {}, {}

    def put(cid, req, reg, value):
        name = p.label("v")
        p.store_slot(0, reg, name)
        vals.setdefault(cid, {})[str(SLOT_ADDR(name))] = value
        reqs[cid] = req

    def SLOT_ADDR(name):
        return SLOT(p, 0, name)

    a = lambda *l: p.asm(0, *l)

    def aligned():                                     # .align fills with zeros: jump over the fill
        k = p.label("al")
        a("j " + k, ".align 4", k + ":")

    clear = ["li %s, 0" % r for r in ("s2", "s3", "s4", "s5", "s6", "a3", "a4")]
    # handlers: s2 cause, s3 epc, s4 enable bits, s5 pending bits, s6 number of traps, a4 = a3 at the trap
    a("la t0, cio_m", "csrw mtvec, t0", "la t0, cio_s", "csrw stvec, t0", "li t0, -1", "csrw pmpaddr0, t0", "li t0, 0x1f", "csrw pmpcfg0, t0", "j cio_go",
      ".align 4", "cio_m:", "csrr s7, mcause", "li s9, 9", "beq s7, s9, cio_ecall",
      "mv s2, s7", "csrr s3, mepc", "csrr s4, mie", "csrr s5, mip", "addi s6, s6, 1", "mv a4, a3", "csrw mie, zero", "mret",
      "cio_ecall:", "csrw mepc, s8", "li s7, 0x1800", "csrs mstatus, s7", "mret",
      ".align 4", "cio_s:", "csrr s2, scause", "csrr s3, sepc", "csrr s4, sie", "csrr s5, sip", "addi s6, s6, 1", "csrw sie, zero", "sret",
      ".align 4", "cio_go:", "csrsi mstatus, 8")

    def result(cid, cause, site):
        a("la t4, " + site, "sub s3, s3, t4", "andi s4, s4, 2", "andi s5, s5, 2")
        for r, v in (("s6", 1), ("s2", cause), ("s3", 0), ("s4", 2), ("s5", 2)):
            put(cid, "REQ-IRQ-001", r, v)

    for csr, pre in (("mie", "csrwi mip, 2"), ("mip", "csrwi mie, 2")):
        for gap in range(4):
            n = p.label("nx")
            a("csrw mie, zero", "csrw mip, zero", *clear, pre, "li t1, 2")
            aligned()
            a("csrs %s, t1" % csr, n + ":", *["nop"] * gap, "csrc %s, t1" % csr, *["nop"] * 8, "csrw mie, zero", "csrw mip, zero")
            result("CK-CIO-01", 0x80000001, n)
    n = p.label("nx")
    a("li t1, 2", "csrs mideleg, t1", *clear, "csrwi mip, 2", "csrwi mie, 2", *["nop"] * 8)      # delegated: not taken in M mode
    put("CK-CIO-02", "REQ-IRQ-001", "s6", 0)
    aligned()
    a("csrc mideleg, t1", n + ":", *["nop"] * 12, "csrw mie, zero", "csrw mip, zero")
    result("CK-CIO-02", 0x80000001, n)
    for csr, pre in (("sie", "csrwi mip, 2"), ("sip", "csrwi mie, 2")):
        for gap in range(3):
            n, sm, back = p.label("nx"), p.label("sm"), p.label("bk")
            a("csrw mie, zero", "csrw mip, zero", "li t1, 2", "csrs mideleg, t1", *clear, pre, "li t0, 0x1800", "csrc mstatus, t0", "li t0, 0x802", "csrs mstatus, t0",
              "la t0, " + sm, "csrw mepc, t0", "la s8, " + back, "mret")
            a("j " + sm, ".align 4", sm + ":", "csrs %s, t1" % csr, n + ":", *["nop"] * gap, "csrc %s, t1" % csr, *["nop"] * 8, "ecall", back + ":",
              "csrw mie, zero", "csrw mip, zero", "csrsi mstatus, 8")
            result("CK-CIO-03", 0x80000001, n)
    a("li t1, 2", "csrc mideleg, t1", "csrci mstatus, 2")
    # WFI
    p.word("cio_flag", 0)
    p.line("cio_line")
    k = 0
    for mie_on in (1, 1, 0):
        for body in (["addi a3, a3, 1"] * 6, ["sw t2, 0(s0)", "addi a3, a3, 1"] * 6):
            k += 1
            n = p.label("wn")
            a(*clear, "la s0, cio_line", "li t2, %d" % k, "csrsi mstatus, 8" if mie_on else "csrci mstatus, 8", "li t1, 0x800", "csrs mie, t1")
            p.flag_set(0, "cio_flag", k)
            aligned()
            a("wfi", n + ":", *body, *["nop"] * 24)
            p.irq(0, 0, "meip", 0)
            p.delay(0, 100)
            a("csrw mie, zero")
            p.flag_wait(1, "cio_flag", k); p.delay(1, 1500); p.irq(1, 0, "meip", 1)
            c = "CK-CIO-04" if mie_on else "CK-CIO-05"
            if mie_on:
                a("la t4, " + n, "sub s3, s3, t4")
                put(c, "REQ-IRQ-003", "s2", 0x8000000B); put(c, "REQ-IRQ-003", "s3", 0); put(c, "REQ-IRQ-003", "a4", 0)
            put(c, "REQ-IRQ-003", "s6", mie_on); put(c, "REQ-IRQ-003", "a3", 6)
    # FS: 3.75 and 1e10 are inexact or invalid as integers, sNaN raises NV in every compare
    a("csrci mstatus, 8")
    p.word("cio_fp", 0x40700000, 0x7F800001, 0x501502F9)
    a("la t0, cio_fp", "flw ft0, 0(t0)", "flw ft1, 4(t0)", "flw ft2, 8(t0)")
    for ins, flag in (("fcvt.w.s a0, ft0, rtz", 1), ("fcvt.wu.s a0, ft0, rtz", 1), ("fcvt.w.s a0, ft2, rtz", 16), ("feq.s a0, ft1, ft0", 16), ("flt.s a0, ft1, ft0", 16), ("fle.s a0, ft0, ft1", 16)):
        a("csrw fcsr, zero", "li t1, 0x6000", "csrc mstatus, t1", "li t1, 0x4000", "csrs mstatus, t1", ins, "nop", "nop", "csrr a1, mstatus", "srli a1, a1, 13", "andi a1, a1, 3", "csrr a2, fflags")
        put("CK-CIO-06", "REQ-XL-004", "a1", 3); put("CK-CIO-06", "REQ-XL-004", "a2", flag)
    # counters; the low half reaches 2^32 - 1 after the first write, each nop adds 1
    for nops in range(3):
        a("csrw minstreth, zero", "li t1, -1"); aligned()
        a("csrw minstret, t1", *["nop"] * nops, "csrw minstret, zero", "csrr a0, minstreth", "csrr a1, minstret")
        put("CK-CIO-07", "REQ-XL-013", "a0", 1 if nops else 0); put("CK-CIO-07", "REQ-XL-013", "a1", 1)
    a("li t1, -1"); aligned()
    a("csrw minstret, t1", "csrwi minstreth, 5", "csrr a0, minstret", "csrr a1, minstreth")
    put("CK-CIO-07", "REQ-XL-013", "a0", 0xFFFFFFFF); put("CK-CIO-07", "REQ-XL-013", "a1", 6)
    a("la t0, trap_m", "csrw mtvec, t0")
    p.end(0); p.end(1)
    for c in sorted(vals):
        p.check(c, reqs[c], "slots", values=vals[c])
    p.check("CK-CIO-08", "REQ-IRQ-001", "tohost", code=1)
