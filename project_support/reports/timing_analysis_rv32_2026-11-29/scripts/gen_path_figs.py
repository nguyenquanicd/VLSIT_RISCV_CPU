"""Draw the worst timing path of every endpoint family (start register -> blocks -> end register) and the depth chart.

Usage: python gen_path_figs.py [run]      (default tp2; reads ../data/path_detail_<run>.json)
Outputs: ../figures/paths/<NN>_<family>.svg, ../figures/depth_by_function.svg and ../data/critical_paths_<run>.md (full
cell list of every drawn path). Each box of a path figure is one consecutive segment of the path inside one functional
block, with its number of cells and its delay. Exit code 0.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, '..', 'figures')
FONT = 'Arial, sans-serif'
CELL_NS = 0.0404          # measured mean cell delay (cell + wire) on the reported paths of tp2
FF_OVH = 0.092 + 0.013 - 0.016   # clock-to-Q + uncertainty + mean setup (setup is negative on average)

ORDER = ['PMP->TLB entries', 'Directory (PLRU/lookup/read regs)', 'AES result loop (scoreboard result, operands, flush addr)',
         'LSU bypass / load pipe', 'Frontend / I-cache / commit / CSR regfile', 'LLC', 'FPU div/sqrt',
         'HPDcache (rtab/probe lock ICG)', 'Multiplier / divider', 'CCU fabric (txn table, arb)', 'FPU FMA',
         'Scoreboard other (rd, cause)', 'CSR block (AXI4-Lite rsp fifo)', 'PMU counters']
SHORT = {'PMP->TLB entries': 'PMP -> TLB entries', 'Directory (PLRU/lookup/read regs)': 'Sharer directory',
         'AES result loop (scoreboard result, operands, flush addr)': 'Write-back loop (AES/MUL -> scoreboard, operands)',
         'LSU bypass / load pipe': 'LSU bypass / load pipe', 'Frontend / I-cache / commit / CSR regfile': 'Frontend / I-cache / commit / CSR',
         'LLC': 'LLC', 'FPU div/sqrt': 'FPU divide / square root', 'HPDcache (rtab/probe lock ICG)': 'HPDcache (L1 data cache)',
         'Multiplier / divider': 'Integer multiplier / divider', 'CCU fabric (txn table, arb)': 'Coherence fabric',
         'FPU FMA': 'FPU fused multiply-add', 'Scoreboard other (rd, cause)': 'Scoreboard (rd, cause)',
         'CSR block (AXI4-Lite rsp fifo)': 'Cluster CSR block (AXI4-Lite)', 'PMU counters': 'Cluster PMU counters'}


def esc(t):
    return t.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


class Svg:
    def __init__(self, w, h, title, sub):
        self.w, self.h = w, h
        self.s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
                  '<defs><marker id="a" markerWidth="10" markerHeight="8" refX="9" refY="4" orient="auto">'
                  '<path d="M0,0 L10,4 L0,8 z" fill="#202020"/></marker></defs>',
                  f'<rect width="{w}" height="{h}" fill="white"/>']
        self.t(20, 32, title, 20, True, 'start')
        self.t(20, 56, sub, 14, False, 'start')
        self.s.append(f'<line x1="20" y1="66" x2="{w - 20}" y2="66" stroke="#999"/>')

    def t(self, x, y, s, size=13, bold=False, anchor='middle', color='#202020'):
        b = ' font-weight="bold"' if bold else ''
        self.s.append(f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" text-anchor="{anchor}" fill="{color}"{b}>{esc(s)}</text>')

    def box(self, x, y, w, h, lines, fill='#ffffff', bold0=False, stroke='#202020', sw=1.4):
        self.s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')
        n = len(lines)
        for i, l in enumerate(lines):
            self.t(x + w / 2, y + h / 2 + (i - (n - 1) / 2) * 16 + 5, l, 13, bold0 and i == 0)

    def line(self, pts, arrow=True):
        p = ' '.join(f'{a},{b}' for a, b in pts)
        m = ' marker-end="url(#a)"' if arrow else ''
        self.s.append(f'<polyline points="{p}" fill="none" stroke="#202020" stroke-width="1.5"{m}/>')

    def save(self, path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, 'w', encoding='utf-8').write('\n'.join(self.s + ['</svg>']) + '\n')


def reg_name(full):
    n = full.split('/')[-1]
    n = re.sub(r'_reg(_\d+)*_?$', '', n)
    n = re.sub(r'_reg_\d+__\d+_$', '', n)
    return n if len(n) <= 34 else '...' + n[-31:]


def tile_of(full):
    m = re.search(r'gen_tile_(\d)__', full)
    return f'tile {m.group(1)}' if m else 'cluster'


def merge(segs):
    out = []
    for b, n, d in segs:
        if out and (out[-1][0] == b or n == 0):
            out[-1][1] += n
            out[-1][2] += d
        else:
            out.append([b, n, d])
    return [s for s in out if s[1] > 0]


def path_fig(idx, fam, d, run):
    p = d['worst']
    raw = [list(x) for x in p['segments']]
    if raw:                                   # the launch flip-flop (clock-to-Q) is drawn in the START box
        raw[0][1] -= 1
        raw[0][2] -= p['clk_to_q'] or 0.0
    segs = merge(raw)
    per_row = 5
    bw, bh, gx = 210, 62, 40
    rows = (len(segs) + per_row - 1) // per_row
    h = 210 + rows * (bh + 60) + 70
    s = Svg(1500, h, f'{SHORT.get(fam, fam)}: worst path ({run})',
            f'slack {p["slack"]:.3f} ns at 1.282 ns, arrival {p["arrival"]:.3f} ns, {p["n_cells"]} cells after the launch '
            f'flip-flop; {d["endpoints_below"]} endpoints of this family fail at 600 MHz without margin')
    s.box(20, 90, 330, 64, ['START: ' + reg_name(p['start']), f'{p["start_block"]} ({tile_of(p["start"])})',
                            f'clock-to-Q {p["clk_to_q"]:.3f} ns'], '#e8f0fe', True)
    s.box(1150, 90, 330, 64, ['END: ' + reg_name(p['end']), f'{p["end_block"]} ({tile_of(p["end"])})',
                              ('setup %.3f ns' % p['setup']) if p['setup'] is not None else 'clock-gating check'], '#fde8e8', True)
    y0 = 200
    pos = []
    for i, (b, n, dl) in enumerate(segs):
        r, c = divmod(i, per_row)
        x = 40 + c * (bw + gx) if r % 2 == 0 else 40 + (per_row - 1 - c) * (bw + gx)
        y = y0 + r * (bh + 60)
        s.box(x, y, bw, bh, [b if len(b) <= 28 else b[:27] + '.', f'{n} cells, {dl:.3f} ns'])
        pos.append((x, y, r))
    s.line([(185, 154), (185, y0 - 4)] if pos else [(185, 154), (1315, 154)])
    for i in range(1, len(pos)):
        (x1, y1, r1), (x2, y2, r2) = pos[i - 1], pos[i]
        if r1 == r2:
            if x2 > x1:
                s.line([(x1 + bw, y1 + bh / 2), (x2 - 2, y2 + bh / 2)])
            else:
                s.line([(x1, y1 + bh / 2), (x2 + bw + 2, y2 + bh / 2)])
        else:
            s.line([(x1 + bw / 2, y1 + bh), (x2 + bw / 2, y2 - 2)])
    if pos:
        x, y, r = pos[-1]
        s.line([(x + bw / 2, y + bh), (x + bw / 2, y + bh + 24), (1315, y + bh + 24), (1315, 156)])
    yb = y0 + rows * (bh + 60) + 10
    s.t(20, yb, f'Cells that fit in one clock at the measured {CELL_NS * 1000:.1f} ps per cell: 1.282 ns -> {(1.282 - FF_OVH) / CELL_NS:.0f}, '
                f'600 MHz (1.667 ns) -> {(1.667 - FF_OVH) / CELL_NS:.0f}, 1 GHz -> {(1.0 - FF_OVH) / CELL_NS:.0f}.', 13, False, 'start')
    s.t(20, yb + 22, f'Start: {p["start"][-150:]}', 11, False, 'start', '#555')
    s.t(20, yb + 40, f'End:   {p["end"][-150:]}', 11, False, 'start', '#555')
    slug = re.sub(r'[^a-z0-9]+', '_', SHORT.get(fam, fam).lower()).strip('_')
    name = f'{idx:02d}_{slug}.svg'
    s.save(os.path.join(FIG, 'paths', name))
    return name, segs


def depth_chart(fams, run):
    items = [(SHORT.get(f, f), fams[f]) for f in ORDER if f in fams]
    w, h = 1500, 120 + 34 * len(items) + 80
    s = Svg(w, h, f'Logic depth of the worst and the deepest path per function ({run})',
            'Cells after the launch flip-flop; dashed lines: cells that fit in one clock at 1.282 ns, 1.667 ns (600 MHz) and 1.0 ns (1 GHz)')
    x0, scale = 400, 13.0
    for k, (lab, d) in enumerate(items):
        y = 100 + k * 34
        s.t(x0 - 10, y + 17, lab, 13, False, 'end')
        wv, dv = d['worst']['n_cells'], d['depth_max']
        s.s.append(f'<rect x="{x0}" y="{y + 4}" width="{dv * scale}" height="22" fill="#d9d9d9" stroke="#888"/>')
        s.s.append(f'<rect x="{x0}" y="{y + 9}" width="{wv * scale}" height="12" fill="#3c6fb6"/>')
        s.t(x0 + dv * scale + 8, y + 20, f'{wv} / {dv} cells, {d["endpoints_below"]} ep', 12, False, 'start')
    for t, lab in ((1.282, '1.282 ns'), (1.667, '600 MHz'), (1.0, '1 GHz')):
        n = (t - FF_OVH) / CELL_NS
        x = x0 + n * scale
        s.s.append(f'<line x1="{x}" y1="86" x2="{x}" y2="{100 + 34 * len(items)}" stroke="#c00" stroke-dasharray="6,4"/>')
        s.t(x, 82, f'{lab}: {n:.0f}', 12, True, 'middle', '#c00')
    s.t(20, h - 30, 'Blue bar: path with the worst slack of the family; grey bar: deepest reported path; ep = endpoints of the family that fail at 600 MHz without margin.', 13, False, 'start')
    s.save(os.path.join(FIG, 'depth_by_function.svg'))


def main():
    run = sys.argv[1] if len(sys.argv) > 1 else 'tp2'
    d = json.load(open(os.path.join(HERE, '..', 'data', f'path_detail_{run}.json')))
    fams = d['families']
    depth_chart(fams, run)
    md = [f'# Critical path cell lists ({run})', '',
          'Generated by `scripts/gen_path_figs.py` from `data/path_detail_' + run + '.json`. One table per function: '
          'the path with the worst slack. Delay = cell delay (output-pin increment); wire = net delay into the cell.', '']
    for i, f in enumerate([f for f in ORDER if f in fams], 1):
        name, segs = path_fig(i, f, fams[f], run)
        p = fams[f]['worst']
        md += [f'## {i}. {SHORT.get(f, f)}', '', f'Figure: `figures/paths/{name}`', '',
               f'- Start: `{p["start"]}`', f'- End: `{p["end"]}`',
               f'- Slack {p["slack"]:.4f} ns, arrival {p["arrival"]:.4f} ns, {p["n_cells"]} cells', '',
               '| # | Instance (last 70 chars) | Cell | Delay (ns) | Wire (ns) | Block |', '|---:|---|---|---:|---:|---|']
        for k, c in enumerate(p['cells']):
            md.append(f'| {k} | `{c["inst"][-70:]}` | {c["ref"]} | {c["delay"]:.4f} | {c["wire"]:.4f} | {c["block"]} |')
        md.append('')
        print('wrote', name, len(segs), 'segments')
    open(os.path.join(HERE, '..', 'data', f'critical_paths_{run}.md'), 'w', encoding='utf-8').write('\n'.join(md) + '\n')


if __name__ == '__main__':
    main()
