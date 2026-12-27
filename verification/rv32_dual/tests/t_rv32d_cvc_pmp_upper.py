"""
AI-GENERATED (Claude Opus 5.6, 2026-12-26) testcase source - candidate (R-117, R-231); engineer review pending (R-284).
Coverage-closure test: the need for it came from uncovered code; stimulus classes and every expected value come from the
RISC-V ISA specifications, the RV32 HDS and the independent models only (R-103). Not part of the approved vplan yet.

| Field | Content |
|---|---|
| Test ID and title | t_rv32d_cvc_pmp_upper - PMP CSRs above the eight implemented entries |
| Priority and rationale | medium; closes reachable code-coverage gaps |
| Requirements and features | REQ-XL-005; HDS 8.2 (NrPMPEntries = 8); Privileged ISA 3.7.1 |
| DUT configuration and preconditions | CFG-RV32-2 (any timing profile) |
| Software flow | boot; hart 0 writes every PMP CSR from entry 8 to 63, reads them back, then probes U-mode accesses; hart 1 idles |
| Stimulus | all-ones writes to pmpaddr8..63; NAPOT RWX and locked TOR configurations in pmpcfg2..15; U-mode load, store and fetch covered only by an upper entry, then by entry 7 |
| Expected outcome | unimplemented entries read zero, never match and never lock entry 7 |
| Defect/fault targeted | an unimplemented entry grants access, keeps a lock or aliases an implemented entry |
| Checker/oracle | evaluate_run kinds slots/slots_mask; expected values computed by the generator from the ISA models |
| Reproducibility | deterministic; SEED and plusargs in tests/generated/t_rv32d_cvc_pmp_upper/plusargs.txt |
| Waveform | N/A: outside the ten R-283 priority tests |

| Check ID | Requirement / clause | Expected observation |
|---|---|---|
| CK-CPU-01 | REQ-XL-005 | pmpaddr8..63 read 0 after an all-ones write |
| CK-CPU-02 | REQ-XL-005 | pmpcfg2..15 read 0 after a NAPOT RWX write |
| CK-CPU-03 | REQ-XL-005 | entries 0..7 keep their values |
| CK-CPU-04 | REQ-XL-005 | U-mode load, store and fetch without a match in entries 0..7: causes 5, 7, 1 |
| CK-CPU-05 | REQ-XL-005 | a locked TOR value written to entry 8 does not lock pmpaddr7; entry 7 then grants the accesses |
"""
TEST = 't_rv32d_cvc_pmp_upper'
SEED = 1
KIND = 'cpu'

from sweep_lib import Sweep, ACC_F, ACC_L, ACC_S, ECALL_U
from rv32d_lib import L


def build(p):
    R = "REQ-XL-005"
    s = Sweep(p)
    p.line("udat", [0x600DDA7A, 0, 0, 0])
    p.data += [".align 4", "ufn:", "ecall"]
    for i in range(8):                                                   # distinct even values: with a grain of 8 bytes bit 0 of an entry that is off reads 0 (Privileged ISA 3.7.1)
        s.a("li t0, 0x%x" % (0x01000000 + 0x222 * i), "csrw pmpaddr%d, t0" % i)
    s.a("csrw pmpcfg0, zero", "csrw pmpcfg1, zero")
    for i in range(8, 64):
        s.a("li t0, -1", "csrw 0x%x, t0" % (0x3B0 + i))
    for i in range(2, 16):
        s.a("li t0, 0x1f1f1f1f", "csrw 0x%x, t0" % (0x3A0 + i))
    for i in range(8, 64):
        s.a("csrr a0, 0x%x" % (0x3B0 + i)); s.rec("CK-CPU-01", R, "a0", 0)
    for i in range(2, 16):
        s.a("csrr a0, 0x%x" % (0x3A0 + i)); s.rec("CK-CPU-02", R, "a0", 0)
    for i in range(8):
        s.a("csrr a0, pmpaddr%d" % i); s.rec("CK-CPU-03", R, "a0", 0x01000000 + 0x222 * i)
    s.a("csrr a0, pmpcfg0"); s.rec("CK-CPU-03", R, "a0", 0)
    s.a("csrr a0, pmpcfg1"); s.rec("CK-CPU-03", R, "a0", 0)
    U = ["li t0, 0x1800", "csrc mstatus, t0", "li t0, 0x20000", "csrs mstatus, t0"]
    M = ["li t0, 0x20000", "csrc mstatus, t0"]
    F = ["la t0, ufn", "csrw mepc, t0", "li t0, 0x1800", "csrc mstatus, t0"]
    s.trap("CK-CPU-04", R, ACC_L, ["lw a1, 0(a3)"], tval=L("udat"), pre=["la a3, udat", *U]); s.a(*M)
    s.trap("CK-CPU-04", R, ACC_S, ["sw a3, 4(a3)"], tval=L("udat", 4), pre=["la a3, udat", *U]); s.a(*M)
    s.trap("CK-CPU-04", R, ACC_F, ["mret"], tval=L("ufn"), epc=L("ufn"), pre=F)
    # entry 8 as a locked TOR region would lock pmpaddr7 if it existed
    s.a("li t0, 0x8f8f8f8f", "csrw 0x3a2, t0", "li t0, -1", "csrw pmpaddr7, t0", "csrr a0, pmpaddr7"); s.rec("CK-CPU-05", R, "a0", [0xFFFFFFFE, 0xFFFFFFFF])
    s.a("li t0, 0x1f000000", "csrw pmpcfg1, t0", "la a3, udat", *U, "lw a1, 0(a3)", "li a2, 0x7E57", "sw a2, 4(a3)", "lw a2, 4(a3)", *M)
    s.rec("CK-CPU-05", R, "a1", 0x600DDA7A); s.rec("CK-CPU-05", R, "a2", 0x7E57)
    s.trap("CK-CPU-05", R, ECALL_U, ["mret"], tval=0, epc=L("ufn"), pre=F)
    s.finish(); p.end(1)
