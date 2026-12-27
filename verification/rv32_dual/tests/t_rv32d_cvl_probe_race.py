"""
AI-GENERATED (Claude Opus 5.6, 2026-12-26) testcase source - candidate (R-117, R-231); engineer review pending (R-284).
Coverage-closure test: the need for it came from uncovered code; stimulus classes and every expected value come from the
RISC-V ISA specifications, the RV32 HDS and the independent models only (R-103). Not part of the approved vplan yet.

| Field | Content |
|---|---|
| Test ID and title | t_rv32d_cvl_probe_race - Probes against misses, evictions, atomics and maintenance of the same lines |
| Priority and rationale | high; races of the coherence protocol in one L1 set |
| Requirements and features | REQ-MEM-001, REQ-MEM-006, REQ-MEM-015, REQ-MEM-018, REQ-MEM-020, REQ-IF-009; functions mesi_coherence, atomics, cbo_maintenance, fence_i |
| DUT configuration and preconditions | CFG-RV32-2 (any timing profile) |
| Software flow | both harts loop over a random sequence on 6 shared lines of one L1 set, mixed with stores to private lines of the same set. Word 0 of a shared line: AMOADD of both harts; word 1: stores of hart 0; word 2: stores of hart 1; word 3: LR/SC increment of both harts. CBO.CLEAN, CBO.FLUSH and FENCE.I run in between; loads follow FENCE.I at once |
| Stimulus | dense code in the I-cache; memory READY 70 percent, latency up to 20 |
| Expected outcome | exact atomic sums; two loads of one word in program order never go back (RVWMO, same-address load order); each hart reads its own last store |
| Defect/fault targeted | lost store or increment, two writers of one line, stale copy after a probe, eviction or maintenance, deadlock |
| Checker/oracle | evaluate_run kinds slots, sva, tohost; the race outcome itself is left open, only the allowed set is checked |
| Reproducibility | deterministic; SEED and plusargs in tests/generated/t_rv32d_cvl_probe_race/plusargs.txt |
| Waveform | N/A: outside the ten R-283 priority tests |

| Check ID | Requirement / clause | Expected observation |
|---|---|---|
| CK-PRR-01 | REQ-MEM-006 | AMOADD sum of every shared line is exact |
| CK-PRR-02 | REQ-IF-009 | LR/SC sum of every shared line is exact |
| CK-PRR-03 | REQ-MEM-001 | words of the other hart never go back to an older value |
| CK-PRR-04 | REQ-MEM-001 | own words read back the last own store |
| CK-PRR-05 | REQ-MEM-008 | final value of the single-writer words, read by both harts |
| CK-PRR-06 | REQ-MEM-008 | private lines under replacement keep their data |
| CK-PRR-07 | REQ-MEM-020 | both harts finish within the budget |
| CK-PRR-08 | PROTO-AXI4-A3.2 | no handshake violation on the memory port |
"""
TEST = 't_rv32d_cvl_probe_race'
SEED = 1
KIND = 'cpu'

from rv32d_lib import SLOT

SH = ["a1", "a2", "a3", "a4", "a5", "a6"]            # shared lines
PV = ["s0", "s1", "s3", "s4", "s5"]                  # private lines of the same set
ROUNDS, OPS = 60, 90
SBASE, PBASE = 0x80700040, 0x80720040                # 4 KiB steps: one L1 set


def build(p):
    import random
    rng = random.Random(500 + p.seed)
    p.plusargs.update({"MEM_RDY": 70, "MEM_LAT": 20, "TIMEOUT_CYCLES": 1500000})
    p.word("pgo", 0)
    amo, sc = [0] * 6, [0] * 6
    last = {}                                         # (hart, line) -> offset of the last own store of a round
    plast = {}
    for h in (0, 1):
        a = lambda *l: p.asm(h, *l)
        for i, r in enumerate(SH):
            a("li %s, 0x%x" % (r, SBASE + 0x1000 * i))
        for i, r in enumerate(PV):
            a("li %s, 0x%x" % (r, PBASE + 0x8000 * h + 0x1000 * i))
        a("li s8, 0", "li s9, 0", "li tp, 0", "li ra, %d" % ROUNDS, "li s2, 0x10000", "li s6, 1")   # s8, s9, tp: error counts
        p.flag_set(h, "pgo", 1) if h else p.flag_wait(h, "pgo", 1)
        top, cur, pcur = "prtop%d" % h, {}, {}
        a("%s:" % top)

        def wrong(cond, reg):                         # count an error when cond holds
            l = p.label("prk")
            a("%s, %s" % (cond, l), "addi %s, %s, 1" % (reg, reg), "%s:" % l)
        for n in range(OPS):
            i, k = rng.randrange(6), rng.random()
            r, own, peer = SH[i], 4 + 4 * h, 8 - 4 * h
            if k < 0.14:
                a("amoadd.w zero, s6, (%s)" % r); amo[i] += ROUNDS
            elif k < 0.22:
                l = p.label("prl")
                a("addi t3, %s, 12" % r, "%s:" % l, "lr.w t0, (t3)", "addi t0, t0, 1", "sc.w t1, t0, (t3)", "bnez t1, %s" % l); sc[i] += ROUNDS
            elif k < 0.44:
                cur[i] = n + 1
                a("addi t0, s2, %d" % (n + 1), "sw t0, %d(%s)" % (own, r))
            elif k < 0.62:                            # same-address load pair
                a("lw t0, %d(%s)" % (peer, r), "lw t1, %d(%s)" % (peer, r)); wrong("bgeu t1, t0", "s8")
            elif k < 0.70 and i in cur:
                a("lw t0, %d(%s)" % (own, r), "addi t1, s2, %d" % cur[i]); wrong("beq t0, t1", "s9")
            elif k < 0.86:
                j = rng.randrange(5)
                if j in pcur and rng.random() < 0.4:
                    a("lw t0, 4(%s)" % PV[j], "addi t1, s2, %d" % pcur[j]); wrong("beq t0, t1", "tp")
                else:
                    pcur[j] = n + 1
                    a("addi t0, s2, %d" % (n + 1), "sw t0, 4(%s)" % PV[j])
            elif k < 0.95:
                a("%s (%s)" % (rng.choice(("cbo.clean", "cbo.flush")), rng.choice((r, r, PV[rng.randrange(5)]))))
            else:
                j = rng.randrange(6)
                a("sw t0, 8(%s)" % PV[0], "fence.i", "lw t0, %d(%s)" % (peer, SH[j]), "lw t1, %d(%s)" % (peer, SH[j])); wrong("bgeu t1, t0", "s8")
        for i, v in cur.items():
            last[(h, i)] = v
        for j, v in pcur.items():
            plast[(h, j)] = v
        a("addi s2, s2, 256", "addi ra, ra, -1", "beqz ra, %s_e" % top, "j %s" % top, "%s_e:" % top, "fence")
        p.store_slot(h, "s8", "back"); p.store_slot(h, "s9", "own"); p.store_slot(h, "tp", "priv")
    p.flag_set(1, "pgo", 2); p.flag_wait(0, "pgo", 2); p.flag_set(0, "pgo", 3); p.flag_wait(1, "pgo", 3)
    end = 0x10000 + 256 * (ROUNDS - 1)
    f5, f6 = {}, {}
    for h in (0, 1):
        for i, r in enumerate(SH):
            for w in range(4):
                p.asm(h, "lw t0, %d(%s)" % (4 * w, r)); p.store_slot(h, "t0", "f%d_%d" % (i, w))
            for q in (0, 1):
                f5[str(SLOT(p, h, "f%d_%d" % (i, 1 + q)))] = end + last[(q, i)] if (q, i) in last else 0
        for j, r in enumerate(PV):
            p.asm(h, "lw t0, 4(%s)" % r); p.store_slot(h, "t0", "p%d" % j)
            f6[str(SLOT(p, h, "p%d" % j))] = end + plast[(h, j)] if (h, j) in plast else 0
        f6[str(SLOT(p, h, "priv"))] = 0
        p.end(h)
    both = lambda nm, v: {str(SLOT(p, h, nm % i)): v[i] for h in (0, 1) for i in range(6)}
    p.check("CK-PRR-01", "REQ-MEM-006", "slots", values=both("f%d_0", amo))
    p.check("CK-PRR-02", "REQ-IF-009", "slots", values=both("f%d_3", sc))
    p.check("CK-PRR-03", "REQ-MEM-001", "slots", values={str(SLOT(p, h, "back")): 0 for h in (0, 1)})
    p.check("CK-PRR-04", "REQ-MEM-001", "slots", values={str(SLOT(p, h, "own")): 0 for h in (0, 1)})
    p.check("CK-PRR-05", "REQ-MEM-008", "slots", values=f5)
    p.check("CK-PRR-06", "REQ-MEM-008", "slots", values=f6)
    p.check("CK-PRR-07", "REQ-MEM-020", "tohost", code=1)
    p.check("CK-PRR-08", "PROTO-AXI4-A3.2", "sva", id="a_axi_mem_stable")
