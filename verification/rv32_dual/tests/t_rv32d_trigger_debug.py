"""
AI-GENERATED (Claude Opus 5.6, 2027-01-01) testcase source - candidate (R-117, R-231); engineer review pending (R-284).
Regression test of approved bug fixes (BUG-041 and the debug trigger items of report 2026-12-29). Stimulus and expected values come from the RISC-V specifications and the
RV32 HDS only (R-103). Not part of the approved vplan yet.

| Field | Content |
|---|---|
| Test ID and title | t_rv32d_trigger_debug - triggers with action 1 (enter Debug Mode) and dmode |
| Priority and rationale | high; fails on the RTL before the fix or covers behaviour that no other test simulates |
| Requirements and features | REQ-DBG-001, REQ-XL-003; RISC-V Debug dcsr, Sdtrig; HDS 8.2 |
| DUT configuration and preconditions | CFG-RV32-2 (any timing profile) |
| Software flow | boot; ebreak enters Debug Mode, the debug program arms trigger 0 with dmode = 1; the matching instruction enters Debug Mode again; the program records dcsr and dpc, removes the trigger and returns |
| Stimulus | load, store and execute match, alone and behind waiting loads; M-mode writes to a dmode trigger |
| Expected outcome | dcsr.cause = 2, dpc = matching instruction, trap CSRs unchanged; the instruction then completes |
| Defect/fault targeted | BUG-041 and the debug trigger items of report 2026-12-29 |
| Checker/oracle | evaluate_run kind slots; expected values written by the generator |
| Reproducibility | deterministic; SEED and plusargs in tests/generated/t_rv32d_trigger_debug/plusargs.txt |
| Waveform | N/A: outside the ten R-283 priority tests |

| Check ID | Requirement / clause | Expected observation |
|---|---|---|
| CK-TDB-01 | REQ-DBG-001 | load trigger, action 1: cause 2, prv 3, dpc = the load |
| CK-TDB-02 | REQ-DBG-001 | store trigger, action 1 |
| CK-TDB-03 | REQ-DBG-001 | execute trigger, action 1 |
| CK-TDB-04 | REQ-DBG-001 | mcause, mepc and mtval unchanged by all entries |
| CK-TDB-05 | REQ-XL-003 | an M-mode write to tdata1 or tdata2 of a dmode trigger is ignored; dmode reads 1 |
"""
TEST = 't_rv32d_trigger_debug'
SEED = 1
KIND = 'cpu'

from rv32d_lib import L, SLOT


def build(p):
    vals = {}
    a = lambda *l: p.asm(0, *l)

    def addr(name):
        p.slot(0, name)
        return SLOT(p, 0, name)

    def want(cid, name, value):
        vals.setdefault(cid, {})[str(addr(name))] = value

    dbg, n = [], 0

    def arm(label):
        return ["la t5, " + label, "lui t6, 0x10000", "sw t5, 0x300(t6)"]

    def program(label, lines):                                       # the ROM has saved t0 and t1 in dscratch0 and dscratch1
        dbg.extend([".align 2", label + ":", *lines, "csrr t1, dscratch1", "csrr t0, dscratch0", "dret"])

    def record(name):
        off = lambda f: p.slot(0, name + f)
        return ["csrr t0, dcsr", "srli t0, t0, 6", "andi t0, t0, 7", "sw t0, %d(s11)" % off("c"), "csrr t0, dcsr", "andi t0, t0, 3", "sw t0, %d(s11)" % off("p"), "csrr t0, dpc", "sw t0, %d(s11)" % off("d"),
                "lw t0, %d(s11)" % off("n"), "addi t0, t0, 1", "sw t0, %d(s11)" % off("n")]

    # ebreakm = 1: an ebreak in M mode enters Debug Mode. The first entry is a halt request.
    a("li a2, 0", *arm("tdb_first"), "li t5, 1", "sw t5, 0x104(t6)", "tdb_w:", "beqz a2, tdb_w")
    program("tdb_first", ["lui t0, 0x10000", "sw zero, 0x104(t0)", "tdb_c:", "lw t0, 0x104(t0)", "li t0, 0x8000", "csrs dcsr, t0", "li a2, 1"])
    a("li t0, 0x123", "csrw mcause, zero", "csrw mepc, zero", "csrw mtval, t0")
    for c, (kind, bit) in enumerate((("ld", 1), ("st", 2), ("ex", 4))):
        for i, pre in enumerate(([], ["lw a0, 0(s0)", "lw a1, 4(s0)"], ["lw a0, 0(s8)", "lw a1, 0(s0)"], ["sw a5, 8(s0)", "sw a5, 12(s0)"])):
            cid, t = "CK-TDB-0%d" % (c + 1), "%s%d" % (kind, i)
            p.line("w_" + t, [0x500 + i, 0, 0, 0]); p.line("x_" + t, [1, 2, 3, 4]); p.line("m_" + t, [5, 0, 0, 0])
            site, eb, k = p.label("ts"), p.label("eb"), p.label("al")
            a("sw zero, %d(s11)" % p.slot(0, t + "n"), "la s1, w_" + t, "la s0, x_" + t, "la s8, m_" + t, "li a4, 0", "li a5, 0x77", "fence rw, rw", "la a7, " + (site if kind == "ex" else "w_" + t),
              *arm("ds_" + t), "ebreak", "j " + k, ".align 4", k + ":", *pre, "%s: %s" % (site, "sw a5, 0(s1)" if kind == "st" else "lw a4, 0(s1)"), "lw a2, 0(s0)", "fence rw, rw", "lw a3, 0(s1)")
            program("ds_" + t, ["csrw 0x7a0, zero", "csrw 0x7a2, a7", "li t0, 0x%x" % (0x68001040 | bit), "csrw 0x7a1, t0", "la t0, dt_" + t, "lui t1, 0x10000", "sw t0, 0x300(t1)", "csrr t0, dpc", "addi t0, t0, 4", "csrw dpc, t0"])
            program("dt_" + t, record(t) + ["csrw 0x7a1, zero"])
            n += 1 + 0
            for r in ("a2", "a3", "a4"):
                p.store_slot(0, r, t + r)
            want(cid, t + "c", 2); want(cid, t + "p", 3); want(cid, t + "d", L(site)); want(cid, t + "n", 1); want(cid, t + "a2", 1)
            want(cid, t + "a3", 0x77 if kind == "st" else 0x500 + i); want(cid, t + "a4", 0 if kind == "st" else 0x500 + i)
    a("csrr a0, mcause", "csrr a1, mepc", "csrr a2, mtval")
    for r, v in (("a0", 0), ("a1", 0), ("a2", 0x123)):
        p.store_slot(0, r, "k" + r); want("CK-TDB-04", "k" + r, v)
    # ownership: the debugger arms a trigger on an address that is never used; M mode tries to change it
    p.line("tdb_o", [0, 0, 0, 0])
    a("la a7, tdb_o", *arm("ds_own"), "ebreak", "li t1, 0x60000041", "csrw 0x7a1, t1", "li t1, 0x1234", "csrw 0x7a2, t1", "csrr a0, 0x7a1", "srli a0, a0, 27", "csrr a1, 0x7a1", "andi a1, a1, 7", "csrr a2, 0x7a2", *arm("ds_off"), "ebreak",
      "csrr a3, 0x7a1", "srli a3, a3, 27", "andi a3, a3, 1")
    program("ds_own", ["csrw 0x7a2, a7", "li t0, 0x68001042", "csrw 0x7a1, t0", "csrr t0, dpc", "addi t0, t0, 4", "csrw dpc, t0"])
    program("ds_off", ["csrw 0x7a1, zero", "csrr t0, dpc", "addi t0, t0, 4", "csrw dpc, t0"])
    for r, v in (("a0", 0xD), ("a1", 2), ("a2", L("tdb_o")), ("a3", 0)):
        p.store_slot(0, r, "o" + r); want("CK-TDB-05", "o" + r, v)
    p.plusargs["DBG_SW_ENTRIES"] = 2 * n + 2                          # ebreak and trigger per case, two ebreaks for the ownership item
    a("j tdb_end", *dbg, ".align 2", "tdb_end:", "nop")
    p.end(0); p.end(1)
    for c in sorted(vals):
        p.check(c, "REQ-XL-003" if c == "CK-TDB-05" else "REQ-DBG-001", "slots", values=vals[c])
    p.check("CK-TDB-06", "REQ-DBG-001", "tohost", code=1)
