"""Parsers for Synopsys Design Compiler (X-2025.06-SP5) timing reports of the VLSIT cluster.
Streams large reports directly from the zip; no extraction needed."""
import re, zipfile, os, json, collections

BASE = r'C:\HQuan\002_LEGACY\003_LEGACY_IPDesign\006_RISCV_CPU'
RUNS = {'600_tp1': 'hssc1200pl_2h_600_tp1.zip', '600_tp2': 'hssc1200pl_2h_600_tp2.zip',
        '800_tp1': 'hssc1200pl_2h_800_tp1.zip', '800_tp2': 'hssc1200pl_2h_800_tp2.zip'}
PFX = ''


def member(z, suffix):
    for i in z.infolist():
        if i.filename.endswith(suffix):
            return i.filename
    raise KeyError(suffix)


def classify(name):
    """Coarse functional block of a hierarchical pin/cell name (flattened DC names)."""
    n = name
    tile = re.search(r'gen_tile_(\d)', n)
    t = f't{tile.group(1)}' if tile else 'cl'
    if 'clk_gate' in n:
        # clock-gating cell: classify by what it gates
        base = 'ICG ' + ('perf_counters' if 'perf_counters' in n else 'directory' if 'sharer_directory' in n else 'other')
        return t, base
    if 'fpu_gen_fpu_i' in n or 'fpnew' in n:
        sub = 'fma' if 'fma' in n else 'divsqrt' if ('divsqrt' in n or 'vfdsu' in n) else 'cast' if 'cast' in n else 'noncomp' if 'noncomp' in n else 'other'
        return t, f'CVA6 FPU ({sub})'
    if 'i_mult' in n or 'multiplier' in n:
        return t, 'CVA6 multiplier'
    if 'serdiv' in n:
        return t, 'CVA6 divider'
    if 'i_issue_read_operands' in n:
        return t, 'CVA6 issue read-operands'
    if 'i_scoreboard' in n:
        return t, 'CVA6 scoreboard'
    if 'issue_stage' in n:
        return t, 'CVA6 issue stage (other)'
    if 'csr_regfile' in n:
        return t, 'CVA6 CSR regfile'
    if 'perf_counters' in n:
        return t, 'CVA6 perf counters'
    if 'vaddr_to_be_flushed' in n:
        return t, 'CVA6 ex_stage vaddr_to_be_flushed'
    if 'cva6_mmu' in n or 'tlb' in n or 'ptw' in n or 'gen_mmu' in n:
        return t, 'CVA6 MMU/TLB'
    if 'load_store_unit' in n or 'lsu_i' in n or 'store_buffer' in n or 'load_unit' in n or 'store_unit' in n:
        return t, 'CVA6 LSU / store buffer'
    if 'cva6_mmu' in n or 'tlb' in n or 'ptw' in n:
        return t, 'CVA6 MMU/TLB'
    if 'i_cva6_icache' in n or 'icache' in n:
        return t, 'CVA6 I-cache'
    if 'hpdcache' in n or 'cache_subsystem' in n:
        return t, 'HPDcache / cache subsystem'
    if 'ex_stage' in n:
        return t, 'CVA6 ex_stage (other)'
    if 'commit_stage' in n or 'controller' in n:
        return t, 'CVA6 commit/controller'
    if 'id_stage' in n or 'decoder' in n or 'frontend' in n or 'i_frontend' in n:
        return t, 'CVA6 frontend/decode'
    for key, lab in (('sharer_directory', 'CCU sharer directory'), ('coh_fabric', 'CCU coherence fabric'),
                     ('probe_scheduler', 'CCU probe scheduler'), ('txn_table', 'CCU txn table'),
                     ('tile_coh_adapter', 'CCU tile adapter'), ('cache_line_locks', 'CCU line locks'),
                     ('hpd_probe_engine', 'HPD probe engine'), ('coh_bank_arb', 'CCU bank arbiter'),
                     ('axi_llc', 'LLC'), ('pmu', 'PMU'), ('cpucl_csr', 'CSR block'), ('axil', 'AXI4-Lite bridge/decode'),
                     ('cmo', 'CMO controller/arbiter'), ('axi_mem_mux', 'AXI mem mux'), ('axi_mmio', 'AXI MMIO'),
                     ('axi_route', 'AXI route'), ('dw_adapter', 'AXI DW adapter'), ('addr_decode', 'Address decode')):
        if key in n:
            return 'cl', lab
    return t, 'other'


def parse_qor(z):
    txt = z.read(member(z, 'FINAL_PHASE.m_vlsit_riscv_cluster_axi_top.function.qor.rpt')).decode('utf-8', 'replace')
    d = {}
    for key, pat in (('levels', r'Levels of Logic:\s+([-\d.]+)'), ('crit_len', r'Critical Path Length:\s+([-\d.]+)'),
                     ('wns', r'Critical Path Slack:\s+([-\d.]+)'), ('period', r'Critical Path Clk Period:\s+([-\d.]+)'),
                     ('tns', r'Total Negative Slack:\s+([-\d.]+)'), ('nviol', r'No\. of Violating Paths:\s+([-\d.]+)'),
                     ('hold_wns', r'Worst Hold Violation:\s+([-\d.]+)'), ('hold_tns', r'Total Hold Violation:\s+([-\d.]+)'),
                     ('nhold', r'No\. of Hold Violations:\s+([-\d.]+)')):
        m = re.findall(pat, txt)
        d[key] = [float(x) for x in m]
    # leaf / seq / comb cell counts, area
    for key, pat in (('cells', r'Leaf Cell Count:\s+([\d.]+)'), ('comb', r'Combinational Cell Count:\s+([\d.]+)'),
                     ('seq', r'Sequential Cell Count:\s+([\d.]+)'), ('buf', r'Buf/Inv Cell Count:\s+([\d.]+)'),
                     ('area', r'Design Area:\s+([\d.]+)'), ('cell_area', r'Cell Area:\s+([\d.]+)')):
        m = re.search(pat, txt)
        d[key] = float(m.group(1)) if m else None
    return d


END_RE = re.compile(r'^(\S+)\s+\((\S+)\)\s+([\d.]+)\s+([rf])\s+([-\d.]+)\s+([-\d.]+)\s*$')


def parse_endpoints(z):
    """qor_timing_summary_max: 'report_timing -path end -max_paths 10000' lines."""
    out = []
    with z.open(member(z, 'FINAL_PHASE.m_vlsit_riscv_cluster_axi_top.function.qor_timing_summary_max.rpt')) as f:
        for line in f:
            m = END_RE.match(line.decode('utf-8', 'replace').rstrip('\n'))
            if m:
                out.append((m.group(1), m.group(2), float(m.group(3)), float(m.group(5)), float(m.group(6))))
    return out  # name, celltype, arrival, required, slack


PT_RE = re.compile(r'^\s*(\S+)\s+\((\S+)\)\s+(.*)$')


def iter_paths(z, suffix, limit=None):
    """Yield dict per full path of a 'report_timing -path full' report."""
    cur = None
    cnt = 0
    with z.open(member(z, 'FINAL_PHASE.m_vlsit_riscv_cluster_axi_top.function.' + suffix)) as f:
        for raw in f:
            line = raw.decode('utf-8', 'replace').rstrip('\n')
            s = line.strip()
            if s.startswith('Startpoint:'):
                if cur and 'slack' in cur:
                    yield cur
                    cnt += 1
                    if limit and cnt >= limit:
                        return
                cur = {'start': s.split(':', 1)[1].strip(), 'cells': [], 'group': None}
                continue
            if cur is None:
                continue
            if s.startswith('Endpoint:'):
                cur['end'] = s.split(':', 1)[1].strip()
            elif s.startswith('Path Group:'):
                cur['group'] = s.split(':', 1)[1].strip()
            elif 'data arrival time' in s and 'arrival' not in cur:
                m = re.search(r'([-\d.]+)\s*$', s)
                if m and 'required' not in cur:
                    cur['arrival'] = float(m.group(1))
            elif s.startswith('slack'):
                m = re.search(r'\(([A-Z]+)\)\s+([-\d.]+)', s)
                if m:
                    cur['slack'] = float(m.group(2))
            elif 'data required time' in s and 'required' not in cur:
                m = re.search(r'([-\d.]+)\s*$', s)
                if m:
                    cur['required'] = float(m.group(1))
            elif 'startpoint' not in cur and False:
                pass
            else:
                m = PT_RE.match(line)
                if m and not s.endswith('(net)') and 'slack' not in cur:
                    pin, cell, tail = m.group(1), m.group(2), m.group(3).split()
                    if '/' in pin and len(tail) >= 4:
                        try:
                            incr = float(tail[-3]) if tail[-1] in 'rf' else float(tail[-2])
                        except ValueError:
                            incr = 0.0
                        cur['cells'].append((pin, cell, incr))
        if cur and 'slack' in cur:
            yield cur


def path_stats(p):
    """Levels of logic (output pins with incr>0), buffer/inverter share, sequential endpoint."""
    outs = [c for c in p['cells'] if c[0].rsplit('/', 1)[-1] in ('O', 'Q', 'S', 'CO', 'Z', 'QN') and c[2] > 0]
    n = len(outs)
    bufinv = sum(1 for c in outs if re.match(r'(CLK)?(BUF|INV)', c[1]))
    cell_delay = sum(c[2] for c in outs)
    return n, bufinv, cell_delay
