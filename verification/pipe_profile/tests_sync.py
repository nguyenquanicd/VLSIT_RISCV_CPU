"""Directed multi-hart synchronization tests for the fixes F1 to F6 (RV32 timing report, Section C.23).

Every expected value comes from the program itself (number of harts x iterations, written patterns); none comes
from the RTL. The tests run with 1 to 4 harts (run.py --harts N). A livelock or deadlock ends in the testbench
timeout and fails the test.

Testcases:
  SYNC-AMO-ST  feature  store hit to word w of a private line, then at once AMOADD to word w of another line (B1)
  SYNC-LR-ST   feature  store hit to word w of a private line, then at once an LR/SC increment of another line (B1)
  SYNC-LRSC-W  feature  hart 0 LR/SC increments while every other hart stores to another word of the line (B2)
  SYNC-LOCK    feature  AMOSWAP and LR/SC spinlocks, non-atomic counter and a 4-word record in the section (B1, B2)
  SYNC-LLC     feature  every hart writes and reads back its own 64 KiB region at once (LLC ring full, B3)
  SYNC-UPG     feature  AMO upgrade of a shared line while another hart writes it and same-set misses follow (B4)

Data cache of the 32-bit core: 32 KiB, 8 ways, 16-byte lines, so lines 4 KiB apart share a set; word w of two
lines uses the same data-RAM column.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'rv32_profile'))
from tests import prologue, barrier, DATA

K_AMO = 200          # store/AMO pairs per hart
K_LRSC = 100         # LR/SC increments of hart 0 against writers
K_LOCK = 40          # critical sections per hart and lock kind
LLC_BYTES = 0x10000  # region of each hart in SYNC-LLC
REGION = DATA + 0x20000  # SYNC-LLC regions: REGION + h * LLC_BYTES (inside the 1 MiB testbench memory)


def _hart_loop(p, harts, body):
    """Run body(h) for every hart, then end each hart."""
    prologue(p, harts)
    p.flags |= 4                     # cached sharing between harts
    for h in range(harts):
        p.label(f'main_h{h}')
        body(h)
        p.done()


def sync_amo_st(p, harts):
    """SYNC-AMO-ST (B1). Phase 1: each hart alone: K pairs (SW to word 0 of its private line P, AMOADD.W +1 to word
    0 of its private counter C); every AMO old value must equal the iteration number. Phase 2: the same pairs on
    one shared counter; final value = harts x K. Checks: private mismatches 0, private final, shared final."""
    SH = DATA + 0x7000
    BAR = DATA + 0x7100

    def body(h):
        P = DATA + 0x5000 + 0x100 * h
        C = DATA + 0x6000 + 0x100 * h
        p.li('a4', P); p.li('a1', C); p.li('a2', 1)
        p.li('a3', 0); p.li('a6', 0); p.li('a7', K_AMO)
        p.sw('a3', 'a4', 0)                       # line P in M before the loop
        p.lw('a0', 'a1', 0)
        p.label(f'amost_p_h{h}')
        p.sw('a3', 'a4', 0)                       # store hit, word 0
        p.amoadd_w('a0', 'a2', 'a1')              # AMO to word 0 of another line, next cycle
        p.beq('a0', 'a3', f'amost_pok_h{h}')
        p.addi('a6', 'a6', 1)
        p.label(f'amost_pok_h{h}')
        p.addi('a3', 'a3', 1)
        p.blt('a3', 'a7', f'amost_p_h{h}')
        p.check(h, 'private.mismatches', 'a6', 0)
        p.lw('a0', 'a1', 0); p.check(h, 'private.final', 'a0', K_AMO)
        barrier(p, h, harts, BAR, 'amost1')
        p.li('a1', SH); p.li('a3', 0)
        p.label(f'amost_s_h{h}')
        p.sw('a3', 'a4', 0)
        p.amoadd_w('zero', 'a2', 'a1')
        p.addi('a3', 'a3', 1)
        p.blt('a3', 'a7', f'amost_s_h{h}')
        barrier(p, h, harts, BAR + 0x40, 'amost2')
        if h == 0:
            p.lw('a0', 'a1', 0); p.check(0, 'shared.final', 'a0', harts * K_AMO)
    _hart_loop(p, harts, body)


def sync_lr_st(p, harts):
    """SYNC-LR-ST (B1 on LR). Like SYNC-AMO-ST with an LR.W/SC.W increment after the store; the LR value of each
    private iteration must equal the iteration number. Checks: private mismatches 0, private final, shared final."""
    SH = DATA + 0x7200
    BAR = DATA + 0x7300

    def body(h):
        P = DATA + 0x5000 + 0x100 * h
        C = DATA + 0x6800 + 0x100 * h
        p.li('a4', P); p.li('a1', C)
        p.li('a3', 0); p.li('a6', 0); p.li('a7', K_AMO)
        p.sw('a3', 'a4', 0); p.lw('a0', 'a1', 0)
        p.label(f'lrst_p_h{h}')
        p.sw('a3', 'a4', 0)
        p.label(f'lrst_pr_h{h}')
        p.lr_w('a0', 'a1')
        p.addi('a5', 'a0', 1)
        p.sc_w('t2', 'a5', 'a1')
        p.bnez('t2', f'lrst_pr_h{h}')
        p.beq('a0', 'a3', f'lrst_pok_h{h}')
        p.addi('a6', 'a6', 1)
        p.label(f'lrst_pok_h{h}')
        p.addi('a3', 'a3', 1)
        p.blt('a3', 'a7', f'lrst_p_h{h}')
        p.check(h, 'private.mismatches', 'a6', 0)
        p.lw('a0', 'a1', 0); p.check(h, 'private.final', 'a0', K_AMO)
        barrier(p, h, harts, BAR, 'lrst1')
        p.li('a1', SH); p.li('a3', 0)
        p.label(f'lrst_s_h{h}')
        p.sw('a3', 'a4', 0)
        p.label(f'lrst_sr_h{h}')
        p.lr_w('a0', 'a1')
        p.addi('a0', 'a0', 1)
        p.sc_w('t2', 'a0', 'a1')
        p.bnez('t2', f'lrst_sr_h{h}')
        p.addi('a3', 'a3', 1)
        p.blt('a3', 'a7', f'lrst_s_h{h}')
        barrier(p, h, harts, BAR + 0x40, 'lrst2')
        if h == 0:
            p.lw('a0', 'a1', 0); p.check(0, 'shared.final', 'a0', harts * K_AMO)
    _hart_loop(p, harts, body)


def sync_lrsc_w(p, harts):
    """SYNC-LRSC-W (B2). Hart 0 makes K LR.W/SC.W increments of word 0 of line L while every other hart stores
    continuously to word 2 of L until hart 0 sets a done flag. A livelock ends in the testbench timeout.
    Checks: counter = K (hart 0), writer loop ended (other harts)."""
    L = DATA + 0x7400
    FLAG = DATA + 0x7480

    def body(h):
        p.li('a1', L); p.li('a5', FLAG)
        if h == 0:
            p.li('a3', 0); p.li('a7', K_LRSC)
            p.label('lrscw_h0')
            p.lr_w('a0', 'a1')
            p.addi('a0', 'a0', 1)
            p.sc_w('t2', 'a0', 'a1')
            p.bnez('t2', 'lrscw_h0')
            p.addi('a3', 'a3', 1)
            p.blt('a3', 'a7', 'lrscw_h0')
            p.li('a0', 1); p.sw('a0', 'a5', 0)
            p.lw('a0', 'a1', 0); p.check(0, 'counter.final', 'a0', K_LRSC)
        else:
            p.li('a2', 0)
            p.label(f'lrscw_w_h{h}')
            p.addi('a2', 'a2', 1)
            p.sw('a2', 'a1', 8)                   # another word of the same 16-byte line
            p.lw('a0', 'a5', 0)
            p.beqz('a0', f'lrscw_w_h{h}')
            p.li('a0', 1); p.check(h, 'writer.done', 'a0', 1)
    _hart_loop(p, harts, body)


def sync_lock(p, harts, kinds=('sw', 'lr')):
    """SYNC-LOCK (B1, B2). Each hart takes an AMOSWAP lock K times, a barrier, then an LR/SC lock K times. Inside:
    a non-atomic increment of a counter and a 4-word record written with the hart number and read back.
    Checks: record mismatches 0 (each hart), counter = 2 x harts x K (hart 0)."""
    LK1, LK2 = DATA + 0x7800, DATA + 0x7840
    CNT = DATA + 0x7880
    REC = DATA + 0x78C0
    BAR = DATA + 0x7900

    def section(h, tag):
        p.lw('a0', 'a2', 0); p.addi('a0', 'a0', 1); p.sw('a0', 'a2', 0)
        p.li('a0', h + 1)
        for k in range(4):
            p.sw('a0', 's2', 4 * k)
        for k in range(4):
            p.lw('a5', 's2', 4 * k)
            p.beq('a5', 'a0', f'lk_{tag}_ok{k}_h{h}')
            p.addi('a6', 'a6', 1)
            p.label(f'lk_{tag}_ok{k}_h{h}')

    def body(h):
        p.li('a1', LK1); p.li('a2', CNT); p.li('s2', REC); p.li('a6', 0)
        p.li('a3', 0); p.li('a7', K_LOCK if 'sw' in kinds else 0); p.li('a4', 1)
        p.beqz('a7', f'lk_swend_h{h}')
        p.label(f'lk_sw_h{h}')
        p.amoswap_w('a0', 'a4', 'a1')
        p.bnez('a0', f'lk_sw_h{h}')
        p.fence()
        section(h, 'sw')
        p.fence()
        p.amoswap_w('zero', 'zero', 'a1')
        p.addi('a3', 'a3', 1)
        p.blt('a3', 'a7', f'lk_sw_h{h}')
        p.label(f'lk_swend_h{h}')
        barrier(p, h, harts, BAR + 0x40, 'lockmid')     # both kinds share CNT and REC: one kind at a time
        p.li('a1', LK2); p.li('a3', 0); p.li('a7', K_LOCK if 'lr' in kinds else 0)
        p.beqz('a7', f'lk_lrend_h{h}')
        p.label(f'lk_lr_h{h}')
        p.lr_w('a0', 'a1')
        p.bnez('a0', f'lk_lr_h{h}')
        p.sc_w('t2', 'a4', 'a1')
        p.bnez('t2', f'lk_lr_h{h}')
        p.fence()
        section(h, 'lr')
        p.fence()
        p.amoswap_w('zero', 'zero', 'a1')
        p.addi('a3', 'a3', 1)
        p.blt('a3', 'a7', f'lk_lr_h{h}')
        p.label(f'lk_lrend_h{h}')
        p.check(h, 'record.mismatches', 'a6', 0)
        barrier(p, h, harts, BAR, 'lock')
        if h == 0:
            p.lw('a0', 'a2', 0); p.check(0, 'counter.final', 'a0', len(kinds) * harts * K_LOCK)
    _hart_loop(p, harts, body)


def sync_llc(p, harts):
    """SYNC-LLC (B3). Every hart at once: writes word i of its own 64 KiB region with (region base + 4 i), twice the
    data-cache size, then reads it back word by word, while it also increments a hot word with load and store.
    Many misses to different LLC sets are outstanding together (pending ring full) while hits continue.
    Checks: read-back mismatches 0 and the hot word final value (each hart)."""
    def body(h):
        base = REGION + h * LLC_BYTES
        HOT = DATA + 0x7A00 + 0x40 * h
        p.li('a1', base); p.li('a7', base + LLC_BYTES); p.li('s2', HOT); p.li('a6', 0); p.li('a3', 0)
        p.label(f'llc_w_h{h}')
        p.sw('a1', 'a1', 0)
        p.lw('a0', 's2', 0); p.addi('a0', 'a0', 1); p.sw('a0', 's2', 0)
        p.addi('a1', 'a1', 4)
        p.blt('a1', 'a7', f'llc_w_h{h}')
        p.li('a1', base)
        p.label(f'llc_r_h{h}')
        p.lw('a0', 'a1', 0)
        p.beq('a0', 'a1', f'llc_rok_h{h}')
        p.addi('a6', 'a6', 1)
        p.label(f'llc_rok_h{h}')
        p.addi('a1', 'a1', 4)
        p.blt('a1', 'a7', f'llc_r_h{h}')
        p.check(h, 'readback.mismatches', 'a6', 0)
        p.lw('a0', 's2', 0); p.check(h, 'hot.final', 'a0', LLC_BYTES // 4)
    _hart_loop(p, harts, body)


def sync_upg(p, harts):
    """SYNC-UPG (B4). Line X shared by harts 0 and 1 (both load it). Hart 0 then makes AMOADD.W +1 on X (Shared-hit
    upgrade) while hart 1 stores to another word of X, and hart 0 loads 12 lines of the set of X (4 KiB apart) at
    once, repeated R times. Checks: X word 0 = R (hart 0 adds only), the 12 lines read back their pattern, hart 1
    final store visible (hart 0 after the barrier)."""
    R = 30
    X = DATA + 0x8000
    BAR = DATA + 0x7B00
    Y = [DATA + 0x9000 + 0x1000 * k for k in range(12)]

    def body(h):
        p.li('a1', X)
        if h == 0:
            for k, y in enumerate(Y):
                p.li('a4', y); p.li('a0', 0x5A00 + k); p.sw('a0', 'a4', 0)
        barrier(p, h, harts, BAR, 'upg0')
        p.li('a3', 0); p.li('a7', R); p.li('a6', 0); p.li('a2', 1)
        p.label(f'upg_h{h}')
        p.lw('a0', 'a1', 0)                       # both harts hold X shared
        if h == 0:
            p.amoadd_w('zero', 'a2', 'a1')
            for k, y in enumerate(Y):
                p.li('a4', y); p.lw('a5', 'a4', 0)
                p.li('a0', 0x5A00 + k)
                p.beq('a5', 'a0', f'upg_ok{k}_h0')
                p.addi('a6', 'a6', 1)
                p.label(f'upg_ok{k}_h0')
        elif h == 1:
            p.addi('a5', 'a3', 1)
            p.sw('a5', 'a1', 8)
        p.addi('a3', 'a3', 1)
        p.blt('a3', 'a7', f'upg_h{h}')
        barrier(p, h, harts, BAR + 0x80, 'upg1')
        if h == 0:
            p.check(0, 'set.mismatches', 'a6', 0)
            p.lw('a0', 'a1', 0); p.check(0, 'x.amo_final', 'a0', R)
            if harts > 1:
                p.lw('a0', 'a1', 8); p.check(0, 'x.store_final', 'a0', R)
    _hart_loop(p, harts, body)


CASES = {'SYNC-AMO-ST': sync_amo_st, 'SYNC-LR-ST': sync_lr_st, 'SYNC-LRSC-W': sync_lrsc_w, 'SYNC-LOCK': sync_lock,
         'SYNC-LLC': sync_llc, 'SYNC-UPG': sync_upg,
         'SYNC-LOCK-SW': lambda p, harts: sync_lock(p, harts, ('sw',)),
         'SYNC-LOCK-LR': lambda p, harts: sync_lock(p, harts, ('lr',))}
SYNC_TESTS = list(CASES)
