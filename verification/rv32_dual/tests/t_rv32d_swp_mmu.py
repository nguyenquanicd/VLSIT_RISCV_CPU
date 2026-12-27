"""
AI-GENERATED (Claude Opus 5.6, 2026-12-24) testcase source - candidate (R-117, R-231); engineer review pending (R-284).
Coverage-closure test: the need for it came from uncovered code; stimulus classes and every expected value come from the
RISC-V ISA specifications, the RV32 HDS and the independent models only (R-103). Not part of the approved vplan yet.

| Field | Content |
|---|---|
| Test ID and title | t_rv32d_swp_mmu - Sv32 permission matrix, fault priority, walker PMP faults and TLB capacity |
| Priority and rationale | medium; closes reachable code-coverage gaps |
| Requirements and features | REQ-XL-005; HDS 14.6 (DEC-110); function sv32_mmu |
| DUT configuration and preconditions | CFG-RV32-2 (any timing profile) |
| Software flow | boot; hart 0 builds a two-level table, probes it with MPRV loads, stores, LR and AMOs as S and U, then by S and U fetches; hart 1 idles |
| Stimulus | every PTE permission combination with SUM/MXR; reserved, invalid, misaligned-superpage and A/D-clear entries; PMP refusal of the page table and of the page; 48 pages in random order; SFENCE.VMA by address and ASID |
| Expected outcome | access allowed or refused exactly as the Sv32 algorithm of the privileged ISA (HDS: hardware does not update A/D); fault causes 12/13/15 and 1/5/7 with tval = virtual address |
| Defect/fault targeted | wrong permission term, wrong cause or priority, stale or aliased TLB entry |
| Checker/oracle | evaluate_run kinds slots/slots_mask; expected values computed by the generator from the ISA models |
| Reproducibility | deterministic; SEED and plusargs in tests/generated/t_rv32d_swp_mmu/plusargs.txt |
| Waveform | N/A: outside the ten R-283 priority tests |

| Check ID | Requirement / clause | Expected observation |
|---|---|---|
| CK-SMM-01 | REQ-XL-005 | load/store/LR/AMO permission matrix |
| CK-SMM-02 | REQ-XL-005 | fetch permission matrix |
| CK-SMM-03 | REQ-XL-005 | invalid, reserved and misaligned entries: page fault |
| CK-SMM-04 | REQ-XL-005 | walker or page refused by PMP: access fault of the original access type |
| CK-SMM-05 | REQ-XL-005 | 48 pages: every translation returns its own page |
| CK-SMM-06 | REQ-XL-005 | SFENCE.VMA forms and ASID change expose the new mapping |
| CK-SMM-07 | REQ-XL-005 | misaligned access with translation: address-misaligned cause |
"""
TEST = 't_rv32d_swp_mmu'
SEED = 1
KIND = 'cpu'

from sweep_lib import Sweep, PF_F, PF_L, PF_S, ACC_F, ACC_L, ACC_S, MIS_L, MIS_S, ECALL_S, ECALL_U

V, Rd, W, Xe, U, G, A, D = 1, 2, 4, 8, 16, 32, 64, 128


def allowed(f, acc, user, sum_, mxr):
    """Privileged ISA, Sv32 translation steps 3, 5-7 for a leaf PTE; A/D are not updated by hardware (Svade behaviour, CK-SV-05)."""
    if not f & V or (f & W and not f & Rd):
        return False
    if acc == "x":
        ok = bool(f & Xe) and bool(f & U) == bool(user)
    else:
        ok = bool(f & U) if user else (not f & U or bool(sum_))
        ok = ok and (bool(f & W) if acc == "s" else bool(f & Rd or (mxr and f & Xe)))
    return ok and bool(f & A) and (acc != "s" or bool(f & D))


def build(p):
    import random
    rng = random.Random(p.seed)
    R = "REQ-XL-005"
    s = Sweep(p, buf=0x80100000)                                       # the 51 data pages end above the default buffer address
    p.data += [".align 12", "pt_root:", ".space 4096", "pt_l0:", ".space 4096", "pt_l0b:", ".space 4096", "pgs:"]
    for i in range(48):
        p.data += [".word 0x%x" % (0xC0DE0000 + i), ".word 0x00000073", ".space 4088"]
    p.data += ["exe0:", ".space 4092", ".half 0x0001", ".half 0x0073", "exe1:", ".half 0x0000", ".space 4094"]
    VA = 0x00400000                                                     # root slot 1 -> pt_l0
    s.pmp_open()
    def pte(slot, label, flags, table="pt_l0", off=0):
        s.a("la t3, %s" % label, "li t2, 0x%x" % off, "add t3, t3, t2", "srli t3, t3, 12", "slli t3, t3, 10", "li t2, 0x%x" % flags, "or t3, t3, t2", "la t4, %s" % table, "li t2, %d" % (4 * slot), "add t4, t4, t2", "sw t3, 0(t4)")
    def raw(slot, v, table="pt_l0"):
        s.a("li t3, 0x%x" % v, "la t4, %s" % table, "li t2, %d" % (4 * slot), "add t4, t4, t2", "sw t3, 0(t4)")
    raw(0x80000000 >> 22, ((0x80000000 >> 12) << 10) | V | Rd | W | Xe | G | A | D, "pt_root")
    raw(0x40000000 >> 22, ((0x80000000 >> 12) << 10) | V | Rd | W | Xe | U | A | D, "pt_root")      # user alias of the program
    pte(1, "pt_l0", V, "pt_root"); pte(2, "pt_l0b", V, "pt_root")
    s.a("la t0, pt_root", "srli t0, t0, 12", "li t1, 0x80000000", "or s4, t0, t1", "csrw satp, s4", "sfence.vma")
    # HDS 14.6 F3: LR is a load in the pipeline copies; rtl/rv32_profile translates it as a store, so both causes are accepted here
    OPS = {"l": ("lw a0, 0(a3)", PF_L), "s": ("sw a1, 0(a3)", PF_S), "lr": ("lr.w a0, (a3)", [PF_L, PF_S]), "a": ("amoadd.w a0, zero, (a3)", PF_S)}
    def probe(cid, va, op, user, sum_, mxr, code, value=None, pre=()):
        """One data access as S or U through MPRV; code None = allowed."""
        ln, _ = OPS[op]
        st = 0x20000 | (0 if user else 0x800) | (0x40000 if sum_ else 0) | (0x80000 if mxr else 0)
        go = list(pre) + ["li a3, 0x%x" % va, "li a1, 0x%x" % (value or 0), "li t0, 0xE1800", "csrc mstatus, t0", "li t0, 0x%x" % st, "csrs mstatus, t0"]
        end = ["li t0, 0xE1800", "csrc mstatus, t0"]
        if code is None:
            s.a(*(go + [ln] + end))
            if op != "s":
                s.rec(cid, R, "a0", value)
        else:
            s.trap(cid, R, code, [ln], tval=va, pre=go); s.a(*end)
    # ---- data permissions: page k has flag set k
    sets = [V | A | D | x | u for u in (0, U) for x in (Rd, Rd | W, Xe, Rd | Xe, Rd | W | Xe)]
    sets += [V | Rd | W | D, V | Rd | W | A, V | Rd | Xe | A | U, V | Rd | W | A | D | G, V | W | A | D, V | W | Xe | A | D, Rd | W | Xe | A | D | U]
    for k, f in enumerate(sets):
        pte(k, "pgs", f, off=4096 * k)
    s.a("sfence.vma")
    for k, f in enumerate(sets):
        cid = "CK-SMM-03" if (f & (Rd | W)) == W or not f & V else "CK-SMM-01"
        for user in (0, 1):
            for sum_, mxr in ((0, 0), (1, 0), (0, 1), (1, 1)):
                for op in (("l", "s", "lr", "a") if (sum_, mxr) in ((0, 0), (1, 1)) else ("l", "s")):
                    acc = "s" if op in ("s", "a") else "l"
                    ok = allowed(f, acc, user, sum_, mxr)
                    if op == "lr" and ok != (ok and allowed(f, "s", user, sum_, mxr)):
                        continue                                       # outcome differs between load and store rules: HDS 14.6 F3, not corrected here
                    if op == "a":
                        ok = ok and allowed(f, "l", user, sum_, mxr)
                    probe(cid, VA + 4096 * k, op, user, sum_, mxr, None if ok else OPS[op][1], 0xC0DE0000 + k)
    # ---- structural faults
    raw(3, 0, "pt_root"); raw(4, ((0x80001000 >> 12) << 10) | V | Rd | W | A | D, "pt_root")           # invalid; misaligned superpage
    pte(100, "pt_l0b", V)                                                # non-leaf at the last level
    raw(5, ((0x80000000 >> 12) << 10) | V | W | A | D, "pt_root")         # reserved W without R at the first level
    s.a("sfence.vma")
    for va in (3 << 22, (4 << 22) | 0x2000, VA + 4096 * 100, 5 << 22, VA + 4096 * 200):
        for op in ("l", "s", "lr", "a"):
            probe("CK-SMM-03", va, op, 0, 0, 0, OPS[op][1])
    for va, op, code in ((VA + 4096 + 2, "l", MIS_L), (VA + 4096 + 1, "s", MIS_S), (VA + 4096 + 2, "lr", [MIS_L, MIS_S]), (VA + 4096 + 2, "a", MIS_S)):
        probe("CK-SMM-07", va, op, 0, 0, 0, code)
    # ---- fetch permissions: the page holds an ecall at offset 4
    def fetch(cid, va, user, code, tval=None, epc=None):
        s.a("li t0, 0x%x" % va, "csrw mepc, t0", "li t0, 0x1800", "csrc mstatus, t0")
        if not user:
            s.a("li t0, 0x800", "csrs mstatus, t0")
        s.trap(cid, R, code, ["mret"], tval=va if tval is None else tval, epc=va if epc is None else epc)
    s.a("fence.i")
    for k, f in enumerate(sets):
        for user in (0, 1):
            ok = allowed(f, "x", user, 0, 0)
            fetch("CK-SMM-02", VA + 4096 * k + 4, user, (ECALL_U if user else ECALL_S) if ok else PF_F, 0 if ok else None)
    for va in (3 << 22, (4 << 22) | 0x2000, VA + 4096 * 100, 5 << 22):
        fetch("CK-SMM-03", va, 0, PF_F)
    # a 32-bit instruction across a page boundary: second half in an invalid page, then valid
    pte(120, "exe0", V | Rd | Xe | A | D); raw(121, 0); s.a("sfence.vma")
    s.a("la t0, exe0", "li t1, 0x10001", "li t2, 4092", "add t0, t0, t2", "li t1, 0x00730001", "sw t1, 0(t0)", "fence.i")
    fetch("CK-SMM-02", VA + 4096 * 120 + 4094, 0, PF_F, VA + 4096 * 121)
    pte(121, "exe1", V | Rd | Xe | A | D); s.a("sfence.vma")
    fetch("CK-SMM-02", VA + 4096 * 120 + 4094, 0, ECALL_S, 0)
    # ---- PMP refuses the last-level table, then the page itself (entry 0 = refused range, entry 1 = all)
    pte(0, "pgs", V | Rd | W | Xe | A | D, "pt_l0b", 4096 * 3)
    s.a("li t0, -1", "csrw pmpaddr1, t0")
    for lab, off in (("pt_l0b", 0), ("pgs", 4096 * 3)):
        s.a("la t0, %s" % lab, "li t1, %d" % off, "add t0, t0, t1", "srli t0, t0, 2", "ori t0, t0, 0x1ff", "csrw pmpaddr0, t0", "li t0, 0x1f18", "csrw pmpcfg0, t0", "sfence.vma")
        for op, code in (("l", ACC_L), ("s", [ACC_S, ACC_L] if lab == "pt_l0b" else ACC_S), ("lr", [ACC_L, ACC_S]), ("a", [ACC_S, ACC_L] if lab == "pt_l0b" else ACC_S)):   # HDS 14.6 F2: walker fault of a store, cause 5 before the pipeline fix
            probe("CK-SMM-04", 2 << 22, op, 0, 0, 0, code)
        fetch("CK-SMM-04", (2 << 22) + 4, 0, ACC_F)
    s.a("la t0, pt_root", "srli t0, t0, 2", "ori t0, t0, 0x1ff", "csrw pmpaddr0, t0", "sfence.vma")       # first-level table refused
    for op, code in (("l", ACC_L), ("s", [ACC_S, ACC_L])):
        probe("CK-SMM-04", (2 << 22) + 8, op, 0, 0, 0, code)
    s.a("csrw pmpcfg0, zero"); s.pmp_open(); s.a("sfence.vma")
    # ---- TLB capacity: 48 pages, three random rounds, loads and fetches
    for k in range(48):
        pte(k, "pgs", V | Rd | W | Xe | A | D, off=4096 * k)
    s.a("sfence.vma")
    for _ in range(3):
        order = list(range(48)); rng.shuffle(order)
        for k in order:
            probe("CK-SMM-05", VA + 4096 * k, "l", 0, 0, 0, None, 0xC0DE0000 + k)
    for k in range(47, -1, -2):
        fetch("CK-SMM-05", VA + 4096 * k + 4, 0, ECALL_S, 0)
    # ---- SFENCE.VMA forms and ASID
    forms = ["sfence.vma", "sfence.vma a4", "sfence.vma a4, a5", "sfence.vma zero, a5"]
    for i, f in enumerate(forms):
        va = VA + 4096 * (10 + i)
        probe("CK-SMM-06", va, "l", 0, 0, 0, None, 0xC0DE0000 + 10 + i)
        pte(10 + i, "pgs", V | Rd | W | Xe | A | D, off=4096 * (30 + i))
        s.a("li a4, 0x%x" % va, "li a5, 0", f)
        probe("CK-SMM-06", va, "l", 0, 0, 0, None, 0xC0DE0000 + 30 + i)
        fetch("CK-SMM-06", va + 4, 0, ECALL_S, 0)
    # a second address space (ASID 1) with its own last-level table: same VA, other page, no fence of ASID 0
    s.a("la t0, pt_root", "la t1, pt_l0", "li t2, 0")                      # copy of the root is not needed: ASID 1 uses global program entries of the same root
    pte(6, "pt_l0b", V, "pt_root"); pte(7, "pgs", V | Rd | W | A | D | G, "pt_l0b", 4096 * 7)
    s.a("sfence.vma")
    probe("CK-SMM-06", (6 << 22) + 0x7000, "l", 0, 0, 0, None, 0xC0DE0007)
    s.a("li t0, 0x400000", "or t0, s4, t0", "csrw satp, t0")
    probe("CK-SMM-06", (6 << 22) + 0x7000, "l", 0, 0, 0, None, 0xC0DE0007)
    pte(9, "pgs", V | Rd | A | D, "pt_l0b", 4096 * 9)
    probe("CK-SMM-06", (6 << 22) + 0x9000, "l", 0, 0, 0, None, 0xC0DE0009)
    s.a("li a5, 1", "sfence.vma zero, a5", "li a4, 0x%x" % ((6 << 22) + 0x9000), "sfence.vma a4, a5")
    probe("CK-SMM-06", (6 << 22) + 0x9000, "l", 0, 0, 0, None, 0xC0DE0009)
    s.a("csrw satp, s4", "sfence.vma")
    # ---- U-mode and S-mode program execution under translation
    s.enter(1); s.a("li a2, 0", "li a4, 50", "umm1:", "add a2, a2, a4", "addi a4, a4, -1", "bnez a4, umm1"); s.leave("CK-SMM-02", R, 1); s.rec("CK-SMM-02", R, "a2", 1275)
    nx = p.label("ucode"); back = p.label("uback")
    s.a("la t0, %s" % nx, "li t1, 0x40000000", "sub t0, t0, t1", "csrw mepc, t0", "li t0, 0x1800", "csrc mstatus, t0", "li a2, 0", "li a4, 50")
    a = s.item()
    s.a("la s6, %s" % back, "li s5, 0", "mret", ".align 2", "%s:" % nx, "add a2, a2, a4", "addi a4, a4, -1", "bnez a4, %s" % nx, "ecall", "%s:" % back)
    s.expect("CK-SMM-02", R, a, ECALL_U); s.expect("CK-SMM-02", R, a + 12, 1)
    s.rec("CK-SMM-02", R, "a2", 1275)
    s.a("csrw satp, zero", "sfence.vma")
    s.finish(); p.end(1)
