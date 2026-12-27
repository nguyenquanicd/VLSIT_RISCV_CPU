"""
AI-GENERATED (Claude Opus 5.6, 2026-12-26) testcase source - candidate (R-117, R-231); engineer review pending (R-284).
Coverage-closure test: the need for it came from uncovered code; stimulus classes and every expected value come from the
RISC-V ISA specifications, the HDS and the independent models only (R-103). Not part of the approved vplan yet.

| Field | Content |
|---|---|
| Test ID and title | t_rv32d_cvs_miss_burst_flush - Bursts of misses from both harts, slow memory, and LLC way flushes under traffic |
| Priority and rationale | high; fills the transaction table, the miss path and the LLC input together |
| Requirements and features | REQ-MEM-001, REQ-MEM-004, REQ-MEM-010, REQ-MEM-019, REQ-IF-010, PROTO-AXI4-A3.2, PROTO-AXI4-A6; features mesi_coherence, dir_replacement, llc_service |
| DUT configuration and preconditions | CFG-RV32-2 (any timing profile), LLC 256 KiB, 4 ways; directory 8 ways |
| Software flow | both harts run rounds: 8 stores in a row to 8 different directory sets, then loads, AMOs and CBOs; each word has one writer; every load of an own word is compared; meanwhile the AXI4-Lite manager starts LLC flushes (cfg_flush, commit_cfg) of single ways and of all ways; after a barrier both harts compare every word |
| Stimulus | 10 lines per set, 64 KiB apart (same L1, directory and LLC set), 8 sets in 4 banks; memory READY 40 percent and latency up to 60 |
| Expected outcome | no lost or stale word, no trap, no hang; the AXI rules hold; both harts end |
| Defect/fault targeted | transaction slot exhaustion, victim child without a slot, request dropped while the LLC input is isolated, dirty data lost by a way flush |
| Checker/oracle | evaluate_run kinds slots, axi_mem, axil, sva, tohost; expected values computed by the generator |
| Reproducibility | deterministic; SEED and plusargs in tests/generated/t_rv32d_cvs_miss_burst_flush/plusargs.txt |
| Waveform | N/A: outside the ten R-283 priority tests |

| Check ID | Requirement / clause | Expected observation |
|---|---|---|
| CK-MBF-01 | REQ-MEM-010 | hart 0: own words during the run (0 mismatches) |
| CK-MBF-02 | REQ-MEM-010 | hart 1: own words during the run (0 mismatches) |
| CK-MBF-03 | REQ-MEM-001 | hart 0 reads the final value of every word |
| CK-MBF-04 | REQ-MEM-001 | hart 1 reads the final value of every word |
| CK-MBF-05 | REQ-MEM-004 | after a final flush of all LLC ways the external memory holds the words flushed by CBO |
| CK-MBF-06 | REQ-IF-010 | every service access gets one response with stable channels |
| CK-MBF-07 | PROTO-AXI4-A6 | every memory transaction completes with a matching ID |
| CK-MBF-08 | PROTO-AXI4-A3.2 | VALID and payload stay stable until READY |
| CK-MBF-09 | REQ-MEM-019 | both harts end (no hang) |
"""
TEST = 't_rv32d_cvs_miss_burst_flush'
SEED = 1
KIND = 'cpu'

from sweep_lib import Sweep  # noqa: E402

BASE, STRIDE, WAYS, ROUNDS = 0x80600000, 0x10000, 10, 45
SETS = [0x00, 0x10, 0x20, 0x30, 0x40, 0x50, 0x60, 0x70]          # two directory sets in each of the four banks


def build(p):
    import random
    rng = random.Random(4000 + p.seed)
    p.plusargs.update({"MEM_RDY": 40, "MEM_LAT": 60, "TIMEOUT_CYCLES": 6000000})
    s = Sweep(p)
    s.pmp_open()
    p.word("mgo", 0); p.line("merr", [0] * 4)
    val = {BASE + STRIDE * w + o + 4 * k: 0 for w in range(WAYS) for o in SETS for k in range(4)}

    def compare(h, reg, exp):
        ok = p.label("mok")
        p.asm(h, "li a3, 0x%x" % exp, "beq %s, a3, %s" % (reg, ok), "addi s9, s9, 1", "%s:" % ok)
    p.asm(0, "li s9, 0", "la s6, mtrap", "li s5, 0"); p.asm(1, "li s9, 0")
    # the service script runs beside the traffic; it starts when hart 0 raises checkpoint 0x180
    f = []
    for way in (0x1, 0x4, 0xF, 0x2, 0x8, 0xF):
        f += [p.axw(0x5008, way), p.axw(0x5010, 1), "WAIT 9000", p.axr(0x5008)]
    p.axil += ["WAITCK 180"] + f
    p.ckpt(0, 0x180)
    for h in (0, 1):
        for _ in range(ROUNDS):
            burst = [(BASE + STRIDE * rng.randrange(WAYS) + o + 4 * (h + rng.choice((0, 2))), rng.getrandbits(31)) for o in rng.sample(SETS, 8)]
            for i, (a, v) in enumerate(burst):                    # addresses and data first, so that the stores follow each other directly
                p.asm(h, "li x%d, 0x%x" % ((10, 11, 12, 14, 15, 16, 17, 18)[i], a))
            p.asm(h, "li a3, 0x%x" % burst[0][1])
            for i, (a, v) in enumerate(burst):
                val[a] = burst[0][1]
                p.asm(h, "sw a3, 0(x%d)" % (10, 11, 12, 14, 15, 16, 17, 18)[i])
            for _ in range(3):
                a = rng.choice([x for x in val if (x >> 2) & 1 == h]); k = rng.random()
                p.asm(h, "li a1, 0x%x" % a)
                if k < 0.6:
                    p.asm(h, "lw a2, 0(a1)"); compare(h, "a2", val[a])
                elif k < 0.85:
                    d = rng.getrandbits(16)
                    p.asm(h, "li a4, 0x%x" % d, "amoadd.w a2, a4, (a1)"); compare(h, "a2", val[a]); val[a] = (val[a] + d) & 0xFFFFFFFF
                else:
                    p.asm(h, rng.choice(("cbo.flush (a1)", "cbo.clean (a1)")))
            if rng.random() < 0.4:                                 # eight loads in a row (results compared afterwards)
                ld = [rng.choice([x for x in val if (x >> 2) & 1 == h and (x & 0x70) == o]) for o in rng.sample(SETS, 6)]
                for i, a in enumerate(ld):
                    p.asm(h, "li x%d, 0x%x" % (10 + i + (i > 2), a))
                for i in range(6):
                    p.asm(h, "lw x%d, 0(x%d)" % ((10 + i + (i > 2),) * 2))
                for i, a in enumerate(ld):
                    compare(h, "x%d" % (10 + i + (i > 2)), val[a])
    p.asm(1, "fence"); p.flag_set(1, "mgo", 1); p.flag_wait(0, "mgo", 1); p.asm(0, "mv s4, s9", "li s9, 0", "fence")
    p.asm(1, "la a1, merr", "sw s9, 0(a1)", "li s9, 0", "fence"); p.flag_set(0, "mgo", 2); p.flag_wait(1, "mgo", 2)
    for h in (0, 1):
        for a in sorted(val):
            p.asm(h, "li a1, 0x%x" % a, "lw a2, 0(a1)"); compare(h, "a2", val[a])
    p.asm(1, "la a1, merr", "sw s9, 4(a1)", "fence"); p.flag_set(1, "mgo", 3); p.flag_wait(0, "mgo", 3)
    p.wait_axil_ops(0, len(p.axil))
    s.rec("CK-MBF-01", "REQ-MEM-010", "s4", 0); s.rec("CK-MBF-03", "REQ-MEM-001", "s9", 0)
    s.a("la a1, merr", "lw a2, 0(a1)", "lw a3, 4(a1)")
    s.rec("CK-MBF-02", "REQ-MEM-010", "a2", 0); s.rec("CK-MBF-04", "REQ-MEM-001", "a3", 0)
    pub = [BASE + STRIDE * w + o for w in (0, 5, 9) for o in SETS]
    for a in pub:
        s.a("li a1, 0x%x" % a, "cbo.flush (a1)")
        p.dump.append((a, a + 15))
    s.a("fence")
    p.check("CK-MBF-05", "REQ-MEM-004", "slots", values={str(a + 4 * k): val[a + 4 * k] for a in pub for k in range(4)})
    s.finish(); p.end(1)
    # an unexpected trap of hart 0 ends the test: cause, tval and epc are reported as checkpoints, the result records stay 0
    s.a("mtrap:", "lui t6, 0x10000", "csrr t5, mcause", "sw t5, 0x200(t6)", "csrr t5, mtval", "sw t5, 0x200(t6)", "csrr t5, mepc", "sw t5, 0x200(t6)", "li a0, 13", "j test_end")
    p.check("CK-MBF-06", "REQ-IF-010", "axil", csr_model=False)
    p.check("CK-MBF-07", "PROTO-AXI4-A6", "axi_mem", rules=[{"kind": "structural", "window": [None, None], "complete": True}])
    p.check("CK-MBF-08", "PROTO-AXI4-A3.2", "sva", id="a_axi_mem_stable", need_cover=False)
    p.check("CK-MBF-09", "REQ-MEM-019", "tohost", code=1)
