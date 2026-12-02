"""Check local tensor specification artifacts and numerical reference vectors."""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from struct import pack, unpack_from

from openpyxl import load_workbook

from audit_documentation import ROOT, anchors, links, target
from generate_tensor_descriptor_layout import capability_constants, constants, render, status_constants


DOCS = ROOT / "doc/tensor_coprocessor"
HDS = DOCS / "VLSIT_TENSOR_COPROCESSOR_HDS.md"
LOCAL_ARM = DOCS / "reference/md_doc/vlsit_axi_amba_axi_ihi0022h.md"


def read(path):
    return path.read_text(encoding="utf-8-sig")


def check_navigation():
    count = 0
    skips = {LOCAL_ARM, DOCS / "reference/md_doc/vlsit_cvxif_openhw_core_v_xif_v1_0_0.md"}
    for source in DOCS.rglob("*.md"):
        if source in skips or "review" in source.relative_to(DOCS).parts:
            continue
        for _, _, link in links(read(source)):
            kind, destination, anchor = target(source, link)
            if kind != "local":
                continue
            if destination == LOCAL_ARM and not destination.exists():
                continue
            if not destination.exists() or (
                anchor and destination.suffix == ".md" and anchor not in anchors(destination)
            ):
                raise ValueError(f"{source.name}: missing navigation target {link}")
            count += 1
    return count


def check_figures(hds):
    embedded = set()
    pattern = r"!\[[^\]\n]+\]\((figures/[^\s)]+\.svg)\).*?^```(?:json|wavedrom)\n(.*?)\n^```"
    for svg, block in re.findall(pattern, hds, flags=re.M | re.S):
        source = (DOCS / svg).with_suffix(".json")
        if source in embedded or json.loads(block) != json.loads(read(source)):
            raise ValueError(f"HDS figure source differs: {source.name}")
        embedded.add(source)
    expected = {
        (DOCS / link).with_suffix(".json")
        for link in re.findall(r"!\[[^\]\n]+\]\((figures/[^\s)]+\.svg)\)", hds)
    }
    if embedded != expected:
        raise ValueError("HDS figure links and embedded source coverage differ")
    return len(embedded)


def check_test_traceability(hds):
    verification = hds.split("\n## 15. ", 1)[1].split("\n## 16. ", 1)[0]
    traceability = hds.split("\n## 19. ", 1)[1].split("\n## 20. ", 1)[0]
    requirements = set(re.findall(r"^\| (REQ-[A-Z]+-\d{3}) \|",
                                  hds.split("\n## 19. ", 1)[0], re.M))
    evidence = set(re.findall(r"^\| ((?:TEST|SVA|COV)-\d{3}) \|", verification, re.M))

    planned = set()
    for test_id, refs in re.findall(r"^\| (TEST-\d{3}) \| ([^|]+)\|", verification, re.M):
        for prefix, first, suffix in re.findall(r"(REQ-[A-Z]+-)(\d{3})([./0-9]*)", refs):
            planned.add((prefix + first, test_id))
            if suffix.startswith(".."):
                for number in range(int(first) + 1, int(suffix[2:]) + 1):
                    planned.add((f"{prefix}{number:03d}", test_id))
            elif suffix.startswith("/"):
                planned.update((prefix + number, test_id) for number in suffix[1:].split("/"))

    traced = set()
    covered_requirements = set()
    for requirement, refs in re.findall(
        r"^\| (REQ-[A-Z]+-\d{3}) \| [^|]+\| ([^|]+)\|", traceability, re.M
    ):
        ids = set(re.findall(r"(?:TEST|SVA|COV)-\d{3}", refs))
        if requirement in covered_requirements or not ids or not ids <= evidence:
            raise ValueError(f"{requirement}: duplicate or invalid traceability row")
        covered_requirements.add(requirement)
        traced.update((requirement, item) for item in ids if item.startswith("TEST-"))

    if requirements != covered_requirements:
        raise ValueError("requirement IDs differ between HDS requirements and traceability matrix")
    if traced != planned:
        raise ValueError(f"test traceability differs: missing {sorted(planned - traced)}, "
                         f"extra {sorted(traced - planned)}")
    return len(covered_requirements), len(traced)


def check_waveform_ordering():
    overlaps = (
        ("Next K/V tile prefetch", "QK tile", "Output writes successful"),
        ("Row 1 prefetch", "Centered exp", "Row writes successful"),
        ("Row 1 prefetch", "Variance, epsilon and rsqrt", "Row writes successful"),
        ("Metadata tile 1 prefetch", "Paired MAC tile 0", "All C writes successful"),
        ("Token 1 Q/K/V prefetch", "S/z FP32 updates", "Context and checkpoint writes successful"),
    )

    def tracks(number, *, value_names=(), source_name=None):
        if source_name is None:
            source, = (DOCS / "figures").glob(f"wf{number:03d}_*.json")
        else:
            source = DOCS / "figures" / source_name
        rows = json.loads(read(source))["signal"]
        flat = (row for group in rows for row in (group[1:] if isinstance(group, list) else [group]))
        result = {}
        for row in flat:
            if row["name"] in value_names:
                labels = iter(row.get("data", []))
                values = {}
                label = None
                for cycle, sample in enumerate(row["wave"]):
                    if sample == "=":
                        label = next(labels, None)
                        if label is None:
                            raise ValueError(f"WF-{number:03d}: missing label for {row['name']}")
                    elif sample != ".":
                        label = None
                    if label is not None:
                        values[cycle] = label
                result[row["name"]] = values
                continue
            high = set()
            level = None
            for cycle, sample in enumerate(row["wave"]):
                if sample != ".":
                    level = sample
                if level == "1":
                    high.add(cycle)
            result[row["name"]] = high
        return result

    def require_order(number, wave, *names):
        for earlier, later in zip(names, names[1:]):
            if not wave[earlier] or not wave[later] or max(wave[earlier]) >= min(wave[later]):
                raise ValueError(f"WF-{number:03d}: {earlier} must precede {later}")

    for number, write_or_ready in ((1, "if003_output_writes_drained (conceptual)"),
                                   (4, "All output writes successful (conceptual)"),
                                   (9, "Global winner valid (conceptual)")):
        wave = tracks(number)
        require_order(number, wave, "o_xif_issue_resp_accept", "i_xif_commit_valid",
                      write_or_ready, "o_xif_result_valid")
        if len(wave["o_xif_issue_resp_accept"] & wave["o_xif_issue_ready"]) != 1:
            raise ValueError(f"WF-{number:03d}: expected one accepted instruction")

    wave = tracks(2)
    if (len(wave["i_xif_issue_valid"] & wave["o_xif_issue_ready"]) != 1
            or wave["i_xif_commit_valid"] != wave["i_xif_commit_kill"]
            or not wave["i_xif_commit_kill"]
            or any(wave[name] for name in ("o_xif_issue_resp_accept", "o_axi_tensor_arvalid",
                                           "o_xif_result_valid"))):
        raise ValueError("WF-002: issue rejection must be disposed without DMA or result")

    wave = tracks(3)
    ar = wave["o_axi_tensor_arvalid"] & wave["i_axi_tensor_arready"]
    r = wave["i_axi_tensor_rvalid"] & wave["o_axi_tensor_rready"]
    if (len(ar) != 1 or len(r) != 2 or wave["i_axi_tensor_rlast"] != {max(r)}
            or min(wave["i_axi_tensor_rvalid"]) <= max(ar)
            or not wave["i_axi_tensor_rvalid"] - wave["o_axi_tensor_rready"]):
        raise ValueError("WF-003: expected one address, held first beat and matching final beat")

    wave = tracks(5)
    require_order(5, wave, "i_xif_commit_valid", "Input read drained (conceptual)",
                  "o_xif_result_valid", "Owner reads err_valid=0 (conceptual)",
                  "Owner writes scalar_ack (conceptual)", "Scalar ack consumed in core (conceptual)")
    if (not wave["o_xif_result_valid"] <= wave["Busy visible in APB (conceptual)"]
            or wave["Error visible in APB (conceptual)"]):
        raise ValueError("WF-005: a valid zero must be published under the clean fence")

    wave = tracks(6, value_names=("i_apb_pstrb[3:0]",))
    apb = wave["i_apb_psel"] & wave["i_apb_penable"] & wave["o_apb_pready"]
    if len(apb) != 2 or min(apb) not in wave["i_apb_pwrite"] or max(apb) in wave["i_apb_pwrite"]:
        raise ValueError("WF-006: expected one APB write followed by one read")
    strobes = wave["i_apb_pstrb[3:0]"]
    if strobes.get(min(apb)) != "0xF" or strobes.get(max(apb)) != "0x0":
        raise ValueError("WF-006: full-word write strobe and inactive read strobe required")

    wave = tracks(7)
    first_ack = min(wave["o_quiesce_ack"])
    released = wave["i_rst_n_core"]
    first_reset = next((i for i in range(max(released)) if i not in released), None)
    read_start = wave["o_axi_arvalid"] & wave["i_axi_arready"]
    read_end = wave["i_axi_rvalid (last required read)"] & wave["o_axi_rready"]
    result = wave["o_xif_result_valid"] & wave["i_xif_result_ready"]
    accepted = wave["o_xif_issue_resp_accept"] & wave["i_xif_issue_valid"] & wave["o_xif_issue_ready"]
    if (first_reset is None or len(read_start) != 1 or len(read_end) != 1 or len(result) != 1
            or not max(read_start) < max(read_end) < max(result) < first_ack < first_reset
            or min(wave["drain_seen (reset controller)"]) not in range(first_ack, first_reset)
            or accepted & wave["i_quiesce_req"]
            or first_reset not in wave["i_quiesce_req"]):
        raise ValueError("WF-007: normal reset must follow quiesce acknowledgement and drain")

    result_fields = ("o_xif_result_data", "o_xif_result_rd", "o_xif_result_id")
    wave = tracks(8, value_names=result_fields)
    valid = wave["o_xif_result_valid"]
    fire = valid & wave["i_xif_result_ready"]
    if valid != set(range(min(valid), max(valid) + 1)) or fire != {max(valid)}:
        raise ValueError("WF-008: hold valid through one final result handshake")
    for field in result_fields:
        held = {wave[field].get(cycle) for cycle in valid}
        if len(held) != 1 or None in held:
            raise ValueError(f"WF-008: {field} changes while result is held")
    if not valid <= wave["o_xif_result_we"]:
        raise ValueError("WF-008: write-enable must stay asserted with the held result")

    wave = tracks(10, value_names=("o_xif_result_data", "IF-003 RRESP (conceptual)"))
    require_order(10, wave, "descriptor validated (conceptual)", "IF-003 operand AR handshake (conceptual)",
                  "IF-003 RLAST on final transfer (conceptual)", "all accepted traffic drained (conceptual)",
                  "APB publication ACK in core (conceptual)", "o_xif_result_valid")
    valid = wave["o_xif_result_valid"]
    read_beats = sorted(wave["IF-003 operand R handshake (conceptual)"])
    if (len(read_beats) != 2
            or wave["IF-003 RLAST on final transfer (conceptual)"] != {read_beats[-1]}
            or [wave["IF-003 RRESP (conceptual)"].get(beat) for beat in read_beats]
            != ["SLVERR", "OKAY"]):
        raise ValueError("WF-010: the first AXI beat faults and the matching final beat still drains")
    if (not valid <= wave["o_xif_result_we"]
            or {wave["o_xif_result_data"].get(cycle) for cycle in valid} != {"all-ones"}
            or valid & wave["i_xif_result_ready"] != {max(valid)}):
        raise ValueError("WF-010: hold the scalar error sentinel until one result handshake")

    wave = tracks(10, source_name="dec072_csr_publish.json")
    visible = wave["snapshot and err_valid readable"]
    require_order(10, wave, "AXI read fault drained", "publish request sent")
    require_order(10, wave, "publish ACK sent", "publish ACK observed in core",
                  "o_xif_result_valid")
    require_order(10, wave, "software reads error record", "software writes W1C",
                  "W1C observed in core")
    if (not visible or max(wave["publish request sent"]) >= min(visible)
            or not (wave["publish ACK sent"] | wave["software reads error record"]
                    | wave["software writes W1C"]) <= visible
            or len(wave["o_xif_result_valid"] & wave["i_xif_result_ready"]) != 1):
        raise ValueError("DEC-072 diagram: coherent APB publication must precede acknowledgement")

    for number, (prefetch, compute, writes) in enumerate(overlaps, 11):
        wave = tracks(number)
        accepts = wave["i_xif_issue_valid"] & wave["o_xif_issue_ready"] & wave["o_xif_issue_resp_accept"]
        commit = wave["i_xif_commit_valid"]
        result = wave["o_xif_result_valid"] & wave["i_xif_result_ready"]
        if (len(accepts) != 1 or len(commit) != 1 or len(result) != 1
                or not max(accepts) < min(commit) < min(wave["Descriptor fetch"])
                or not wave[prefetch] & wave[compute] or not max(wave[writes]) < min(result)):
            raise ValueError(f"WF-{number:03d}: issue, commit, overlap or completion ordering differs")
        if number == 14 and (
            max(wave["Full coefficient vector validated"] | wave["Metadata tile 0 validated"])
            >= min(wave["Numeric tile 0 request"])
            or max(wave["Metadata tile 1 validated"]) >= min(wave["Numeric tile 1 request"])
        ):
            raise ValueError("WF-014: sparse numeric request precedes validation")

    def coupled_accepts(number, wave):
        issue = wave["i_xif_issue_valid"] & wave["o_xif_issue_ready"] & wave["o_xif_issue_resp_accept"]
        register = wave["i_xif_register_valid"] & wave["o_xif_register_ready"]
        if (len(issue) != 2 or issue != register or not issue <= wave["i_xif_register_rs_valid"]
                or wave["o_xif_issue_ready"] != wave["o_xif_register_ready"]
                or any(wave["i_xif_issue_req_id"].get(cycle) is None
                       or wave["i_xif_issue_req_id"][cycle] != wave["i_xif_register_id"].get(cycle)
                       for cycle in issue)):
            raise ValueError(f"WF-{number:03d}: both accepted commands need coupled source capture")
        return sorted(issue)

    captured_ids = ("i_xif_issue_req_id", "i_xif_register_id", "i_xif_commit_id")
    wave = tracks(16, value_names=(*captured_ids, "descriptor_owner_xif_id (conceptual)",
                                   "o_xif_result_id"))
    issues = coupled_accepts(16, wave)
    header_ars = wave["o_axi_tensor_arvalid (header AR only)"] & wave["i_axi_tensor_arready"]
    commits = sorted(wave["i_xif_commit_valid"])
    result = wave["o_xif_result_valid (N)"] & wave["i_xif_result_ready"]
    if (len(commits) != 2 or len(header_ars) != 2 or wave["i_xif_commit_kill"]
            or max(wave["older_load_resolves_clean (conceptual)"]) >= commits[0]
            or not {commits[1], max(header_ars)} <= wave["compute_N_active (conceptual)"]
            or len(result) != 1 or min(result) <= max(header_ars)):
        raise ValueError("WF-016: descriptor overlap must follow delayed commit")
    for issue, commit, ar, owner in zip(issues, commits, sorted(header_ars), ("N", "N+1")):
        if (not issue < commit < ar or wave["i_xif_issue_req_id"].get(issue) != owner
                or wave["i_xif_commit_id"].get(commit) != owner
                or wave["descriptor_owner_xif_id (conceptual)"].get(ar) != owner):
            raise ValueError("WF-016: descriptor must use the matching authorized owner")
    if wave["o_xif_result_id"].get(min(result)) != "N":
        raise ValueError("WF-016: N+1 prefetch cannot supply the result for N")

    wave = tracks(17, value_names=captured_ids)
    issues = coupled_accepts(17, wave)
    kill = wave["i_xif_commit_kill"]
    if (wave["i_xif_commit_valid"] != wave["i_xif_commit_kill"] or not wave["i_xif_commit_kill"]
            or len(kill) != 1 or kill != wave["cva6_flush (conceptual)"]
            or not max(issues) < min(wave["older_load_exception (conceptual)"]) < min(kill)
            or [wave["i_xif_issue_req_id"].get(cycle) for cycle in issues] != ["N", "N+1"]
            or wave["i_xif_commit_id"].get(min(kill)) != "N (earliest affected)"
            or any(wave[name] for name in ("o_axi_tensor_arvalid", "o_axi_tensor_awvalid",
                                           "o_axi_tensor_wvalid", "o_xif_result_valid"))):
        raise ValueError("WF-017: pre-commit kill must produce no DMA or result")
    return 17


def check_csr():
    model = json.loads(read(DOCS / "tcop_regs.json"))
    workbook = load_workbook(DOCS / "TENSOR_COPROCESSOR_CSR.xlsx", read_only=True, data_only=True)
    rows = list(workbook["ASYNC_CSR"].values)
    workbook.close()
    config = {row[0]: row[1] for row in rows[:11] if row[0]}
    if config.get("Module Name") != model["module"] or config.get("Asynchronous") != str(model["async"]):
        raise ValueError("CSR module or clock mode differs")

    registers = {}
    header = next((i for i, row in enumerate(rows) if row[:2] == ("REGISTER", "OFFSET")), None)
    if header is None:
        raise ValueError("CSR workbook register table is missing")
    fields = None
    for name, offset, field, bits, kind, reset, *_ in rows[header + 1:]:
        if name:
            if name in registers:
                raise ValueError(f"duplicate CSR register: {name}")
            fields = {}
            registers[name] = (int(offset, 0), fields)
        if field:
            if fields is None or field in fields:
                raise ValueError(f"unexpected CSR field: {field}")
            fields[field] = (bits, kind, int(reset, 0))
    expected = {
        reg["name"]: (int(reg["offset"], 0),
                      {f["name"]: (f["bits"], f["type"], int(f["reset"], 0)) for f in reg["fields"]})
        for reg in model["registers"]
    }
    if registers != expected:
        raise ValueError("CSR addresses, field bits, types, or reset values differ")
    return len(registers)


def check_abi(hds):
    layout = json.loads(read(DOCS / "descriptor_layout.json"))
    values = constants(layout)
    isa = read(DOCS / "TENSOR_COPROCESSOR_INSTRUCTION_SET.md")
    section = isa.split("### 10.2 Fixed schema-size map", 1)[1].split("### 10.3", 1)[0]
    sizes = [
        (int(op), int(argmax or variant or 0), int(size))
        for op, argmax, variant, size in re.findall(
            r"^\| OP-(\d{3})[^|]*?(?:`PARA_ARGMAX_IMPL=(\d)`|`implementation_variant=(\d)`)?\s*\| (\d+) \|",
            section, flags=re.M
        )
    ]
    expected = [(s["operation"], s["variant"], s["size"]) for s in layout["schemas"]]
    if sorted(sizes) != sorted(expected):
        raise ValueError("ISA descriptor sizes differ from descriptor_layout.json")

    offsets = isa.split("#### Descriptor field offset summary", 1)[1].split("### 10.4", 1)[0]
    described = {}
    for op, variant, config, references, lut in re.findall(
        r"^\| OP-(\d{3})/(\d) \| ([^|]+) \| ([^|]+) \| ([^|]+) \|$", offsets, re.M
    ):
        key = (int(op), int(variant))
        if key in described:
            raise ValueError(f"duplicate descriptor byte map for {key}")
        described[key] = (
            [field.split(":") for field in config.split(", ")],
            [field.split(":") for field in references.split(", ")],
            lut,
        )
    if described.keys() != {(op, variant) for op, variant, _ in expected}:
        raise ValueError("ISA descriptor offset table does not cover all schema variants")

    fields = 0
    ref_start = layout["config_offset"] + layout["config_bytes"]
    for schema in layout["schemas"]:
        key = (schema["operation"], schema["variant"])
        config = [[name, str(offset), str(width)] for name, offset, width in schema["config"]]
        references = [[name, str(ref_start + 64 * index)]
                      for index, name in enumerate(schema["references"])]
        lut_bytes = schema["inline_lut_bytes"]
        lut = f"{schema['size'] - lut_bytes}:{lut_bytes}" if lut_bytes else "-"
        if described[key] != (config, references, lut):
            raise ValueError(f"ISA field offsets differ from descriptor_layout.json for OP-{key[0]:03d}/{key[1]}")
        fields += len(config) + len(references) + bool(lut_bytes)

    example = isa.split("##### Issuing the worked command from privileged CPU code", 1)[1]
    example = example.split("#### OP-009 BF16 RESET", 1)[0]
    words = [int(word, 16) for word in re.findall(r"^\.word (0x[0-9a-fA-F]{8})\b", example, re.M)]
    expected_words = [(3 << 25) | (rs2 << 20) | (10 << 15) | (12 << 7) | layout["major_opcode"]
                      for rs2 in (11, 0)]
    if words != expected_words:
        raise ValueError("worked ISA assembly words differ from the RV32/RV64 OP-003 field map")
    return len(sizes), len(values) + len(status_constants(hds)), fields


def check_build_capability():
    profile = {
        "algorithm_mask": 0x7f,
        "data_precision": 1,
        "control_mode": 2,
        "argmax_impl": 1,
        "xlen": 64,
        "qualified_precision_rows": [7, 7, 7, 7, 2, 6, 6, 1, 6],
    }
    values = capability_constants(profile)
    if values["BUILD_OP_005_PRECISION_MASK"] != 2 or values["BUILD_ARGMAX_IMPL"] != 1:
        raise ValueError("qualified attention/ARGMAX profile changed")
    minimal = dict(profile, algorithm_mask=1, data_precision=0, control_mode=0,
                   argmax_impl=0, xlen=32, qualified_precision_rows=[1, 0, 0, 0, 0, 0, 0, 0, 0])
    capability_constants(minimal)

    invalid_overrides = (
        {"control_mode": 0},  # Scalar opcodes require mode 2.
        {"control_mode": 1},
        {"algorithm_mask": 0x7b},  # Attention requires normalization.
        {"qualified_precision_rows": [7, 7, 7, 7, 2, 6, 6, 2, 6]},  # Sparse BF16.
        {"qualified_precision_rows": [7, 7, 7, 7, 0, 6, 6, 1, 6]},  # Empty enabled family.
    )
    for overrides in invalid_overrides:
        try:
            capability_constants(dict(profile, **overrides))
        except ValueError:
            continue
        raise ValueError(f"invalid build profile accepted: {overrides}")

    tiers = {name: json.loads(read(DOCS / f"profiles/tcop_tier_{name}.json")) for name in "smlx"}
    derived = {name: capability_constants(tier) for name, tier in tiers.items()}
    if len({item["BUILD_PROFILE_ID"] for item in derived.values()}) != 4:
        raise ValueError("tier profile identifiers are not distinct")
    if [derived[name]["BUILD_MACS_PER_CYCLE"] for name in "smlx"] != [64, 256, 4096, 16384]:
        raise ValueError("tier MAC counts changed")
    if capability_constants(dict(tiers["m"], profile_name="RENAMED"))["BUILD_PROFILE_ID"] != \
            derived["m"]["BUILD_PROFILE_ID"]:
        raise ValueError("profile identifier depends on the profile name")
    invalid_extended = (
        {"pwr_domain": 1, "pwr_handshake": 0},  # Switchable domain needs the SoC handshake.
        {"pwr_domain": 2, "bank_sleep": 0},  # Switchable SRAM needs bank sleep.
        {"wdec_mode": 1, "axi_data_w": 64},  # Decoder needs a 128-bit or wider port.
        {"mac_row": 10},  # not a multiple of 4
        {"sram_bytes": 1000},
        {"clk_gate": 2},
    )
    for overrides in invalid_extended:
        try:
            capability_constants(dict(tiers["m"], **overrides))
        except ValueError:
            continue
        raise ValueError(f"invalid extended profile accepted: {overrides}")
    partial = {key: value for key, value in tiers["m"].items() if key != "wdec_mode"}
    try:
        capability_constants(partial)
    except ValueError:
        return values
    raise ValueError("extended profile with a missing key accepted")


def check_c_encoder(hds, compiler):
    layout = json.loads(read(DOCS / "descriptor_layout.json"))
    values = constants(layout)
    values.update(status_constants(hds))
    values.update(check_build_capability())
    source = r'''
#include <stdio.h>
#include "tcop_descriptor_encode.h"
#include "tcop_dma_span.h"

#define CHECK(condition) do { \
    if (!(condition)) { fprintf(stderr, "line %d: %s\n", __LINE__, #condition); return 1; } \
} while (0)

int main(void)
{
    CHECK(TCOP_BUILD_ALGORITHM_MASK == 0x7fu);
    CHECK(TCOP_BUILD_CTRL_MODE == 2 && TCOP_BUILD_XLEN == 64);
    CHECK(TCOP_BUILD_ARGMAX_IMPL == 1);
    CHECK(TCOP_BUILD_OP_005_PRECISION_MASK == (1u << TCOP_PRECISION_BF16));
    const struct {
        unsigned operation, variant, bytes, references, precision;
    } schemas[] = {
        {1, 0, 832, 7, 0}, {1, 1, 896, 8, 0}, {1, 2, 896, 8, 0},
        {2, 0, 640, 4, 0}, {3, 0, 192, 1, 0},
        {4, 0, 192, 1, 1}, {4, 1, 384, 4, 2}, {5, 0, 448, 5, 1},
        {6, 0, 320, 3, 2}, {7, 0, 384, 4, 1}, {8, 0, 896, 8, 0},
        {9, 0, 512, 6, 2},
    };
    const uint32_t sample_extents[4] = {1, 2, 3, 4};
    const uint64_t sample_strides[4] = {UINT64_C(0x100000000), UINT64_C(0x200000000), 64, 2};
    const uint8_t expected_tref[64] = {
        0x88, 0x77, 0x66, 0x55, 0x44, 0x33, 0x22, 0x11,
        8, 7, 6, 5, 4, 3, 2, 1,
        [16] = 1, [20] = 2, [24] = 3, [28] = 4,
        [36] = 1, [44] = 2, [48] = 64, [56] = 2,
    };
    for (size_t i = 0; i < sizeof schemas / sizeof schemas[0]; ++i) {
        unsigned op = schemas[i].operation;
        unsigned variant = schemas[i].variant;
        unsigned size = schemas[i].bytes;
        unsigned precision = schemas[i].precision;
        unsigned ref_end = 128 + 64 * schemas[i].references;
        uint8_t buffer[904];
        uint8_t expected_buffer[904];
        const uint8_t header[64] = {
            0x54, 0x43, 0x4f, 0x50, 1, 0, 0, 0, 64, 0, op, precision,
            size & 0xff, size >> 8, 0, 0, variant,
        };
        CHECK(tcop_descriptor_schema_bytes(op, variant) == size);
        CHECK(tcop_descriptor_ref_end(op, variant) == ref_end);
        CHECK(op == 1 || op == 4 || tcop_descriptor_schema_bytes(op, 1) == 0);
        CHECK(op == 1 || tcop_descriptor_schema_bytes(op, 2) == 0);
        memset(buffer, 0xa5, sizeof buffer);
        memset(expected_buffer, 0xa5, sizeof expected_buffer);
        CHECK(!tcop_init_descriptor(buffer, size - 1, op, precision, variant));
        CHECK(memcmp(buffer, expected_buffer, sizeof buffer) == 0);
        CHECK(tcop_init_descriptor(buffer, sizeof buffer, op, precision, variant));
        memset(expected_buffer, 0, size);
        memcpy(expected_buffer, header, sizeof header);
        CHECK(tcop_validate_descriptor_header(buffer, sizeof header, op, precision, variant) == 0);
        CHECK(memcmp(buffer, expected_buffer, sizeof buffer) == 0);
        for (unsigned slot = 128; slot < ref_end; slot += 64) {
            CHECK(tcop_encode_tref(buffer, size, slot, UINT64_C(0x1122334455667788),
                                  UINT64_C(0x0102030405060708), sample_extents, sample_strides));
            memcpy(expected_buffer + slot, expected_tref, sizeof expected_tref);
        }
        CHECK(!tcop_encode_tref(buffer, size, ref_end, 0, 0, sample_extents, sample_strides));
        CHECK(memcmp(buffer, expected_buffer, sizeof buffer) == 0);
    }
    CHECK(tcop_descriptor_schema_bytes(0, 0) == 0);
    CHECK(tcop_descriptor_schema_bytes(10, 0) == 0);
    CHECK(tcop_descriptor_schema_bytes(4, 2) == 0);
    CHECK(tcop_descriptor_schema_bytes(1, 3) == 0);
    CHECK(TCOP_GEMM_BITMAP_REF_B_INDEX_OFFSET == 576 && TCOP_GEMM_BITMAP_LUT_OFFSET == 640);
    CHECK(TCOP_GEMM_TABLE_REF_B_INDEX_OFFSET == 576 && TCOP_GEMM_TABLE_LUT_OFFSET == 640);
    CHECK(TCOP_GEMM_BITMAP_VARIANT == 1 && TCOP_GEMM_TABLE_VARIANT == 2);

    uint8_t descriptor[192];
    const uint8_t expected[192] = {
        0x54, 0x43, 0x4f, 0x50, 1, 0, 0, 0, 64, 0, 3, 0, 192, 0, 0, 0, 0,
        [129] = 0x10, [132] = 1, [136] = 64, [144] = 3, [160] = 1,
    };
    const uint32_t extent[4] = {3, 0, 0, 0};
    const uint64_t stride[4] = {1, 0, 0, 0};
    uint32_t word;
    memset(descriptor, 0xff, sizeof descriptor);
    CHECK(tcop_init_descriptor(descriptor, sizeof descriptor, 3, 0, 0));
    CHECK(tcop_encode_tref(descriptor, sizeof descriptor, TCOP_REDUCE_REF_INPUT_OFFSET,
                          UINT64_C(0x100001000), 64, extent, stride));
    CHECK(memcmp(descriptor, expected, sizeof expected) == 0);
    CHECK(tcop_encode_instruction_word(32, 3, 0, 12, 10, 11, &word) && word == 0x06b5060bu);
    CHECK(tcop_encode_instruction_word(64, 3, 0, 12, 10, 0, &word) && word == 0x0605060bu);
    CHECK(tcop_validate_descriptor_header(descriptor, 64, 3, 0, 0) == 0);
    descriptor[16] = 1;
    CHECK(tcop_validate_descriptor_header(descriptor, 64, 3, 0, 0) == 2);
    descriptor[17] = 1;
    CHECK(tcop_validate_descriptor_header(descriptor, 64, 3, 0, 0) == 1);

    uint8_t gemm[832];
    CHECK(tcop_init_descriptor(gemm, sizeof gemm, 1, 0, 0));
    CHECK(TCOP_GEMM_LUT_OFFSET == 576);
    CHECK(!tcop_encode_tref(gemm, sizeof gemm, TCOP_GEMM_LUT_OFFSET,
                           UINT64_C(0x100001000), 64, extent, stride));
    CHECK(gemm[576] == 0);

    struct tcop_dma_range range;
    const struct tcop_dma_range aperture = {UINT64_C(0xfffff000), UINT64_C(0x100000000)};
    CHECK(tcop_check_aligned_incr_burst(0xffffffe0u, 0, 5, 32, 32, aperture, &range));
    CHECK(range.start == UINT64_C(0xffffffe0) && range.end == UINT64_C(0x100000000));
    CHECK(!tcop_check_aligned_incr_burst(0xffffffe0u, 1, 5, 32, 32, aperture, &range));
    CHECK(tcop_check_addressable_dma_range(0xffffffc0u, 64, 64, 64, 32, &range));
    CHECK(tcop_dma_range_in_aperture(range, aperture));
    CHECK(!tcop_check_addressable_dma_range(0xffffffc0u, 128, 64, 64, 32, &range));
    CHECK(!tcop_check_addressable_dma_range(UINT64_MAX - 63, 64, 64, 64, 64, &range));
    CHECK(!tcop_check_dma_range(0xffffefc0u, 64, 64, 64, 32, aperture, &range));
    CHECK(range.start == UINT64_C(0xffffffc0) && range.end == UINT64_C(0x100000000));
    CHECK(tcop_check_addressable_dma_range(0xffffefc0u, 64, 64, 64, 32, &range));
    CHECK(!tcop_dma_range_in_aperture(range, aperture));
    return 0;
}
'''
    support = ROOT / "project_support/tensor_coprocessor"
    with tempfile.TemporaryDirectory(prefix="tcop-abi-") as directory:
        work = Path(directory)
        (work / "tcop_descriptor_layout.h").write_text(render(layout, values, "c"), encoding="ascii")
        (work / "fixture.c").write_text(source, encoding="ascii")
        fixture = work / "fixture.exe"
        commands = (
            [compiler, "-std=c11", "-Wall", "-Wextra", "-Werror", "-I", str(work),
             "-I", str(support), str(work / "fixture.c"), "-o", str(fixture)],
            [str(fixture)],
        )
        for command in commands:
            result = subprocess.run(command, capture_output=True, text=True, cwd=work)
            if result.returncode:
                raise ValueError(f"C ABI fixture failed: {result.stderr.strip()}")


def check_sv_package(hds, compiler):
    layout = json.loads(read(DOCS / "descriptor_layout.json"))
    values = constants(layout)
    values.update(status_constants(hds))
    values.update(check_build_capability())
    checks = [
        '    if (TCOP_HEADER_BYTES !== 64 || TCOP_HEADER_IMPLEMENTATION_VARIANT_OFFSET !== 16)',
        '      $fatal(1, "common header extent or variant byte changed");',
        '    if (tcop_descriptor_ref_end(1, 0) !== 576 || TCOP_GEMM_LUT_OFFSET !== 576)',
        '      $fatal(1, "GEMM TREF/LUT boundary changed");',
        '    if (TCOP_LINEAR_ATTENTION_REF_STATE_OUTPUT_OFFSET !== 448 ||',
        '        TCOP_TLAS_PROCESSED_TOKEN_COUNT_OFFSET !== 24 || TCOP_TLAS_PAYLOAD_OFFSET !== 64)',
        '      $fatal(1, "OP-009 state checkpoint offsets changed");',
        '    if (TCOP_ERR_DESCRIPTOR_FORMAT !== 1 || TCOP_ERR_DESCRIPTOR_MODE !== 2)',
        '      $fatal(1, "descriptor error ABI changed");',
        '    if (TCOP_BUILD_OP_005_PRECISION_MASK !== 2 || TCOP_BUILD_ARGMAX_IMPL !== 1)',
        '      $fatal(1, "qualified build capability mismatch");',
    ]
    # Fixed ISA schema sizes also exercise the compiled package lookup functions.
    sizes = (0, 832, 640, 192, 192, 448, 320, 384, 896, 512)
    for op, size in enumerate(sizes):
        checks.append(f'    if (tcop_descriptor_schema_bytes({op}, 0) !== {size}) '
                      f'$fatal(1, "schema size for OP-{op:03d}");')
        checks.append(f'    if (tcop_descriptor_schema_bytes({op}, 1) !== {384 if op == 4 else 896 if op == 1 else 0}) '
                      f'$fatal(1, "schema variant for OP-{op:03d}");')
    for name, expected in values.items():
        checks.append(f'    if (TCOP_{name} !== 32\'d{expected}) $fatal(1, "TCOP_{name}");')
    source = "\n".join([
        "module check_tcop_sv_abi;",
        "  import tcop_descriptor_layout_pkg::*;",
        "  initial begin",
        *checks,
        '    $display("PASS SystemVerilog ABI package");',
        "    $finish;",
        "  end",
        "endmodule",
    ])

    verilator = Path(shutil.which(compiler) or compiler).resolve(strict=True)
    cxx = shutil.which("g++")
    if cxx is None:
        raise ValueError("g++ must be on PATH for the SystemVerilog ABI fixture")
    env = os.environ.copy()
    toolbox = verilator.parent.parent
    root = Path(env.get("VERILATOR_ROOT", toolbox / "share/verilator"))
    include = root / "include"
    env["VERILATOR_ROOT"] = str(root)
    env["PATH"] = os.pathsep.join((str(verilator.parent), str(toolbox / "lib"), env.get("PATH", "")))

    def run(command, work):
        result = subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                                cwd=work, env=env, timeout=60)
        if result.returncode:
            raise ValueError(f"SystemVerilog ABI fixture failed in {Path(command[0]).name} ({result.returncode}): "
                             f"{result.stdout.strip()} {result.stderr.strip()}")
        return result.stdout

    with tempfile.TemporaryDirectory(prefix=".tcop-sv-", dir=ROOT) as directory:
        work = Path(directory)
        package = work / "layout.sv"
        fixture = work / "fixture.sv"
        obj = work / "obj"
        binary = work / "fixture.exe"
        package.write_text(render(layout, values, "sv"), encoding="ascii")
        fixture.write_text(source, encoding="ascii")
        run([str(verilator), "--cc", "--main", "--timing", "--top-module", "check_tcop_sv_abi",
             "--Mdir", str(obj), str(package), str(fixture)], work)
        runtime = [include / name for name in ("verilated.cpp", "verilated_threads.cpp", "verilated_timing.cpp")]
        sources = sorted(obj.glob("*.cpp")) + runtime
        run([cxx, "-std=c++20", "-O0", "-DVL_TIME_CONTEXT", "-I", str(obj), "-I", str(include),
             "-I", str(include / "vltstd"), *map(str, sources), "-o", str(binary)], work)
        if "PASS SystemVerilog ABI package" not in run([str(binary)], work):
            raise ValueError("SystemVerilog ABI fixture did not report completion")
    return len(values)


def check_scalable_config():
    """Check the compiler-side profile helpers and the weight-decoder reference of the scalable companion."""
    sys.path.insert(0, str(ROOT / "project_support/tensor_coprocessor"))
    import tcop_wdec_reference as wdec
    from tcop_profile import Profile, choose_weight_variant, plan_gemm_chunks

    profiles = {name: Profile.load(DOCS / f"profiles/tcop_tier_{name}.json") for name in "smlx"}
    # HDS section 8.1 worked example: M=1,024 by N=4,096 on a 16-by-16 build is four M=256 chunks.
    expected = [(0, 256, 0, 4096), (256, 256, 0, 4096), (512, 256, 0, 4096), (768, 256, 0, 4096)]
    if plan_gemm_chunks(profiles["m"], 1024, 4096, 4096) != expected:
        raise ValueError("tier M chunk plan differs from the HDS worked example")
    if plan_gemm_chunks(profiles["x"], 1024, 4096, 4096) != [(0, 1024, 0, 4096)]:
        raise ValueError("tier X should need no chunking for the same GEMM")
    try:
        plan_gemm_chunks(profiles["s"], 8, 8, 16385)
    except ValueError:
        pass
    else:
        raise ValueError("K above the cap must fall back to the host")
    if profiles["s"].supports(5, "bf16") or not profiles["m"].supports(5, "bf16") or profiles["m"].supports(5, "int8"):
        raise ValueError("operation/precision support differs from the tier profiles")

    seed = 12345
    def rand():
        nonlocal seed
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        return seed
    k, n = 300, 7
    sparse = [[0 if rand() % 4 else rand() % 255 - 128 for _ in range(n)] for _ in range(k)]
    stream, offsets = wdec.encode_bitmap(sparse)
    if wdec.decode_bitmap(stream, offsets, k) != sparse:
        raise ValueError("bitmap weight stream does not round-trip")
    palette = (-3, 0, 7, 100)
    table = [[palette[rand() % 4] for _ in range(n)] for _ in range(k)]
    if wdec.decode_table(wdec.encode_table_exact(table), k, n) != table:
        raise ValueError("table weight stream does not round-trip")
    if wdec.bitmap_bytes_per_group(48) != 24 or wdec.TABLE_GROUP_BYTES != 144:
        raise ValueError("weight stream group sizes changed")
    corrupt = bytearray(stream)
    corrupt[0] ^= 0xFF
    try:
        wdec.decode_bitmap(bytes(corrupt[:-1]), offsets, k)
    except ValueError:
        pass
    else:
        raise ValueError("a truncated weight stream was accepted")
    if choose_weight_variant(profiles["s"], 4096, 2000, 2200, 4096) != 0:
        raise ValueError("a build without a decoder must use raw weights")
    if choose_weight_variant(profiles["x"], 4096, 5000, 2200, 4096) != 2:
        raise ValueError("variant choice must follow the smallest stream")

    # K split through the accumulator chain (DEC-085).
    from tcop_gemm_reference import fp_gemm_dot
    from tcop_profile import int8_carry_limit, plan_gemm_commands
    chain = plan_gemm_commands(profiles["m"], 4, 8, 40000)
    if [(c["k0"], c["k_len"], c["acc_in"], c["acc_out"]) for c in chain] != [
            (0, 13334, 0, 1), (13334, 13333, 1, 1), (26667, 13333, 1, 0)]:
        raise ValueError("tier M K-chain plan differs from the DEC-085 rule")
    if [c["k_len"] for c in plan_gemm_commands(profiles["m"], 4, 8, 1000)] != [1000]:
        raise ValueError("a K within the cap must stay one command")
    for label, args in (("no chain build", (profiles["s"], 4, 8, 40000)),
                        ("INT8 total above the 32-bit range", (profiles["m"], 4, 8, 131072))):
        try:
            plan_gemm_commands(*args)
        except ValueError:
            continue
        raise ValueError(f"K chain accepted for: {label}")
    if len(plan_gemm_commands(profiles["m"], 4, 8, 131071)) != 8 or len(plan_gemm_commands(profiles["m"], 4, 8, 200000, "bf16")) != 13:
        raise ValueError("K chain length differs from ceil(K / cap)")
    limit = int8_carry_limit(16384)
    if limit + 16384 * 16384 != (1 << 31) - 1 or int8_carry_limit(16384, 48) <= limit:
        raise ValueError("INT8 carried-accumulator limit is wrong")
    # Integer chain is exact: splitting K and carrying the accumulator equals one dot product.
    values_a = [rand() % 256 - 128 for _ in range(90)]
    values_b = [rand() % 256 - 128 for _ in range(90)]
    carried = 0
    for lo, hi in ((0, 31), (31, 60), (60, 90)):
        carried += sum(x * y for x, y in zip(values_a[lo:hi], values_b[lo:hi]))
    if carried != sum(x * y for x, y in zip(values_a, values_b)):
        raise ValueError("integer K chain is not exact")
    # FP chain is bit exact: FP32 export, then FP32 start, equals one command (no addend path in between).
    palette = (0x3F80, 0x4000, 0xBF80, 0x3F00, 0x3E80, 0xC040, 0x3FC0)
    fa = [palette[rand() % 7] for _ in range(40)]
    fb = [palette[rand() % 7] for _ in range(40)]
    whole = fp_gemm_dot(fa, fb, "bf16")
    state = 0
    for lo, hi in ((0, 13), (13, 27)):
        state, status = fp_gemm_dot(fa[lo:hi], fb[lo:hi], "bf16", acc_start=state, export_accumulator=True)
        if status != "TC_STATUS_OK":
            raise ValueError("FP accumulator export failed")
    if fp_gemm_dot(fa[27:], fb[27:], "bf16", acc_start=state) != whole:
        raise ValueError("FP K chain differs from one command")
    if fp_gemm_dot(fa[:3], fb[:3], "bf16", acc_start=0x7F800000, export_accumulator=True)[1] != "TC_ERR_NUMERIC_NONFINITE":
        raise ValueError("a carried infinity must be a numeric error")

    # Timing-closure profiles (DEC-086 to DEC-089): every profile that claims closure meets the model minimums.
    sys.path.insert(0, str(ROOT / "project_support/reports/tensor_1ghz_2026-11-30/scripts"))
    import timing_model
    fast = {name: Profile.load(DOCS / f"profiles/tcop_tier_{name}_1ghz.json") for name in "smlx"}
    for name, profile in fast.items():
        data = profile.data
        if not data["timing_closure"] or (data["target_freq_mhz"], data["dc_margin_pct"]) != (1000, 30):
            raise ValueError(f"tier {name} 1 GHz profile does not claim the DEC-086 target")
        need = timing_model.required_depths(data["target_freq_mhz"] / 1000.0, data["dc_margin_pct"] / 100.0)
        for key, boundary in (("pipe_depth_input", "input"), ("pipe_depth_mul", "mul"), ("pipe_depth_drain", "drain"),
                              ("pipe_depth_epilogue", "epilogue"), ("pipe_depth_post", "post"),
                              ("pipe_depth_ctrl", "control")):
            if data[key] < need[boundary]:
                raise ValueError(f"tier {name}: {key} {data[key]} is below the model minimum {need[boundary]}")
        if data["pipe_depth_xbar"] < timing_model.xbar_depth(name.upper(), 1.0, 0.3):
            raise ValueError(f"tier {name}: global wire ranks below the model minimum")
        if need["int8_acc"] == "carry-save" and not data["acc_cs"]:
            raise ValueError(f"tier {name}: the INT8 accumulator adder does not fit the target")
        if need["int8_acc"] == "none fits":
            raise ValueError(f"tier {name}: no INT8 accumulator form fits the target")
        if data["data_precision"] and data["fp_acc_loop_stages"] < need["fp_L"]:
            raise ValueError(f"tier {name}: FP accumulate loop has fewer ranks than the model needs")
        if data["fp_acc_contexts"] < data["fp_acc_loop_stages"]:
            raise ValueError(f"tier {name}: a 1 GHz profile shall interleave at least L contexts")
        if profile.fp_rate() != 1.0 and data["data_precision"]:
            raise ValueError(f"tier {name}: FP rate below one FMA per cycle")
    if len({profile.profile_id for profile in fast.values()} | {profile.profile_id for profile in profiles.values()}) != 8:
        raise ValueError("eight tier profiles shall have distinct identifiers")
    if any(profiles[name].data["timing_closure"] for name in "smlx"):
        raise ValueError("the bring-up tier profiles make no timing claim")
    # A profile that claims closure must reject a lower depth: the checker would catch it.
    broken = dict(fast["m"].data, pipe_depth_epilogue=2)
    if timing_model.required_depths(1.0, 0.3)["epilogue"] <= broken["pipe_depth_epilogue"]:
        raise ValueError("timing check cannot detect a too-shallow epilogue")
    # Selection options stay legal or illegal as specified.
    for override, label in (({"clk_tensor_async": 0}, "target above the host clock on the shared clock"),
                            ({"fp_numeric_mode": 1}, "reserved FP numeric mode"),
                            ({"pipeline_cuts": 0}, "cut bits not derived from depths"),
                            ({"fp_acc_contexts": 9}, "nine contexts"),
                            ({"pipe_depth_epilogue": 13}, "epilogue depth out of range")):
        try:
            capability_constants(dict(fast["m"].data, **override))
        except ValueError:
            continue
        raise ValueError(f"illegal timing option accepted: {label}")
    try:
        capability_constants(dict(profiles["s"].data, fp_acc_contexts=2))
    except ValueError:
        pass
    else:
        raise ValueError("a build without floating point accepted two accumulator contexts")
    if fast["m"].fp_rate() != 1.0 or Profile(dict(fast["m"].data, fp_acc_contexts=2)).fp_rate() != 0.5:
        raise ValueError("FP rate min(1, C / L) is wrong")

    # FP accumulate lane schedule (REQ-TIME-003): C contexts, L ranks, one issue per cycle, a context issues
    # again only when its previous result is available. Completion matches the HDS formula and the rate is C / L.
    def lane_cycles(contexts, loop, features):
        ready = [0] * contexts
        issued = [0] * contexts
        cycle = last = 0
        while min(issued) < features:
            # Periodic schedule of the HDS: serve the ready context with the fewest issued features first.
            ready_slots = [slot for slot in range(contexts) if issued[slot] < features and ready[slot] <= cycle]
            if ready_slots:
                slot = min(ready_slots, key=lambda s: (issued[s], s))
                issued[slot] += 1
                ready[slot] = cycle + loop
                last = max(last, ready[slot])
            cycle += 1
        return last

    for contexts, loop, features in ((1, 4, 64), (4, 4, 64), (2, 5, 40), (8, 3, 17), (3, 3, 100)):
        formula = (features - 1) * max(loop, contexts) + (contexts - 1) + loop
        if lane_cycles(contexts, loop, features) != formula:
            raise ValueError(f"FP lane schedule differs from the HDS formula for C={contexts}, L={loop}")

    # Capability registers: every tier maps to words that fit their fields, and the words differ per tier.
    words = {name: profile.capability_registers(DOCS / "tcop_regs.json") for name, profile in profiles.items()}
    if any(sorted(item) != [0x28, 0x2C, 0x30, 0x34, 0x38, 0x44] for item in words.values()):
        raise ValueError("capability register set differs from offsets 0x28 to 0x38 and 0x44")
    if any(words[name][0x28] != profiles[name].profile_id for name in words):
        raise ValueError("tcop_cap_id differs from the profile identifier")
    if len({tuple(sorted(item.items())) for item in words.values()}) != 4:
        raise ValueError("tier capability words are not distinct")
    geom = words["m"][0x2C]
    if (geom & 0xFF, geom >> 8 & 0xFF, geom >> 16 & 0xFF, geom >> 24 & 0xF, geom >> 28) != (16, 16, 1, 2, 1):
        raise ValueError("tier M tcop_cap_geom differs from its profile")
    if words["x"][0x34] != 2048:
        raise ValueError("tier X tcop_cap_sram differs from its profile")
    return len(profiles)


def check_sizing():
    """Sizing module (companion section 11): HDS worksheet numbers, scaling, legality and the generated tables."""
    sys.path.insert(0, str(ROOT / "project_support/tensor_coprocessor"))
    sys.path.insert(0, str(ROOT / "project_support/reports/tensor_1ghz_2026-11-30/scripts"))
    import generate_sizing_tables
    import tcop_sizing as sizing
    import timing_model

    def profile(name):
        return json.loads(read(DOCS / f"profiles/{name}.json"))

    m = profile("tcop_tier_m_1ghz")
    kib = 1024
    # HDS section 10.5 worksheet: OP-006 257.75, OP-007 133.75 / 385.75 / 513.75, OP-005 215.875 / 430 / 858.25 KiB.
    totals = sizing.sram_breakdown(m)["mode_totals"]
    if (totals["softmax"] + sizing.DESCRIPTOR_BYTES) / kib != 257.75:
        raise ValueError("OP-006 working set differs from the HDS worksheet")
    for plan, expected in ((0, 133.75), (1, 385.75), (2, 513.75)):
        got = sizing.sram_breakdown(dict(m, ln_row_plan=plan))["mode_totals"]["layernorm"]
        if (got + sizing.DESCRIPTOR_BYTES) / kib != expected:
            raise ValueError(f"OP-007 plan {plan} differs from the HDS worksheet")
    for contexts, expected in ((1, 215.875), (2, 430.0), (4, 858.25)):
        got = sizing.sram_breakdown(dict(m, attn_contexts=contexts))["mode_totals"]["attention"]
        if (got + sizing.DESCRIPTOR_BYTES) / kib != expected:
            raise ValueError(f"OP-005 with {contexts} contexts differs from the HDS worksheet")
    # First tile-capacity point: 16 arrays of 32 x 32 in a 4 x 4 grid, Mt = Nt = Kt = 128, INT8.
    point = dict(m, mac_row=32, mac_col=32, array_count=16, array_grid_m=4, tile_k=128, data_precision=0, wdec_mode=0,
                 algorithm_mask=1)
    gemm = sizing.sram_breakdown(point)["modes"]["gemm"]
    if sizing.tile_shape(point) != (128, 128) or gemm["a_b_pingpong"] != 64 * kib or gemm["accumulator_tile"] != 64 * kib:
        raise ValueError("128 x 128 tile point differs from the HDS")
    if abs(sizing.peak_tops(point, freq_mhz=1953.125) - 64.0) > 1e-9:
        raise ValueError("64 TOPS point of PPA-001 is not reproduced")
    if [round(sizing.peak_tops(profile(f"tcop_tier_{x}_1ghz")), 3) for x in "smlx"] != [0.128, 0.512, 8.192, 32.768]:
        raise ValueError("tier peak TOPS at 1 GHz changed")

    # Scaling: every example is legal, meets the timing model and holds its SRAM minimum.
    base = {name: profile(f"tcop_tier_{name}") for name in "sm"}
    for name, tier, rows, cols, arrays, mhz, margin in generate_sizing_tables.EXAMPLES:
        scaled = sizing.scale_profile(base[tier], name, rows, cols, arrays, mhz, margin)
        capability_constants(scaled)
        need = timing_model.required_depths(mhz / 1000.0, margin / 100.0)
        if scaled["pipe_depth_mul"] < need["mul"] or scaled["pipe_depth_epilogue"] < need["epilogue"]:
            raise ValueError(f"scaled profile {name} is below the timing model minimum")
        if scaled["sram_bytes"] < sizing.sram_min_bytes(scaled) or scaled["sram_bytes"] % (64 * kib):
            raise ValueError(f"scaled profile {name} has the wrong SRAM size")
    # The relaxed ranges accept sizes that were not fixed tiers, and reject what is out of range or inconsistent.
    capability_constants(sizing.scale_profile(base["m"], "ODD", 12, 12, 6, 1000, 30, grid_m=2))
    illegal = (({"mac_row": 10}, "row not a multiple of 4"), ({"array_count": 256}, "256 arrays"),
               ({"array_grid_m": 5}, "grid that does not divide the array count"), ({"ln_row_plan": 3}, "LayerNorm plan 3"),
               ({"max_row_len": 65537}, "row cap above 65,536"), ({"tile_k": 100}, "tile depth not a multiple of 16"),
               ({"sram_bytes": 256 * kib}, "SRAM below the worksheet minimum"), ({"attn_contexts": 3}, "three attention contexts"))
    for override, label in illegal:
        try:
            capability_constants(dict(m, **override))
        except ValueError:
            continue
        raise ValueError(f"illegal sizing parameter accepted: {label}")
    # Decode is bandwidth-bound: tier L at 1 GHz reaches 64 GOPS with raw weights, and the table stream is faster.
    large = profile("tcop_tier_l_1ghz")
    if round(sizing.decode_tops(large), 3) != 0.064 or sizing.decode_tops(large, "table") <= sizing.decode_tops(large):
        raise ValueError("decode roofline differs from the equations")
    # The companion tables are the output of the generator.
    text = read(DOCS / "TENSOR_COPROCESSOR_SCALABLE_CONFIG.md").replace("\r\n", "\n")
    begin, end = text.index(generate_sizing_tables.BEGIN), text.index(generate_sizing_tables.END) + len(generate_sizing_tables.END)
    if text[begin:end] != generate_sizing_tables.render():
        raise ValueError("companion section 11 tables differ from generate_sizing_tables.py; rerun it")
    return len(generate_sizing_tables.EXAMPLES)


def check_microarch():
    """1 GHz microarchitecture companion: latency and activity tables, generated figures, gating legality."""
    figures = ROOT / "project_support/tensor_coprocessor/figures"
    sys.path.insert(0, str(figures))
    sys.path.insert(0, str(ROOT / "project_support/tensor_coprocessor"))
    import generate_microarch_diagrams as diagrams
    import generate_perf_waveforms as waves
    import generate_sizing_tables
    import tcop_sizing as sizing

    text = read(DOCS / "TENSOR_COPROCESSOR_MICROARCH_1GHZ.md").replace("\r\n", "\n")
    begin = text.index(generate_sizing_tables.LAT_BEGIN)
    end = text.index(generate_sizing_tables.LAT_END) + len(generate_sizing_tables.LAT_END)
    if text[begin:end] != generate_sizing_tables.render_latency():
        raise ValueError("microarchitecture latency tables differ from generate_sizing_tables.py; rerun it")
    out = DOCS / "figures"
    for make in diagrams.DIAGRAMS:
        d = make()
        for suffix, body in (("svg", d.svg()), ("drawio", d.drawio())):
            if read(out / f"{d.ident}.{suffix}").replace("\r\n", "\n") != body:
                raise ValueError(f"figures/{d.ident}.{suffix} is stale; rerun generate_microarch_diagrams.py")
    for stem, make in waves.WAVES:
        source = make()
        if json.loads(read(out / f"{stem}.json")) != source:
            raise ValueError(f"figures/{stem}.json is stale; rerun generate_perf_waveforms.py")
        if read(out / f"{stem}.svg").replace("\r\n", "\n") != waves.render(source):
            raise ValueError(f"figures/{stem}.svg is stale; rerun generate_perf_waveforms.py")

    def profile(name):
        return json.loads(read(DOCS / f"profiles/{name}.json"))

    m1, m0, l1 = profile("tcop_tier_m_1ghz"), profile("tcop_tier_m"), profile("tcop_tier_l_1ghz")
    if sizing.clocked_fraction(m1, 1) != 0.25 or sizing.clocked_fraction(l1, 1) != 0.125 or sizing.clocked_fraction(m0, 1) != 1.0:
        raise ValueError("decode clock activity differs from the companion (25 %, 12.5 %, ungated 100 %)")
    small = sizing.latency_budget(m1, 16, 16, 256)
    if not (sizing.latency_budget(m1, 16, 16, 256, prefetched=True)["total"] < small["total"]
            < sizing.latency_budget(m0, 16, 16, 256)["total"]):
        raise ValueError("latency ordering prefetch < 1 GHz < 286 MHz does not hold")
    for override, label in (({"clk_gate": 0}, "stage gating without clock-gating cells"),
                            ({"cg_group": 16}, "group size 16"),
                            ({"mac_row": 4, "mac_col": 4, "cg_group": 8}, "group larger than the array")):
        try:
            capability_constants(dict(m1, **override))
        except ValueError:
            continue
        raise ValueError(f"illegal gating parameter accepted: {label}")
    if not all(profile(f"tcop_tier_{x}_1ghz")["stage_clk_gate"] for x in "smlx"):
        raise ValueError("every 1 GHz profile shall enable stage clock gating (DEC-092)")
    return len(diagrams.DIAGRAMS), len(waves.WAVES)


def check_numerical_references():
    sys.path.insert(0, str(ROOT / "project_support/tensor_coprocessor"))
    from tcop_argmax_reference import argmax_result, exact_top_two, fp_top_two, project_fp32
    from tcop_attention_reference import attention_row
    from tcop_elementwise_reference import fp_elementwise, int8_elementwise
    from tcop_gemm_reference import fp_gemm_dot
    from tcop_layernorm_reference import _row_statistics
    from tcop_linear_attention_reference import linear_attention_sample
    from tcop_reduce_reference import reduce_result
    from tcop_requant_reference import Requant8, fused_argmax_index
    from tcop_softmax_reference import softmax_row
    from tcop_sparse_reference import sparse_dot

    count = 0

    def compare(label, actual, expected):
        nonlocal count
        if actual != expected:
            raise ValueError(f"{label}: got {actual!r}, expected {expected!r}")
        count += 1

    ok = "TC_STATUS_OK"
    one_bf16 = 0x3F80
    one_fp32 = 0x3F800000
    compare("TEST-003 OP-001 ordered K", fp_gemm_dot(
        [0x4E80, one_bf16, 0xCE80], [one_bf16] * 3, "bf16"), (0, ok))
    compare("TEST-003 OP-001 output overflow", fp_gemm_dot(
        [0x7BFF], [0x4000], "fp16"), (None, "TC_ERR_NUMERIC_NONFINITE"))
    # 2 * F overflows binary32 on its own, but the fused sum -F + 2 * F is F.
    largest_bf16, minus_largest_bf16 = 0x7F7F, 0xFF7F
    activation = [one_bf16, 0x4000]
    finite_weights = [minus_largest_bf16, largest_bf16]
    compare("TEST-003 OP-001 product overflow avoided by FMA", fp_gemm_dot(
        activation, finite_weights, "bf16"), (largest_bf16, ok))
    compare("TEST-003 OP-001 addends ordered C, bias, residual", fp_gemm_dot(
        [0], [one_bf16], "bf16", initial_c=0x4E80, bias=0xCE80, residual=one_bf16),
        (one_bf16, ok))
    compare("TEST-003 OP-001 BF16 gradual underflow", fp_gemm_dot(
        [0x0001], [0x3F40], "bf16"), (0x0001, ok))
    compare("TEST-003 OP-001 FP16 negative halfway to zero", fp_gemm_dot(
        [0x8001], [0x3800], "fp16"), (0x8000, ok))
    compare("TEST-038 OP-002 saturated INT8 ADD", int8_elementwise("add", 127, rhs=127), 127)
    compare("TEST-038 OP-002 generated SwiGLU NaN", fp_elementwise(
        "swiglu", 0xFC00, "fp16", rhs=0x7C00), 0x7E00)
    compare("TEST-039 OP-003 fixed sum tree", reduce_result(
        [0x4E80, one_bf16, 0xCE80, one_bf16], "bf16", "sum", 32), (0, ok))
    compare("TEST-039 OP-003 negative zero writeback", reduce_result(
        [0x8000], "bf16", "max", 64), (0x8000, ok))
    for xlen in (32, 64):
        compare(f"TEST-039 OP-003 RV{xlen} signed INT8 result", reduce_result(
            [0xFE], "int8", "sum", xlen), ((1 << xlen) - 2, ok))
    compare("TEST-020 OP-004 tie at +Inf", argmax_result(
        "bf16", 64, logits=[0xFF80, 0x7F80, 0x7F80]), (1, ok))
    compare("TEST-020 OP-004 top-two +Inf tie", fp_top_two(
        [0xFF80, 0x7F80, 0x7F80], "bf16"), (1, 2, None, "positive_infinity_tie"))
    compare("TEST-020 OP-004 top-two signed-zero tie", fp_top_two(
        iter([0x8000, 0]), "fp16"), (0, 1, 0, "finite"))
    compare("TEST-020 OP-004 top-two one eligible token", fp_top_two(
        [0xFF80, 0x3F80], "bf16"), (1, None, None, "single"))
    compare("TEST-020 OP-004 top-two unusable scores", (
        fp_top_two([0xFF80], "bf16"), fp_top_two([0x3F80, 0x7FC0], "bf16")
    ), ((None, None, None, "no_valid"), (None, None, None, "nan")))
    compare("TEST-020 OP-004 FP32 top-two margin in score units", fp_top_two(
        project_fp32([0x3F80], [[0x3F80, 0x3FC0]], "bf16"), "fp32"),
        (1, 0, 0.5, "finite"))
    # OP-004 stores a matrix with input feature first and vocabulary channel second.
    weights_by_feature = [[minus_largest_bf16, 0x7F80], [largest_bf16, one_bf16]]
    compare("TEST-020 OP-004 FMA prevents a false infinity tie", argmax_result(
        "bf16", 64, activation=activation, weights=weights_by_feature), (1, ok))
    coefficient = Requant8(0x40000000, -1)
    accumulators = (509, 511)
    logits = [coefficient.requantize(accumulator) for accumulator in accumulators]
    compare("TEST-020 OP-004 materialized and pre-narrow INT8 margins", (
        exact_top_two(logits),
        exact_top_two(coefficient.score(accumulator) for accumulator in accumulators),
    ), ((0, 1, 0, "finite"), (1, 0, 0.5, "finite")))
    compare("TEST-020 OP-004 INT8 pre-narrow versus materialized logits", (
        fused_argmax_index((accumulator, coefficient) for accumulator in accumulators),
        logits,
        max(range(len(logits)), key=logits.__getitem__),
    ), (1, [127, 127], 0))
    for width in (32, 48, 64):
        magnitudes = (1 << (width - 1), (1 << (width - 1)) - 1, 65_536, 2, 1)
        scores = []
        for accumulator in (-magnitudes[0], *(-n for n in magnitudes[1:]), 0, *magnitudes[1:]):
            for multiplier, exponent in ((0x40000000, -31), (0x40000000, -1),
                                         (0x40000000, 0), (0x7fffffff, 31)):
                scale = Requant8(multiplier, exponent)
                product = abs(accumulator) * multiplier
                if product == 0:
                    key = (1, 0, 0)
                else:
                    leading = product.bit_length() - 1
                    adjusted = leading + exponent - 31
                    normalized = product << (width + 31 - leading)
                    if not -128 <= adjusted <= 127 or normalized.bit_length() != width + 32:
                        raise ValueError(f"TEST-020: normalized fields overflow at width {width}")
                    key = (0, -adjusted, -normalized) if accumulator < 0 else (2, adjusted, normalized)
                scores.append((scale.score(accumulator), key))
        for exact_a, key_a in scores:
            for exact_b, key_b in scores:
                if (exact_a > exact_b, exact_a == exact_b) != (key_a > key_b, key_a == key_b):
                    raise ValueError(f"TEST-020: normalized score order differs at width {width}")
        compare(f"TEST-020 OP-004 normalized compare at W={width}",
                max(range(len(scores)), key=lambda index: scores[index][1]),
                max(range(len(scores)), key=lambda index: scores[index][0]))
    for xlen in (32, 64):
        compare(f"TEST-020 OP-004 RV{xlen} invalid token sentinel", argmax_result(
            "bf16", xlen, logits=[0xFF80]), ((1 << xlen) - 1, "TC_ERR_ARGMAX_NO_VALID_LOGIT"))

    keys = [[0xC120], [0xC1A0], [0]]  # -10, -20, 0
    values = [[0], [0x4E80], [0]]    # 0, 2**30, 0
    for tile, expected in ((1, 0x400E), (2, 0x400E), (3, 0)):
        compare(f"TEST-040 OP-005 online cutoff at Tk={tile}", attention_row(
            [one_bf16], keys, values, "bf16", one_fp32, tile), ([expected], ok))
    compare("TEST-040 OP-005 ordered QK FMA avoids product overflow", attention_row(
        activation, [finite_weights], [[one_bf16]], "bf16", one_fp32, 1), ([one_bf16], ok))
    compare("TEST-040 OP-005 empty masked tile before first valid tile", attention_row(
        [one_bf16], [[0x7FC0], [0]], [[0x7F80], [one_bf16]], "bf16", one_fp32, 1,
        mask=b"\x00\x01"), ([one_bf16], ok))
    compare("TEST-040 OP-005 all masked skips invalid operands", attention_row(
        [0x7FC0], [[0x7F80]], [[0x7FC0]], "bf16", one_fp32, 1, mask=b"\x00"),
        (None, "TC_ERR_NO_VALID_ATTENTION_ROW"))
    compare("TEST-040 OP-005 valid V is classified at zero probability", attention_row(
        [one_bf16], [[0xC188], [0]], [[0x7F80], [one_bf16]], "bf16", one_fp32, 2),
        (None, "TC_ERR_NUMERIC_NONFINITE"))
    compare("TEST-041 OP-006 finite subtraction overflow", softmax_row(
        [0x7F7F, 0xFF7F], "bf16"), ([one_bf16, 0], ok))
    compare("TEST-041 OP-006 masked NaN and infinity", softmax_row(
        [one_bf16, 0x7FC0, 0x7F80], "bf16", bytes([7, 0, 0])), ([one_bf16, 0, 0], ok))
    compare("TEST-042 OP-007 correctly rounded variance", _row_statistics(
        [0xC1000000, 0xC1000000, 0xC0E00000])[1:], (0x3F2AAAAB, 0x3E638E39))
    compare("TEST-044 OP-008 positive 17-bit sparse sum", sparse_dot(
        [-128] * 4, b"\x04", b"\x80\x80", 1, 0), 32_768)

    zeros = [[[0]]]
    ones = [[[one_bf16]]]
    context, checkpoint, status = linear_attention_sample(zeros, zeros, ones, "bf16")
    compare("TEST-043 OP-009 RESET", (context, status), (ones, ok))
    compare("TEST-043 OP-009 TLAS header and payload",
            (checkpoint[:4], unpack_from("<QI", checkpoint, 24), checkpoint[64:]),
            (b"TLAS", (1, 8), pack("<II", one_fp32, one_fp32)))
    last, resumed, status = linear_attention_sample(zeros, zeros, ones, "bf16", checkpoint)
    full, final, full_status = linear_attention_sample([[[0], [0]]], [[[0], [0]]],
                                                       [[[one_bf16], [one_bf16]]], "bf16")
    compare("TEST-043 OP-009 CONTINUE", (context[0] + last[0], resumed, status, full_status),
            (full[0], final, ok, ok))
    # phi(-17) is zero, so CONTINUE uses the checkpoint's S/z without an update.
    cutoff_key = [[[0xC188]]]
    just_below_minimum = checkpoint[:64] + pack("<II", 0x007FFFFF, 0x007FFFFF)
    at_minimum = checkpoint[:64] + pack("<II", 0x00800000, 0x00800000)
    compare("TEST-043 OP-009 denominator below 2**-126", linear_attention_sample(
        zeros, cutoff_key, zeros, "bf16", just_below_minimum),
        (None, None, "TC_ERR_LINEAR_ZERO_DENOM"))
    boundary_output, boundary_checkpoint, boundary_status = linear_attention_sample(
        zeros, cutoff_key, zeros, "bf16", at_minimum)
    compare("TEST-043 OP-009 denominator exactly 2**-126",
            (boundary_output, boundary_status, unpack_from("<Q", boundary_checkpoint, 24),
             boundary_checkpoint[64:]), (ones, ok, (2,), at_minimum[64:]))
    max_count = checkpoint[:24] + pack("<Q", (1 << 64) - 1) + checkpoint[32:]
    compare("TEST-043 OP-009 checkpoint token count overflow", linear_attention_sample(
        zeros, zeros, ones, "bf16", max_count), (None, None, "TC_ERR_LINEAR_STATE"))
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cc", help="also check ABI examples using a native GCC-compatible C compiler")
    parser.add_argument("--verilator", help="also compile and run the ABI package with Verilator and g++")
    args = parser.parse_args()
    hds = read(HDS)
    print(f"PASS local navigation: {check_navigation()} targets")
    if not LOCAL_ARM.exists():
        print("SKIP local Arm conversion: licensed artifact not installed")
    print(f"PASS figure sources: {check_figures(hds)} embedded definitions")
    requirements, cases = check_test_traceability(hds)
    print(f"PASS test traceability: {requirements} requirements and {cases} test links")
    print(f"PASS waveform ordering: {check_waveform_ordering()} illustrative sequences")
    print(f"PASS CSR model: {check_csr()} register maps")
    schemas, values, fields = check_abi(hds)
    print(f"PASS ABI: {schemas} descriptor schemas, {fields} body offsets and {values} constants")
    check_build_capability()
    print("PASS build capability validation: mode, family dependencies and precision subsets")
    print("PASS microarchitecture: latency and activity tables, %d diagrams and %d waveforms up to date, gating legality" % check_microarch())
    print(f"PASS sizing: worksheet numbers, scaling, legality and {check_sizing()} generated scaling examples")
    print(f"PASS scalable configuration: {check_scalable_config()} tier profiles, chunk planner, K chain, weight streams and timing options")
    print(f"PASS numerical references: {check_numerical_references()} directed vectors")
    if args.cc:
        check_c_encoder(hds, args.cc)
        print("PASS native C ABI fixture: 12 schema headers/TREF spans, OP-003 bytes, error priority and AXI edge")
    if args.verilator:
        print(f"PASS SystemVerilog ABI package: {check_sv_package(hds, args.verilator)} constants and lookups")


if __name__ == "__main__":
    try:
        main()
    except (KeyError, OSError, ValueError, subprocess.SubprocessError) as error:
        raise SystemExit(f"FAIL: {error}") from None
