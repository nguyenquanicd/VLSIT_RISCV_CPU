"""Sizing of a tensor coprocessor build from its profile: TOPS, SRAM, accumulator state and pipeline.

Every function takes the profile dictionary of doc/tensor_coprocessor/profiles/*.json and returns numbers that the
scalable-configuration companion (section 11) quotes in tables. The equations are written out there; this module is
the single implementation, and scripts/check_tensor_spec.py checks it against the worked numbers of the HDS.

Limits: the SRAM equation follows the capacity worksheet of HDS section 10.5, which gives working sets for GEMM tiles,
attention, softmax and LayerNorm only. OP-002, OP-003, OP-004 and OP-009 are streaming or have no worksheet and are
not counted; OP-008 is counted as a dense GEMM tile (an upper bound). Flip-flop counts and areas are first-order
estimates, not synthesis results.
"""

import math
import sys
from pathlib import Path

KIB = 1024
DESCRIPTOR_BYTES = 1792            # two raw descriptor banks of 896 bytes in MEM-001 (HDS 10.5)
ATTENTION_CONTEXT_BYTES = 219264   # 214.125 KiB: six tile buffers of the CFG-FULL candidate, Dqk=4096, Dv=128 (HDS 10.5)
SOFTMAX_BYTES_PER_ELEMENT = 4      # in-place FP32 exp row (HDS 10.5: 65,536 elements = 256 KiB)
NORM_BYTES_PER_ELEMENT = 2         # BF16 or FP16 row, gamma or beta element
NORM_STRIPE_ELEMENTS = 1024        # streamed gamma/beta stripe of the lowest-capacity LayerNorm plan
WDEC_GROUP_BYTES = {1: 72, 2: 144}  # one 64-weight bitmap group or one 256-weight table group (companion 3.6)
ACCUM_W = 32                       # PARA_ACCUM_W of the first build
FF_UM2 = 5.29                      # mean flip-flop area of the cluster netlist (um2)
PE_RANK_FLOPS = {"int8": 38, "fp": 40}  # flip-flops of one product-tree rank in a PE (two 16-bit vectors plus control; FP product plus exponent)
EPILOGUE_LANE_FLOPS = 160          # flip-flops per epilogue rank per lane
EPILOGUE_K_MIN = 256               # K at which the array needs one new output per lane group each K cycles
WEIGHT_BYTES = {"raw": 1.0, "table": 0.5625, "bitmap_25pct": 0.375}  # bytes per weight (companion 3.6)
FAMILY = {"gemm": 0, "attention": 1, "norm": 2, "elementwise": 3, "sparse": 4, "scalar": 5, "linear": 6}


def mask_has(profile, family):
    return bool(profile["algorithm_mask"] >> FAMILY[family] & 1)


# ----------------------------------------------------------------------------------------------- geometry and TOPS
def macs_per_cycle(profile):
    return profile["mac_row"] * profile["mac_col"] * profile["array_count"]


def tile_shape(profile):
    """Output tile Mt x Nt of the array grid: arrays are arranged array_grid_m by array_count / array_grid_m."""
    grid_m = profile["array_grid_m"]
    grid_n = profile["array_count"] // grid_m
    return profile["mac_row"] * grid_m, profile["mac_col"] * grid_n


def fp_rate(profile):
    """FP32 accumulate rate per PE in FMAs per cycle: min(1, C / L)."""
    return min(1.0, profile["fp_acc_contexts"] / profile["fp_acc_loop_stages"])


def peak_tops(profile, precision="int8", freq_mhz=None):
    """Ideal peak in tera-operations per second: 2 operations per MAC, MACs per cycle times the clock.

    INT8 counts every PE every cycle. BF16 and FP16 are scaled by the accumulate rate min(1, C / L). Sparse 2:4 skips half of
    the products; the dense-equivalent figure is not added here.
    """
    freq = profile["target_freq_mhz"] if freq_mhz is None else freq_mhz
    scale = 1.0 if precision == "int8" else (fp_rate(profile) if profile["data_precision"] else 0.0)
    return 2.0 * macs_per_cycle(profile) * freq * 1e6 * scale / 1e12


def bandwidth_gbps(profile, freq_mhz=None):
    """Ideal AXI bandwidth in GB/s: data width in bytes times the clock of the DMA domain (the tensor clock)."""
    freq = profile["target_freq_mhz"] if freq_mhz is None else freq_mhz
    return profile["axi_data_w"] / 8.0 * freq / 1000.0


def decode_tops(profile, weight="raw", freq_mhz=None):
    """Batch-one decode roofline: each weight byte supports 2 operations, so TOPS = min(peak, GB/s * 2 / bytes per weight)."""
    bound = bandwidth_gbps(profile, freq_mhz) * 2.0 / WEIGHT_BYTES[weight] / 1000.0
    return min(peak_tops(profile, "int8", freq_mhz), bound)


# ----------------------------------------------------------------------------------------------- SRAM
def sram_breakdown(profile):
    """Working set in bytes of every enabled mode (HDS 10.5 worksheet) and the minimum MEM-001 capacity."""
    element = 2 if profile["data_precision"] else 1
    mt, nt = tile_shape(profile)
    kt = profile["tile_k"]
    modes = {}
    if mask_has(profile, "gemm") or mask_has(profile, "sparse"):
        decoder = 2 * nt * WDEC_GROUP_BYTES.get(profile["wdec_mode"], 0) if profile["wdec_mode"] else 0
        modes["gemm"] = {"a_b_pingpong": 2 * (mt * kt + kt * nt) * element, "accumulator_tile": mt * nt * 4,
                         "weight_decoder": decoder}
    if mask_has(profile, "attention"):
        modes["attention"] = {"context_buffers": profile["attn_contexts"] * ATTENTION_CONTEXT_BYTES}
    if mask_has(profile, "norm"):
        row = profile["max_row_len"] * NORM_BYTES_PER_ELEMENT
        plan = profile["ln_row_plan"]
        layernorm = {0: {"row": row, "affine_stripes": 2 * NORM_STRIPE_ELEMENTS * NORM_BYTES_PER_ELEMENT},
                     1: {"row": row, "affine": 2 * row},
                     2: {"rows": 2 * row, "affine": 2 * row}}[plan]
        modes["layernorm"] = layernorm
        modes["softmax"] = {"row_fp32": profile["max_row_len"] * SOFTMAX_BYTES_PER_ELEMENT}
    totals = {mode: sum(parts.values()) for mode, parts in modes.items()}
    largest = max(totals.values()) if totals else 0
    return {"modes": modes, "mode_totals": totals, "descriptors": DESCRIPTOR_BYTES,
            "min_bytes": DESCRIPTOR_BYTES + largest, "dominant": max(totals, key=totals.get) if totals else None}


def sram_min_bytes(profile):
    return sram_breakdown(profile)["min_bytes"]


def round_up(value, quantum):
    return -(-value // quantum) * quantum


# ----------------------------------------------------------------------------------------------- PE state and pipeline
def accumulator_bits_per_pe(profile):
    """Accumulator flip-flops of one PE (MEM-002): INT8 word (twice when carry-save) and C FP32 contexts, whichever is larger."""
    integer = ACCUM_W * (2 if profile["acc_cs"] else 1)
    floating = 32 * profile["fp_acc_contexts"] if profile["data_precision"] else 0
    return max(integer, floating)


def pe_state_kib(profile):
    return macs_per_cycle(profile) * accumulator_bits_per_pe(profile) / 8.0 / KIB


def epilogue_lanes(profile):
    return max(1, math.ceil(macs_per_cycle(profile) / EPILOGUE_K_MIN))


def pipeline(profile):
    """Pipeline of the build: ranks, first-result latency, tile efficiency and an estimate of the added flip-flops."""
    depths = {key[len("pipe_depth_"):]: profile[key] for key in profile if key.startswith("pipe_depth_")}
    skew = profile["mac_row"] + profile["mac_col"] - 2
    path = sum(depths[key] for key in ("input", "mul", "drain", "epilogue", "post", "xbar"))
    # One cycle for the multiply and accumulate, the systolic skew, and every extra rank on the result path. The memory
    # and control ranks add to the command start, not to the tile result path, and are listed apart.
    first_result = 1 + skew + path
    freq = profile["target_freq_mhz"]
    kt = profile["tile_k"]
    per_pe = depths["mul"] * PE_RANK_FLOPS["int8"] + depths["input"] * (PE_RANK_FLOPS["fp"] if profile["data_precision"] else 0)
    per_pe += depths["mul"] * (PE_RANK_FLOPS["fp"] if profile["data_precision"] else 0)
    per_pe += (accumulator_bits_per_pe(profile) - ACCUM_W)
    pe_flops = macs_per_cycle(profile) * per_pe
    epi_flops = epilogue_lanes(profile) * depths["epilogue"] * EPILOGUE_LANE_FLOPS
    return {"depths": depths, "depth_total": sum(depths.values()), "skew": skew, "first_result_cycles": first_result,
            "first_result_ns": first_result * 1000.0 / freq, "start_cycles": depths["mem"] + depths["ctrl"],
            "efficiency_unoverlapped": kt / (kt + first_result),
            "added_flops": pe_flops + epi_flops, "added_area_mm2": (pe_flops + epi_flops) * FF_UM2 / 1e6}


# ----------------------------------------------------------------------------------------------- scaling
def scale_profile(base, name, mac_row, mac_col, array_count, target_mhz, margin_pct=30, grid_m=None, **overrides):
    """Derive a legal profile for any size from a base profile (a tier) and a target clock.

    Pipeline depths, the INT8 accumulator form, FP loop ranks and contexts, the tensor clock and the global wire ranks
    come from the timing model of project_support/reports/tensor_1ghz_2026-11-30. SRAM is the smallest multiple of
    64 KiB that holds the worksheet minimum. Anything in overrides replaces the derived value.
    """
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reports/tensor_1ghz_2026-11-30/scripts"))
    import timing_model

    profile = dict(base)
    profile.pop("_comment", None)
    profile.update(profile_name=name, mac_row=mac_row, mac_col=mac_col, array_count=array_count,
                   target_freq_mhz=target_mhz, dc_margin_pct=margin_pct)
    if grid_m is None:  # the most square arrangement: the largest divisor of array_count not above its square root
        grid_m = max(d for d in range(1, int(math.isqrt(array_count)) + 1) if array_count % d == 0)
    profile["array_grid_m"] = grid_m
    need = timing_model.required_depths(target_mhz / 1000.0, margin_pct / 100.0)
    fp = bool(profile["data_precision"])
    kind = "multi" if fp else "int8"
    profile.update(
        pipe_depth_input=need["input"] if fp else 0, pipe_depth_mul=need["mul"], pipe_depth_drain=need["drain"],
        pipe_depth_epilogue=need["epilogue"], pipe_depth_post=need["post"], pipe_depth_ctrl=need["control"],
        acc_cs=1 if need["int8_acc"] == "carry-save" else 0,
        fp_acc_loop_stages=need["fp_L"] if fp else 1, fp_acc_contexts=need["fp_L"] if fp else 1,
        clk_tensor_async=1 if target_mhz > 550 else 0, timing_closure=1,
        pipe_depth_mem=2 if target_mhz > 550 else 0)
    profile.update(overrides)
    profile["sram_bytes"] = max(profile.get("sram_bytes", 0) if "sram_bytes" in overrides else 0,
                                round_up(sram_min_bytes(profile), 64 * KIB))
    profile["pipe_depth_xbar"] = overrides.get("pipe_depth_xbar", timing_model.xbar_depth_for(
        macs_per_cycle(profile), profile["sram_bytes"], kind, target_mhz / 1000.0, margin_pct / 100.0))
    profile["pipeline_cuts"] = sum(1 << bit for bit, key in enumerate(
        ("pipe_depth_input", "pipe_depth_mul", "pipe_depth_epilogue", "pipe_depth_post", "pipe_depth_mem")) if profile[key] > 0)
    return profile


# ----------------------------------------------------------------------------------------------- command latency
DESCRIPTOR_SCHEMA_BYTES = {"gemm": 832}
VALIDATE_BASE_CYCLES = 4   # header and config checks before the pipelined range arithmetic (assumption)
SRAM_TURN_CYCLES = 2       # SRAM write of the first beat and its first read (assumption, macro dependent)
CDC_SYNC_CYCLES = 3        # two-flop synchroniser plus the FIFO pointer register, in the receiving clock


def latency_budget(profile, m, n, k, precision="int8", axi_ns=100.0, host_mhz=600.0, prefetched=False):
    """Issue-to-result latency of one OP-001 command, split into phases (ns). First-order model, no contention.

    axi_ns is the SoC read latency to the first data beat (also used for the write response). prefetched=True means
    the descriptor and the first operand tile were fetched while an older command computed (queue depth of 2 or more).
    """
    f = profile["target_freq_mhz"] / 1000.0                    # GHz, cycles per ns
    h = host_mhz / 1000.0
    beat = profile["axi_data_w"] // 8
    d = {key[len("pipe_depth_"):]: profile[key] for key in profile if key.startswith("pipe_depth_")}
    asyncd = bool(profile["clk_tensor_async"])
    mt, nt = tile_shape(profile)
    tiles = -(-m // mt) * -(-n // nt) if m >= mt else -(-n // nt)
    rate = 1.0 if precision == "int8" else fp_rate(profile)
    element = 1 if precision == "int8" else 2
    phases = {}
    phases["cdc_in"] = (2 / h + CDC_SYNC_CYCLES / f) if asyncd else 0.0
    desc_beats = -(-DESCRIPTOR_SCHEMA_BYTES["gemm"] // beat)
    phases["descriptor"] = 0.0 if prefetched else axi_ns + desc_beats / f
    phases["validate"] = (VALIDATE_BASE_CYCLES + d["ctrl"]) / f
    phases["first_operands"] = 0.0 if prefetched else axi_ns + (d["mem"] + SRAM_TURN_CYCLES) / f
    first = pipeline(profile)["first_result_cycles"]
    compute_cycles = tiles * k / rate + first
    weight_bytes = k * n * element
    stream_ns = weight_bytes / (beat * f)                       # B operand streamed once at one beat per cycle
    phases["compute"] = max(compute_cycles / f, stream_ns)
    out_bytes = m * n * element
    phases["write"] = axi_ns + -(-min(out_bytes, mt * nt * element) // beat) / f
    phases["cdc_out"] = (CDC_SYNC_CYCLES / h + 2 / f) if asyncd else 0.0
    phases["total"] = sum(phases.values())
    return phases


# ----------------------------------------------------------------------------------------------- clock activity
def clocked_fraction(profile, active_rows, active_cols=None, busy=1.0):
    """Fraction of PE flip-flops that receive clock edges with stage gating (row and column groups) during a tile.

    Without stage_clk_gate every PE of an active array is clocked. With it, only row and column groups that hold valid
    data are clocked, rounded up to cg_group, and only in busy cycles. First-order estimate of clock power.
    """
    rows, cols = profile["mac_row"], profile["mac_col"]
    active_cols = cols if active_cols is None else active_cols
    if not profile.get("stage_clk_gate"):
        return 1.0
    group = profile["cg_group"]
    r = min(rows, -(-active_rows // group) * group)
    c = min(cols, -(-active_cols // group) * group)
    return busy * (r * c) / (rows * cols)
