"""
AI-GENERATED (Claude Opus 5.6, 2026-12-24) testcase source - candidate (R-117, R-231); engineer review pending (R-284).
Coverage-closure test: the need for it came from uncovered code; stimulus classes and every expected value come from the
RISC-V ISA specifications, the RV32 HDS and the independent models only (R-103). Not part of the approved vplan yet.

| Field | Content |
|---|---|
| Test ID and title | t_rv32d_debug_step_mode - Single step over mret, over a U-mode instruction and over a trap taken from U mode |
| Priority and rationale | medium; closes reachable code-coverage gaps |
| Requirements and features | REQ-DBG-001, base 6.4; RISC-V Debug 0.13.2 section 4.4 and dcsr.prv; function debug_halt |
| DUT configuration and preconditions | CFG-RV32-2 (any timing profile) |
| Software flow | boot; halt request; an ebreak arms the step; mret to U mode, addi and ebreak in U mode (dcsr.ebreaku = 0, so it traps) are stepped |
| Stimulus | one stepped mret, one stepped ALU instruction in U mode, one stepped trapping instruction |
| Expected outcome | after each step dpc is the next pc and dcsr.prv is the mode in which that pc runs |
| Defect/fault targeted | dcsr.prv of the mode before the stepped instruction, entry one instruction too late after a trap, wrong mode after dret |
| Checker/oracle | evaluate_run kinds slots/slots_mask; expected values computed by the generator from the ISA models |
| Reproducibility | deterministic; SEED and plusargs in tests/generated/t_rv32d_debug_step_mode/plusargs.txt |
| Waveform | N/A: outside the ten R-283 priority tests |

| Check ID | Requirement / clause | Expected observation |
|---|---|---|
| CK-DSM-01 | REQ-DBG-001 | halt request entry |
| CK-DSM-02 | REQ-DBG-001 | cause, prv and dpc after every step |
| CK-DSM-03 | REQ-DBG-001 | the U-mode instruction ran once |
| CK-DSM-04 | REQ-DBG-001 | the stepped ebreak reached the trap handler with cause 3 and its own pc |
| CK-DSM-05 | REQ-DBG-001 | the program goes on in M mode after the handler |
"""
TEST = 't_rv32d_debug_step_mode'
SEED = 1
KIND = 'cpu'

from sweep_lib import Sweep, BRK
from rv32d_lib import L


def build(p):
    R = "REQ-DBG-001"
    p.plusargs.update({"TIMEOUT_CYCLES": 200000})              # a lost step waits in the debug ROM for ever
    p.plusargs["DBG_SW_ENTRIES"] = 4              # entries without a halt request: 1 ebreak, 3 steps (a_dbg_mode)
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
    def steps(cid, first, nxt):
        """Debug programs of a stepped sequence that starts at label 'first'; nxt = [(label of the next pc, mode)]."""
        recs = [s.item() for _ in nxt]; a = s.item()
        exp(cid, a, 1, 3, L("st_eb"))
        dprog("dp_on", a, ["la t0, %s" % first, "csrw dpc, t0", "li t0, 4", "csrs dcsr, t0", "la t0, dp_s0", "lui t1, 0x10000", "sw t0, 0x300(t1)"])
        for k, (nm, prv) in enumerate(nxt):
            exp(cid, recs[k], 4, prv, L(nm))
            last = k == len(nxt) - 1
            dprog("dp_s%d" % k, recs[k], ["li t0, 4", "csrc dcsr, t0"] if last else ["la t0, dp_s%d" % (k + 1), "lui t1, 0x10000", "sw t0, 0x300(t1)"])
        s.a(*arm("dp_on"))
    # halt request: the debug program enables only the ebreak entry of M mode
    a = s.item(); exp("CK-DSM-01", a, 3, 3, None)
    s.a("li a2, 0", *arm("dp_halt"))
    s.a("lui t6, 0x10000", "li t5, 1", "sw t5, 0x104(t6)", "hr_wait:", "beqz a2, hr_wait")
    dprog("dp_halt", a, ["li t0, 0x8000", "csrs dcsr, t0", "li t0, 0x3000", "csrc dcsr, t0", "li a2, 1"], clear_req=True)

    s.a("li a4, 40", "la t0, ua", "csrw mepc, t0", "li t0, 0x1800", "csrc mstatus, t0", "la s6, st_end", "li s5, 0")
    steps("CK-DSM-02", "st_mret", [("ua", 0), ("ub", 0), ("swp_trap", 3)])
    e = s.item(); s.expect("CK-DSM-04", R, e, BRK); s.expect("CK-DSM-04", R, e + 8, L("ub")); s.expect("CK-DSM-04", R, e + 12, 1)
    s.a(".align 2", "st_eb:", "ebreak", ".align 2", "st_mret:", "mret", ".align 2", "ua:", "addi a4, a4, 1", ".align 2", "ub:", "ebreak", ".align 2", "st_end:", "li a5, 7", "csrr a6, mhartid")
    s.rec("CK-DSM-03", R, "a4", 41); s.rec("CK-DSM-05", R, "a5", 7); s.rec("CK-DSM-05", R, "a6", 0)

    s.a("j dbg_skip"); s.a(*dbg); s.a(".align 2", "dbg_skip:", "nop")
    s.finish(); p.end(1)
