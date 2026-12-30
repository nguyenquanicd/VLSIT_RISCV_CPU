"""
AI-GENERATED (Claude Opus 5.6, 2026-12-24) testcase source - candidate (R-117, R-231); engineer review pending (R-284).
Coverage-closure test: the need for it came from uncovered code; stimulus classes and every expected value come from the
RISC-V ISA specifications, the RV32 HDS and the independent models only (R-103). Not part of the approved vplan yet.

| Field | Content |
|---|---|
| Test ID and title | t_rv32d_swp_csr - CSR access rights, field behaviour and privilege controls in M, S and U mode |
| Priority and rationale | medium; closes reachable code-coverage gaps |
| Requirements and features | REQ-XL-003, REQ-XL-005, REQ-XL-013, REQ-SYS-003; function rv32_isa_mode |
| DUT configuration and preconditions | CFG-RV32-2 (any timing profile) |
| Software flow | boot; hart 0 reads and writes the CSRs in M mode, enters S and U mode, and records one result or trap per item |
| Stimulus | every machine and supervisor CSR; CSRs of absent extensions (H, Zcmt) and the absent Sdtrig CSR tdata3; the Sdtrig CSRs of the build (four mcontrol6 triggers); read-only CSRs written; debug CSRs outside Debug Mode; mcounteren/scounteren, TVM, TW, TSR, menvcfg/senvcfg, mcountinhibit; PMP matching modes and lock; big-endian data access |
| Expected outcome | legal accesses return the written value or the value fixed by the privileged ISA; every other access raises cause 2; PMP refusals raise 1, 5 or 7 |
| Defect/fault targeted | missing access check, wrong field mask, wrong PMP match, wrong counter enable |
| Checker/oracle | evaluate_run kinds slots/slots_mask; expected values computed by the generator from the ISA models |
| Reproducibility | deterministic; SEED and plusargs in tests/generated/t_rv32d_swp_csr/plusargs.txt |
| Waveform | N/A: outside the ten R-283 priority tests |

| Check ID | Requirement / clause | Expected observation |
|---|---|---|
| CK-SCS-01 | REQ-XL-003 | read/write CSRs hold the written value |
| CK-SCS-02 | REQ-XL-003 | CSRs of absent extensions and debug CSRs outside Debug Mode: cause 2 |
| CK-SCS-03 | REQ-XL-003 | write to a read-only CSR: cause 2 |
| CK-SCS-04 | REQ-XL-005 | S/U access rights and TVM/TW/TSR controls |
| CK-SCS-05 | REQ-XL-013 | counter enable, inhibit and high/low halves |
| CK-SCS-06 | REQ-XL-005 | PMP: NA4, TOR, NAPOT, priority and lock |
| CK-SCS-07 | REQ-MEM-015 | menvcfg/senvcfg control of cbo.* in S and U mode |
| CK-SCS-08 | REQ-XL-003 | mstatush.MBE is read-only 0: loads, stores and AMOs stay little-endian |
| CK-SCS-09 | REQ-XL-005 | trap delegation and mret/sret state |
| CK-SCS-10 | REQ-XL-003 | Sdtrig CSRs in M mode: tselect and tdata1 are WARL, tdata2 holds the written value, dmode is read-only outside Debug Mode, tinfo shows version 1 and type 6; cause 2 in S and U mode |
"""
TEST = 't_rv32d_swp_csr'
SEED = 1
KIND = 'cpu'

from sweep_lib import Sweep, ILLEGAL, ACC_F, ACC_L, ACC_S, BRK, ECALL_U, ECALL_S


def build(p):
    X3, X5, X13, C15 = "REQ-XL-003", "REQ-XL-005", "REQ-XL-013", "REQ-MEM-015"
    s = Sweep(p)
    ill = lambda cid, req, ln, **kw: s.trap(cid, req, ILLEGAL, [ln], **kw)
    def rw(csr, v, exp=None, mask=0xFFFFFFFF, cid="CK-SCS-01", req=X3):
        s.a("li a1, 0x%x" % v, "csrw %s, a1" % csr, "csrr a0, %s" % csr)
        s.rec(cid, req, "a0", v if exp is None else exp, mask)
    # ---- plain storage CSRs; mcause/scause are WLRL, so only defined causes are written
    s.a("csrr s1, mscratch", "csrr s2, sscratch", "csrr s3, stvec")
    for v in (0xA5A5A5A5, 0x5A5A5A5A):
        for c in ("mscratch", "sscratch", "mtval", "stval"):
            rw(c, v)
        for c in ("mepc", "sepc"):
            rw(c, v, v & ~1)                                          # IALIGN = 16
    for v in (2, 7, 0x80000001, 0x80000009):
        rw("mcause", v); rw("scause", v)
    rw("stvec", 0x80001000); rw("stvec", 0x80001001)
    s.a("csrr s4, mtvec")
    rw("mtvec", 0x80002000); rw("mtvec", 0x80002001)
    s.a("csrw mtvec, s4", "csrw mscratch, s1", "csrw sscratch, s2", "csrw stvec, s3")
    for i in range(3):                                                # immediate and set/clear forms with and without a write
        s.a("csrwi mscratch, %d" % (9 + i), "csrrsi a0, mscratch, 6", "csrrci a1, mscratch, 1", "csrrs a2, mscratch, zero", "csrrsi a3, mscratch, 0", "csrrci a4, mscratch, 0", "csrrc a5, mscratch, zero")
        v0 = 9 + i; v1 = v0 | 6; v2 = v1 & ~1
        for r, v in (("a0", v0), ("a1", v1), ("a2", v2), ("a3", v2), ("a4", v2), ("a5", v2)):
            s.rec("CK-SCS-01", X3, r, v)
    s.a("csrw mscratch, s1")
    rw("satp", 0, 0); rw("medeleg", 0, 0); rw("mideleg", 0, 0); rw("mie", 0xAAA, 0xAAA, 0xAAA); rw("sie", 0, 0)
    s.a("csrr a0, mie"); s.rec("CK-SCS-01", X3, "a0", 0x888, 0x888)   # sie writes reach only delegated (none) or S-level bits, never M-level bits
    rw("mie", 0, 0, 0xAAA)
    s.a("csrw mideleg, zero", "csrsi mip, 2", "csrr a0, mip", "csrci mip, 2", "csrr a1, mip")
    s.rec("CK-SCS-01", X3, "a0", 2, 2); s.rec("CK-SCS-01", X3, "a1", 0, 2)
    s.a("li a1, 0x222", "csrw mideleg, a1", "csrsi sip, 2", "csrr a0, sip", "csrci sip, 2", "csrr a1, sip", "csrw mideleg, zero")
    s.rec("CK-SCS-01", X3, "a0", 2, 2); s.rec("CK-SCS-01", X3, "a1", 0, 2)
    s.a("li a1, 0x1000", "csrs mstatus, a1", "li a1, 0x800", "csrc mstatus, a1", "csrr a0, mstatus")   # MPP is WARL: 2 is not a supported mode
    s.a("srli a0, a0, 11", "andi a0, a0, 3", "addi a0, a0, -2", "snez a0, a0"); s.rec("CK-SCS-01", X3, "a0", 1)
    s.a("li a1, 0x1800", "csrc mstatus, a1")
    for b in (17, 18, 19, 20, 21, 22):                                # MPRV SUM MXR TVM TW TSR
        s.a("li a1, 0x%x" % (1 << b), "csrs mstatus, a1", "csrr a0, mstatus", "csrc mstatus, a1", "csrr a2, mstatus")
        s.rec("CK-SCS-01", X5, "a0", 1 << b, 1 << b); s.rec("CK-SCS-01", X5, "a2", 0, 1 << b)
    s.a("li a1, 0xC0000", "csrs sstatus, a1", "csrr a0, mstatus", "csrc sstatus, a1", "csrr a2, mstatus")
    s.rec("CK-SCS-01", X5, "a0", 0xC0000, 0xC0000); s.rec("CK-SCS-01", X5, "a2", 0, 0xC0000)
    s.a("csrr a0, misa", "csrw misa, zero", "csrr a1, misa", "sub a0, a0, a1"); s.rec("CK-SCS-01", X3, "a0", 0)
    s.a("csrr a0, mvendorid", "csrr a0, marchid", "csrr a0, mimpid", "csrr a0, mhartid"); s.rec("CK-SCS-01", X3, "a0", 0)
    s.a("csrr a0, 0xF15"); s.rec("CK-SCS-01", X3, "a0", 0, 0)          # mconfigptr: readable, value is implementation-defined
    s.a("csrr a0, 0x31A", "csrw 0x31A, zero", "csrr a0, 0x310"); s.rec("CK-SCS-01", X3, "a0", 0, 0x20)
    for c in ("0x7C0", "0x7C1"):                                      # cache-enable registers of CVA6: write back the value read
        s.a("csrr a0, %s" % c, "csrw %s, a0" % c, "csrr a1, %s" % c, "sub a0, a0, a1"); s.rec("CK-SCS-01", X3, "a0", 0)
    # ---- absent extensions: Zcmt jvt; H; tdata3 (no textra); debug CSRs outside Debug Mode
    absent = [0x017, 0x5A8] + [0x200, 0x204, 0x205, 0x240, 0x241, 0x242, 0x243, 0x244, 0x280, 0x600, 0x602, 0x603, 0x604, 0x606, 0x607, 0x60A, 0x643, 0x644, 0x645, 0x64A, 0x680, 0x34A, 0x34B]
    absent += [0x7A3, 0x7B0, 0x7B1, 0x7B2, 0x7B3]
    for c in absent:
        ill("CK-SCS-02", X3, "csrr a0, 0x%x" % c); ill("CK-SCS-02", X3, "csrw 0x%x, zero" % c)
    ill("CK-SCS-02", X3, "csrr a0, 0xE12"); ill("CK-SCS-02", X3, "csrr a0, 0x3FF"); ill("CK-SCS-02", X3, "csrw 0x3FF, zero")
    s.trap("CK-SCS-02", X3, [0, ILLEGAL], ["csrr a0, 0x7C2"]); s.trap("CK-SCS-02", X3, [0, ILLEGAL], ["csrw 0x7C2, zero"])
    for c in ("mvendorid", "marchid", "mimpid", "mhartid", "cycle", "instret", "time", "cycleh", "hpmcounter3", "hpmcounter31h"):
        ill("CK-SCS-03", X3, "csrw %s, zero" % c)
    # ---- Sdtrig: four triggers of type 6 (mcontrol6); an idle trigger reads type 6 with every enable bit 0
    TR = "CK-SCS-10"
    s.a("li a1, -1", "csrw 0x7A0, a1", "csrr a0, 0x7A0", "sltiu a0, a0, 4"); s.rec(TR, X3, "a0", 1)       # WARL: always a trigger that exists
    for i in range(4):
        rw("0x7A0", i, cid=TR)
        rw("0x7A1", 0, 0x60000000, cid=TR)
        rw("0x7A2", 0xA5A5A5A0 + i, cid=TR)
        s.a("csrr a0, 0x7A4"); s.rec(TR, X3, "a0", 0x01000040, 0xFF00007F)                                # version 1; types 0 to 6: only 6
        rw("0x7A1", 0x68001000, 0x60000000, 0xF8000007, cid=TR)                                           # dmode (bit 27) needs Debug Mode; nothing enabled
        rw("0x7A1", 0, 0x60000000, cid=TR)
    for i in range(4):                                                                                    # one register per trigger
        s.a("li a1, %d" % i, "csrw 0x7A0, a1", "csrr a0, 0x7A2"); s.rec(TR, X3, "a0", 0xA5A5A5A0 + i)
        s.a("csrw 0x7A2, zero")
    s.a("csrw 0x7A0, zero")
    # ---- counters
    s.a("li a1, 5", "csrw mcountinhibit, a1", "csrr a0, mcountinhibit"); s.rec("CK-SCS-05", X13, "a0", 5, 5)
    s.a("csrr a0, mcycle", "csrr a2, minstret", "nop", "nop", "csrr a1, mcycle", "csrr a3, minstret", "sub a0, a1, a0", "sub a2, a3, a2")
    s.rec("CK-SCS-05", X13, "a0", 0); s.rec("CK-SCS-05", X13, "a2", 0)
    for lo, hi, ulo, uhi in (("mcycle", "mcycleh", "cycle", "cycleh"), ("minstret", "minstreth", "instret", "instreth")):
        s.a("li a1, 0x12345678", "csrw %s, a1" % lo, "li a2, 0x9ABCDEF0", "csrw %s, a2" % hi, "csrr a0, %s" % ulo, "csrr a3, %s" % uhi, "csrr a4, %s" % hi)
        s.rec("CK-SCS-05", X13, "a0", 0x12345678); s.rec("CK-SCS-05", X13, "a3", 0x9ABCDEF0); s.rec("CK-SCS-05", X13, "a4", 0x9ABCDEF0)
    s.a("li a1, -1", "csrw mcycle, a1", "li a2, 6", "csrw mcycleh, a2", "csrw mcountinhibit, zero", "nop", "nop", "nop", "csrr a0, mcycleh"); s.rec("CK-SCS-05", X13, "a0", 7)
    s.a("li a1, -1", "csrw mcountinhibit, a1")
    for i in range(3, 32):
        s.a("li a1, 0x%x" % (0x1000 + i), "csrw mhpmevent%d, zero" % i, "csrw mhpmcounter%d, a1" % i, "csrw mhpmcounter%dh, a1" % i, "csrr a0, mhpmcounter%d" % i, "csrr a2, hpmcounter%d" % i, "sub a2, a2, a0",
            "csrr a3, mhpmcounter%dh" % i, "csrr a4, hpmcounter%dh" % i, "sub a4, a4, a3", "csrr a5, mhpmevent%d" % i)
        s.rec("CK-SCS-05", X13, "a2", 0); s.rec("CK-SCS-05", X13, "a4", 0); s.rec("CK-SCS-05", X13, "a5", 0)     # user view equals machine view
    s.a("csrw mcountinhibit, zero")
    # ---- S and U mode rights
    s.pmp_open()
    s.a("csrw mcounteren, zero", "csrw scounteren, zero")
    ctr = ("cycle", "instret", "hpmcounter3", "cycleh", "instreth", "hpmcounter31")
    s.enter(1)
    for c in ("mstatus", "mhartid", "mepc", "pmpcfg0", "mcounteren"):
        ill("CK-SCS-04", X5, "csrr a0, %s" % c, stay=True)
    for c in ("0x7A0", "0x7A1", "0x7A2", "0x7A4"):
        ill("CK-SCS-10", X3, "csrr a0, %s" % c, stay=True)
    for c in ctr:
        ill("CK-SCS-05", X13, "csrr a0, %s" % c, stay=True)
    ill("CK-SCS-04", X5, "mret", stay=True)
    s.a("li a1, 0x5A", "csrw sscratch, a1", "csrr a0, sscratch"); s.rec("CK-SCS-04", X5, "a0", 0x5A)
    s.a("li a1, -1", "csrw scounteren, a1", "csrr a0, scounteren", "csrw scounteren, zero"); s.rec("CK-SCS-04", X5, "a0", 7, 7)
    s.a("csrr a0, senvcfg", "sfence.vma", "sfence.vma a0", "sfence.vma a0, a1", "sfence.vma zero, a1", "csrr a0, satp"); s.rec("CK-SCS-04", X5, "a0", 0)
    s.leave("CK-SCS-04", X5, 1)
    s.enter(0)
    for c in ("mstatus", "sstatus", "sepc", "satp", "scounteren") + ctr:
        ill("CK-SCS-04", X5, "csrr a0, %s" % c, stay=True)
    for i in ("mret", "sret", "sfence.vma"):
        ill("CK-SCS-04", X5, i, stay=True)
    ill("CK-SCS-10", X3, "csrw 0x7A1, zero", stay=True)
    s.leave("CK-SCS-04", X5, 0)
    s.a("li a1, -1", "csrw mcounteren, a1")
    s.enter(1)
    s.a("csrr a0, cycle", "csrr a1, instret", "csrr a2, hpmcounter3", "csrr a3, cycleh", "li a0, 1"); s.rec("CK-SCS-05", X13, "a0", 1)
    s.leave("CK-SCS-04", X5, 1)
    s.enter(0)
    for c in ctr:
        ill("CK-SCS-05", X13, "csrr a0, %s" % c, stay=True)
    s.leave("CK-SCS-04", X5, 0)
    s.a("li a1, -1", "csrw scounteren, a1")
    s.enter(0)
    s.a("csrr a0, cycle", "csrr a1, instret", "csrr a2, hpmcounter3", "csrr a3, hpmcounter31h", "li a0, 1"); s.rec("CK-SCS-05", X13, "a0", 1)
    s.leave("CK-SCS-04", X5, 0)
    # TVM, TW, TSR
    s.a("li a1, 0x700000", "csrs mstatus, a1")
    s.enter(1)
    for i in ("csrr a0, satp", "csrw satp, zero", "sfence.vma", "wfi", "sret"):
        ill("CK-SCS-04", X5, i, stay=True)
    s.leave("CK-SCS-04", X5, 1)
    s.enter(0)
    ill("CK-SCS-04", X5, "wfi", stay=True)
    s.leave("CK-SCS-04", X5, 0)
    s.a("li a1, 0x700000", "csrc mstatus, a1")
    # menvcfg / senvcfg: CBIE (5:4), CBCFE (6)
    p.line("cbl", [1, 2, 3, 4])
    for m_env, s_env in ((0x00, 0x00), (0x70, 0x00), (0x50, 0x50), (0x70, 0x70), (0x40, 0x70), (0x30, 0x40), (0x70, 0x10)):
        s.a("li a1, 0x%x" % m_env, "csrw menvcfg, a1", "li a1, 0x%x" % s_env, "csrw senvcfg, a1", "csrr a0, senvcfg", "csrr a2, menvcfg", "la a3, cbl")
        s.rec("CK-SCS-07", C15, "a0", s_env, 0x70); s.rec("CK-SCS-07", C15, "a2", m_env, 0x70)
        for mode in (1, 0):
            s.enter(mode)
            inv = (m_env >> 4) & 3 and (mode or (s_env >> 4) & 3)
            cf = m_env & 0x40 and (mode or s_env & 0x40)
            for op, ok in (("cbo.inval (a3)", inv), ("cbo.clean (a3)", cf), ("cbo.flush (a3)", cf)):
                if ok:
                    s.a(op, "lw a0, 4(a3)"); s.rec("CK-SCS-07", C15, "a0", 2)
                else:
                    ill("CK-SCS-07", C15, op, stay=True)
            s.leave("CK-SCS-07", C15, mode)
    s.a("li a1, 0x70", "csrw menvcfg, a1", "csrw senvcfg, a1")
    # delegation to S mode: illegal instruction taken by an S-level handler, sret back to U
    s.a("la t0, swp_s", "csrw stvec, t0", "li t0, 0x4", "csrw medeleg, t0", "li a4, 0", "la s4, sdel_next")
    s.enter(0)
    s.a(".align 2", "sdel_site:", ".word 0xFFFFFFFF", "sdel_next:")
    s.leave("CK-SCS-09", X5, 0)
    s.rec("CK-SCS-09", X5, "a4", ILLEGAL); s.a("la a0, sdel_site", "sub a0, a5, a0"); s.rec("CK-SCS-09", X5, "a0", 0)
    s.a("csrw medeleg, zero", "csrw stvec, s3", "j sdel_end", ".align 2", "swp_s:", "csrr a4, scause", "csrr a5, sepc", "csrw sepc, s4", "sret", "sdel_end:")
    # ---- PMP. Entry order gives the priority: entry 7 = all RWX, entries 0-5 are changed per case
    p.data.append(".align 12"); p.data.append("pm:"); p.data.append(".word " + ", ".join("0x%x" % (0x9000 + i) for i in range(64)))
    s.a("csrw pmpcfg0, zero", "csrw pmpcfg1, zero", "li t0, -1", "csrw pmpaddr7, t0", "li t0, 0x1f000000", "csrw pmpcfg1, t0")
    for i in range(7):
        rw("pmpaddr%d" % i, 0x01234560 + 2 * i, cid="CK-SCS-06", req=X5)
    # PMP grain found with the discovery sequence of the privileged ISA; the grain is a platform choice, 8 bytes or less is required by these items
    s.a("li a1, -1", "csrw pmpaddr0, a1", "csrr a0, pmpaddr0", "ori a0, a0, 1"); s.rec("CK-SCS-06", X5, "a0", 0xFFFFFFFF)
    s.a("csrr a0, pmpaddr7"); s.rec("CK-SCS-06", X5, "a0", 0xFFFFFFFF)
    for i in range(8, 16):
        s.a("csrw pmpaddr%d, t0" % i, "csrr a0, pmpaddr%d" % i); s.rec("CK-SCS-06", X5, "a0", 0)         # 8 entries (HDS 8.2)
    s.a("csrw pmpcfg2, t0", "csrw pmpcfg3, t0", "csrr a0, pmpcfg2", "csrr a1, pmpcfg3"); s.rec("CK-SCS-06", X5, "a0", 0); s.rec("CK-SCS-06", X5, "a1", 0)
    def pmp(cfg0, addrs, probes, name):
        """addrs: entry -> (label offset, NAPOT size bits or None); probes: (offset, load allowed, store allowed), MPRV as S and U."""
        s.a("csrw pmpcfg0, zero")
        for e, (off, low) in addrs.items():
            s.a("la t0, pm", "li t1, %d" % off, "add t0, t0, t1", "srli t0, t0, 2", "ori t0, t0, %d" % low, "csrw pmpaddr%d, t0" % e)
        s.a("li t0, 0x%x" % cfg0, "csrw pmpcfg0, t0", "csrr a0, pmpcfg0"); s.rec("CK-SCS-06", X5, "a0", cfg0)
        for mpp in (0x800, 0):
            for off, ld, st in probes:
                for ok, op, code in ((ld, "lw a0, 0(a3)", ACC_L), (st, "sw a1, 0(a3)", ACC_S)):
                    pre = ["la a3, pm", "addi a3, a3, %d" % off, "li a1, 0x%x" % (0x9000 + off // 4), "li t0, 0x21800", "csrc mstatus, t0", "li t0, 0x%x" % (0x20000 | mpp), "csrs mstatus, t0"]
                    post = ["li t0, 0x21800", "csrc mstatus, t0"]
                    if ok:
                        s.a(*(pre + [op] + post)); s.a("lw a0, 0(a3)"); s.rec("CK-SCS-06", X5, "a0", 0x9000 + off // 4)
                    else:
                        s.trap("CK-SCS-06", X5, code, [op], tval={"label": "pm", "off": off}, pre=pre); s.a(*post)
    # NA4 is selectable only with a 4-byte grain: the A field reads back NA4 or keeps a legal value, never a wrong permission
    s.a("li t0, 0x11", "csrw pmpcfg0, t0", "csrr a0, pmpcfg0", "andi a0, a0, 0x87", "csrw pmpcfg0, zero"); s.rec("CK-SCS-06", X5, "a0", 1)
    pmp(0x00000019, {0: (16, 0)}, [(12, 1, 1), (16, 1, 0), (20, 1, 0), (24, 1, 1)], "NAPOT 8 read-only")
    # with an 8-byte grain (G = 1) no address bit of a NAPOT entry is read-only one: the 8-byte encoding (bit 0 = 0) reads back unchanged
    s.a("csrr a0, pmpaddr0"); s.rec("CK-SCS-06", X5, "a0", 0, 1)
    pmp(0x00000018, {0: (32, 3)}, [(28, 1, 1), (32, 0, 0), (60, 0, 0), (64, 1, 1)], "NAPOT 32 none")
    pmp(0x00000800, {0: (64, 0), 1: (96, 0)}, [(60, 1, 1), (64, 0, 0), (92, 0, 0), (96, 1, 1)], "TOR none")
    pmp(0x0018001B, {0: (128, 0), 2: (128, 7)}, [(128, 1, 1), (136, 0, 0), (188, 0, 0)], "priority of the lower entry")
    pmp(0x0B000000, {2: (0, 0), 3: (200, 0)}, [(0, 1, 1), (196, 1, 1), (200, 1, 1)], "TOR read-write")
    # W=1 with R=0 is reserved; the entry is WARL: any legal value may be read
    s.a("li t0, 0x12", "csrw pmpcfg0, t0", "csrr a0, pmpcfg0", "andi a0, a0, 3", "addi a0, a0, -2", "snez a0, a0", "csrw pmpcfg0, zero"); s.rec("CK-SCS-06", X5, "a0", 1)
    # execute permission: S-mode fetch from an entry without X
    s.a("la t0, pm", "srli t0, t0, 2", "ori t0, t0, 1", "csrw pmpaddr0, t0", "li t0, 0x1b", "csrw pmpcfg0, t0")
    s.a("la t0, pm", "csrw mepc, t0", "li t0, 0x1800", "csrc mstatus, t0", "li t0, 0x800", "csrs mstatus, t0")
    s.trap("CK-SCS-06", X5, ACC_F, ["mret"], tval={"label": "pm"}, epc={"label": "pm"})
    # locked entries bind M mode too and ignore writes until reset (last PMP items)
    s.a("la t0, pm", "addi t0, t0, 240", "srli t0, t0, 2", "ori t0, t0, 1", "csrw pmpaddr0, t0", "li t0, 0x98", "csrw pmpcfg0, t0", "la a3, pm", "addi a3, a3, 240", "li a1, 1")
    s.trap("CK-SCS-06", X5, ACC_L, ["lw a0, 0(a3)"], tval={"label": "pm", "off": 240}); s.trap("CK-SCS-06", X5, ACC_S, ["sw a1, 0(a3)"], tval={"label": "pm", "off": 240})
    # HDS 14.6 F3: LR keeps the store cause in rtl/rv32_profile
    s.trap("CK-SCS-06", X5, [ACC_L, ACC_S], ["lr.w a0, (a3)"], tval={"label": "pm", "off": 240}); s.trap("CK-SCS-06", X5, ACC_S, ["amoadd.w a0, a1, (a3)"], tval={"label": "pm", "off": 240})
    s.a("csrw pmpcfg0, zero", "csrr a0, pmpcfg0", "csrr a1, pmpaddr0", "csrw pmpaddr0, zero", "csrr a2, pmpaddr0", "sub a2, a2, a1"); s.rec("CK-SCS-06", X5, "a0", 0x98); s.rec("CK-SCS-06", X5, "a2", 0)
    s.a("la t0, pm", "addi t0, t0, 224", "srli t0, t0, 2", "csrw pmpaddr1, t0", "la t0, pm", "addi t0, t0, 232", "srli t0, t0, 2", "csrw pmpaddr2, t0", "li t0, 0x880098", "csrw pmpcfg0, t0",
        "csrr a1, pmpaddr1", "csrw pmpaddr1, zero", "csrr a0, pmpaddr1", "sub a0, a0, a1", "la a3, pm", "addi a3, a3, 228")
    s.rec("CK-SCS-06", X5, "a0", 0)                                   # pmpaddr[i-1] is locked by a locked TOR entry i
    s.trap("CK-SCS-06", X5, ACC_L, ["lw a0, 0(a3)"], tval={"label": "pm", "off": 228})
    # ---- mstatush.MBE is WARL: this cluster does not support big-endian data (proposed decision, BUG-025), so it reads 0 after a write of 1
    p.line("be", [0x04030201, 0, 0, 0])
    s.a("la a3, be", "li a4, 0x20", "li a7, 0x11223344", "csrs 0x310, a4", "csrr s1, 0x310", "lw a0, 0(a3)", "lh a1, 0(a3)", "lhu a2, 2(a3)", "lb a5, 1(a3)", "sw a7, 4(a3)", "sh a7, 8(a3)", "sb a7, 12(a3)",
        "addi a3, a3, 4", "amoadd.w s2, zero, (a3)", "addi a3, a3, -4", "csrc 0x310, a4", "andi s1, s1, 0x20")
    for r, v in (("s1", 0), ("a0", 0x04030201), ("a1", 0x0201), ("a2", 0x0403), ("a5", 2), ("s2", 0x11223344)):
        s.rec("CK-SCS-08", X3, r, v)
    for off, v in ((4, 0x11223344), (8, 0x3344), (12, 0x44)):
        s.a("lw a0, %d(a3)" % off); s.rec("CK-SCS-08", X3, "a0", v)
    s.finish(); p.end(1)
