"""
AI-GENERATED (Claude Opus 5.6, 2026-12-26) testcase source - candidate (R-117, R-231); engineer review pending (R-284).
Coverage-closure test: the need for it came from uncovered code; stimulus classes and every expected value come from the
RISC-V ISA specifications, the HDS and the independent models only (R-103). Not part of the approved vplan yet.

| Field | Content |
|---|---|
| Test ID and title | t_rv32d_cvs_fencei_race - FENCE.I of both harts while the other hart takes the same dirty lines |
| Priority and rationale | medium; fencei_smc cleans lines that no other hart wants, so a line never changes its owner during the walk |
| Requirements and features | REQ-MEM-001, REQ-MEM-007, REQ-MEM-018, PROTO-AXI4-A3.2, PROTO-AXI4-A6; features mesi_coherence, fencei |
| DUT configuration and preconditions | CFG-RV32-2 (any timing profile), DcacheFlushOnFenceI=1 |
| Software flow | rounds: barrier; each hart patches its own two-instruction function (word 0 of a shared line) and stores its own words in 8 shared lines, the harts in opposite order; fence.i at different distances; the function is called; own words are compared |
| Stimulus | 48 rounds; 0 to 30 filler instructions before fence.i; the other hart also writes word 2 of the line that holds the function |
| Expected outcome | each call returns the value patched before the fence.i of the same hart; no own word is lost or stale; no trap; both harts end |
| Defect/fault targeted | line that lost its owner during the fence walk is written back with old data or keeps the walk waiting; stale instruction after fence.i |
| Checker/oracle | evaluate_run kinds slots, axi_mem, sva, tohost; expected values computed by the generator |
| Reproducibility | deterministic; SEED and plusargs in tests/generated/t_rv32d_cvs_fencei_race/plusargs.txt |
| Waveform | N/A: outside the ten R-283 priority tests |

| Check ID | Requirement / clause | Expected observation |
|---|---|---|
| CK-FIR-01 | REQ-MEM-018 | hart 0 executes its newest function after its fence.i (0 mismatches) |
| CK-FIR-02 | REQ-MEM-018 | hart 1 executes its newest function after its fence.i (0 mismatches) |
| CK-FIR-03 | REQ-MEM-001 | hart 0: own words during the run (0 mismatches) |
| CK-FIR-04 | REQ-MEM-001 | hart 1: own words during the run (0 mismatches) |
| CK-FIR-05 | REQ-MEM-001 | hart 0 reads the final value of every word of both harts |
| CK-FIR-06 | PROTO-AXI4-A6 | every memory transaction completes with a matching ID |
| CK-FIR-07 | PROTO-AXI4-A3.2 | VALID and payload stay stable until READY |
| CK-FIR-08 | REQ-MEM-018 | both harts end (the walk never waits forever) |
"""
TEST = 't_rv32d_cvs_fencei_race'
SEED = 1
KIND = 'cpu'

from sweep_lib import Sweep  # noqa: E402

X, F, LINES, ROUNDS = 0x80201000, 0x80203000, 8, 48                     # shared data lines; F + 0x40*h: function of hart h


def build(p):
    import random
    rng = random.Random(5000 + p.seed)
    p.plusargs.update({"MEM_LAT": 10, "MEM_RDY": 80, "TIMEOUT_CYCLES": 4000000})
    s = Sweep(p)
    s.pmp_open()
    p.word("fgo", 0); p.line("ferr", [0] * 4)
    val = {}
    p.asm(0, "la s6, ftrap", "li s5, 0")

    def compare(h, cnt, reg, exp):
        ok = p.label("fok")
        p.asm(h, "li a3, 0x%x" % exp, "beq %s, a3, %s" % (reg, ok), "addi %s, %s, 1" % (cnt, cnt), "%s:" % ok)
    for h in (0, 1):
        p.asm(h, "li s9, 0", "li s4, 0", "li a5, 0x%x" % (F + 0x40 * h), "li a6, 0x%x" % (F + 0x40 * (1 - h)), "li a4, 0x%x" % X,
              "li t0, 0x00008067", "sw t0, 4(a5)")
    for r in range(ROUNDS):
        p.flag_set(1, "fgo", 2 * r + 1); p.flag_wait(0, "fgo", 2 * r + 1); p.flag_set(0, "fgo", 2 * r + 2); p.flag_wait(1, "fgo", 2 * r + 2)
        for h in (0, 1):
            imm, w, d = rng.randrange(1, 2047), h + 2 * rng.randrange(2), rng.getrandbits(31)
            order = list(range(LINES)) if h == 0 else list(range(LINES))[::-1]
            cut = rng.randrange(LINES + 1)                            # the stores after 'cut' follow the fence.i
            p.asm(h, "li a2, 0x%x" % d, "li a1, 0x%x" % ((imm << 20) | 0x513), "sw a1, 0(a5)")
            for i, l in enumerate(order):
                if i == cut:
                    p.asm(h, *["nop"] * rng.randrange(31)); p.asm(h, "fence.i", "jalr ra, 0(a5)", "mv a7, a0")
                p.asm(h, "sw a2, %d(a4)" % (16 * l + 4 * w))
                val[X + 16 * l + 4 * w] = d
            if cut == LINES:
                p.asm(h, *["nop"] * rng.randrange(31)); p.asm(h, "fence.i", "jalr ra, 0(a5)", "mv a7, a0")
            p.asm(h, "sw a2, 8(a6)"); val[F + 0x40 * (1 - h) + 8] = d    # word 2 of the line of the other hart's function
            compare(h, "s9", "a7", imm)
            for l in rng.sample(range(LINES), 3):
                p.asm(h, "lw a7, %d(a4)" % (16 * l + 4 * w)); compare(h, "s4", "a7", d)
    p.asm(1, "la a1, ferr", "sw s9, 0(a1)", "sw s4, 4(a1)", "fence"); p.flag_set(1, "fgo", 1000); p.flag_wait(0, "fgo", 1000)
    s.rec("CK-FIR-01", "REQ-MEM-018", "s9", 0); s.rec("CK-FIR-03", "REQ-MEM-001", "s4", 0)
    s.a("la a1, ferr", "lw a2, 0(a1)", "lw a3, 4(a1)")
    s.rec("CK-FIR-02", "REQ-MEM-018", "a2", 0); s.rec("CK-FIR-04", "REQ-MEM-001", "a3", 0)
    for a in sorted(val):
        s.a("li a1, 0x%x" % a, "lw a2, 0(a1)")
        s.rec("CK-FIR-05", "REQ-MEM-001", "a2", val[a])
    s.finish(); p.end(1)
    # an unexpected trap of hart 0 ends the test: cause, tval and epc are reported as checkpoints
    s.a("ftrap:", "lui t6, 0x10000", "csrr t5, mcause", "sw t5, 0x200(t6)", "csrr t5, mtval", "sw t5, 0x200(t6)", "csrr t5, mepc", "sw t5, 0x200(t6)", "li a0, 13", "j test_end")
    p.check("CK-FIR-06", "PROTO-AXI4-A6", "axi_mem", rules=[{"kind": "structural", "window": [None, None], "complete": True}])
    p.check("CK-FIR-07", "PROTO-AXI4-A3.2", "sva", id="a_axi_mem_stable", need_cover=False)
    p.check("CK-FIR-08", "REQ-MEM-018", "tohost", code=1)
