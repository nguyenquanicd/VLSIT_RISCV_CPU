"""Count cells and flip-flops per functional block of the synthesized netlist (module bodies grouped by name).

Usage: python block_cells.py [run]     (default tp2)
The netlist is uniquified, so every module body is one instance; modules are mapped to a block by the first matching
keyword of their name. Writes ../data/block_cells_<run>.json and prints the table. Exit code 0.
"""
import collections
import io
import json
import os
import re
import sys
import zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asic_lib as A

BLOCKS = [
    ('LLC data/tag storage', r'axi_llc.*(data_way|tag_store|sram|tc_sram|mem)'), ('LLC control', r'axi_llc|llc_'),
    ('HPDcache (L1D)', r'hpdcache'), ('I-cache', r'icache'), ('FPU', r'fpnew|fpu|vfdsu|ct_'),
    ('MMU/TLB/PTW', r'tlb|ptw|mmu'), ('LSU', r'load_unit|store_unit|store_buffer|lsu|amo_buffer'),
    ('frontend', r'frontend|bht|btb|ras|instr_queue|instr_realign|instr_scan'),
    ('decode/issue/scoreboard', r'id_stage|decoder|issue|scoreboard|compressed|re_name'),
    ('ALU/MUL/DIV/AES', r'alu|mult|serdiv|aes|branch_unit|csr_buffer'), ('CSR/PMP/commit', r'csr_regfile|pmp|commit|perf_counters'),
    ('register file', r'regfile|ariane_regfile'), ('coherence (fabric, directory)', r'coh_|sharer_directory|probe_scheduler|cache_line_locks'),
    ('AXI interconnect', r'axi_|xbar|demux|mux'), ('PMU/CSR block', r'pmu|cpucl_csr|axil'),
]
BLOCKS_C = [(n, re.compile(r, re.I)) for n, r in BLOCKS]
MOD = re.compile(r'^module\s+(\S+?)\s*[(#;]')
CELL = re.compile(r'^\s*([A-Z][A-Z0-9_]*?X\d+[A-Z]*AL12)\s+\\?\S+\s*\(')


def block(m):
    for n, r in BLOCKS_C:
        if r.search(m):
            return n
    return 'other'


run = sys.argv[1] if len(sys.argv) > 1 else 'tp2'
z = zipfile.ZipFile(os.path.join(A.BASE, A.RUNS[run]))
nl = [x for x in z.namelist() if x.endswith('.function.sv') and '/outputs/' in x][0]
cells = collections.Counter()
ffs = collections.Counter()
mod_ff = collections.Counter()
mod = 'top'
with z.open(nl) as fh:
    for raw in io.TextIOWrapper(fh, encoding='utf-8', errors='replace'):
        m = MOD.match(raw)
        if m:
            mod = m.group(1)
            continue
        c = CELL.match(raw)
        if c:
            b = block(mod)
            cells[b] += 1
            if c.group(1).startswith(('DFF', 'SDFF', 'EDFF')):
                ffs[b] += 1
                mod_ff[mod] += 1
tc, tf = sum(cells.values()), sum(ffs.values())
print(f'{run}: cells {tc}, flip-flops {tf}')
rows = []
for b, n in cells.most_common():
    rows.append((b, n, round(100.0 * n / tc, 1), ffs[b], round(100.0 * ffs[b] / tf, 1)))
    print('  %-32s cells %7d (%4.1f%%)  flip-flops %7d (%4.1f%%)' % rows[-1])
print('top modules by flip-flops:')
for m, n in mod_ff.most_common(12):
    print('   %-70s %7d' % (m[:70], n))
json.dump({'run': run, 'top_ff_modules': mod_ff.most_common(40), 'cells': tc, 'ffs': tf, 'rows': rows}, open(f'../data/block_cells_{run}.json', 'w'), indent=1)
