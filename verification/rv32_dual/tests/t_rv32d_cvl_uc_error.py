"""
AI-GENERATED (Claude Opus 5.6, 2026-12-26) testcase source - candidate (R-117, R-231); engineer review pending (R-284).
Coverage-closure test: the need for it came from uncovered code; stimulus classes and every expected value come from the
RISC-V ISA specifications, the RV32 HDS and the independent models only (R-103). Not part of the approved vplan yet.

| Field | Content |
|---|---|
| Test ID and title | t_rv32d_cvl_uc_error - Error responses to uncached LR, SC and load in region 3 |
| Priority and rationale | high; error exit of the uncached path |
| Requirements and features | REQ-ERR-001, REQ-IF-009, REQ-XL-012; functions atomics, region_table, axi_error |
| DUT configuration and preconditions | CFG-RV32-2 (any timing profile) |
| Software flow | hart 0, per word: write a known value, run the access that gets the error, run an SC after a failed LR, repeat the access, read the word. Hart 1 runs AMOADD on its own uncached word and cached loads at the same time |
| Stimulus | SLVERR and DECERR on the first R or B response of each word |
| Expected outcome | load: cause 5; SC: cause 7; LR: cause 5 or 7 (HDS 14.6); exact epc and tval; an SC without a valid reservation fails and does not write; the repeated access works; the other hart sees no error |
| Defect/fault targeted | reservation made by a failed LR, error lost or sent to the other hart, uncached unit stuck after an error |
| Checker/oracle | evaluate_run kinds slots, bfm_event, sva, tohost |
| Reproducibility | deterministic; SEED and plusargs in tests/generated/t_rv32d_cvl_uc_error/plusargs.txt |
| Waveform | N/A: outside the ten R-283 priority tests |

| Check ID | Requirement / clause | Expected observation |
|---|---|---|
| CK-UCE-01 | REQ-ERR-001 | uncached LR.W with an R error: one precise access fault |
| CK-UCE-02 | REQ-IF-009 | SC.W after the failed LR.W returns nonzero and does not change the word |
| CK-UCE-03 | REQ-IF-009 | repeated LR/SC pair succeeds and writes |
| CK-UCE-04 | REQ-ERR-001 | load and SC with an error response: precise fault, cause 5 or 7 |
| CK-UCE-05 | REQ-IF-009 | AMO and repeated load return the values of the A-extension model |
| CK-UCE-06 | REQ-ERR-001 | the other hart: exact atomic sum, no trap |
| CK-UCE-07 | REQ-ERR-001 | the errors were really injected |
| CK-UCE-08 | PROTO-AXI4-A3.2 | no handshake violation on the memory port |
"""
TEST = 't_rv32d_cvl_uc_error'
SEED = 1
KIND = 'cpu'

from sweep_lib import Sweep

B = 0x40002000


def build(p):
    p.plusargs.update({"MEM_RDY": 60, "TIMEOUT_CYCLES": 1000000})
    s = Sweep(p); s.pmp_open()
    p.word("ugo", 0)
    p.flag_set(0, "ugo", 1)
    def init(ad, v):
        s.a("li a1, 0x%x" % ad, "li a2, 0x%x" % v, "sw a2, 0(a1)", "fence")
    def rd(cid, req, ad, v):
        s.a("li a1, 0x%x" % ad, "lw a3, 0(a1)"); s.rec(cid, req, "a3", v)
    def pair(cid, ad, old, new):                         # LR/SC until the SC succeeds; an SC may fail spuriously
        l = p.label("uls")
        s.a("li a1, 0x%x" % ad, "li a2, 0x%x" % new, "%s:" % l, "lr.w a3, (a1)", "sc.w a4, a2, (a1)", "bnez a4, %s" % l)
        s.rec(cid, "REQ-IF-009", "a3", old); rd(cid, "REQ-IF-009", ad, new)
    for i, resp in enumerate((2, 3, 2, 3)):
        a = B + 0x100 * i
        v = 0x1000 * (i + 1)
        p.mem_rules.append("ERR R %x %x 1 1 %d" % (a + 16, a + 19, resp))
        # word 0x10: LR
        ad = a + 16; init(ad, v)
        x = s.trap("CK-UCE-01", "REQ-ERR-001", [5, 7], ["lr.w a3, (a1)"], pre=["li a1, 0x%x" % ad])
        s.expect("CK-UCE-01", "REQ-ERR-001", x + 12, 1); s.expect("CK-UCE-01", "REQ-ERR-001", x + 4, ad)
        s.a("li a1, 0x%x" % ad, "li a2, 0x7777", "sc.w a3, a2, (a1)", "snez a3, a3"); s.rec("CK-UCE-02", "REQ-IF-009", "a3", 1)
        rd("CK-UCE-02", "REQ-IF-009", ad, v)
        pair("CK-UCE-03", ad, v, v + 5)
        # word 0x20: load
        ad = a + 32; init(ad, v + 1)
        p.mem_rules.append("ERR R %x %x 1 1 %d" % (ad, ad + 3, resp))
        s.trap("CK-UCE-04", "REQ-ERR-001", 5, ["lw a3, 0(a1)"], tval=ad, pre=["li a1, 0x%x" % ad])
        rd("CK-UCE-05", "REQ-IF-009", ad, v + 1)
        # word 0x30: SC (second B response of the word)
        ad = a + 48; init(ad, v + 2)
        p.mem_rules.append("ERR B %x %x 2 1 %d" % (ad, ad + 3, resp))
        s.trap("CK-UCE-04", "REQ-ERR-001", 7, ["lr.w a3, (a1)", "sc.w a4, a2, (a1)"], tval=ad, pre=["li a1, 0x%x" % ad, "li a2, 0x%x" % (v + 3)])
        init(ad, v + 2)                                  # the value after a failed write is not defined
        pair("CK-UCE-03", ad, v + 2, v + 9)
        # word 0x40: AMO (the memory BFM sends no R beat with a B error of an atomic, so no error is injected here)
        ad = a + 64
        init(ad, v + 4)
        s.a("li a1, 0x%x" % ad, "li a2, 3", "amoadd.w a3, a2, (a1)"); s.rec("CK-UCE-05", "REQ-IF-009", "a3", v + 4)
        rd("CK-UCE-05", "REQ-IF-009", ad, v + 7)
    p.flag_wait(0, "ugo", 2)
    rd("CK-UCE-06", "REQ-ERR-001", B + 0x800, 300)
    p.flag_wait(1, "ugo", 1)
    p.asm(1, "li a1, 0x%x" % (B + 0x800), "li a2, 1", "li a3, 300", "li a5, 0x80700000", "ucl:", "amoadd.w a4, a2, (a1)", "lw a6, 0(a5)", "addi a5, a5, 16", "addi a3, a3, -1", "bnez a3, ucl", "fence")
    p.flag_set(1, "ugo", 2)
    p.check("CK-UCE-06b", "REQ-ERR-001", "traps", hart=1, expected=[], match="subset")
    p.check("CK-UCE-07", "REQ-ERR-001", "bfm_event", port="mem", event="err_r", min=8)
    p.check("CK-UCE-07b", "REQ-ERR-001", "bfm_event", port="mem", event="err_b", min=4)
    p.check("CK-UCE-08", "PROTO-AXI4-A3.2", "sva", id="a_axi_mem_stable")
    s.finish(); p.end(1)
