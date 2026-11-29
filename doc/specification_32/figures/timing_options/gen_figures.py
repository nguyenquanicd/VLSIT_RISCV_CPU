"""Generate the block diagrams of the timing options of the RV32 pipeline build (RV32 HDS Section 8.4).

Usage:   python gen_figures.py            (writes the SVG files next to this script)
Inputs:  none (the diagrams are described below)
Outputs: overview.svg, s4_pmp.svg, dir_stages.svg, g2_aes.svg, g4_mul.svg, g5_sbox.svg, s_misc.svg, g6_vbmatch.svg,
         g7_llc_r.svg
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
            'PARA_TIMING_PIPE levels (S-items) and the independent options G2 to G7; all default to 0 = unchanged RTL')
    s.group(30, 100, 960, 560, 'CPU tile (one per hart): CVA6 core and HPDcache')
    iss = s.box(50, 300, 150, 90, ['Issue stage', 'operand regs', 'fu_data_q'])
    alu = s.box(270, 140, 200, 50, ['ALU / branch / CSR'])
    mul = s.box(270, 210, 200, 60, ['Multiplier', 'G4: two stages'])
    aes = s.box(270, 290, 200, 60, ['AES / SHA (Zkn)', 'G2: result reg, G5: table S-box'], size=13)
    fpu = s.box(270, 370, 200, 60, ['FPU (FMA, conversion)', 'S2: output register'], size=13)
    lsu = s.box(270, 450, 200, 70, ['LSU: MMU/TLB, PTW', 'S7: ASID-match flag', 'S4: PMP check'], size=13)
    csr = s.box(270, 560, 200, 70, ['CSR file, counters', 'S4: PMP mask/base regs', 'S11: event regs'], size=13)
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
                     'G2 to G7 are separate 0/1 parameters (PARA_TIMING_G2 .. PARA_TIMING_G7) that combine with any PIPE level and any PARA_TIMING_PROFILE.',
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


if __name__ == '__main__':
    overview(); s4(); dir_stages(); g2(); g4(); g5(); misc(); g6(); g7()
