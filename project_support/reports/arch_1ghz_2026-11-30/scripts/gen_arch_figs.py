"""Diagrams of `project_support/reports/RV32_TIMING_REPORT.md` (Part E): current and proposed pipeline, clock distribution options, stage enable timing.

Usage: python gen_arch_figs.py     Outputs ../figures/*.svg. Exit code 0.
"""
import os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'figures')
FONT = 'Arial, sans-serif'


def esc(t):
    return t.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


class Svg:
    def __init__(self, w, h, title, sub):
        self.s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
                  '<defs><marker id="a" markerWidth="10" markerHeight="8" refX="9" refY="4" orient="auto">'
                  '<path d="M0,0 L10,4 L0,8 z" fill="#202020"/></marker>'
                  '<marker id="r" markerWidth="10" markerHeight="8" refX="9" refY="4" orient="auto">'
                  '<path d="M0,0 L10,4 L0,8 z" fill="#c00000"/></marker></defs>',
                  f'<rect width="{w}" height="{h}" fill="white"/>']
        self.w = w
        self.t(20, 32, title, 20, True, 'start')
        self.t(20, 56, sub, 14, False, 'start')
        self.s.append(f'<line x1="20" y1="66" x2="{w - 20}" y2="66" stroke="#999"/>')

    def t(self, x, y, s, size=13, bold=False, anchor='middle', color='#202020'):
        b = ' font-weight="bold"' if bold else ''
        self.s.append(f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" text-anchor="{anchor}" fill="{color}"{b}>{esc(s)}</text>')

    def box(self, x, y, w, h, lines, fill='#ffffff', size=13, dash=False, stroke='#202020'):
        d = ' stroke-dasharray="6,4"' if dash else ''
        self.s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4" fill="{fill}" stroke="{stroke}" stroke-width="1.4"{d}/>')
        n = len(lines)
        for i, l in enumerate(lines):
            self.t(x + w / 2, y + h / 2 + (i - (n - 1) / 2) * (size + 3) + size / 3, l, size, i == 0)

    def line(self, pts, color='#202020', dash=False, arrow=True, width=1.5):
        p = ' '.join(f'{a},{b}' for a, b in pts)
        d = ' stroke-dasharray="6,4"' if dash else ''
        m = (' marker-end="url(#r)"' if color == '#c00000' else ' marker-end="url(#a)"') if arrow else ''
        self.s.append(f'<polyline points="{p}" fill="none" stroke="{color}" stroke-width="{width}"{d}{m}/>')

    def icg(self, x, y, label=''):
        self.s.append(f'<path d="M{x},{y} l24,12 l-24,12 z" fill="#ffe599" stroke="#202020" stroke-width="1.3"/>')
        if label:
            self.t(x + 12, y - 4, label, 11)

    def save(self, name):
        os.makedirs(OUT, exist_ok=True)
        open(os.path.join(OUT, name), 'w', encoding='utf-8').write('\n'.join(self.s + ['</svg>']) + '\n')
        print('wrote', name)


def pipeline():
    s = Svg(1500, 640, 'CVA6 pipeline: current (6 stages) and proposed for 1 GHz typical (about 10 stages, dual issue)',
            'Each box is one clock stage; red text = the measured long path that forces the split (cells at SS, tp2)')
    s.t(20, 100, 'Current', 16, True, 'start')
    cur = [('PC gen', 'BHT 128, BTB 32'), ('IF', 'I$ SRAM + ITLB'), ('ID', 'realign, RVC, decode'),
           ('IS', 'scoreboard, operands'), ('EX', 'ALU, LSU, MUL, FPU'), ('COM', 'commit, CSR')]
    for i, (a, b) in enumerate(cur):
        s.box(20 + i * 160, 115, 140, 56, [a, b], '#eef3fb', 12)
        if i:
            s.line([(20 + i * 160 - 20, 143), (20 + i * 160 - 2, 143)])
    s.t(1000, 135, 'ITLB + PMP + I$ enable: 40 cells', 12, False, 'start', '#c00000')
    s.t(1000, 152, 'LSU PMP + translate + cache handshake: 47 cells', 12, False, 'start', '#c00000')
    s.t(1000, 169, 'ALU -> scoreboard: 37; FMA: 49; write-back loop: 46', 12, False, 'start', '#c00000')
    s.t(20, 230, 'Proposed (front end decoupled by a fetch queue; dual issue in order)', 16, True, 'start')
    new = [('F0 PC gen', 'L0 next-line pred.'), ('F1 I$ access', 'tag + data SRAM, ITLB'), ('F2 select', 'way, hit, PMP bits'),
           ('F3 align', 'predecoded RVC, FQ'), ('D decode', '2 instr / clock'), ('IS1 check', 'scoreboard, hazards'),
           ('IS2 read', 'regfile, bypass'), ('EX', 'ALU x2 (1 clock)'), ('M1/M2', 'LSU, MUL, FPU stages'), ('WB/COM', 'scoreboard, commit')]
    for i, (a, b) in enumerate(new):
        x = 20 + i * 146
        s.box(x, 245, 132, 56, [a, b], '#eaf6ea', 12)
        if i:
            s.line([(x - 14, 273), (x - 2, 273)])
    s.t(20, 345, 'Execution units (stages counted from EX):', 14, True, 'start')
    rows = [('ALU, branch', '1 clock, back-to-back bypass kept (the key IPC loop)'),
            ('Load', 'AGU+DTLB(PMP bits cached)  ->  D$ tag/data  ->  way select, align: load-use 3 clocks (now 2)'),
            ('Multiplier', '3 stages, fully pipelined (G4 split + one more)'),
            ('FPU FMA / convert', '4 stages (S2 + one more), divide/sqrt radix-4 iterations'),
            ('Branch resolve', 'in EX: mispredict penalty about 7 clocks (now about 5), offset by gshare 1 K + BTB 128 + RAS 8')]
    for i, (a, b) in enumerate(rows):
        s.t(40, 372 + i * 24, a, 13, True, 'start')
        s.t(220, 372 + i * 24, b, 13, False, 'start')
    s.t(20, 520, 'Memory system (cycles added only on misses):', 14, True, 'start')
    rows = [('HPDcache', 'stage-1 decision split: victim select / replay-table update one clock later'),
            ('Coherence', 'sharer directory moved to SRAM with a 2-clock pipelined lookup; elastic registers on all fabric channels'),
            ('LLC', 'registered handshakes at every boundary (G7 style skid / fall-through registers)')]
    for i, (a, b) in enumerate(rows):
        s.t(40, 547 + i * 24, a, 13, True, 'start')
        s.t(220, 547 + i * 24, b, 13, False, 'start')
    s.save('pipeline_current_proposed.svg')


def clocks():
    s = Svg(1500, 760, 'Clock distribution: cascaded stage clocks (proposal) vs. balanced tree to per-stage ICGs (recommended)',
            'Same single clock in both; the difference is where each stage clock is taken from and how its insertion delay accumulates')
    st = ['Fetch', 'Decode', 'Issue', 'Execute', 'Mem/WB', 'Commit']
    # A: cascade
    s.t(20, 100, 'A. Cascaded: the clock enters Fetch and passes stage to stage through each stage ICG', 15, True, 'start')
    s.box(20, 125, 70, 40, ['CLK'], '#f2f2f2')
    x0 = 130
    for i, n in enumerate(st):
        x = x0 + i * 220
        s.icg(x, 133, f'ICG {i}')
        s.box(x + 40, 120, 130, 50, [n, f'clock delay {i + 1} x d'], '#eef3fb', 12)
        s.line([(x - 40 if i else 90, 145), (x - 2, 145)])
        if i < len(st) - 1:
            s.line([(x + 24, 145), (x + 34, 145), (x + 34, 190), (x + 200, 190), (x + 200, 145), (x + 218, 145)], arrow=False)
    s.t(750, 215, 'Forward data path (stage i -> i+1): capture clock is d later  ->  +d setup slack, -d hold slack (hold buffers)', 13, False, 'middle')
    s.line([(1270, 235), (240, 235)], '#c00000')
    s.t(750, 255, 'Backward paths (stall/ready, flush/redirect, forwarding, scoreboard write, cache response): capture clock is k x d EARLIER', 13, True, 'middle', '#c00000')
    s.t(750, 273, 'Example: redirect Commit -> Fetch spans 5 stages: lose 5 x d of setup (d = 80 to 150 ps -> 0.4 to 0.75 ns: most of a 1 ns cycle)', 13, False, 'middle', '#c00000')
    s.t(750, 291, 'Long uncommon clock path between stages also raises OCV derate; a gated-off stage stops the clock of all later stages', 13, False, 'middle', '#c00000')
    # B: balanced
    s.t(20, 345, 'B. Recommended: balanced tree (equal insertion delay) to one root ICG per stage region, fine-grain ICGs below', 15, True, 'start')
    s.box(20, 520, 70, 40, ['CLK'], '#f2f2f2')
    s.line([(90, 540), (150, 540)])
    s.box(150, 505, 120, 70, ['balanced', 'H-tree /', 'mesh trunk'], '#f2f2f2', 12)
    for i, n in enumerate(st):
        y = 375 + i * 58
        s.line([(270, 540), (320, 540), (320, y + 22), (378, y + 22)])
        s.icg(380, y + 10, '')
        s.t(392, y + 4, f'stage ICG {i}', 11)
        s.box(430, y, 150, 44, [n + ' region', 'same insertion delay'], '#eaf6ea', 12)
        for j in range(3):
            s.icg(620 + j * 70, y + 10)
        s.line([(580, y + 22), (618, y + 22)])
        s.t(800, y + 26, 'fine-grain ICGs (synthesis) -> pipeline registers / arrays', 12, False, 'start')
    s.t(1130, 400, 'Enable of stage ICG i =', 13, True, 'start')
    s.t(1130, 420, '  valid_next(i) | busy(i)  (registered,', 13, False, 'start')
    s.t(1130, 438, '  known one clock ahead: DCG)', 13, False, 'start')
    s.t(1130, 470, 'Skew between stages: only the', 13, False, 'start')
    s.t(1130, 488, 'balanced-tree tolerance (target', 13, False, 'start')
    s.t(1130, 506, '< 3 % of the period)', 13, False, 'start')
    s.t(1130, 538, 'Useful skew: left to CTS (bounded,', 13, False, 'start')
    s.t(1130, 556, 'per path), not built into the tree', 13, False, 'start')
    s.t(20, 735, 'Placement: each stage region is a floorplan region (fetch + I$, decode/issue + regfile, execute, LSU + D$, commit/CSR) so the stage clock stays local.', 13, False, 'start')
    s.save('clock_cascade_vs_balanced.svg')


def enable_timing():
    s = Svg(1500, 450, 'Stage clock enable generated one clock ahead (deterministic clock gating)',
            'The enable of stage i comes from flip-flops of stage i-1, so the ICG enable path is short and starts at a register')
    names = ['CLK', 'valid_q(i-1)', 'hold(i) = stall_q(i)', 'en(i) = valid_q(i-1) | hold(i)', 'gated CLK(i)']
    y0 = 100
    for k, n in enumerate(names):
        s.t(330, y0 + k * 55 + 18, n, 13, True, 'end')
    xs = [360 + c * 110 for c in range(10)]
    clk = []
    for c, x in enumerate(xs[:-1]):
        clk += [(x, y0 + 28), (x, y0 + 8), (x + 55, y0 + 8), (x + 55, y0 + 28)]
    s.line(clk, arrow=False)
    v = [0, 1, 1, 0, 0, 1, 0, 0, 0]
    pts = []
    for c, val in enumerate(v):
        y = y0 + 55 + (8 if val else 28)
        pts += [(xs[c], y), (xs[c + 1], y)]
    s.line(pts, arrow=False)
    hold = [0, 0, 0, 1, 0, 0, 0, 0, 0]
    pts = []
    for c, val in enumerate(hold):
        y = y0 + 110 + (8 if val else 28)
        pts += [(xs[c], y), (xs[c + 1], y)]
    s.line(pts, arrow=False)
    en = [a | b for a, b in zip(v, hold)]
    pts = []
    for c, val in enumerate(en):
        y = y0 + 165 + (8 if val else 28)
        pts += [(xs[c], y), (xs[c + 1], y)]
    s.line(pts, arrow=False)
    g = []
    for c in range(9):
        x = xs[c]
        on = en[c - 1] if c else 0
        if on:
            g += [(x, y0 + 248), (x, y0 + 228), (x + 55, y0 + 228), (x + 55, y0 + 248)]
        else:
            g += [(x, y0 + 248), (x + 55, y0 + 248)]
        g += [(x + 110, y0 + 248)]
    s.line(g, arrow=False)
    s.t(860, y0 + 310, 'The stage clocks only in the cycle after its input became valid (or while it must hold); a stalled stage keeps its data without a clock edge.', 13)
    s.t(860, y0 + 332, 'Enable logic: one OR of two flip-flop outputs (about 2 to 4 cells) -> meets the ICG setup easily, unlike today\'s reg2icg paths of 37 to 40 cells.', 13)
    s.save('stage_enable_timing.svg')


if __name__ == '__main__':
    pipeline()
    clocks()
    enable_timing()
