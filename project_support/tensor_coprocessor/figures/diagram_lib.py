"""Small block-diagram writer: one list of boxes and orthogonal edges gives an SVG and an editable draw.io file.

Used by generate_microarch_diagrams.py. Boxes are placed by hand; edges leave and enter a named side of a box
("l", "r", "t", "b") at a fraction of that side and are routed with at most three orthogonal segments.
"""

from html import escape

STYLES = {  # fill, stroke, dashed, rounded
    "base": ("#dae8fc", "#6c8ebf", False, True),
    "opt": ("#ffe6cc", "#d79b00", True, True),
    "ext": ("#f5f5f5", "#666666", False, True),
    "reg": ("#fff2cc", "#d6b656", False, False),
    "icg": ("#e1d5e7", "#9673a6", False, False),
    "ctrl": ("#e8f5e9", "#2e7d32", False, True),
    "note": ("#ffffff", "#999999", True, False),
    "dom_host": ("none", "#616161", True, False),
    "dom_tensor": ("none", "#1565c0", True, False),
    "dom_apb": ("none", "#8e24aa", True, False),
    "dom_aon": ("none", "#2e7d32", True, False),
}
EDGE_STYLES = {  # colour, dashed
    "data": ("#333333", False),
    "ctrl": ("#2e7d32", True),
    "clk": ("#8e24aa", True),
    "power": ("#d79b00", True),
}


class Diagram:
    def __init__(self, ident, title, width, height):
        self.ident, self.title, self.width, self.height = ident, title, width, height
        self.boxes, self.edges = [], []
        self.by_id = {}

    def box(self, ident, lines, x, y, w, h, style="base", top=False):
        entry = (ident, list(lines), x, y, w, h, style, top)
        self.boxes.append(entry)
        self.by_id[ident] = entry

    def edge(self, src, dst, label="", ss="r", ds="l", kind="data", sp=0.5, dp=0.5):
        self.edges.append((src, dst, label, ss, ds, kind, sp, dp))

    # ---------------------------------------------------------------------------------------------- geometry
    def anchor(self, ident, side, frac):
        _, _, x, y, w, h, _, _ = self.by_id[ident]
        return {"l": (x, y + h * frac), "r": (x + w, y + h * frac),
                "t": (x + w * frac, y), "b": (x + w * frac, y + h)}[side]

    def route(self, edge):
        src, dst, _, ss, ds, _, sp, dp = edge
        x1, y1 = self.anchor(src, ss, sp)
        x2, y2 = self.anchor(dst, ds, dp)
        horizontal = {"l", "r"}
        if ss == ds:  # U-turn: leave and come back on the same side
            off = {"l": (-22, 0), "r": (22, 0), "t": (0, -22), "b": (0, 22)}[ss]
            if ss in horizontal:
                xo = min(x1, x2) + off[0] if ss == "l" else max(x1, x2) + off[0]
                return [(x1, y1), (xo, y1), (xo, y2), (x2, y2)]
            yo = min(y1, y2) + off[1] if ss == "t" else max(y1, y2) + off[1]
            return [(x1, y1), (x1, yo), (x2, yo), (x2, y2)]
        if ss in horizontal and ds in horizontal:
            mx = (x1 + x2) / 2
            return [(x1, y1), (mx, y1), (mx, y2), (x2, y2)]
        if ss not in horizontal and ds not in horizontal:
            my = (y1 + y2) / 2
            return [(x1, y1), (x1, my), (x2, my), (x2, y2)]
        if ss in horizontal:
            return [(x1, y1), (x2, y1), (x2, y2)]
        return [(x1, y1), (x1, y2), (x2, y2)]

    # ---------------------------------------------------------------------------------------------- SVG
    def svg(self):
        out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.width} {self.height}" width="{self.width}" '
               f'height="{self.height}" font-family="Arial, Helvetica, sans-serif" font-size="12">',
               '<defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
               'orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="context-stroke"/></marker></defs>',
               f'<rect width="{self.width}" height="{self.height}" fill="#ffffff"/>',
               f'<text x="20" y="28" font-size="16" font-weight="bold">{escape(self.title)}</text>']
        for ident, lines, x, y, w, h, style, top in self.boxes:
            fill, stroke, dashed, rounded = STYLES[style]
            dash = ' stroke-dasharray="6 4"' if dashed else ""
            out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{6 if rounded else 0}" fill="{fill}" '
                       f'stroke="{stroke}" stroke-width="{2 if top else 1.4}"{dash}/>')
            if top:
                for i, line in enumerate(lines):
                    out.append(f'<text x="{x + 8}" y="{y + 16 + 15 * i}" font-weight="bold" fill="{stroke}">{escape(line)}</text>')
                continue
            if style == "note":
                for i, line in enumerate(lines):
                    out.append(f'<text x="{x + 8}" y="{y + 18 + 15 * i}"{" font-weight=\"bold\"" if i == 0 else ""}>{escape(line)}</text>')
                continue
            start = y + h / 2 - (len(lines) - 1) * 7.5 + 4
            for i, line in enumerate(lines):
                weight = ' font-weight="bold"' if i == 0 else ' font-size="11"'
                out.append(f'<text x="{x + w / 2}" y="{start + 15 * i:.1f}" text-anchor="middle"{weight}>{escape(line)}</text>')
        for edge in self.edges:
            label, kind = edge[2], edge[5]
            colour, dashed = EDGE_STYLES[kind]
            points = self.route(edge)
            path = " ".join(f"{x:.0f},{y:.0f}" for x, y in points)
            dash = ' stroke-dasharray="5 4"' if dashed else ""
            out.append(f'<polyline points="{path}" fill="none" stroke="{colour}" stroke-width="1.5"{dash} marker-end="url(#arr)"/>')
            if label:
                seg = max(zip(points, points[1:]), key=lambda s: abs(s[0][0] - s[1][0]) + abs(s[0][1] - s[1][1]))
                lx, ly = (seg[0][0] + seg[1][0]) / 2, (seg[0][1] + seg[1][1]) / 2
                vertical = abs(seg[0][0] - seg[1][0]) < 1
                attrs = f'x="{lx + (5 if vertical else 0):.0f}" y="{ly - (0 if vertical else 5):.0f}"'
                anchor = "start" if vertical else "middle"
                out.append(f'<text {attrs} font-size="10.5" text-anchor="{anchor}" fill="{colour}" '
                           f'stroke="#ffffff" stroke-width="3" paint-order="stroke">{escape(label)}</text>')
        out.append("</svg>")
        return "\n".join(out) + "\n"

    # ---------------------------------------------------------------------------------------------- draw.io
    def drawio(self):
        cells = ['<mxCell id="0"/>', '<mxCell id="1" parent="0"/>']
        for ident, lines, x, y, w, h, style, top in self.boxes:
            fill, stroke, dashed, rounded = STYLES[style]
            value = "&#xa;".join(escape(line) for line in lines)
            css = (f"rounded={1 if rounded else 0};whiteSpace=wrap;html=1;fillColor={fill};strokeColor={stroke};"
                   f"{'dashed=1;' if dashed else ''}"
                   f"{'verticalAlign=top;align=left;spacingLeft=6;fontStyle=1;' if top else ''}"
                   f"{'align=left;verticalAlign=top;spacingLeft=6;' if style == 'note' else ''}")
            cells.append(f'<mxCell id="{ident}" value="{value}" style="{css}" vertex="1" parent="1">'
                         f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
        side = {"l": (0, None), "r": (1, None), "t": (None, 0), "b": (None, 1)}
        for i, (src, dst, label, ss, ds, kind, sp, dp) in enumerate(self.edges):
            colour, dashed = EDGE_STYLES[kind]
            ex, ey = side[ss]
            nx, ny = side[ds]
            ex = sp if ex is None else ex
            ey = sp if ey is None else ey
            nx = dp if nx is None else nx
            ny = dp if ny is None else ny
            css = (f"edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;endArrow=classic;strokeColor={colour};"
                   f"{'dashed=1;' if dashed else ''}exitX={ex};exitY={ey};exitDx=0;exitDy=0;entryX={nx};entryY={ny};entryDx=0;entryDy=0;")
            cells.append(f'<mxCell id="e{i}" value="{escape(label)}" style="{css}" edge="1" parent="1" source="{src}" '
                         f'target="{dst}"><mxGeometry relative="1" as="geometry"/></mxCell>')
        body = "\n        ".join(cells)
        return (f'<mxfile host="app.diagrams.net">\n  <diagram id="{self.ident}" name="{escape(self.title)}">\n'
                f'    <mxGraphModel dx="{self.width}" dy="{self.height}" grid="1" gridSize="10" guides="1" tooltips="1" '
                f'connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="{self.width}" pageHeight="{self.height}" '
                'math="0" shadow="0">\n      <root>\n        ' + body + "\n      </root>\n    </mxGraphModel>\n  </diagram>\n</mxfile>\n")
