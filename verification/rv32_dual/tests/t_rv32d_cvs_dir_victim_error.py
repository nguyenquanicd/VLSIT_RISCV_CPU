"""
AI-GENERATED (Claude Opus 5.6, 2026-12-26) testcase source - candidate (R-117, R-231); engineer review pending (R-284).
Coverage-closure test: the need for it came from uncovered code; stimulus classes and every expected value come from the
RISC-V ISA specifications, the HDS and the independent models only (R-103). Not part of the approved vplan yet.

| Field | Content |
|---|---|
| Test ID and title | t_rv32d_cvs_dir_victim_error - Directory replacement whose dirty victim cannot be written back |
| Priority and rationale | high; the abort of a victim child and the error return to its parent have no other test |
| Requirements and features | REQ-MEM-009, REQ-MEM-010, REQ-MEM-012, REQ-MEM-013, REQ-MEM-014, REQ-ERR-001, REQ-ERR-003; features mesi_coherence, dir_replacement |
| DUT configuration and preconditions | CFG-RV32-2 (any timing profile); directory 8 ways, one set repeats every 8 KiB; fresh directory sets after reset |
| Software flow | per set: hart 1 stores to line V (first line of the set); hart 0 loads 7 more lines of the set (set full, REQ-MEM-014 selects the way of V next); hart 0 evicts V from the LLC with instruction fetches 64 KiB apart (they use no directory entry); hart 0 accesses a 9th line, which needs V to be written back; the memory returns an error for the LLC allocation of this writeback |
| Stimulus | 8 sets, two in each bank; 9th access is lw, lr.w, amoadd.w; SLVERR and DECERR; then the same access again without an error |
| Expected outcome | the 9th access traps once (5 for lw and lr, 7 for AMO) with its own address; hart 1 keeps its data; the repeated access succeeds; V is correct in both harts; no fatal record |
| Defect/fault targeted | error of the child lost or given to a wrong parent, victim entry removed without a writeback, dirty data lost, reservation not released after the abort |
| Checker/oracle | evaluate_run kinds slots, axil_reads_eq, bfm_event, sva, tohost; expected values computed by the generator |
| Reproducibility | deterministic; SEED and plusargs in tests/generated/t_rv32d_cvs_dir_victim_error/plusargs.txt |
| Waveform | N/A: outside the ten R-283 priority tests |

| Check ID | Requirement / clause | Expected observation |
|---|---|---|
| CK-DVE-01 | REQ-MEM-012 | the access that needs the failed victim writeback traps once: cause 5 or 7, mtval = its address, mepc = its pc |
| CK-DVE-02 | REQ-MEM-013 | after the abort hart 1 reads its own stored words |
| CK-DVE-03 | REQ-MEM-010 | the repeated access succeeds and returns the memory word |
| CK-DVE-04 | REQ-MEM-010 | after the successful replacement both harts read the stored words of V |
| CK-DVE-05 | REQ-MEM-014 | the 7 other lines of the set still read correctly after the abort |
| CK-DVE-06 | REQ-ERR-003 | the fatal record stays empty (precise error, no ordinary eviction failure) |
| CK-DVE-07 | REQ-ERR-001 | one memory error was returned per set |
| CK-DVE-08 | PROTO-AXI4-A3.2 | VALID and payload stay stable until READY |
| CK-DVE-09 | REQ-MEM-009 | both harts end (no context stays locked) |
"""
TEST = 't_rv32d_cvs_dir_victim_error'
SEED = 1
KIND = 'cpu'

from sweep_lib import Sweep  # noqa: E402

V0, STEP, SETS, WAYS = 0x80201800, 0x50, 8, 40                        # set k at V0 + 0x50*k: bank k mod 4, all sets different
RET = 0x100000
OPS = ["lw", "lr", "amo"]


def build(p):
    import random
    rng = random.Random(9000 + p.seed)
    p.plusargs.update({"MEM_LAT": 12, "MEM_RDY": 85, "TIMEOUT_CYCLES": 3000000})
    s = Sweep(p)
    s.pmp_open()
    p.word("vgo", 0); p.line("vres", [0] * 4)
    n, blk = 0, []

    def peer(lines):                                              # one step of hart 1; hart 0 waits for its end
        nonlocal n
        p.flag_wait(1, "vgo", n + 1); p.asm(1, *lines); p.asm(1, "fence"); p.flag_set(1, "vgo", n + 2)
        p.flag_set(0, "vgo", n + 1); p.flag_wait(0, "vgo", n + 2); n += 2

    for k in range(SETS):
        v, d, op = V0 + STEP * k, 0x71000000 + 0x1111 * k, OPS[k % 3]
        way = [v + 0x2000 * i for i in range(1, 8)]
        new = v + 0x12000
        for j, a in enumerate(way + [new]):
            blk.append((a, "0x%x, 0x%x, 0, 0" % (0xA0000000 + 256 * k + j, 0xB0000000 + 256 * k + j)))
        blk += [(v + RET + 0x10000 * w, ", ".join(["0x00008067"] * 4)) for w in range(1, WAYS + 1)]
        p.mem_rules.append("ERR R %x %x 2 1 %d" % (v, v + 15, 2 + k % 2))
        peer(["li a1, 0x%x" % v, "li a2, 0x%x" % d, "sw a2, 0(a1)", "li a2, 0x%x" % (d ^ 0xFFFF), "sw a2, 8(a1)"])
        for a in way:
            s.a("li a1, 0x%x" % a, "lw a2, 0(a1)", "add a3, a2, a2", "fence")
        for w in range(1, WAYS + 1):
            s.a("li t0, 0x%x" % (v + RET + 0x10000 * w), "jalr ra, 0(t0)", *["nop"] * rng.randrange(8))
        site = {"lw": "lw a3, 0(a1)", "lr": "lr.w a3, (a1)", "amo": "amoadd.w a3, a4, (a1)"}[op]
        s.trap("CK-DVE-01", "REQ-MEM-012", 7 if op == "amo" else 5, [site], tval=new, pre=["li a1, 0x%x" % new, "li a4, 9"])
        rd = ["li a2, 0", "li a3, 0", "li a1, 0x%x" % v, "lw a2, 0(a1)", "lw a3, 8(a1)", "la a1, vres", "sw a2, 0(a1)", "sw a3, 4(a1)"]
        peer(rd)
        s.a("la a1, vres", "lw a2, 0(a1)", "lw a3, 4(a1)")
        s.rec("CK-DVE-02", "REQ-MEM-013", "a2", d); s.rec("CK-DVE-02", "REQ-MEM-013", "a3", d ^ 0xFFFF)
        for j, a in enumerate(way):
            s.a("li a1, 0x%x" % a, "lw a2, 4(a1)")
            s.rec("CK-DVE-05", "REQ-MEM-014", "a2", 0xB0000000 + 256 * k + j)
        s.a("la s6, again_%d" % k, "li a1, 0x%x" % new, "li a4, 9", "li a3, 0", site, "again_%d:" % k)
        s.rec("CK-DVE-03", "REQ-MEM-010", "a3", 0xA0000000 + 256 * k + 7)
        s.a("la s6, own_%d" % k, "li a2, 0", "li a3, 0", "li a1, 0x%x" % v, "lw a2, 0(a1)", "lw a3, 8(a1)", "own_%d:" % k)
        s.rec("CK-DVE-04", "REQ-MEM-010", "a2", d); s.rec("CK-DVE-04", "REQ-MEM-010", "a3", d ^ 0xFFFF)
        peer(rd)
        s.a("la a1, vres", "lw a2, 0(a1)", "lw a3, 4(a1)")
        s.rec("CK-DVE-04", "REQ-MEM-010", "a2", d); s.rec("CK-DVE-04", "REQ-MEM-010", "a3", d ^ 0xFFFF)
    recs = [0x4000, 0x4004, 0x4008, 0x400C]
    p.axil_block(0, 0x150, [p.axr(a) for a in recs])
    s.finish(); p.end(1)
    for a, t in sorted(blk):
        p.data += [".org 0x%x" % a, ".word " + t]
    p.check("CK-DVE-06", "REQ-ERR-003", "axil_reads_eq", which="last", values={str(a): 0 for a in recs})
    p.check("CK-DVE-07", "REQ-ERR-001", "bfm_event", port="mem", event="err_r", min=SETS)
    p.check("CK-DVE-08", "PROTO-AXI4-A3.2", "sva", id="a_axi_mem_stable", need_cover=False)
    p.check("CK-DVE-09", "REQ-MEM-009", "tohost", code=1)
