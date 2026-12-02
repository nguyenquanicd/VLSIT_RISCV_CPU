"""Block diagrams of the 1 GHz microarchitecture companion (TENSOR_COPROCESSOR_MICROARCH_1GHZ.md).

Run from the repository root:
    python project_support/tensor_coprocessor/figures/generate_microarch_diagrams.py
Writes doc/tensor_coprocessor/figures/ua1g_*.svg and ua1g_*.drawio. Phase latencies in the command-path diagram come
from tcop_sizing.latency_budget on the tier M 1 GHz profile, so the figure follows the model.
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
from diagram_lib import Diagram  # noqa: E402
import tcop_sizing  # noqa: E402

OUT = ROOT / "doc/tensor_coprocessor/figures"
M1G = json.loads((ROOT / "doc/tensor_coprocessor/profiles/tcop_tier_m_1ghz.json").read_text(encoding="utf-8"))


def top():
    d = Diagram("ua1g_top", "Figure U-1. Tensor coprocessor at 1 GHz: blocks, clock domains and clock-gating levels", 1500, 980)
    d.box("f_host", ["CLK-CORE: host clock (CVA6 frequency)"], 20, 50, 330, 470, "dom_host", True)
    d.box("f_apb", ["CLK-APB"], 20, 560, 330, 140, "dom_apb", True)
    d.box("f_ten", ["CLK-TENSOR: 1 GHz, SS, margin 0.3 (PARA_CLK_TENSOR_ASYNC_EN = 1)"], 380, 50, 1100, 860, "dom_tensor", True)
    d.box("host", ["CVA6 host", "CV-X-IF"], 35, 110, 130, 70, "ext")
    d.box("adp", ["m_cvxif_adapter", "decode, scoreboard", "commit/kill, credits"], 185, 95, 150, 100)
    d.box("cfifo", ["Command FIFO", "async, after commit"], 300, 205, 130, 50, "reg")
    d.box("rfifo", ["Result return", "bundled handshake"], 300, 300, 130, 50, "reg")
    d.box("apbm", ["APB manager"], 35, 610, 130, 50, "ext")
    d.box("csr", ["m_csr", "cap / pwr / error regs"], 190, 600, 145, 70)
    d.box("dram", ["SoC memory", "AXI4 IF-003", "(async bridge in fabric)"], 40, 800, 260, 70, "ext")
    d.box("ctrl", ["Command control", "descriptor prefetch,", "header-first validate (ctrl ranks)"], 460, 90, 230, 90)
    d.box("sched", ["Tile scheduler", "tile order, ping-pong owner,", "row/col masks (L3 enables)"], 730, 90, 260, 90)
    d.box("mem", ["m_mem_path", "AXI skid registers, DMA,", "SRAM banks + mem ranks,", "m_wdec (optional)"], 480, 230, 210, 170)
    d.box("xbar", ["Distribution network", "(pipe_depth_xbar ranks)"], 730, 230, 260, 60, "reg")
    d.box("arr", ["m_systolic_array x A", "R x C PEs, input/mul ranks,", "INT8 accumulate (adder or CSA),",
                  "FP32 loop: L ranks, C contexts", "row/col gating groups"], 730, 330, 260, 170)
    d.box("drain", ["m_accum drain", "final adder, column mux", "(pipe_depth_drain)"], 1030, 330, 210, 80)
    d.box("red", ["m_reduce / nonlinear", "softmax, LayerNorm,", "exp, rsqrt FMA lanes"], 1270, 330, 190, 90)
    d.box("epi", ["Epilogue lanes (E shared)", "bias, requant, LUT8,", "FP convert (epilogue ranks)"], 1030, 450, 210, 90)
    d.box("post", ["Output formatting", "write staging (post ranks)"], 1030, 590, 210, 70)
    d.box("pwr", ["m_pwr_ctrl (PD-AON)", "idle hysteresis, wake,", "IF-007, L1 unit enables"], 730, 560, 260, 90, "opt")
    d.box("legend", ["Clock gating levels (all gating cells have i_dft_test_en):",
                     "L0  SoC: IF-007 quiesce, clock or power stop",
                     "L1  unit ICG per array, epilogue, reduce, SRAM bank, wdec: m_pwr_ctrl idle policy",
                     "L2  rank ICG per pipeline rank: EN = registered valid of the previous rank",
                     "L3  PE row and column groups (cg_group): EN = scheduler masks, registered",
                     "Yellow: register ranks and FIFOs.  Orange dashed: optional block.  Dashed frames: clock domains."],
          460, 700, 1000, 120, "note")
    d.edge("host", "adp", "issue, commit", "r", "l", sp=0.35, dp=0.35)
    d.edge("adp", "host", "result", "l", "r", sp=0.75, dp=0.75)
    d.edge("adp", "cfifo", "committed command", "b", "l", sp=0.6)
    d.edge("cfifo", "ctrl", "", "r", "l", dp=0.5)
    d.edge("ctrl", "rfifo", "status, scalar", "b", "r", sp=0.02)
    d.edge("rfifo", "adp", "", "l", "b", dp=0.25)
    d.edge("apbm", "csr", "APB4", "r", "l")
    d.edge("ctrl", "sched", "validated command", "r", "l")
    d.edge("ctrl", "mem", "descriptor and operand requests", "b", "t", sp=0.5)
    d.edge("mem", "dram", "AXI R/W", "l", "t", sp=0.95)
    d.edge("mem", "xbar", "operand tiles", "r", "l", sp=0.2)
    d.edge("sched", "xbar", "tile control", "b", "t")
    d.edge("xbar", "arr", "", "b", "t")
    d.edge("arr", "drain", "", "r", "l", sp=0.3)
    d.edge("drain", "red", "", "r", "l", sp=0.4)
    d.edge("drain", "epi", "", "b", "t")
    d.edge("epi", "post", "", "b", "t")
    d.edge("red", "post", "", "b", "r")
    d.edge("post", "mem", "results", "b", "b", dp=0.35)
    d.edge("pwr", "arr", "L1 enables", "t", "b", kind="power")
    d.edge("sched", "arr", "L3 masks", "r", "r", kind="ctrl", sp=0.8, dp=0.85)
    return d


def pe():
    d = Diagram("ua1g_pe", "Figure U-2. Processing element at 1 GHz: INT8 and BF16/FP16 paths, pipeline ranks and clock gating", 1500, 820)
    d.box("opr", ["Operand regs A, B", "forward to next PE"], 40, 90, 150, 70, "reg")
    d.box("booth", ["Booth encode", "PP select (4 rows)"], 230, 90, 150, 70)
    d.box("csa", ["CSA tree", "3 full-adder levels"], 420, 90, 150, 70)
    d.box("rmul", ["Mul ranks", "1..pipe_depth_mul"], 610, 90, 110, 70, "reg")
    d.box("acc", ["Accumulate", "32-bit adder (acc_cs = 0)", "or 4:2 CSA (acc_cs = 1)"], 760, 90, 200, 70)
    d.box("accr", ["ACC reg", "32 or 2 x 32 bits"], 1000, 90, 140, 70, "reg")
    d.box("out", ["To column drain", "(final adder if CSA)"], 1300, 90, 170, 70, "ext")
    d.box("unp", ["Unpack BF16/FP16", "(pipe_depth_input)"], 40, 300, 150, 70)
    d.box("fprod", ["Exact product", "11 x 11 mantissa"], 230, 300, 150, 70)
    d.box("rfp", ["FP ranks", "1..pipe_depth_mul"], 420, 300, 110, 70, "reg")
    d.box("fadd", ["FP32 align, add,", "normalise, RNE round", "(loop of L ranks)"], 570, 300, 210, 70)
    d.box("lrk", ["Loop ranks", "L = fp_acc_loop_stages"], 820, 300, 150, 70, "reg")
    d.box("ctx", ["Context regs", "C = fp_acc_contexts", "FP32 each"], 1010, 300, 160, 70, "reg")
    d.box("csel", ["Context scheduler", "issue context c when ready,", "fixed order per output (DEC-068)"], 570, 420, 260, 70, "ctrl")
    d.box("en", ["Gating enables (registered one cycle early)",
                 "v_in, row_en[g], col_en[g] from the scheduler; v_k from the valid shift"], 230, 560, 480, 60, "ctrl")
    d.box("icg_op", ["ICG op", "EN = v_in & row & col"], 40, 640, 170, 55, "icg")
    d.box("icg_rk", ["ICG rank k", "EN = v_(k-1)"], 760, 560, 160, 55, "icg")
    d.box("icg_acc", ["ICG acc / ctx", "EN = v_acc, ctx write"], 1000, 560, 170, 55, "icg")
    d.box("note", ["Rates and latency (R x C array, 1 GHz, SS, margin 0.3):",
                   "INT8: one MAC per PE per cycle; mul ranks 2; adder loop closes to 1.38 GHz.",
                   "FP: loop 2.1 ns gives L = 4; C = 4 contexts keep one FMA per cycle, C = 1 gives 1/4.",
                   "Gating: a rank is clocked only in a cycle that loads new data; a stall or a bubble stops its clock."],
          230, 715, 1240, 85, "note")
    d.edge("opr", "booth", "", "r", "l")
    d.edge("booth", "csa", "", "r", "l")
    d.edge("csa", "rmul", "sum, carry", "r", "l")
    d.edge("rmul", "acc", "", "r", "l")
    d.edge("acc", "accr", "", "r", "l")
    d.edge("accr", "acc", "feedback", "t", "t")
    d.edge("accr", "out", "drain", "r", "l")
    d.edge("opr", "unp", "", "b", "t")
    d.edge("unp", "fprod", "", "r", "l")
    d.edge("fprod", "rfp", "", "r", "l")
    d.edge("rfp", "fadd", "", "r", "l")
    d.edge("fadd", "lrk", "", "r", "l")
    d.edge("lrk", "ctx", "", "r", "l")
    d.edge("ctx", "fadd", "running sum of context c", "b", "b", sp=0.5, dp=0.85)
    d.edge("csel", "fadd", "", "t", "b", kind="ctrl", sp=0.3, dp=0.3)
    d.edge("ctx", "out", "drain", "r", "b", sp=0.5)
    d.edge("en", "icg_op", "", "l", "t", kind="ctrl", sp=0.8)
    d.edge("en", "icg_rk", "", "r", "l", kind="ctrl", sp=0.5)
    d.edge("icg_rk", "icg_acc", "", "r", "l", kind="ctrl")
    d.edge("icg_op", "opr", "gclk", "l", "l", kind="clk", sp=0.5, dp=0.5)
    d.edge("icg_rk", "lrk", "gclk to mul, FP and loop ranks", "t", "b", kind="clk", sp=0.56, dp=0.2)
    d.edge("icg_acc", "ctx", "gclk to ACC and contexts", "t", "b", kind="clk", sp=0.5, dp=0.5)
    return d


def array():
    d = Diagram("ua1g_array", "Figure U-3. Array, drain and shared epilogue lanes with row and column gating groups", 1500, 640)
    d.box("skb", ["B skew (C columns)"], 240, 45, 290, 26, "reg")
    d.box("ska", ["A skew", "(R rows)"], 40, 110, 110, 220, "reg")
    for g in range(4):
        d.box(f"cg{g}", [f"ICG col {g}"], 240 + 75 * g, 80, 70, 22, "icg")
        d.box(f"rg{g}", [f"ICG row {g}"], 160, 120 + 55 * g, 70, 22, "icg")
        for j in range(4):
            d.box(f"pe{g}{j}", [f"PE grp {g},{j}"], 240 + 75 * j, 112 + 55 * g, 70, 40)
    d.box("sch", ["Tile scheduler masks", "row_en[R / cg_group], col_en[C / cg_group]"], 240, 360, 290, 50, "ctrl")
    d.box("drain", ["Column drain", "final adder (acc_cs)", "column mux", "(drain ranks)"], 580, 112, 170, 205)
    d.box("disp", ["Lane dispatcher", "E = ceil(R x C x A / 256)", "lanes shared by", "all columns"], 790, 112, 160, 205)
    for i, name in enumerate(("Epilogue lane 0", "Epilogue lane 1", "Epilogue lane E-1")):
        d.box(f"l{i}", [name, "ranks 1..7: +bias, x M (32 x 32),", ">> e RNE, saturate, LUT8 / FP convert"], 990, 112 + 70 * i, 260, 60)
    d.box("post", ["Write staging", "(post ranks)"], 1290, 150, 170, 80, "reg")
    d.box("axi", ["AXI W to SoC memory"], 1290, 280, 170, 50, "ext")
    d.box("note", ["Latency of the first result of a tile: 1 + (R + C - 2) + input + mul + drain + epilogue + post + xbar cycles.",
                   "Tier M 1 GHz: 1 + 30 + 11 = 42 cycles (42 ns). Tier X 1 GHz: 1 + 62 + 13 = 76 cycles.",
                   "Row and column groups that hold no valid data in a tile are not clocked: decode (M = 1) clocks one row group.",
                   "Epilogue lanes are shared because a tile produces R x C results every K cycles; idle lanes are gated (L1/L2)."],
          40, 450, 1420, 100, "note")
    d.edge("ska", "rg0", "", "r", "l", sp=0.06)
    d.edge("skb", "cg0", "", "b", "t", sp=0.12)
    d.edge("sch", "rg3", "row_en", "l", "b", kind="ctrl", sp=0.5)
    d.edge("sch", "drain", "col_en", "r", "b", kind="ctrl", sp=0.5, dp=0.3)
    d.edge("pe03", "drain", "", "r", "l", sp=0.5, dp=0.1)
    d.edge("pe33", "drain", "", "r", "l", sp=0.5, dp=0.9)
    d.edge("drain", "disp", "", "r", "l")
    d.edge("disp", "l0", "", "r", "l", sp=0.15)
    d.edge("disp", "l1", "", "r", "l", sp=0.5)
    d.edge("disp", "l2", "", "r", "l", sp=0.85)
    d.edge("l0", "post", "", "r", "l", dp=0.3)
    d.edge("l2", "post", "", "r", "l", dp=0.8)
    d.edge("post", "axi", "", "b", "t")
    return d


def memory():
    d = Diagram("ua1g_mem", "Figure U-4. Memory path at 1 GHz: registered AXI boundary, DMA, SRAM read ranks and weight decoder", 1500, 600)
    d.box("fab", ["SoC fabric", "AXI4 IF-003", "(async bridge)"], 30, 100, 150, 380, "ext")
    d.box("arsk", ["AR / AW skid", "registers"], 220, 100, 140, 60, "reg")
    d.box("rsk", ["R / B skid", "registers"], 220, 260, 140, 60, "reg")
    d.box("wsk", ["W skid", "registers"], 220, 420, 140, 60, "reg")
    d.box("agen", ["Address generator", "64-bit add, 4 KiB split", "(post ranks)"], 400, 90, 200, 80)
    d.box("trk", ["Response tracker", "ID, reservation credits"], 400, 260, 200, 60)
    d.box("desc", ["Descriptor staging", "2 x 896 bytes, prefetch"], 640, 90, 200, 60)
    d.box("wdec", ["m_wdec (optional)", "bitmap / table decode"], 640, 330, 200, 60, "opt")
    d.box("arb", ["Bank arbiter", "registered address", "and write data"], 880, 170, 170, 90)
    d.box("sram", ["SRAM banks 0..B-1", "macro access t_acc", "1RW or 1R1W"], 1090, 140, 170, 150)
    d.box("rrk", ["Read ranks", "pipe_depth_mem"], 1300, 170, 130, 90, "reg")
    d.box("xbar", ["Operand buffers", "to distribution network"], 1300, 330, 170, 60, "ext")
    d.box("wst", ["Write staging", "from post"], 640, 420, 200, 60)
    d.box("icgb", ["ICG + sleep per bank", "L1, LP-4"], 1090, 330, 170, 50, "icg")
    d.box("note", ["Every AXI channel is registered at the IP boundary (input and output delay of the SoC budget).",
                   "SRAM read latency = macro cycles + pipe_depth_mem; reads reserve response space before launch (HDS 10.5).",
                   "Descriptor of a committed queued command is fetched while an older command computes (latency option LL-1)."],
          400, 510, 1070, 75, "note")
    d.edge("agen", "arsk", "", "l", "r")
    d.edge("arsk", "fab", "AR, AW", "l", "r", dp=0.1)
    d.edge("fab", "rsk", "R, B", "r", "l", sp=0.45)
    d.edge("rsk", "trk", "", "r", "l")
    d.edge("trk", "desc", "descriptor beats", "r", "b", sp=0.3, dp=0.5)
    d.edge("trk", "wdec", "weight stream", "r", "l", sp=0.7)
    d.edge("wdec", "arb", "", "r", "b", dp=0.3)
    d.edge("desc", "arb", "", "r", "t", dp=0.3)
    d.edge("arb", "sram", "", "r", "l")
    d.edge("sram", "rrk", "", "r", "l")
    d.edge("rrk", "xbar", "", "b", "t")
    d.edge("wst", "arb", "", "r", "b", dp=0.8)
    d.edge("wst", "wsk", "", "l", "r")
    d.edge("wsk", "fab", "W", "l", "r", dp=0.9)
    d.edge("icgb", "sram", "gclk", "t", "b", kind="clk")
    return d


def command():
    lat = tcop_sizing.latency_budget(M1G, 16, 16, 256)
    pre = tcop_sizing.latency_budget(M1G, 16, 16, 256, prefetched=True)
    d = Diagram("ua1g_cmd", "Figure U-5. Command path and latency budget, tier M at 1 GHz, GEMM 16 x 16 x 256 INT8, AXI latency 100 ns", 1500, 520)
    steps = [("iss", ["CVA6 issue", "and commit"], "host", "ext"),
             ("cdc", ["Command FIFO", f"CDC {lat['cdc_in']:.1f} ns"], "cdc_in", "reg"),
             ("dsc", ["Descriptor fetch", f"{lat['descriptor']:.0f} ns", f"(0 if prefetched)"], "descriptor", "base"),
             ("val", ["Validate", f"{lat['validate']:.0f} ns"], "validate", "base"),
             ("opf", ["First operands", f"{lat['first_operands']:.0f} ns", "(0 if prefetched)"], "first_operands", "base"),
             ("cmp", ["Compute", f"{lat['compute']:.0f} ns", "K + first result"], "compute", "base"),
             ("wr", ["Write + B", f"{lat['write']:.0f} ns"], "write", "base"),
             ("ret", ["Result return", f"CDC {lat['cdc_out']:.1f} ns"], "cdc_out", "reg")]
    x = 30
    for i, (ident, lines, _, style) in enumerate(steps):
        d.box(ident, lines, x, 110, 160, 80, style)
        if i:
            d.edge(steps[i - 1][0], ident, "", "r", "l")
        x += 182
    d.box("note", [f"Total {lat['total']:.0f} ns; with descriptor and first-operand prefetch {pre['total']:.0f} ns. "
                   f"The same command at the 286 MHz bring-up profile takes "
                   f"{tcop_sizing.latency_budget(json.loads((ROOT / 'doc/tensor_coprocessor/profiles/tcop_tier_m.json').read_text(encoding='utf-8')), 16, 16, 256)['total']:.0f} ns.",
                   "Memory round trips dominate a small command; the deeper 1 GHz pipeline adds about 40 ns and still lowers the total.",
                   "Low-latency options: LL-1 descriptor prefetch after commit, LL-2 header-first validation, LL-3 first-tile prefetch,",
                   "LL-4 synchronous clock when the host reaches the tensor clock (removes both CDC terms), LL-5 scalar result",
                   "returned from the epilogue without an output write (OP-003, OP-004)."],
          30, 240, 1440, 120, "note")
    return d


def gating():
    d = Diagram("ua1g_cg", "Figure U-6. Clock-gating hierarchy: unit, pipeline rank and PE row/column group", 1400, 620)
    d.box("root", ["CLK-TENSOR", "root"], 30, 260, 120, 70, "ext")
    d.box("l0", ["L0 SoC", "IF-007 stop"], 30, 380, 120, 60, "opt")
    units = [("ua", "L1 ICG array[i]"), ("ue", "L1 ICG epilogue"), ("ur", "L1 ICG reduce"), ("us", "L1 ICG SRAM bank[j]"), ("uw", "L1 ICG wdec")]
    for i, (ident, name) in enumerate(units):
        d.box(ident, [name], 230, 90 + 80 * i, 170, 50, "icg")
        d.edge("root", ident, "", "r", "l", kind="clk", sp=0.5)
    d.box("rk_a", ["L2 rank ICGs", "input, mul, loop, acc"], 480, 90, 190, 50, "icg")
    d.box("rk_e", ["L2 rank ICGs", "epilogue ranks 1..7"], 480, 170, 190, 50, "icg")
    d.box("rk_r", ["L2 rank ICGs", "FMA lane ranks"], 480, 250, 190, 50, "icg")
    d.box("rk_s", ["L2 rank ICGs", "mem read ranks"], 480, 330, 190, 50, "icg")
    d.box("grp", ["L3 row / column", "group ICGs (cg_group)"], 750, 90, 190, 50, "icg")
    d.box("pe", ["PE registers"], 1020, 90, 150, 50, "reg")
    d.box("erg", ["Lane registers"], 750, 170, 190, 50, "reg")
    d.box("frg", ["Lane registers"], 750, 250, 190, 50, "reg")
    d.box("srg", ["Bank macros, read ranks"], 750, 330, 190, 50, "reg")
    d.box("wrg", ["Decoder registers"], 480, 410, 190, 50, "reg")
    d.box("e1", ["m_pwr_ctrl: L1 EN", "idle for gate_delay x 16 cycles"], 1020, 200, 330, 50, "ctrl")
    d.box("e2", ["Valid shift: L2 EN of rank k", "= registered valid of rank k-1"], 1020, 280, 330, 50, "ctrl")
    d.box("e3", ["Scheduler masks: L3 EN", "= rows and columns with valid data"], 1020, 360, 330, 50, "ctrl")
    d.box("dft", ["i_dft_test_en forces every EN = 1 (scan, at-speed test)"], 1020, 440, 330, 40, "ctrl")
    d.box("note", ["Enable timing: every EN is a flip-flop output one cycle ahead of the clock edge it controls, so the ICG enable path is",
                   "one or two gates (the cluster runs show reg2icg paths as a separate group). An ICG replaces a hold mux on a rank, so stalls cost no",
                   "clock power. Activity estimate (tier M 1 GHz): dense prefill clocks every PE group; decode M = 1 clocks 4 of 16 rows (25 %)."],
          30, 510, 1340, 75, "note")
    d.edge("ua", "rk_a", "", "r", "l", kind="clk")
    d.edge("ue", "rk_e", "", "r", "l", kind="clk")
    d.edge("ur", "rk_r", "", "r", "l", kind="clk")
    d.edge("us", "rk_s", "", "r", "l", kind="clk")
    d.edge("uw", "wrg", "", "r", "l", kind="clk")
    d.edge("rk_a", "grp", "", "r", "l", kind="clk")
    d.edge("grp", "pe", "", "r", "l", kind="clk")
    d.edge("rk_e", "erg", "", "r", "l", kind="clk")
    d.edge("rk_r", "frg", "", "r", "l", kind="clk")
    d.edge("rk_s", "srg", "", "r", "l", kind="clk")
    d.edge("l0", "root", "", "t", "b", kind="power")
    return d


DIAGRAMS = (top, pe, array, memory, command, gating)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for make in DIAGRAMS:
        d = make()
        (OUT / f"{d.ident}.svg").write_bytes(d.svg().encode("utf-8"))
        (OUT / f"{d.ident}.drawio").write_bytes(d.drawio().encode("utf-8"))
    print("wrote", len(DIAGRAMS), "diagrams")


if __name__ == "__main__":
    main()
