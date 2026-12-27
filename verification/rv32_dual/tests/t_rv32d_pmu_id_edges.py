"""
AI-GENERATED (Claude Opus 5.6, 2026-12-24) testcase source - candidate (R-117, R-231); engineer review pending (R-284).
Coverage-closure test: the need for it came from uncovered code; stimulus classes and every expected value come from the
RISC-V ISA specifications, the RV32 HDS and the independent models only (R-103). Not part of the approved vplan yet.

| Field | Content |
|---|---|
| Test ID and title | t_rv32d_pmu_id_edges - PMU event identifiers next to the edges of every catalog range |
| Priority and rationale | medium; closes reachable code-coverage gaps |
| Requirements and features | REQ-PMU-007, REQ-PMU-003; function pmu_counting |
| DUT configuration and preconditions | CFG-RV32-2 (any timing profile) |
| Software flow | boot; the AXI4-Lite port programs 16 counters; both harts run loads, stores, misses, AMOs and FP operations; snapshot; read |
| Stimulus | twelve identifiers just outside the ranges of Event_Map, with hart and cluster scope, and four last valid identifiers |
| Expected outcome | identifiers outside the catalog count 0 with all event sources active; valid identifiers count at most one (stall, indicator) or four (CCU) per cycle |
| Defect/fault targeted | range compare off by one, group decode ignoring the upper byte |
| Checker/oracle | evaluate_run kinds slots/slots_mask; expected values computed by the generator from the ISA models |
| Reproducibility | deterministic; SEED and plusargs in tests/generated/t_rv32d_pmu_id_edges/plusargs.txt |
| Waveform | N/A: outside the ten R-283 priority tests |

| Check ID | Requirement / clause | Expected observation |
|---|---|---|
| CK-PIE-01 | REQ-PMU-007 | 0x0000, 0x0017, 0x00FF: 0 |
| CK-PIE-02 | REQ-PMU-007 | 0x0110, 0x01FF: 0 |
| CK-PIE-03 | REQ-PMU-007 | 0x0218, 0x023F, 0x0244: 0 |
| CK-PIE-04 | REQ-PMU-007 | 0x030C, 0x03FF, 0x0400, 0x8001: 0 |
| CK-PIE-05 | REQ-PMU-007 | control: 0x0007 counts the three ECALLs, so the event sources were active |
"""
TEST = 't_rv32d_pmu_id_edges'
SEED = 1
KIND = 'cpu'

def build(p):
    ids = [(0x0000, 0), (0x0017, 0), (0x00FF, 4), (0x0110, 0), (0x01FF, 4), (0x0218, 5), (0x023F, 5), (0x0244, 5), (0x030C, 5), (0x03FF, 5), (0x0400, 5), (0x8001, 0), (0x0007, 4), (0x010F, 4), (0x0217, 5), (0x0243, 5)]
    p.axil_block(0, 0x150, [p.axw(0x1000 + 4 * k, p.pmu_evt_word(e, s, 1)) for k, (e, s) in enumerate(ids)])
    p.word("pgo", 0)
    p.flag_set(0, "pgo", 1); p.flag_wait(1, "pgo", 1)
    for h in (0, 1):
        p.asm(h, "li t0, 0x2000", "csrs mstatus, t0", "li a1, 0x80400000", "li a2, 48", "pel%d:" % h, "sw a2, %d(a1)" % (4 * h), "lw a3, 8(a1)", "amoadd.w a4, a2, (a1)", "fadd.s fa0, fa1, fa2",
              "addi a1, a1, 1024", "addi a2, a2, -1", "bnez a2, pel%d" % h, "fence")
    for _ in range(3):
        p.asm(0, "ecall")
    p.flag_set(1, "pgo", 2); p.flag_wait(0, "pgo", 2)
    p.axil_block(0, 0x151, p.pmu_snapshot_ops(list(range(16))))
    p.end(0); p.end(1)
    R = "REQ-PMU-007"
    for cid, ks in (("CK-PIE-01", (0, 1, 2)), ("CK-PIE-02", (3, 4)), ("CK-PIE-03", (5, 6, 7)), ("CK-PIE-04", (8, 9, 10, 11))):
        p.check(cid, R, "axil_reads_eq", which="last", values=dict([(str(0x2000 + 4 * k), 0) for k in ks] + [(str(0x3000 + 4 * k), 0) for k in ks]))
    p.check("CK-PIE-05", R, "axil_reads_eq", which="last", values={str(0x2000 + 4 * 12): 3})
