"""
AI-GENERATED (Claude Opus 5.6, 2026-12-26) testcase source - candidate (R-117, R-231); engineer review pending (R-284).
Coverage-closure test: the need for it came from uncovered code; stimulus classes and every expected value come from the
HDS, the CSR workbook (through models/chk_fault_oracle.py) and the independent models only (R-103). Not part of the approved vplan yet.

| Field | Content |
|---|---|
| Test ID and title | t_rv32d_cvs_l1_evict_fatal - Fatal record of an ordinary L1 dirty eviction whose writeback fails, for each hart |
| Priority and rationale | high; vplan rows 65-66 (t_rv32d_fatal_l1_eviction) were blocked for lack of a boundary stimulus |
| Requirements and features | REQ-ERR-003, REQ-RST-001, REQ-MEM-008; features fatal_fault_record, reset_recovery, axil_csr |
| DUT configuration and preconditions | CFG-RV32-2 (any timing profile), LLC 256 KiB, 4 ways; +RESET_AT_CKPT=172 |
| Software flow | phase 0: hart 0 stores to line X0, removes X0 from the LLC (instruction fetches of the same LLC set) and then replaces it in its L1; hart 1 reads the fatal record, writes W1C and all ones, reads again, then asks for the coordinated reset. Phase 1: hart 0 reads the record twice, hart 1 does the same with line X1, hart 0 reads the record and closes the test for both harts |
| Stimulus | the memory BFM answers the second read of X0 with SLVERR and of X1 with DECERR: the LLC cannot allocate, so the L1 eviction gets a non-OKAY B |
| Expected outcome | record = source L1, exact hart, raw response, victim line base, multiple 0; o_int_fault high until reset; the lost data never reach memory; reset clears the record |
| Defect/fault targeted | L1 fatal event not recorded, wrong hart, wrong address, cleared by software, retried writeback |
| Checker/oracle | chk_fault_oracle.FaultRecord gives the register values; evaluate_run kinds axil_reads_eq, axil_reads_stable, pin, sva, axi_mem, mem_word |
| Reproducibility | deterministic; SEED and plusargs in tests/generated/t_rv32d_cvs_l1_evict_fatal/plusargs.txt |
| Waveform | N/A: outside the ten R-283 priority tests |

| Check ID | Requirement / clause | Expected observation |
|---|---|---|
| CK-LEF-01 | REQ-ERR-003 | o_int_fault rises and stays high until reset |
| CK-LEF-02 | REQ-ERR-003 | hart 0 failure: status, info (L1, hart 0, SLVERR), address of X0 |
| CK-LEF-03 | REQ-ERR-003 | the record is unchanged by W1C of cpucl_coh.fault and by writes to the read-only words |
| CK-LEF-04 | REQ-RST-001 | the reset cleared the record: the second failure is again a first one (multiple = 0, new payload) and nothing changes before it |
| CK-LEF-05 | REQ-ERR-003 | hart 1 failure: status, info (L1, hart 1, DECERR), address of X1 |
| CK-LEF-06 | REQ-MEM-008 | the failed data are not published: no external write of X0/X1, memory keeps its old words |
| CK-LEF-07 | REQ-ERR-003 | both errors were really injected (stimulus proof) |
"""
TEST = 't_rv32d_cvs_l1_evict_fatal'
SEED = 1
KIND = 'cpu'

X = [0x80200040, 0x80200480]
OLD = [0x01D00000, 0x01D10000]
RECS = [0x4000, 0x4004, 0x4008, 0x400C]


def fault_regs(hart, resp):
    import chk_fault_oracle as FO
    r = FO.FaultRecord()
    r.event({"cycle": 0, "source": "L1", "hart": hart, "bresp": resp, "pa": X[hart]})
    v = r.regs()
    return {str(a): v[n] for a, n in zip(RECS, ("cpucl_fault_sts", "cpucl_fault_info", "cpucl_fault_lo", "cpucl_fault_hi"))}


def lose(p, h):
    """Hart h: X[h] dirty in its L1, absent from the LLC, then replaced in the L1 by 20 other lines of the same set."""
    p.asm(h, "li a1, 0x%x" % X[h], "li a2, 0x%x" % (0xDEAD0000 + h), "sw a2, 0(a1)", "fence")
    for w in range(1, 41):
        p.asm(h, "li t0, 0x%x" % (X[h] + 0x10000 * w), "jalr ra, 0(t0)", *["nop"] * (w * w % 7))
    p.asm(h, "li a1, 0x%x" % (X[h] + 0x400000), "li a2, 20", "li a3, 0x1000", "lose%d:" % h, "lw a4, 0(a1)", "add a1, a1, a3",
          "addi a2, a2, -1", "bnez a2, lose%d" % h)


def build(p):
    p.plusargs.update({"RESET_AT_CKPT": "172", "RESET_HOLD": 32, "TIMEOUT_CYCLES": 3000000, "MEM_LAT": 12, "MEM_RDY": 85})
    # The external R channel uses one ID; the reads of X are the store miss (1st) and the LLC allocation of the writeback (2nd).
    # In phase 1 the line X1 is read for the first time, so the counts of both rules start at the test start.
    p.mem_rules += ["ERR R %x %x 2 1 2" % (X[0], X[0] + 15), "ERR R %x %x 2 1 3" % (X[1], X[1] + 15)]
    p.line("phase", [0] * 4)
    p.word("warm", 0); p.word("lgo", 0)
    for h in (0, 1):
        p.asm(h, "la t0, phase", "lw t1, 0(t0)", "bnez t1, lphase1_h%d" % h)
    # phase 0: hart 0 fails; hart 1 runs from its warmed caches and uses only AXI4-Lite and MMIO
    p.asm(0, "la t0, phase", "li t1, 1", "sw t1, 0(t0)", "cbo.flush (t0)", "fence rw, rw")
    p.flag_wait(0, "warm", 1)
    lose(p, 0)
    p.asm(0, "lpark0:", "j lpark0")
    p.axil += ["WAITCK 170"] + [p.axr(a) for a in RECS] + [p.axw(0x10, 0x1)] + [p.axw(a, 0xFFFFFFFF) for a in RECS] + [p.axr(a) for a in RECS]
    p.warmed_ckpts(1, "warm", 0x170, n_ops=len(p.axil), second=0x172, delay=60000)
    p.asm(1, "lpark1:", "j lpark1")
    # phase 1: hart 1 fails; hart 0 reads the record and reports the end for both harts
    p.asm(0, "lphase1_h0:")
    p.axil_block(0, 0x173, [p.axr(a) for a in RECS] * 2)
    p.ckpt(0, 0x174)
    p.flag_set(0, "lgo", 0x71)
    p.delay(0, 30000)
    p.axil_block(0, 0x175, [p.axr(a) for a in RECS])
    p.asm(0, "li t0, 0x10000008", "li t1, 1", "sw t1, 0(t0)")
    p.end(0)
    p.asm(1, "lphase1_h1:")
    p.flag_wait(1, "lgo", 0x71)
    lose(p, 1)
    p.asm(1, "lpark2:", "j lpark2")
    ret = "0x00008067, 0x00008067, 0x00008067, 0x00008067"
    blk = [(X[h] + 0x10000 * w, ret) for h in (0, 1) for w in range(1, 41)] + [(X[h], "0x%x, 0, 0, 0" % OLD[h]) for h in (0, 1)]
    for a, t in sorted(blk):
        p.data += [".org 0x%x" % a, ".word " + t]
    for h in (0, 1):
        p.dump.append((X[h], X[h] + 15))
    p.check("CK-LEF-01", "REQ-ERR-003", "pin", name="o_int_fault", rule="rises")
    p.check("CK-LEF-01b", "REQ-ERR-003", "sva", id="a_fault_sticky")
    p.check("CK-LEF-02", "REQ-ERR-003", "axil_reads_eq", which="first", values=fault_regs(0, 2))
    p.check("CK-LEF-03", "REQ-ERR-003", "axil_reads_stable", addrs=RECS, between=[0x170, 0x172])
    p.check("CK-LEF-04", "REQ-RST-001", "axil_reads_stable", addrs=RECS, between=[0x173, 0x174])
    p.check("CK-LEF-04b", "REQ-RST-001", "axil_reads_eq", which="last", values={str(RECS[0]): fault_regs(1, 3)[str(RECS[0])]})
    p.check("CK-LEF-05", "REQ-ERR-003", "axil_reads_eq", which="last", values=fault_regs(1, 3))
    p.check("CK-LEF-06", "REQ-MEM-008", "axi_mem", rules=[{"kind": "no_write", "lo": X[h], "hi": X[h] + 15, "window": [None, None]} for h in (0, 1)])
    for h in (0, 1):
        p.check("CK-LEF-06%s" % "bc"[h], "REQ-MEM-008", "mem_word", addr=X[h], expect=OLD[h])
    p.check("CK-LEF-07", "REQ-ERR-003", "bfm_event", port="mem", event="err_r", min=2)
