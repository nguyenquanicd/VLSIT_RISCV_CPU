"""
AI-GENERATED (Claude Opus 5.6, 2026-12-26) testcase source - candidate (R-117, R-231); engineer review pending (R-284).
Coverage-closure test: the need for it came from uncovered code; stimulus classes and every expected value come from the
RISC-V ISA specifications, the RV32 HDS and the independent models only (R-103). Not part of the approved vplan yet.

| Field | Content |
|---|---|
| Test ID and title | t_rv32d_cvl_miss_storm - Bursts of L1 misses with long memory latency |
| Priority and rationale | medium; many misses in flight, replacement of lines that are used again at once |
| Requirements and features | REQ-MEM-001, REQ-MEM-006, REQ-MEM-008, REQ-MEM-020, REQ-IF-009; functions mesi_coherence, atomics |
| DUT configuration and preconditions | CFG-RV32-2 (any timing profile) |
| Software flow | both harts, each in its own memory: loops of dense bursts (loop code runs from the I-cache). flood: 14 stores to new lines, then loads; set: stores to new lines of a full set, then at once to all resident lines of the set; mix: loads, stores, AMO and LR/SC on lines with a pending miss; evict: repeated stores and loads over 14 lines of one set. Each burst folds its load results into a record. Then each hart reads the final words of both harts |
| Stimulus | refill data held for 60 to 400 clocks, memory READY 80 percent |
| Expected outcome | load results and final memory equal a sequential model of each hart (its words have one writer) |
| Defect/fault targeted | store lost in the replay table or on a victim line, wrong merge of a store miss, load bypassing an older store, AMO on stale data, deadlock with all miss slots in use |
| Checker/oracle | evaluate_run kinds slots, sva, tohost; expected records computed by a sequential interpreter in this file |
| Reproducibility | deterministic; SEED and plusargs in tests/generated/t_rv32d_cvl_miss_storm/plusargs.txt |
| Waveform | N/A: outside the ten R-283 priority tests |

| Check ID | Requirement / clause | Expected observation |
|---|---|---|
| CK-MST-01 | REQ-MEM-001 | flood bursts: load results |
| CK-MST-02 | REQ-MEM-008 | set bursts: stores and loads of lines under replacement |
| CK-MST-03 | REQ-IF-009 | mix bursts: old values of AMO and LR on lines with a pending miss |
| CK-MST-04 | REQ-MEM-008 | evict bursts: modified lines written back and loaded again |
| CK-MST-05 | REQ-MEM-001 | final memory of each hart read by itself |
| CK-MST-06 | REQ-MEM-001 | final memory of each hart read by the other hart |
| CK-MST-07 | REQ-MEM-020 | both harts finish within the budget |
| CK-MST-08 | PROTO-AXI4-A3.2 | no handshake violation on the memory port |
"""
TEST = 't_rv32d_cvl_miss_storm'
SEED = 1
KIND = 'cpu'

LR = ["a1", "a2", "a3", "a4", "a5", "a6", "a7", "s0", "s1", "s3", "s4", "s5", "s6", "s7"]     # line bases
DST = ["t0", "t1", "t2", "t4", "t5", "t6"]
VAL = ["t3", "s8", "s9"]
M32 = 0xFFFFFFFF
REC = 0x800C0000


def fold(acc, v):
    return (((acc << 1) | (acc >> 31)) & M32) ^ v


class Hart:
    def __init__(self, p, h):
        self.p, self.h, self.mem, self.nrec = p, h, {}, 0
        self.exp = {}

    def a(self, *l):
        self.p.asm(self.h, *l)

    def rec(self, cid, v):
        self.exp.setdefault(cid, {})[str(REC + 0x4000 * self.h + 4 * self.nrec)] = v
        self.nrec += 1

    def fold_asm(self, r):
        self.a("slli a0, gp, 1", "srli gp, gp, 31", "or gp, gp, a0", "xor gp, gp, %s" % r)

    def kernel(self, cid, base, offs, stride, rounds, pre, body, seed):
        """offs: line offsets; pre/body: ops (s|l|a|x, line, word, value index). Emits the loop and interprets it."""
        p, top = self.p, self.p.label("mk%d" % self.h)
        self.a("li ra, %d" % rounds, "li s2, 0x%x" % base, "li t3, 0x%x" % seed, "%s:" % top, "not s8, t3", "slli s9, t3, 3")
        for r, o in zip(LR, offs):
            self.a("li a0, 0x%x" % o, "add %s, s2, a0" % r)
        self.a("li gp, 0")
        for ops in (pre, body):
            busy = []

            def drain():
                for r in busy:
                    self.fold_asm(r)
                busy.clear()
            for k, ln, w, v in ops:
                if k in "lax" and len(busy) == len(DST):
                    drain()
                at = "%d(%s)" % (4 * w, LR[ln])
                if k == "s":
                    self.a("sw %s, %s" % (VAL[v], at))
                    continue
                d = DST[len(busy)]
                if k == "l":
                    self.a("lw %s, %s" % (d, at))
                elif k == "a":                                 # atomics use word 0
                    self.a("amoadd.w %s, %s, (%s)" % (d, VAL[v], LR[ln]))
                else:                                          # LR/SC exchange, repeated until the SC succeeds
                    l = p.label("mx%d" % self.h)
                    self.a("%s:" % l, "lr.w %s, (%s)" % (d, LR[ln]), "sc.w a0, %s, (%s)" % (VAL[v], LR[ln]), "bnez a0, %s" % l)
                busy.append(d)
            drain()
            self.a("fence")
        self.a("sw gp, 0(tp)", "addi tp, tp, 4", "li a0, 0x%x" % stride, "add s2, s2, a0", "li a0, 0x01234567", "add t3, t3, a0", "addi ra, ra, -1", "beqz ra, %s_e" % top, "j %s" % top, "%s_e:" % top)
        t3 = seed
        for r in range(rounds):
            val, acc = [t3, ~t3 & M32, (t3 << 3) & M32], 0
            for k, ln, w, v in pre + body:
                ad = base + r * stride + offs[ln] + 4 * w
                if k != "s":
                    acc = fold(acc, self.mem.get(ad, 0))
                if k in "sx":
                    self.mem[ad] = val[v]
                elif k == "a":
                    self.mem[ad] = (self.mem.get(ad, 0) + val[v]) & M32
            self.rec(cid, acc)
            t3 = (t3 + 0x01234567) & M32

    def verify(self, cid, mem, table):
        """Read all words of 'mem' through the address table; one record per 64 words."""
        ads, l, m = sorted(mem), self.p.label("mv%d" % self.h), 64
        self.a("la s2, %s" % table, "li ra, %d" % ((len(ads) + m - 1) // m), "%s:" % l, "li gp, 0", "li s3, %d" % m, "%s_i:" % l, "lw a1, 0(s2)", "lw t0, 0(a1)")
        self.fold_asm("t0")
        self.a("addi s2, s2, 4", "addi s3, s3, -1", "bnez s3, %s_i" % l, "sw gp, 0(tp)", "addi tp, tp, 4", "addi ra, ra, -1", "bnez ra, %s" % l)
        ads += [ads[-1]] * (-len(ads) % m)
        for i in range(0, len(ads), m):
            acc = 0
            for a in ads[i:i + m]:
                acc = fold(acc, mem[a])
            self.rec(cid, acc)
        return ads


def build(p):
    import random
    rng = random.Random(77 + p.seed)
    p.plusargs.update({"MEM_RDY": 80, "MEM_LAT": 12, "TIMEOUT_CYCLES": 4000000})
    p.word("mgo", 0)
    H = [Hart(p, h) for h in (0, 1)]
    SETS = [16 * i for i in range(14)]
    WAYS = [0x1000 * i for i in range(14)]
    perm = lambda n, m=14: rng.sample(range(m), n)
    sd = lambda: rng.getrandbits(32)
    for h in (0, 1):
        k, R = H[h], 0x81000000 + 0x2000000 * h
        k.a("li tp, 0x%x" % (REC + 0x4000 * h))
        plan = []
        for v, hold in enumerate((400, 150, 60)):
            reg = R + 0x400000 * v
            p.mem_rules.append("HOLD R %x %x %d" % (reg, reg + 0x3FFFFF, hold))
            ld = [("l", x, rng.randrange(4), 0) for x in perm(6)]
            plan.append(("CK-MST-01", reg, SETS, 0x100, 16, [], [("s", x, rng.randrange(4), rng.randrange(3)) for x in perm(14)] + ld, sd()))
            res, new = list(range(9)), list(range(9, 14))
            pre = [("s" if rng.random() < 0.3 else "l", x, 1, rng.randrange(3)) for x in res]
            body = []
            for n in new[:3]:
                body += [("s", n, rng.randrange(4), 0)] + [("s", x, rng.randrange(4), rng.randrange(3)) for x in rng.sample(res, 9)]
            body += [("l", x, rng.randrange(4), 0) for x in rng.sample(res, 6)]
            plan.append(("CK-MST-02", reg + 0x100000, WAYS, 0x40, 16, pre, body, sd()))
            pre = [("l", x, 1, 0) for x in res[:8]]            # younger loads miss while older stores to resident lines wait
            body = []
            for n in new:
                body += [("s", x, 2, 1) for x in rng.sample(res, 4)] + [("l", n, 0, 0)]
            plan.append(("CK-MST-02", reg + 0x200000, WAYS, 0x40, 16, pre, body, sd()))
            body = []
            for x in perm(12):
                body.append((rng.choice("slsla"), x, rng.randrange(4), rng.randrange(3)))
                if rng.random() < 0.6:
                    body.append((rng.choice("alxs"), x, 0, rng.randrange(3)))
            body = [(o, x, 0 if o in "ax" else w, q) for o, x, w, q in body]
            plan.append(("CK-MST-03", reg + 0x300000, SETS, 0x100, 16, [], body, sd()))
            body = [("s" if rng.random() < 0.6 else "l", x, rng.randrange(4), rng.randrange(3)) for _ in range(3) for x in perm(14)]
            plan.append(("CK-MST-04", reg + 0x380000 + 0x10 * v, WAYS, 0, 10, [], body, sd()))
        rng.shuffle(plan)
        for x in plan:
            k.kernel(*x)
        k.a("fence")
    p.flag_set(1, "mgo", 1); p.flag_wait(0, "mgo", 1); p.flag_set(0, "mgo", 2); p.flag_wait(1, "mgo", 2)
    for h in (0, 1):
        t = H[h].verify("CK-MST-05", H[h].mem, "mtab%d" % h)
        H[h].verify("CK-MST-06", H[1 - h].mem, "mtab%d" % (1 - h))
        p.word("mtab%d" % h, *t)
    for h in (0, 1):
        k = H[h]; n = (k.nrec + 3) // 4
        k.a("li a1, 0x%x" % (REC + 0x4000 * h), "li a2, %d" % n, "mfl%d:" % h, "cbo.flush (a1)", "addi a1, a1, 16", "addi a2, a2, -1", "bnez a2, mfl%d" % h, "fence")
        p.dump.append((REC + 0x4000 * h, REC + 0x4000 * h + 16 * n - 1)); p.end(h)
    for cid, req in (("CK-MST-01", "REQ-MEM-001"), ("CK-MST-02", "REQ-MEM-008"), ("CK-MST-03", "REQ-IF-009"), ("CK-MST-04", "REQ-MEM-008"), ("CK-MST-05", "REQ-MEM-001"), ("CK-MST-06", "REQ-MEM-001")):
        p.check(cid, req, "slots", values={**H[0].exp[cid], **H[1].exp[cid]})
    p.check("CK-MST-07", "REQ-MEM-020", "tohost", code=1)
    p.check("CK-MST-08", "PROTO-AXI4-A3.2", "sva", id="a_axi_mem_stable")
