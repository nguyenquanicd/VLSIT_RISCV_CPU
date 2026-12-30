"""
AI-GENERATED (Claude Opus 5.6, 2026-12-24) testcase source - candidate (R-117, R-231); engineer review pending (R-284).
Coverage-closure test: the need for it came from uncovered code; stimulus classes and every expected value come from the
RISC-V ISA specifications, the RV32 HDS and the independent models only (R-103). Not part of the approved vplan yet.

| Field | Content |
|---|---|
| Test ID and title | t_rv32d_swp_debug - Debug Mode entry causes, single step, dcsr fields and program execution in Debug Mode |
| Priority and rationale | medium; closes reachable code-coverage gaps |
| Requirements and features | REQ-DBG-001, base 6.4; RISC-V Debug 0.13.2 sections 4.1-4.8; function debug_halt |
| DUT configuration and preconditions | CFG-RV32-2 (any timing profile) |
| Software flow | boot; hart 0 requests its own halt; the debug ROM jumps to the debug program named in the RESUME mailbox; the program records dcsr/dpc, arms the next entry and returns with dret |
| Stimulus | halt request, ebreak with ebreakm/s/u set, single step over ALU, taken branch, load, call, mul, CSR access and ecall; ebreak and exception inside Debug Mode |
| Expected outcome | dcsr.cause, dcsr.prv and dpc as defined by the debug specification; every program continues after dret |
| Defect/fault targeted | wrong dpc for a step, lost step, wrong cause, mepc changed by an exception in Debug Mode |
| Checker/oracle | evaluate_run kinds slots/slots_mask; expected values computed by the generator from the ISA models |
| Reproducibility | deterministic; SEED and plusargs in tests/generated/t_rv32d_swp_debug/plusargs.txt |
| Waveform | N/A: outside the ten R-283 priority tests |

| Check ID | Requirement / clause | Expected observation |
|---|---|---|
| CK-SDB-01 | REQ-DBG-001 | halt request: cause 3, prv 3 |
| CK-SDB-02 | REQ-DBG-001 | ebreak from M, S and U: cause 1, dpc = ebreak address, prv = mode |
| CK-SDB-03 | REQ-DBG-001 | single step: cause 4 and dpc = address of the next instruction for every stepped instruction |
| CK-SDB-04 | REQ-DBG-001 | ebreak in Debug Mode returns to the ROM; an exception does not change mepc, mcause, dpc |
| CK-SDB-05 | REQ-DBG-001 | dcsr, dpc, dscratch read back; dret restores the mode |
"""
TEST = 't_rv32d_swp_debug'
SEED = 1
KIND = 'cpu'

from sweep_lib import Sweep, ILLEGAL, ECALL_M
from rv32d_lib import L

RESUME, HALTREQ = 0x300, 0x104


def build(p):
    R = "REQ-DBG-001"
    p.plusargs["DBG_SW_ENTRIES"] = 15              # entries without a halt request: 4 + 1 + 1 + 1 ebreaks outside Debug Mode, 8 steps (a_dbg_mode)
    s = Sweep(p)
    s.pmp_open()
    def arm(label):
        return ["la t5, %s" % label, "lui t6, 0x10000", "sw t5, 0x300(t6)"]
    # debug programs are placed behind the main body; the ROM has saved t0/t1 in dscratch0/1
    dbg = []
    def dprog(label, addr, lines, clear_req=False, last=("dret",)):
        dbg.extend([".align 2", "%s:" % label, "li t1, 0x%x" % addr, "csrr t0, dcsr", "srli t0, t0, 6", "andi t0, t0, 7", "sw t0, 0(t1)",
                    "csrr t0, dcsr", "andi t0, t0, 3", "sw t0, 4(t1)", "csrr t0, dpc", "sw t0, 8(t1)", "lw t0, 12(t1)", "addi t0, t0, 1", "sw t0, 12(t1)"])
        if clear_req:
            dbg.extend(["lui t0, 0x10000", "sw zero, 0x104(t0)", "dbg_clr_wait:", "lw t0, 0x104(t0)"])
        dbg.extend(list(lines) + ["csrr t1, dscratch1", "csrr t0, dscratch0"] + list(last))
    def exp(cid, a, cause, prv, dpc, n=1):
        s.expect(cid, R, a, cause); s.expect(cid, R, a + 4, prv); s.expect(cid, R, a + 12, n)
        if dpc is not None:
            s.expect(cid, R, a + 8, dpc)
    # 1 halt request; the program enables ebreak entry for M, S and U
    a = s.item(); exp("CK-SDB-01", a, 3, 3, None)
    s.a("li a2, 0", *arm("dp_halt"))
    s.a("lui t6, 0x10000", "li t5, 1", "sw t5, 0x104(t6)", "hr_wait:", "beqz a2, hr_wait")
    dprog("dp_halt", a, ["li t0, 0xb000", "csrs dcsr, t0", "li a2, 1"], clear_req=True)
    s.rec("CK-SDB-01", R, "a2", 1)
    # 2 ebreak from the three modes, 32-bit and compressed
    for mode, ins, n in ((3, "ebreak", 4), (3, "c.ebreak", 2), (1, "ebreak", 4), (0, "ebreak", 4)):
        if mode != 3:
            s.enter(mode)
        lab, site = p.label("dp_eb"), p.label("eb")
        a = s.item(); exp("CK-SDB-02", a, 1, mode, L(site))
        if mode == 3:
            s.a(*arm(lab))
        else:                                                           # arm before the mode change is not possible in enter(): the MMIO window is open to S and U
            s.a(*arm(lab))
        s.a("li a2, 0", ".align 2", "%s:" % site, ins, *(["c.nop"] if n == 2 else []), "li a3, 77")     # c.nop keeps the code word aligned
        dprog(lab, a, ["csrr t0, dpc", "addi t0, t0, %d" % n, "csrw dpc, t0", "li a2, 5"])
        s.a(".align 2")
        if mode != 3:
            s.leave("CK-SDB-02", R, mode)
        s.rec("CK-SDB-02", R, "a2", 5); s.rec("CK-SDB-02", R, "a3", 77)
    # 3 single step: the stepped sequence and the dpc after each step
    seq = [("addi a4, a4, 1", "st1"), ("beq zero, zero, st_t1", "st_t1"), ("lw a5, 0(s1)", "st2"), ("lw a5, 0(s1)", "st3"), ("jal ra, st_t2", "st_t2"), ("mul a6, a4, a4", "st4"), ("csrrw a7, mscratch, a4", "st5"),
           ("ecall", "swp_trap"), ("j st_end", None)]
    first = s.item(); recs = [first] + [s.item() for _ in range(len(seq) - 1)]
    s.a("la s1, sdl", "li a4, 40", "li a5, 0", "csrr s2, mscratch")
    p.line("sdl", [0x1234, 0, 0, 0])
    lab0 = "dp_step_on"
    s.a(*arm(lab0)); s.a("la s6, st5n", "li s5, 0")
    a = s.item(); exp("CK-SDB-03", a, 1, 3, L("st_eb"))
    e = s.item(); s.expect("CK-SDB-03", R, e, ECALL_M); s.expect("CK-SDB-03", R, e + 8, L("st5")); s.expect("CK-SDB-03", R, e + 12, 1)   # the stepped ecall, recorded by swp_trap
    s.a(".align 2", "st_eb:", "ebreak")
    steps = [("st0", "addi a4, a4, 1"), ("st1", "beq zero, zero, st_t1"), (None, "li a4, 0"), ("st_t1", "lw a5, 0(s1)"), ("st2", "lw a5, 0(s1)"), ("st3", "jal ra, st_t2"), (None, "li a4, 0"), ("st_t2", "mul a6, a4, a4"),
             ("st4", "csrrw a7, mscratch, a4"), ("st5", "ecall"), ("st5n", "nop")]
    for l, i in steps:
        s.a(".align 2", *(["%s:" % l] if l else []), i)
    nextpc = ["st1", "st_t1", "st2", "st3", "st_t2", "st4", "st5", "swp_trap"]
    # stepping starts at st0; the n-th entry records into recs[n] and the last one clears dcsr.step
    dbg_i = ["la t0, st0", "csrw dpc, t0", "li t0, 4", "csrs dcsr, t0"]
    dprog(lab0, a, dbg_i + ["la t0, dp_s0", "lui t1, 0x10000", "sw t0, 0x300(t1)"])
    for k, nm in enumerate(nextpc):
        lastk = k == len(nextpc) - 1
        exp("CK-SDB-03", recs[k], 4, 3, L(nm))
        body = ["li t0, 4", "csrc dcsr, t0"] if lastk else ["la t0, dp_s%d" % (k + 1), "lui t1, 0x10000", "sw t0, 0x300(t1)"]
        dprog("dp_s%d" % k, recs[k], body)
    for r, v in (("a4", 41), ("a5", 0x1234), ("a6", 1681)):
        s.rec("CK-SDB-03", R, r, v)
    s.a("csrw mscratch, s2")
    # A store is not stepped here: the embedded assertion store_buffer.sv:commit_and_flush stops the simulation (bug report BUG-028).
    # 4 ebreak and exception inside Debug Mode
    s.a("csrw mepc, zero", "csrw mcause, zero", "csrw mtval, zero")
    a = s.item(); exp("CK-SDB-04", a, 1, 3, L("ib_site"))
    a2 = s.item(); exp("CK-SDB-04", a2, 1, 3, L("ib_site"))
    a3 = s.item(); exp("CK-SDB-04", a3, 1, 3, L("ib_site"))
    s.a(*arm("dp_ib1")); s.a(".align 2", "ib_site:", "ebreak", "ib_next:", "nop")
    dprog("dp_ib1", a, ["la t0, dp_ib2", "lui t1, 0x10000", "sw t0, 0x300(t1)"], last=("ebreak",))                 # back to the ROM, which jumps to dp_ib2
    dprog("dp_ib2", a2, ["la t0, dp_ib3", "lui t1, 0x10000", "sw t0, 0x300(t1)"], last=(".word 0xFFFFFFFF",))      # exception in Debug Mode: ExceptionAddress, then dp_ib3
    dprog("dp_ib3", a3, ["la t0, ib_next", "csrw dpc, t0"])
    s.a("csrr a0, mepc", "csrr a1, mcause", "csrr a2, mtval")
    s.rec("CK-SDB-04", R, "a0", 0); s.rec("CK-SDB-04", R, "a1", 0); s.rec("CK-SDB-04", R, "a2", 0)
    # 5 registers of Debug Mode and mode change through dcsr.prv
    a = s.item(); exp("CK-SDB-05", a, 1, 3, L("rg_site"))
    b = s.item()
    s.a(*arm("dp_rg")); s.a(".align 2", "rg_site:", "ebreak", "rg_next:")
    dprog("dp_rg", a, ["li t1, 0x%x" % b, "li t0, 0x5A5A5A5A", "csrw dscratch0, t0", "csrr t0, dscratch0", "sw t0, 0(t1)", "li t0, 0xA5A5A5A4", "csrw dpc, t0", "csrr t0, dpc", "sw t0, 4(t1)",
                       "csrr t0, dcsr", "srli t0, t0, 28", "sw t0, 8(t1)", "la t0, rg_next", "csrw dpc, t0", "csrwi dscratch0, 0", "li t0, 3", "csrc dcsr, t0"])      # prv = U
    s.expect("CK-SDB-05", R, b, 0x5A5A5A5A); s.expect("CK-SDB-05", R, b + 4, 0xA5A5A5A4); s.expect("CK-SDB-05", R, b + 8, 4); s.expect("CK-SDB-05", R, b + 12, 0)
    s.leave("CK-SDB-05", R, 0)                                           # the ecall cause proves that dret entered U mode
    s.a("j dbg_skip"); s.a(*dbg); s.a(".align 2", "dbg_skip:", "nop")
    s.finish(); p.end(1)
