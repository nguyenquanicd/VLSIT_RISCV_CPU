"""Extract the cell list, the per-cell delay and the module traversal of the reported timing paths of a DC run.

Usage: python path_detail.py [run]     (default tp2)
Reads synth_timing_reg2reg.rpt, synth_timing_violate.rpt and synth_timing_in2reg.rpt. For every full path it keeps the
pins with their increment (DC "Incr" column: net delay on input pins, cell delay on output pins), maps every pin to a
functional block by the deepest keyword of its hierarchical name, and splits the path into consecutive block segments.
Outputs ../data/path_detail_<run>.json:
  cell_stats   per library cell on the paths: count, mean, p90 and max cell delay (output-pin increment)
  drive_mix    drive strength share of the cells on the paths
  families     per endpoint family (categories.py): endpoint count below -0.385 ns in the endpoint list, worst path and
               deepest path with start, end, slack, cell count, segments and the full cell list
Exit code 0.
"""
import collections
import json
import os
import re
import statistics as st
import sys
import zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asic_lib as A
import categories as C

NUM = re.compile(r'(-?\d+\.\d+)')
OUTPIN = re.compile(r'/(O|CO|S|ZN|Z|Y|Q|QN|ENCLK|GCLK)$')
DRIVE = re.compile(r'X(\d+)[A-Z]*AL12$')

# keyword -> functional block (the deepest keyword in a pin name wins)
KEYS = [
    ('pmp_ptw', 'PMP check (in the PTW)'), ('pmp_if', 'PMP check (fetch)'), ('pmp_data_if', 'PMP check (data)'),
    ('pmp', 'PMP check'), ('pmpaddr', 'PMP check'), ('fma_multi', 'FPU: FMA'), ('fpnew_fma', 'FPU: FMA'), ('cast_multi', 'FPU: conversion'), ('multifmt', 'FPU'), ('ptw', 'MMU: page-table walker'), ('tlb', 'MMU: TLB'),
    ('mmu', 'MMU'), ('csr_regfile', 'CSR register file'), ('perf_counters', 'performance counters'),
    ('commit_stage', 'commit stage'), ('_fma', 'FPU: FMA'), ('fma_', 'FPU: FMA'), ('divsqrt', 'FPU: div/sqrt'),
    ('vfdsu', 'FPU: div/sqrt'), ('fpnew', 'FPU'), ('fpu_', 'FPU'), ('aes', 'AES/SHA (Zkn)'), ('mult', 'multiplier'),
    ('serdiv', 'integer divider'), ('alu', 'ALU'), ('branch_unit', 'branch unit'),
    ('issue_read_operands', 'issue: operand read'), ('issue_stage', 'issue stage'), ('scoreboard', 'scoreboard'),
    ('re_name', 'issue stage'), ('compressed_decoder', 'decoder (RVC)'), ('decoder', 'decoder'), ('id_stage', 'decode stage'),
    ('instr_queue', 'frontend: instruction queue'), ('instr_realign', 'frontend: realign'), ('instr_scan', 'frontend: scan'),
    ('bht', 'frontend: BHT'), ('btb', 'frontend: BTB'), ('ras', 'frontend: RAS'), ('frontend', 'frontend'),
    ('icache', 'I-cache'), ('load_unit', 'LSU: load unit'), ('store_unit', 'LSU: store unit'),
    ('store_buffer', 'LSU: store buffer'), ('lsu_bypass', 'LSU: bypass'), ('pipe_reg_load', 'LSU: load pipe'),
    ('lsu', 'LSU'), ('ex_stage', 'execute stage'), ('rtab', 'HPDcache: replay table'),
    ('miss_handler', 'HPDcache: miss handler'), ('mshr', 'HPDcache: MSHR'), ('hpdcache_ctrl', 'HPDcache: controller'),
    ('victim_sel', 'HPDcache: victim select'), ('memctrl', 'HPDcache: memory control'), ('hpdcache', 'HPDcache'),
    ('cache_subsystem', 'cache subsystem'), ('tile_coh_adapter', 'tile coherence adapter'),
    ('cache_line_locks', 'cache-line locks'), ('sharer_directory', 'sharer directory'), ('txn_table', 'fabric: transaction table'),
    ('probe_scheduler', 'fabric: probe scheduler'), ('bank_arb', 'fabric: bank arbiter'), ('coh_fabric', 'coherence fabric'),
    ('coh_tile_array', 'coherence tile array'), ('lock_box', 'LLC: lock box'), ('hit_miss', 'LLC: hit/miss unit'),
    ('tag_store', 'LLC: tag store'), ('refill_unit', 'LLC: refill unit'), ('evict_unit', 'LLC: evict unit'),
    ('read_unit', 'LLC: read unit'), ('write_unit', 'LLC: write unit'), ('llc_ways', 'LLC: way switch'),
    ('axi_bypass_demux', 'LLC: bypass demux'), ('axi_llc', 'LLC'), ('axi_mem_mux', 'AXI memory multiplexer'),
    ('axi_route', 'AXI route'), ('pmu', 'cluster PMU'), ('cpucl_csr', 'cluster CSR block'), ('cva6', 'CVA6 core'),
    ('cpu_tile', 'CPU tile'),
]


def block_of(pin):
    best, pos = 'cluster core (glue)', (-1, 0)
    low = pin.lower()
    for k, b in KEYS:
        p = low.rfind(k)
        if p >= 0 and (p + len(k), len(k)) > pos:       # deepest end of a keyword; the longer keyword wins a tie
            best, pos = b, (p + len(k), len(k))
    tile = re.search(r'gen_tile_(\d)__', pin)
    return best, (int(tile.group(1)) if tile else None)


def paths(z, name):
    f = [x for x in z.namelist() if x.endswith(name)]
    if not f:
        return
    cur = None
    for l in z.read(f[0]).decode(errors='replace').splitlines():
        s = l.strip()
        if s.startswith('Startpoint:'):
            cur = {'start': s.split(':', 1)[1].strip(), 'pins': [], 'stage': 0}
        elif cur is None:
            continue
        elif s.startswith('Endpoint:'):
            cur['end'] = s.split(':', 1)[1].strip()
        elif s.startswith('data arrival time'):
            if 'arrival' not in cur:                  # first occurrence: path column; the second is negated
                cur['arrival'] = float(NUM.findall(s)[-1])
            cur['stage'] = 1
        elif s.startswith('library setup time'):
            cur['setup'] = float(NUM.findall(s)[-2])
        elif s.startswith('slack'):
            cur['slack'] = float(NUM.findall(s)[-1])
            yield cur
            cur = None
        elif cur['stage'] == 0:
            m = re.match(r'(\S+)\s+\((\S+)\)\s+(.*)', s)
            if m and not m.group(2).startswith('net'):
                nums = NUM.findall(m.group(3))
                if len(nums) >= 2:
                    cur['pins'].append((m.group(1), m.group(2), float(nums[-2])))


def summarize(p):
    pins = p['pins']
    k = next((i for i, x in enumerate(pins) if re.search(r'/(Q|QN)$', x[0])), 0)
    cells, segs = [], []
    for i, (pin, ref, incr) in enumerate(pins):
        b, tile = block_of(pin)
        if i >= k and OUTPIN.search(pin):
            wire = pins[i - 1][2] if i > 0 and not OUTPIN.search(pins[i - 1][0]) else 0.0
            cells.append({'inst': pin.rsplit('/', 1)[0], 'ref': ref, 'delay': round(incr, 4), 'wire': round(wire, 4),
                          'block': b, 'tile': tile})
        if segs and segs[-1][0] == b:
            segs[-1][1] += 1 if (i >= k and OUTPIN.search(pin)) else 0
            segs[-1][2] += incr
        else:
            segs.append([b, 1 if (i >= k and OUTPIN.search(pin)) else 0, incr])
    segs = [[b, n, round(d, 3)] for b, n, d in segs if n > 0 or d > 0.0005]
    sb, st_tile = block_of(p['start'])
    eb, en_tile = block_of(p['end'])
    return {'start': p['start'], 'end': p['end'], 'slack': p['slack'], 'arrival': p.get('arrival'),
            'setup': p.get('setup'), 'n_cells': len(cells) - 1, 'clk_to_q': cells[0]['delay'] if cells else None,
            'start_block': sb, 'end_block': eb, 'segments': segs, 'cells': cells}


def main():
    run = sys.argv[1] if len(sys.argv) > 1 else 'tp2'
    z = zipfile.ZipFile(os.path.join(A.BASE, A.RUNS[run]))
    best = {}
    for rep in ('synth_timing_reg2reg.rpt', 'synth_timing_violate.rpt', 'synth_timing_in2reg.rpt'):
        for p in paths(z, rep):
            if len(p['pins']) < 4:
                continue
            e = p['end']
            if e not in best or p['slack'] < best[e]['slack']:
                best[e] = p
    summ = [summarize(p) for p in best.values()]
    cell_d = collections.defaultdict(list)
    drive = collections.Counter()
    for s in summ:
        for c in s['cells'][1:]:
            cell_d[c['ref']].append(c['delay'])
            m = DRIVE.search(c['ref'])
            drive['X' + m.group(1) if m else '?'] += 1
    cell_stats = sorted(([r, len(v), round(st.mean(v), 4), round(sorted(v)[int(0.9 * (len(v) - 1))], 4), round(max(v), 4)]
                         for r, v in cell_d.items()), key=lambda x: -x[1])
    ep = A.parse_endpoints(z)
    fam_count = collections.Counter(C.cat_of(n) for n, _, _, _, sl in ep if sl < -0.385)
    fams = collections.defaultdict(list)
    for s in summ:
        fams[C.cat_of(s['end'])].append(s)
    out_f = {}
    for f, lst in fams.items():
        worst = min(lst, key=lambda s: s['slack'])
        deep = max(lst, key=lambda s: s['n_cells'])
        depth = [s['n_cells'] for s in lst]
        out_f[f] = {'paths': len(lst), 'endpoints_below': fam_count.get(f, 0), 'depth_mean': round(st.mean(depth), 1),
                    'depth_max': max(depth), 'worst': worst, 'deepest': deep}
    tot = sum(drive.values())
    out = {'run': run, 'n_paths': len(summ), 'cell_stats': cell_stats,
           'drive_mix': [(k, v, round(100.0 * v / tot, 1)) for k, v in drive.most_common()], 'families': out_f}
    json.dump(out, open(f'../data/path_detail_{run}.json', 'w'), indent=1)
    print(run, 'paths', len(summ))
    print('drive on paths:', out['drive_mix'][:8])
    for r in cell_stats[:15]:
        print('  %-18s n=%6d mean %.4f p90 %.4f max %.4f' % tuple(r))
    for f, d in sorted(out_f.items(), key=lambda kv: -kv[1]['endpoints_below']):
        w = d['worst']
        print('%-55s ep<%4d paths %4d depth mean %.1f max %d | worst %.3f %d cells %s -> %s' %
              (f[:55], d['endpoints_below'], d['paths'], d['depth_mean'], d['depth_max'], w['slack'], w['n_cells'],
               w['start_block'], w['end_block']))


if __name__ == '__main__':
    main()
