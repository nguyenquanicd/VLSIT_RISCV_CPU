# Trial stress of BUG-010 (session only): uncached stores mixed with cached stores, AMO, sub-word and compressed stores,
# asynchronous interrupts, and store errors on both ports. Argument: profiles to run.
import json, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
V = Path('C:/HQuan/012_MyGithub/VLSIT_RISCV_CPU/verification/rv32_dual'); S = Path('C:/AIUsage/sessions/2026-12-22_vlsit-riscv-filelist-paths')
sys.path[:0] = [str(V / 'scripts/generators'), str(V / 'scripts')]
from rv32d_lib import Prog, L, SLOT
import run_dut as R
N, NI = 64, 20
def make(seed):
    p = Prog('t_ucst_stress', seed); p.word('amo', 0); p.line('c0'); p.line('c1'); p.line('poison')
    p.mmio_rules.append('ERR B 10000910 1000091f 1 6 3'); p.mem_rules.append('ERR B 40000700 40000707 1 1 2')
    p.asm(0, 'li t0, 0x888', 'csrs mie, t0', 'li t0, 0x8', 'csrs mstatus, t0')
    for h in (0, 1):
        lp = 'lp%d' % h
        p.asm(h, 'li s2, %d' % N, 'li s3, 0x%x' % (0x40000300 + 0x40 * h), 'la s4, c%d' % h, 'la s7, amo', 'li s8, 0', 'mv a4, s3', lp + ':',
              'sw s2, 0(s4)', 'sw s2, 0(s3)', 'li t0, 1', 'amoadd.w t1, t0, (s7)', 'lw t2, 0(s3)', 'xor t2, t2, s2', 'or s8, s8, t2',
              'sw s2, 4(s3)', 'sw s2, 8(s3)', 'amoadd.w t1, t0, (s7)', 'sb zero, 5(s3)', 'sh s2, 10(s3)', 'lw t2, 4(s3)', 'xor t2, t2, s2', 'or s8, s8, t2',
              'lhu t2, 10(s3)', 'xor t2, t2, s2', 'or s8, s8, t2', 'mv a5, s2', 'c.sw a5, 12(a4)', 'c.lw a3, 12(a4)', 'xor t2, a3, s2', 'or s8, s8, t2',
              'lw t2, 0(s4)', 'xor t2, t2, s2', 'or s8, s8, t2')
        if h == 1: p.asm(1, 'li t0, %d' % NI, 'bgtu s2, t0, noirq'); p.irq(1, 0, 'mtip', 1); p.asm(1, 'noirq:')
        p.asm(h, 'addi s2, s2, -1', 'bnez s2, ' + lp); p.store_slot(h, 's8', 'diff')
    p.asm(0, 'li s3, 0x10000910', 'li s2, 7', 'la s7, amo', 'li t0, 1')
    p.asm(0, *sum([['e%d:' % i, 'sw s2, %d(s3)' % (4 * i)] for i in range(4)], [])); p.asm(0, 'amoadd.w t1, t0, (s7)', 'mv a4, s3', 'mv a5, s2', 'e4:', 'c.sw a5, 0(a4)', 'amoadd.w t1, t0, (s7)')
    p.trap_action(0, 1, 'after'); p.asm(0, 'la s4, poison', 'li s5, 0', 'e5:', 'sw s2, 4(s3)', 'sw s2, 0(s4)', 'sw s2, 0x20(s3)', 'li s5, 1', 'after:', 'lw t2, 0(s4)')
    p.store_slot(0, 't2', 'poison'); p.store_slot(0, 's5', 'younger')
    p.asm(0, 'li s3, 0x40000700', 'e6:', 'sw s2, 0(s3)', 'sw s2, 8(s3)', 'lw t2, 8(s3)'); p.store_slot(0, 't2', 'next')
    p.delay(0, 3000); p.asm(0, 'li t0, 0x8', 'csrc mstatus, t0', 'la s7, amo', 'lw t2, 0(s7)'); p.store_slot(0, 't2', 'amo')
    p.end(0); p.end(1)
    va = [0x10000910 + 4 * i for i in range(4)] + [0x10000910, 0x10000914, 0x40000700]
    p.check('TRAPS', 'x', 'traps', hart=0, match='epc', expected=[{'kind': 'exception', 'code': 7, 'epc': L('e%d' % i), 'tval': a} for i, a in enumerate(va)])
    p.check('IRQ', 'x', 'trap_cause', hart=0, cause=0x80000007, present=True)
    for h in (0, 1): p.check('DIFF%d' % h, 'x', 'slot', addr=SLOT(p, h, 'diff'), expect=0)
    for n, v in (('poison', 0), ('younger', 0), ('next', 7), ('amo', 4 * N + 2)): p.check(n.upper(), 'x', 'slot', addr=SLOT(p, 0, n), expect=v)
    p.check('NOTRAFFIC', 'x', 'axi_mmio', rules=[{'kind': 'no_write', 'lo': 0x10000930, 'hi': 0x10000933, 'window': [None, None]}, {'kind': 'structural', 'window': [None, None]}])
    p.check('END', 'x', 'tohost', code=1); return p
def one(a):
    p, s = a; d = S / 'data/trial3/stress' / ('p%d_s%d' % a); shutil.rmtree(d, ignore_errors=True); d.mkdir(parents=True)
    for n, t in make(s).build(str(d)).items(): (d / n).write_text(t)
    pa = [('+MMIO_ROM=' + (V / 'env/generated/debug_rom.memh').as_posix()) if x.startswith('+MMIO_ROM') else x for x in (d / 'plusargs.txt').read_text().split()]
    r = subprocess.run([str(S / ('data/trial3/p%d/Vtb_top.exe' % p))] + pa, cwd=d, env=R.tool_env(), capture_output=True, text=True, errors='replace', timeout=300)
    (d / 'sim.log').write_text(r.stdout + r.stderr); e = subprocess.run([sys.executable, str(V / 'scripts/evaluate_run.py'), str(d)], capture_output=True, text=True)
    try: j = json.loads((d / 'results.json').read_text(encoding='utf-8'))
    except Exception: return a, 'NO RESULT', [r.stdout[-300:], e.stderr[-400:]]
    return a, j['verdict'], [(c['id'], str(c['errors'][:2])[:260]) for c in j['checks'] if c['status'] != 'pass'] + [l[:150] for l in (r.stdout + r.stderr).splitlines() if 'Assertion' in l][:2]
if __name__ == '__main__':
    with ThreadPoolExecutor(4) as ex:
        res = list(ex.map(one, [(int(p), s) for p in sys.argv[1:] for s in range(1, 13)]))
    print(sum(r[1] == 'PASS' for r in res), '/', len(res), 'PASS')
    for r in res:
        if r[1] != 'PASS' or r[2]: print(r)
