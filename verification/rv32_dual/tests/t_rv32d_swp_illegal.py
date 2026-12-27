"""
AI-GENERATED (Claude Opus 5.6, 2026-12-24) testcase source - candidate (R-117, R-231); engineer review pending (R-284).
Coverage-closure test: the need for it came from uncovered code; stimulus classes and every expected value come from the
RISC-V ISA specifications, the RV32 HDS and the independent models only (R-103). Not part of the approved vplan yet.

| Field | Content |
|---|---|
| Test ID and title | t_rv32d_swp_illegal - Illegal and RV64/D-only encodings trap; open encodings never hang the hart |
| Priority and rationale | medium; closes reachable code-coverage gaps |
| Requirements and features | REQ-XL-003, REQ-XL-004; function rv32_isa_mode |
| DUT configuration and preconditions | CFG-RV32-2 (any timing profile) |
| Software flow | boot; hart 0 executes one encoding per record with a resume address, first with mstatus.FS on, then off |
| Stimulus | all RV64-only encodings of I, M, A, Zb*, Zk*, Zca; all double-precision encodings; undefined SYSTEM/MISC-MEM/FP encodings; FP instructions and CSRs with FS = Off |
| Expected outcome | encodings that belong only to RV64 or to D raise cause 2 with tval = the encoding; encodings the ISA leaves reserved either trap with cause 2 or complete |
| Defect/fault targeted | missing XLEN/extension qualification in the decoder |
| Checker/oracle | evaluate_run kinds slots/slots_mask; expected values computed by the generator from the ISA models |
| Reproducibility | deterministic; SEED and plusargs in tests/generated/t_rv32d_swp_illegal/plusargs.txt |
| Waveform | N/A: outside the ten R-283 priority tests |

| Check ID | Requirement / clause | Expected observation |
|---|---|---|
| CK-SIL-01 | REQ-XL-003 | RV64-only I/M/A/Zca encodings: cause 2, epc, tval |
| CK-SIL-02 | REQ-XL-003 | RV64-only bit-manipulation and scalar-crypto encodings: cause 2, epc, tval |
| CK-SIL-03 | REQ-XL-004 | D encodings (32-bit and compressed): cause 2, epc, tval |
| CK-SIL-04 | REQ-XL-003 | FP instruction or FP CSR with FS = Off: cause 2 |
| CK-SIL-05 | REQ-XL-003 | reserved encodings: cause 2 or no trap, and the program continues |
| CK-SIL-06 | REQ-XL-003 | ecall and ebreak: causes 11 and 3 |
"""
TEST = 't_rv32d_swp_illegal'
SEED = 1
KIND = 'cpu'

from sweep_lib import Sweep, ILLEGAL, BRK, ECALL_M


def build(p):
    R3, R4 = "REQ-XL-003", "REQ-XL-004"
    s = Sweep(p)
    p.line("scr", [0x3F800000, 0x40000000, 0, 0])
    A0, A1, T0 = 10, 11, 5
    def r(f7, rs2, rs1, f3, rd, op):
        return (f7 << 25) | (rs2 << 20) | (rs1 << 15) | (f3 << 12) | (rd << 7) | op
    pre = ["la a0, scr", "li a1, 0"]
    def bad(cid, req, w, half=False):
        s.trap(cid, req, ILLEGAL, [(".half 0x%04x" if half else ".word 0x%08x") % w], tval=w, pre=pre)
    def opened(w, half=False):
        s.trap("CK-SIL-05", R3, [0, ILLEGAL], [(".half 0x%04x" if half else ".word 0x%08x") % w], pre=pre)
    OP, OPI, OP32, OPI32, FP, AMO = 0x33, 0x13, 0x3B, 0x1B, 0x53, 0x2F
    # ---- RV64-only I/M/A
    c1 = [r(f7, A1, A0, f3, T0, OP32) for f7, f3s in ((0, (0, 1, 5)), (0x20, (0, 5)), (1, (0, 4, 5, 6, 7))) for f3 in f3s]
    c1 += [r(0, 3, A0, 0, T0, OPI32), r(0, 3, A0, 1, T0, OPI32), r(0, 3, A0, 5, T0, OPI32), r(0x20, 3, A0, 5, T0, OPI32)]
    c1 += [r(0, 0, A0, 3, T0, 0x03), r(0, 0, A0, 6, T0, 0x03), r(0, A1, A0, 3, 0, 0x23)]                 # ld lwu sd
    c1 += [r(1, 1, A0, 1, T0, OPI), r(1, 1, A0, 5, T0, OPI), r(0x21, 1, A0, 5, T0, OPI)]                 # shift amounts >= 32
    c1 += [r(f5 << 2, 0 if f5 == 2 else A1, A0, 3, T0, AMO) for f5 in (0, 1, 2, 3, 4, 8, 12, 16, 20, 24, 28)]
    for w in c1:
        bad("CK-SIL-01", R3, w)
    for w in (0x9D0D, 0x9D2D):                                                                          # c.subw, c.addw
        bad("CK-SIL-01", R3, w, True)
    # ---- RV64-only Zba/Zbb/Zbs/Zbk/Zk
    c2 = [r(0x04, A1, A0, 0, T0, OP32), r(0x10, A1, A0, 2, T0, OP32), r(0x10, A1, A0, 4, T0, OP32), r(0x10, A1, A0, 6, T0, OP32), r(0x04, 3, A0, 1, T0, OPI32)]
    c2 += [r(0x30, A1, A0, 1, T0, OP32), r(0x30, A1, A0, 5, T0, OP32), r(0x30, 3, A0, 5, T0, OPI32), r(0x04, 0, A0, 4, T0, OP32), r(0x04, A1, A0, 4, T0, OP32)]
    c2 += [r(0x30, k, A0, 1, T0, OPI32) for k in (0, 1, 2)]
    c2 += [r(0x31, 3, A0, 5, T0, OPI), r(0x25, 3, A0, 1, T0, OPI), r(0x25, 3, A0, 5, T0, OPI), r(0x35, 3, A0, 1, T0, OPI), r(0x15, 3, A0, 1, T0, OPI), r(0x35, 0x18, A0, 5, T0, OPI)]
    zk = [r(0x19, A1, A0, 0, T0, OP), r(0x1B, A1, A0, 0, T0, OP), r(0x1D, A1, A0, 0, T0, OP), r(0x1F, A1, A0, 0, T0, OP), r(0x3F, A1, A0, 0, T0, OP)]   # aes64es/esm/ds/dsm/ks2
    zk += [r(0x18, 0x10, A0, 1, T0, OPI), r(0x18, 0x1A, A0, 1, T0, OPI), r(0x18, 0, A0, 1, T0, OPI)]                                                   # aes64ks1i (rnum 0, 10), aes64im
    zk += [r(0x08, k, A0, 1, T0, OPI) for k in (4, 5, 6, 7)]                                                                                             # sha512sum0/sum1/sig0/sig1
    for w in c2 + zk:
        bad("CK-SIL-02", R3, w)
    bad("CK-SIL-02", R3, 0x9D71, True)                                                                  # c.zext.w a0
    # ---- double precision
    c3 = [r((f5 << 2) | 1, A1, A0, 0, T0, FP) for f5 in (0, 1, 2, 3, 4, 5, 20)]
    c3 += [r(0x2D, 0, A0, 0, T0, FP), r(0x20, 1, A0, 0, T0, FP), r(0x21, 0, A0, 0, T0, FP), r(0x61, 0, A0, 0, T0, FP), r(0x61, 1, A0, 0, T0, FP),
           r(0x69, 0, A0, 0, T0, FP), r(0x69, 1, A0, 0, T0, FP), r(0x71, 0, A0, 1, T0, FP), r(0x71, 0, A0, 0, T0, FP), r(0x79, 0, A0, 0, T0, FP)]
    c3 += [r((A1 << 2) | 1, A1, A0, 0, T0, op) for op in (0x43, 0x47, 0x4B, 0x4F)] + [r(0, 0, A0, 3, T0, 0x07), r(0, A1, A0, 3, 0, 0x27)]
    for w in c3:
        bad("CK-SIL-03", R4, w)
    for w in (0x2108, 0xA108, 0x2502, 0xA02A):                                                          # c.fld c.fsd c.fldsp c.fsdsp
        bad("CK-SIL-03", R4, w, True)
    c3l = [r(0x60, 2, A0, 0, T0, FP), r(0x60, 3, A0, 0, T0, FP), r(0x68, 2, A0, 0, T0, FP), r(0x68, 3, A0, 0, T0, FP)]                                   # fcvt.l(u).s, fcvt.s.l(u): RV64F only
    for w in c3l:
        bad("CK-SIL-01", R3, w)
    bad("CK-SIL-01", R3, 0x0000, True)                                                                  # defined illegal instruction
    # ---- reserved and unimplemented encodings
    o = [r((f5 << 2) | fmt, A1, A0, 0, T0, FP) for fmt in (2, 3) for f5 in (0, 1, 2, 3, 4, 5, 8, 11, 20, 24, 26, 28, 30)]
    o += [r((A1 << 2) | fmt, A1, A0, 0, T0, op) for fmt in (2, 3) for op in (0x43, 0x47, 0x4B, 0x4F)]
    o += [r((f5 << 2), A1, A0, rm, T0, FP) for f5 in (0, 1, 2, 3, 4, 5, 20) for rm in (5, 6)]
    o += [r((f5 << 2), A1, A0, 3, T0, FP) for f5 in (4, 5, 20)] + [r((f5 << 2), A1, A0, 0, T0, FP) for f5 in (6, 7, 9, 10, 31)]
    o += [r(A1 << 2, A1, A0, rm, T0, op) for op in (0x43, 0x47, 0x4B, 0x4F) for rm in (5, 6)]
    o += [r(0x2C, 1, A0, 0, T0, FP), r(0x20, 2, A0, 0, T0, FP), r(0x20, 3, A0, 0, T0, FP), r(0x20, 6, A0, 0, T0, FP), r(0x20, 4, A0, 0, T0, FP), r(0x20, 8, A0, 0, T0, FP),
          r(0x20, 0, A0, 0, T0, FP), r(0x60, 4, A0, 0, T0, FP), r(0x68, 4, A0, 0, T0, FP), r(0x60, 8, A0, 0, T0, FP), r(0x68, 8, A0, 0, T0, FP),
          r(0x70, 1, A0, 0, T0, FP), r(0x70, 0, A0, 2, T0, FP), r(0x70, 0, A0, 4, T0, FP), r(0x70, 0, A0, 5, T0, FP), r(0x78, 1, A0, 0, T0, FP), r(0x78, 0, A0, 1, T0, FP), r(0x78, 0, A0, 4, T0, FP)]
    o += [r(0, 0, A0, f3, T0, 0x07) for f3 in (0, 1, 4, 5, 6, 7)] + [r(0, A1, A0, f3, 0, 0x27) for f3 in (0, 1, 4, 5, 6, 7)]
    o += [r(0, 0, A0, 7, T0, 0x03)] + [r(0, A1, A0, f3, 0, 0x23) for f3 in (4, 5, 6, 7)] + [r(0, A1, A0, f3, 0x8, 0x63) for f3 in (2, 3)]
    o += [r(0x10, A1, A0, 2, T0, AMO), r(0x04, A1, A0, 2, T0, AMO), r(0x14, A1, A0, 2, T0, AMO), r(0x08, A1, A0, 2, T0, AMO)] + [r(0, A1, A0, f3, T0, AMO) for f3 in (0, 1, 4, 5)]
    o += [r(f7, A1, A0, f3, T0, OP) for f7 in (0x02, 0x03, 0x06, 0x0A, 0x40, 0x7F) for f3 in (0, 1, 5, 7)] + [r(0x20, A1, A0, f3, T0, OP) for f3 in (1, 2, 3)]
    o += [r(f7, 3, A0, f3, T0, OPI) for f7 in (0x02, 0x03, 0x06, 0x0A, 0x28, 0x70, 0x7F) for f3 in (1, 5)] + [r(0x30, k, A0, 1, T0, OPI) for k in (3, 6, 7, 31)] + [r(0x08, k, A0, 1, T0, OPI) for k in (8, 9, 31)]
    o += [0x00200073, 0x00300073, 0x000000F3, 0x00050073, 0x001000F3, 0x22000073, 0x62000073, 0x16000073, 0x18000073, 0x18100073, 0x12000173, 0x302000F3, 0x102000F3, 0x7B200073, 0x7B2000F3,
          0x00004073, 0x60054573, 0x6A054573, 0x62C54073, 0x70200073]
    o += [r(0, 0, A0, f3, T0, 0x0F) for f3 in (3, 4, 5, 6, 7)] + [r(0, k, A0, 2, 0, 0x0F) for k in (3, 4, 5)] + [0x0FF50F8F, 0x8330000F, 0x0FF5128F]
    o += [r(0, 0, A0, 0, T0, op) for op in (0x0B, 0x2B, 0x5B, 0x7B, 0x57, 0x6B, 0x77)] + [0x0000001F, 0x0000003F, 0x0000007F, 0xFFFFFFFF]
    for w in o:
        opened(w)
    for f3 in range(1, 8):
        nx = p.label("jr")
        s.a("la a0, %s" % nx)
        s.trap("CK-SIL-05", R3, [0, ILLEGAL], [".word 0x%08x" % r(0, 0, A0, f3, 0, 0x67)], pre=["la a0, %s" % nx])
        s.a("%s:" % nx)
    for w in (0x0004, 0x4001, 0x6101, 0x6501, 0x8002, 0x4002, 0x9101, 0x9501, 0x1502, 0x9D75, 0x9D79, 0x9D7D, 0x8000, 0x8108, 0x8D08, 0x8C40, 0x8F00):
        opened(w, True)
    # invalid dynamic rounding mode
    for frm in (5, 6, 7):
        s.a("li a2, %d" % frm, "csrw frm, a2")
        opened(r(0, A1, A0, 7, T0, FP))
        opened(r(0x60, 0, A0, 7, T0, FP))
        opened(r(A1 << 2, A1, A0, 7, T0, 0x43))
    s.a("csrw fcsr, zero")
    # ---- FS = Off
    s.a("li t0, 0x6000", "csrc mstatus, t0")
    off = ["flw fa0, 0(a0)", "fsw fa0, 0(a0)", "fadd.s fa0, fa1, fa2", "fmadd.s fa0, fa1, fa2, fa3", "fmsub.s fa0, fa1, fa2, fa3", "fmv.x.w a2, fa0", "fmv.w.x fa0, a1", "c.flw fa0, 0(a0)", "c.fsw fa0, 0(a0)",
           "csrr a2, fflags", "csrr a2, frm", "csrr a2, fcsr", "csrw fflags, a1", "csrw frm, a1", "csrw fcsr, a1", "csrrs a2, 0x800, x0", "csrrw x0, 0x800, a1"]
    for i in off:
        if "0x800" in i:                                         # custom FTRAN register: only 'no hang' is required
            s.trap("CK-SIL-05", R3, [0, ILLEGAL], [i], pre=pre)
        else:
            s.trap("CK-SIL-04", R3, ILLEGAL, [i], pre=pre)
    s.a("li t0, 0x2000", "csrs mstatus, t0")
    s.trap("CK-SIL-06", R3, ECALL_M, ["ecall"], tval=0)
    s.trap("CK-SIL-06", R3, BRK, ["ebreak"], tval="epc")
    s.trap("CK-SIL-06", R3, BRK, ["c.ebreak"], tval="epc")
    s.finish(); p.end(1)
