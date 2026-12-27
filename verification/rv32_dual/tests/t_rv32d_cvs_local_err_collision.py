"""
AI-GENERATED (Claude Opus 5.6, 2026-12-26) testcase source - candidate (R-117, R-231); engineer review pending (R-284).
Coverage-closure test: the need for it came from uncovered code; stimulus classes and every expected value come from the
RISC-V ISA specifications, the HDS and the independent models only (R-103). Not part of the approved vplan yet.

| Field | Content |
|---|---|
| Test ID and title | t_rv32d_cvs_local_err_collision - Local DECERR responses while cache and instruction refills return |
| Priority and rationale | medium; region_routing makes one unmapped access at a time on a quiet bus, so the error response never waits for another response |
| Requirements and features | REQ-IF-011, REQ-ERR-001, REQ-ERR-002, PROTO-AXI4-A3.2, PROTO-AXI4-A6; feature axi_route |
| DUT configuration and preconditions | CFG-RV32-2 (any timing profile), default region table; 0x20000000 is in no region |
| Software flow | hart 0: per step, three stores and one load that miss the L1, 0 to 11 filler instructions, then one lw, sw or amoadd.w to an unmapped address, followed by code that was never fetched; after each trap the loaded word is recorded; at the end every stored word is read back |
| Stimulus | 144 steps, new lines and new code in each step; memory latency up to 6, READY 90 percent |
| Expected outcome | each unmapped access traps once (load 5, store and AMO 7) with its own address and pc; concurrent data are correct; no external traffic for the unmapped range |
| Defect/fault targeted | response of one target given to the request of another, lost or changed error response under back-pressure |
| Checker/oracle | evaluate_run kinds slots, axi_mem, axi_mmio, sva, tohost; expected values computed by the generator |
| Reproducibility | deterministic; SEED and plusargs in tests/generated/t_rv32d_cvs_local_err_collision/plusargs.txt |
| Waveform | N/A: outside the ten R-283 priority tests |

| Check ID | Requirement / clause | Expected observation |
|---|---|---|
| CK-LEC-01 | REQ-IF-011 | unmapped loads: cause 5, mtval = address, mepc = load, one trap |
| CK-LEC-02 | REQ-IF-011 | unmapped stores: cause 7, mtval = address, mepc = store, one trap |
| CK-LEC-03 | REQ-IF-011 | unmapped AMOs: cause 7, mtval = address, mepc = AMO, one trap |
| CK-LEC-04 | REQ-ERR-001 | a cached load that is outstanding beside the error returns the memory word |
| CK-LEC-05 | REQ-ERR-002 | every word stored beside an error has the stored value; the destination of a failed load is unchanged |
| CK-LEC-06 | REQ-IF-011 | no memory-port and no MMIO-port transaction in the unmapped range |
| CK-LEC-07 | PROTO-AXI4-A6 | every memory transaction completes with a matching ID |
| CK-LEC-08 | PROTO-AXI4-A3.2 | VALID and payload stay stable until READY |
| CK-LEC-09 | REQ-ERR-001 | the program ends (no lost response) |
"""
TEST = 't_rv32d_cvs_local_err_collision'
SEED = 1
KIND = 'cpu'

from sweep_lib import Sweep  # noqa: E402

UNM, X, N = 0x20000000, 0x80200000, 144
SRC = 0x80300000                                                      # preloaded words for the outstanding loads


def build(p):
    import random
    rng = random.Random(7000 + p.seed)
    p.plusargs.update({"MEM_LAT": 6, "MEM_RDY": 90, "TIMEOUT_CYCLES": 3000000})
    s = Sweep(p)
    s.pmp_open()
    final = {}
    for i in range(N):
        kind = ("lw", "sw", "amo", "lw")[i % 4]
        u = UNM + 0x1000 * i + 4 * rng.randrange(1024)
        st = [(X + 0x40 * i + 0x10 * k + 4 * rng.randrange(4), rng.getrandbits(32)) for k in range(3)]
        pre = ["j go_%d" % i, ".align 6", "go_%d:" % i, "li a1, 0x%x" % (X + 0x40 * i), "li a5, 0x%x" % (SRC + 16 * i), "li a0, 0x%x" % u, "li a7, 0x%x" % (0x5E000000 + i)]
        for k, (a, v) in enumerate(st):
            pre.append("li x%d, 0x%x" % (12 + k, v))
        pre.append("lw a6, 4(a5)")
        for k, (a, v) in enumerate(st):
            pre.append("sw x%d, %d(a1)" % (12 + k, a - (X + 0x40 * i)))
            final[a] = v
        pre += ["nop"] * ((i // 4) % 12)
        op = {"lw": "lw a7, 0(a0)", "sw": "sw a7, 0(a0)", "amo": "amoadd.w a7, a7, (a0)"}[kind]
        cid = {"lw": "CK-LEC-01", "sw": "CK-LEC-02", "amo": "CK-LEC-03"}[kind]
        s.trap(cid, "REQ-IF-011", 5 if kind == "lw" else 7, [op], tval=u, pre=pre)
        s.rec("CK-LEC-04", "REQ-ERR-001", "a6", 0xC0DE0000 + i)
        s.rec("CK-LEC-05", "REQ-ERR-002", "a7", 0x5E000000 + i)
    for a in sorted(final):
        s.a("li a1, 0x%x" % a, "lw a2, 0(a1)")
        s.rec("CK-LEC-05", "REQ-ERR-002", "a2", final[a])
    s.finish(); p.end(1)
    p.data += [".org 0x%x" % SRC] + [".word 0, 0x%x, 0, 0" % (0xC0DE0000 + i) for i in range(N)]
    rng_unm = [{"kind": k, "lo": UNM, "hi": UNM + 0x0FFFFFFF, "window": [None, None]} for k in ("no_read", "no_write")]
    p.check("CK-LEC-06", "REQ-IF-011", "axi_mem", rules=rng_unm)
    p.check("CK-LEC-06b", "REQ-IF-011", "axi_mmio", rules=rng_unm)
    p.check("CK-LEC-07", "PROTO-AXI4-A6", "axi_mem", rules=[{"kind": "structural", "window": [None, None], "complete": True}])
    p.check("CK-LEC-08", "PROTO-AXI4-A3.2", "sva", id="a_axi_mem_stable", need_cover=False)
    p.check("CK-LEC-09", "REQ-ERR-001", "tohost", code=1)
