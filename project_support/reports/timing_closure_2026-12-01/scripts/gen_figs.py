"""Figures of `project_support/reports/RV32_TIMING_REPORT.md` (Part D): the CVA6 pipeline of the RV32 cluster with its one-cycle loops.

Usage: python gen_figs.py   (writes ../figures/pipeline_loops.svg). Exit code 0.
"""
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / 'figures'
OUT.mkdir(exist_ok=True)
F = 'Arial, sans-serif'


def esc(t):
    return t.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def main():
    w, h = 1560, 760
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
         '<defs><marker id="a" markerWidth="10" markerHeight="8" refX="9" refY="4" orient="auto">'
         '<path d="M0,0 L10,4 L0,8 z" fill="#202020"/></marker></defs>',
         f'<rect width="{w}" height="{h}" fill="white"/>',
         f'<text x="24" y="40" font-family="{F}" font-size="26" font-weight="bold">CVA6 pipeline of the RV32 cluster and its one-cycle loops</text>',
         f'<text x="24" y="68" font-family="{F}" font-size="16">Stages (today: 6) and the loops that decide frequency; cells = SS cells of the worst path after the implemented options (budget 29.5 at 1.282 ns, 21.4 for 1 GHz TT with 30 % margin)</text>']

    def box(x, y, bw, bh, lines, fill='#ffffff', size=14):
        s.append(f'<rect x="{x}" y="{y}" width="{bw}" height="{bh}" fill="{fill}" stroke="#202020" stroke-width="1.5"/>')
        n = len(lines)
        for i, t in enumerate(lines):
            s.append(f'<text x="{x + bw / 2}" y="{y + bh / 2 + (i - (n - 1) / 2) * (size + 4) + size / 3}" text-anchor="middle" '
                     f'font-family="{F}" font-size="{size}"{" font-weight=" + chr(34) + "bold" + chr(34) if i == 0 else ""}>{esc(t)}</text>')

    def loop(x1, x2, y, label, color):
        s.append(f'<path d="M{x2},{y - 30} C{x2},{y + 20} {x1},{y + 20} {x1},{y - 30}" fill="none" stroke="{color}" '
                 f'stroke-width="2.2" marker-end="url(#a)"/>')
        s.append(f'<text x="{(x1 + x2) / 2}" y="{y + 28}" text-anchor="middle" font-family="{F}" font-size="13" fill="{color}">{esc(label)}</text>')

    stages = [('PC gen', ['next PC', 'BHT, BTB, RAS']), ('IF', ['I-cache (2 clk)', 'ITLB, PMP X']),
              ('ID', ['decode', 'RVC expand']), ('IS', ['scoreboard', 'operands, forward']),
              ('EX', ['ALU 1 clk, LSU', 'MUL, FPU, CSR']), ('COM', ['commit', 'regfile write, CSR'])]
    x0, sw, gap = 60, 200, 50
    for i, (n, l) in enumerate(stages):
        box(x0 + i * (sw + gap), 120, sw, 110, [n] + l, fill='#f2f6fb')
        if i:
            s.append(f'<line x1="{x0 + i * (sw + gap) - gap}" y1="175" x2="{x0 + i * (sw + gap) - 2}" y2="175" stroke="#202020" stroke-width="1.6" marker-end="url(#a)"/>')
    cx = [x0 + i * (sw + gap) + sw / 2 for i in range(6)]
    loop(cx[0] - 60, cx[0] + 60, 290, 'next-PC loop (npc_q): about 28', '#1f5fa8')
    loop(cx[3] - 40, cx[4] + 40, 360, 'ALU -> forward -> fu_data_q: 27 (G12)', '#b03030')
    loop(cx[4] - 20, cx[3] + 70, 430, 'EX result -> scoreboard result: up to 41', '#b03030')
    loop(cx[0], cx[4], 500, 'branch resolve -> redirect PC gen: about 30', '#1f5fa8')
    loop(cx[3] + 20, cx[4] - 40, 570, 'issue -> LSU: AGU + DTLB + FIFO enable: up to 34', '#7a4a00')
    loop(cx[1] - 50, cx[1] + 50, 640, 'I-cache READ: ITLB + X decision + hit (G11f)', '#1f5fa8')
    s.append(f'<text x="24" y="720" font-family="{F}" font-size="15">Memory side (not drawn): directory lookup up to 32, HPDcache replay table up to 34, fabric probe-busy up to 32, LLC internal, FPU divide step 41.</text>')
    s.append(f'<text x="24" y="742" font-family="{F}" font-size="15">A loop costs CPI when a stage is added inside it; a path that is not a loop (feed-forward) can take a stage without cost if its latency is hidden.</text>')
    s.append('</svg>')
    (OUT / 'pipeline_loops.svg').write_text('\n'.join(s) + '\n', encoding='utf-8')
    print('wrote pipeline_loops.svg')


if __name__ == '__main__':
    main()
