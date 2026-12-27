"""
AI-GENERATED (Claude Opus 5.6, 2026-12-26) testcase source - candidate (R-117, R-231); engineer review pending (R-284).
Coverage-closure test: the need for it came from uncovered code; stimulus classes and every expected value come from the
RISC-V ISA specifications, the RV32 HDS and the independent models only (R-103). Not part of the approved vplan yet.

| Field | Content |
|---|---|
| Test ID and title | t_rv32d_cvl_window_cbo - Cache-block operations while the LLC service window is written |
| Priority and rationale | medium; two maintenance sources use the LLC at the same time |
| Requirements and features | REQ-MEM-015, REQ-MEM-016, REQ-IF-010, REQ-MEM-004, REQ-MEM-020; functions cbo_maintenance, llc_service |
| DUT configuration and preconditions | CFG-RV32-2 (any timing profile) |
| Software flow | hart 1: 40 passes of CBO.CLEAN on 8 clean lines, then 480 rounds of store, CBO.CLEAN or CBO.FLUSH on 48 lines, each CBO repeated on the now clean or absent line; hart 0 at the same time starts blocks of AXI4-Lite writes (all ones, zero) to the first words of the LLC window with pauses; then both harts read the lines, and each line is flushed |
| Stimulus | window writes spread over the CBO sequence; memory READY 60 percent |
| Expected outcome | each CBO completes; no data lost; after CBO.FLUSH the external memory holds the last value. The register map of the window is not in the specification (Q-G0-04): no register effect is expected or checked |
| Defect/fault targeted | CBO lost, completed early or stuck when the LLC does another flush |
| Checker/oracle | evaluate_run kinds slots, mem_word, axil_window, tohost |
| Reproducibility | deterministic; SEED and plusargs in tests/generated/t_rv32d_cvl_window_cbo/plusargs.txt |
| Waveform | N/A: outside the ten R-283 priority tests |

| Check ID | Requirement / clause | Expected observation |
|---|---|---|
| CK-WCB-01 | REQ-MEM-015 | hart 1 reads its last store of every line after the CBO sequence |
| CK-WCB-02 | REQ-MEM-004 | hart 0 reads the same values |
| CK-WCB-03 | REQ-MEM-015 | external memory holds the last value after CBO.FLUSH |
| CK-WCB-04 | REQ-IF-010 | every window access has one response of a legal type |
| CK-WCB-05 | REQ-MEM-016 | no CBO traps |
| CK-WCB-06 | REQ-MEM-020 | both harts finish within the budget |
"""
TEST = 't_rv32d_cvl_window_cbo'
SEED = 1
KIND = 'cpu'

from rv32d_lib import SLOT

N, ROUNDS, A = 48, 10, 0x80A00000                # lines, passes over the lines


def build(p):
    p.plusargs.update({"MEM_RDY": 60, "TIMEOUT_CYCLES": 600000})
    p.word("cgo", 0)
    W = 0x5000
    words = [W + 4 * i for i in range(8)]
    p.asm(1, "li s3, 40", "li s1, 0x%x" % A, "wcw:")                      # CBO.CLEAN of clean lines needs no write-back
    warm = ["li t1, 8", "mv t0, s1", "wcx%d:", "cbo.clean (t0)", "addi t0, t0, 16", "addi t1, t1, -1", "bnez t1, wcx%d"]
    p.asm(1, "lw t2, 0(s1)", "lw t2, 16(s1)", "lw t2, 32(s1)", "lw t2, 48(s1)", *[x.replace("%d", "0") for x in warm])
    p.asm(1, "li t2, 40", "bne s3, t2, wcy", "la t0, cgo", "li t1, 1", "sw t1, 0(t0)", "wcy:", "addi s3, s3, -1", "bnez s3, wcw")
    p.asm(1, "li s2, 0x7000000", "li s0, %d" % ROUNDS, "wct:", "li s1, 0x%x" % A, "li s3, %d" % (N // 2), "wcl:",
          "sw s2, 0(s1)", "cbo.clean (s1)", "addi s2, s2, 1", "sw s2, 16(s1)", "addi t0, s1, 16", "cbo.flush (t0)", "cbo.clean (s1)", "cbo.flush (t0)", "cbo.clean (s1)", "addi s2, s2, 1",
          "addi s1, s1, 32", "addi s3, s3, -1", "bnez s3, wcl", "addi s0, s0, -1", "bnez s0, wct", "fence")
    p.flag_set(1, "cgo", 2)
    p.flag_wait(0, "cgo", 1)
    ops = []
    for r in range(12):
        ops += [p.axw(a, 0xFFFFFFFF if r % 2 == 0 else 0) for a in words] + ["WAIT %d" % (150 + 170 * r)]
    ops += ["WAIT 3000"] + [p.axr(a) for a in words]
    p.axil_block(0, 0x150, ops)
    p.flag_wait(0, "cgo", 2); p.flag_set(0, "cgo", 3); p.flag_wait(1, "cgo", 3)
    last = 0x7000000 + N * (ROUNDS - 1)
    for h in (1, 0):                             # the harts read in turn
        if h == 0:
            p.flag_set(1, "cgo", 4); p.flag_wait(0, "cgo", 4)
        p.asm(h, "li s1, 0x%x" % A, "li s2, 0x%x" % last, "li s3, %d" % N, "li s4, 0", "wcv%d:" % h, "lw t0, 0(s1)", "xor t0, t0, s2", "or s4, s4, t0", *(["cbo.flush (s1)"] if h == 0 else []),
              "addi s1, s1, 16", "addi s2, s2, 1", "addi s3, s3, -1", "bnez s3, wcv%d" % h, "fence")
        p.store_slot(h, "s4", "bad")
    p.end(0); p.end(1)
    p.dump.append((A, A + 16 * N - 1))
    p.check("CK-WCB-01", "REQ-MEM-015", "slot", addr=SLOT(p, 1, "bad"), expect=0)
    p.check("CK-WCB-02", "REQ-MEM-004", "slot", addr=SLOT(p, 0, "bad"), expect=0)
    p.check("CK-WCB-03", "REQ-MEM-015", "slots", values={str(A + 16 * i): last + i for i in range(N)})
    p.check("CK-WCB-04", "REQ-IF-010", "axil_window", counts={str(a): 13 for a in words}, resps=["OKAY", "SLVERR", "DECERR"], decerr_zero=False)
    p.check("CK-WCB-05", "REQ-MEM-016", "trap_cause", hart=1, cause=7, present=False)
    p.check("CK-WCB-06", "REQ-MEM-020", "tohost", code=1)
