"""
AI-GENERATED (Claude Opus 5.6, 2026-12-26) testcase source - candidate (R-117, R-231); engineer review pending (R-284).
Coverage-closure test: the need for it came from uncovered code; stimulus classes and every expected value come from the
RISC-V ISA specifications, the RV32 HDS, REF-001 and the independent models only (R-103). Not part of the approved vplan yet.

| Field | Content |
|---|---|
| Test ID and title | t_rv32d_cvl_wback_error - Error on the write-back of a dirty L1 line: load, CBO.CLEAN and FENCE.I |
| Priority and rationale | high; error recovery of modified data, blocked in the plan because no boundary stimulus was known (Q-G0-05) |
| Requirements and features | REQ-MEM-012, REQ-MEM-017, REQ-MEM-018, REQ-ERR-001, REQ-MEM-016; functions mesi_coherence, cbo_precise_fault, fence_i |
| DUT configuration and preconditions | CFG-RV32-2 (any timing profile) |
| Software flow | per group of 10 lines: the owner modifies the lines; the other hart executes 24 code blocks of the same LLC sets, so that the LLC may drop its copy (instruction fetches use no directory entry) while the owner keeps the modified one; then a load of the other hart, a CBO.CLEAN of the other hart or a FENCE.I of the owner needs the write-back; every trapped access is repeated. Group dv: the reader loads 15 other lines of the same directory set, so that a directory replacement needs the write-back |
| Stimulus | the memory answers the second external read of each line (the LLC write-allocate read; option A of Q-G0-05) with SLVERR |
| Expected outcome | an access either completes or takes its precise trap; no modified word is lost; the repeated access completes |
| Defect/fault targeted | lost modified data after a failed write-back, wrong cause, epc or tval, success reported for a failed write-back, hang after ABORT |
| Checker/oracle | evaluate_run kinds slots, bfm_event, tohost; which lines the LLC drops is not specified, so 'trap' and 'no trap' are both allowed per line, but at least one trap must occur |
| Reproducibility | deterministic; SEED and plusargs in tests/generated/t_rv32d_cvl_wback_error/plusargs.txt |
| Waveform | N/A: outside the ten R-283 priority tests |

| Check ID | Requirement / clause | Expected observation |
|---|---|---|
| CK-WBE-01 | REQ-MEM-012 | load of a line whose owner write-back fails: load access fault at the load, or the owner's data |
| CK-WBE-02 | REQ-MEM-012 | the repeated load returns the owner's data: the owner kept M |
| CK-WBE-03 | REQ-MEM-017 | CBO.CLEAN: store/AMO access fault with exact epc and tval, or completion |
| CK-WBE-04 | REQ-MEM-016 | the repeated CBO.CLEAN completes and the owner's data are read back |
| CK-WBE-05 | REQ-MEM-018 | FENCE.I: cause 24, epc of the FENCE.I, tval = base of a modified line, or completion |
| CK-WBE-06 | REQ-MEM-018 | FENCE.I completes after at most one failure per line; all data intact in both harts |
| CK-WBE-09 | REQ-MEM-012 | load whose directory victim cannot be written back: load access fault at the load, or completion; the repeated load completes and the owner's data are intact |
| CK-WBE-07 | REQ-ERR-001 | errors were injected and at least one was reported as a trap |
| CK-WBE-08 | REQ-MEM-020 | both harts finish within the budget |
"""
TEST = 't_rv32d_cvl_wback_error'
SEED = 1
KIND = 'cpu'

from rv32d_lib import L
from sweep_lib import Sweep

N, NC, FAR = 10, 24, 0x8000                          # 32 KiB apart: same L1, directory and LLC set for every geometry of the HDS
BASES = {"ld": 0x80400E00, "cl": 0x80500E00, "fi": 0x80600E00, "dv": 0x80700E00}
CODE = 0x80900E00                            # 10 lines of NOP, then RET, repeated every 32 KiB


def build(p):
    p.plusargs.update({"TIMEOUT_CYCLES": 3000000})
    s = Sweep(p); s.pmp_open()
    p.word("wgo", 0); p.word("wbad", 0)
    step = [0]
    def sync(a, b):                          # hart a has finished, hart b continues
        step[0] += 1
        p.asm(a, "fence"); p.flag_set(a, "wgo", step[0]); p.flag_wait(b, "wgo", step[0])
    X = lambda g, i: BASES[g] + 16 * i
    val = lambda g, i: (0x51000000 if g == "ld" else 0x52000000 if g == "cl" else 0x53000000 if g == "fi" else 0x54000000) + 0x111 * i
    def fetch(h):                            # fetch the code blocks: replaces the LLC sets of the lines
        l = p.label("wcd")
        p.asm(h, "li a1, 0x%x" % CODE, "li a2, %d" % NC, "li a3, 0x%x" % FAR, "%s:" % l, "jalr ra, 0(a1)", "add a1, a1, a3", "addi a2, a2, -1", "bnez a2, %s" % l)
    p.asm(0, "li a1, 0x%x" % CODE, "li a2, %d" % NC, "li a3, 0x%x" % FAR, "li a4, 0x13", "li a5, 0x8067", "wcs:",
          *["sw %s, %d(a1)" % ("a5" if w == 4 * N - 1 else "a4", 4 * w) for w in range(4 * N)],
          *[x for i in range(N) for x in ("addi a6, a1, %d" % (16 * i), "cbo.flush (a6)")],
          "add a1, a1, a3", "addi a2, a2, -1", "bnez a2, wcs", "fence.i")
    sync(0, 1); p.asm(1, "fence.i"); sync(1, 0)
    p.asm(0, "li s4, 0")                     # number of traps seen by hart 0
    def count(a):                            # adds the trap count of record a
        s.a("li a1, 0x%x" % a, "lw a2, 12(a1)", "add s4, s4, a2")
    for g in ("ld", "cl", "fi", "dv"):
        own, far = (0, 1) if g == "fi" else (1, 0)
        for i in range(N):
            p.mem_rules.append("ERR R %x %x 2 1 2" % (X(g, i), X(g, i) + 15))
        if far:                              # the reader is hart 1
            sync(0, 1)
        if g == "dv":
            for k in range(1, 9):
                p.asm(far, "li a1, 0x%x" % (BASES[g] + FAR * k), *["lw a2, %d(a1)" % (16 * i) for i in range(N)])
        sync(far, own)
        p.asm(own, "li a1, 0x%x" % BASES[g])
        for i in range(N):
            p.asm(own, "li a2, 0x%x" % val(g, i), "sw a2, %d(a1)" % (16 * i + 4 * (i % 4)))
        sync(own, far)
        if g != "dv":
            fetch(far)
        if far:
            sync(1, 0)
        for i in range(N) if g in ("ld", "cl") else ():
            ea = X(g, i) + 4 * (i % 4)
            ins, code = ("lw a3, 0(a1)", 5) if g == "ld" else ("cbo.clean (a1)", 7)
            cid, req = ("CK-WBE-01", "REQ-MEM-012") if g == "ld" else ("CK-WBE-03", "REQ-MEM-017")
            pre = ["li a1, 0x%x" % ea, "li a3, 0x%x" % val(g, i)]
            a = s.trap(cid, req, [0, code], [ins], pre=pre)
            s.expect(cid, req, a + 4, [0, ea]); s.expect(cid, req, a + 8, [0, L("site_%d" % (p.uid - 1))])
            count(a)
            if g == "ld":
                s.rec(cid, req, "a3", val(g, i))
            c2, r2 = ("CK-WBE-02", "REQ-MEM-012") if g == "ld" else ("CK-WBE-04", "REQ-MEM-016")
            a = s.trap(c2, r2, [0], [ins], pre=pre)
            s.expect(c2, r2, a + 12, 0)
            s.a("li a1, 0x%x" % ea, "li a3, 0", "la s6, %s" % ("wrd%d%s" % (i, g)), "lw a3, 0(a1)", "wrd%d%s:" % (i, g))
            s.rec(c2, r2, "a3", val(g, i))
        if g == "fi":
            lines = [X(g, i) for i in range(N)]
            for t in range(N + 1):
                last = t == N
                cid = "CK-WBE-06" if last else "CK-WBE-05"
                a = s.trap(cid, "REQ-MEM-018", [0] if last else [0, 24], ["fence.i"])
                if last:
                    s.expect(cid, "REQ-MEM-018", a + 12, 0)
                else:
                    s.expect(cid, "REQ-MEM-018", a + 4, [0] + lines); s.expect(cid, "REQ-MEM-018", a + 8, [0, L("site_%d" % (p.uid - 1))])
                count(a)
        if g == "dv":
            for i in range(0, N, 3):
                for k in range(9, 16):
                    ea = X(g, i) + FAR * k
                    for again in (0, 1):
                        a = s.trap("CK-WBE-09", "REQ-MEM-012", [0] if again else [0, 5], ["lw a3, 0(a1)"], pre=["li a1, 0x%x" % ea, "li a3, 0"])
                        if again:
                            s.rec("CK-WBE-09", "REQ-MEM-012", "a3", 0)
                        else:
                            s.expect("CK-WBE-09", "REQ-MEM-012", a + 4, [0, ea]); count(a)
    # hart 0, then hart 1, read every word again. An error that was not used so far may still hit the refill of the word
    # or the write-back of a directory victim: three reads may fail, the read after them may not.
    for g in BASES:
        for i in range(N):
            ea = X(g, i) + 4 * (i % 4)
            for _ in range(3):
                a = s.trap("CK-WBE-09", "REQ-MEM-012", [0, 5], ["lw a3, 0(a1)"], pre=["li a1, 0x%x" % ea])
                s.expect("CK-WBE-09", "REQ-MEM-012", a + 4, [0, ea]); count(a)
            s.a("li a1, 0x%x" % ea, "li a3, 0", "la s6, wfin%d%s" % (i, g), "lw a3, 0(a1)", "wfin%d%s:" % (i, g), "li a4, 0x%x" % val(g, i), "xor a3, a3, a4")
            s.rec("CK-WBE-06", "REQ-MEM-018", "a3", 0)
    sync(0, 1)
    p.asm(1, "li a5, 0")
    for g in BASES:
        for i in range(N):
            p.asm(1, "li a1, 0x%x" % (X(g, i) + 4 * (i % 4)), "lw a3, 0(a1)", "lw a3, 0(a1)", "lw a3, 0(a1)", "li a3, 0", "lw a3, 0(a1)", "li a4, 0x%x" % val(g, i), "xor a3, a3, a4", "or a5, a5, a3")
    p.asm(1, "la a1, wbad", "sw a5, 0(a1)"); sync(1, 0)
    s.a("la a1, wbad", "lw a3, 0(a1)"); s.rec("CK-WBE-06", "REQ-MEM-018", "a3", 0)
    s.a("snez a3, s4"); s.rec("CK-WBE-07", "REQ-ERR-001", "a3", 1)
    p.check("CK-WBE-07b", "REQ-ERR-001", "bfm_event", port="mem", event="err_r", min=1)
    p.check("CK-WBE-08", "REQ-MEM-020", "tohost", code=1)
    s.finish(); p.end(1)
