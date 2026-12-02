"""Generate shared C or SystemVerilog constants for the release-1 descriptor ABI."""

import argparse
import json
import sys
import re
import zlib
from pathlib import Path


LAYOUT_PATH = (
    Path(__file__).resolve().parents[1]
    / "doc"
    / "tensor_coprocessor"
    / "descriptor_layout.json"
)
HDS_PATH = LAYOUT_PATH.with_name("VLSIT_TENSOR_COPROCESSOR_HDS.md")


def validate_fields(fields, start, end):
    """Reject overlaps and out-of-range fields. Unlisted bytes are reserved."""
    names = set()
    position = start
    for name, offset, size in sorted(fields, key=lambda field: field[1]):
        if not re.fullmatch(r"[a-z][a-z0-9_]*", name) or name in names:
            raise ValueError(f"invalid or duplicate field name: {name}")
        if size < 1 or offset < position or offset + size > end:
            raise ValueError(f"invalid offset or width for {name}")
        names.add(name)
        position = offset + size


def constants(layout):
    align = layout["descriptor_alignment"]
    config_start = layout["config_offset"]
    ref_start = config_start + layout["config_bytes"]
    ref_bytes = 64
    if layout["byte_order"] != "little" or align != 64:
        raise ValueError("release-1 descriptors use little endian and 64-byte alignment")
    if config_start != 64 or ref_start != 128:
        raise ValueError("release-1 descriptor common header and config must be 64 bytes each")
    validate_fields(layout["header_fields"], 0, config_start)
    validate_fields(layout["tref_fields"], 0, ref_bytes)
    result = {
        "SCHEMA_MAJOR": layout["major"],
        "SCHEMA_MINOR": layout["minor"],
        "HEADER_BYTES": config_start,
        "DESCRIPTOR_ALIGNMENT": align,
        "CONFIG_OFFSET": config_start,
        "CONFIG_BYTES": layout["config_bytes"],
        "TREF_BYTES": ref_bytes,
        "MAX_DESCRIPTOR_BYTES": layout["max_descriptor_bytes"],
        "MAJOR_OPCODE": layout["major_opcode"],
    }
    if layout["major_opcode"] != 0x0B or layout["precision_ids"] != {"int8": 0, "bf16": 1, "fp16": 2}:
        raise ValueError("instruction opcode or precision IDs differ from release 1")
    result.update({f"PRECISION_{name.upper()}": value
                   for name, value in layout["precision_ids"].items()})

    def add_fields(prefix, fields):
        for name, offset, width in fields:
            result[f"{prefix}_{name.upper()}_OFFSET"] = offset
            result[f"{prefix}_{name.upper()}_BYTES"] = width

    add_fields("HEADER", layout["header_fields"])
    add_fields("TREF", layout["tref_fields"])

    tlas = layout["tlas_header"]
    if (tlas["size"], tlas["magic"], tlas["major"],
            tlas["feature_map_id"], tlas["state_format"]) != (64, "TLAS", 1, 0, 1):
        raise ValueError("TLAS header constants differ from release 1")
    validate_fields(tlas["fields"], 0, tlas["size"])
    result.update({
        "TLAS_HEADER_BYTES": tlas["size"],
        "TLAS_MAGIC_LE": int.from_bytes(tlas["magic"].encode("ascii"), "little"),
        "TLAS_MAJOR": tlas["major"],
        "TLAS_FEATURE_MAP_ID": tlas["feature_map_id"],
        "TLAS_STATE_FORMAT": tlas["state_format"],
        "TLAS_PAYLOAD_OFFSET": tlas["size"],
    })
    add_fields("TLAS", tlas["fields"])

    keys, names = set(), set()
    for schema in layout["schemas"]:
        name = schema["name"]
        key = (schema["operation"], schema["variant"])
        if key in keys or name in names or not re.fullmatch(r"[a-z][a-z0-9_]*", name):
            raise ValueError(f"duplicate or invalid schema: {name}")
        keys.add(key)
        names.add(name)
        validate_fields(schema["config"], config_start, ref_start)
        refs = schema["references"]
        fields = [(ref, ref_start + i * ref_bytes, ref_bytes) for i, ref in enumerate(refs)]
        lut_start = ref_start + len(refs) * ref_bytes
        lut_bytes = schema["inline_lut_bytes"]
        size = schema["size"]
        if lut_bytes not in (0, 256) or lut_start + lut_bytes != size or size % align:
            raise ValueError(f"schema size mismatch for {name}")
        validate_fields(fields, ref_start, size)
        prefix = name.upper()
        result[f"{prefix}_OPERATION_ID"] = key[0]
        result[f"{prefix}_VARIANT"] = key[1]
        result[f"{prefix}_SCHEMA_BYTES"] = size
        result[f"{prefix}_REF_END"] = lut_start
        add_fields(f"{prefix}_CFG", schema["config"])
        add_fields(f"{prefix}_REF", fields)
        if lut_bytes:
            add_fields(prefix, [("lut", lut_start, lut_bytes)])

    if keys != {(op, 0) for op in range(1, 10)} | {(4, 1), (1, 1), (1, 2)}:
        raise ValueError("schema set must cover OP-001..009, fused OP-004 and OP-001 weight-stream variants")
    if max(schema["size"] for schema in layout["schemas"]) != result["MAX_DESCRIPTOR_BYTES"]:
        raise ValueError("maximum descriptor size mismatch")
    return result


def status_constants(hds):
    """Read the normative status numbers from the HDS table."""
    marker = "| Status code | Symbol | Meaning |"
    if hds.count(marker) != 1:
        raise ValueError("expected one HDS status code table")
    table = hds.split(marker, 1)[1].lstrip("\n").split("\n\n", 1)[0]
    rows = table.splitlines()[1:]
    result = {}
    for row in rows:
        match = re.match(r"^\| `(0x[0-9a-fA-F]{4}_[0-9a-fA-F]{4})` \| `TC_([A-Z0-9_]+)` \|", row)
        if not match:
            raise ValueError(f"invalid HDS status row: {row}")
        code, name = match.groups()
        value = int(code.replace("_", ""), 16)
        if name in result or value in result.values():
            raise ValueError(f"duplicate HDS status: {name} / {code}")
        result[name] = value
    if result.get("STATUS_OK") != 0 or "ERR_AXI_TIMEOUT" in result:
        raise ValueError("HDS status table violates the selected result/reset ABI")
    return result


def capability_constants(profile):
    """Validate an explicit build's qualified operation/precision matrix."""
    mask = profile["algorithm_mask"]
    precision = profile["data_precision"]
    mode = profile["control_mode"]
    argmax = profile["argmax_impl"]
    xlen = profile["xlen"]
    rows = profile["qualified_precision_rows"]
    if any(type(value) is not int for value in (mask, precision, mode, argmax, xlen)):
        raise ValueError("build selectors must use integer encodings")
    if (not 1 <= mask <= 0x7f or not mask & 1 or precision not in (0, 1)
            or mode not in (0, 2) or argmax not in (0, 1) or xlen not in (32, 64)):
        raise ValueError("invalid release-1 build selectors")
    if mask & 0x02 and not mask & 0x04:
        raise ValueError("exact attention requires the normalization family")
    if (not isinstance(rows, list) or len(rows) != 9
            or any(type(row) is not int or not 0 <= row <= 7 for row in rows)):
        raise ValueError("qualified_precision_rows must contain nine 3-bit integers")

    family_bits = (0, 3, 5, 5, 1, 2, 2, 4, 6)
    structural_rows = (7, 7, 7, 7, 6, 6, 6, 1, 6)
    selected_precisions = 7 if precision else 1
    qualified_families = 0
    for op, (row, family, structural) in enumerate(zip(rows, family_bits, structural_rows), 1):
        legal = structural & selected_precisions
        if not mask & (1 << family) or (family == 5 and mode != 2):
            legal = 0
        if row & ~legal:
            raise ValueError(f"OP-{op:03d} qualifies an unavailable precision")
        if row:
            qualified_families |= 1 << family
    if qualified_families != mask:
        raise ValueError("each enabled family requires a qualified operation/precision pair")

    values = {
        "BUILD_ALGORITHM_MASK": mask,
        "BUILD_DATA_PREC": precision,
        "BUILD_CTRL_MODE": mode,
        "BUILD_ARGMAX_IMPL": argmax,
        "BUILD_XLEN": xlen,
    }
    values.update({f"BUILD_OP_{op:03d}_PRECISION_MASK": row for op, row in enumerate(rows, 1)})
    values.update(extended_constants(profile))
    return values


# Scalable-configuration keys (companion TENSOR_COPROCESSOR_SCALABLE_CONFIG.md section 2.3).
# A profile that names "profile_tier" is an extended profile and shall provide every key below.
EXTENDED_CHOICES = {
    "profile_tier": (0, 1, 2, 3),  # 0=S, 1=M, 2=L, 3=X
    "mac_row": tuple(range(4, 65, 4)),  # any multiple of 4 (companion section 11)
    "mac_col": tuple(range(4, 65, 4)),
    "array_count": tuple(range(1, 256)),  # the capability register field is 8 bits wide
    "array_grid_m": tuple(range(1, 256)),  # arrays are arranged grid_m by array_count / grid_m, which shall divide
    "tile_k": tuple(range(16, 1025, 16)),  # K depth of one tile, sizes the ping-pong buffers
    "max_row_len": tuple(range(1024, 65537, 1024)),  # PARA_MAX_SOFTMAX_ROW_LENGTH and the LayerNorm row width cap
    "ln_row_plan": (0, 1, 2),  # LayerNorm buffering: 0 streamed affine, 1 one row plus gamma/beta, 2 two rows plus gamma/beta
    "attn_contexts": (1, 2, 4),  # independent attention contexts held in SRAM
    "cmd_queue_depth": tuple(range(2, 9)),
    "axi_data_w": (64, 128, 256, 512),
    "wdec_mode": (0, 1, 2),  # 0=none, 1=lossless weight stream, 2=lossless plus 4/2-bit table weights
    "clk_gate": (0, 1),
    "operand_isolate": (0, 1),
    "pwr_domain": (0, 1, 2),  # 0=none, 1=switchable arrays, 2=switchable arrays and SRAM banks
    "bank_sleep": (0, 1),
    "pwr_handshake": (0, 1),
    "acc_chain": (0, 1),  # 1 = OP-001 can export and import the raw accumulator, for a K split
    # Timing closure options (companion section 10, DEC-086 to DEC-090). Depths are extra register ranks.
    "clk_tensor_async": (0, 1),  # 1 = datapath on its own clock, asynchronous to the host
    "acc_cs": (0, 1),  # 1 = INT8 accumulator in carry-save form, final adder in the drain
    "fp_numeric_mode": (0,),  # 0 = ordered RNE per k (DEC-068); 1 is reserved until a numeric contract exists
    "fp_acc_contexts": tuple(range(1, 9)),  # independent FP32 accumulators interleaved in one PE (C)
    "fp_acc_loop_stages": tuple(range(1, 9)),  # register ranks in the FP32 accumulate loop (L)
    "pipe_depth_input": (0, 1, 2),
    "pipe_depth_mul": tuple(range(0, 5)),
    "pipe_depth_drain": (0, 1, 2),
    "pipe_depth_epilogue": tuple(range(0, 13)),
    "pipe_depth_post": (0, 1, 2, 3),
    "pipe_depth_mem": tuple(range(0, 5)),
    "pipe_depth_xbar": (0, 1, 2, 3),
    "pipe_depth_ctrl": tuple(range(0, 9)),
    "stage_clk_gate": (0, 1),  # 1 = valid-driven clock gating of every pipeline rank and of PE row and column groups
    "cg_group": (1, 2, 4, 8),  # rows or columns of PEs behind one gating cell
    "timing_closure": (0, 1),  # 1 = the profile claims to close target_freq_mhz; check_tensor_spec.py verifies the claim
}
EXTENDED_RANGES = {"sram_bytes": (1024, 1 << 32), "pipeline_cuts": (0, 32),
                   "target_freq_mhz": (100, 4001), "dc_margin_pct": (0, 101)}
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "project_support/tensor_coprocessor"))
HOST_FMAX_MHZ_SS = 550  # worst cluster path 1.77 ns at SS (`project_support/reports/RV32_TIMING_REPORT.md` (Part E)); a shared clock cannot exceed it
CUT_BOUNDARIES = ("pipe_depth_input", "pipe_depth_mul", "pipe_depth_epilogue", "pipe_depth_post", "pipe_depth_mem")


def extended_constants(profile):
    """Validate the optional scalable-configuration keys and derive the profile identifier."""
    if "profile_tier" not in profile:
        return {}
    required = set(EXTENDED_CHOICES) | set(EXTENDED_RANGES)
    missing = sorted(required - set(profile))
    if missing:
        raise ValueError(f"extended profile is missing keys: {', '.join(missing)}")
    for key, legal in EXTENDED_CHOICES.items():
        if type(profile[key]) is not int or profile[key] not in legal:
            raise ValueError(f"invalid extended profile value for {key}")
    for key, (low, high) in EXTENDED_RANGES.items():
        if type(profile[key]) is not int or not low <= profile[key] < high:
            raise ValueError(f"invalid extended profile value for {key}")
    if profile["sram_bytes"] % 1024:
        raise ValueError("sram_bytes must be a multiple of 1024")
    if profile["pwr_domain"] and not profile["pwr_handshake"]:
        raise ValueError("a switchable power domain requires the power handshake")
    if profile["bank_sleep"] and not profile["pwr_handshake"]:
        raise ValueError("bank sleep requires the power handshake")
    if profile["pwr_domain"] == 2 and not profile["bank_sleep"]:
        raise ValueError("switchable SRAM banks require bank sleep support")
    if profile["wdec_mode"] and profile["axi_data_w"] < 128:
        raise ValueError("the weight decoder requires an AXI data width of at least 128 bits")
    # Legacy cut bits derive from the depths: bit k is set when the boundary has at least one extra rank.
    derived_cuts = sum(1 << bit for bit, key in enumerate(CUT_BOUNDARIES) if profile[key] > 0)
    if profile["pipeline_cuts"] != derived_cuts:
        raise ValueError("pipeline_cuts must equal the cut bits derived from the pipe_depth values")
    if not profile["data_precision"] and (profile["fp_acc_contexts"] != 1 or profile["fp_acc_loop_stages"] != 1):
        raise ValueError("a build without floating point has one accumulator context and one loop stage")
    if profile["target_freq_mhz"] > HOST_FMAX_MHZ_SS and not profile["clk_tensor_async"]:
        raise ValueError("a target above the host clock needs clk_tensor_async")
    if profile["stage_clk_gate"] and not profile["clk_gate"]:
        raise ValueError("stage clock gating needs the clock-gating cells of clk_gate")
    if profile["cg_group"] > min(profile["mac_row"], profile["mac_col"]):
        raise ValueError("cg_group cannot exceed the array rows or columns")
    if profile["array_count"] % profile["array_grid_m"]:
        raise ValueError("array_grid_m shall divide array_count")
    import tcop_sizing  # the capacity worksheet of HDS section 10.5, implemented once for the whole toolchain
    if profile["sram_bytes"] < tcop_sizing.sram_min_bytes(profile):
        raise ValueError("sram_bytes is below the worksheet minimum of the enabled modes")
    identity = {key: profile[key] for key in sorted(profile)
                if key not in ("profile_name", "_comment")}
    canonical = json.dumps(identity, sort_keys=True, separators=(",", ":")).encode("utf-8")
    values = {f"BUILD_{key.upper()}": profile[key] for key in (*EXTENDED_CHOICES, *EXTENDED_RANGES)}
    values["BUILD_MACS_PER_CYCLE"] = profile["mac_row"] * profile["mac_col"] * profile["array_count"]
    # FP accumulate rate per PE in sixteenths of an FMA per cycle: min(1, C / L).
    values["BUILD_FP_RATE_16"] = min(16, 16 * profile["fp_acc_contexts"] // profile["fp_acc_loop_stages"])
    values["BUILD_PIPE_LATENCY_CYCLES"] = sum(profile[key] for key in EXTENDED_CHOICES if key.startswith("pipe_depth_"))
    values["BUILD_PROFILE_ID"] = zlib.crc32(canonical)
    return values


def render(layout, values, output_format):
    notice = "// Generated from descriptor_layout.json and the tensor HDS status table."
    is_c = output_format == "c"
    if is_c:
        lines = [notice, "#ifndef TCOP_DESCRIPTOR_LAYOUT_H", "#define TCOP_DESCRIPTOR_LAYOUT_H"]
        lines += [f"#define TCOP_{name} {value}u" for name, value in values.items()]
    else:
        lines = [notice, "package tcop_descriptor_layout_pkg;"]
        lines += [f"  localparam int unsigned TCOP_{name} = "
                  f"{f'32{chr(39)}d{value}' if value > 0x7FFFFFFF else value};"
                  for name, value in values.items()]

    for function, suffix in (
        ("tcop_descriptor_schema_bytes", "SCHEMA_BYTES"),
        ("tcop_descriptor_ref_end", "REF_END"),
    ):
        lines.append("")
        if is_c:
            lines += [
                f"static inline unsigned {function}(unsigned operation, unsigned variant)",
                "{",
                "    switch (operation) {",
            ]
        else:
            lines += [
                f"  function automatic int unsigned {function}(",
                "      input int unsigned operation, input int unsigned variant);",
                "    case (operation)",
            ]
        for operation in range(1, 10):
            schemas = [s for s in layout["schemas"] if s["operation"] == operation]
            label = f"TCOP_{schemas[0]['name'].upper()}_OPERATION_ID"
            lines.append(f"    case {label}:" if is_c else f"      {label}: begin")
            for schema in schemas:
                prefix = f"TCOP_{schema['name'].upper()}"
                lines.append(f"        if (variant == {prefix}_VARIANT)")
                lines.append(f"          return {prefix}_{suffix};")
            lines.append("        break;" if is_c else "      end")
        if is_c:
            lines += ["    }", "    return 0;", "}"]
        else:
            lines += ["      default: return 0;", "    endcase", "    return 0;", "  endfunction"]
    lines += ["", "#endif" if is_c else "endpackage"]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--format", required=True, choices=("c", "sv"))
    parser.add_argument("--output", type=Path, help="Write generated constants to this file")
    parser.add_argument("--build-profile", type=Path, help="Include validated operation/precision rows")
    args = parser.parse_args()
    layout = json.loads(LAYOUT_PATH.read_text(encoding="utf-8"))
    values = constants(layout)
    values.update(status_constants(HDS_PATH.read_text(encoding="utf-8")))
    if args.build_profile is not None:
        values.update(capability_constants(json.loads(args.build_profile.read_text(encoding="utf-8"))))
    output = render(layout, values, args.format)
    if args.output is None:
        print(output, end="")
    else:
        args.output.write_text(output, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
