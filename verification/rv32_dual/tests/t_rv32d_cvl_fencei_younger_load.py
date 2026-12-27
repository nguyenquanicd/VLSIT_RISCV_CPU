"""
AI-GENERATED (Claude Opus 5.6, 2026-12-26) testcase source - candidate (R-117, R-231); engineer review pending (R-284).
Coverage-closure test: the need for it came from uncovered code; stimulus classes and every expected value come from the
RISC-V ISA specifications, the RV32 HDS and the independent models only (R-103). Not part of the approved vplan yet.

| Field | Content |
|---|---|
| Test ID and title | t_rv32d_cvl_fencei_younger_load - FENCE.I between load misses and younger loads, one hart |
| Priority and rationale | high; smallest program for a FENCE.I that does not complete |
| Requirements and features | REQ-MEM-018, REQ-MEM-020, REQ-MEM-001, PROTO-RISCV-ZIFENCEI; function fence_i |
| DUT configuration and preconditions | CFG-RV32-2 (any timing profile); hart 1 is idle until the end |
| Software flow | hart 0: for 0 to 23 NOPs and 4 passes: 6 stores and 3 loads of new lines, the NOPs, FENCE.I, then 5 loads (new and resident lines); after the loop hart 1 reads the stored words |
| Stimulus | refill data held for 250 clocks; the NOP count moves the younger loads against the pending misses |
| Expected outcome | every FENCE.I retires; all loads and stores have the right data |
| Defect/fault targeted | FENCE.I never completes when a younger load is waiting at the cache port |
| Checker/oracle | evaluate_run kinds slots, tohost |
| Reproducibility | deterministic; SEED and plusargs in tests/generated/t_rv32d_cvl_fencei_younger_load/plusargs.txt |
| Waveform | N/A: outside the ten R-283 priority tests |

| Check ID | Requirement / clause | Expected observation |
|---|---|---|
| CK-FYL-01 | REQ-MEM-018 | all 96 FENCE.I retire: the loop counter reaches its end value |
| CK-FYL-02 | REQ-MEM-001 | younger loads of written lines return the right data |
| CK-FYL-03 | REQ-MEM-001 | loads of new lines before and after FENCE.I return zero |
| CK-FYL-04 | REQ-MEM-018 | words stored before FENCE.I are read by the other hart |
| CK-FYL-05 | REQ-MEM-020 | both harts finish within the budget |
"""
TEST = 't_rv32d_cvl_fencei_younger_load'
SEED = 1
KIND = 'cpu'

from rv32d_lib import SLOT


def build(p):
    p.plusargs.update({"TIMEOUT_CYCLES": 600000})
    p.word("ygo", 0); p.word("yres", 0x5A5A1234)
    a = lambda *l: p.asm(0, *l)
    p.mem_rules.append("HOLD R 80a00000 80bfffff 250")
    a("li s0, 0x80A00000", "li s1, 0x80B00000", "la s2, yres", "li s3, 0x5A5A1234", "li s4, 0", "li s5, 0", "li s6, 0", "li s7, 4", "lw t0, 0(s2)", "ytop:")
    for n in range(24):
        a("addi s6, s6, 1", *["sw s6, %d(s0)" % (16 * i) for i in range(6)], "lw t4, 0(s1)", "lw t5, 16(s1)", "lw t6, 32(s1)", *["nop"] * n, "fence.i",
          "lw t0, 1024(s1)", "lw t1, 1040(s1)", "lw t2, 1056(s1)", "lw t3, 0(s2)", "lw a0, 80(s0)")
        a("xor t3, t3, s3", "xor a0, a0, s6", "or s4, s4, t3", "or s4, s4, a0", *["or s5, s5, %s" % r for r in ("t0", "t1", "t2", "t4", "t5", "t6")], "addi s0, s0, 256", "addi s1, s1, 128")
    a("addi s7, s7, -1", "beqz s7, yend", "j ytop", "yend:", "fence")
    for r, n in (("s6", "cnt"), ("s4", "res"), ("s5", "new")):
        p.store_slot(0, r, n)
    p.flag_set(0, "ygo", 1); p.flag_wait(1, "ygo", 1)
    p.asm(1, "li s0, 0x80A00000", "li s1, 96", "li s2, 0", "li s3, 1", "yv:", *[x for i in range(6) for x in ("lw t0, %d(s0)" % (16 * i), "xor t0, t0, s3", "or s2, s2, t0")], "addi s0, s0, 256", "addi s3, s3, 1", "addi s1, s1, -1", "bnez s1, yv")
    p.store_slot(1, "s2", "peer")
    p.end(0); p.end(1)
    p.check("CK-FYL-01", "REQ-MEM-018", "slot", addr=SLOT(p, 0, "cnt"), expect=96)
    p.check("CK-FYL-02", "REQ-MEM-001", "slot", addr=SLOT(p, 0, "res"), expect=0)
    p.check("CK-FYL-03", "REQ-MEM-001", "slot", addr=SLOT(p, 0, "new"), expect=0)
    p.check("CK-FYL-04", "REQ-MEM-018", "slot", addr=SLOT(p, 1, "peer"), expect=0)
    p.check("CK-FYL-05", "REQ-MEM-020", "tohost", code=1)
