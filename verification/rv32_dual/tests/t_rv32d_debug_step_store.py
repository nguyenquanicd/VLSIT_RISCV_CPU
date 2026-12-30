"""
AI-GENERATED (Claude Opus 5.6, 2026-12-24) testcase source - candidate (R-117, R-231); engineer review pending (R-284).
Coverage-closure test: the need for it came from uncovered code; stimulus classes and every expected value come from the
RISC-V ISA specifications, the RV32 HDS and the independent models only (R-103). Not part of the approved vplan yet.

| Field | Content |
|---|---|
| Test ID and title | t_rv32d_debug_step_store - Single step over cached and uncached stores |
| Priority and rationale | medium; closes reachable code-coverage gaps |
| Requirements and features | REQ-DBG-001, base 6.4; RISC-V Debug 0.13.2 section 4.4; function debug_halt |
| DUT configuration and preconditions | CFG-RV32-2 (any timing profile) |
| Software flow | boot; halt request; an ebreak arms the step; cached word store, cached byte store and uncached word store are stepped |
| Stimulus | three stepped stores |
| Expected outcome | every stepped store reaches memory once and the hart stops at the next instruction |
| Defect/fault targeted | store lost or repeated by the flush of the debug entry; simulation stopped by an embedded assertion |
| Checker/oracle | evaluate_run kinds slots/slots_mask; expected values computed by the generator from the ISA models |
| Reproducibility | deterministic; SEED and plusargs in tests/generated/t_rv32d_debug_step_store/plusargs.txt |
| Waveform | N/A: outside the ten R-283 priority tests |

| Check ID | Requirement / clause | Expected observation |
|---|---|---|
| CK-DSS-01 | REQ-DBG-001 | halt request entry |
| CK-DSS-02 | REQ-DBG-001 | cause, prv and dpc after every step |
| CK-DSS-03 | REQ-DBG-001 | cached word store: value read back |
| CK-DSS-04 | REQ-DBG-001 | cached byte store: value read back |
| CK-DSS-05 | REQ-DBG-001 | uncached store: value read back |
"""
TEST = 't_rv32d_debug_step_store'
SEED = 1
KIND = 'cpu'

from sweep_lib import Sweep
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
    a = s.item(); exp("CK-DSS-01", a, 3, 3, None)
    s.a("li a2, 0", *arm("dp_halt"))
    s.a("lui t6, 0x10000", "li t5, 1", "sw t5, 0x104(t6)", "hr_wait:", "beqz a2, hr_wait")
    dprog("dp_halt", a, ["li t0, 0x8000", "csrs dcsr, t0", "li t0, 0x3000", "csrc dcsr, t0", "li a2, 1"], clear_req=True)

    p.line("sds", [0, 0x11223344, 0, 0])
    s.a("la s1, sds", "li s2, 0x40001000", "li a4, 0x5EED0001", "sw zero, 0(s2)")
    steps("CK-DSS-02", "sa", [("sb1", 3), ("sc", 3), ("sd", 3)])
    s.a(".align 2", "st_eb:", "ebreak", ".align 2", "sa:", "sw a4, 0(s1)", ".align 2", "sb1:", "sb a4, 5(s1)", ".align 2", "sc:", "sw a4, 0(s2)", ".align 2", "sd:", "nop")
    s.a("lw a5, 0(s1)"); s.rec("CK-DSS-03", R, "a5", 0x5EED0001)
    s.a("lw a5, 4(s1)"); s.rec("CK-DSS-04", R, "a5", 0x11220144)
    s.a("lw a5, 0(s2)"); s.rec("CK-DSS-05", R, "a5", 0x5EED0001)

    s.a("j dbg_skip"); s.a(*dbg); s.a(".align 2", "dbg_skip:", "nop")
    s.finish(); p.end(1)
