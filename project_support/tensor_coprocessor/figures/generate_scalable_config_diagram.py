"""Write the scalable-configuration block diagram as draw.io and SVG from one block list.

Run from the repository root:
    python project_support/tensor_coprocessor/figures/generate_scalable_config_diagram.py
The outputs are doc/tensor_coprocessor/figures/tensor_copro_scalable_config.{drawio,svg}.
"""

from html import escape
from pathlib import Path

OUT = Path(__file__).resolve().parents[3] / "doc/tensor_coprocessor/figures"
STYLES = {  # fill, stroke, dash
    "base": ("#dae8fc", "#6c8ebf", False),
    "opt": ("#ffe6cc", "#d79b00", True),
    "ext": ("#f5f5f5", "#666666", False),
    "aon": ("none", "#2e7d32", True),
    "sw": ("none", "#8e24aa", True),
    "frame": ("none", "#333333", False),
}
# id, label lines, x, y, w, h, style, label-at-top
BLOCKS = [
    ("frame", ["m_tensor_copro (one core; the build profile selects every optional block)"], 200, 50, 1180, 740, "frame", True),
    ("aon", ["Always-on domain PD-AON (clock never gated while work is pending)"], 215, 75, 310, 340, "aon", True),
    ("mem", ["m_mem_path (units clock-gated when idle)"], 215, 430, 560, 340, "sw", True),
    ("cmp", ["Compute (per-array switchable domains PD-ARR[i])"], 800, 75, 570, 695, "sw", True),
    ("host", ["CVA6 host", "CV-X-IF issue/commit/result"], 20, 100, 160, 70, "ext", False),
    ("apb", ["APB manager", "(mode 2 only)"], 20, 210, 160, 60, "ext", False),
    ("soc", ["SoC power controller", "Q-Channel (IF-007)"], 20, 310, 160, 70, "ext", False),
    ("dram", ["External memory", "AXI4 (IF-003)"], 20, 560, 160, 70, "ext", False),
    ("adapter", ["m_cvxif_adapter", "queue, scoreboard, dispatch"], 235, 110, 270, 80, "base", False),
    ("csr", ["m_csr", "APB regs + cap/pwr regs (v1.2)"], 235, 215, 270, 60, "base", False),
    ("pwr", ["m_pwr_ctrl (new, optional)", "idle policy, wake, Q-Channel"], 235, 300, 270, 80, "opt", False),
    ("rd", ["AXI read DMA", "descriptor + tensor reads"], 235, 470, 160, 70, "base", False),
    ("stage", ["Descriptor staging", "896-byte banks"], 415, 470, 160, 70, "base", False),
    ("wr", ["AXI write DMA", "tensor writes + B tracking"], 595, 470, 160, 70, "base", False),
    ("wdec", ["m_wdec (new, optional)", "weight decoder PARA_WDEC_MODE"], 235, 570, 200, 80, "opt", False),
    ("sram", ["MEM-001 SRAM banks", "bank sleep (new, optional)"], 455, 570, 300, 80, "base", False),
    ("sched", ["Tile scheduler", "tiles to arrays, one active command"], 820, 110, 530, 70, "base", False),
    ("a0", ["m_pe_array 0", "ROW x COL PEs", "clock gate, operand isolation"], 820, 210, 170, 120, "base", False),
    ("a1", ["m_pe_array 1", "ROW x COL PEs", "clock gate, operand isolation"], 1010, 210, 170, 120, "base", False),
    ("an", ["m_pe_array N-1", "ROW x COL PEs", "(PARA_ARRAY_COUNT)"], 1200, 210, 150, 120, "base", False),
    ("acc", ["m_accum", "accumulator, bias"], 820, 370, 530, 70, "base", False),
    ("ew", ["m_elemwise", "scale, activation, residual"], 820, 470, 250, 70, "base", False),
    ("red", ["m_reduce", "softmax, norm, argmax"], 1100, 470, 250, 70, "base", False),
    ("legend", ["Blue: block in the HDS.  Orange dashed: new optional block of this companion.",
                "Grey: external.  Green/purple dashed frames: power and clock-gating scope (inferred, not a netlist)."],
     820, 640, 530, 100, "ext", False),
]
EDGES = [
    ("host", "adapter", "CV-X-IF"), ("apb", "csr", "APB4"), ("soc", "pwr", "Q-Channel"),
    ("csr", "pwr", ""), ("adapter", "stage", ""), ("adapter", "sched", "dispatch"),
    ("dram", "rd", "AXI R"), ("wr", "dram", "AXI W"),
    ("rd", "wdec", ""), ("wdec", "sram", ""), ("stage", "sram", ""), ("sram", "wr", ""),
    ("sram", "a0", "operands"), ("sched", "a0", ""), ("a0", "acc", ""), ("a1", "acc", ""), ("an", "acc", ""),
    ("acc", "ew", ""), ("ew", "red", ""),
]
POWER_EDGES = [("pwr", "a0", "clock and power enables")]
BY_ID = {b[0]: b for b in BLOCKS}


def center(block):
    return block[2] + block[4] / 2, block[3] + block[5] / 2


def clip(block, toward):
    cx, cy = center(block)
    dx, dy = toward[0] - cx, toward[1] - cy
    half_w, half_h = block[4] / 2, block[5] / 2
    scale = min(half_w / abs(dx) if dx else 1e9, half_h / abs(dy) if dy else 1e9)
    return cx + dx * scale, cy + dy * scale


def segment(src, dst):
    a, b = BY_ID[src], BY_ID[dst]
    return clip(a, center(b)), clip(b, center(a))


def svg():
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1400 820" width="1400" height="820" '
             'font-family="Arial, Helvetica, sans-serif" font-size="12">',
             '<defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
             'orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="#333"/></marker></defs>',
             '<rect width="1400" height="820" fill="#ffffff"/>',
             '<text x="20" y="30" font-size="16" font-weight="bold">Tensor coprocessor: one configurable core, '
             'internal structure with optional performance and low-power blocks</text>']
    for block in BLOCKS:
        _, lines, x, y, w, h, style, top = block
        fill, stroke, dash = STYLES[style]
        parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{0 if style in ("frame", "aon", "sw") else 6}" '
                     f'fill="{fill}" stroke="{stroke}" stroke-width="{2 if top else 1.5}"'
                     f'{" stroke-dasharray=\"6 4\"" if dash else ""}/>')
        start = y + 16 if top else y + h / 2 - (len(lines) - 1) * 8 + 4
        for index, line in enumerate(lines):
            weight = ' font-weight="bold"' if index == 0 or top else ""
            anchor = ' text-anchor="start"' if top else ' text-anchor="middle"'
            tx = x + 8 if top else x + w / 2
            parts.append(f'<text x="{tx}" y="{start + 16 * index}"{anchor}{weight}>{escape(line)}</text>')
    for src, dst, label in EDGES + POWER_EDGES:
        (x1, y1), (x2, y2) = segment(src, dst)
        power = (src, dst, label) in POWER_EDGES
        colour = "#d79b00" if power else "#333333"
        extra = ' stroke-dasharray="6 4"' if power else ""
        parts.append(f'<line x1="{x1:.0f}" y1="{y1:.0f}" x2="{x2:.0f}" y2="{y2:.0f}" stroke="{colour}" '
                     f'stroke-width="1.5"{extra} marker-end="url(#arr)"/>')
        if label:
            parts.append(f'<text x="{(x1 + x2) / 2:.0f}" y="{(y1 + y2) / 2 - 4:.0f}" font-size="11" '
                         f'text-anchor="middle" fill="#444">{escape(label)}</text>')
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def drawio():
    cells = ['<mxCell id="0"/>', '<mxCell id="1" parent="0"/>']
    for block in BLOCKS:
        ident, lines, x, y, w, h, style, top = block
        fill, stroke, dash = STYLES[style]
        value = escape("&#xa;".join(lines)).replace("&amp;#xa;", "&#xa;")
        css = (f"rounded={0 if style in ('frame', 'aon', 'sw') else 1};whiteSpace=wrap;html=1;fillColor={fill};"
               f"strokeColor={stroke};{'dashed=1;' if dash else ''}{'verticalAlign=top;align=left;spacingLeft=6;fontStyle=1;' if top else ''}")
        cells.append(f'<mxCell id="{ident}" value="{value}" style="{css}" vertex="1" parent="1">'
                     f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
    for index, (src, dst, label) in enumerate(EDGES + POWER_EDGES):
        power = (src, dst, label) in POWER_EDGES
        css = "endArrow=classic;html=1;" + ("dashed=1;strokeColor=#d79b00;" if power else "")
        cells.append(f'<mxCell id="e{index}" value="{escape(label)}" style="{css}" edge="1" parent="1" '
                     f'source="{src}" target="{dst}"><mxGeometry relative="1" as="geometry"/></mxCell>')
    body = "\n        ".join(cells)
    return ('<mxfile host="app.diagrams.net">\n  <diagram id="scalable_config" name="Scalable configuration">\n'
            '    <mxGraphModel dx="1400" dy="900" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" '
            'fold="1" page="1" pageScale="1" pageWidth="1400" pageHeight="820" math="0" shadow="0">\n      <root>\n        '
            + body + "\n      </root>\n    </mxGraphModel>\n  </diagram>\n</mxfile>\n")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "tensor_copro_scalable_config.svg").write_text(svg(), encoding="utf-8", newline="\n")
    (OUT / "tensor_copro_scalable_config.drawio").write_text(drawio(), encoding="utf-8", newline="\n")
    print("wrote", OUT)
