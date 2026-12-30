"""
AI-GENERATED (Claude Opus 5.6, 2026-12-26) testcase source - candidate (R-117, R-231); engineer review pending (R-284).
Coverage-closure test: the need for it came from uncovered code; stimulus classes and every expected value come from the
RISC-V ISA specifications, the RV32 HDS and the independent models only (R-103). Not part of the approved vplan yet.

| Field | Content |
|---|---|
| Test ID and title | t_rv32d_cvc_debug_dcsr - Fields of dcsr: legal and reserved privilege, read-only cause, ebreak routing |
| Priority and rationale | medium; closes reachable code-coverage gaps |
| Requirements and features | REQ-DBG-001; RISC-V Debug 0.13.2 sections 4.6, 4.8.1; Privileged ISA 3.3.1 |
| DUT configuration and preconditions | CFG-RV32-2 (any timing profile) |
| Software flow | boot; halt request; debug programs write and read dcsr and leave with dret; the program returns by ecall |
| Stimulus | dcsr.prv written with 0, 1, 3 and the reserved value 2; writes to the cause field; ebreakm set and cleared |
| Expected outcome | supported modes are stored and entered by dret; the reserved value is replaced by a supported one; cause changes only on entry; without ebreakm an ebreak is a breakpoint exception |
| Defect/fault targeted | hart left in an undefined mode, software-writable cause, wrong ebreak routing |
| Checker/oracle | evaluate_run kinds slots/slots_mask; expected values computed by the generator from the ISA models |
| Reproducibility | deterministic; SEED and plusargs in tests/generated/t_rv32d_cvc_debug_dcsr/plusargs.txt |
| Waveform | N/A: outside the ten R-283 priority tests |

| Check ID | Requirement / clause | Expected observation |
|---|---|---|
| CK-CDC-01 | REQ-DBG-001 | halt request entry: cause 3, prv 3 |
| CK-CDC-02 | REQ-DBG-001 | dcsr.prv = 2 is not stored: a supported value is read |
| CK-CDC-03 | REQ-DBG-001 | dcsr.cause ignores writes; xdebugver = 4 |
| CK-CDC-04 | REQ-DBG-001 | dcsr.prv = 0, 1, 3 is stored and dret enters that mode |
| CK-CDC-05 | REQ-DBG-001 | ebreakm = 1: Debug Mode; ebreakm = 0: breakpoint exception; bit reads back |
"""
TEST = 't_rv32d_cvc_debug_dcsr'
SEED = 1
KIND = 'cpu'

from sweep_lib import Sweep, BRK, ECALL_M, ECALL_S, ECALL_U
from rv32d_lib import L


def build(p):
    R = "REQ-DBG-001"
    p.plusargs.update({"TIMEOUT_CYCLES": 300000})              # a lost step waits in the debug ROM for ever
    p.plusargs["DBG_SW_ENTRIES"] = 5              # entries without a halt request: 5 ebreaks with ebreakm = 1 (a_dbg_mode)
    s = Sweep(p)
    s.pmp_open()
    dbg = []
    def arm(label):
        return ["la t5, %s" % label, "lui t6, 0x10000", "sw t5, 0x300(t6)"]
    def dprog(label, addr, lines, clear_req=False):
        dbg.extend([".align 2", "%s:" % label, "li t1, 0x%x" % addr, "csrr t0, dcsr", "srli t0, t0, 6", "andi t0, t0, 7", "sw t0, 0(t1)",
                    "csrr t0, dcsr", "andi t0, t0, 3", "sw t0, 4(t1)", "csrr t0, dpc", "sw t0, 8(t1)", "lw t0, 12(t1)", "addi t0, t0, 1", "sw t0, 12(t1)"])
        if clear_req:
            dbg.extend(["lui t0, 0x10000", "sw zero, 0x104(t0)", "dbg_clr_wait:", "lw t0, 0x104(t0)"])
        dbg.extend(list(lines) + ["csrr t1, dscratch1", "csrr t0, dscratch0", "dret"])
    def exp(cid, a, cause, prv, dpc):
        s.expect(cid, R, a, cause); s.expect(cid, R, a + 4, prv); s.expect(cid, R, a + 12, 1)
        if dpc is not None:
            s.expect(cid, R, a + 8, dpc)
    a = s.item(); exp("CK-CDC-01", a, 3, 3, None)
    s.a("li a2, 0", *arm("dp_halt"))
    s.a("lui t6, 0x10000", "li t5, 1", "sw t5, 0x104(t6)", "hr_wait:", "beqz a2, hr_wait")
    dprog("dp_halt", a, ["li t0, 0xb000", "csrs dcsr, t0", "li a2, 1"], clear_req=True)
    RD = lambda sh, m, off: ["csrr t0, dcsr", "srli t0, t0, %d" % sh, "andi t0, t0, %d" % m, "sw t0, %d(t1)" % off]
    # reserved privilege value; cause and xdebugver are not writable
    b = s.item(); exp("CK-CDC-05", b, 1, 3, L("rsv_eb")); c = s.item(); d = s.item()
    s.a(*arm("dp_rsv")); s.a(".align 2", "rsv_eb:", "ebreak", "rsv_nx:")
    dprog("dp_rsv", b, ["li t1, 0x%x" % c, "csrsi dcsr, 3", "csrr t0, dcsr", "xori t0, t0, 1", "csrw dcsr, t0", *RD(0, 3, 0), "csrsi dcsr, 3", *RD(0, 3, 4),
                        "li t1, 0x%x" % d, "li t0, 0x1c0", "csrs dcsr, t0", *RD(6, 7, 0), "li t0, 0x1c0", "csrc dcsr, t0", *RD(6, 7, 4), "li t0, 0xF0000000", "csrc dcsr, t0", *RD(28, 15, 8), *RD(15, 1, 12),
                        "la t0, rsv_nx", "csrw dpc, t0"])
    s.expect("CK-CDC-02", R, c, [0, 1, 3]); s.expect("CK-CDC-04", R, c + 4, 3); s.expect("CK-CDC-02", R, c + 8, 0); s.expect("CK-CDC-02", R, c + 12, 0)
    s.expect("CK-CDC-03", R, d, 1); s.expect("CK-CDC-03", R, d + 4, 1); s.expect("CK-CDC-03", R, d + 8, 4); s.expect("CK-CDC-05", R, d + 12, 1)
    s.trap("CK-CDC-04", R, ECALL_M, ["ecall"], tval=0)
    # each supported mode is entered by dret; the reserved value is written first and must leave no trace
    for mode, code in ((0, ECALL_U), (1, ECALL_S), (3, ECALL_M)):
        b = s.item(); exp("CK-CDC-05", b, 1, 3, L("md_eb%d" % mode)); c = s.item()
        s.a(*arm("dp_md%d" % mode)); s.a(".align 2", "md_eb%d:" % mode, "ebreak", "md_nx%d:" % mode)
        dprog("dp_md%d" % mode, b, ["li t1, 0x%x" % c, "csrr t0, dcsr", "andi t0, t0, -4", "ori t0, t0, 2", "csrw dcsr, t0", "csrr t0, dcsr", "andi t0, t0, -4", "ori t0, t0, %d" % mode, "csrw dcsr, t0", *RD(0, 3, 0),
                                    "la t0, md_nx%d" % mode, "csrw dpc, t0"])
        s.expect("CK-CDC-04", R, c, mode)
        s.trap("CK-CDC-04", R, code, ["ecall"], tval=0)
    # ebreakm = 0 through a last debug entry: the next ebreak is an exception
    b = s.item(); exp("CK-CDC-05", b, 1, 3, L("of_eb")); c = s.item(); s.expect("CK-CDC-05", R, c, 0)
    s.a(*arm("dp_of")); s.a(".align 2", "of_eb:", "ebreak", "of_nx:")
    dprog("dp_of", b, ["li t1, 0x%x" % c, "li t0, 0x8000", "csrc dcsr, t0", *RD(15, 1, 0), "la t0, of_nx", "csrw dpc, t0"])
    s.trap("CK-CDC-05", R, BRK, ["ebreak"])
    s.a("j dbg_skip"); s.a(*dbg); s.a(".align 2", "dbg_skip:", "nop")
    s.finish(); p.end(1)
