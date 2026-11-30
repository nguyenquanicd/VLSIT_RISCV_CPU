"""Generate the sizing tables of the scalable-configuration companion (section 11) from the profiles.

Usage: python scripts/generate_sizing_tables.py          rewrites the block between the markers in the companion
       python scripts/generate_sizing_tables.py --check  exits 1 when the companion differs from the profiles

The numbers come from project_support/tensor_coprocessor/tcop_sizing.py, so the spec cannot drift from the code.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "project_support/tensor_coprocessor"))
import tcop_sizing as z  # noqa: E402

COMPANION = ROOT / "doc/tensor_coprocessor/TENSOR_COPROCESSOR_SCALABLE_CONFIG.md"
PROFILES = ROOT / "doc/tensor_coprocessor/profiles"
BEGIN, END = "<!-- SIZING-TABLES:BEGIN -->", "<!-- SIZING-TABLES:END -->"
NAMES = [("S", "tcop_tier_s"), ("M", "tcop_tier_m"), ("L", "tcop_tier_l"), ("X", "tcop_tier_x"),
         ("S-1G", "tcop_tier_s_1ghz"), ("M-1G", "tcop_tier_m_1ghz"), ("L-1G", "tcop_tier_l_1ghz"), ("X-1G", "tcop_tier_x_1ghz")]
# Scaling examples: (name, base tier, rows, columns, arrays, target MHz, DC margin %).
EXAMPLES = [("E1", "m", 12, 12, 1, 800, 30), ("E2", "m", 24, 24, 6, 1000, 30), ("E3", "m", 64, 64, 4, 1000, 30),
            ("E4", "m", 32, 32, 16, 1500, 30), ("E5", "s", 16, 16, 2, 1000, 30)]


def kib(value):
    return f"{value / 1024:,.3f}".rstrip("0").rstrip(".") if value else "0"


def load(stem):
    return json.loads((PROFILES / f"{stem}.json").read_text(encoding="utf-8"))


def rows(profiles):
    out = []
    out.append("**Table 11-1. Throughput (ideal peak at the profile clock).**\n")
    out.append("| Profile | R x C x A | MACs per cycle | MHz | INT8 TOPS | BF16/FP16 TFLOPS | FP rate C/L | AXI GB/s | Decode TOPS, raw weights | Decode TOPS, table stream |")
    out.append("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for name, p in profiles:
        fp = f"{z.peak_tops(p, 'fp'):.3f}" if p["data_precision"] else "none"
        table = f"{z.decode_tops(p, 'table'):.3f}" if p["wdec_mode"] == 2 else "n/a"
        out.append(f"| {name} | {p['mac_row']} x {p['mac_col']} x {p['array_count']} | {z.macs_per_cycle(p):,} | {p['target_freq_mhz']} | "
                   f"{z.peak_tops(p):.3f} | {fp} | {z.fp_rate(p) if p['data_precision'] else 'n/a'} | {z.bandwidth_gbps(p):.1f} | {z.decode_tops(p):.3f} | {table} |")
    out.append("")
    out.append("**Table 11-2. SRAM (MEM-001 minimum by the HDS 10.5 worksheet, KiB) and PE state.**\n")
    out.append("| Profile | Tile Mt x Nt, Kt | GEMM | Attention | Softmax | LayerNorm (plan) | Largest + descriptors = minimum | Configured | Headroom | PE accumulators |")
    out.append("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for name, p in profiles:
        b = z.sram_breakdown(p)
        t = b["mode_totals"]
        mt, nt = z.tile_shape(p)
        out.append(f"| {name} | {mt} x {nt}, {p['tile_k']} | {kib(t.get('gemm', 0))} | {kib(t.get('attention', 0))} | {kib(t.get('softmax', 0))} | "
                   f"{kib(t.get('layernorm', 0))} ({p['ln_row_plan']}) | {kib(b['min_bytes'])} | {kib(p['sram_bytes'])} | "
                   f"{kib(p['sram_bytes'] - b['min_bytes'])} | {z.pe_state_kib(p):,.1f} |")
    out.append("")
    out.append("**Table 11-3. Pipeline (register ranks, latency and cost).**\n")
    out.append("| Profile | Depths in/mul/drain/epi/post/mem/xbar/ctrl | Total ranks | First result (cycles) | First result (ns) | Start (cycles) | Tile efficiency, no overlap | FP L / C | Added flip-flops (k) | Added area (mm2) |")
    out.append("|---|---|---:|---:|---:|---:|---:|---|---:|---:|")
    for name, p in profiles:
        pl = z.pipeline(p)
        d = pl["depths"]
        vector = "/".join(str(d[k]) for k in ("input", "mul", "drain", "epilogue", "post", "mem", "xbar", "ctrl"))
        out.append(f"| {name} | {vector} | {pl['depth_total']} | {pl['first_result_cycles']} | {pl['first_result_ns']:.0f} | {pl['start_cycles']} | "
                   f"{pl['efficiency_unoverlapped']:.1%} | {p['fp_acc_loop_stages']} / {p['fp_acc_contexts']} | {pl['added_flops'] / 1000:,.1f} | {pl['added_area_mm2']:.2f} |")
    return out


def examples():
    out = ["**Table 11-4. Scaling examples derived by `scale_profile` from a base tier and a target clock (SS, DC margin 30 %).**\n",
           "| Example | Base | R x C x A (grid) | MHz | Tensor clock, carry-save | FP L = C | Depths in/mul/drain/epi/post/mem/xbar/ctrl | SRAM minimum, configured (KiB) | INT8 TOPS | FP TFLOPS | First result (ns) |",
           "|---|---|---|---:|---|---:|---|---|---:|---:|---:|"]
    for name, base, r, c, a, mhz, margin in EXAMPLES:
        p = z.scale_profile(load(f"tcop_tier_{base}"), name, r, c, a, mhz, margin)
        pl = z.pipeline(p)
        d = pl["depths"]
        vector = "/".join(str(d[k]) for k in ("input", "mul", "drain", "epilogue", "post", "mem", "xbar", "ctrl"))
        fp = f"{z.peak_tops(p, 'fp'):.3f}" if p["data_precision"] else "none"
        out.append(f"| {name} | {base.upper()} | {r} x {c} x {a} ({p['array_grid_m']}x{a // p['array_grid_m']}) | {mhz} | "
                   f"{'async' if p['clk_tensor_async'] else 'host'}, {'yes' if p['acc_cs'] else 'no'} | "
                   f"{p['fp_acc_loop_stages'] if p['data_precision'] else 'none'} | {vector} | {kib(z.sram_min_bytes(p))}, {kib(p['sram_bytes'])} | "
                   f"{z.peak_tops(p):.3f} | {fp} | {pl['first_result_ns']:.0f} |")
    return out


def render():
    profiles = [(name, load(stem)) for name, stem in NAMES]
    return "\n".join([BEGIN, ""] + rows(profiles) + [""] + examples() + ["", END])


def main():
    text = COMPANION.read_bytes().decode("utf-8")
    crlf = "\r\n" in text
    text = text.replace("\r\n", "\n")
    start, end = text.index(BEGIN), text.index(END) + len(END)
    new = text[:start] + render() + text[end:]
    if "--check" in sys.argv:
        sys.exit(0 if new == text else 1)
    COMPANION.write_bytes((new.replace("\n", "\r\n") if crlf else new).encode("utf-8"))
    print("sizing tables written")


if __name__ == "__main__":
    main()
