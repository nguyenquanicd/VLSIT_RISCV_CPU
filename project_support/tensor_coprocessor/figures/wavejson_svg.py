"""Render a subset of WaveJSON (WaveDrom) to a static SVG without a browser.

Supported wave characters: p P n N (clocks), 0 1 l h L H (levels), x (unknown), z (high impedance), = and 2-9 (data
with a label from "data"), "." (extend), "|" (gap). Groups (nested lists with a name) are flattened with the group
name as a prefix. "head.text" is the title and "foot.text" a note under the waves. Each period is one cycle.

Usage: python wavejson_svg.py in.json out.svg
"""

import json
import sys
from html import escape

CYCLE, ROW, LABEL_W, TOP = 40, 30, 230, 50
FILL = {"=": "#ffffff", "2": "#ffffff", "3": "#fff2cc", "4": "#dae8fc", "5": "#e1d5e7", "6": "#e8f5e9",
        "7": "#ffe6cc", "8": "#f8cecc", "9": "#f5f5f5"}


def flatten(signals, prefix=""):
    rows = []
    for item in signals:
        if isinstance(item, list):
            name = item[0] if item and isinstance(item[0], str) else ""
            rows.extend(flatten(item[1:], prefix + (name + " / " if name else "")))
        elif isinstance(item, dict) and "wave" in item:
            rows.append((prefix + item.get("name", ""), item["wave"], list(item.get("data", [])) if not isinstance(item.get("data"), str) else item["data"].split()))
        else:
            rows.append(("", "", []))
    return rows


def expand(wave):
    """One entry per cycle: (char, starts_new) where '.' repeats the previous character."""
    cells, last = [], "x"
    for ch in wave:
        if ch == ".":
            cells.append((last, False))
        else:
            cells.append((ch, True))
            if ch != "|":
                last = ch
    return cells


def level(ch):
    return {"0": 0, "l": 0, "L": 0, "1": 1, "h": 1, "H": 1}.get(ch)


def render(source):
    rows = flatten(source.get("signal", []))
    cycles = max((len(w) for _, w, _ in rows), default=1)
    width = LABEL_W + cycles * CYCLE + 20
    foot = source.get("foot", {}).get("text", "")
    foot_lines = foot.split("\n") if foot else []
    height = TOP + len(rows) * ROW + 20 + 16 * len(foot_lines)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
           'font-family="Helvetica, Arial, sans-serif" font-size="12">',
           f'<rect width="100%" height="100%" fill="#ffffff"/>',
           f'<text x="12" y="22" font-size="14" font-weight="bold">{escape(source.get("head", {}).get("text", ""))}</text>']
    for c in range(cycles + 1):
        x = LABEL_W + c * CYCLE
        out.append(f'<line x1="{x}" y1="{TOP - 12}" x2="{x}" y2="{TOP + len(rows) * ROW}" stroke="#eeeeee"/>')
        if c < cycles:
            out.append(f'<text x="{x + CYCLE / 2}" y="{TOP - 16}" font-size="9" fill="#999" text-anchor="middle">{c}</text>')
    for r, (name, wave, data) in enumerate(rows):
        y0 = TOP + r * ROW + 5
        hi, lo, mid = y0, y0 + ROW - 10, y0 + (ROW - 10) / 2
        out.append(f'<text x="{LABEL_W - 8}" y="{mid + 4}" text-anchor="end">{escape(name)}</text>')
        cells = expand(wave)
        data_index = 0
        prev_level = None
        c = 0
        while c < len(cells):
            ch, new = cells[c]
            x = LABEL_W + c * CYCLE
            if ch in "pPnN":
                rise_first = ch in "pP"
                a, b = (lo, hi) if rise_first else (hi, lo)
                out.append(f'<polyline points="{x},{a} {x},{b} {x + CYCLE / 2},{b} {x + CYCLE / 2},{a} {x + CYCLE},{a}" '
                           'fill="none" stroke="#000" stroke-width="1.3"/>')
                if ch in "PN":
                    out.append(f'<path d="M{x - 4},{(hi + lo) / 2 + 3} l4,-6 l4,6" fill="none" stroke="#000"/>')
                prev_level = None
                c += 1
                continue
            if ch == "|":
                out.append(f'<path d="M{x + CYCLE / 2 - 4},{lo + 3} l8,-{ROW - 4}" stroke="#666" stroke-width="2"/>')
                c += 1
                continue
            lv = level(ch)
            if lv is not None:
                y = hi if lv else lo
                if prev_level is not None and prev_level != lv:
                    out.append(f'<line x1="{x}" y1="{hi}" x2="{x}" y2="{lo}" stroke="#000" stroke-width="1.3"/>')
                out.append(f'<line x1="{x}" y1="{y}" x2="{x + CYCLE}" y2="{y}" stroke="#000" stroke-width="1.3"/>')
                prev_level = lv
                c += 1
                continue
            prev_level = None
            # data, x or z: span consecutive cells of the same segment
            end = c + 1
            while end < len(cells) and not cells[end][1]:
                end += 1
            x2 = LABEL_W + end * CYCLE
            if ch == "z":
                out.append(f'<line x1="{x}" y1="{mid}" x2="{x2}" y2="{mid}" stroke="#1565c0" stroke-width="1.3"/>')
            else:
                fill = "#dddddd" if ch == "x" else FILL.get(ch, "#ffffff")
                pts = f"{x + 3},{hi} {x2 - 3},{hi} {x2},{mid} {x2 - 3},{lo} {x + 3},{lo} {x},{mid}"
                out.append(f'<polygon points="{pts}" fill="{fill}" stroke="#000" stroke-width="1.1"/>')
                if ch != "x" and data_index < len(data):
                    label = str(data[data_index])
                    data_index += 1
                    out.append(f'<text x="{(x + x2) / 2}" y="{mid + 4}" text-anchor="middle" font-size="10.5">{escape(label)}</text>')
            c = end
    for i, line in enumerate(foot_lines):
        out.append(f'<text x="12" y="{TOP + len(rows) * ROW + 22 + 16 * i}" font-size="11.5" fill="#333">{escape(line)}</text>')
    out.append("</svg>")
    return "\n".join(out) + "\n"


def main():
    source = json.loads(open(sys.argv[1], encoding="utf-8").read())
    open(sys.argv[2], "w", encoding="utf-8", newline="\n").write(render(source))


if __name__ == "__main__":
    main()
