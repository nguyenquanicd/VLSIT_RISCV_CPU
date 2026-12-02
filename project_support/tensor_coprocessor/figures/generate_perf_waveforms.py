"""Performance and clock-gating waveforms of the 1 GHz microarchitecture companion (WP-1 to WP-6).

Run from the repository root:
    python project_support/tensor_coprocessor/figures/generate_perf_waveforms.py
Writes doc/tensor_coprocessor/figures/wp0N_*.json (WaveJSON) and .svg. The waves are built from the tier M 1 GHz profile
(ranks, L, C) and from tcop_sizing.latency_budget, so they change when the profile changes. They are illustrative
cycle sequences of the specified behaviour, not simulation output.
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import tcop_sizing  # noqa: E402
from wavejson_svg import render  # noqa: E402

OUT = ROOT / "doc/tensor_coprocessor/figures"
PROFILES = ROOT / "doc/tensor_coprocessor/profiles"
M1G = json.loads((PROFILES / "tcop_tier_m_1ghz.json").read_text(encoding="utf-8"))
M286 = json.loads((PROFILES / "tcop_tier_m.json").read_text(encoding="utf-8"))


def clock(n):
    return "p" + "." * (n - 1)


def levels(n, active):
    raw = "".join("1" if c in active else "0" for c in range(n))
    return compress(raw)


def compress(raw):
    out, last = [], None
    for ch in raw:
        out.append("." if ch == last and ch in "01" else ch)
        last = ch
    return "".join(out)


def gated(n, active):
    """Gated clock: a pulse in every enabled cycle, low otherwise."""
    return "".join("p" if c in active else "0" for c in range(n))


def data(n, labels):
    """labels: dict cycle -> label; consecutive equal labels form one segment; empty cycles are 'x'."""
    wave, names, last = [], [], object()
    for c in range(n):
        label = labels.get(c)
        if label is None:
            wave.append("." if last is None else "x")
            last = None
        elif label == last:
            wave.append(".")
        else:
            wave.append("=")
            names.append(label)
            last = label
    return "".join(wave), names


def sig(name, wave, names=None):
    item = {"name": name, "wave": wave}
    if names:
        item["data"] = names
    return item


def wp1():
    n, mul = 20, M1G["pipe_depth_mul"]
    valid = [2, 3, 4, 5, 6, 7, 10, 11, 12]
    ops = {c: f"a{i}b{i}" for i, c in enumerate(valid)}
    rank = [{c + k: f"p{i}" for i, c in enumerate(valid)} for k in range(1, mul + 1)]
    acc = {c + mul + 1: f"acc+p{i}" for i, c in enumerate(valid)}
    signals = [sig("clk (1 GHz)", clock(n)), sig("v_in", levels(n, set(valid)))]
    w, d = data(n, ops)
    signals += [sig("operands A, B", w, d), sig("gclk_op (L2/L3)", gated(n, set(valid)))]
    for k in range(mul):
        w, d = data(n, rank[k])
        signals += [sig(f"mul rank {k + 1}", w, d), sig(f"gclk_rank{k + 1}", gated(n, set(rank[k])))]
    w, d = data(n, acc)
    signals += [sig("ACC update", w, d), sig("gclk_acc", gated(n, set(acc)))]
    return {"head": {"text": f"WP-1 INT8 PE pipeline, tier M 1 GHz (mul ranks {mul}): one MAC per cycle, ranks clocked only on load"},
            "signal": signals,
            "foot": {"text": f"Throughput: one MAC per PE per cycle in cycles 2-7 and 10-12. Latency operand to accumulator: {mul + 1} cycles.\n"
                             "The bubble in cycles 8-9 and the idle tail give no clock edge to any rank: L2 enables are the registered valid of the rank before."}}


def wp2():
    n, L = 24, M1G["fp_acc_loop_stages"]
    contexts = M1G["fp_acc_contexts"]
    issue4 = {}
    for k in range(4):
        for c in range(contexts):
            issue4[1 + k * contexts + c] = f"c{c} k{k}"
    out4 = {cy + L: lab for cy, lab in issue4.items()}
    issue1 = {1 + k * L: f"k{k}" for k in range(4)}
    out1 = {cy + L: lab for cy, lab in issue1.items()}
    w1, d1 = data(n, issue4)
    w2, d2 = data(n, out4)
    w3, d3 = data(n, issue1)
    w4, d4 = data(n, out1)
    return {"head": {"text": f"WP-2 FP32 ordered accumulate, loop L = {L}: C = {contexts} interleaved contexts against C = 1"},
            "signal": [sig("clk (1 GHz)", clock(n)),
                       ["C = " + str(contexts), sig("FMA issue", w1, d1), sig("loop result", w2, d2),
                        sig("gclk loop rank 1", gated(n, {cy + 1 for cy in issue4}))],
                       ["C = 1", sig("FMA issue", w3, d3), sig("loop result", w4, d4),
                        sig("gclk loop rank 1", gated(n, {cy + 1 for cy in issue1}))]],
            "foot": {"text": f"C = {contexts}: 16 FMAs in 16 issue cycles (1.0 per cycle); each context issues its next k only when its previous sum returns.\n"
                             "C = 1: 4 FMAs in 16 cycles (0.25 per cycle). The order and rounding inside each context are those of DEC-068 in both cases."}}


def wp3():
    n = 24
    fill = {}
    comp = {}
    epi = {}
    wr = {}
    for t in range(4):
        for c in range(3):
            fill[1 + 4 * t + c] = f"T{t} A,B"
        for c in range(4):
            comp[4 + 4 * t + c] = f"T{t}"
        for c in range(2):
            epi[8 + 4 * t + c] = f"T{t}"
            wr[10 + 4 * t + c] = f"T{t}"
    w1, d1 = data(n, fill)
    w2, d2 = data(n, {c: ("ping" if (c - 1) // 4 % 2 == 0 else "pong") for c in fill})
    w3, d3 = data(n, comp)
    w4, d4 = data(n, epi)
    w5, d5 = data(n, wr)
    busy = set(comp)
    return {"head": {"text": "WP-3 GEMM tile pipeline, tier M 1 GHz, Kt = 128: double-buffered tiles keep the array busy (one period = 32 cycles)"},
            "signal": [sig("period (32 cycles)", clock(n)), sig("DMA read A, B tile", w1, d1), sig("buffer written", w2, d2),
                       sig("array compute", w3, d3), sig("drain + epilogue", w4, d4), sig("DMA write", w5, d5),
                       sig("array busy", levels(n, busy)), sig("gclk array (L1)", gated(n, busy)),
                       sig("gclk epilogue (L1)", gated(n, set(epi)))],
            "foot": {"text": "Fill of tile n+1 (3 periods) overlaps compute of tile n (4 periods), so the array is busy from period 4 to 19.\n"
                             "The 42-cycle first-result latency and the epilogue ranks run under the next tile; the epilogue clock runs only while it has results."}}


def wp4():
    ns_per_col = 50.0

    def row(profile, prefetched):
        lat = tcop_sizing.latency_budget(profile, 16, 16, 256, prefetched=prefetched)
        order = [("CDC", lat["cdc_in"]), ("desc", lat["descriptor"]), ("val", lat["validate"]),
                 ("operands", lat["first_operands"]), ("compute", lat["compute"]), ("write+B", lat["write"]),
                 ("CDC", lat["cdc_out"])]
        labels, t, prefix = {}, 0.0, ""
        for name, ns in order:
            if ns <= 0:
                continue
            start, end = round(t / ns_per_col), round((t + ns) / ns_per_col)
            if end <= start:
                prefix += name + "+"
                t += ns
                continue
            for c in range(start, end):
                labels[c] = prefix + name
            prefix = ""
            t += ns
        return labels, lat["total"]

    rows = [("M 1 GHz, no prefetch", M1G, False), ("M 1 GHz, LL-1 + LL-3", M1G, True), ("M 286 MHz, bring-up", M286, False)]
    built = [(name,) + row(p, pre) for name, p, pre in rows]
    n = max(max(lab) for _, lab, _ in built) + 2
    signals = [sig("time (50 ns per column)", clock(n))]
    for name, labels, total in built:
        w, d = data(n, labels)
        signals.append(sig(f"{name}: {total:.0f} ns", w, d))
    return {"head": {"text": "WP-4 Issue-to-result latency of GEMM 16 x 16 x 256 INT8 (AXI latency 100 ns), from tcop_sizing.latency_budget"},
            "signal": signals,
            "foot": {"text": "Memory round trips dominate a small command. The 1 GHz pipeline is deeper in cycles but shorter in time than the 286 MHz build.\n"
                             "Prefetching the descriptor and the first tile of a queued command (LL-1, LL-3) removes both AXI round trips from its latency."}}


def wp5():
    n = 26
    busy = set(range(4, 18))
    l1 = set(range(3, 22))   # enable one cycle before the first valid, held for the idle delay after the last
    compute = set(range(5, 17))
    signals = [sig("clk (root)", clock(n)), sig("command accepted", levels(n, {3})), sig("L1 EN array", levels(n, l1)),
               sig("gclk array", gated(n, l1)), sig("array busy", levels(n, busy)),
               sig("row_en grp 0 (M = 1)", levels(n, compute)), sig("row_en grp 1..3", levels(n, set())),
               sig("gclk row grp 0", gated(n, compute)), sig("gclk row grp 1..3", gated(n, set()))]
    w, d = data(n, {c: f"idle {c - 17}" for c in range(18, 22)})
    signals.append(sig("idle counter", w, d))
    return {"head": {"text": "WP-5 Clock gating at work: L1 unit wake and idle, L3 row groups during decode (M = 1, cg_group = 4, tier M)"},
            "signal": signals,
            "foot": {"text": "L1 EN rises one cycle before the first valid data and falls after the idle delay (4 cycles here, gate_delay x 16 in the CSR).\n"
                             "With M = 1 only row group 0 holds valid data: groups 1-3 (12 of 16 rows) receive no clock edge for the whole command."}}


def wp6():
    n = 22
    beats = {c: f"w{c - 2}" for c in range(2, 20)}
    lane = {9: "y0", 17: "y1"}
    w1, d1 = data(n, beats)
    w2, d2 = data(n, {c + 2: f"row0 x w{c - 2}" for c in range(2, 18)})
    w3, d3 = data(n, lane)
    bw = tcop_sizing.bandwidth_gbps(M1G)
    return {"head": {"text": f"WP-6 Batch-one decode (GEMV) on tier M at 1 GHz: weight beats set the rate ({bw:.0f} GB/s, 128-bit AXI)"},
            "signal": [sig("clk (1 GHz)", clock(n)), sig("AXI R weight beat", w1, d1), sig("row 0 MAC (16 PEs)", w2, d2),
                       sig("gclk row grp 0", gated(n, {c + 2 for c in range(2, 18)})), sig("gclk row grp 1..3", gated(n, set())),
                       sig("epilogue lane result", w3, d3), sig("gclk lane", gated(n, set(lane)))],
            "foot": {"text": f"One 16-byte beat per cycle feeds the 16 PEs of row 0: 16 MACs per cycle, {tcop_sizing.decode_tops(M1G) * 1000:.0f} GOPS, the decode roofline of section 11.\n"
                             "Rows 1-15 (groups 1-3) and the idle epilogue lane cycles are gated, so clock power follows the useful work."}}


WAVES = [("wp01_int8_pe_pipeline", wp1), ("wp02_fp32_loop_contexts", wp2), ("wp03_gemm_tile_pipeline", wp3),
         ("wp04_command_latency", wp4), ("wp05_clock_gating", wp5), ("wp06_decode_gemv", wp6)]


def main():
    for stem, make in WAVES:
        source = make()
        (OUT / f"{stem}.json").write_bytes((json.dumps(source, indent=1) + "\n").encode("utf-8"))
        (OUT / f"{stem}.svg").write_bytes(render(source).encode("utf-8"))
    print("wrote", len(WAVES), "waveforms")


if __name__ == "__main__":
    main()
