"""Draws figures/stages_needed.svg from data/timing_model.json (run timing_model.py first)."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
data = json.load(open(os.path.join(HERE, "..", "data", "timing_model.json"), encoding="utf-8"))

scenarios = list(data["budget"].keys())            # "f/margin"
paths = [p for p in data["paths"] if p["key"] in data["stages"]]
short = {
    "int8_mac_tree": "INT8 PE product tree (carry-save)",
    "int8_mac_full": "INT8 PE product with adder",
    "int8_sparse_tree": "INT8 sparse pair product",
    "operand_unpack": "BF16/FP16 operand unpack",
    "int8_acc_cpa": "INT8 accumulator loop (adder)",
    "int8_acc_cs": "INT8 accumulator loop (carry-save)",
    "int8_drain_cpa": "INT8 drain adder and column mux",
    "fp_product": "BF16/FP16 exact product",
    "fp32_acc_loop": "FP32 ordered loop, serial",
    "fp32_acc_loop_opt": "FP32 ordered loop, dual path",
    "fp32_fma_full": "FP32 FMA (exp, rsqrt lanes)",
    "int8_requant": "INT8 requant epilogue",
    "fp_epilogue": "FP epilogue",
    "addr64": "64-bit address and span",
    "range_check": "descriptor M*N*K and bound",
    "arb8": "SRAM bank arbiter (8)",
}
cell_w, cell_h, left, top = 62, 24, 340, 74
width = left + cell_w * len(scenarios) + 20
height = top + cell_h * len(paths) + 60

def color(n):
    if n == 0:
        return "#b3261e", "#ffffff"        # does not fit one cycle, cannot be split
    if n == 1:
        return "#d9efd9", "#1b1b1b"
    if n == 2:
        return "#f6efb5", "#1b1b1b"
    if n <= 4:
        return "#f7cf9a", "#1b1b1b"
    return "#ee9a8d", "#1b1b1b"

out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" font-family="Segoe UI, Arial, sans-serif" font-size="12">',
       f'<rect width="{width}" height="{height}" fill="#ffffff"/>',
       f'<text x="12" y="22" font-size="15" font-weight="600">Pipeline stages needed per datapath path (DC view, SS 125 C, cell 40.4 ps)</text>',
       '<text x="12" y="40" fill="#555">1 = fits one cycle. Columns: clock in GHz / DC clock margin. 0 (red) = a loop that cannot be split and does not fit.</text>']
for j, key in enumerate(scenarios):
    freq, margin = key.split("/")
    x = left + j * cell_w
    out.append(f'<text x="{x + cell_w / 2}" y="{top - 24}" text-anchor="middle" font-weight="600">{freq} GHz</text>')
    out.append(f'<text x="{x + cell_w / 2}" y="{top - 8}" text-anchor="middle" fill="#555">m {margin}</text>')
for i, p in enumerate(paths):
    y = top + i * cell_h
    out.append(f'<text x="{left - 8}" y="{y + 16}" text-anchor="end">{short.get(p["key"], p["key"])}  ({p["delay_ns"]:.2f} ns)</text>')
    for j, n in enumerate(data["stages"][p["key"]]):
        fill, ink = color(n)
        x = left + j * cell_w
        out.append(f'<rect x="{x}" y="{y}" width="{cell_w - 2}" height="{cell_h - 2}" fill="{fill}"/>')
        out.append(f'<text x="{x + cell_w / 2 - 1}" y="{y + 16}" text-anchor="middle" fill="{ink}">{n}</text>')
y = top + len(paths) * cell_h + 22
out.append(f'<text x="12" y="{y}" fill="#555">Each stage fills 90 % of the logic budget. Delays are first-order estimates from measured unit delays, not synthesis results.</text>')
out.append("</svg>")
os.makedirs(os.path.join(HERE, "..", "figures"), exist_ok=True)
open(os.path.join(HERE, "..", "figures", "stages_needed.svg"), "w", encoding="utf-8").write("\n".join(out))
print("figure written")
