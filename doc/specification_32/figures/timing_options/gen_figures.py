"""Generate the block diagrams of the timing options of the RV32 pipeline build (RV32 HDS Section 8.4).

Usage:   python gen_figures.py            (writes the SVG files next to this script)
Inputs:  none (the diagrams are described below)
Outputs: overview.svg, s4_pmp.svg, dir_stages.svg, g2_aes.svg, g4_mul.svg, g5_sbox.svg, s_misc.svg, g6_vbmatch.svg,
         g7_llc_r.svg, g12a_forwarding.svg, g12b_scoreboard.svg, g12c_silencing.svg, g10_instret.svg,
         g11d_path.svg, g11d_fill.svg, g11d_timing.svg, g11f_path.svg, g11f_levels.svg, g11f_timing.svg,
         g14a_dir_read.svg, g17_sb_result.svg, bug001b_fxarb.svg,
         bug002_hpd_flush_refill.svg, g18_lsu_dtlb.svg, g19_regfile.svg, ..., g23_llc.svg, g8b_probe.svg
Style:   the style of doc/specification/figures/timing_profiles (white background, Arial, black outline);
         added registers are drawn as hatched "REG" blocks, the option that adds them is written above.
Exit codes: 0 on success.
"""
from pathlib import Path

OUT = Path(__file__).resolve().parent
FONT = 'Arial, sans-serif'
REG_FILL = '#e6e6e6'


class Svg:
    def __init__(self, w, h, title, desc):
        self.w, self.h = w, h
        self.s = [f"<?xml version='1.0' encoding='utf-8'?>",
                  f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">',
                  f'  <title>{title}</title>', f'  <desc>{desc}</desc>',
                  '  <defs><marker id="a" markerWidth="10" markerHeight="8" refX="9" refY="4" orient="auto">'
                  '<path d="M0,0 L10,4 L0,8 z" fill="#202020"/></marker>'
                  '<pattern id="h" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
                  f'<rect width="8" height="8" fill="{REG_FILL}"/><line x1="0" y1="0" x2="0" y2="8" stroke="#bbbbbb" stroke-width="2"/>'
                  '</pattern></defs>',
                  f'  <rect width="{w}" height="{h}" fill="white"/>',
                  f'  <text x="24" y="40" font-family="{FONT}" font-size="26" font-weight="bold">{title}</text>',
                  f'  <text x="24" y="68" font-family="{FONT}" font-size="17">{desc}</text>',
                  f'  <line x1="24" y1="82" x2="{w - 24}" y2="82" stroke="#999999"/>']

    def text(self, x, y, t, size=15, bold=False, anchor='middle', color='#202020'):
        t = t.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
        self.s.append(f'  <text x="{x}" y="{y}" text-anchor="{anchor}" font-family="{FONT}" font-size="{size}"'
                      f'{" font-weight=" + chr(34) + "bold" + chr(34) if bold else ""} fill="{color}">{t}</text>')

    def box(self, x, y, w, h, lines, fill='#ffffff', dash=False, size=15, bold_first=False):
        d = ' stroke-dasharray="6,4"' if dash else ''
        self.s.append(f'  <rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="#202020" stroke-width="1.5"{d}/>')
        n = len(lines)
        for i, t in enumerate(lines):
            self.text(x + w / 2, y + h / 2 + (i - (n - 1) / 2) * (size + 4) + size / 3, t, size, bold_first and i == 0)
        return (x, y, w, h)

    def reg(self, x, y, w, h, label, option):
        self.s.append(f'  <rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#h)" stroke="#202020" stroke-width="2"/>')
        self.text(x + w / 2, y + h / 2 + 5, label, 14, True)
        if option:
            self.text(x + w / 2, y - 6, option, 13, True, color='#000000')
        return (x, y, w, h)

    def arrow(self, x1, y1, x2, y2, label=None, dash=False, lx=None, ly=None):
        d = ' stroke-dasharray="6,4"' if dash else ''
        self.s.append(f'  <line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#202020" stroke-width="1.6" marker-end="url(#a)"{d}/>')
        if label:
            self.text(lx if lx is not None else (x1 + x2) / 2, ly if ly is not None else (y1 + y2) / 2 - 7, label, 13)

    def poly(self, pts, dash=False):
        d = ' stroke-dasharray="6,4"' if dash else ''
        p = ' '.join(f'{x},{y}' for x, y in pts)
        self.s.append(f'  <polyline points="{p}" fill="none" stroke="#202020" stroke-width="1.6" marker-end="url(#a)"{d}/>')

    def note(self, x, y, lines, size=14):
        for i, t in enumerate(lines):
            self.text(x, y + i * (size + 5), t, size, anchor='start')

    def group(self, x, y, w, h, label):
        self.s.append(f'  <rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="#7a7a7a" stroke-width="1.2" stroke-dasharray="8,5"/>')
        self.text(x + 10, y + 20, label, 15, True, anchor='start', color='#444444')

    def save(self, name):
        (OUT / name).write_text('\n'.join(self.s + ['</svg>']) + '\n', encoding='utf-8')
        print('wrote', name)


def right(b):
    return b[0] + b[2], b[1] + b[3] / 2


def left(b):
    return b[0], b[1] + b[3] / 2


def link(s, a, b, label=None):
    (x1, y1), (x2, y2) = right(a), left(b)
    s.arrow(x1, y1, x2 - 2, y2, label)


# ---------------------------------------------------------------- overview
def overview():
    s = Svg(1500, 820, 'Timing options of the RV32 pipeline build: where each one acts',
            'PARA_TIMING_PIPE levels (S-items) and the independent options G2 to G7, G10 and G12; all default to 0 = unchanged RTL')
    s.group(30, 100, 960, 560, 'CPU tile (one per hart): CVA6 core and HPDcache')
    iss = s.box(50, 300, 150, 90, ['Issue stage', 'fu_data_q, scoreboard', 'G12: fwd, sb write'], size=13)
    alu = s.box(270, 140, 200, 50, ['ALU / branch / CSR'])
    mul = s.box(270, 210, 200, 60, ['Multiplier', 'G4: two stages'])
    aes = s.box(270, 290, 200, 60, ['AES / SHA (Zkn)', 'G2: result reg, G5: table S-box'], size=13)
    fpu = s.box(270, 370, 200, 60, ['FPU (FMA, conversion)', 'S2: output register'], size=13)
    lsu = s.box(270, 450, 200, 70, ['LSU: MMU/TLB, PTW', 'S7: ASID-match flag', 'S4: PMP check'], size=13)
    csr = s.box(270, 560, 200, 70, ['CSR file, counters', 'S4: PMP mask/base regs', 'S11: events, G10: instret'], size=12)
    flu = s.box(560, 230, 170, 120, ['Fixed-latency', 'write-back mux', '(FLU_WB)'])
    sb = s.box(800, 230, 160, 120, ['Scoreboard', '+ operand', 'forwarding'])
    hpd = s.box(560, 450, 200, 80, ['HPDcache', '(L1 data cache)'])
    for b in (alu, mul, aes, fpu, lsu):
        x1, y1 = right(iss)
        x2, y2 = left(b)
        s.poly([(x1, y1), (230, y1), (230, y2), (x2 - 2, y2)])
    for b in (alu, mul, aes):
        link(s, b, flu)
    s.poly([(470, 400), (520, 400), (520, 330), (558, 330)])
    link(s, flu, sb)
    s.poly([(880, 352), (880, 640), (125, 640), (125, 392)])
    s.text(500, 655, 'result and forwarding back to the issue stage (the AES and multiplier results use this loop)', 13)
    link(s, lsu, hpd)
    s.arrow(370, 558, 370, 523, 'PMP mask/base', lx=430, ly=545)
    s.group(1020, 100, 450, 560, 'Cluster')
    fab = s.box(1040, 160, 140, 90, ['Coherence', 'fabric FSMs', 'G6: match matrix'], size=13)
    dirb = s.box(1270, 150, 180, 220, ['Sharer directory', '', 'S3: lookup stage', 'G3: update and', 'cancel stages',
                                         'S8: delayed PLRU'], size=13)
    s.arrow(1180, 185, 1268, 185, 'lookup', lx=1222, ly=178)
    s.arrow(1180, 225, 1268, 225, 'update, cancel', lx=1222, ly=244)
    s.poly([(760, 490), (1000, 490), (1000, 205), (1038, 205)])
    s.text(900, 480, 'coherence requests and probes', 13)
    axl = s.box(1050, 470, 220, 80, ['AXI4-Lite cluster CSR', 'S5: B/R response cut'], size=13)
    llc = s.box(1050, 570, 220, 70, ['LLC (axi_llc)', 'G7: R fall-through reg'], size=13)
    s.poly([(700, 532), (700, 605), (1048, 605)])
    s.text(800, 597, 'refill reads (AXI AR/R)', 13)
    s.note(40, 690, ['S-items come in cumulative levels: PARA_TIMING_PIPE 1 = S2, S3, S5;  2 = + S4;  3 = + S7, S8, S11.',
                     'G2 to G7 and G12 are separate 0/1 parameters (PARA_TIMING_G2 .. G7, G12) that combine with any PIPE level and any PARA_TIMING_PROFILE.',
                     'Hatched REG blocks in the following figures are the registers each option adds.'], 15)
    s.save('overview.svg')


# ---------------------------------------------------------------- S4
def s4():
    s = Svg(1500, 560, 'S4 (PARA_TIMING_PIPE >= 2): PMP NAPOT mask and base precomputed on the CSR write',
            'The mask decode moves from every PMP check to the clock edge that writes pmpaddr; no added latency, no stale window')
    s.text(40, 120, 'Before (PIPE 0, 1)', 18, True, 'start')
    a = s.box(40, 150, 150, 60, ['pmpaddr_q', '(CSR register)'])
    b = s.box(240, 140, 230, 80, ['NAPOT decode:', 'trailing-ones count,', 'mask and base build'], size=14)
    c = s.box(520, 150, 200, 60, ['address compare', '(addr & mask) == base'], size=14)
    d = s.box(770, 150, 230, 60, ['PTW / data access', 'allow or fault -> TLB fill'], size=14)
    link(s, a, b); link(s, b, c); link(s, c, d)
    s.note(1030, 165, ['Measured path: pmpaddr_q -> i_pmp_ptw', '(25 to 27 cells, 1.1 to 1.4 ns)', '-> MMU (10 cells) -> TLB entry'], 14)
    s.text(40, 300, 'After (PIPE 2, 3)', 18, True, 'start')
    e = s.box(40, 330, 170, 60, ['CSR write data', 'pmpaddr_next'])
    f = s.box(260, 320, 200, 80, ['NAPOT decode', '(same logic,', 'off the check path)'], size=14)
    g = s.reg(510, 325, 160, 70, 'REG mask_q, base_q', 'S4')
    h = s.box(720, 330, 200, 60, ['address compare', '(addr & mask_q) == base_q'], size=14)
    i = s.box(970, 330, 230, 60, ['PTW / data access', 'allow or fault -> TLB fill'], size=14)
    link(s, e, f); link(s, f, g); link(s, g, h); link(s, h, i)
    s.note(40, 450, ['- mask_q and base_q are written at the same edge as pmpaddr_q, so the first access after a pmpaddr write already uses them (test PMP-NAPOT).',
                     '- One register pair per PMP entry (8 entries); only NAPOT entries use them; TOR and NA4 keep their compare.',
                     '- Files: csr_regfile.sv (registers), pmp.sv, pmp_entry.sv, pmp_data_if.sv, ex_stage.sv, load_store_unit.sv, cva6_mmu.sv (ports).'], 15)
    s.save('s4_pmp.svg')


# ---------------------------------------------------------------- S3, G3, S8
def dir_stages():
    s = Svg(1500, 700, 'S3, G3 and S8: request stages of the sharer directory',
            'Every request that enters the directory comes from a register, so the fabric FSM logic no longer adds to the directory paths')
    fsm = s.box(40, 250, 170, 120, ['Fabric context', 'FSM state', '(reg_fsm_ctx_', 'current_state)'], size=14)
    arb = s.box(260, 150, 200, 70, ['bank arbiter:', 'lookup request'], size=14)
    term = s.box(260, 330, 200, 90, ['p_com_dir_term:', 'pick one context per', 'bank, mux payload'], size=14)
    st3 = s.reg(520, 155, 150, 60, 'REG lookup stage', 'S3 (PIPE >= 1)')
    stu = s.reg(520, 320, 150, 50, 'REG update stage', 'G3')
    stc = s.reg(520, 410, 150, 50, 'REG cancel stage', 'G3')
    link(s, fsm, arb); link(s, fsm, term)
    link(s, arb, st3)
    s.arrow(460, 360, 518, 345)
    s.arrow(460, 395, 518, 435)
    el = s.box(730, 220, 220, 180, ['eligibility:', 'set reservation read,', 'bank match,', 'owner match;', 'round-robin',
                                       'lookup / update / cancel'], size=14)
    for r in (st3, stu, stc):
        x1, y1 = right(r)
        s.arrow(x1, y1, 728, 310)
    arr = s.box(1010, 160, 200, 100, ['set read (128 sets x', '8 ways), compare,', 'victim, response reg'], size=14)
    wr = s.box(1010, 300, 200, 100, ['writes: valid bits,', 'PLRU, reservation', 'clear / set'], size=14)
    link(s, el, arr); link(s, el, wr)
    plru = s.reg(1270, 190, 160, 50, 'REG PLRU hit', 'S8 (PIPE 3, async read)')
    s.arrow(1210, 215, 1268, 215)
    s.poly([(1350, 242), (1350, 350), (1212, 350)])
    s.poly([(840, 402), (840, 480), (125, 480), (125, 372)], dash=True)
    s.text(480, 474, 'ready to the fabric (from the stage registers when S3 / G3 are on: ~stage_valid | accepted)', 13)
    s.note(40, 520, ['- Each stage is an elastic one-entry register per bank: o_*_ready = ~stage_valid | w_in_*_ready, so the ready returned to the fabric no longer depends on its own valid.',
                     '- The set stays reserved from the lookup until the staged update or cancel is applied, so a lookup of the same set cannot read the state being changed.',
                     '- S3 alone leaves the update and cancel requests combinational; G3 removes that part (0.3 to 0.4 ns of fabric logic in the measured paths).',
                     '- S8 applies the PLRU update of a lookup hit one clock later (only with the asynchronous directory read, profiles 0 and 1); PLRU is a replacement hint.',
                     '- Cost: one clock before a lookup, update or cancel is applied; LD-LAT measured 0 to +3 cycles over eight misses (accepted range 0 to +16).'], 15)
    s.save('dir_stages.svg')


# ---------------------------------------------------------------- G2
def g2():
    s = Svg(1500, 700, 'G2 (PARA_TIMING_G2 = 1): registered result of the scalar crypto unit',
            'The AES/SHA result reaches the fixed-latency write-back port one clock later, in the slot the multiplier result uses')
    s.text(40, 118, 'Before', 18, True, 'start')
    a = s.box(40, 140, 140, 60, ['fu_data_q', '(issue regs)'])
    b = s.box(220, 140, 130, 60, ['silencing', 'mux'])
    c = s.box(390, 130, 190, 80, ['aes (S-box,', 'MixColumns, rotate)', '1.22 to 1.25 ns'], size=14)
    d = s.box(620, 140, 150, 60, ['FLU result', 'mux'])
    e = s.box(810, 140, 200, 60, ['scoreboard result,', 'operand forwarding'], size=14)
    link(s, a, b); link(s, b, c); link(s, c, d); link(s, d, e)
    s.poly([(910, 202), (910, 240), (110, 240), (110, 202)])
    s.text(510, 256, 'one clock: about 1.66 to 1.72 ns in the measured paths', 13)
    s.text(40, 318, 'After', 18, True, 'start')
    a = s.box(40, 340, 140, 60, ['fu_data_q', '(issue regs)'])
    b = s.box(220, 340, 130, 60, ['silencing', 'mux'])
    c = s.box(390, 330, 190, 80, ['aes', '(G5 selects the', 'table S-box)'], size=14)
    r = s.reg(620, 335, 170, 70, 'REG aes_result_q, id', 'G2')
    d = s.box(830, 340, 150, 60, ['FLU result', 'mux'])
    e = s.box(1020, 340, 200, 60, ['scoreboard result,', 'operand forwarding'], size=14)
    link(s, a, b); link(s, b, c); link(s, c, r); link(s, r, d); link(s, d, e)
    fr = s.box(1260, 330, 200, 80, ['flu_ready_o low', 'while aes_valid_i:', 'issue stage blocks'], size=14)
    s.arrow(1360, 330, 1360, 280, 'to issue stage', lx=1360, ly=272)
    rows = [('Cycle', 'ALU instruction', 'AES instruction with G2 = 1'), ('t', 'issue', 'issue'),
            ('t+1', 'execute, write back', 'AES computes into aes_result_q; flu_ready_o = 0 (no ALU, branch, CSR, AES or MUL issue)'),
            ('t+2', '-', 'result on FLU_WB and forwarded; a dependent instruction may issue')]
    for i, (c0, c1, c2) in enumerate(rows):
        y = 470 + i * 22
        for x, c in ((40, c0), (110, c1), (330, c2)):
            s.text(x, y, c, 15, i == 0, anchor='start')
    s.note(40, 580, ['- Same one-slot contract as the existing multiplier; a flush clears the pending result; a simulation-only check reports any collision.',
                     '- Cost: only Zkn code: +1 cycle for a dependent consumer and one issue bubble after each AES/SHA instruction (AES-LAT +16 over 16).',
                     '- File: ex_stage.sv (register, multiplexer branch, flu_ready_o term).'], 15)
    s.save('g2_aes.svg')


# ---------------------------------------------------------------- G4
def g4():
    s = Svg(1500, 700, 'G4 (PARA_TIMING_G4 = 1): two-stage integer multiplier with an explicit cut',
            '33 x 33 signed product = four 17 x 17 products (stage 1) summed in stage 2; no reliance on retiming')
    ops = s.box(40, 250, 160, 90, ['operands', 'a, b and signs', '(MUL, MULH,', 'MULHU, MULHSU)'], size=14)
    names = ['Al x Bl', 'Al x Bh', 'Ah x Bl', 'Ah x Bh']
    ys = [120, 210, 300, 390]
    regs = []
    for n, y in zip(names, ys):
        m = s.box(260, y, 150, 60, [n, '17 x 17 signed'], size=14)
        s.poly([(200, 295), (230, 295), (230, y + 30), (258, y + 30)])
        r = s.reg(450, y + 5, 110, 50, f'REG pp{names.index(n)}', 'G4' if y == 120 else None)
        link(s, m, r)
        regs.append(r)
    add = s.box(620, 230, 220, 120, ['stage 2:', 'pp0 + ((pp1 + pp2) << 16)', '+ (pp3 << 32)', 'low 64 bits'], size=14)
    for r in regs:
        x1, y1 = right(r)
        s.arrow(x1, y1, 618, 290)
    res = s.reg(890, 260, 160, 60, 'REG mult_result_q', 'existing')
    link(s, add, res)
    mux = s.box(1100, 250, 170, 80, ['result select', '(low / high,', 'CLMUL*)'], size=14)
    link(s, res, mux)
    s.arrow(1270, 290, 1330, 290, 'FLU_WB')
    clm = s.box(260, 490, 150, 60, ['carry-less', 'products'], size=14)
    cr = s.reg(450, 495, 110, 50, 'REG clmul', 'G4')
    link(s, clm, cr)
    s.arrow(560, 520, 1098, 320, 'delayed with the product', lx=900, ly=470)
    pend = s.box(620, 560, 260, 60, ['mult_pending = stage-1 valid', '-> ex_stage: flu_ready_o low'], size=14)
    s.poly([(560, 425), (590, 425), (590, 590), (618, 590)])
    s.note(40, 645, ['Al = {0, a[15:0]}, Ah = {sign_a & a[31], a[31:16]} (17-bit signed), the same for B. Expected stage delay about 1.0 to 1.1 ns against 1.49 ns (estimate).',
                     'Cost: dependent MUL +1 cycle (MUL-LAT +16 over 16); with strategy A each MUL also costs one more issue bubble (MUL-STREAM +16). Files: multiplier.sv, mult.sv, ex_stage.sv.'], 14)
    s.save('g4_mul.svg')


# ---------------------------------------------------------------- G5
def g5():
    s = Svg(1500, 600, 'G5 (PARA_TIMING_G5 = 1): table form of the AES S-box',
            'Same values and latency; fewer logic levels than the bitsliced circuit (relative gate depth of the forward plus inverse pair: 13 against 18)')
    s.text(40, 118, 'Bitsliced circuit of aes_pkg (PARA_TIMING_G5 = 0)', 18, True, 'start')
    b = s.box(40, 140, 110, 60, ['byte', '(sbox_in)'])
    t = s.box(190, 140, 190, 60, ['top linear layer', '(21 XOR outputs)'], size=14)
    n = s.box(420, 140, 210, 60, ['non-linear layer', '(GF inversion, 18 outputs)'], size=14)
    o = s.box(670, 140, 210, 60, ['bottom linear layer', '(8 XOR outputs)'], size=14)
    m = s.box(920, 140, 160, 60, ['fwd / inv', 'select'])
    link(s, b, t); link(s, t, n); link(s, n, o); link(s, o, m)
    s.note(1110, 160, ['XOR-dominated chain: the measured', 'AES path shows about ten XOR2/XNOR2', 'cells of 0.085 to 0.107 ns each'], 14)
    s.text(40, 290, 'Table form (PARA_TIMING_G5 = 1), as in the VLSIT AES-128/256 core', 18, True, 'start')
    b = s.box(40, 320, 110, 60, ['byte', '(sbox_in)'])
    r = s.box(190, 310, 240, 80, ['row select by i[7:4]', '16 rows x 128 bits', '(FIPS 197 constants)'], size=14)
    c = s.box(470, 320, 220, 60, ['byte select by i[3:0]', 'w_row[{~i[3:0],111} -: 8]'], size=14)
    m = s.box(730, 320, 160, 60, ['fwd / inv', 'select'])
    link(s, b, r); link(s, r, c); link(s, c, m)
    s.note(40, 450, ['- Relative comparison (Yosys/ABC, generic gates): CVA6 bitsliced pair depth 18, 286 gates; repository composite pair 28, 191 gates; table pair 13, 1,084 gates.',
                     '- All three equal the FIPS 197 table for all 256 inputs (exhaustive simulation); SBOX-ALL checks every input through AES32ESI and AES32DSI on the RTL.',
                     '- Area: about 800 more gates per hart (about 0.3 % of the cluster cells). Only the RV32 instructions use the table; the RV64 path is unchanged.',
                     '- File: aes.sv (pipeline copy): f_sbox_tab_fwd / f_sbox_tab_inv and the selecting wrappers.'], 15)
    s.save('g5_sbox.svg')


# ---------------------------------------------------------------- S2, S5, S7, S11
def misc():
    s = Svg(1500, 760, 'S2, S5, S7 and S11: the remaining PIPE items',
            'One register stage each, at the end of a measured long path; latency cost only where stated')
    s.text(40, 118, 'S2 (PIPE >= 1): FPU output register', 17, True, 'start')
    a = s.box(40, 135, 160, 60, ['FMA / conversion', 'logic'], size=14)
    r = s.reg(240, 140, 130, 50, 'REG out', 'S2')
    b = s.box(410, 135, 160, 60, ['FPU result', 'arbiter / wb'], size=14)
    link(s, a, r); link(s, r, b)
    s.note(600, 150, ['FPnew pipeline depth: FP32 compute 2 -> 3, conversion 2 -> 3 (FP64 3 -> 4, not in the RV32 build).',
                      'Retiming may rebalance the three FMA stages. Cost: +1 cycle per FP operation (FP-LAT +16, CVT-LAT +16).'], 14)
    s.text(40, 268, 'S5 (PIPE >= 1): AXI4-Lite response cut', 17, True, 'start')
    a = s.box(40, 285, 160, 60, ['cluster CSR', 'block'], size=14)
    r = s.reg(240, 290, 130, 50, 'REG B / R spill', 'S5')
    b = s.box(410, 285, 160, 60, ['AXI4-Lite', 'TOP ports'], size=14)
    link(s, a, r); link(s, r, b)
    s.note(600, 300, ['Two-entry spill register on the B and R channels; breaks the i_axil_bready -> CSR FIFO path.',
                      'Cost: +1 cycle per AXI4-Lite response (software-visible only as access latency; not simulated: no AXI4-Lite master in the testbench).'], 14)
    s.text(40, 418, 'S7 (PIPE 3): per-entry TLB ASID-match flag', 17, True, 'start')
    a = s.box(40, 435, 160, 60, ['satp_d (next ASID),', 'tags_n (entry fill)'], size=13)
    r = s.reg(240, 440, 130, 50, 'REG asid_match', 'S7')
    b = s.box(410, 435, 160, 60, ['TLB lookup', 'hit logic'], size=14)
    link(s, a, r); link(s, r, b)
    s.note(600, 450, ['The ASID comparison moves from every lookup to the entry fill and the satp write (only without the hypervisor extension).',
                      'No latency cost (ASID-SW, ASID-BACK pass). No timing path in the RV32 data shows the ASID compare: optional.'], 14)
    s.text(40, 568, 'S11 (PIPE 3): registered performance-counter events', 17, True, 'start')
    a = s.box(40, 585, 160, 60, ['core event', 'sources'], size=14)
    r = s.reg(240, 590, 130, 50, 'REG events', 'S11')
    b = s.box(410, 585, 160, 60, ['mhpmcounter', 'increment'], size=14)
    link(s, a, r); link(s, r, b)
    s.note(600, 600, ['Each event is counted one clock later; CSR read and write timing unchanged.',
                      'No timing path in the RV32 data shows the CVA6 counters (the cluster PMU is cut by PARA_TIMING_PROFILE 1 and 2): optional.'], 14)
    s.save('s_misc.svg')


# ---------------------------------------------------------------- G6
def g6():
    s = Svg(1500, 720, 'G6 (PARA_TIMING_G6 = 1): registered victim-line match matrix in the coherence fabric',
            'The 52-bit compares move to the write side; the busy check reads one register bit per context pair')
    s.text(40, 118, 'Before', 18, True, 'start')
    a = s.box(40, 140, 190, 70, ['reg_ctx_victim_line[s]', 'w_ctx_pa_line[o]', '(8 + 8 lines)'], size=14)
    b = s.box(270, 140, 190, 70, ['56 compares', '52 bits each', '(about 7 gates)'], size=14)
    c = s.box(500, 140, 170, 70, ['AND w_ctx_valid[o],', 'OR over o != s'], size=14)
    d = s.box(710, 140, 180, 70, ['w_victim_line_busy', '-> internal pick,', 'w_alloc_ready'], size=14)
    e = s.box(930, 140, 200, 70, ['allocation and', 'context FSM', 'next state'], size=14)
    link(s, a, b); link(s, b, c); link(s, c, d); link(s, d, e)
    s.text(585, 238, 'one clock: 39 gates in the worst measured path (slack -0.476 ns at 1.282 ns)', 13)
    s.text(40, 300, 'After', 18, True, 'start')
    w = s.box(40, 320, 200, 110, ['write side:', 'w_alloc_pa_line,', 'w_dir_victim_line[b],', 'stored lines'], size=14)
    k = s.box(280, 320, 200, 110, ['44 compares', '+ zero detects', '(operands are flip-flops', 'or directory outputs)'], size=14)
    m = s.box(520, 320, 170, 110, ['select by the late', 'enables: allocation,', 'lookup response', '(final mux only)'], size=13)
    r = s.reg(730, 340, 190, 70, 'REG reg_vb_match[8][8]', 'G6')
    o = s.box(960, 335, 170, 80, ['AND w_ctx_valid,', 'OR over o != s', '-> busy'], size=14)
    f = s.box(1170, 335, 200, 80, ['internal pick,', 'allocation, FSM', '(about 7 gates less)'], size=14)
    link(s, w, k); link(s, k, m); link(s, m, r); link(s, r, o); link(s, o, f)
    s.note(40, 480, ['Invariant, checked every clock in simulation: reg_vb_match[s][o] == (reg_ctx_victim_line[s] == w_ctx_pa_line[o]).',
                     'Only two events write the operands: an allocation (pa_line of the new context, victim line 0) and a directory lookup response',
                     '(victim line from the bank; it wins over the allocation, as in p_ff_ctx_data). The next matrix value is built from those next values.',
                     'Reset: all ones (both lines reset to 0). Behavior is cycle-exact: every simulated cycle count is equal with G6 = 0 and 1.',
                     'Cost: 64 flip-flops; 44 compares instead of 56. New path to check in synthesis: directory response -> compare -> matrix (about 8 gates).',
                     'File: m_vlsit_riscv_coh_fabric.sv (generate gen_victim_match_reg; G6 = 0 keeps p_com_victim_busy, the original compare).'], 15)
    s.save('g6_vbmatch.svg')


# ---------------------------------------------------------------- G7
def g7():
    s = Svg(1500, 720, 'G7 (PARA_TIMING_G7 = 1): fall-through register on the LLC read-data channel',
            'RREADY to the LLC comes from a flip-flop, which opens the LLC -> HPDcache -> RREADY loop; no cycle is added')
    s.text(40, 118, 'Before', 18, True, 'start')
    a = s.box(40, 140, 160, 70, ['LLC way switch,', 'bypass demux', '(R valid, data)'], size=14)
    b = s.box(240, 140, 150, 70, ['memory mux,', 'AXI route'], size=14)
    c = s.box(430, 140, 200, 70, ['HPDcache miss handler', 'mem_resp_ready', '(depends on valid)'], size=14)
    d = s.box(670, 140, 150, 70, ['RREADY back', 'through route'], size=14)
    e = s.box(860, 140, 220, 70, ['LLC bypass demux', 'in-flight counter', '(per AXI ID)'], size=14)
    link(s, a, b); link(s, b, c); link(s, c, d); link(s, d, e)
    s.text(560, 238, 'one clock: 67 gates in the worst measured path (slack -0.473 ns at 1.282 ns); 33 of 95 sampled LLC paths', 13)
    s.text(40, 300, 'After', 18, True, 'start')
    a = s.box(40, 330, 160, 70, ['LLC way switch,', 'bypass demux'], size=14)
    r = s.reg(250, 330, 210, 70, 'REG fall_through_register', 'G7')
    b = s.box(510, 330, 150, 70, ['memory mux,', 'AXI route'], size=14)
    c = s.box(700, 330, 200, 70, ['HPDcache miss handler', 'mem_resp_ready'], size=14)
    link(s, a, r); link(s, r, b); link(s, b, c)
    s.poly([(800, 402), (800, 440), (355, 440), (355, 402)])
    s.text(580, 456, 'RREADY ends at the register (pop, full flag)', 13)
    s.arrow(250, 380, 202, 380, None)
    s.text(225, 425, 'ready_o = ~full (flip-flop)', 13)
    rows = [('Register state', 'LLC beat', 'HPDcache ready', 'Result'),
            ('empty', 'valid', '1', 'beat passes in the same clock (fall-through): no added cycle'),
            ('empty', 'valid', '0', 'beat stored; the LLC sees it accepted (without G7 the LLC would hold it)'),
            ('full', '-', '1', 'stored beat delivered; LLC waits one clock, as it would without G7'),
            ('full', '-', '0', 'beat held; LLC waits')]
    for i, row in enumerate(rows):
        y = 510 + i * 22
        for x, t in zip((40, 210, 330, 480), row):
            s.text(x, y, t, 15, i == 0, anchor='start')
    s.note(40, 640, ['One FIFO for all IDs keeps the AXI order. Checked: per-beat scoreboard in the cluster simulations, and a stand-alone test of 20,000 beats',
                     'under random stalls in which every beat leaves in the same clock as on a direct connection. Cost: 74 flip-flops. File: m_vlsit_riscv_cluster_core.sv.'], 15)
    s.save('g7_llc_r.svg')


# ---------------------------------------------------------------- G12 helpers: gate symbols
def mux(s, x, y, h, n_in, label='', sel_label=''):
    """Trapezoid multiplexer, inputs on the left, output on the right; returns (out_x, out_y, in_ys)."""
    w = 34
    s.s.append(f'  <path d="M{x},{y} L{x + w},{y + 10} L{x + w},{y + h - 10} L{x},{y + h} Z" fill="#ffffff" stroke="#202020" stroke-width="1.5"/>')
    if label:
        s.text(x + w / 2, y + h / 2 + 4, label, 11)
    if sel_label:
        s.arrow(x + w / 2, y + h + 26, x + w / 2, y + h - 4)
        s.text(x + w / 2, y + h + 40, sel_label, 11)
    ys = [y + (k + 1) * h / (n_in + 1) for k in range(n_in)]
    return x + w, y + h / 2, ys


def gate(s, x, y, kind, label=''):
    """AND / OR gate symbol 36 x 30; returns (out_x, out_y, in_y1, in_y2)."""
    if kind == 'and':
        s.s.append(f'  <path d="M{x},{y} L{x + 18},{y} A15,15 0 0 1 {x + 18},{y + 30} L{x},{y + 30} Z" fill="#ffffff" stroke="#202020" stroke-width="1.5"/>')
    else:
        s.s.append(f'  <path d="M{x},{y} Q{x + 22},{y} {x + 36},{y + 15} Q{x + 22},{y + 30} {x},{y + 30} Q{x + 9},{y + 15} {x},{y} Z" fill="#ffffff" stroke="#202020" stroke-width="1.5"/>')
    if label:
        s.text(x + 16, y - 5, label, 11)
    return x + 36, y + 15, y + 8, y + 22


def g12a():
    s = Svg(1500, 900, 'G12a (PARA_TIMING_G12 = 1): one-level forwarding of the write-back data',
            'Same function in every clock; the write-back data passes one AND-OR level instead of three multiplexer levels')
    # ---------------- before
    s.text(40, 112, 'Before: write-back data -> per-entry override -> 8:1 by hazard index -> operand multiplexer -> fu_data_q (about 11 cells)', 16, True, 'start')
    s.box(30, 150, 150, 50, ['wb[p].data', '(ALU, load, FPU...)'], size=12)
    s.box(30, 230, 150, 50, ['sbe[e].result', '(scoreboard regs)'], size=12)
    xs = []
    for e in range(3):
        ox, oy, ys = mux(s, 260, 135 + e * 55, 50, 2, 'e%d' % e if e < 2 else 'e7')
        s.poly([(180, 175), (220, 175), (220, ys[0]), (258, ys[0])])
        s.poly([(180, 255), (230, 255), (230, ys[1]), (258, ys[1])])
        xs.append((ox, oy))
    s.text(285, 318, 'override per entry: wb[p].valid & trans_id == e', 11)
    s.text(285, 333, '(one 2:1 per write-back port)', 11)
    mx, my, mys = mux(s, 420, 130, 170, 3, '8:1')
    for k, (ox, oy) in enumerate(xs):
        s.poly([(ox, oy), (380, oy), (380, mys[k]), (418, mys[k])])
    s.arrow(437, 340, 437, 302, None)
    s.text(437, 356, 'idx_hzd_rs1 (raw checker)', 11)
    s.text(470, 125, 'fwd_res[idx]', 11)
    s.box(560, 280, 140, 46, ['regfile, PC,', 'zimm, imm'], size=12)
    ox2, oy2, ys2 = mux(s, 740, 160, 140, 2, 'op')
    s.poly([(mx, my), (710, my), (710, ys2[0]), (738, ys2[0])])
    s.poly([(700, 303), (720, 303), (720, ys2[1]), (738, ys2[1])])
    s.arrow(757, 340, 757, 292, None)
    s.text(757, 356, 'forward_rs1, use_pc, use_zimm', 11)
    s.reg(880, 205, 120, 50, 'fu_data_q', None)
    s.arrow(ox2, oy2, 878, 230)
    s.text(1040, 200, 'Data levels after the write-back data:', 13, True, 'start')
    s.text(1040, 222, '1. override 2:1 per port (chain)', 13, False, 'start')
    s.text(1040, 242, '2. 8:1 by the hazard index (3 levels)', 13, False, 'start')
    s.text(1040, 262, '3. operand multiplexer (2 to 4 levels)', 13, False, 'start')
    s.text(1040, 288, 'Measured: cells 28 to 39 of the 39-cell', 13, False, 'start')
    s.text(1040, 306, 'ALU -> fu_data_q path (tp2)', 13, False, 'start')
    s.s.append('  <line x1="30" y1="390" x2="1470" y2="390" stroke="#999999" stroke-dasharray="6,4"/>')
    # ---------------- after
    s.text(40, 430, 'After: the operand multiplexer sees the scoreboard value only; the write-back data is chosen last by a one-hot select', 16, True, 'start')
    s.box(30, 470, 160, 50, ['sbe[e].result', '(scoreboard regs)'], size=12)
    m1x, m1y, m1ys = mux(s, 240, 455, 80, 2, '8:1')
    s.poly([(190, 495), (215, 495), (215, m1ys[0]), (238, m1ys[0])])
    s.arrow(257, 560, 257, 527, None)
    s.text(257, 575, 'idx_hzd_rs1', 11)
    s.box(330, 560, 130, 46, ['regfile, PC,', 'zimm, imm'], size=12)
    m2x, m2y, m2ys = mux(s, 500, 455, 120, 2, 'op')
    s.poly([(m1x, m1y), (480, m1y), (480, m2ys[0]), (498, m2ys[0])])
    s.poly([(460, 583), (485, 583), (485, m2ys[1]), (498, m2ys[1])])
    s.text(560, 450, 'base operand (registered sources only)', 11)
    # control
    s.box(30, 660, 220, 70, ['wb[p].valid, wb[p].ex_valid,', 'wb[p].trans_id, idx_hzd_rs1,', 'forward_rs1, use_pc, use_zimm'], size=12)
    s.box(300, 660, 200, 70, ['compare trans_id == idx', 'last port wins (priority)', '-> one-hot wbm[p], sel'], size=12)
    s.arrow(250, 695, 298, 695)
    s.text(150, 750, 'control signals only (no data)', 11)
    # data and-or
    s.box(560, 760, 150, 50, ['wb[p].data', '(ALU, load, FPU...)'], size=12)
    gx, gy, gi1, gi2 = gate(s, 780, 740, 'and', 'AND per port')
    s.poly([(710, 785), (740, 785), (740, gi2), (778, gi2)])
    s.poly([(500, 695), (760, 695), (760, gi1), (778, gi1)])
    ox3, oy3, _, _ = gate(s, 860, 740, 'or', 'OR')
    s.arrow(gx, gy, 858, gy)
    m3x, m3y, m3ys = mux(s, 960, 470, 300, 2, '2:1', '')
    s.poly([(m2x, m2y), (900, m2y), (900, m3ys[0]), (958, m3ys[0])])
    s.poly([(ox3, oy3), (930, oy3), (930, m3ys[1]), (958, m3ys[1])])
    s.poly([(400, 730), (400, 830), (977, 830), (977, 762)])
    s.text(700, 848, 'sel = forward_rs1 & |wbm & ~use_pc & ~use_zimm', 12)
    s.reg(1040, 595, 120, 50, 'fu_data_q', None)
    s.arrow(m3x, m3y, 1038, 620)
    s.text(1190, 560, 'Write-back data now passes:', 13, True, 'start')
    s.text(1190, 582, 'AND + OR + 2:1 (about 2 to 3 cells)', 13, False, 'start')
    s.text(1190, 608, 'Same priority as before: the last', 13, False, 'start')
    s.text(1190, 626, 'write-back port wins; PC, zimm and', 13, False, 'start')
    s.text(1190, 644, 'immediate still win over forwarding.', 13, False, 'start')
    s.text(1190, 670, 'rs2 and rs3 (FMA third operand) and', 13, False, 'start')
    s.text(1190, 688, 'rs1_forwarding_o use the same scheme.', 13, False, 'start')
    s.save('g12a_forwarding.svg')


def g12b():
    s = Svg(1500, 640, 'G12b (PARA_TIMING_G12 = 1): scoreboard payload written without the mispredict flush',
            'The slot at the issue pointer is free, so its payload is not read before the slot is issued again')
    s.text(40, 112, 'Before: one write enable for the whole entry', 16, True, 'start')
    s.box(30, 140, 180, 60, ['branch compare (ALU)', '-> resolved_branch', '-> flush_unissued'], size=12)
    s.box(30, 220, 180, 44, ['decoded_instr_valid', '& decoded_instr_ack'], size=12)
    gx, gy, g1, g2 = gate(s, 270, 190, 'and', 'valid & ack & !flush')
    s.poly([(210, 170), (240, 170), (240, g1), (268, g1)])
    s.poly([(210, 242), (240, 242), (240, g2), (268, g2)])
    s.s.append(f'  <circle cx="264" cy="{g1}" r="4" fill="white" stroke="#202020"/>')
    s.icg = None
    s.box(380, 175, 150, 60, ['ICG enable', 'of the entry'], size=12)
    s.arrow(gx, gy, 378, 205)
    s.reg(580, 140, 220, 50, 'payload: rd, op, fu, pc, result...', None)
    s.reg(580, 220, 220, 50, 'status: issued, valid, ex.valid', None)
    s.poly([(530, 205), (555, 205), (555, 165), (578, 165)])
    s.poly([(555, 205), (555, 245), (578, 245)])
    s.text(850, 165, 'Path B (tp2): ALU compare 20 cells -> flush (31) ->', 13, False, 'start')
    s.text(850, 185, 'enable of every payload field (45 to 48 cells);', 13, False, 'start')
    s.text(850, 205, '40 rd endpoints and 10 ICG latches', 13, False, 'start')
    s.s.append('  <line x1="30" y1="310" x2="1470" y2="310" stroke="#999999" stroke-dasharray="6,4"/>')
    s.text(40, 350, 'After: two enables', 16, True, 'start')
    s.box(30, 380, 180, 44, ['decoded_instr_valid', '& decoded_instr_ack'], size=12)
    s.box(30, 470, 180, 60, ['branch compare (ALU)', '-> resolved_branch', '-> flush_unissued'], size=12)
    s.box(380, 380, 150, 44, ['ICG enable', '(payload)'], size=12)
    s.arrow(210, 402, 378, 402)
    gx, gy, g1, g2 = gate(s, 270, 460, 'and', 'valid & ack & !flush')
    s.poly([(240, 402), (240, g1), (268, g1)])
    s.poly([(210, 500), (240, 500), (240, g2), (268, g2)])
    s.s.append(f'  <circle cx="264" cy="{g2}" r="4" fill="white" stroke="#202020"/>')
    s.box(380, 455, 150, 44, ['enable (status bits,', 'issue pointer)'], size=12)
    s.arrow(gx, gy, 378, 477)
    s.reg(580, 377, 220, 50, 'payload: rd, op, fu, pc, result...', None)
    s.reg(580, 452, 220, 50, 'status: issued, valid, ex.valid', None)
    s.arrow(530, 402, 578, 402)
    s.arrow(530, 477, 578, 477)
    s.text(850, 395, 'Payload enable no longer depends on the branch.', 13, True, 'start')
    s.text(850, 418, 'If the instruction is flushed: payload written, issued = 0,', 13, False, 'start')
    s.text(850, 438, 'valid and ex.valid keep their value, pointer not advanced.', 13, False, 'start')
    s.text(850, 462, 'Readers check issued / valid first: raw checker (still_issued),', 13, False, 'start')
    s.text(850, 482, 'forwarding, write-back (issued), commit (valid).', 13, False, 'start')
    s.text(40, 590, 'Status logic and issue pointer keep the flush (about 31 cells after G12c); payload ICGs and rd fields leave the branch path.', 13, False, 'start')
    s.save('g12b_scoreboard.svg')


def g12c():
    s = Svg(1500, 470, 'G12c (PARA_TIMING_G12 = 1): no operand silencing of the one-cycle units',
            'Every user of one_cycle_data already qualifies it with its own valid, so silencing only saved switching power')
    s.text(40, 112, 'Before', 16, True, 'start')
    s.box(30, 140, 220, 60, ['alu_valid | branch_valid |', 'csr_valid | aes_valid'], size=12)
    gx, gy, g1, g2 = gate(s, 300, 155, 'or', 'OR')
    s.arrow(250, 170, 298, 170)
    s.box(380, 150, 140, 40, ['buffer tree', '(about 100 bits)'], size=11)
    s.arrow(gx, gy, 378, 170)
    s.box(30, 230, 220, 44, ['fu_data_q (operands)'], size=12)
    ax, ay, a1, a2 = gate(s, 570, 190, 'and', 'AND (silence)')
    s.poly([(520, 170), (545, 170), (545, a1), (568, a1)])
    s.poly([(250, 252), (545, 252), (545, a2), (568, a2)])
    s.box(650, 180, 140, 50, ['ALU, branch,', 'CSR, AES'], size=12)
    s.arrow(ax, ay, 648, 205)
    s.text(850, 175, 'Cells 1 to 5 of the 39-cell ALU loop and of', 13, False, 'start')
    s.text(850, 195, 'the 48-cell branch -> scoreboard path (tp2)', 13, False, 'start')
    s.s.append('  <line x1="30" y1="300" x2="1470" y2="300" stroke="#999999" stroke-dasharray="6,4"/>')
    s.text(40, 340, 'After', 16, True, 'start')
    s.box(30, 370, 220, 44, ['fu_data_q (operands)'], size=12)
    s.box(650, 365, 140, 50, ['ALU, branch,', 'CSR, AES'], size=12)
    s.arrow(250, 392, 648, 390)
    s.text(850, 375, 'Results are used only under alu/branch/csr/aes valid', 13, False, 'start')
    s.text(850, 395, '(FLU multiplexer, branch unit, CSR buffer, AES latch).', 13, False, 'start')
    s.text(850, 415, 'Cost: the units also switch when fu_data_q holds an', 13, False, 'start')
    s.text(850, 435, 'LSU, MUL or FPU instruction (small dynamic power).', 13, False, 'start')
    s.save('g12c_silencing.svg')


def g10():
    s = Svg(1500, 700, 'G10 (PARA_TIMING_G10 = 1): retired-instruction counter with a registered increment',
            'Software reads the same value in every clock: instret_view = instret_q + inc_q equals today\'s instret_q')
    s.text(40, 112, 'Before: commit decision and 64-bit addition in one clock (about 40 cells; 96 endpoints, worst -0.426 ns)', 16, True, 'start')
    s.box(30, 140, 230, 70, ['commit stage:', 'commit_ack[1:0], ex.valid', '(CSR exception check, head)'], size=12)
    s.box(300, 150, 150, 50, ['count (0..2)', 'debug, inhibit'], size=12)
    s.box(490, 140, 170, 70, ['64-bit add', 'instret_q + count'], size=13)
    ox, oy, ys = mux(s, 700, 130, 90, 2, 'wr')
    s.reg(830, 150, 140, 50, 'instret_q', None)
    s.arrow(260, 175, 298, 175)
    s.arrow(450, 175, 488, 175)
    s.poly([(660, 175), (680, 175), (680, ys[0]), (698, ys[0])])
    s.text(640, 245, 'csr_wdata (MINSTRET/H write)', 11)
    s.poly([(560, 232), (690, 232), (690, ys[1]), (698, ys[1])])
    s.arrow(ox, oy, 828, 175)
    s.box(1010, 140, 160, 70, ['CSR read', 'MINSTRET/H,', 'INSTRET/H, RVFI'], size=12)
    s.poly([(970, 175), (990, 175), (990, 175), (1008, 175)])
    s.poly([(900, 150), (900, 120), (520, 120), (520, 138)])
    s.s.append('  <line x1="30" y1="290" x2="1470" y2="290" stroke="#999999" stroke-dasharray="6,4"/>')
    s.text(40, 330, 'After: the commit decision ends at a 2-bit register; the counter adds a registered increment', 16, True, 'start')
    s.box(30, 360, 230, 70, ['commit stage:', 'commit_ack[1:0], ex.valid', '(unchanged)'], size=12)
    s.box(300, 370, 150, 50, ['count (0..2)', '0 in a write clock'], size=12)
    s.reg(490, 370, 110, 50, 'inc_q', 'G10')
    s.arrow(260, 395, 298, 395)
    s.arrow(450, 395, 488, 395)
    s.box(650, 360, 190, 70, ['instret_view =', 'instret_q + inc_q', '(registered inputs)'], size=12)
    s.arrow(600, 395, 648, 395)
    ox, oy, ys = mux(s, 890, 350, 90, 2, 'wr')
    s.poly([(840, 395), (870, 395), (870, ys[0]), (888, ys[0])])
    s.box(650, 460, 190, 50, ['view + k, half replaced', 'by csr_wdata on a write'], size=11)
    s.poly([(840, 485), (875, 485), (875, ys[1]), (888, ys[1])])
    s.reg(1010, 370, 140, 50, 'instret_q', None)
    s.arrow(ox, oy, 1008, 395)
    s.poly([(1080, 370), (1080, 340), (745, 340), (745, 358)])
    s.box(1200, 360, 160, 70, ['CSR read, RVFI:', 'instret_view', '(exact)'], size=12)
    s.poly([(840, 380), (860, 380), (860, 330), (1280, 330), (1280, 358)])
    s.note(40, 560, ['Invariant: instret_view(t) = value of instret_q today, in every clock. Without a write: view(t+1) = view(t) + count(t).',
                     'Write clock: the CSR instruction is the commit head and retires alone, so today\'s increment is k = 1 (0 in debug mode or with',
                     'mcountinhibit[2]); G10 applies k directly and sets inc_n = 0, giving the same halves and the same carry as today.',
                     'Cost: 2 flip-flops per tile. The commit decision still ends at inc_q, as long as the commit -> register-file write paths.'], 14)
    s.save('g10_instret.svg')


def g11d_path():
    s = Svg(1560, 900, 'G11d (PARA_TIMING_G11D = 1): PMP decision of loads and stores taken in clock 1 from cached summaries',
            'Before: the full PMP check (8 entries) runs in clock 2 on the physical address. After: clock 2 only selects the fault with a registered allow bit')
    s.text(40, 112, 'Before: clock 2 = registered address -> PMP check of 8 entries (14..28 cells) -> access fault -> tag / kill, HPDcache controller', 16, True, 'start')
    s.box(30, 140, 200, 70, ['load / store unit', 'vaddr, is_store', '(clock 1)'], size=12)
    s.box(270, 140, 170, 70, ['DTLB lookup', 'lu_hit, ppn'], size=13)
    s.box(480, 145, 160, 60, ['lsu_dtlb_hit_o', '(same clock)'], size=12)
    s.reg(680, 150, 150, 50, 'vaddr_q, pte_q', None)
    s.box(870, 140, 140, 70, ['paddr', '{ppn, offset}'], size=13)
    s.box(1050, 130, 190, 90, ['pmp (8 entries)', 'TOR compares,', 'NAPOT mask/base'], size=12, fill='#f4d6d6')
    s.box(1280, 140, 140, 70, ['access fault', '-> tag / kill'], size=12)
    s.arrow(230, 175, 268, 175)
    s.arrow(440, 175, 478, 175)
    s.poly([(440, 160), (460, 160), (460, 120), (755, 120), (755, 148)])
    s.arrow(830, 175, 868, 175)
    s.arrow(1010, 175, 1048, 175)
    s.arrow(1240, 175, 1278, 175)
    s.text(1145, 245, 'critical: 119 + 52 endpoints, worst -0.474 ns at 1.282 ns', 13, color='#8a0000')
    s.s.append('  <line x1="30" y1="275" x2="1530" y2="275" stroke="#999999" stroke-dasharray="6,4"/>')
    s.text(40, 310, 'After: clock 1 = lookups in parallel with the DTLB; clock 2 = registered allow bit -> one AND-OR -> access fault', 16, True, 'start')
    s.box(30, 345, 200, 70, ['load / store unit', 'vaddr, is_store,', 'class (M or S/U)'], size=12)
    s.box(270, 330, 190, 56, ['DTLB lookup + {uni, w, r}', '(3 bits per entry)'], size=12)
    s.box(270, 396, 190, 56, ['page cache: identity', '+ sub-page entries'], size=12)
    s.box(270, 462, 190, 56, ['exact-access entry', '(one word)'], size=12)
    s.arrow(230, 380, 268, 358)
    s.arrow(230, 380, 268, 424)
    s.arrow(230, 380, 268, 490)
    s.box(510, 360, 200, 120, ['ready =', 'dtlb_uni (translated)', '| page uni | word hit', '| misaligned;', 'allow = r or w of the', 'source that hit'], size=12)
    s.arrow(460, 358, 508, 390)
    s.arrow(460, 424, 508, 424)
    s.arrow(460, 490, 508, 458)
    s.box(760, 340, 200, 56, ['lsu_dtlb_hit_o =', 'tlb hit & ready'], size=12)
    s.arrow(710, 390, 758, 368)
    s.reg(760, 430, 200, 50, 'allow_q, ready_q', 'G11d')
    s.arrow(710, 450, 758, 455)
    s.box(1010, 330, 170, 70, ['paddr (unchanged)'], size=12)
    s.box(1010, 420, 170, 70, ['valid = req & ready_q', 'fault = !allow_q'], size=12, fill='#dff0d8')
    s.arrow(960, 455, 1008, 455)
    s.box(1230, 375, 170, 70, ['access fault', '-> tag / kill'], size=12)
    s.arrow(1180, 455, 1228, 420)
    s.arrow(1180, 365, 1228, 400)
    s.box(510, 560, 260, 80, ['miss (ready = 0): the unit sees a', 'DTLB miss: ABORT, WAIT_TRANSLATION,', 'retry every clock'], size=12, dash=True)
    s.box(820, 560, 300, 80, ['fills (start at registers): summary unit', '(page) or exact check (word);', 'see Figure 8.4-O'], size=12, dash=True)
    s.arrow(610, 482, 610, 558, dash=True)
    s.arrow(770, 600, 818, 600, dash=True)
    s.note(40, 700, ['Rule: an access that saw lsu_dtlb_hit_o = 1 in clock 1 always gets its decision in clock 2 (the load unit goes to SEND_TAG and the store unit to',
                     'VALID_STORE without looking at valid again); an access that saw 0 is not valid in clock 2 and has no exception, exactly as after a DTLB miss.',
                     'Clock 2 keeps the address formation and the HPDcache tag path (about 22 to 27 cells at 1.282 ns; estimate before synthesis).',
                     'The full PMP check of pmp_data_if remains only for the simulation-only G11D-EQ comparison (removed by synthesis: its output is unused).'], 14)
    s.save('g11d_path.svg')


def g11d_fill():
    s = Svg(1560, 860, 'G11d: page summary unit, exact check and flush',
            'Summary {uni, w, r} of a page for a class: the first applicable PMP entry that intersects the page decides; uni = it contains the whole page')
    s.text(40, 112, 'Summary unit (three register stages; every stage starts at registers)', 16, True, 'start')
    s.box(30, 140, 230, 90, ['DTLB update from the', 'shared TLB (priority)', 'page: 4 KiB or 4 MiB, class S/U'], size=12)
    s.box(30, 250, 230, 90, ['page-cache miss (clock 2):', 'physical 4 KiB page of', 'the access, class of the access'], size=12)
    s.reg(300, 190, 150, 60, 'stage 0', 'request')
    s.arrow(260, 185, 298, 210)
    s.arrow(260, 295, 298, 235)
    s.box(490, 140, 300, 160, ['classify each entry i vs [pb, pe):', 'TOR [A(i-1), A(i)), A = pmpaddr, bit 0 cleared:', '  disjoint: A(i) <= pb | A(i-1) >= pe | empty', '  contains: A(i-1) <= pb & A(i) >= pe', 'NAPOT mask = ~(a ^ (a + 1)) << 2:', '  overlap and size >= page: contains', 'NA4, OFF: disjoint (NA4 never matches)'], size=11)
    s.arrow(450, 220, 488, 220)
    s.reg(830, 190, 150, 60, 'stage 1', '2 bits x 8')
    s.arrow(790, 220, 828, 220)
    s.box(1020, 150, 260, 140, ['priority (as pmp.sv):', 'first entry with (S/U or locked)', 'and not disjoint:', '  contains -> {1, w, r}', '  partial  -> {0, 0, 0}', 'none -> {1, M, M}'], size=11)
    s.arrow(980, 220, 1018, 220)
    s.box(1320, 140, 200, 60, ['DTLB entry write', '(held update + bits)'], size=12)
    s.box(1320, 230, 200, 60, ['page-cache entry write', '(round robin)'], size=12)
    s.arrow(1280, 200, 1318, 170)
    s.arrow(1280, 240, 1318, 260)
    s.text(800, 345, 'DTLB refill: update captured at U, classified at U+1, written at U+2 (+2 clocks); the shared TLB sees no new DTLB request meanwhile', 13)
    s.s.append('  <line x1="30" y1="370" x2="1530" y2="370" stroke="#999999" stroke-dasharray="6,4"/>')
    s.text(40, 405, 'Exact check (4 KiB page not uniform) and page cache', 16, True, 'start')
    s.box(30, 430, 230, 80, ['word miss (clock 2):', 'paddr, store, class,', 'vaddr word, ASID'], size=12)
    s.reg(300, 445, 150, 50, 'x regs', 'request')
    s.box(490, 430, 220, 80, ['pmp instance (8 entries)', 'on registered inputs', '(NAPOT mask/base of S4)'], size=12)
    s.reg(750, 445, 200, 50, 'exact entry', '1 entry')
    s.arrow(260, 470, 298, 470)
    s.arrow(450, 470, 488, 470)
    s.arrow(710, 470, 748, 470)
    s.box(1010, 420, 500, 110, ['page cache, NPc = ID + SUB entries:', 'identity [0, ID): key {page, class M or S/U}, untranslated accesses', 'sub-page [ID, NPc): key {virtual 4 KiB page, ASID}, inside a', 'non-uniform DTLB page; value {uni, w, r}'], size=12)
    s.s.append('  <line x1="30" y1="565" x2="1530" y2="565" stroke="#999999" stroke-dasharray="6,4"/>')
    s.text(40, 600, 'Flush', 16, True, 'start')
    s.box(30, 625, 300, 80, ['csr_regfile: pmp_written_q =', '(pmpcfg_next != pmpcfg_q) |', '(pmpaddr_next != pmpaddr_q)'], size=12)
    s.box(380, 625, 300, 80, ['high in the clock in which', 'the new PMP values are visible'], size=12)
    s.box(730, 615, 380, 100, ['clears: every DTLB entry (flush_all_i), the page', 'cache, the exact entry, stages 0 and 1, x regs;', 'blocks the stage-2 and exact writes; forces', 'ready = 0 in clock 1 of that clock (retry)'], size=12)
    s.box(1160, 625, 350, 80, ['SFENCE.VMA (flush_tlb_i) does the same', '(virtual keys of sub-page and exact entries)'], size=12)
    s.arrow(330, 665, 378, 665)
    s.arrow(680, 665, 728, 665)
    s.note(40, 760, ['Check point: the decision of an access is taken in clock 1 (today: clock 2). An access whose clock 1 precedes the clock in which new PMP values',
                     'become visible uses the previous values, as an access translated before the CSR write commits does today; SFENCE.VMA after a PMP change',
                     '(required by the privileged specification when results are cached) orders every later access.'], 14)
    s.save('g11d_fill.svg')


def g11d_timing():
    s = Svg(1560, 760, 'G11d: clock-by-clock behaviour of a load',
            'One column per clock; H = lsu_dtlb_hit_o, V = valid in clock 2, the decision source is written in each case')
    cols = ['1', '2', '3', '4', '5', '6', '7', '8']
    x0, cw = 330, 140
    rows = [('Before (any load, DTLB hit)', ['lookup H=1', 'PMP check, V=1', 'tag (SEND_TAG)', '', '', '', '', '']),
            ('G11d, cached decision', ['lookup H=1 (cache)', 'allow_q, V=1', 'tag (SEND_TAG)', '', '', '', '', '']),
            ('G11d, page-cache miss', ['lookup H=0', 'V=0, request', 'stage 1', 'stage 2 write', 'retry H=1', 'V=1, (WAIT_GNT)', 'grant -> tag', '']),
            ('G11d, new word, page not uniform', ['lookup H=0', 'V=0, x regs', 'pmp -> entry', 'retry H=1', 'V=1', 'grant -> tag', '', '']),
            ('Before, DTLB refill (shared TLB hit)', ['lookup miss', 'shared TLB', 'update U', 'retry H=1', 'V=1', '', '', '']),
            ('G11d, DTLB refill', ['lookup miss', 'shared TLB', 'update U -> stage 0', 'stage 1', 'stage 2 write', 'retry H=1', 'V=1', ''])]
    for i, c in enumerate(cols):
        s.box(x0 + i * cw, 100, cw, 34, [f'clock {c}'], size=13, fill='#f0f0f0')
    for r, (name, cells) in enumerate(rows):
        y = 150 + r * 78
        s.box(30, y, 290, 64, [name], size=13, fill='#f7f7f7')
        for i, t in enumerate(cells):
            if t:
                fill = '#dff0d8' if ('V=1' in t or 'tag' in t) else ('#f4d6d6' if 'H=0' in t or 'miss' in t else '#ffffff')
                s.box(x0 + i * cw, y, cw, 64, [t], size=11, fill=fill)
    s.note(40, 640, ['Page-cache miss and exact check: the load unit sees a DTLB miss (ABORT_TRANSACTION, WAIT_TRANSLATION); the extra cost is about +5 clocks',
                     '(page) and +4 clocks (word) against a hit; a later access to the same page or word hits. DTLB refill: +2 clocks (stages 0 and 1).',
                     'Translated access to a page that one PMP region covers (or none): 0 clocks, every time.'], 14)
    s.save('g11d_timing.svg')


def g11f_path():
    s = Svg(1560, 860, 'G11f (PARA_TIMING_G11F = 1): X decision of instruction fetches taken from cached summaries',
            'Before: PMP check (8 entries, X) and execute-region compare on the fetch address in the I-cache READ clock. After: cached {uni, x} looked up with vaddr_q')
    s.text(40, 112, 'Before: READ clock = vaddr_q -> ITLB -> paddr -> PMP (X) and execute regions (14..16 cells) -> fetch exception -> I-cache valid -> npc', 16, True, 'start')
    s.reg(30, 150, 150, 50, 'I-cache vaddr_q', None)
    s.box(220, 140, 160, 70, ['ITLB lookup', 'hit, ppn'], size=13)
    s.box(420, 140, 140, 70, ['fetch_paddr'], size=13)
    s.box(600, 130, 200, 90, ['pmp (8 entries, X)', 'execute regions', '(3 constant ranges)'], size=12, fill='#f4d6d6')
    s.box(840, 140, 170, 70, ['fetch_exception', 'INSTR_ACCESS_FAULT'], size=12)
    s.box(1050, 140, 190, 70, ['I-cache hit / valid', 'frontend npc_q'], size=12)
    s.arrow(180, 175, 218, 175)
    s.arrow(380, 175, 418, 175)
    s.arrow(560, 175, 598, 175)
    s.arrow(800, 175, 838, 175)
    s.arrow(1010, 175, 1048, 175)
    s.text(700, 245, 'critical: 31 endpoints from i_itlb_tags_q (-0.479 ns), 25 from icache vaddr_q (-0.476 ns) at 1.282 ns', 13, color='#8a0000')
    s.s.append('  <line x1="30" y1="275" x2="1530" y2="275" stroke="#999999" stroke-dasharray="6,4"/>')
    s.text(40, 310, 'After: the caches are looked up with vaddr_q in parallel with the ITLB; one AND after the ITLB hit; no PMP logic in the clock', 16, True, 'start')
    s.reg(30, 400, 150, 50, 'I-cache vaddr_q', None)
    s.box(220, 330, 210, 54, ['ITLB lookup + {uni, x}', '(2 bits per entry)'], size=12)
    s.box(220, 392, 210, 54, ['fetch page cache', 'identity + sub-page'], size=12)
    s.box(220, 454, 210, 54, ['line entry (64 B)'], size=12)
    s.box(220, 516, 210, 54, ['exact entry (8 B granule)'], size=12)
    for y in (357, 419, 481, 543):
        s.arrow(180, 425, 218, y)
    s.box(480, 390, 230, 120, ['ready = itlb uni | page uni', '| line uni | granule hit;', 'x = x of the source', 'that hit'], size=12)
    for y in (357, 419, 481, 543):
        s.arrow(430, y, 478, 450)
    s.box(760, 360, 220, 60, ['fetch_valid =', '(ITLB hit or off) & ready'], size=12)
    s.box(760, 450, 220, 60, ['fault = !x', '(pmp_data_if)'], size=12, fill='#dff0d8')
    s.arrow(710, 430, 758, 390)
    s.arrow(710, 470, 758, 480)
    s.box(1030, 400, 210, 70, ['I-cache hit / valid', 'frontend npc_q'], size=12)
    s.arrow(980, 390, 1028, 425)
    s.arrow(980, 480, 1028, 445)
    s.box(480, 600, 300, 80, ['not ready: fetch_valid = 0; the I-cache', 'stays in READ and repeats the request', '(as on an ITLB miss)'], size=12, dash=True)
    s.box(830, 600, 330, 80, ['fills from registers: shared summary unit', '(page, line) or exact fetch check;', 'see Figure 8.4-R'], size=12, dash=True)
    s.arrow(595, 512, 595, 598, dash=True)
    s.arrow(780, 640, 828, 640, dash=True)
    s.note(40, 730, ['x = PMP X of the first applicable entry AND the range lies inside one execute region (PMA); uni = the decision is the same',
                     'for every address of the range. The full checks of pmp_data_if remain only for the simulation-only G11F-EQ comparison.',
                     'Page-table-walk error clock (ITLB miss): fetch_valid and the exception come from the walk, as today; no cached decision is used.'], 14)
    s.save('g11f_path.svg')


def g11f_levels():
    s = Svg(1560, 760, 'G11f: fetch lookup levels and the shared summary unit',
            'The G11d summary unit gets two fetch targets (page, line), a 64-byte range size and the X and execute-region bits')
    s.text(40, 112, 'Lookup levels of a fetch (first that is uniform decides)', 16, True, 'start')
    rows = [('ITLB entry (translated)', 'whole 4 KiB or 4 MiB page', 'refill +2 clocks'),
            ('fetch page cache', 'identity: page, class; sub-page: VA page, ASID', 'miss about +4 clocks'),
            ('line entry', '64 B line of a non-uniform 4 KiB page', 'new line about +4 clocks'),
            ('exact entry', '8 B granule of a non-uniform line', 'new granule about +3 clocks')]
    for i, (a, b, c) in enumerate(rows):
        y = 135 + i * 62
        s.box(40, y, 260, 50, [a], size=13, fill='#f7f7f7')
        s.box(310, y, 420, 50, [b], size=12)
        s.box(740, y, 220, 50, [c], size=12)
    s.s.append('  <line x1="30" y1="400" x2="1530" y2="400" stroke="#999999" stroke-dasharray="6,4"/>')
    s.text(40, 435, 'Summary unit (shared with G11d): sources, range and outputs', 16, True, 'start')
    s.box(30, 460, 250, 160, ['stage 0 sources (priority):', '1 DTLB update', '2 ITLB update (G11f)', '3 data page miss', '4 fetch page or line miss (G11f)'], size=12)
    s.reg(320, 515, 150, 50, 'stage 0', 'request')
    s.box(510, 460, 320, 160, ['range: 4 MiB, 4 KiB or 64 B', 'PMP entries: disjoint / contains', 'execute regions:', '  inside one region (rin)', '  overlaps a region (rovl)'], size=12)
    s.reg(870, 515, 150, 50, 'stage 1', None)
    s.box(1060, 460, 460, 160, ['priority -> {uni, x, w, r}', 'data: {uni, w, r} -> DTLB, data page cache', 'fetch: uni_f = uni & (rin | !rovl)', '       x_f = x & rin', '-> ITLB, fetch page cache, line entry'], size=12)
    s.arrow(280, 540, 318, 540)
    s.arrow(470, 540, 508, 540)
    s.arrow(830, 540, 868, 540)
    s.arrow(1020, 540, 1058, 540)
    s.note(40, 670, ['Flush: pmp_written and SFENCE.VMA clear the ITLB (flush_all_i), the fetch page cache, the line and exact entries and every fill,',
                     'and force ready = 0 in that clock. While an ITLB update is held, the shared TLB does not see a new ITLB request.'], 14)
    s.save('g11f_levels.svg')


def g11f_timing():
    s = Svg(1560, 640, 'G11f: clock-by-clock behaviour of a fetch',
            'One column per clock; READ = I-cache state that sends fetch_req; V = fetch_valid')
    x0, cw = 330, 140
    for i in range(8):
        s.box(x0 + i * cw, 100, cw, 34, [f'clock {i + 1}'], size=13, fill='#f0f0f0')
    rows = [('Before, ITLB hit', ['request (IDLE)', 'READ: PMP, V=1', 'data to frontend', '', '', '', '', '']),
            ('G11f, cached decision', ['request (IDLE)', 'READ: cache, V=1', 'data to frontend', '', '', '', '', '']),
            ('G11f, page or line miss', ['request (IDLE)', 'READ: V=0', 'READ, fill req', 'stage 0', 'stage 1', 'stage 2 write', 'READ: V=1', 'data']),
            ('G11f, granule miss', ['request (IDLE)', 'READ: V=0', 'READ, x regs', 'pmp -> entry', 'READ: V=1', 'data', '', '']),
            ('G11f, ITLB refill', ['READ: miss', 'shared TLB', 'update -> stage 0', 'stage 1', 'stage 2 write', 'READ: V=1', 'data', ''])]
    for r, (name, cells) in enumerate(rows):
        y = 150 + r * 78
        s.box(30, y, 290, 64, [name], size=13, fill='#f7f7f7')
        for i, t in enumerate(cells):
            if t:
                fill = '#dff0d8' if ('V=1' in t or t.startswith('data')) else ('#f4d6d6' if 'V=0' in t or 'miss' in t else '#ffffff')
                s.box(x0 + i * cw, y, cw, 64, [t], size=11, fill=fill)
    s.note(40, 560, ['Costs against a hit: page or line miss about +4 clocks, granule miss about +3, ITLB refill +2; a later fetch of the same page,',
                     'line or granule hits. Translated code in pages that one PMP region covers: 0 clocks, every time.'], 14)
    s.save('g11f_timing.svg')


def g14a():
    s = Svg(1560, 820, 'G14a (PARA_TIMING_G14A = 1): directory array read with the lookup set only',
            'A bank runs one operation per cycle (lookup, update or cancel), so a read never needs the write decision')
    s.text(40, 112, 'Before: update request -> eligibility and per-bank arbitration -> write decision -> RAM address mux -> set mux -> read register (39 cells after G3)', 16, True, 'start')
    s.reg(30, 150, 160, 50, 'update request', 'G3 reg')
    s.box(230, 135, 220, 80, ['eligibility, set busy,', 'owner match, arbitration', '(p_com_dir_ready)'], size=12, fill='#f4d6d6')
    s.box(490, 145, 150, 60, ['w_update_hs', 'w_write_way'], size=12, fill='#f4d6d6')
    ox, oy, ys = mux(s, 690, 130, 90, 2, 'addr')
    s.text(670, ys[0] - 6, 'w_update_set', 11, anchor='end')
    s.text(670, ys[1] + 14, 'w_lookup_set', 11, anchor='end')
    s.box(780, 135, 200, 80, ['set multiplexer', 'of the flip-flop array', '(128 sets x 8 ways)'], size=12)
    s.reg(1020, 150, 170, 50, 'reg_read_entry', None)
    s.box(1230, 140, 260, 70, ['enable: !w_write_way', '& w_lookup_hs (arbitration)'], size=12, fill='#f4d6d6')
    s.arrow(190, 175, 228, 175)
    s.arrow(450, 175, 488, 175)
    s.poly([(640, 175), (707, 175), (707, 212)])
    s.arrow(ox, oy, 778, 175)
    s.arrow(980, 175, 1018, 175)
    s.poly([(1230, 175), (1210, 175), (1210, 140), (1105, 140), (1105, 148)])
    s.s.append('  <line x1="30" y1="290" x2="1530" y2="290" stroke="#999999" stroke-dasharray="6,4"/>')
    s.text(40, 330, 'After: read address = lookup set (registered by the lookup stage); write address = update set; read stage loads when its slot is free', 16, True, 'start')
    s.reg(30, 370, 160, 50, 'lookup stage', 'S3 reg')
    s.box(230, 355, 200, 80, ['set multiplexer', 'of the flip-flop array'], size=12)
    s.reg(470, 370, 170, 50, 'reg_read_entry', 'G14a')
    s.box(680, 360, 300, 70, ['enable: w_read_slot_ready', '= !reg_read_valid | response slot free'], size=12, fill='#dff0d8')
    s.arrow(190, 395, 228, 395)
    s.arrow(430, 395, 468, 395)
    s.poly([(680, 395), (660, 395), (660, 360), (555, 360), (555, 368)])
    s.reg(30, 500, 160, 50, 'update request', 'G3 reg')
    s.box(230, 485, 220, 80, ['eligibility and', 'arbitration (unchanged)'], size=12)
    s.box(490, 495, 220, 60, ['write: reg_entry[w_update_set]', 'when w_write_way'], size=12)
    s.arrow(190, 525, 228, 525)
    s.arrow(450, 525, 488, 525)
    s.note(40, 640, ['Cycle-exact: with w_lookup_hs = 1 the registers load today\'s values (w_read_slot_ready is part of w_lookup_hs and the address equals',
                     'w_lookup_set); with w_read_slot_ready = 1 and no handshake they load a value that is never used (reg_read_valid becomes 0 in the same clock);',
                     'with w_read_slot_ready = 0 nothing loads. The read-stage payload (set, tag, response tag, PLRU, valid ways) follows the same rule.',
                     'Synchronous-read configuration only (PARA_TIMING_PROFILE = 2). Simulation-only check: G14A-EQ.'], 14)
    s.save('g14a_dir_read.svg')


def g17():
    s = Svg(1560, 840, 'G17 (PARA_TIMING_G17 = 1): scoreboard write-back result registered, exact view for every reader',
            'result_view[i] = (wbq hit for entry i) ? wbq data : mem_q[i].result equals today\'s mem_q[i].result in every clock')
    s.text(40, 112, 'Before: execution unit -> FLU multiplexer -> wbdata -> entry select by trans_id and the enable of mem_q[trans_id].result (up to 41 cells)', 16, True, 'start')
    s.box(30, 140, 220, 70, ['ALU / units', '(alu_valid_q, fu_data_q)'], size=12)
    s.box(290, 140, 160, 70, ['FLU result mux', 'wbdata'], size=12)
    s.box(490, 130, 230, 90, ['entry select by trans_id', '8 x write enable /', 'clock gate of result'], size=12, fill='#f4d6d6')
    s.reg(760, 150, 200, 50, 'mem_q[i].result', None)
    s.box(1000, 130, 250, 90, ['readers: forwarding base', '(fwd_o.sbe), commit', '(regfile, CSR, tval)'], size=12)
    s.arrow(250, 175, 288, 175)
    s.arrow(450, 175, 488, 175)
    s.arrow(720, 175, 758, 175)
    s.arrow(960, 175, 998, 175)
    s.s.append('  <line x1="30" y1="270" x2="1530" y2="270" stroke="#999999" stroke-dasharray="6,4"/>')
    s.text(40, 310, 'After: wbdata ends at one register per write-back port; the entry is written one clock later; readers use the view', 16, True, 'start')
    s.box(30, 340, 220, 70, ['ALU / units'], size=12)
    s.box(290, 340, 160, 70, ['FLU result mux', 'wbdata'], size=12)
    s.reg(490, 350, 200, 50, 'wbq {valid, tid, data}', 'G17')
    s.box(730, 340, 220, 70, ['entry select by wbq.tid', '(from registers)'], size=12, fill='#dff0d8')
    s.reg(990, 350, 200, 50, 'mem_q[i].result', None)
    s.arrow(250, 375, 288, 375)
    s.arrow(450, 375, 488, 375)
    s.arrow(690, 375, 728, 375)
    s.arrow(950, 375, 988, 375)
    ox, oy, ys = mux(s, 1250, 440, 90, 2, 'view')
    s.poly([(590, 400), (590, ys[0]), (1248, ys[0])])
    s.poly([(1090, 400), (1090, ys[1]), (1248, ys[1])])
    s.box(1330, 445, 200, 80, ['readers:', 'forwarding base,', 'commit'], size=12)
    s.arrow(ox, oy, 1328, 485)
    s.box(900, 560, 330, 60, ['hit[i] = OR_p (wbq.valid[p] & wbq.tid[p] == i)', '(3-bit compares of registers)'], size=12)
    s.arrow(1265, 560, 1265, 532)
    s.note(40, 680, ['Invariant: today the result of a write-back in clock t appears in mem_q at clock t+1; with G17 it is in wbq at t+1 (view) and in mem_q from t+2.',
                     'An issue to the same entry in the clock in which wbq writes it wins (as today); a write-back to an entry that is not issued is ignored (as today).',
                     'The forwarding of the current write-back data (G12) is unchanged. Cost: (32 + 3 + 1) flip-flops per write-back port. Check: G17-EQ.'], 14)
    s.save('g17_sb_result.svg')


def bug001b():
    s = Svg(1560, 700, 'BUG-001b: HPDcache fixed arbiter kept the grant of a withdrawn request',
            'hpdcache_fxarb: gnt_o = wait_q ? gnt_q : gnt (before); gnt_o = wait_q ? (gnt_q and req_i) : gnt (after, DEC-049)')
    x0, cw = 260, 150
    cyc = ['10,590', '10,600', '10,610', '10,620', '10,630', '10,640', '10,650', '10,660']
    for i, c in enumerate(cyc):
        s.text(x0 + i * cw + cw / 2, 110, c + ' ns', 12)
        s.s.append(f'  <line x1="{x0 + i * cw}" y1="120" x2="{x0 + i * cw}" y2="600" stroke="#dddddd"/>')

    def wave(y, name, vals, color='#202020'):
        s.text(250, y + 18, name, 13, anchor='end')
        pts = []
        for i, v in enumerate(vals):
            yy = y + (4 if v else 30)
            pts += [(x0 + i * cw, yy), (x0 + (i + 1) * cw, yy)]
        p = ' '.join(f'{a},{b}' for a, b in pts)
        s.s.append(f'  <polyline points="{p}" fill="none" stroke="{color}" stroke-width="2"/>')

    s.text(40, 150, 'Before', 16, True, 'start')
    wave(160, 'load unit req (valid)', [1, 1, 0, 0, 0, 0, 0, 0])
    wave(205, 'cache ready_i', [0, 0, 0, 0, 0, 0, 1, 0])
    wave(250, 'fxarb wait_q / gnt_q', [0, 1, 1, 1, 1, 1, 1, 0])
    wave(295, 'gnt_o (requester 1)', [0, 1, 1, 1, 1, 1, 1, 0], '#b03030')
    s.box(x0 + 6 * cw - 40, 330, 230, 50, ['accepted with no request:', 'LOAD size 3, be 0'], size=12, fill='#f4d6d6')
    s.text(x0 + 1 * cw + 75, 345, 'flush: request withdrawn', 12, color='#b03030')
    s.s.append('  <line x1="30" y1="400" x2="1530" y2="400" stroke="#999999" stroke-dasharray="6,4"/>')
    s.text(40, 430, 'After', 16, True, 'start')
    wave(440, 'load unit req (valid)', [1, 1, 0, 0, 0, 0, 0, 0])
    wave(485, 'cache ready_i', [0, 0, 0, 0, 0, 0, 1, 0])
    wave(530, 'gnt_o = gnt_q & req_i', [0, 1, 0, 0, 0, 0, 0, 0], '#2a7a2a')
    s.note(40, 630, ['The arbiter latched the grant while ready_i was low and held it until ready_i, without checking that the request was still there.',
                     'A load withdrawn by a flush before acceptance was later accepted as a phantom request (assertion prop_core_req_size_max in hpdcache_ctrl).',
                     'Qualifying the held grant with req_i drops it on a withdrawal; while a requester keeps its request (the protocol rule) nothing changes.'], 13)
    s.save('bug001b_fxarb.svg')


def bug002():
    s = Svg(1560, 720, 'BUG-002: HPDcache flush allocation and refill grant in the same clock (DEC-048)',
            'Before: both use the single-port data array in the next clock. After: refill_req_ready_mh = refill_req_ready and not (flush_alloc and flush_alloc_ready)')
    x0, cw = 300, 170
    cyc = ['12,390', '12,400', '12,410', '12,420', '12,430', '12,440']
    for i, c in enumerate(cyc):
        s.text(x0 + i * cw + cw / 2, 110, c + ' ns', 12)
        s.s.append(f'  <line x1="{x0 + i * cw}" y1="120" x2="{x0 + i * cw}" y2="620" stroke="#dddddd"/>')

    def wave(y, name, vals, color='#202020'):
        s.text(290, y + 18, name, 13, anchor='end')
        pts = []
        for i, v in enumerate(vals):
            yy = y + (4 if v else 30)
            pts += [(x0 + i * cw, yy), (x0 + (i + 1) * cw, yy)]
        s.s.append('  <polyline points="' + ' '.join(f'{a},{b}' for a, b in pts) +
                   f'" fill="none" stroke="{color}" stroke-width="2"/>')

    s.text(40, 150, 'Before', 16, True, 'start')
    wave(160, 'flush_alloc (probe flush)', [0, 1, 0, 0, 0, 0])
    wave(200, 'flush data read', [0, 1, 1, 0, 0, 0])
    wave(240, 'refill grant (stage logic)', [0, 1, 0, 0, 0, 0])
    wave(280, 'refill data write', [0, 0, 1, 1, 0, 0], '#b03030')
    s.box(x0 + 2 * cw + 5, 318, 160, 46, ['two users of the', 'data array: assert'], size=11, fill='#f4d6d6')
    s.s.append('  <line x1="30" y1="385" x2="1530" y2="385" stroke="#999999" stroke-dasharray="6,4"/>')
    s.text(40, 415, 'After', 16, True, 'start')
    wave(425, 'flush_alloc (probe flush)', [0, 1, 0, 0, 0, 0])
    wave(465, 'flush data read', [0, 1, 1, 0, 0, 0])
    wave(505, 'refill_req_ready_mh', [0, 0, 0, 1, 0, 0], '#2a7a2a')
    wave(545, 'refill data write', [0, 0, 0, 0, 1, 1], '#2a7a2a')
    s.note(40, 640, ['The flush engine reads the first word in its allocation clock, before flush_busy rises; the refill grant did not see that clock.',
                     'Masking the miss handler\'s grant with a same-clock flush allocation closes the window for every flush origin (probe, victim, CMO);',
                     'from the next clock flush_busy holds refills off; a refill waits at most the two-clock flush read and only on a coincidence.'], 13)
    s.save('bug002_hpd_flush_refill.svg')


def g18():
    s = Svg(1560, 860, 'G18 (PARA_TIMING_G18 = 1): LSU address and DTLB lookup without the address adder in front',
            'Sum-addressed compare: a + b + c == k exactly when (a xor b xor k) == {g[n-2:0], c}, g = (a and b) or ((a or b) and not k)')
    s.text(40, 112, 'Before: fu_data_q -> silencing -> adder imm + operand_a (about 7 cells) -> bypass mux -> tag compare -> hit -> FSM -> enable (34 cells)', 16, True, 'start')
    s.reg(30, 150, 140, 50, 'fu_data_q', None)
    s.box(200, 140, 140, 70, ['LSU silencing', 'lsu_valid ? data : 0'], size=12, fill='#f4d6d6')
    s.box(370, 140, 150, 70, ['adder', 'imm + operand_a'], size=13, fill='#f4d6d6')
    s.box(550, 140, 140, 70, ['bypass FIFO', 'fall-through mux'], size=12)
    s.box(720, 140, 200, 70, ['DTLB: vaddr[31:22], [21:12]', '== tag (16 entries)'], size=12)
    s.box(950, 140, 150, 70, ['hit OR', 'lsu_dtlb_hit_o'], size=12)
    s.box(1130, 140, 170, 70, ['load/store FSM', '-> FIFO enable'], size=12)
    for x1, x2 in ((170, 198), (340, 368), (520, 548), (690, 718), (920, 948), (1100, 1128)):
        s.arrow(x1, 175, x2, 175)
    s.s.append('  <line x1="30" y1="270" x2="1530" y2="270" stroke="#999999" stroke-dasharray="6,4"/>')
    s.text(40, 305, 'After: the DTLB compares the tag with the two addends; the carries into bits 12 and 22 are computed in parallel', 16, True, 'start')
    s.reg(30, 345, 140, 50, 'fu_data_q', None)
    s.box(200, 330, 170, 80, ['A = empty ? operand_a', '      : lsu_ctrl.vaddr', 'B = empty ? imm : 0'], size=12, fill='#dff0d8')
    s.box(410, 320, 250, 100, ['per entry and level:', 'g = (A and B) or ((A or B) and not K)', 'match = (A xor B xor K)', '        == {g[8:0], c_in}'], size=12, fill='#dff0d8')
    s.box(410, 440, 250, 60, ['c12 = carry(A[11:0] + B[11:0])', 'c22 = carry(A[21:0] + B[21:0])'], size=11)
    s.box(700, 345, 150, 60, ['hit OR', 'lsu_dtlb_hit_o'], size=12)
    s.box(880, 345, 170, 60, ['load/store FSM', '-> FIFO enable'], size=12)
    s.arrow(170, 370, 198, 370)
    s.arrow(370, 370, 408, 370)
    s.arrow(660, 375, 698, 375)
    s.arrow(850, 375, 878, 375)
    s.arrow(535, 440, 535, 422)
    s.box(200, 530, 300, 70, ['adder imm + operand_a (unchanged)', '-> cache index, misaligned check,', 'lsu_vaddr_q, physical address'], size=12)
    s.note(40, 650, ['G18a: lsu_data = fu_data (no silencing): every LSU consumer is qualified by lsu_valid, as for G12c. About 1 cell.',
                     'G18b: A + B equals lsu_vaddr_i in every case (bypass empty: the adder output; FIFO entry: registered vaddr + 0), and the compare is an',
                     'identity, so every match bit equals today\'s. About 5 to 6 cells leave the path. With G11d the page-cache (20 bits, c12) and',
                     'exact-entry (30 bits, c2) compares use the same form. Checks: G18-EQ (sum on every request; every DTLB match bit on every lookup).'], 14)
    s.save('g18_lsu_dtlb.svg')


def g19():
    s = Svg(1560, 800, 'G19 (PARA_TIMING_G19 = 1): register-file write ports registered, exact read view',
            'view = data of the latest registered write of the read address (integer: not x0), otherwise the register file')
    s.text(40, 112, 'Before: commit decision -> we / waddr / wdata -> 32-way decode -> write enable (clock gate) of every word, in one clock', 16, True, 'start')
    s.box(30, 140, 230, 70, ['commit stage:', 'exception, CSR, store buffer,', 'commit head -> we_gpr, we_fpr'], size=12)
    s.box(300, 140, 200, 70, ['decode waddr', '32 words x 2 ports'], size=12, fill='#f4d6d6')
    s.box(540, 140, 200, 70, ['write enable /', 'clock gate of mem[i]'], size=12, fill='#f4d6d6')
    s.reg(780, 150, 170, 50, 'register file', None)
    s.box(990, 140, 220, 70, ['read ports (2 integer,', '3 floating point) -> operands'], size=12)
    for x1, x2 in ((260, 298), (500, 538), (740, 778), (950, 988)):
        s.arrow(x1, 175, x2, 175)
    s.s.append('  <line x1="30" y1="270" x2="1530" y2="270" stroke="#999999" stroke-dasharray="6,4"/>')
    s.text(40, 305, 'After: the commit decision ends at wq; the register files are written from wq one clock later', 16, True, 'start')
    s.box(30, 330, 230, 70, ['commit stage', '(unchanged)'], size=12)
    s.reg(300, 345, 200, 50, 'wq: we, waddr, wdata', 'G19')
    s.box(540, 330, 200, 70, ['decode, write enable', '(from wq)'], size=12, fill='#dff0d8')
    s.reg(780, 345, 170, 50, 'register file', None)
    s.arrow(260, 370, 298, 370)
    s.arrow(500, 370, 538, 370)
    s.arrow(740, 370, 778, 370)
    ox, oy, ys = mux(s, 1010, 420, 90, 2, 'view')
    s.poly([(865, 395), (865, ys[1]), (1008, ys[1])])
    s.poly([(400, 395), (400, ys[0]), (1008, ys[0])])
    s.box(1100, 430, 200, 70, ['operand multiplexer', '-> fu_data_q'], size=12)
    s.arrow(ox, oy, 1098, 465)
    s.box(760, 540, 360, 60, ['hit = we_q[p] and waddr_q[p] == raddr (integer: raddr not 0);', 'the later commit port wins, as in the register file'], size=11)
    s.arrow(1027, 540, 1027, 512)
    s.note(40, 660, ['Invariant: a commit in clock t is in the register file from clock t+1 today; with G19 it is in wq at t+1 (the view returns it) and in the',
                     'register file from t+2. A commit in t+1 to the same register reloads wq and wins, as today. Cost: 2 x (1 + 1 + 5 + 32) flip-flops per tile.',
                     'ASIC register files only (elaboration error with FpgaEn). Check: G19-EQ (shadow register files compared with every read port every clock).'], 14)
    s.save('g19_regfile.svg')


def _c23_waves(s, x0, cw, ncyc, y0, y1, labels):
    for i, c in enumerate(labels):
        s.text(x0 + i * cw + cw / 2, y0, c, 12)
        s.s.append(f'  <line x1="{x0 + i * cw}" y1="{y0 + 10}" x2="{x0 + i * cw}" y2="{y1}" stroke="#dddddd"/>')

    def wave(y, name, vals, color='#202020'):
        s.text(x0 - 10, y + 18, name, 13, anchor='end')
        pts = []
        for i, v in enumerate(vals):
            yy = y + (4 if v else 30)
            pts += [(x0 + i * cw, yy), (x0 + (i + 1) * cw, yy)]
        s.s.append('  <polyline points="' + ' '.join(f'{a},{b}' for a, b in pts) +
                   f'" fill="none" stroke="{color}" stroke-width="2"/>')
    return wave


def c23_b1():
    s = Svg(1560, 760, 'C.23 B1/F1: stage-0 data read of an AMO or LR during a stage-1 store write (DEC-050)',
            'Before: the stage-1 store NOP covered loads only. After: one predicate st0_req_reads_data drives the read and the NOP')
    x0, cw = 360, 190
    wave = _c23_waves(s, x0, cw, 6, 110, 660, ['t-1', 't', 't+1', 't+2', 't+3', 't+4'])
    s.text(40, 150, 'Before', 16, True, 'start')
    wave(160, 'stage 1: SW to line P, word w', [1, 0, 0, 0, 0, 0])
    wave(200, 'stage 0: AMOADD line C, word w', [1, 0, 0, 0, 0, 0], '#b03030')
    wave(240, 'data array: write column w', [1, 0, 0, 0, 0, 0])
    wave(280, 'data array: AMO read column w', [1, 0, 0, 0, 0, 0], '#b03030')
    wave(320, 'AMO result write (old + 1)', [0, 0, 1, 0, 0, 0], '#b03030')
    s.box(x0 + 2, 360, 370, 46, ['the write address is muxed into column w:', 'the AMO reads wrong data, the update is lost'], size=11, fill='#f4d6d6')
    s.s.append('  <line x1="30" y1="425" x2="1530" y2="425" stroke="#999999" stroke-dasharray="6,4"/>')
    s.text(40, 455, 'After', 16, True, 'start')
    wave(465, 'stage 1: SW to line P, word w', [1, 0, 0, 0, 0, 0])
    wave(505, 'st1_nop (rd_wr_conflict & reads_data)', [1, 0, 0, 0, 0, 0], '#2a7a2a')
    wave(545, 'stage 0: AMO accepted, data read', [0, 1, 0, 0, 0, 0], '#2a7a2a')
    wave(585, 'AMO result write (correct old + 1)', [0, 0, 0, 1, 0, 0], '#2a7a2a')
    s.note(40, 680, ['Measured on the unfixed RTL: SYNC-AMO-ST returns a wrong old value in 199 of 200 private pairs (counter 1, expected 200); SYNC-LR-ST',
                     'loses half of the LR/SC increments (100 of 200). After the fix both pass with 2 and 4 harts. Cost: one bubble only on a column conflict.'], 13)
    s.save('c23_b1_amo_column.svg')


def c23_b2():
    s = Svg(1560, 800, 'C.23 B2/F2: LR/SC forward progress against a writer of the same line (DEC-050)',
            'Before: LR takes S and the hold ends at the LR response. After: LR takes E/M and the line stays held up to PARA_LRSC_HOLD_CYCLES')
    x0, cw = 360, 150
    wave = _c23_waves(s, x0, cw, 7, 110, 700, ['LR rsp', '+1', '+2..9', 'SC', '+1', '+2', 'next'])
    s.text(40, 150, 'Before', 16, True, 'start')
    wave(160, 'hart 0 atomic hold (LR)', [1, 0, 0, 0, 0, 0, 0])
    wave(200, 'hart 1 PREPARE admitted', [0, 1, 0, 0, 0, 0, 0], '#b03030')
    wave(240, 'line lock on hart 0', [0, 0, 1, 1, 1, 0, 0], '#b03030')
    wave(280, 'SC parked in RTAB, COMMIT-I', [0, 0, 0, 1, 1, 0, 0], '#b03030')
    wave(320, 'SC fails, LR misses again', [0, 0, 0, 0, 0, 1, 1], '#b03030')
    s.box(x0 + 5 * cw + 5, 360, 290, 46, ['about 110 cycles per attempt,', 'repeats forever (livelock)'], size=11, fill='#f4d6d6')
    s.s.append('  <line x1="30" y1="425" x2="1530" y2="425" stroke="#999999" stroke-dasharray="6,4"/>')
    s.text(40, 455, 'After', 16, True, 'start')
    wave(465, 'hart 0 LR hold (line E/M)', [1, 1, 1, 1, 0, 0, 0], '#2a7a2a')
    wave(505, 'hart 1 PREPARE waits', [0, 1, 1, 1, 0, 0, 0])
    wave(545, 'SC hits E/M, succeeds locally', [0, 0, 0, 1, 1, 0, 0], '#2a7a2a')
    wave(585, 'hart 1 PREPARE admitted', [0, 0, 0, 0, 0, 1, 0], '#2a7a2a')
    wave(625, 'backoff: next LR arms no hold', [0, 0, 0, 0, 0, 1, 1])
    s.note(40, 720, ['The hold ends on the next atomic of the hart (SC, AMO or LR), a local invalidation, an error or after PARA_LRSC_HOLD_CYCLES (default 64). When a probe',
                     'waited during the hold or the hold expired, the next LR response arms no hold, so a hart spinning on LR cannot keep a line. SYNC-LRSC-W: timeout before, 11 k cycles after.'], 13)
    s.save('c23_b2_lrsc_hold.svg')


def c23_b3():
    s = Svg(1560, 740, 'C.23 B3/F3: LLC tag store, ring pop in the clock of a hit hand-off (DEC-050)',
            'Before: the pop override cleared the hit hand-off and left the tag store busy with no read. After: a busy-time pop only for a full-ring-stalled miss')
    x0, cw = 360, 190
    wave = _c23_waves(s, x0, cw, 6, 110, 640, ['t', 't+1', 't+2', 't+3', 't+4', 't+5'])
    s.text(40, 150, 'Before (pending ring full: 4 misses of 4 sets)', 16, True, 'start')
    wave(160, 'lookup result hit, hand-off', [0, 1, 0, 0, 0, 0])
    wave(200, 'ring head done: pending_pop', [0, 1, 0, 0, 0, 0], '#b03030')
    wave(240, 'busy_q', [1, 1, 1, 1, 1, 1], '#b03030')
    wave(280, 'SRAM read data valid', [1, 1, 0, 0, 0, 0], '#b03030')
    wave(320, 'LLC ready for the next request', [0, 0, 0, 0, 0, 0], '#b03030')
    s.box(x0 + 2 * cw + 5, 355, 420, 46, ['busy forever, AR/AW stall: all harts freeze;', 'the dirty-bit write of that hit is also lost'], size=11, fill='#f4d6d6')
    s.s.append('  <line x1="30" y1="415" x2="1530" y2="415" stroke="#999999" stroke-dasharray="6,4"/>')
    s.text(40, 445, 'After', 16, True, 'start')
    wave(455, 'lookup result hit, hand-off', [0, 1, 0, 0, 0, 0])
    wave(495, 'pending_pop (stalled miss only)', [0, 0, 1, 0, 0, 0], '#2a7a2a')
    wave(535, 'busy_q', [1, 1, 0, 0, 0, 0], '#2a7a2a')
    wave(575, 'LLC ready for the next request', [0, 0, 0, 1, 0, 0], '#2a7a2a')
    s.note(40, 660, ['axi_llc_tag_store.sv: pending_pop = (!busy_q || (Lookup && pending_full && read data valid && !hit)) && head done && write-back OK.',
                     'Needs 4 outstanding misses (EvictFifoDepth = 4), which matches the report: 18 four-hart freezes near cycle 26 k, rare with 2 harts.'], 13)
    s.save('c23_b3_llc_pop.svg')


def c23_b6():
    s = Svg(1560, 760, 'C.23 B6/F8: probe of a line whose way is being refilled (victim placeholder) (DEC-050)',
            'Before: the victim tag stays valid with fetch = 1 and looks Shared, the directory says M, ABORT fails, the CCU context waits forever')
    s.text(40, 112, 'Before', 16, True, 'start')
    s.box(40, 135, 300, 70, ['hart 0 misses line N; the victim way', 'holds line V (M): flush, fetch = 1'], size=12)
    s.box(380, 135, 300, 70, ['CCU: directory set full; evicts V', '(holder hart 0, state M): PREPARE-I'], size=12)
    s.box(720, 135, 300, 70, ['probe lookup hits the placeholder:', 'valid, clean, not exclusive -> S'], size=12, fill='#f4d6d6')
    s.box(1060, 135, 300, 70, ['S != M: ABORT; ABORT ack S != M is', 'a protocol error: ABORT_WAIT forever'], size=12, fill='#f4d6d6')
    for x1, x2 in ((340, 378), (680, 718), (1020, 1058)):
        s.arrow(x1, 170, x2, 170)
    s.note(40, 240, ['Seen on SYNC-LLC: both harts stop at cycle 86.9 k (2 harts) when the 32 KiB data cache starts replacing dirty lines; the request of hart 0 waits',
                     'in MISS_REQ_OWN_WAIT for a grant that never comes (fabric ctx 2 EVICT_WAIT, victim ctx 3 ABORT_WAIT). Pre-existing; it explains the report matmul timeouts.'], 13)
    s.s.append('  <line x1="30" y1="300" x2="1530" y2="300" stroke="#999999" stroke-dasharray="6,4"/>')
    s.text(40, 335, 'After', 16, True, 'start')
    s.box(40, 360, 300, 70, ['hart 0 misses line N; the victim way', 'holds line V (M): flush, fetch = 1'], size=12)
    s.box(380, 360, 300, 70, ['CCU: PREPARE-I for V', '(admission query of the tile)'], size=12)
    s.box(720, 360, 300, 70, ['line busy while the flush unit holds', 'the write-back of V (probe check port)'], size=12, fill='#dff0d8')
    s.box(1060, 360, 300, 70, ['lookup ignores a fetch way unless an', 'upgrade of that line waits: I, accepted'], size=12, fill='#dff0d8')
    for x1, x2 in ((340, 378), (680, 718), (1020, 1058)):
        s.arrow(x1, 395, x2, 395)
    s.note(40, 470, ['I is always accepted by the fabric (DEC-013), and the data of V is already in memory when the probe proceeds, so no hart can read a stale copy.',
                     'The Shared-hit upgrade way (F4) stays visible to probes, so its S copy is still invalidated by a COMMIT-I. SYNC-LLC passes with 2 and 4 harts after the fix.'], 13)
    s.save('c23_b6_victim_probe.svg')


def c23_f7():
    s = Svg(1560, 700, 'C.23 F7: atomic probe hold only while the atomic can execute (DEC-050)',
            'Before: an atomic with E/M permission held probes while parked behind its own misses. After: the hold needs an empty MSHR and a no-pending pass')
    s.text(40, 112, 'Before', 16, True, 'start')
    s.box(40, 135, 330, 70, ['hart 0: AMO on line B hits M, but other', 'misses of hart 0 are pending: RTAB'], size=12)
    s.box(410, 135, 330, 70, ['atomic hold: probes of B refused', '(atomic_pending & permission)'], size=12, fill='#f4d6d6')
    s.box(780, 135, 330, 70, ['hart 1 context for B holds its directory', 'set and waits for the PREPARE to hart 0'], size=12)
    s.box(1150, 135, 330, 70, ['hart 0 misses need that directory set:', 'nobody moves (deadlock)'], size=12, fill='#f4d6d6')
    for x1, x2 in ((370, 408), (740, 778), (1110, 1148)):
        s.arrow(x1, 170, x2, 170)
    s.s.append('  <line x1="30" y1="260" x2="1530" y2="260" stroke="#999999" stroke-dasharray="6,4"/>')
    s.text(40, 295, 'After', 16, True, 'start')
    s.box(40, 320, 330, 70, ['permission re-evaluated on every pass', 'of the atomic (replay included)'], size=12, fill='#dff0d8')
    s.box(410, 320, 330, 70, ['hold term = pending & permission', '& mshr_empty & same line'], size=12, fill='#dff0d8')
    s.box(780, 320, 330, 70, ['while other misses wait, the probe', 'gets through; those misses complete'], size=12)
    s.box(1150, 320, 330, 70, ['the atomic replays with no pending', 'transaction and then holds its line'], size=12)
    for x1, x2 in ((370, 408), (740, 778), (1110, 1148)):
        s.arrow(x1, 355, x2, 355)
    s.note(40, 440, ['Seen on SYNC-UPG with 4 harts (barrier AMOADD of hart 0 parked behind 12 same-set misses): timeout before, PASS after. While the refill of the',
                     "atomic's own line runs, the miss handler still refuses probes of that line, so the DEC-038 protection against ownership stealing is kept."], 13)
    s.save('c23_f7_atomic_hold.svg')


def g24():
    s = Svg(1560, 900, 'G24: PMP check of the page-table walker, registered one clock before use, with replay',
            'Before: full PMP (NAPOT computed in the walker) in the clock of the PTE response. After: cached NAPOT, result registered while the request is in flight')
    s.text(40, 112, 'Before', 16, True, 'start')
    s.box(40, 135, 220, 60, ['pmpaddr_q, pmpcfg_q', '(CSR file)'], size=12)
    s.box(300, 135, 330, 60, ['i_pmp_ptw: lzc + shift (NAPOT mask),', 'TOR / NAPOT compare, priority: 27 cells'], size=12, fill='#f4d6d6')
    s.box(670, 135, 300, 60, ['PTE_LOOKUP: allow_access', 'decides the TLB update'], size=12)
    s.box(1010, 135, 300, 60, ['shared TLB update ->', 'DTLB / ITLB entry: 7 cells'], size=12)
    for x1, x2 in ((260, 298), (630, 668), (970, 1008)):
        s.arrow(x1, 165, x2, 165)
    s.text(1340, 170, '34 cells, one clock', 13, anchor='start')
    s.s.append('  <line x1="30" y1="225" x2="1530" y2="225" stroke="#999999" stroke-dasharray="6,4"/>')
    s.text(40, 258, 'After', 16, True, 'start')
    s.box(40, 280, 220, 60, ['pmpaddr_q, pmpcfg_q,', 'NAPOT cache (S4)'], size=12, fill='#dff0d8')
    s.box(300, 280, 330, 60, ['i_pmp_ptw: compares with the cached', 'mask/base, priority: about 15-18 cells'], size=12, fill='#dff0d8')
    s.box(670, 280, 200, 60, ['allow_q,', 'allow_vld_q'], size=12, fill='#dff0d8')
    s.box(910, 280, 300, 60, ['PTE_LOOKUP: allow_q decides;', 'unsure -> replay (+1 clock)'], size=12)
    s.box(1250, 280, 260, 60, ['shared TLB update ->', 'DTLB / ITLB entry'], size=12)
    for x1, x2 in ((260, 298), (630, 668), (870, 908), (1210, 1248)):
        s.arrow(x1, 310, x2, 310)
    x0, cw = 420, 150
    wave = _c23_waves(s, x0, cw, 7, 385, 840, ['g0', 'g0+1', 'g0+2', 'g0+3', 'g0+4', 'g0+5', 'g0+6'])
    s.text(40, 420, 'Timing (After)', 14, True, 'start')
    wave(400, 'state WAIT_GRANT (ptw_pptr_q set)', [1, 0, 0, 0, 0, 0, 0])
    wave(440, 'state PTE_LOOKUP', [0, 1, 1, 1, 1, 0, 0])
    wave(480, 'allow_vld_q (address stable)', [0, 1, 1, 1, 1, 0, 0], '#2a7a2a')
    wave(520, 'data_rvalid_q (registered response)', [0, 0, 0, 1, 1, 0, 0])
    wave(560, 'pmp_wr_q[0] (PMP CSR write at last edge)', [0, 0, 0, 1, 0, 0, 0], '#b03030')
    wave(600, 'replay (data held, valid again)', [0, 0, 0, 1, 0, 0, 0], '#b03030')
    wave(640, 'PTE evaluated with allow_q', [0, 0, 0, 0, 1, 0, 0], '#2a7a2a')
    s.note(40, 720, ['The PMP result is needed at the earliest two clocks after ptw_pptr_q is set (tag one clock after the grant, registered response).',
                     'allow_q of the consuming clock belongs to the same address and, unless pmp_wr_q[0] (or with G25 pmp_wr_q[1]) is high, to the same PMP',
                     'configuration: every decision equals the full check of that clock (G24-EQ). Otherwise the response is replayed one clock later.',
                     'Cost in cycles: none, except a PTE response within two clocks after a committed pmpcfg/pmpaddr write (at most two clocks).'], 13)
    s.save('g24_ptw_pmp.svg')


def g25():
    s = Svg(1560, 820, 'G25: NAPOT mask/base cache computed from the stored pmpaddr (requires G11d and G11f)',
            'Before (S4): cache input pmpaddr_next, after the commit decision and the CSR write. After: cache input pmpaddr_q; one stale clock covered by the G11d/G11f hold')
    s.text(40, 112, 'Before (S4)', 16, True, 'start')
    s.box(40, 135, 240, 60, ['commit_pointer_q ->', 'commit, CSR op: ~12 cells'], size=12)
    s.box(320, 135, 300, 60, ['CSR decode, lock rules,', 'pmpaddr_d -> pmpaddr_next: ~16'], size=12)
    s.box(660, 135, 300, 60, ['lzc 34 bits, size + 3,', "'1 << size, & : ~12 cells"], size=12, fill='#f4d6d6')
    s.box(1000, 135, 260, 60, ['reg_mask, reg_base', '(669 endpoints, 40 cells)'], size=12)
    for x1, x2 in ((280, 318), (620, 658), (960, 998)):
        s.arrow(x1, 165, x2, 165)
    s.s.append('  <line x1="30" y1="225" x2="1530" y2="225" stroke="#999999" stroke-dasharray="6,4"/>')
    s.text(40, 258, 'After', 16, True, 'start')
    s.box(40, 280, 240, 60, ['commit -> CSR write', '-> pmpaddr_q (unchanged)'], size=12)
    s.box(320, 280, 300, 60, ['pmpaddr_q (register)'], size=12, fill='#dff0d8')
    s.box(660, 280, 300, 60, ['lzc, size + 3, shift, &', 'about 12-14 cells'], size=12, fill='#dff0d8')
    s.box(1000, 280, 260, 60, ['reg_mask, reg_base', '(one clock after pmpaddr_q)'], size=12)
    for x1, x2 in ((280, 318), (620, 658), (960, 998)):
        s.arrow(x1, 310, x2, 310)
    x0, cw = 420, 170
    wave = _c23_waves(s, x0, cw, 5, 385, 700, ['t', 't+1', 't+2', 't+3', 't+4'])
    s.text(40, 420, 'Timing (After)', 14, True, 'start')
    wave(400, 'commit of csrw pmpaddrN', [1, 0, 0, 0, 0])
    wave(440, 'pmpaddr_q new value', [0, 1, 1, 1, 1])
    wave(480, 'pmp_written (G11d flush)', [0, 1, 0, 0, 0], '#b03030')
    wave(520, 'NAPOT cache equals pmpaddr_q', [1, 0, 1, 1, 1], '#2a7a2a')
    wave(560, 'G11d / G11f decisions and fills allowed', [1, 0, 1, 1, 1])
    s.note(40, 640, ['The cache is stale only in the clock with pmp_written; G11d and G11f already take no load, store or fetch decision and complete no',
                     'fill in that clock (flush), and G24 replays a PTE response in it. Checked in simulation by G25-EQ (cache = NAPOT of pmpaddr_q in every other',
                     'clock) and G25-USE (no decision in a stale clock). No cycle is added to the G11d/G11f build.'], 13)
    s.save('g25_napot.svg')


def bug003():
    s = Svg(1560, 760, 'BUG-003 (DEC-110): exception class and priority of data accesses',
            'Before: the data PMP fault overwrote MMU exceptions, the Sv32 walker fault of a store was a load fault, LR used store rules. After: F1 to F4')
    s.text(40, 112, 'Before', 16, True, 'start')
    s.box(40, 135, 300, 70, ['LSU: LR passes the store unit:', 'is_store = 1, misaligned cause 6'], size=12, fill='#f4d6d6')
    s.box(380, 135, 330, 70, ['MMU: page fault 13/15; walker PMP fault', 'of a store = 5 when PtLevels = 2'], size=12, fill='#f4d6d6')
    s.box(750, 135, 360, 70, ['pmp_data_if: !data_allow and not misaligned', '-> access fault 5/7 replaces the exception'], size=12, fill='#f4d6d6')
    s.box(1150, 135, 340, 70, ['G11d: data_allow = cached decision,', '0 without a page: every page fault -> 5/7'], size=12, fill='#f4d6d6')
    for x1, x2 in ((340, 378), (710, 748), (1110, 1148)):
        s.arrow(x1, 170, x2, 170)
    s.s.append('  <line x1="30" y1="250" x2="1530" y2="250" stroke="#999999" stroke-dasharray="6,4"/>')
    s.text(40, 285, 'After', 16, True, 'start')
    s.box(40, 310, 300, 70, ['F3/F4: LR -> is_store = 0 (R, MXR, load', 'PMP); misaligned LR 4, overflow 13'], size=12, fill='#dff0d8')
    s.box(380, 310, 330, 70, ['F2: walker PMP fault of a store/AMO', '= 7 for every PtLevels'], size=12, fill='#dff0d8')
    s.box(750, 310, 360, 70, ['F1: data PMP fault only if the access', 'has no MMU exception (page fault first)'], size=12, fill='#dff0d8')
    s.box(1150, 310, 340, 70, ['G11d decision used only for accesses', 'without an exception: same as no G11d'], size=12, fill='#dff0d8')
    for x1, x2 in ((340, 378), (710, 748), (1110, 1148)):
        s.arrow(x1, 345, x2, 345)
    rows = [('Access (S-mode, Sv32)', 'Required', 'Before: no option / G11d', 'After'),
            ('load/store, invalid PTE', '13 / 15', '13/15 / 5/7', '13 / 15'),
            ('load/store U page, physical page refused by PMP', '13 / 15', '5/7 / 5/7', '13 / 15'),
            ('store, page-table read refused by PMP', '7', '5 / 7', '7'),
            ('LR.W on a read-only page', 'value', '15 / 7', 'value'),
            ('LR.W invalid PTE; AMOADD.W read-only page', '13; 15', '15; 15 / 7; 7', '13; 15')]
    y = 430
    for i, r in enumerate(rows):
        for x, txt in zip((40, 560, 760, 1100), r):
            s.text(x, y, txt, 13, i == 0, 'start')
        y += 30
    s.note(40, 640, ['Measured with PF-PRIO, PF-AMO and PTW-PMP on the RTL before the fix and on the fix (prototype, identical code): all pass after,',
                     'every other test has identical traces. Fetch exceptions were already correct and are not changed.'], 13)
    s.save('bug003_exc_priority.svg')


def g15():
    s = Svg(1560, 860, 'G15: HPDcache stage-1 paths (victim lock match, flush check) before and after',
            'G15a: lock match per way in parallel with the victim selection (cycle-exact). G15b: flush check from registered state, late acknowledge to the RTAB')
    s.text(40, 112, 'G15a before', 16, True, 'start')
    s.box(40, 135, 240, 60, ['directory read (8 ways)', '+ victim LFSR'], size=12)
    s.box(310, 135, 220, 60, ['victim way one-hot', '(random select)'], size=12)
    s.box(560, 135, 200, 60, ['victim tag', 'multiplexer'], size=12, fill='#f4d6d6')
    s.box(790, 135, 260, 60, ['{tag, set} == 16 line locks', '(30-bit compares)'], size=12, fill='#f4d6d6')
    s.box(1080, 135, 200, 60, ['stage-1 decision', 'st1_rtab_alloc'], size=12)
    s.box(1310, 135, 200, 60, ['RTAB deps, probe', 'lock, valid (36 cells)'], size=12)
    for x1, x2 in ((280, 308), (530, 558), (760, 788), (1050, 1078), (1280, 1308)):
        s.arrow(x1, 165, x2, 165)
    s.text(40, 252, 'G15a after', 16, True, 'start')
    s.box(40, 275, 240, 60, ['directory read (8 ways)', '+ victim LFSR'], size=12)
    s.box(310, 230, 220, 50, ['victim way one-hot'], size=12)
    s.box(310, 300, 220, 60, ['way_locked[w]: tag[w], set', 'vs 16 locks (parallel)'], size=12, fill='#dff0d8')
    s.box(560, 265, 200, 60, ['| (victim_way &', 'way_locked)'], size=12, fill='#dff0d8')
    s.box(790, 265, 200, 60, ['stage-1 decision'], size=12)
    s.box(1020, 265, 220, 60, ['RTAB (about 8 to 10', 'cells shorter)'], size=12)
    s.arrow(280, 290, 308, 255); s.arrow(280, 310, 308, 330)
    s.arrow(530, 255, 558, 290); s.arrow(530, 330, 558, 300)
    s.arrow(760, 295, 788, 295); s.arrow(990, 295, 1018, 295)
    s.s.append('  <line x1="30" y1="395" x2="1530" y2="395" stroke="#999999" stroke-dasharray="6,4"/>')
    x0, cw = 420, 160
    wave = _c23_waves(s, x0, cw, 6, 415, 760, ['t-1', 't', 't+1', 't+2', 't+3', 't+4'])
    s.text(40, 440, 'G15b timing', 14, True, 'start')
    wave(430, 'memory B response (write-back of line L)', [0, 1, 0, 0, 0, 0])
    wave(470, 'flush entry L valid_q', [1, 1, 0, 0, 0, 0])
    wave(510, 'request to L in stage 1', [0, 1, 0, 0, 0, 0], '#b03030')
    wave(550, 'flush_check_hit (registered state)', [1, 1, 0, 0, 0, 0], '#b03030')
    wave(590, 'RTAB entry, flush dependency', [0, 0, 1, 0, 0, 0])
    wave(630, 'late acknowledge (registered)', [0, 0, 1, 0, 0, 0], '#2a7a2a')
    wave(670, 'entry replays', [0, 0, 0, 1, 0, 0], '#2a7a2a')
    s.note(40, 790, ['Before G15b the same-clock acknowledge (~flush_dir_ack_bv) let the request in clock t proceed, so the memory response path',
                     '(LLC, AXI route, memory mux) ran into the stage-1 decision (43 cells). The registered acknowledge releases the entry one clock later.'], 13)
    s.save('g15_hpdcache.svg')


def g16():
    s = Svg(1560, 620, 'G16: FP32 divide/square root, C910 radix-16 (before) and E906 radix-4 (after)',
            'One SRT step per clock: the radix-4 step is about half as deep; single precision takes 15 instead of 7 steps')
    s.text(40, 112, 'Before: C910 vfdsu (THMULTI)', 16, True, 'start')
    s.box(40, 135, 240, 60, ['bound_sel_reg,', 'srt_remainder_reg'], size=12)
    s.box(310, 135, 260, 60, ['radix-16 bound table', '(two radix-4 digits)'], size=12, fill='#f4d6d6')
    s.box(600, 135, 260, 60, ['quotient digit select,', 'remainder update'], size=12, fill='#f4d6d6')
    s.box(890, 135, 300, 60, ['on-the-fly quotient', 'total_qt_rt(_minus): 27-32 cells'], size=12)
    for x1, x2 in ((280, 308), (570, 598), (860, 888)):
        s.arrow(x1, 165, x2, 165)
    s.text(1220, 170, '7 steps (single)', 13, anchor='start')
    s.s.append('  <line x1="30" y1="230" x2="1530" y2="230" stroke="#999999" stroke-dasharray="6,4"/>')
    s.text(40, 262, 'After: E906 FDSU (TH32), PARA_TIMING_G16 = 1', 16, True, 'start')
    s.box(40, 285, 240, 60, ['srt remainder,', 'digit bounds'], size=12)
    s.box(310, 285, 260, 60, ['radix-4 digit select', '(digit_bound_1/2)'], size=12, fill='#dff0d8')
    s.box(600, 285, 260, 60, ['remainder update', '(one radix-4 step)'], size=12, fill='#dff0d8')
    s.box(890, 285, 300, 60, ['total_qt_rt_30', '(about half the depth) [estimate]'], size=12)
    for x1, x2 in ((280, 308), (570, 598), (860, 888)):
        s.arrow(x1, 315, x2, 315)
    s.text(1220, 320, '15 steps (single)', 13, anchor='start')
    s.note(40, 400, ['FDIV.S and FSQRT.S take about 4 more clocks with general operands (measured; CPI about +0.1 %, report C.27.12); FP32-only configurations (RV32 profile: F, no D).',
                     'Results and fflags are checked against an exact binary32 model for every rounding mode (FDIV-RAND); latency by FDIV-LAT.'], 13)
    s.save('g16_fdiv.svg')


def g20():
    s = Svg(1560, 900, 'G20: performance counters and PMU event sources before and after',
            'G20a: two 32-bit halves, registered carry and increment, exact view. G20b: register before the event selector. G20c: PMU register at the source')
    s.text(40, 112, 'G20a before: 64-bit counter', 16, True, 'start')
    s.box(40, 135, 240, 60, ['event (S11 register)', '& !we & !inhibit'], size=12)
    s.box(310, 135, 260, 60, ['64-bit incrementer', '+ write multiplexer'], size=12, fill='#f4d6d6')
    s.box(600, 135, 220, 60, ['counter_q[63:0]', '(self-loop, 10-12 cells)'], size=12)
    s.arrow(280, 165, 308, 165); s.arrow(570, 165, 598, 165)
    s.s.append('  <path d="M 820 165 L 850 165 L 850 215 L 440 215 L 440 197" fill="none" stroke="#202020" marker-end="url(#a)"/>')
    s.text(40, 262, 'G20a after', 16, True, 'start')
    s.box(40, 285, 200, 60, ['event & !we', '& !inhibit'], size=12)
    s.box(270, 285, 120, 60, ['i_q'], size=12, fill='#dff0d8')
    s.box(420, 270, 220, 45, ['lo_q + i_q (32 bits)'], size=12, fill='#dff0d8')
    s.box(420, 330, 220, 45, ['hi_q + c_q (32 bits)'], size=12, fill='#dff0d8')
    s.box(670, 270, 160, 45, ['lo_q, c_q'], size=12)
    s.box(670, 330, 160, 45, ['hi_q'], size=12)
    s.box(880, 285, 330, 60, ['view = {hi_q + (c_q | carry), lo_q + i_q}', '= reference counter, every clock'], size=12)
    s.box(1240, 285, 200, 60, ['CSR read, RVFI', '(parallel to decode)'], size=12)
    s.arrow(240, 315, 268, 315); s.arrow(390, 300, 418, 292); s.arrow(640, 292, 668, 292); s.arrow(640, 352, 668, 352)
    s.arrow(830, 300, 878, 310); s.arrow(1210, 315, 1238, 315)
    s.text(40, 405, 'Applies to mhpmcounter3..8, mcycle (no i_q) and minstret with G10 (i_q = G10 inc_q)', 13, anchor='start')
    s.s.append('  <line x1="30" y1="425" x2="1530" y2="425" stroke="#999999" stroke-dasharray="6,4"/>')
    s.text(40, 455, 'G20b (PIPE_FULL)', 16, True, 'start')
    s.box(40, 475, 260, 55, ['before: 22 raw events', '-> selector -> register (S11)'], size=12)
    s.box(330, 475, 330, 55, ['after: raw_q (22) and sel_q registered,', 'selector after them: same value'], size=12, fill='#dff0d8')
    s.text(40, 575, 'G20c (TP2)', 16, True, 'start')
    s.box(40, 595, 300, 70, ['before: CVA6 events, CCU counts', '-> tile/fabric -> wires ->', 'PMU sample register'], size=12, fill='#f4d6d6')
    s.box(380, 595, 330, 70, ['after: raw_q in perf_counters,', 'register at the fabric output ->', 'PMU uses them without sampling'], size=12, fill='#dff0d8')
    s.box(760, 595, 260, 70, ['PMU counts in the same', 'clock as before'], size=12)
    s.arrow(710, 630, 758, 630)
    s.note(40, 720, ['Endpoints (800 MHz TT): counter self-loops 16 (mcycle -42 ps, mhpmcounter -20 ps), event register 12 and PMU sample 7 (-52 ps).',
                     'Every value read and every PMU count is identical with G20 = 0 and 1 (G20-EQ, G20B-EQ, traces); report C.28.'], 13)
    s.save('g20_counters.svg')


def g21():
    s = Svg(1560, 560, 'G21: next walk address of the page-table walker, covered by G24',
            'Without G24 a loop runs through the PMP check of the walker; G24 registers the PMP result, so the loop is cut at no cycle cost')
    s.text(40, 112, 'Before (G24 = 0)', 16, True, 'start')
    s.box(40, 135, 200, 60, ['ptw_pptr_q'], size=13)
    s.box(270, 135, 260, 60, ['PMP check i_pmp_ptw', '(25 to 27 cells)'], size=12, fill='#f4d6d6')
    s.box(560, 135, 220, 60, ['allow_access'], size=12, fill='#f4d6d6')
    s.box(810, 135, 330, 60, ['if (!allow) ptw_pptr_n = ptw_pptr_q', 'else next level address'], size=12)
    s.arrow(240, 165, 268, 165); s.arrow(530, 165, 558, 165); s.arrow(780, 165, 808, 165)
    s.s.append('  <path d="M 1140 165 L 1170 165 L 1170 215 L 140 215 L 140 197" fill="none" stroke="#202020" marker-end="url(#a)"/>')
    s.text(40, 270, 'After (G24 = 1, Section 8.4.23)', 16, True, 'start')
    s.box(40, 295, 200, 60, ['ptw_pptr_q'], size=13)
    s.box(270, 295, 260, 60, ['PMP check', '-> g24_allow_q (register)'], size=12, fill='#dff0d8')
    s.box(560, 295, 250, 60, ['data_rdata_q -> PTE decode', '(about 8 to 10 cells)'], size=12, fill='#dff0d8')
    s.box(840, 295, 330, 60, ['next address multiplexer', 'select by g24_allow_q'], size=12)
    s.box(1200, 295, 200, 60, ['ptw_pptr_q'], size=13)
    s.arrow(240, 325, 268, 325); s.arrow(810, 325, 838, 325); s.arrow(1170, 325, 1198, 325)
    s.s.append('  <path d="M 400 355 L 400 385 L 1000 385 L 1000 357" fill="none" stroke="#202020" marker-end="url(#a)"/>')
    s.note(40, 430, ['600 MHz SS tp2: 48 ptw_pptr_q endpoints at -0.337 ns without G24. No new RTL and no new parameter for G21;',
                     'the next DC run with TIMING_G24 = 1 must show no ptw_pptr_q endpoint (report C.28.4).'], 13)
    s.save('g21_ptw_loop.svg')


def g23():
    s = Svg(1560, 760, 'G23: LLC internal handshakes before and after',
            'G23a: tag-store blocking from the look-ahead index (cycle-exact). G23b/c/d: registers on refill->merge, miss path, AW/AR. G23R: spill register on R')
    s.text(40, 112, 'G23a: request_blocked of the tag store (part of the VLSIT deferred tag write)', 16, True, 'start')
    s.box(40, 135, 230, 60, ['spill register output', 'desc (valid, index)'], size=12)
    s.box(300, 135, 260, 60, ['index == pending', 'deferred-write index'], size=12, fill='#f4d6d6')
    s.box(590, 135, 220, 60, ['request_blocked', '-> ready of hit-miss'], size=12, fill='#f4d6d6')
    s.box(840, 135, 260, 60, ['spill register, rw_spill,', 'bloom, miss counters'], size=12)
    s.arrow(270, 165, 298, 165); s.arrow(560, 165, 588, 165); s.arrow(810, 165, 838, 165)
    s.text(40, 230, 'after: the same compare on lookahead_index_i (hit-miss input desc_i, 0 before init), selected by request_blocked_la;', 13, anchor='start')
    s.text(40, 250, 'G23A-EQ compares it with the original term in every clock where the request is presented', 13, anchor='start')
    s.s.append('  <line x1="30" y1="272" x2="1530" y2="272" stroke="#999999" stroke-dasharray="6,4"/>')
    s.text(40, 300, 'G23b, G23c, G23d, G23R: register stages in the LLC data and request paths', 16, True, 'start')
    s.box(40, 330, 180, 60, ['CPU-side AW / AR'], size=12)
    s.box(250, 330, 170, 60, ['bypass demux', '(SPM / cache)'], size=12)
    s.reg(450, 335, 130, 50, 'FT REG', 'G23d')
    s.box(610, 330, 190, 60, ['channel splitter', '(AW/AR counters)'], size=12)
    s.box(830, 330, 170, 60, ['config / tag', 'store, hit-miss'], size=12)
    s.reg(1030, 335, 130, 50, 'FT REG', 'G23c (miss)')
    s.box(1190, 330, 170, 60, ['evict unit', '(lock, miss count)'], size=12)
    s.arrow(220, 360, 248, 360); s.arrow(420, 360, 448, 360); s.arrow(580, 360, 608, 360)
    s.arrow(800, 360, 828, 360); s.arrow(1000, 360, 1028, 360); s.arrow(1160, 360, 1188, 360)
    s.box(1190, 450, 170, 60, ['refill unit', '(DRAM R)'], size=12)
    s.reg(1030, 455, 130, 50, 'SPILL REG', 'G23b')
    s.box(830, 450, 170, 60, ['merge unit', '(round robin)'], size=12)
    s.box(610, 450, 190, 60, ['read unit / R', 'in-flight counters'], size=12)
    s.reg(450, 455, 130, 50, 'SPILL REG', 'G23R (needs G7)')
    s.box(250, 450, 170, 60, ['G7 FT register', 'RREADY from FF'], size=12)
    s.box(40, 450, 180, 60, ['CPU-side R', '(HPDcache)'], size=12)
    s.arrow(1188, 480, 1162, 480); s.arrow(1028, 480, 1002, 480); s.arrow(828, 480, 802, 480)
    s.arrow(608, 480, 582, 480); s.arrow(448, 480, 422, 480); s.arrow(248, 480, 222, 480)
    s.arrow(915, 392, 915, 448, 'hit', lx=940, ly=425)
    s.note(40, 570, ['refill_done_i keeps the handshake of the refill unit (before G23b), so the tag-store release timing is unchanged.',
                     'The miss count and the line lock are taken when a descriptor enters the G23c register; a hit-path register was rejected:',
                     'the refill of a later same-ID miss could overtake a buffered hit at the merge round robin (AXI same-ID order).',
                     'Cost (measured, report C.29.11): G23b +1 clock per LLC miss on the refill data; G23c and G23d none when the',
                     'register is empty (fall-through); G23R +1 clock on every LLC read response. LLC-ORD checks data and same-ID order at the LLC port.'], 13)
    s.note(40, 700, ['Endpoints at 800 MHz TT (G7 on): desc_q/req_q/rw_spill about 190 (-47 ps), bloom counters 79 (-47 ps), miss counters 34 (-45 ps),',
                     'AW/AR in-flight counters 44 (-47 ps), R in-flight counters 58 (-44 ps), W FIFO 226 (-20 ps).'], 13)
    s.save('g23_llc.svg')


def g8b():
    s = Svg(1560, 760, 'G8b: probe admission of the HPDcache controller before and after',
            'The probe-busy output no longer depends on the stage-0 accept of a core request; one admission clock blocks new requests instead')
    s.text(40, 112, 'Before', 16, True, 'start')
    s.box(40, 135, 230, 60, ['core / scrub / RTAB', 'request valid'], size=12)
    s.box(300, 135, 230, 60, ['PE arbiter,', 'stage-0 accept'], size=12, fill='#f4d6d6')
    s.box(560, 135, 260, 60, ['coh_probe_busy = query &', '(stage 0/1/2, locks, accept)'], size=12, fill='#f4d6d6')
    s.box(850, 135, 260, 60, ['probe engine, scheduler,', 'line locks (fabric)'], size=12)
    s.arrow(270, 165, 298, 165); s.arrow(530, 165, 558, 165); s.arrow(820, 165, 848, 165)
    s.text(40, 230, 'Path: line locks 34 endpoints (-53 ps), probe engine 14 (-52 ps), probe scheduler 4 (-51 ps) at 800 MHz TT', 13, anchor='start')
    s.s.append('  <line x1="30" y1="252" x2="1530" y2="252" stroke="#999999" stroke-dasharray="6,4"/>')
    s.text(40, 282, 'After (PARA_TIMING_G8B = 1)', 16, True, 'start')
    s.box(40, 305, 260, 60, ['coh_probe_busy_reg', '(registered terms only)'], size=12, fill='#dff0d8')
    s.reg(340, 310, 160, 50, 'g8b_adm_q', 'G8b')
    s.box(540, 305, 300, 60, ['busy = query &', '(~adm_q | busy_reg)'], size=12, fill='#dff0d8')
    s.box(880, 305, 260, 60, ['probe engine, scheduler,', 'line locks (fabric)'], size=12)
    s.box(540, 400, 300, 60, ['g8b_blk = adm_q: core, scrub, RTAB', 'requests masked in and out of the PE'], size=12, fill='#dff0d8')
    s.arrow(300, 335, 338, 335); s.arrow(500, 335, 538, 335); s.arrow(840, 335, 878, 335)
    s.s.append('  <path d="M 420 362 L 420 430 L 538 430" fill="none" stroke="#202020" marker-end="url(#a)"/>')
    x0, cw = 420, 160
    wave = _c23_waves(s, x0, cw, 5, 490, 680, ['t', 't+1', 't+2', 't+3', 't+4'])
    wave(505, 'probe query valid', [1, 1, 0, 0, 0])
    wave(545, 'g8b_adm_q (admission clock)', [0, 1, 0, 0, 0], '#2a7a2a')
    wave(585, 'probe busy to the fabric', [1, 0, 0, 0, 0], '#2a7a2a')
    wave(625, 'core request admitted', [0, 0, 1, 0, 0])
    s.note(40, 710, ['adm_q <= query & ~busy_reg & ~adm_q. G8B-EQ: in every admission clock stage 0 accepts nothing and busy equals the original formula.'], 13)
    s.save('g8b_probe.svg')


if __name__ == '__main__':
    overview(); s4(); dir_stages(); g2(); g4(); g5(); misc(); g6(); g7(); g12a(); g12b(); g12c(); g10()
    g11d_path(); g11d_fill(); g11d_timing()
    g11f_path(); g11f_levels(); g11f_timing()
    g14a(); g17(); bug001b(); bug002(); g18(); g19()
    c23_b1(); c23_b2(); c23_b3(); c23_b6(); c23_f7()
    g24(); g25(); bug003(); g15(); g16(); g20(); g21(); g23(); g8b()
