"""
AI-GENERATED (Claude Opus 5.6, 2027-01-01) testcase source - candidate (R-117, R-231); engineer review pending (R-284).
Regression test of approved bug fixes (BUG-041). Stimulus and expected values come from the RISC-V specifications and the
RV32 HDS only (R-103). Not part of the approved vplan yet.

| Field | Content |
|---|---|
| Test ID and title | t_rv32d_trigger_lsu - load, store and execute triggers with action 0 |
| Priority and rationale | high; fails on the RTL before the fix or covers behaviour that no other test simulates |
| Requirements and features | REQ-XL-003; RISC-V Debug Sdtrig, mcontrol6; HDS 8.2 |
| DUT configuration and preconditions | CFG-RV32-2 (any timing profile) |
| Software flow | boot; per case hart 0 arms trigger 0, runs a sequence with one matching instruction and records the breakpoint; the handler disables the trigger and returns to the instruction |
| Stimulus | matching load, store or fetch directly behind loads, stores, a cache miss, an MMIO access, a divide and an address dependency; the matching line cached and not cached |
| Expected outcome | exactly one breakpoint, mepc = matching instruction; the instruction then completes |
| Defect/fault targeted | BUG-041 |
| Checker/oracle | evaluate_run kind slots; expected values written by the generator |
| Reproducibility | deterministic; SEED and plusargs in tests/generated/t_rv32d_trigger_lsu/plusargs.txt |
| Waveform | N/A: outside the ten R-283 priority tests |

| Check ID | Requirement / clause | Expected observation |
|---|---|---|
| CK-TLS-01 | REQ-XL-003 | load trigger: cause 3, mepc = the load, one trap, correct data afterwards |
| CK-TLS-02 | REQ-XL-003 | store trigger: the same; memory unchanged at the trap and written afterwards |
| CK-TLS-03 | REQ-XL-003 | execute trigger: the same |
| CK-TLS-04 | REQ-XL-003 | mtval is 0 or the matching address |
| CK-TLS-05 | REQ-XL-003 | a load or store of a neighbouring word, and a disabled trigger, do not trap |
"""
TEST = 't_rv32d_trigger_lsu'
SEED = 1
KIND = 'cpu'

from rv32d_lib import L, SLOT

TSELECT, TDATA1, TDATA2 = "0x7a0", "0x7a1", "0x7a2"
PRE = {
    "alone": [], "ld": ["lw a0, 0(s0)"], "2ld": ["lw a0, 0(s0)", "lw a1, 4(s0)"], "st": ["sw a5, 8(s0)"], "2st": ["sw a5, 8(s0)", "sw a5, 12(s0)"],
    "ld_miss": ["lw a0, 0(s8)"], "mmio_ld": ["lw a0, 0x600(s9)"], "st_ld": ["sw a5, 8(s0)", "lw a0, 0(s0)"], "dep": ["lw s1, 0(s4)"],
    "st_line": ["sw a5, 8(s1)"], "3ld": ["lw a0, 0(s0)", "lw a1, 0(s8)", "lw a2, 12(s0)"], "3st": ["sw a5, 0(s8)", "sw a5, 8(s0)", "sw a5, 12(s0)"],
    "div_ld": ["div a0, a5, a5", "lw a1, 0(s8)", "lw a2, 12(s0)"], "miss_ld": ["lw a0, 0(s8)", "lw a1, 0(s0)"],
}


def build(p):
    vals = {}
    a = lambda *l: p.asm(0, *l)

    def put(cid, reg, value):
        name = p.label("v")
        a("li t6, %d" % p.slot(0, name), "add t6, t6, s11", "sw %s, 0(t6)" % reg)     # more slots than a 12-bit offset reaches
        vals.setdefault(cid, {})[str(SLOT(p, 0, name))] = value

    a("la t0, tls_h", "csrw mtvec, t0", "csrw mie, zero", "csrsi mstatus, 8", "j tls_go", ".align 4",
      "tls_h:", "csrr s2, mcause", "csrr s3, mepc", "csrr s5, mtval", "addi s6, s6, 1", "csrw %s, zero" % TDATA1, "lw s7, 0(a6)", "mret", ".align 4", "tls_go:", "csrw %s, zero" % TSELECT)
    for c, (kind, bit) in enumerate((("ld", 1), ("st", 2), ("ex", 4))):
        cid = "CK-TLS-0%d" % (c + 1)
        for i, (name, pre) in enumerate(PRE.items()):
            for warm in (0, 1):
                t = "%s_%s%d" % (kind, name, warm)
                init = 0x1000 * (c + 1) + 0x10 * i + warm
                p.line("w_" + t, [init, 0, 0, 0]); p.line("x_" + t, [1, 2, 3, 4]); p.line("m_" + t, [5, 0, 0, 0]); p.word("p_" + t, 0)
                site, k = p.label("tr"), p.label("al")
                a("li s2, 0", "li s3, 0", "li s5, 0", "li s6, 0", "li s7, 0", "la s1, w_" + t, "mv a6, s1", "la s0, x_" + t, "la s8, m_" + t, "lui s9, 0x10000", "li a5, 0x77", "li a4, 0",
                  "la s4, p_" + t, "sw s1, 0(s4)", *(["lw a0, 0(s1)", "lw a0, 0(s0)"] if warm else []), "fence rw, rw",
                  *(["la t2, " + site, "csrw %s, t2" % TDATA2] if kind == "ex" else ["csrw %s, s1" % TDATA2]), "li t1, 0x%x" % (0x60000040 | bit), "csrw %s, t1" % TDATA1,
                  "j " + k, ".align 4", k + ":", *pre, "%s: %s" % (site, "sw a5, 0(s1)" if kind == "st" else "lw a4, 0(s1)"), "lw a2, 0(s0)", "sw a5, 4(s0)", "fence rw, rw", "csrw %s, zero" % TDATA1,
                  "lw a3, 0(a6)")
                put(cid, "s6", 1); put(cid, "s2", 3); put(cid, "s3", L(site)); put(cid, "a2", 1)
                put(cid, "s7", init)                                        # memory at the trap: the store has not been performed
                put(cid, "a3", 0x77 if kind == "st" else init)
                if kind != "st":
                    put(cid, "a4", init)
                put("CK-TLS-04", "s5", [0, L(site) if kind == "ex" else L("w_" + t)])
    p.line("tls_n", [9, 8, 7, 6])
    for bit, on in ((1, 1), (2, 1), (1, 0), (2, 0), (4, 0)):                # neighbouring word; trigger written and disabled again
        a("li s6, 0", "la s1, tls_n", "mv a6, s1", "csrw %s, s1" % TDATA2, "li t1, 0x%x" % (0x60000040 | bit), "csrw %s, t1" % TDATA1)
        if not on:
            a("csrw %s, zero" % TDATA1)
        off = 4 if on else 0
        a("lw a0, %d(s1)" % off, "sw a0, %d(s1)" % off, "lw a1, 8(s1)", "fence rw, rw", "csrw %s, zero" % TDATA1)
        put("CK-TLS-05", "s6", 0); put("CK-TLS-05", "a0", 8 if on else 9)
    a("la t0, trap_m", "csrw mtvec, t0")
    p.end(0); p.end(1)
    for c in sorted(vals):
        p.check(c, "REQ-XL-003", "slots", values=vals[c])
    p.check("CK-TLS-06", "REQ-XL-003", "tohost", code=1)
