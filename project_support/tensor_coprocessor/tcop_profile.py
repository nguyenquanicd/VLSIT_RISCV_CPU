"""Compiler-side view of a build profile: capability queries, command chunking and weight-variant choice.

The profile is the JSON file that also configures the hardware build and the generated C/SystemVerilog constants
(scripts/generate_tensor_descriptor_layout.py). A compiler imports this module so it never hard-codes a tier.
Shape caps are the first-build values of HDS section 8; a release build overrides them through the same arguments.
"""

import json
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from generate_tensor_descriptor_layout import capability_constants  # noqa: E402

FAMILY_BIT = {1: 0, 2: 3, 3: 5, 4: 5, 5: 1, 6: 2, 7: 2, 8: 4, 9: 6}  # operation id -> algorithm-mask bit
PRECISION_BIT = {"int8": 0, "bf16": 1, "fp16": 2}
ELEMENT_BYTES = {"int8": 1, "bf16": 2, "fp16": 2}


@dataclass(frozen=True)
class Caps:
    max_m: int = 16384
    max_n: int = 16384
    max_k: int = 16384
    max_products: int = 1 << 35
    max_output_tiles: int = 4096
    max_read_span: int = 64 << 20
    max_write_span: int = 64 << 20


class Profile:
    def __init__(self, data):
        self.data = dict(data)
        self.constants = capability_constants(self.data)
        if "BUILD_PROFILE_ID" not in self.constants:
            raise ValueError("compiler profiles must be extended profiles (profile_tier)")
        self.rows = self.data["qualified_precision_rows"]

    @classmethod
    def load(cls, path):
        return cls(json.loads(Path(path).read_text(encoding="utf-8")))

    @property
    def profile_id(self):
        return self.constants["BUILD_PROFILE_ID"]

    @property
    def tile(self):
        return self.data["mac_row"], self.data["mac_col"]

    def supports(self, operation, precision):
        """True when the build qualifies this operation/precision pair (HDS 9.1)."""
        return bool(self.rows[operation - 1] >> PRECISION_BIT[precision] & 1)

    def wdec_variants(self):
        return tuple(range(0, self.data["wdec_mode"] + 1))

    def fp_rate(self):
        """FP32 accumulate rate per PE as a fraction of one FMA per cycle: min(1, C / L) (companion section 10)."""
        return min(1.0, self.data["fp_acc_contexts"] / self.data["fp_acc_loop_stages"])

    def pipeline_latency_cycles(self):
        """Extra cycles added by every pipeline depth. Results never depend on it; only time to first result does."""
        return sum(value for key, value in self.data.items() if key.startswith("pipe_depth_"))

    def capability_registers(self, model_path=None):
        """Values the capability registers (offsets 0x28 to 0x38) read for this build, as {offset: word}.

        Field names and bit positions come from the register model (tcop_regs.json), so a driver can compare the
        words it reads with this table at start-up. Every non-reserved field of a tcop_cap_* register shall map
        to a profile key; an unmapped or overflowing field raises ValueError.
        """
        path = Path(model_path) if model_path else Path(__file__).resolve().parents[2] / "doc/tensor_coprocessor/tcop_regs.json"
        model = json.loads(path.read_text(encoding="utf-8"))
        data = self.data
        source = {
            "profile_id": self.profile_id,
            "mac_row": data["mac_row"], "mac_col": data["mac_col"], "array_count": data["array_count"],
            "queue_depth": data["cmd_queue_depth"], "tier": data["profile_tier"],
            "algorithm_mask": data["algorithm_mask"], "data_prec": data["data_precision"],
            "argmax_impl": data["argmax_impl"], "xlen64": int(data["xlen"] == 64),
            "wdec_mode": data["wdec_mode"], "clk_gate": data["clk_gate"],
            "operand_isolate": data["operand_isolate"], "pwr_domain": data["pwr_domain"],
            "bank_sleep": data["bank_sleep"], "pwr_handshake": data["pwr_handshake"],
            "acc_chain": data["acc_chain"],
            "depth_input": data["pipe_depth_input"], "depth_mul": data["pipe_depth_mul"],
            "depth_drain": data["pipe_depth_drain"], "depth_epilogue": data["pipe_depth_epilogue"],
            "depth_post": data["pipe_depth_post"], "depth_xbar": data["pipe_depth_xbar"],
            "depth_ctrl": data["pipe_depth_ctrl"], "depth_mem": data["pipe_depth_mem"],
            "acc_cs": data["acc_cs"], "clk_async": data["clk_tensor_async"],
            "stage_clk_gate": data["stage_clk_gate"], "cg_group_log2": data["cg_group"].bit_length() - 1,
            "fp_contexts": data["fp_acc_contexts"], "fp_loop_stages": data["fp_acc_loop_stages"],
            "sram_kib": data["sram_bytes"] // 1024,
            "axi_data_w": data["axi_data_w"], "pipeline_cuts": data["pipeline_cuts"],
        }
        words = {}
        for register in model["registers"]:
            if not register["name"].startswith("tcop_cap_"):
                continue
            word = 0
            for field in register["fields"]:
                if field["name"].startswith("reserved"):
                    continue
                if field["name"] not in source:
                    raise ValueError(f"capability field has no profile source: {field['name']}")
                high, _, low = field["bits"].strip("[]").partition(":")
                high = int(high)
                low = int(low) if low else high
                value = source[field["name"]]
                if value >> (high - low + 1):
                    raise ValueError(f"profile value does not fit {register['name']}.{field['name']}")
                word |= value << low
            words[int(register["offset"], 0)] = word
        return words


def _plan_tiles(profile, m, n, k, element, caps, extra_read=0, write_bytes=None):
    """Largest legal (m_len, n_len) blocks for a command of K terms. extra_read and write_bytes are per output."""
    rows, cols = profile.tile
    write_bytes = element if write_bytes is None else write_bytes

    def fits(m_len, n_len):
        tiles = -(-m_len // rows) * -(-n_len // cols)
        return (m_len <= caps.max_m and n_len <= caps.max_n and tiles <= caps.max_output_tiles
                and m_len * n_len * k <= caps.max_products
                and (m_len * k + k * n_len) * element + m_len * n_len * extra_read <= caps.max_read_span
                and m_len * n_len * write_bytes <= caps.max_write_span)

    n_len = min(n, caps.max_n)
    while n_len >= 1 and not fits(1, n_len):
        n_len = max(cols, n_len // 2 // cols * cols) if n_len > cols else n_len // 2
    if n_len < 1:
        raise ValueError("no legal chunk; host fallback")
    chunks = []
    for n0 in range(0, n, n_len):
        n_chunk = min(n_len, n - n0)
        low, high = 1, min(m, caps.max_m)  # fits() is monotonic in m_len, so bisect for the largest legal height
        while low < high:
            middle = (low + high + 1) // 2
            low, high = (middle, high) if fits(middle, n_chunk) else (low, middle - 1)
        m_len = low // rows * rows if low >= rows else low
        for m0 in range(0, m, m_len):
            chunks.append((m0, min(m_len, m - m0), n0, n_chunk))
    return chunks


def plan_gemm_chunks(profile, m, n, k, precision="int8", caps=Caps()):
    """Split an M-by-N-by-K GEMM into commands that pass every OP-001 cap. Returns [(m0, m_len, n0, n_len)].

    Raises ValueError when K exceeds the K cap. A larger K needs plan_gemm_commands and a build with
    PARA_ACC_CHAIN_EN (DEC-085); without it the operation falls back to the host (companion section 7.5).
    """
    if min(m, n, k) < 1:
        raise ValueError("shape must be positive")
    if k > caps.max_k:
        raise ValueError("K exceeds the cap; host fallback")
    return _plan_tiles(profile, m, n, k, ELEMENT_BYTES[precision], caps)


def plan_gemm_commands(profile, m, n, k, precision="int8", caps=Caps(), accum_w=32):
    """Plan every OP-001 command of one GEMM, including a K chain. Returns a list of command dictionaries.

    Each command has m0, m_len, n0, n_len, k0, k_len and the two DEC-085 flags acc_in and acc_out. Commands of one
    output block are listed in K order and shall run in that order with the accumulator tensor between them.
    A K above the cap needs PARA_ACC_CHAIN_EN. For INT8 the accumulator is a signed 32-bit word and the sum of the
    worst-case products, k * 128 * 128, shall fit PARA_ACCUM_W, so the K total is bounded; larger K stays on the host.
    """
    if min(m, n, k) < 1:
        raise ValueError("shape must be positive")
    if k <= caps.max_k:
        return [dict(m0=m0, m_len=ml, n0=n0, n_len=nl, k0=0, k_len=k, acc_in=0, acc_out=0)
                for m0, ml, n0, nl in plan_gemm_chunks(profile, m, n, k, precision, caps)]
    if not profile.data["acc_chain"]:
        raise ValueError("K exceeds the cap and the build has no accumulator chain; host fallback")
    if precision == "int8" and k * 128 * 128 > (1 << (min(accum_w, 32) - 1)) - 1:
        raise ValueError("K total exceeds the accumulator range for an INT8 chain; host fallback")
    pieces = -(-k // caps.max_k)
    base, extra = divmod(k, pieces)
    lengths = [base + (1 if i < extra else 0) for i in range(pieces)]
    # Plan the output blocks once, for the longest piece and a 4-byte accumulator read and write, so one block
    # grid serves every command of the chain.
    blocks = _plan_tiles(profile, m, n, lengths[0], ELEMENT_BYTES[precision], caps, extra_read=4, write_bytes=4)
    commands = []
    for m0, ml, n0, nl in blocks:
        k0 = 0
        for index, length in enumerate(lengths):
            commands.append(dict(m0=m0, m_len=ml, n0=n0, n_len=nl, k0=k0, k_len=length,
                                 acc_in=int(index > 0), acc_out=int(index < pieces - 1)))
            k0 += length
    return commands


def int8_carry_limit(k_len, accum_w=32):
    """Largest carried INT8 accumulator magnitude the hardware accepts on acc_in for a command of k_len terms.

    The load-time comparator rejects |carried| above this limit with TC_ERR_ACCUM_RANGE, so the sum of the
    carried value and k_len worst-case products (128 * 128 each) always fits PARA_ACCUM_W (DEC-085).
    """
    return (1 << (accum_w - 1)) - 1 - k_len * 128 * 128


def choose_weight_variant(profile, raw_bytes, bitmap_bytes, table_bytes=None, k=0):
    """Pick the smallest stream the build can decode; raw (variant 0) unless a variant is strictly smaller.

    Variants 1 and 2 are used only for K >= 256 so a column stream is long enough for efficient AXI bursts.
    """
    best, best_bytes = 0, raw_bytes
    if k >= 256:
        if profile.data["wdec_mode"] >= 1 and bitmap_bytes < best_bytes:
            best, best_bytes = 1, bitmap_bytes
        if profile.data["wdec_mode"] >= 2 and table_bytes is not None and table_bytes < best_bytes:
            best, best_bytes = 2, table_bytes
    return best
