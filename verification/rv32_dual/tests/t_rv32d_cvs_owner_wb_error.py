"""
AI-GENERATED (Claude Opus 5.6, 2026-12-26) testcase source - candidate (R-117, R-231); engineer review pending (R-284).
Coverage-closure test: the need for it came from uncovered code; stimulus classes and every expected value come from the
RISC-V ISA specifications, the HDS and the independent models only (R-103). Not part of the approved vplan yet.

| Field | Content |
|---|---|
| Test ID and title | t_rv32d_cvs_owner_wb_error - Failed owner writeback (L1 to LLC) during a probe, a CBO and a FENCE.I |
| Priority and rationale | high; vplan rows 61-64 (REQ-MEM-017/016/018/012) were blocked for lack of a boundary stimulus |
| Requirements and features | REQ-MEM-012, REQ-MEM-016, REQ-MEM-017, REQ-MEM-018, REQ-ERR-001, REQ-ERR-003; features mesi_coherence, cbo_precise_fault, fence_i |
| DUT configuration and preconditions | CFG-RV32-2 (any timing profile), LLC 256 KiB, 4 ways, so that lines 64 KiB apart share one LLC set |
| Software flow | per line: the owner stores a word (line M in its L1); instruction fetches of 40 lines of the same LLC set remove the line from the LLC; hart 0 runs the operation that needs the owner writeback; it traps; the owner reads its data again; hart 0 repeats the operation, which now succeeds |
| Stimulus | the memory BFM answers the second read of the line (the LLC allocation for the owner writeback) with SLVERR or DECERR, so the writeback gets a non-OKAY B inside the cluster |
| Expected outcome | load and LR: cause 5; AMO, CBO.CLEAN, CBO.FLUSH: cause 7; FENCE.I: cause 24 with the physical line base in mtval; owner data kept; the retry returns the owner data; no ordinary fatal record |
| Defect/fault targeted | error lost, stale data given to the requester, dirty data dropped on ABORT, directory changed on ABORT, hang of the aborted context |
| Checker/oracle | evaluate_run kinds slots, axi_mem, axil_reads_eq, bfm_event; expected values from the HDS clauses |
| Reproducibility | deterministic; SEED and plusargs in tests/generated/t_rv32d_cvs_owner_wb_error/plusargs.txt |
| Waveform | N/A: outside the ten R-283 priority tests |

| Check ID | Requirement / clause | Expected observation |
|---|---|---|
| CK-OWE-01 | REQ-MEM-012 | load/LR/AMO of a peer-owned M line traps with cause 5/5/7, exact epc and mtval (B error: ABORT, no grant) |
| CK-OWE-02 | REQ-MEM-017 | CBO.CLEAN/FLUSH: cause 7 at the CBO, mtval = effective address |
| CK-OWE-03 | REQ-MEM-018 | FENCE.I: cause 24, epc = fence, mtval = physical line base |
| CK-OWE-04 | REQ-MEM-016 | the owner still reads its modified words after the failure |
| CK-OWE-05 | REQ-MEM-012 | the repeated operation succeeds and returns the owner data |
| CK-OWE-06 | REQ-MEM-016 | after the repeated CBO the external memory holds the owner data |
| CK-OWE-07 | REQ-ERR-003 | these precise errors do not fill the ordinary fatal record (HDS section 12) |
| CK-OWE-08 | REQ-ERR-001 | every injected read error was really delivered (stimulus proof) |
"""
TEST = 't_rv32d_cvs_owner_wb_error'
SEED = 1
KIND = 'cpu'

from rv32d_lib import L  # noqa: E402
from sweep_lib import Sweep  # noqa: E402

X, STEP, WAYS = 0x80200000, 0x40, 40                             # line k at X + 0x40*k; its LLC set repeats every 64 KiB
OPS = ["lw", "lw", "lr", "amo", "amo", "clean", "flush", "own_clean", "own_flush", "fencei"]


def build(p):
    import random
    rng = random.Random(p.seed)
    p.plusargs.update({"MEM_LAT": 12, "MEM_RDY": 85})                # the LLC victim way follows the clock: a fixed fetch period could spare one way
    s = Sweep(p)
    s.pmp_open()
    p.word("ogo", 0); p.line("ores", [0] * 4)
    n = 0

    def hand(value):                                             # hart 0 starts step 'value' of hart 1 and waits for its end
        p.flag_set(0, "ogo", value); p.flag_wait(0, "ogo", value + 1)

    def peer(value, lines):
        p.flag_wait(1, "ogo", value); p.asm(1, *lines); p.asm(1, "fence"); p.flag_set(1, "ogo", value + 1)

    for k, op in enumerate(OPS):
        a, d = X + STEP * k, 0x6B000000 + 0x111 * k
        own0 = op.startswith("own") or op == "fencei"
        p.mem_rules.append("ERR R %x %x 2 1 %d" % (a, a + 15, 2 + k % 2))
        st = ["li a1, 0x%x" % a, "li a2, 0x%x" % d, "sw a2, 4(a1)", "li a2, 0x%x" % (d ^ 0xFFFF), "sw a2, 12(a1)"]
        if own0:
            s.a(*st, "fence")
        else:
            peer(n + 1, st); hand(n + 1); n += 2
        for w in range(1, WAYS + 1):
            s.a("li t0, 0x%x" % (a + 0x10000 * w), "jalr ra, 0(t0)", *["nop"] * rng.randrange(8))
        s.a("li a1, 0x%x" % (a + 4), "li a4, 9")
        site = {"lw": "lw a3, 0(a1)", "lr": "lr.w a3, (a1)", "amo": "amoadd.w a3, a4, (a1)", "clean": "cbo.clean (a1)", "flush": "cbo.flush (a1)",
                "own_clean": "cbo.clean (a1)", "own_flush": "cbo.flush (a1)", "fencei": "fence.i"}[op]
        cid, req, code, tval = {"lw": ("CK-OWE-01", "REQ-MEM-012", 5, a + 4), "lr": ("CK-OWE-01", "REQ-MEM-012", 5, a + 4), "amo": ("CK-OWE-01", "REQ-MEM-012", 7, a + 4),
                                "fencei": ("CK-OWE-03", "REQ-MEM-018", 24, a)}.get(op, ("CK-OWE-02", "REQ-MEM-017", 7, a + 4))
        s.trap(cid, req, code, [site], tval=tval)
        rd = ["li a2, 0", "li a3, 0", "li a1, 0x%x" % a, "lw a2, 4(a1)", "lw a3, 12(a1)", "la a1, ores", "sw a2, 0(a1)", "sw a3, 4(a1)"]
        if own0:
            s.a("la s6, own_%d" % k, "li a2, 0", "li a3, 0", "li a1, 0x%x" % a, "lw a2, 4(a1)", "lw a3, 12(a1)", "own_%d:" % k)
        else:
            peer(n + 1, rd); hand(n + 1); n += 2
            s.a("la a1, ores", "lw a2, 0(a1)", "lw a3, 4(a1)")
        s.rec("CK-OWE-04", "REQ-MEM-016", "a2", d); s.rec("CK-OWE-04", "REQ-MEM-016", "a3", d ^ 0xFFFF)
        # the same operation again, now without an injected error
        s.a("la s6, again_%d" % k, "li a1, 0x%x" % (a + 4), "li a4, 9", "li a3, 0", site, "again_%d:" % k)
        if op in ("lw", "lr", "amo"):
            s.rec("CK-OWE-05", "REQ-MEM-012", "a3", d)
        s.a("la s6, after_%d" % k, "li a2, 0", "li a1, 0x%x" % (a + 4), "lw a2, 0(a1)", "after_%d:" % k)
        s.rec("CK-OWE-05", "REQ-MEM-012", "a2", d + 9 if op == "amo" else d)
        if "clean" in op or "flush" in op:
            p.dump.append((a, a + 15))
            p.check("CK-OWE-06%s" % "abcd"[OPS.index(op) - 5], "REQ-MEM-016", "mem_word", addr=a + 4, expect=d)
    recs = [0x4000, 0x4004, 0x4008, 0x400C]
    p.axil_block(0, 0x150, [p.axr(a) for a in recs])
    s.finish(); p.end(1)
    for w in range(1, WAYS + 1):                                   # 'ret' lines that only evict LLC ways
        for k in range(len(OPS)):
            p.data += [".org 0x%x" % (X + 0x10000 * w + STEP * k), ".word 0x00008067, 0x00008067, 0x00008067, 0x00008067"]
    p.check("CK-OWE-07", "REQ-ERR-003", "axil_reads_eq", which="last", values={str(a): 0 for a in recs})
    p.check("CK-OWE-08", "REQ-ERR-001", "bfm_event", port="mem", event="err_r", min=len(OPS))
    p.check("CK-OWE-09", "REQ-ERR-001", "tohost", code=1)
