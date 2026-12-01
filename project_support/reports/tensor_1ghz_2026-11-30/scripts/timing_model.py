"""First-order timing model of the tensor coprocessor datapath for a clock above 1 GHz.

Usage: python timing_model.py     (prints the tables used in TENSOR_1GHZ_TIMING_STUDY.md, writes ../data/timing_model.json)

Unit delays are SS 0.99 V 125 C values measured in the DC runs of the RV32 cluster (HHGrace 40LP, M31 HSSC1200 LVT,
`project_support/reports/RV32_TIMING_REPORT.md` sections B.6 and 7). Block delays are first-order
estimates built from these units; there is no tensor RTL, so none of them is a synthesis result.
Wire delay is zero in the source runs (wire-load model MW0K); the physical wire estimates are separate assumptions.
"""
import json
import math
import os

# ---- measured unit delays (ns, SS, from the cluster DC runs)
CLK_Q, SETUP = 0.092, -0.016
CELL_MEAN = 0.0404
NAND2, XOR2, MUX2, AOI22 = 0.0282, 0.0835, 0.0530, 0.0529
FA, HA, BUF = 0.1452, 0.0677, 0.0806
AO21 = 0.060        # prefix cell: assumption between NAND/NOR 0.03-0.04 and AOI 0.05-0.07
UNCERTAINTY = 0.01  # fraction of the period, as the DC runs (1 %)
BALANCE = 0.90      # a path cut into n stages fills 90 % of each stage (assumption)

# ---- structure helpers (levels x unit delay)
def tree_levels(rows):
    levels = 0
    while rows > 2:
        rows = rows - rows // 3
        levels += 1
    return levels

def booth_pp():          # radix-4 encode (2 levels) + partial-product select (AOI22 + XOR)
    return 2 * 0.06 + AOI22 + XOR2

def csa_tree(rows):
    return tree_levels(rows) * FA

def cpa(bits):           # propagate/generate, log2 prefix levels, sum XOR
    return 0.04 + math.ceil(math.log2(bits)) * AO21 + XOR2

def shifter(bits):       # barrel shifter: one mux level per bit of shift amount, plus a select buffer
    return math.ceil(math.log2(bits)) * MUX2 + BUF

def lzc(bits):
    return math.ceil(math.log2(bits)) * 0.08

# ---- calibration against the measured 33x33 multiplier: 19 cells, 1.53 ns from the multiplier input register to
# ---- mult_result_q, so it includes the final adder (`project_support/reports/RV32_TIMING_REPORT.md` section B.8.9)
def mult(bits_a, bits_b, cpa_bits=None):
    rows = bits_a // 2 + 2
    return booth_pp() + csa_tree(rows), booth_pp() + csa_tree(rows) + cpa(cpa_bits or bits_a + bits_b)

CAL_33 = mult(33, 33)[1]   # compared with the measured 1.53 ns array plus its final adder in the report

# ---- paths: name, feed-forward or loop, delay (ns, DC view), basis
INT8_PP, INT8_FULL = mult(8, 8, 16)
FP_PROD_TREE, FP_PROD_FULL = mult(11, 11, 22)       # FP16 11-bit mantissa, exact product
FP32_MULT_TREE, FP32_MULT_FULL = mult(24, 24, 48)   # FP32 FMA used by exp/rsqrt lanes

PATHS = []

def add(key, name, kind, delay, basis, note=""):
    PATHS.append({"key": key, "name": name, "kind": kind, "delay_ns": round(delay, 3), "basis": basis, "note": note})

add("int8_mac_tree", "INT8 PE: operand register to product in carry-save form (Booth, 5 rows, 3 FA levels)",
    "feed-forward", INT8_PP, "estimate from measured unit delays")
add("int8_mac_full", "INT8 PE: product with its own carry-propagate adder (no cut)", "feed-forward",
    INT8_FULL, "estimate")
add("int8_sparse_tree", "INT8 sparse PE: two products combined (OP-008), 8 rows, 4 FA levels", "feed-forward",
    booth_pp() + csa_tree(10), "estimate")
add("operand_unpack", "BF16/FP16 operand unpack, exponent add and sign, per PE input", "feed-forward", 0.35,
    "estimate, about nine cells")
add("int8_acc_cpa", "INT8 accumulator loop, 32-bit carry-propagate add plus clear mux", "loop",
    cpa(32) + MUX2, "estimate; release-1 contract (full-word accumulator update)")
add("int8_acc_cs", "INT8 accumulator loop, carry-save (4:2 compressor plus clear mux)", "loop",
    2 * FA + MUX2, "estimate; proposed option, exact after the final adder")
add("int8_drain_cpa", "INT8 drain: resolve carry-save accumulator (32-bit adder) and column mux 32:1", "feed-forward",
    cpa(32) + 5 * MUX2, "estimate; one use per output tile")
add("fp_product", "BF16/FP16 PE: exact product (11x11 mantissa) with carry-propagate adder", "feed-forward",
    FP_PROD_FULL, "estimate; independent of the accumulator")
fp_loop_dual = 0.25 + shifter(48) + cpa(48) + 0.08 + shifter(48) + 0.45 + 0.05
add("fp32_acc_loop", "FP32 ordered accumulate loop, serial structure (exponent difference, align, 48-bit add, normalise, RNE round)",
    "loop", fp_loop_dual, "estimate; leading-zero anticipation runs beside the adder",
    "DEC-068: round to nearest even at every k, so the loop cannot be merged or deferred")
add("fp32_acc_loop_opt", "FP32 ordered accumulate loop, far/close dual path with merged rounding (-24 %)",
    "loop", fp_loop_dual * 0.76, "assumption: a 24 % shorter loop, typical of dual-path adders; needs RTL evidence")
add("fp32_fma_full", "FP32 FMA used by exp, reciprocal and rsqrt lanes (24x24 product, add, normalise, round)",
    "feed-forward", FP32_MULT_FULL + shifter(74) + cpa(74) + lzc(74) + shifter(74) + 0.5,
    "estimate; the measured FPnew FMA first stage (input register to mid pipeline) is 1.634 ns, 56 cells")
req_mul = mult(32, 32, 64)[1]
add("int8_requant", "INT8 epilogue: bias add, 32x32 requant multiply, shift and round, saturate, LUT8 lookup",
    "feed-forward", cpa(32) + req_mul + shifter(96) + 0.35 + 0.2 + 8 * MUX2, "estimate; validated multiplier basis below")
add("fp_epilogue", "FP epilogue: two FP32 adds (bias, residual) and conversion to BF16/FP16", "feed-forward",
    2 * fp_loop_dual + 0.6, "estimate")
add("addr64", "DMA and descriptor: 64-bit address add, 4 KiB boundary and span compare", "feed-forward",
    cpa(64) + cpa(12) + 0.2, "estimate")
add("range_check", "Descriptor: checked product M*N*K (32x32 multiply with overflow) and accumulator bound compare",
    "feed-forward", req_mul + cpa(64) + 0.3, "estimate; once per command, so it can be a multi-stage FSM")
add("arb8", "SRAM bank arbiter, 8 requesters, grant to bank enable", "feed-forward",
    3 * 0.08 + 2 * NAND2 + BUF, "estimate")


def budget(freq_ghz, margin):
    """Logic time per stage (ns, DC view) = period - clock-to-Q - setup - uncertainty, period = 1 / (f (1 + margin))."""
    period = 1.0 / (freq_ghz * (1.0 + margin))
    return period - CLK_Q - SETUP - UNCERTAINTY * period, period


def stages(delay, logic_budget, splittable=True):
    """Stages needed. A loop that cannot be split returns 0 when it does not fit one cycle (infeasible)."""
    if not splittable:
        return 1 if delay <= logic_budget else 0
    return max(1, math.ceil(delay / (BALANCE * logic_budget) - 1e-9))


SCENARIOS = [(f, m) for f in (1.0, 1.25, 1.5, 2.0) for m in (0.0, 0.1, 0.3)]



# ---- physical wire model (assumptions: the DC runs use a zero-wire-delay model, so none of this is measured)
# Cell areas are the means of the DC netlist (flip-flop 5.29, NAND/NOR 1.27, full adder 5.14, XOR 2.48 um2).
PE_AREA_UM2 = {"int8": 1000.0, "multi": 2500.0}  # estimate from cell counts of the PE, 8x8 Booth + 32-bit accumulate
DENSITY = 0.70                                   # placement density (assumption)
SRAM_UM2_PER_BIT = 0.45                          # raw 6T bit cell about 0.25 um2 plus macro overhead (assumption)
WIRE_NS_PER_MM = 0.15                            # repeated wire at SS 125 C (assumption)
TIERS = {"S": (64, 1, 64 * 1024, "int8"), "M": (256, 1, 512 * 1024, "multi"),
         "L": (4096, 4, 1024 * 1024, "multi"), "X": (16384, 16, 2048 * 1024, "multi")}


def physical_estimate(pes, sram_bytes, kind):
    """Area and global-wire estimate for any size: kind is "int8" or "multi" (a PE with the FP datapath)."""
    pe_mm2 = pes * PE_AREA_UM2[kind] / DENSITY / 1e6
    sram_mm2 = sram_bytes * 8 * SRAM_UM2_PER_BIT / 1e6
    side = math.sqrt(pe_mm2 + sram_mm2)
    # operand and result distribution crosses about half of the side (arrays to SRAM banks)
    return {"pe_mm2": round(pe_mm2, 2), "sram_mm2": round(sram_mm2, 2), "side_mm": round(side, 2),
            "cross_wire_ns": round(0.5 * side * WIRE_NS_PER_MM, 2)}


def physical():
    return {tier: physical_estimate(pes, sram_bytes, kind) for tier, (pes, arrays, sram_bytes, kind) in TIERS.items()}


BY_KEY = {p["key"]: p["delay_ns"] for p in PATHS}


def required_depths(freq_ghz, margin):
    """Minimum register depth per boundary (stages - 1) and the loop forms for a target (SS, DC margin).

    fp_L is the dependent-FMA distance of the FP32 ordered loop (serial structure, the conservative one);
    int8_acc is the accumulator form the budget allows. The memory boundary is not here: it needs the macro datasheet.
    """
    b = budget(freq_ghz, margin)[0]

    def need(key):
        return stages(BY_KEY[key], b)

    if BY_KEY["int8_acc_cpa"] <= b:
        acc = "CPA"
    elif BY_KEY["int8_acc_cs"] <= b:
        acc = "carry-save"
    else:
        acc = "none fits"
    return {"input": need("operand_unpack") - 1,
            "mul": max(need("int8_mac_tree"), need("int8_sparse_tree"), need("fp_product")) - 1,
            "drain": need("int8_drain_cpa") - 1,
            "epilogue": max(need("int8_requant"), need("fp_epilogue")) - 1,
            "post": max(need("addr64"), need("arb8")) - 1,
            "control": need("range_check") - 1,
            "int8_acc": acc,
            "fp_L": stages(BY_KEY["fp32_acc_loop"], b),
            "fp_L_opt": stages(BY_KEY["fp32_acc_loop_opt"], b)}


def xbar_depth_for(pes, sram_bytes, kind, freq_ghz, margin):
    """Extra register ranks on the global operand and result distribution (cycles to cross minus one)."""
    wire = physical_estimate(pes, sram_bytes, kind)["cross_wire_ns"]
    usable = 0.9 * budget(freq_ghz, margin)[0] - 0.15
    return max(0, math.ceil(wire / usable - 1e-9) - 1) if usable > 0 else 99


def xbar_depth(tier, freq_ghz, margin):
    pes, arrays, sram_bytes, kind = TIERS[tier]
    return xbar_depth_for(pes, sram_bytes, kind, freq_ghz, margin)



def main():
    out = {"constants": dict(clk_q=CLK_Q, setup=SETUP, cell_mean=CELL_MEAN, fa=FA, xor2=XOR2, mux2=MUX2, buf=BUF,
                             ao21=AO21, balance=BALANCE, uncertainty=UNCERTAINTY),
           "calibration": {"model_33x33_multiplier_with_cpa_ns": round(CAL_33, 3),
                           "measured_array_ns": 1.53, "measured_cells": 19,
                           "measured_fpnew_fma_first_stage_ns": 1.634},
           "budget": {}, "paths": PATHS, "stages": {}, "loops": {}}
    print(f"calibration: model 33x33 multiplier with 66-bit CPA = {CAL_33:.2f} ns; measured array 1.53 ns (+ final adder)")
    print("\nlogic budget per stage (ns) and cells (40.4 ps) by frequency and DC clock margin")
    for f, m in SCENARIOS:
        b, t = budget(f, m)
        out["budget"][f"{f}/{m}"] = {"period_ns": round(t, 3), "logic_ns": round(b, 3), "cells": round(b / CELL_MEAN, 1)}
        print(f"  {f:4.2f} GHz margin {m:.1f}: period {t:.3f} ns, logic {b:.3f} ns = {b / CELL_MEAN:4.1f} cells")
    print("\nstages needed per path (1 = no cut needed); columns are the scenarios in order")
    header = [f"{f}G/{m}" for f, m in SCENARIOS]
    print(" " * 62 + " ".join(f"{h:>9}" for h in header))
    for p in PATHS:
        fixed = p["key"].startswith("int8_acc")
        row = [stages(p["delay_ns"], budget(f, m)[0], splittable=not fixed) for f, m in SCENARIOS]
        out["stages"][p["key"]] = row
        print(f"{p['key']:<20}{p['delay_ns']:>6.2f} ns {p['kind']:<12}      " + " ".join(f"{r:>9}" for r in row))

    print("\nregister stages to insert per boundary (depth = stages - 1); INT8 accumulator form: CPA or carry-save")
    out["boundaries"] = {}
    for f, m in SCENARIOS:
        row = required_depths(f, m)
        out["boundaries"][f"{f}/{m}"] = row
        print(f"  {f:4.2f} GHz margin {m:.1f}: " + ", ".join(f"{k} {v}" for k, v in row.items()))

    print("\nloop fmax (GHz) with 0, 0.1 and 0.3 margin: 1 / ((clk-q + setup + loop) * (1 + margin))")
    for p in PATHS:
        if p["kind"] != "loop":
            continue
        period = CLK_Q + SETUP + p["delay_ns"]
        period /= (1 - UNCERTAINTY)
        row = [round(1.0 / (period * (1 + m)), 2) for m in (0.0, 0.1, 0.3)]
        out["loops"][p["key"]] = row
        print(f"  {p['key']:<16} 1-cycle fmax {row}")

    print("\nFP32 ordered loop: dependent distance L (cycles) and contexts C needed for one FMA per cycle")
    loop = [p for p in PATHS if p["key"] == "fp32_acc_loop"][0]["delay_ns"]
    out["fp_loop"] = {}
    for f, m in SCENARIOS:
        b, _ = budget(f, m)
        L = stages(loop, b)
        out["fp_loop"][f"{f}/{m}"] = L
        print(f"  {f:4.2f} GHz margin {m:.1f}: L = {L}, C >= {L}, rate with C=1: {1 / L:.2f} per cycle")

    print("\nSRAM read latency in cycles for an assumed macro access time (ns SS, plus 0.15 ns address and data buffers)")
    out["sram"] = {}
    for acc in (0.8, 1.0, 1.3, 1.6):
        row = []
        for f, m in SCENARIOS:
            _, t = budget(f, m)
            row.append(math.ceil((acc + 0.15 + CLK_Q - SETUP) / t))
        out["sram"][str(acc)] = row
        print(f"  t_acc {acc:3.1f} ns: " + " ".join(f"{r:>3}" for r in row))


    phys = physical()
    out["physical"] = phys
    print("\nphysical estimate per tier (assumptions) and global-wire register stages per scenario")
    out["wire_stages"] = {}
    for tier, row in phys.items():
        stages_row = []
        for f, m in SCENARIOS:
            b = budget(f, m)[0]
            usable = 0.9 * b - 0.15   # 0.15 ns of mux and buffers shares the stage
            stages_row.append(max(0, math.ceil(row["cross_wire_ns"] / usable - 1e-9)) if usable > 0 else 99)
        out["wire_stages"][tier] = stages_row
        print(f"  {tier}: {row}  stages: {stages_row}")

    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "..", "data", "timing_model.json"), "w", encoding="utf-8") as handle:
        json.dump(out, handle, indent=1)


if __name__ == "__main__":
    main()
