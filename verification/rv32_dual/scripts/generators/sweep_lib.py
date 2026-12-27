#!/usr/bin/env python3
# -----------------------------------------------------------------------------
# AI-GENERATED (Claude Opus 5.6, 2026-12-24) - candidate artifact (R-117, R-231, R-276).
# Helper of the directed sweep tests (t_rv32d_swp_*). Sources: RISC-V Unprivileged and
# Privileged ISA (trap entry, mret, MPP, PMP), rv32d_lib memory map. No RTL used.
# Human review pending.
# -----------------------------------------------------------------------------
"""Sweep: hundreds of independent items in one program, each with its own result record.

Record of item i at BUF + 16*i: {value or mcause, mtval, mepc, number of traps}. The record address is fixed per
item, so one wrong item never shifts the expectation of the next. The buffer is zeroed first and flushed to memory
at the end; the memory dump is compared by the evaluator kinds 'slots' and 'slots_mask'.

Reserved registers: s5 (1 = stay in the trapped mode after a trap), s6 (resume address), s7 (handler scratch),
s8 (record pointer), s10/s11 (rv32d_lib). After a trap the program resumes at s6, in M mode unless s5 is set.
"""
from rv32d_lib import L

BUF = 0x80060000
ILLEGAL, MIS_F, ACC_F, BRK, MIS_L, ACC_L, MIS_S, ACC_S, ECALL_U, ECALL_S, ECALL_M, PF_F, PF_L, PF_S = \
    2, 0, 1, 3, 4, 5, 6, 7, 8, 9, 11, 12, 13, 15


class Sweep:
    def __init__(self, p, hart=0, buf=BUF):
        self.p, self.h, self.buf, self.n = p, hart, buf, 0
        self.exact, self.masked, self.req = {}, {}, {}
        self.mark = len(p.body[hart])
        self.a("swp_init_marker")

    def a(self, *lines):
        self.p.asm(self.h, *lines)

    # ---------------------------------------------------------------- items
    def item(self):
        """Move to the next record; returns its address."""
        self.n += 1
        self.a("addi s8, s8, 16")
        return self.buf + 16 * (self.n - 1)

    def expect(self, cid, req, addr, value, mask=0xFFFFFFFF):
        self.req[cid] = req
        if mask == 0xFFFFFFFF:
            self.exact.setdefault(cid, {})[str(addr)] = value
        elif mask:
            self.masked.setdefault(cid, []).append([addr, mask, value & mask])

    def rec(self, cid, req, reg, value, mask=0xFFFFFFFF):
        """Store a register; the item must not have trapped."""
        a = self.item()
        self.a("sw %s, 0(s8)" % reg)
        self.expect(cid, req, a, value, mask)
        self.expect(cid, req, a + 12, 0)
        return a

    def trap(self, cid, req, code, lines, tval=None, epc=True, stay=False, pre=()):
        """Run 'lines' (the last one must trap) and expect exactly one trap with this cause, epc and tval.
        code may be a list of allowed causes with 0 = 'no trap' (encodings whose behaviour the ISA leaves open)."""
        a = self.item()
        site, nxt = self.p.label("site"), self.p.label("next")
        self.a("la s6, %s" % nxt, "li s5, %d" % int(stay), *pre)
        lines = list(lines)
        self.a(*lines[:-1])
        self.a(".align 2", "%s:" % site, lines[-1], ".align 2", "%s:" % nxt)
        if isinstance(code, (list, tuple)):
            self.expect(cid, req, a, list(code))
            self.expect(cid, req, a + 12, [0, 1])
        else:
            self.expect(cid, req, a, code)
            self.expect(cid, req, a + 12, 1)
            if epc is True:
                self.expect(cid, req, a + 8, L(site))
            elif epc is not None:
                self.expect(cid, req, a + 8, epc)
            if tval is not None:
                self.expect(cid, req, a + 4, L(site) if tval == "epc" else tval)
        return a

    # ------------------------------------------------------------ privilege
    def pmp_open(self):
        self.a("li t0, -1", "csrw pmpaddr0, t0", "li t0, 0x1f", "csrw pmpcfg0, t0")

    def enter(self, mode, vma_off=0):
        """mret to U (0) or S (1); execution continues at the next instruction (plus vma_off)."""
        l = self.p.label("mode")
        self.a("la t0, %s" % l)
        if vma_off:
            self.a("li t1, 0x%x" % (vma_off & 0xFFFFFFFF), "add t0, t0, t1")
        self.a("csrw mepc, t0", "li t0, 0x1800", "csrc mstatus, t0")
        if mode:
            self.a("li t0, 0x800", "csrs mstatus, t0")
        self.a("mret", "%s:" % l)

    def leave(self, cid, req, mode):
        """ecall back to M mode; the environment-call cause proves the mode."""
        return self.trap(cid, req, ECALL_S if mode else ECALL_U, ["ecall"], tval=0)

    # ---------------------------------------------------------------- close
    def finish(self):
        p, h = self.p, self.h
        ini = ["la t0, swp_trap", "csrw mtvec, t0", "li t0, 0x%x" % self.buf, "li t1, %d" % (4 * (self.n + 1))]
        ini += ["swp_zero:", "sw zero, 0(t0)", "addi t0, t0, 4", "addi t1, t1, -1", "bnez t1, swp_zero", "li s8, 0x%x" % (self.buf - 16)]
        assert p.body[h][self.mark] == "swp_init_marker"
        p.body[h][self.mark:self.mark + 1] = ini
        self.a("li t0, 0x%x" % self.buf, "li t1, %d" % (self.n + 1), "swp_flush:", "cbo.flush (t0)", "addi t0, t0, 16",
               "addi t1, t1, -1", "bnez t1, swp_flush", "fence rw, rw", "la t0, trap_m", "csrw mtvec, t0")
        p.end(h)
        self.a(".align 2", "swp_trap:", "csrr s7, mcause", "sw s7, 0(s8)", "csrr s7, mtval", "sw s7, 4(s8)", "csrr s7, mepc", "sw s7, 8(s8)",
               "lw s7, 12(s8)", "addi s7, s7, 1", "sw s7, 12(s8)", "sltiu s7, s7, 9", "beqz s7, swp_bail", "csrw mepc, s6",
               "bnez s5, swp_ret", "li s7, 0x1800", "csrs mstatus, s7", "swp_ret:", "mret")
        # more than 8 traps in one record: the program cannot make progress; report cause, tval, epc and end with a failing code
        self.a("swp_bail:", "lui t6, 0x10000", "csrr t5, mcause", "sw t5, 0x200(t6)", "csrr t5, mtval", "sw t5, 0x200(t6)", "csrr t5, mepc", "sw t5, 0x200(t6)",
               "li a0, 13", "j test_end")
        p.dump.append((self.buf, self.buf + 16 * self.n - 1))
        p.data.append(".org 0x%x" % self.buf)                 # the assembler rejects a test whose data reach the record buffer
        for cid in self.req:
            if cid in self.exact:
                p.check(cid, self.req[cid], "slots", values=self.exact[cid])
            if cid in self.masked:
                p.check(cid + "m", self.req[cid], "slots_mask", items=self.masked[cid])


