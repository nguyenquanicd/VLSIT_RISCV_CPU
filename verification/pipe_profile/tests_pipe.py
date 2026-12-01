"""Testcases of the pipeline profiles (PARA_TIMING_PIPE), written on the assembler of verification/rv32_profile.

Latency testcases (FP-LAT, MUL-LAT, CVT-LAT, LD-LAT) read mcycle around a dependent chain, report the cycle count as
a signature value and are judged by suite.py across builds: the value of a build with PARA_TIMING_PIPE = n is compared
with the value of the PIPE_NONE build plus the approved extra latency. Their own expected value is 0, so the testbench
reports them as FAIL by design; the field "cycles" of the run result carries the observed count.
Functional testcases (PMP-NAPOT, ASID-SW) have exact expected values derived from the RISC-V privileged
specification and must pass on every build.
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'rv32_profile'))
import asm_rv32
from asm_rv32 import Prog, BASE, MMIO_BASE, f32_bits
from tests import prologue, exp_trap

asm_rv32.CSR.update({f'pmpaddr{i}': 0x3B0 + i for i in range(8)})
asm_rv32.CSR.update({'pmpcfg1': 0x3A1})

LATENCY = {'FP-LAT', 'MUL-LAT', 'CVT-LAT', 'LD-LAT'}
N_FP = 16        # dependent FP additions in one chain
N_MUL = 16       # dependent multiplications in one chain
N_CVT = 8        # iterations of one FCVT.W.S and one FCVT.S.W
N_LD = 8         # dependent cold loads (one cache line each)


def _idle_harts(p, harts):
    for h in range(1, harts):
        p.label(f'main_h{h}')
        p.done()


def fp_lat(p, harts):
    """FP-LAT. Objective: latency of a dependent FADD.S chain (approved: +1 cycle per operation for PIPE >= 1).
    Method: two repetitions of N_FP dependent FADD.S between two mcycle reads; the second repetition runs with warm
    instruction cache. Checks: final sum (exact binary32) and the cycle count of the second repetition."""
    prologue(p, harts, fp=True)
    p.label('main_h0')
    p.li('a0', f32_bits(1.0)); p.fmv_w_x(1, 'a0')
    p.li('a0', f32_bits(0.5)); p.fmv_w_x(2, 'a0')
    p.li('t3', 2)
    p.label('rep')
    p.csrr('t0', 'mcycle')
    for _ in range(N_FP):
        p.fadd_s(1, 1, 2)
    p.fmv_x_w('a1', 1)
    p.csrr('t1', 'mcycle')
    p.sub('a2', 't1', 't0')
    p.addi('t3', 't3', -1)
    p.bnez('t3', 'rep')
    p.check(0, 'fadd.chain.result', 'a1', f32_bits(1.0 + 2 * N_FP * 0.5))
    p.check(0, 'fadd.chain.cycles', 'a2', 0)
    p.done()
    _idle_harts(p, harts)


def mul_lat(p, harts):
    """MUL-LAT. Objective: latency of a dependent MUL chain (approved: +1 cycle per operation for PIPE >= 1)."""
    prologue(p, harts)
    p.label('main_h0')
    p.li('a0', 3)
    p.li('a1', 1)
    p.li('t3', 2)
    p.label('rep')
    p.csrr('t0', 'mcycle')
    for _ in range(N_MUL):
        p.mul('a0', 'a0', 'a1')
    p.csrr('t1', 'mcycle')
    p.sub('a2', 't1', 't0')
    p.addi('t3', 't3', -1)
    p.bnez('t3', 'rep')
    p.check(0, 'mul.chain.result', 'a0', 3)
    p.check(0, 'mul.chain.cycles', 'a2', 0)
    p.done()
    _idle_harts(p, harts)


def cvt_lat(p, harts):
    """CVT-LAT. Objective: latency of dependent FCVT.W.S and FCVT.S.W pairs (approved: +1 cycle per conversion)."""
    prologue(p, harts, fp=True)
    p.label('main_h0')
    p.li('a0', f32_bits(3.0)); p.fmv_w_x(1, 'a0')
    p.li('t3', 2)
    p.label('rep')
    p.csrr('t0', 'mcycle')
    for _ in range(N_CVT):
        p.fcvt_w_s('a0', 1, rm=1)
        p.R(0x68, 0, 10, 1, 1, 0x53, 'fcvt.s.w f1,a0')     # FCVT.S.W f1, a0 (RTZ)
    p.csrr('t1', 'mcycle')
    p.sub('a2', 't1', 't0')
    p.addi('t3', 't3', -1)
    p.bnez('t3', 'rep')
    p.check(0, 'cvt.chain.result', 'a0', 3)
    p.check(0, 'cvt.chain.cycles', 'a2', 0)
    p.done()
    _idle_harts(p, harts)


def ld_lat(p, harts):
    """LD-LAT. Objective: latency of dependent cold cached loads, each one a coherent L1 miss served through the
    coherence fabric and the directory (approved: +1 to +2 cycles per miss for PIPE >= 1).
    Method: the first repetition warms the instruction cache on region A; the second repetition loads N_LD lines of
    region B (never touched) with the next address depending on the previous load."""
    prologue(p, harts)
    p.label('main_h0')
    p.li('t4', BASE + 0x50000)
    p.li('t3', 2)
    p.label('rep')
    p.csrr('t0', 'mcycle')
    for _ in range(N_LD):
        p.lw('a1', 't4', 0)
        p.add('t4', 't4', 'a1')
        p.addi('t4', 't4', 64)
    p.csrr('t1', 'mcycle')
    p.sub('a2', 't1', 't0')
    p.addi('t3', 't3', -1)
    p.bnez('t3', 'rep')
    p.li('a3', BASE + 0x50000 + 2 * N_LD * 64)
    p.check(0, 'ld.chain.address', 't4', BASE + 0x50000 + 2 * N_LD * 64)
    p.check(0, 'ld.chain.cycles', 'a2', 0)
    p.done()
    _idle_harts(p, harts)


def pmp_napot(p, harts):
    """PMP-NAPOT. Objective: the first access after a PMP CSR write already uses the new region
    (RISC-V privileged specification, PMP chapter; locked entries apply in M-mode).
    Method: four locked NAPOT entries without permission (8 B, 64 B, 4 KiB, 64 KiB), each written and probed at once:
    first and last byte inside the region fault (load access fault, cause 5), the words just below and above read the
    pre-stored values. Checks: per entry two traps (cause, epc) and two values."""
    prologue(p, harts)
    p.label('main_h0')
    regions = [(BASE + 0x20008, 8, 0), (BASE + 0x20100, 64, 3), (BASE + 0x21000, 4096, 9), (BASE + 0x40000, 65536, 13)]
    for i, (b, s, k) in enumerate(regions):                 # pre-store the neighbours before anything is locked
        p.li('a1', b - 4); p.li('a0', 0xA5A50000 + 2 * i); p.sw('a0', 'a1', 0)
        p.li('a1', b + s); p.li('a0', 0xA5A50000 + 2 * i + 1); p.sw('a0', 'a1', 0)
    p.fence()
    for i, (b, s, k) in enumerate(regions):
        p.li('a0', (b >> 2) | ((1 << k) - 1)); p.csrw(f'pmpaddr{i}', 'a0')
        p.li('a0', 0x98 << (8 * i)); p.csrs('pmpcfg0', 'a0')          # L=1, A=NAPOT, no R/W/X
        p.li('a1', b)                                                  # first access after the CSR writes
        lab = f'pmp_first_{i}'
        p.label(lab); p.lw('a2', 'a1', 0); exp_trap(p, 0, 5, lab)
        p.li('a1', b + s - 4)
        lab = f'pmp_last_{i}'
        p.label(lab); p.lw('a2', 'a1', 0); exp_trap(p, 0, 5, lab)
        p.li('a1', b - 4); p.lw('a2', 'a1', 0); p.check(0, f'pmp{i}.below', 'a2', 0xA5A50000 + 2 * i)
        p.li('a1', b + s); p.lw('a2', 'a1', 0); p.check(0, f'pmp{i}.above', 'a2', 0xA5A50000 + 2 * i + 1)
    p.done()
    _idle_harts(p, harts)


def asid_sw(p, harts, back=False):
    """ASID-SW. Objective: translations are tagged with the ASID (RISC-V privileged specification, address
    translation): after satp changes to another ASID without SFENCE.VMA the old entry must not be used, and
    switching back finds the first mapping again.
    Method: two Sv32 roots map VA 0x4000_0000 (non-global) to two different pages; code and MMIO are global superpages; S-mode loads under ASID 1, then ASID 2 (and,
    in the variant ASID-BACK, ASID 1 again). Checks: the loaded values, ECALL cause and epc.
    The code and MMIO superpages are global because, with non-global ones, two instruction-TLB entries of different
    ASIDs match the same address when the ECALL enters M-mode (translation off) and the baseline TLB assertion
    'More then one hit in TLB' stops the simulation (BUG-001 of the report)."""
    prologue(p, harts)
    p.label('main_h0')
    V, R, W, X, G, A_, D = 1, 2, 4, 8, 32, 64, 128
    if os.environ.get('ASID_NONGLOBAL') == '1':      # reproduces BUG-001 on the task-start RTL
        G = 0

    def pte(pa, flags):
        return ((pa >> 12) << 10) | flags
    roots = [BASE + 0x20000, BASE + 0x24000]
    l0s = [r + 0x1000 for r in roots]
    pages = [BASE + 0x30000, BASE + 0x31000]
    vals = [0x1111_0001, 0x2222_0002]
    for r, l0, pg, v in zip(roots, l0s, pages, vals):
        p.li('a1', r)
        p.li('a2', r + 4 * (BASE >> 22))
        p.li('a0', pte(BASE, V | R | W | X | G | A_ | D)); p.sw('a0', 'a2', 0)      # global: one entry serves both ASIDs
        p.li('a0', pte(MMIO_BASE, V | R | W | G | A_ | D)); p.sw('a0', 'a1', 4 * (MMIO_BASE >> 22))
        p.li('a0', pte(l0, V)); p.sw('a0', 'a1', 4 * (0x4000_0000 >> 22))
        p.li('a1', l0); p.li('a0', pte(pg, V | R | W | A_ | D)); p.sw('a0', 'a1', 0)
        p.li('a1', pg); p.li('a0', v); p.sw('a0', 'a1', 0)
    p.li('a0', 0xFFFF_FFFF); p.csrw('pmpaddr0', 'a0'); p.li('a0', 0x1F); p.csrw('pmpcfg0', 'a0')
    p.fence()
    p.li('a0', (1 << 31) | (1 << 22) | (roots[0] >> 12)); p.csrw('satp', 'a0'); p.sfence_vma()
    p.li('a0', 0x1800); p.csrc('mstatus', 'a0'); p.li('a0', 0x0800); p.csrs('mstatus', 'a0')
    p.la('a0', 'asid_s'); p.csrw('mepc', 'a0')
    p.la('t4', 'asid_back')
    p.mret()
    p.label('asid_s')
    p.li('a1', 0x4000_0000)
    p.lw('a2', 'a1', 0); p.check(0, 'asid1.first', 'a2', vals[0])
    p.li('a0', (1 << 31) | (2 << 22) | (roots[1] >> 12)); p.csrw('satp', 'a0')       # no SFENCE.VMA
    p.lw('a3', 'a1', 0); p.check(0, 'asid2.other', 'a3', vals[1])
    if back:
        p.li('a0', (1 << 31) | (1 << 22) | (roots[0] >> 12)); p.csrw('satp', 'a0')   # back to ASID 1
    if back:
        p.lw('a4', 'a1', 0); p.check(0, 'asid1.again', 'a4', vals[0])
    lab = 'asid_ecall'
    p.label(lab); p.ecall(); exp_trap(p, 0, 9, lab)
    p.label('asid_back')
    p.csrw('satp', 'zero')
    p.done()
    _idle_harts(p, harts)


CASES = {'FP-LAT': fp_lat, 'MUL-LAT': mul_lat, 'CVT-LAT': cvt_lat, 'LD-LAT': ld_lat,
         'PMP-NAPOT': pmp_napot, 'ASID-SW': asid_sw, 'ASID-BACK': lambda p, harts: asid_sw(p, harts, back=True)}

import tests_g                                   # timing options G2 and G3 (Zkn and directory testcases)
CASES.update(tests_g.CASES)
import tests_sync  # noqa: E402  (C.23 synchronization tests)
CASES.update(tests_sync.CASES)
LATENCY = LATENCY | tests_g.LATENCY
