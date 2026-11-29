"""For the endpoint families that no implemented option targets, find which logic their reported paths pass through.

Usage: python remaining_cones.py [run]   (default tp2)
Reads the full-path reports (reg2reg, violate, in2reg) of the run, keeps the paths whose endpoint belongs to a remaining
family (categories.py), and classifies each path by the first matching cone: PMP (startpoint pmpaddr_q or a cell in a
pmp instance), FPU (cells in fpu_gen_fpu_i), AES, decoder, instruction queue, MMU/TLB, HPDcache controller, LLC, fabric.
Prints, per family, the number of paths in each cone. Exit code 0.
"""
import collections
import os
import re
import sys
import zipfile
sys.path.insert(0, '.')
import asic_lib as A
import categories as C

REMAINING = {'LSU bypass / load pipe', 'Frontend / I-cache / commit / CSR regfile', 'LLC', 'FPU div/sqrt',
             'HPDcache (rtab/probe lock ICG)', 'Scoreboard other (rd, cause)', 'CCU fabric (txn table, arb)',
             'Multiplier / divider', 'other'}
CONES = [('PMP check', r'pmpaddr_q|i_pmp|pmp_data_if|pmp_entry'), ('FPU', r'fpu_gen_fpu_i|fpnew'),
         ('AES', r'aes_gen_aes_i'), ('div/sqrt', r'vfdsu|divsqrt'), ('decoder', r'decoder_i|id_stage_i'),
         ('instr queue', r'i_instr_queue'), ('MMU/TLB', r'gen_mmu_i_cva6_mmu|tlb'),
         ('HPDcache ctrl', r'hpdcache_ctrl|hpdcache_memctrl|victim_sel'), ('LLC', r'axi_llc'),
         ('fabric', r'coh_fabric|txn_table'), ('CSR counters', r'csr_regfile|instret')]


def cone(p):
    text = p['start'] + ' ' + ' '.join(c[0] for c in p['cells'])
    for name, rx in CONES:
        if re.search(rx, text):
            return name
    return 'other'


run = sys.argv[1] if len(sys.argv) > 1 else 'tp2'
z = zipfile.ZipFile(os.path.join(A.BASE, A.RUNS[run]))
seen = {}
for rep in ('synth_timing_reg2reg.rpt', 'synth_timing_violate.rpt', 'synth_timing_in2reg.rpt'):
    for p in A.iter_paths(z, rep):
        if p['slack'] >= -0.385:
            continue
        fam = C.cat_of(p['end'])
        if fam not in REMAINING:
            continue
        key = p['end']
        if key not in seen or p['slack'] < seen[key][1]:
            seen[key] = (fam, p['slack'], cone(p))
tab = collections.defaultdict(collections.Counter)
for fam, sl, cn in seen.values():
    tab[fam][cn] += 1
for fam, cnt in sorted(tab.items(), key=lambda kv: -sum(kv[1].values())):
    tot = sum(cnt.values())
    print(f'{fam:45s} paths {tot:4d}: ' + ', '.join(f'{k} {v}' for k, v in cnt.most_common()))
