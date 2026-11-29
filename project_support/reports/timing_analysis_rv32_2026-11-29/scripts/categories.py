"""Assign each of the 10,000 worst endpoints of every run to a root-cause category (the logic cone that was
verified from the full path reports), print shares, how many endpoints stay below a threshold slack, and the
projected worst slack after removing groups of categories."""
import zipfile, os, sys, re, json, collections
sys.path.insert(0, '.')
import asic_lib as A

CATS = [
    # (category, regex on endpoint name, note)
    ('PMP->TLB entries', r'gen_mmu_i_cva6_mmu.*(i_[di]tlb_(content|tags)_q|dtlb_pte_q)', 'S4'),
    ('Directory (PLRU/lookup/read regs)', r'sharer_directory/(?!clk_gate)', 'S3+S8'),
    ('Directory ICG enable', r'sharer_directory.*clk_gate', 'S9'),
    ('AES result loop (scoreboard result, operands, flush addr)',
     r'i_scoreboard.mem_q_reg_\d+__sbe__result|i_issue_read_operands.fu_data_q|vaddr_to_be_flushed', 'NEW AES'),
    ('Scoreboard other (rd, cause)', r'i_scoreboard', 'NEW AES?'),
    ('FPU FMA', r'fpu_gen_fpu_i.*_fma[/_]|fmt_slice.*_fma[/_]', 'S2'),
    ('FPU div/sqrt', r'ct_vfdsu|divsqrt', 'none'),
    ('Multiplier / divider', r'i_mult[/_]', 'S6 dropped'),
    ('LSU bypass / load pipe', r'lsu_i.*(lsu_bypass|i_pipe_reg_load|i_load_unit|store_buffer|i_store_unit)|lsu_i/clk_gate', 'NEW LSU'),
    ('PMU counters', r'u_vlsit_riscv_pmu', 'profile 1'),
    ('HPDcache (rtab/probe lock ICG)', r'hpdcache', 'NEW HPD'),
    ('LLC', r'axi_llc|u_dont_touch_axi_llc|ar_id_counter', 'NEW input cut'),
    ('CCU fabric (txn table, arb)', r'coh_fabric|coh_tile_array', 'S3?'),
    ('CSR block (AXI4-Lite rsp fifo)', r'u_vlsit_cpucl_csr', 'S5'),
    ('Frontend / I-cache / commit / CSR regfile', r'i_frontend|id_stage|icache|commit_stage|csr_regfile', 'NEW FE'),
]
CATS_C = [(n, re.compile(r), note) for n, r, note in CATS]


def cat_of(name):
    for n, r, note in CATS_C:
        if r.search(name):
            return n
    return 'other'


def main():
    runs = sys.argv[1:] or ['tp0', 'tp1', 'tp2']
    out = {}
    for run in runs:
        z = zipfile.ZipFile(os.path.join(A.BASE, A.RUNS[run]))
        ep = A.parse_endpoints(z)
        n = len(ep)
        cnt = collections.Counter()
        worst = {}
        below = collections.Counter()  # slack < -0.385  (600 MHz equivalent)
        for name, cell, arr, req, sl in ep:
            c = cat_of(name)
            cnt[c] += 1
            worst[c] = min(worst.get(c, 9), sl)
            if sl < -0.385:
                below[c] += 1
        print('=' * 20, run, 'endpoints', n, 'slack range %.3f .. %.3f' % (ep[0][4], ep[-1][4]),
              ' below -0.385:', sum(below.values()))
        rows = []
        for c, k in cnt.most_common():
            rows.append((c, k, round(100.0 * k / n, 1), round(worst[c], 3), below[c]))
            print('  %-58s %5d %5.1f%%  worst %6.3f  <-0.385: %5d' % rows[-1])
        out[run] = {'n': n, 'range': [ep[0][4], ep[-1][4]], 'rows': rows}

        # projected worst slack of the sample after removing category sets
        scen = {
            'S3+S8 (directory)': ['Directory (PLRU/lookup/read regs)', 'CCU fabric (txn table, arb)'],
            'S4 (PMP->TLB)': ['PMP->TLB entries'],
            'S2 (FMA)': ['FPU FMA'],
            'S3+S4+S2': ['Directory (PLRU/lookup/read regs)', 'CCU fabric (txn table, arb)', 'PMP->TLB entries', 'FPU FMA'],
            'S3+S4+S2+S9+S5': ['Directory (PLRU/lookup/read regs)', 'CCU fabric (txn table, arb)', 'PMP->TLB entries', 'FPU FMA',
                               'Directory ICG enable', 'CSR block (AXI4-Lite rsp fifo)'],
        }
        out[run]['scen'] = {}
        for sn, cs in scen.items():
            rem = [e for e in ep if cat_of(e[0]) not in cs]
            removed = n - len(rem)
            ws = min(e[4] for e in rem) if rem else None
            nb = sum(1 for e in rem if e[4] < -0.385)
            print('   scenario %-22s removes %5d (%.1f%%)  worst remaining %.3f  remaining below -0.385: %d' %
                  (sn, removed, 100.0 * removed / n, ws, nb))
            out[run]['scen'][sn] = [removed, round(100.0 * removed / n, 1), ws, nb]
    json.dump(out, open('../data/categories.json', 'w'), indent=1)


if __name__ == "__main__":
    main()
