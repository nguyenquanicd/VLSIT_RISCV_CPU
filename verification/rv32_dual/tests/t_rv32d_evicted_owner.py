"""
AI-GENERATED (Claude Opus 5.6, 2026-12-24) testcase source - candidate (R-117, R-231); engineer review pending (R-284).
Coverage-closure test: the need for it came from uncovered code; stimulus classes and every expected value come from the
RISC-V ISA specifications, the RV32 HDS and the independent models only (R-103). Not part of the approved vplan yet.

| Field | Content |
|---|---|
| Test ID and title | t_rv32d_evicted_owner - Reload of a line that its own hart modified and its L1 evicted |
| Priority and rationale | medium; closes reachable code-coverage gaps |
| Requirements and features | REQ-MEM-008, REQ-MEM-001; base 10.2.2 (MESI table); function directory |
| DUT configuration and preconditions | CFG-RV32-2 (any timing profile) |
| Software flow | boot; hart 0 modifies 16 lines, evicts them with loads of 12 other lines of the same L1 set, reloads them, modifies them again; hart 1 reads them and modifies them; hart 0 reads them back |
| Stimulus | dirty eviction leaves a stale-positive owner entry (allowed by REQ-MEM-008); 6 conflicting lines per directory set, so no directory replacement clears the entry |
| Expected outcome | every reload returns the stored word without a trap; the later store is seen by the other hart and the other way round |
| Defect/fault targeted | grant of a stale state to a load, access fault on normal memory, lost E-to-M ownership |
| Checker/oracle | evaluate_run kinds slots/slots_mask; expected values computed by the generator from the ISA models |
| Reproducibility | deterministic; SEED and plusargs in tests/generated/t_rv32d_evicted_owner/plusargs.txt |
| Waveform | N/A: outside the ten R-283 priority tests |

| Check ID | Requirement / clause | Expected observation |
|---|---|---|
| CK-EVO-01 | REQ-MEM-008 | reload after the own dirty eviction: no trap, stored data |
| CK-EVO-02 | REQ-MEM-001 | second store after the reload, seen by hart 1 |
| CK-EVO-03 | REQ-MEM-001 | store of hart 1, seen by hart 0 |
| CK-EVO-04 | REQ-MEM-008 | reload after a clean eviction: no trap, current data |
| CK-EVO-05 | REQ-MEM-001 | atomic after the own dirty eviction: old value returned |
"""
TEST = 't_rv32d_evicted_owner'
SEED = 1
KIND = 'cpu'

def build(p):
    from sweep_lib import Sweep
    s = Sweep(p); s.pmp_open()
    B, N = 0x80300000, 16                                                # line k: 64 bytes apart (16 different L1 and directory sets)
    p.word("ego", 0)
    s.a("li s5, 0")
    def evict():
        for w in range(12):                                              # 12 other lines of each set, 4 KiB apart
            s.a("li a1, 0x%x" % (B + 0x10000 + 0x1000 * w), *["lw a2, %d(a1)" % (64 * k) for k in range(N)])
    def guarded(cid, req, lines, reg, val):                              # an unexpected trap continues after the access and is counted in the record
        n = p.label("evo"); s.a("la s6, %s" % n, "li %s, 0" % reg, *(lines + ["%s:" % n])); s.rec(cid, req, reg, val)
    def sts(tag):
        s.a("li a1, 0x%x" % B)
        for k in range(N):
            s.a("li a2, 0x%x" % (tag + k), "sw a2, %d(a1)" % (64 * k))
    sts(0x5A000000); evict()
    for k in range(N):
        guarded("CK-EVO-01", "REQ-MEM-008", ["li a1, 0x%x" % (B + 64 * k), "lw a3, 0(a1)"], "a3", 0x5A000000 + k)
    evict()
    for k in range(N):
        guarded("CK-EVO-04", "REQ-MEM-008", ["li a1, 0x%x" % (B + 64 * k), "lw a3, 0(a1)"], "a3", 0x5A000000 + k)
    sts(0x5B000000); s.a("fence")
    p.flag_set(0, "ego", 1); p.flag_wait(1, "ego", 1)
    p.asm(1, "li a1, 0x%x" % B, "li a2, 0")
    for k in range(N):
        p.asm(1, "lw a3, %d(a1)" % (64 * k), "li a4, 0x%x" % (0x5B000000 + k), "xor a4, a4, a3", "or a2, a2, a4", "li a4, 0x%x" % (0x5C000000 + k), "sw a4, %d(a1)" % (64 * k))
    p.word("eres", 0); p.asm(1, "la a5, eres", "ori a2, a2, 0", "sw a2, 0(a5)", "fence")
    p.flag_set(1, "ego", 2); p.flag_wait(0, "ego", 2)
    s.a("la a5, eres", "lw a3, 0(a5)"); s.rec("CK-EVO-02", "REQ-MEM-001", "a3", 0)
    for k in range(N):
        guarded("CK-EVO-03", "REQ-MEM-001", ["li a1, 0x%x" % (B + 64 * k), "lw a3, 0(a1)"], "a3", 0x5C000000 + k)
    sts(0x5D000000); evict()
    for k in range(N):
        guarded("CK-EVO-05", "REQ-MEM-001", ["li a1, 0x%x" % (B + 64 * k), "li a4, 5", "amoadd.w a3, a4, (a1)"], "a3", 0x5D000000 + k)
    s.finish(); p.end(1)
