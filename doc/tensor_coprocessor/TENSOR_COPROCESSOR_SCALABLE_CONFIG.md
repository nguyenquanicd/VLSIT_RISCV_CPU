# Tensor coprocessor: scalable configuration, structure, performance and low-power options, compiler support

Companion to the [Tensor HDS](VLSIT_TENSOR_COPROCESSOR_HDS.md) (version 0.1 draft) and the [instruction-set companion](TENSOR_COPROCESSOR_INSTRUCTION_SET.md).
Date: 2026-11-30. Status: draft, normative where it says *shall*, together with HDS requirements REQ-CFG-001..003, REQ-PERF-004, REQ-PWR-001..005 and REQ-SW-001..004 and decisions DEC-077..DEC-084.
Evidence base: [research report](../../research/tensor_coprocessor_perf/vlsit_riscv_tensor_perf_research_report.md) (status INCOMPLETE: five usable datasheets and eleven papers; source IDs D3 to D11 and P1 to P13 below refer to it) and the [spec review of this change](review/VLSIT_TENSOR_COPROCESSOR_Review_2026-11-30_perf_power_config.md).

## 1. Goal and design principles

One tensor core serves SoCs from an always-on sensor hub to a high-end edge accelerator. The core is one design; a **build profile** picks its size and its optional blocks, and one compiler targets every profile.

| ID | Principle | Consequence |
|---|---|---|
| PR-1 | One instruction set and one descriptor ABI for every tier | A descriptor valid on a small tier is valid on a large tier when the operation and shape are legal there. No tier adds an instruction bit. |
| PR-2 | Configuration is elaboration-time only | The only runtime selection stays the per-command operation and precision (HDS DEC-002). Power policy is the one runtime setting and never changes a result (PR-5). |
| PR-3 | One configuration source | The build-profile JSON in [profiles/](profiles/tcop_tier_m.json) generates RTL package constants, C constants, the compiler capability view and the capability registers. Nothing is copied by hand. |
| PR-4 | Coarse hardware operations | The nine operations are whole GEMM, softmax, normalisation or attention commands and hardware derives tile addresses itself (HDS DEC-047). A compiler is a partitioner, a chunk planner and a descriptor emitter. It does no register allocation and no instruction scheduling. |
| PR-5 | Power features are transparent | A build with every low-power option on gives results and CV-X-IF behaviour identical to the same build with them off. Only energy and idle wake time differ. |
| PR-6 | Deterministic degradation | A feature missing from a profile is rejected at issue with `accept=0` (HDS RV-010) and the compiler never emits it. The compiler reports what falls back to the host. |

## 2. Configuration model

### 2.1 Parameters by group

Existing parameters keep their names and meaning (HDS section 8). New parameters default to 0 or off, which reproduces release-1 behaviour exactly (REQ-CFG-002).

| Group | Parameter | Values | New |
|---|---|---|---|
| Compute | `PARA_MAC_ROW`, `PARA_MAC_COL` | 8, 16, 32 | no |
| Compute | `PARA_ARRAY_COUNT` | 1, 2, 4, 8, 16, 32, 64, 128 | no |
| Compute | `PARA_DATA_PREC`, `PARA_ALGORITHM_MASK`, `PARA_ARGMAX_IMPL` | per HDS section 8 | no |
| Compute | five `PARA_PIPELINE_*_EN` cuts | profile key `pipeline_cuts`: bit 0 input, 1 multiplier, 2 epilogue, 3 post-processing, 4 memory response | no |
| Control | `PARA_CTRL_MODE`, `PARA_CMD_QUEUE_DEPTH` | 0 or 2; 2, 4, 8 | no |
| Memory | `PARA_TENSOR_AXI_DATA_W` | 64, 128, 256 | no |
| Memory | `PARA_MEM_SRAM_BYTES` | multiple of 1,024 | no |
| Performance | `PARA_WDEC_MODE` | 0 none; 1 bitmap weight stream; 2 bitmap and table streams | **yes** |
| Low power | `PARA_CLK_GATE_EN` | 0, 1 | **yes** |
| Low power | `PARA_OPERAND_ISOLATE_EN` | 0, 1 | **yes** |
| Low power | `PARA_PWR_DOMAIN` | 0 none; 1 switchable arrays; 2 switchable arrays and SRAM banks | **yes** |
| Low power | `PARA_BANK_SLEEP_EN` | 0, 1 | **yes** |
| Low power | `PARA_PWR_HANDSHAKE_EN` | 0, 1 (IF-007 Q-Channel) | **yes** |
| Performance | `PARA_ACC_CHAIN_EN` | 0, 1 (OP-001 accumulator chain, K split) | **yes** |

### 2.2 Tiers

A tier is a named starting point, not a new product line. Every tier uses the same RTL.

| Tier | Intended SoC scope | Array | MACs per cycle | Ideal INT8 peak at 1 GHz | Precision, families | Control | Bus, SRAM (candidate) | Options on | Relation to HDS configs |
|---|---|---|---:|---:|---|---|---|---|---|
| S | Always-on sensor hub, microcontroller-class | 8x8 x 1 | 64 | 0.128 TOPS | INT8, GEMM only (mask 0x01) | mode 0, queue 2 | AXI 64-bit, 64 KiB | clock gate, operand isolation | CFG-BASE |
| M | Mainstream edge SoC: camera, speech, small language model | 16x16 x 1 | 256 | 0.512 TOPS | INT8 + BF16/FP16, all families (mask 0x7F) | mode 2, queue 2 | AXI 128-bit, 512 KiB | S options, accumulator chain, weight decoder mode 1, array power domain, Q-Channel | CFG-FULL |
| L | High-end edge, automotive | 32x32 x 4 | 4,096 | 8.192 TOPS | as M | mode 2, queue 4 | AXI 256-bit, 1 MiB | M options, decoder mode 2, SRAM bank power domain, cuts 0x03 | new |
| X | Datacentre-class study point | 32x32 x 16 | 16,384 | 32.768 TOPS (65.536 at 2 GHz) | as M | mode 2, queue 4 | AXI 256-bit, 2 MiB | L options, all five cuts | CFG-64TOPS |

Tier M carries 512 KiB because one 65,536-element OP-006 row with its descriptors needs 257.75 KiB and the OP-007 one-row plan 385.75 KiB (HDS section 10.5); 256 KiB would force a lower row cap. The peaks are arithmetic ceilings (2 operations per MAC, full waves, no memory or host stall). The HDS planning clock is 3.5 ns (TD-01), so the tier peaks there are 0.286 times the 1 GHz column. SRAM sizes are placeholders that fit the HDS working-set worksheets of section 10.5 only for the operations the tier enables; each release shall rerun that worksheet. HDS TD-10 still holds: the first release builds the smallest tier.

### 2.3 Build-profile JSON (v2)

The file [tcop_tier_m.json](profiles/tcop_tier_m.json) is the reference example. Keys of release 1 (`algorithm_mask`, `data_precision`, `control_mode`, `argmax_impl`, `xlen`, `qualified_precision_rows`) keep their meaning. A profile that names `profile_tier` is an **extended profile** and shall also provide every key below. `profile_name` and `_comment` are labels and do not enter the identifier.

| Key | Legal values | Generated constant |
|---|---|---|
| `profile_tier` | 0 S, 1 M, 2 L, 3 X | `TCOP_BUILD_PROFILE_TIER` |
| `mac_row`, `mac_col` | any multiple of 4 from 4 to 64 | `TCOP_BUILD_MAC_ROW`, `TCOP_BUILD_MAC_COL` |
| `array_count` | 1 to 255 | `TCOP_BUILD_ARRAY_COUNT` |
| `array_grid_m` | 1 to 255, divides `array_count`; the arrays form a grid of `array_grid_m` by `array_count / array_grid_m` | `TCOP_BUILD_ARRAY_GRID_M` |
| `tile_k` | multiple of 16 from 16 to 1,024 | `TCOP_BUILD_TILE_K` |
| `max_row_len`, `ln_row_plan`, `attn_contexts` | multiple of 1,024 up to 65,536; plan 0, 1 or 2; 1, 2 or 4 | `TCOP_BUILD_MAX_ROW_LEN`, `TCOP_BUILD_LN_ROW_PLAN`, `TCOP_BUILD_ATTN_CONTEXTS` |
| `cmd_queue_depth`, `axi_data_w` | 2 to 8; 64, 128, 256 or 512 | `TCOP_BUILD_CMD_QUEUE_DEPTH`, `TCOP_BUILD_AXI_DATA_W` |
| `sram_bytes` | multiple of 1,024, not below the worksheet minimum of section 11.3 | `TCOP_BUILD_SRAM_BYTES` |
| `pipeline_cuts` | 0 to 31 | `TCOP_BUILD_PIPELINE_CUTS` |
| `pipe_depth_input`, `_mul`, `_drain`, `_epilogue`, `_post`, `_mem`, `_xbar`, `_ctrl` | 0 to 2, 0 to 4, 0 to 2, 0 to 12, 0 to 3, 0 to 4, 0 to 3, 0 to 8 | `TCOP_BUILD_PIPE_DEPTH_INPUT` and so on; `pipeline_cuts` shall equal the bits of depths input, mul, epilogue, post and mem that are above 0 |
| `acc_cs`, `clk_tensor_async` | 0, 1 | `TCOP_BUILD_ACC_CS`, `TCOP_BUILD_CLK_TENSOR_ASYNC` |
| `stage_clk_gate`, `cg_group` | 0 or 1 (needs `clk_gate`); 1, 2, 4 or 8, not above the rows or columns | `TCOP_BUILD_STAGE_CLK_GATE`, `TCOP_BUILD_CG_GROUP` (microarchitecture companion section 5) |
| `fp_acc_contexts`, `fp_acc_loop_stages` | 1 to 8, both 1 without floating point | `TCOP_BUILD_FP_ACC_CONTEXTS`, `TCOP_BUILD_FP_ACC_LOOP_STAGES`, `TCOP_BUILD_FP_RATE_16` |
| `fp_numeric_mode` | 0 only (1 reserved) | `TCOP_BUILD_FP_NUMERIC_MODE` |
| `target_freq_mhz`, `dc_margin_pct`, `timing_closure` | 100 to 4000, 0 to 100, 0 or 1 | informative; `timing_closure=1` is a claim the checker verifies; a target above the host limit needs `clk_tensor_async` |
| `wdec_mode`, `clk_gate`, `operand_isolate`, `pwr_domain`, `bank_sleep`, `pwr_handshake`, `acc_chain` | as section 2.1 | `TCOP_BUILD_WDEC_MODE` and so on |
| derived | | `TCOP_BUILD_MACS_PER_CYCLE` = rows x columns x arrays; `TCOP_BUILD_PROFILE_ID` = CRC-32 of the canonical JSON (sorted keys, no spaces, UTF-8) of every key except `profile_name` and `_comment` |

Legality rules, enforced by `scripts/generate_tensor_descriptor_layout.py` and checked by `scripts/check_tensor_spec.py`:

1. A switchable power domain (`pwr_domain` above 0) or bank sleep requires `pwr_handshake`; `pwr_domain` 2 also requires `bank_sleep`.
2. `wdec_mode` above 0 requires `axi_data_w` of at least 128.
3. Every release-1 rule on mask, mode, precision and `qualified_precision_rows` still applies.
4. The profile identifier changes whenever any hardware-relevant key changes and never otherwise.

Generate the shared headers with `python scripts/generate_tensor_descriptor_layout.py --format c --build-profile doc/tensor_coprocessor/profiles/tcop_tier_m.json`.

## 3. Detailed structure

![Scalable configuration structure](figures/tensor_copro_scalable_config.svg)

*Figure 3-1. Structure of the configurable core. Blue blocks exist in the HDS, orange dashed blocks are the optional blocks of this companion, dashed frames show clock-gating and power scope (inferred scope, not a netlist). Source: [draw.io](figures/tensor_copro_scalable_config.drawio), generated by `project_support/tensor_coprocessor/figures/generate_scalable_config_diagram.py`.*

### 3.1 Hierarchy

The HDS hierarchy of section 14.2 is unchanged. Two blocks are added and several existing blocks get named sub-blocks. Sub-block names are logical; RTL names follow the RTL rules.

| Module | Responsibility | Optional | Domain | Notes |
|---|---|---|---|---|
| `m_tensor_copro` | Structural top | no | spans domains | Ports of section 6 of the HDS plus IF-007 when `PARA_PWR_HANDSHAKE_EN` is set. Absent ports follow the fixed-wrapper rule of DEC-004. |
| `m_cvxif_adapter` | CV-X-IF decode, queue, scoreboard, dispatch | no | **PD-AON** | Keeps accepting, rejecting and matching commit/kill while arrays are gated or off. |
| `m_csr` | APB registers, capability and power registers | mode 2 | CLK-APB bridge into PD-AON | Capability registers are build constants (section 6). |
| `m_pwr_ctrl` | Idle detection, gating enables, wake sequencing, Q-Channel | yes | **PD-AON** | New. Absent when no low-power option is on. |
| `m_mem_path` | AXI read and write DMA, descriptor staging, response tracker, SRAM bank wrapper | no | tracker and DMA state PD-AON, data units gateable | Descriptor staging is 896-byte banks (HDS section 5.3). |
| `m_wdec` | Weight decoder between the read DMA and the SRAM | yes | gateable | New. Present when `PARA_WDEC_MODE` is above 0 (section 3.6). |
| `m_systolic_array` | Tile scheduler plus `PARA_ARRAY_COUNT` arrays | no | scheduler PD-AON, each array its own PD-ARR[i] | Each array is a grid of PEs (section 3.4). |
| `m_accum`, `m_elemwise`, `m_reduce` | Accumulate, epilogue, softmax/normalisation/argmax | per mask | gateable | `m_elemwise` and `m_reduce` are absent when their mask bits are clear. |

### 3.2 Clock and power domains

| Domain | Contents | Rule |
|---|---|---|
| PD-AON | Adapter, queue and scoreboard, AXI response tracker, error record, `m_pwr_ctrl`, CSR bridge, tile scheduler | Never power-gated and never clock-gated while any command, response or error is pending. |
| PD-ARR[i] | Array i with its operand and accumulator registers | Switchable only when `PARA_PWR_DOMAIN` is at least 1. No retention: accumulators are initialised for each output (HDS MEM-002). |
| PD-SRAM[j] | SRAM bank j | Sleep or off only when `PARA_BANK_SLEEP_EN` or `PARA_PWR_DOMAIN` 2. No state needs to survive between commands, because bulk SRAM has no reset requirement and a new owner must initialise its regions (HDS section 10.5). |

CLK-CORE and CLK-APB are unchanged. All gating is local to CLK-CORE. The shared host clock constraint of HDS section 7.1 is unchanged.

### 3.3 Interfaces added

| Interface | Direction | Signals | Present when |
|---|---|---|---|
| IF-007 power Q-Channel | SoC power controller to IP | `i_pwr_qreqn`, `o_pwr_qacceptn`, `o_pwr_qdeny`, `o_pwr_qactive` (names follow the Arm AMBA low-power interface Q-Channel; revision to be pinned, the document is not in this repository) | `PARA_PWR_HANDSHAKE_EN` |
| IF-006 bank sleep | core to bank adapter | `o_sram_slp[j]`, `i_sram_slp_ack[j]` per bank | `PARA_BANK_SLEEP_EN` |
| DFT | SoC to IP | `i_dft_test_en` (HDS TD-05) | `PARA_CLK_GATE_EN` or `PARA_PWR_DOMAIN` |

D6 shows the same pattern in a shipping NPU: a power Q-Channel and a clock and power management block next to the DMA, MAC and output units (functional block diagram).

### 3.4 Processing element and array

One PE per row and column position. Fixed per HDS section 8.1: PE forwarding and accumulator feedback are not parameters.

| Stage | Content | Optional register | Low-power hook |
|---|---|---|---|
| Operand capture | A and B operand registers, format conversion (INT8, BF16, FP16) | `PIPELINE_INPUT_EN` | Operand isolation: registers hold when the valid bit is clear |
| Multiply | INT8 8x8 signed multiplier; BF16/FP16 multiplier; two lanes plus a product adder in 2:4 sparse mode | `PIPELINE_MUL_EN` | Integer zero-operand gating (section 5.3); no zero gating for floating point |
| Accumulate | 32-bit integer or FP32 accumulator, one-cycle feedback, fixed | none | Accumulator clock enabled only for valid updates |
| Drain | Result to `m_accum` | `PIPELINE_EPILOGUE_EN` | Whole array clock gated when idle |

An array has `PARA_MAC_ROW` x `PARA_MAC_COL` PEs. The tile scheduler of the active command hands independent output tiles to arrays; one command owns all arrays (HDS DEC-006). With fewer independent tiles than arrays, unused arrays stay gated or off.

### 3.5 Command timeline for one dense GEMM tile (informative)

| Step | Unit | Overlaps with |
|---|---|---|
| 1 Accept and capture source registers | adapter | previous command compute |
| 2 Delayed non-kill commit | adapter, host | none, DMA is gated until commit (REQ-IF-001) |
| 3 Descriptor fetch and validate | read DMA, staging | previous command compute (DEC-026) |
| 4 Tile fill A and B | read DMA, optional `m_wdec`, SRAM | previous tile compute (ping-pong) |
| 5 Feed and compute | arrays | next tile fill |
| 6 Drain and epilogue | accumulate, `m_elemwise` | next tile compute |
| 7 Write back | write DMA | next tile fill |
| 8 Result and completion | adapter | none |

### 3.6 Weight decoder `m_wdec` and stream format

Purpose: cut the bytes read per weight on the memory-bound decode path. Sizing check (research report section 9.1): one active array row consumes about as many weight bytes per second as one AXI port delivers, so bytes per weight, not row occupancy, limits batch-one decode. D6 (weight decoder, lossless compression) and D9 (sparse compression) show the same mechanism in shipping IP.

The decoder reads a per-column stream, writes the decompressed INT8 weights into the B tile region of the SRAM, and is otherwise invisible to the arrays. Stream layout is **independent of the array geometry**, so one packed weight blob serves every tier (REQ-SW-004).

| Item | Variant 1 (bitmap, `PARA_WDEC_MODE` at least 1) | Variant 2 (table, `PARA_WDEC_MODE` 2) |
|---|---|---|
| Group | 64 weights along K for one output column | 256 weights along K for one output column |
| Group bytes | 8-byte presence bitmap (bit i set means weight i is nonzero, little-endian bit order) followed by the nonzero INT8 weights in index order | 16-byte codebook of signed INT8 values followed by 128 bytes of 4-bit indices, index i in byte i/2, low nibble for even i |
| Group size | 8 + number of nonzero weights; 72 bytes dense, 24 bytes at 75 % zeros (3 bits per weight), 14.4 bytes at 90 % | fixed 144 bytes (4.5 bits per weight) |
| Column stream | groups in K order, K padded with zero weights to a group multiple, stream padded with zero bytes to a multiple of 4 | same, no stream padding needed (144 is a multiple of 4) |
| Index | table of N+1 little-endian u32 byte offsets of the column streams, offset[0]=0, offset[N]=total | none, offsets follow from K and N |
| Loss | lossless | lossy only in the compiler: the compiler builds each codebook (for example by clustering); the decoder is exact |

Rules: a stream whose bitmap, group or offset table is inconsistent with K and N completes with the existing descriptor or shape status and writes no tensor output (REQ-PERF-004). Padding weights beyond K shall be zero. The decoder shall accept one AXI beat per cycle and may emit up to four beats of decompressed data per cycle; a higher expansion ratio throttles to the SRAM write port. The bit-exact reference is [tcop_wdec_reference.py](../../project_support/tensor_coprocessor/tcop_wdec_reference.py).

**Descriptor extension (DEC-080, accepted 2026-11-30).** Release-1 descriptors with variant 0 are unchanged. OP-001 gains two values of the existing `implementation_variant` header byte: 1 for variant 1 and 2 for variant 2 (release-1 value 0 means raw weights). The schema of variants 1 and 2 is 896 bytes, equal to `PARA_MAX_DESCRIPTOR_BYTES`: the release-1 OP-001 layout with one extra TREF64 slot `b_index` at byte 576, which moves the inline lookup table from byte 576 to byte 640. Reference `b` describes the compressed stream (`base_addr`, `span_bytes` equal to the stream length). `b_index` holds the offset table for variant 1 and is all zero for variant 2. A build with a smaller `PARA_WDEC_MODE` rejects a larger variant with `TC_ERR_DESCRIPTOR_MODE`. OP-008 and fused OP-004 are not extended. The extension is merged into `descriptor_layout.json` as schemas `gemm_bitmap` (variant 1) and `gemm_table` (variant 2). `schema_minor` stays 0, since the variant byte selects the layout and a build that lacks the decoder already rejects an unknown variant. A stream inconsistent with K and N completes with `TC_ERR_WEIGHT_STREAM` (0x31).

## 4. Performance options

| ID | Option | Where | Effect | Cost and risk | Status |
|---|---|---|---|---|---|
| PO-1 | Weight decoder | `PARA_WDEC_MODE` | Fewer bytes per weight on the memory-bound path: about 2 to 2.7 times less weight traffic at 4 to 3 bits per weight, from a pruned or clustered model (research report 9.1) | Decoder, SRAM write bandwidth, ABI extension, compiler weight tooling. Gain depends on the model's weight statistics. | Selected for tiers M to X, qualification pending |
| PO-2 | Array scaling | `PARA_ARRAY_COUNT`, `PARA_MAC_ROW/COL` | Compute peak, section 2.2 | Area, operand injection bandwidth (HDS section 6.1.1) | Existing |
| PO-3 | AXI width | `PARA_TENSOR_AXI_DATA_W` | Port bandwidth | Routing, interconnect width converter | Existing; tier-dependent default |
| PO-4 | Decode batching on idle rows | compiler and runtime, no hardware | Weight bytes are read once for up to `PARA_MAC_ROW` token streams, so arithmetic intensity is about 2B operations per weight byte (B streams) instead of 2 | Needs concurrent streams; adds latency to wait for the batch | Selected, REQ-SW-002 |
| PO-5 | 2:4 sparse GEMM | OP-008, mask bit 4 | Doubles useful MACs per weight slot on pruned weights; D6 and D5 document the same scheme | Needs a pruned model; compiler pruning flow | Existing |
| PO-6 | Pipeline cuts | five cuts | Higher clock at a latency cost | Latency, area | Existing |
| PO-7 | Cross-command overlap | scheduler | Overlap a small command's arrays with the next command | Context storage, ordering analysis | Deferred under DEC-006 |
| PO-8 | Attention pruning | new operation | Less K/V traffic at long context (P8, P12, P13) | Not exact, so it conflicts with the exact numeric contracts of the HDS | Research only, not specified |
| PO-9 | Accumulator chain | OP-001 flags `acc_out`, `acc_in`, `PARA_ACC_CHAIN_EN` | A K above the cap runs on the array in a chain of commands instead of the host | Write and read of a 4-byte accumulator per output element per link, a carried-word comparator, a 32-bit write and read path | Specified, DEC-085 |

## 5. Low-power options

### 5.1 Power states

| State | Name | Entry | Exit | Visible effect |
|---|---|---|---|---|
| PS0 | Active | Work pending | Idle for `gate_delay` | none |
| PS1 | Idle-gated | Hardware: idle for the delay, policy at least 1 | Any issue, response or error activity | Gated clocks only; state kept; wake within two cycles |
| PS2 | Bank sleep | Hardware: idle, policy 2, `PARA_BANK_SLEEP_EN` | Allocation of a bank | SRAM banks in sleep; data not needed (section 3.2) |
| PS3 | Quiesced | IF-007 request accepted | `o_pwr_qactive` and controller exit | Arrays and, with `PARA_PWR_DOMAIN` 2, SRAM off; issue is held |

Transitions never need software in builds without CSR (mode 0): the policy is then fixed at the highest supported level. In mode 2 the register `tcop_pwr_ctrl` (section 6) lowers the policy, reset value 0 (no automatic gating) so bring-up is conservative.

### 5.2 Options

| ID | Option | Rule |
|---|---|---|
| LP-1 | Hierarchical clock gating, `PARA_CLK_GATE_EN` | Integrated clock-gating cells per array, per epilogue and reduction unit, per SRAM bank wrapper and for the weight decoder, each with test enable `i_dft_test_en`. Gate enables come from registered state one cycle ahead, never from a combinational path of the unit being gated. A unit is never gated while it owns a valid entry, a credit or an outstanding AXI response. This replaces the "no internal gating" policy of HDS sections 7.1 and 16 and agrees with TD-05. |
| LP-2 | Operand isolation, `PARA_OPERAND_ISOLATE_EN` | Registers at PE inputs hold when the valid bit is clear. |
| LP-3 | Array power domains, `PARA_PWR_DOMAIN` at least 1 | Arrays not needed by the active command are powered down after hysteresis and powered up before use. Outputs of a powered-down array are clamped to zero with valid low. No retention. |
| LP-4 | SRAM bank sleep, `PARA_BANK_SLEEP_EN` | Banks not allocated by the active mode's worksheet enter sleep. A bank wakes before its region is allocated. Sleep and wake use `o_sram_slp[j]` and `i_sram_slp_ack[j]`. |
| LP-5 | Q-Channel handshake IF-007, `PARA_PWR_HANDSHAKE_EN` | See section 5.4. |
| LP-6 | Traffic reduction | The decoder, 2:4 sparsity and low-precision datapaths lower external memory energy. No new hardware. |
| LP-7 | Frequency scaling | Out of IP scope. The IP shall contain no timeout or counter that depends on an absolute frequency, so an SoC clock controller can scale CLK-CORE when IF-007 reports quiescence. |

### 5.3 Operand isolation and zero gating

Isolation on the valid bit is safe for every precision. Gating the multiplier on a zero operand is allowed **only for the INT8 datapath**. For BF16 and FP16, multiplying a zero by infinity or not-a-number yields not-a-number and zero-skipping would change the result, so the floating-point datapaths shall not zero-skip (HDS DEC-068 fixes the floating-point order and exceptional-value behaviour).

### 5.4 IF-007 handshake

`o_pwr_qactive` is high while the queue is non-empty, any AXI response is outstanding, an error record is waiting for service, an OP-003 fence is pending, or a CV-X-IF issue is presented. The controller asks for quiescence with `i_pwr_qreqn` low. The IP accepts (`o_pwr_qacceptn` low) only when its drain conditions equal those of IF-004 quiescence: accepted work and results drained, every AXI response returned, no fence pending. Otherwise it denies with `o_pwr_qdeny`. After acceptance the IP holds `issue_ready` low; an arriving issue raises `o_pwr_qactive` so the controller exits quiescence (wake on issue). IF-004 remains the reset handshake and is not replaced. A Q-Channel accept does not authorise a reset.

### 5.5 Power intent

Replace the "not required" text of HDS section 7.4 by this table when a build sets any power option.

| Domain | Switchable | Isolation | Retention | Supply note |
|---|---|---|---|---|
| PD-AON | no | none | n/a | Shares the host core supply unless the SoC separates it |
| PD-ARR[i] | `PARA_PWR_DOMAIN` at least 1 | Output clamp to zero, valid low | none | Per array |
| PD-SRAM[j] | `PARA_PWR_DOMAIN` 2 or bank sleep | Macro sleep pin or isolation | none required | Per bank |

### 5.6 Power measurement

No power number is claimed. The method is the one of TD-04: activity-driven estimate from the post-synthesis netlist at the evaluation corner, reported with its activity file, separately for PS0, PS1, PS2 and PS3, with options on and off. The results equivalence check of PR-5 runs on the same netlists.

## 6. Capability and power registers (version 1.2)

Registers of release 1.1 are unchanged. The extension adds read-only capability registers so one driver can verify at start-up that it matches the hardware, and one power policy register. Builds without the CSR block (mode 0) have no readout and rely on the compiled profile header. The registers are merged into [tcop_regs.json](tcop_regs.json) and the `ASYNC_CSR` worksheet of the CSR workbook, and `tcop_version` reads 0x00010002 (DEC-081, accepted 2026-11-30).

| Offset | Register | Access | Content |
|---|---|---|---|
| 0x28 | `tcop_cap_id` | RO | Profile identifier, equal to `TCOP_BUILD_PROFILE_ID` |
| 0x2C | `tcop_cap_geom` | RO | `mac_row` [7:0], `mac_col` [15:8], `array_count` [23:16], `queue_depth` [27:24], `tier` [31:28] |
| 0x30 | `tcop_cap_feat` | RO | `algorithm_mask` [6:0], `data_prec` [7], `argmax_impl` [8], `xlen64` [9], `wdec_mode` [11:10], `clk_gate` [12], `operand_isolate` [13], `pwr_domain` [15:14], `bank_sleep` [16], `pwr_handshake` [17], `acc_chain` [18] |
| 0x34 | `tcop_cap_sram` | RO | SRAM size in KiB |
| 0x38 | `tcop_cap_bus` | RO | `axi_data_w` [15:0], `pipeline_cuts` [20:16] |
| 0x3C | `tcop_pwr_ctrl` | RW | `idle_policy` [1:0], `gate_delay` [11:4] in units of 16 cycles |
| 0x40 | `tcop_pwr_sts` | RO | `state` [2:0], `arrays_on` [15:8] |
| 0x44 | `tcop_cap_pipe` | RO | `depth_input` [1:0], `depth_mul` [4:2], `depth_drain` [6:5], `depth_epilogue` [10:7], `depth_post` [12:11], `depth_xbar` [14:13], `depth_ctrl` [18:15], `depth_mem` [21:19], `acc_cs` [22], `clk_async` [23], `fp_contexts` [27:24], `fp_loop_stages` [31:28] |

Capability registers are static build constants and need no new CDC. `tcop_pwr_ctrl` and `tcop_pwr_sts` use the generated asynchronous CSR bridge like the existing core-domain registers, so the CDC inventory of HDS section 7.2 gains no entry. Software reads `tcop_cap_id` before the first command and shall stop if it differs from its compiled `TCOP_BUILD_PROFILE_ID`.

## 7. Compiler and runtime support

### 7.1 Strategy: build the least compiler that works

Because the operations are coarse (PR-4), the cheapest correct compiler is:

1. **Reuse a framework front end.** Offload supported subgraphs from an existing graph runtime through an execution-provider or external-code-generation hook (for example ONNX Runtime or TVM BYOC). The framework parses, optimises and runs the unsupported rest on the host. We implement only the pattern table of the nine operations.
2. **Chunk planner and descriptor emitter** from the profile. Both exist as code: [tcop_profile.py](../../project_support/tensor_coprocessor/tcop_profile.py) (capability queries, chunk planning, weight-variant choice) and the encoder [tcop_descriptor_encode.h](../../project_support/tensor_coprocessor/tcop_descriptor_encode.h).
3. **Runtime library** with the S-mode driver duties already specified (cache maintenance, submit lock, error service, HDS section 11.2 and ISA section 7.1).
4. **Later, optionally**, a native MLIR/TOSA back end. D6 shows the same ordering in practice: a compiler that targets the Tensor Operator Set Architecture and an open-source driver, one compiled network driving NPUs of 128 to 2,048 MACs per cycle.

### 7.2 Layers

| Layer | Content | Source of truth |
|---|---|---|
| L0 | Profile JSON, generated headers, capability registers | `profiles/*.json` |
| L1 | Descriptor encoder, DMA span checks, reference models (INT8 requantisation, GEMM, elementwise, reduce, argmax, attention, softmax, layer norm, sparse, linear attention, weight streams) | `project_support/tensor_coprocessor/` |
| L2 | Runtime and driver | HDS section 11, ISA section 7 |
| L3 | Partitioner, legaliser, chunk planner, memory planner, descriptor emitter | this section |
| L4 | Framework hook | ONNX Runtime or TVM |

### 7.3 Capability-driven lowering

| Step | Rule |
|---|---|
| Operation support | An operation is offloaded only when the profile's `qualified_precision_rows` enables its operation/precision pair (`Profile.supports`). Otherwise it stays on the host and appears in the coverage report. |
| Precision | The model's quantisation decides the precision; the compiler never changes a precision to fit a tier. |
| Chunking | For OP-001, a command shall satisfy the caps of HDS section 8: M, N and K caps, at most 2^35 products, at most 4,096 output tiles of `mac_row` x `mac_col`, and the logical read and write spans. `plan_gemm_chunks` splits M first, then N. Worked example: INT8 M=1,024, N=4,096, K=4,096 is four commands of M=256 on tier M, sixteen on tier S and one on tier X. |
| K above the cap | With `acc_chain=1` the planner (`plan_gemm_commands`) splits K into ceil(K / cap) commands over one output block: `acc_out` on all but the last, `acc_in` on all but the first, two alternating 4-byte accumulator buffers, and bias, residual, requantization and activation on the last command. The result equals one command (FP bit for bit, because the FP32 accumulator is carried as in DEC-068). INT8 needs a K total of at most 131,071 for a 32-bit accumulator. Without the parameter, or above the INT8 total, the operation stays on the host. Chaining through `initial_c` as an addend does not work, since the INT8 output is requantized and the FP output rounded between commands (DEC-085). |
| Decode batching | Independent token streams that share a weight matrix are stacked as rows of one command, up to `mac_row` rows (PO-4). |
| Weight variant | `choose_weight_variant` picks raw, bitmap or table by exact compiled size, only when the build decodes the variant and K is at least 256. Raw wins ties, so a dense layer is never expanded. |
| Memory planning | Buffers aligned to `PARA_DMA_ALIGN_BYTES`, all inside the SoC DMA aperture, no overlap between output and input (ISA rules). |

### 7.4 One model package for every tier

A deployable package holds the graph, the weights (raw plus optional pre-packed weight streams, which are tier-independent) and the requantisation records. Descriptors contain absolute addresses and chunk sizes, so the runtime builds them at load time from the package and the profile read from the hardware or compiled in. Nothing in the package depends on `mac_row`, `mac_col` or `array_count`.

Cross-tier results: integer operations give identical bits on every tier. Floating-point OP-001 uses a logical-K order independent of geometry. OP-005 depends on the build's K/V tile width, so bit comparison is valid only between builds with equal `PARA_ATTN_TILE_KV` (README note on TEST-040). The conformance harness (TEST-058) states this per operation.

### 7.5 Milestones

| Milestone | Deliverable | Exit evidence |
|---|---|---|
| M0 | INT8 GEMM and requantisation kernels on the RV32 driver, descriptor emitter, golden tests against the reference models | Bit-exact on tier S and M in simulation |
| M1 | Framework hook for OP-001 and OP-002 with a coverage report | One real model partitioned, host fallback verified |
| M2 | Operations 003 to 009 | Each against its reference model |
| M3 | Weight packing and 2:4 pruning tools | Round trip against `tcop_wdec_reference.py` and the sparse reference |
| M4 | Optional MLIR/TOSA back end | Parity with M1 to M3 |

Open items: SW-OPEN-2 (which framework hook first), SW-OPEN-3 (lossy table quantiser and its accuracy criteria).

## 8. Verification additions

| Test | Purpose |
|---|---|
| TEST-051 | Profile legality and tier equivalence: valid tiers accepted, invalid combinations rejected, identifier stable, option-off build cycle-equal to the release-1 reference |
| TEST-052 | Capability registers equal the build constants; driver refuses a mismatching identifier |
| TEST-053 | Weight decoder against the bit-exact reference, malformed streams, variant gating |
| TEST-054 | Clock-gating equivalence and gate-enable safety |
| TEST-055 | Operand-isolation equivalence, integer zero-skip, no floating-point zero-skip |
| TEST-056 | IF-007 accept, deny and wake on issue; domain sequencing, isolation, bank sleep; interaction with IF-004 and reset |
| TEST-057 | Compiler legalisation, chunk plans and variant choice against the HDS caps |
| TEST-058 | One model on every tier: equal bits for integer operations, per-operation rule for floating point |
| TEST-059 | OP-001 accumulator chain against one command, range boundaries and flag gating |
| TEST-060 | Depth sweep equivalence and the model minimum of each timing profile |
| TEST-061 | Clock-domain crossing of commands, results and errors with the separate tensor clock |
| TEST-062 | FP accumulator contexts and loop ranks against the ordered reference and the lane formula |
| TEST-063 | Sizing module against the HDS worksheet numbers, scaled profiles, and the generated tables |

Rows for these tests, the requirements and the decisions are in HDS sections 3, 15.2, 19 and 20.2. `python scripts/check_tensor_spec.py` runs the profile, chunk-plan and weight-stream checks that need no RTL.

## 9. Decisions and open items

| ID | Decision | Status |
|---|---|---|
| DEC-077 | One core, build profiles and four named tiers (S, M, L, X) | Proposed by this companion |
| DEC-078 | Replace "no internal clock gating" by optional hierarchical gating with test enable (LP-1) and add operand isolation (LP-2) | Proposed; needs DFT owner |
| DEC-079 | Optional array and SRAM power domains without retention, IF-007 Q-Channel (LP-3 to LP-5) | Proposed; needs SoC power-controller owner |
| DEC-080 | Weight decoder streams and the OP-001 descriptor variants | Accepted 2026-11-30; merged, `schema_minor` unchanged, status 0x31 added |
| DEC-081 | Capability and power registers, `tcop_version` 1.2 | Accepted 2026-11-30; merged into the CSR model and workbook |
| DEC-082 | Build-profile JSON v2 is the single configuration source | Implemented in the generator and checker |
| DEC-083 | Compiler strategy: framework hook first, chunk planner, no instruction scheduling | Proposed |
| DEC-084 | Integer zero-skip only; no floating-point zero-skip | Proposed |
| DEC-085 | OP-001 accumulator chain for a K above the cap (closes SW-OPEN-1) | Accepted 2026-11-30 |
| DEC-086 | Timing target above 1 GHz: frequency, corner and DC margin | Accepted 2026-11-30: 1 GHz, SS, margin 0.3 |
| DEC-087 | Selectable separate tensor clock with an asynchronous command FIFO after commit | Accepted 2026-11-30 as a parameter |
| DEC-088 | Selectable pipeline depths and a carry-save INT8 accumulator | Accepted 2026-11-30 as parameters |
| DEC-089 | Selectable FP32 loop ranks and accumulator contexts (interleave, lower rate); wide accumulator reserved | Accepted 2026-11-30 as parameters |
| DEC-090 | `PARA_FP_NUMERIC_MODE=1` reserved until a numeric contract exists | Accepted 2026-11-30 |
| DEC-091 | Parametric scaling and sizing by one module; SRAM minimum enforced; tables generated | Accepted 2026-11-30 |
| DEC-092 | Pipeline clock gating, rank (L2) and PE group (L3) | Accepted 2026-12-02 |
| DEC-093 | Low-latency command path: prefetch after commit, header-first validation | Accepted 2026-12-02 |

Not decided here: process technology and corner, absolute power and area, the tier SRAM sizes, the Q-Channel revision, and the lossy table quantiser.

## 10. Timing closure: parameters chosen per circumstance

Full analysis: [TENSOR_1GHZ_TIMING_STUDY.md](../../project_support/reports/tensor_1ghz_2026-11-30/TENSOR_1GHZ_TIMING_STUDY.md). The estimates come from unit delays measured in the cluster DC runs (SS, 40.4 ps per cell, full adder 145 ps); no tensor RTL exists, so the depths are candidates verified only against that model (REQ-TIME-004). The accepted target is 1 GHz, SS, DC margin 0.3 (DEC-086). Every option below is a build parameter (DEC-087 to DEC-090): one core, and the SoC picks the implementation that fits its clock, area and workload.

### 10.1 Parameters

| Parameter (profile key) | Choices | Selects |
|---|---|---|
| `PARA_CLK_TENSOR_ASYNC_EN` (`clk_tensor_async`) | 0, 1 | 0: datapath on the host clock, no crossing. 1: own clock, asynchronous command FIFO after commit; required above the host limit |
| `PARA_PIPE_DEPTH_*` (`pipe_depth_*`) | see section 2.3 | extra register ranks at eight boundaries; results do not depend on them |
| `PARA_ACC_CS_EN` (`acc_cs`) | 0, 1 | 0: INT8 accumulator with a 32-bit adder (closes to 1.38 GHz at margin 0.3). 1: carry-save with the final adder in the drain |
| `PARA_FP_ACC_LOOP_STAGES` (`fp_acc_loop_stages`) | 1 to 8 | L, register ranks in the FP32 accumulate loop |
| `PARA_FP_ACC_CONTEXTS` (`fp_acc_contexts`) | 1 to 8 | C, interleaved accumulators per PE. Rate per PE is min(1, C / L) |
| `PARA_FP_NUMERIC_MODE` (`fp_numeric_mode`) | 0 | 0 only; 1 is reserved |

### 10.2 Which implementation for which circumstance

| Circumstance | Setting | Cost |
|---|---|---|
| Host-limited clock, bring-up (about 0.5 GHz or less) | `clk_tensor_async` 0, depths 0, C = L = 1, `acc_cs` 0 | none: the release-1 behaviour; the tier profiles `tcop_tier_{s,m,l,x}.json` |
| 1 GHz, SS, margin 0.3, full FP rate | `clk_tensor_async` 1; mul 2, drain 1, epilogue 7, post 1, ctrl 3, mem 2 (placeholder for the macro), xbar 1 on tier X; C = L = 4 | PE area +40 % (S) to +53 % (M, L, X); profiles `tcop_tier_{s,m,l,x}_1ghz.json` |
| 1 GHz, area first, FP rarely used | as above with C = 1 and L = 4 | FP rate per PE 1/4; saves three accumulator contexts per PE |
| 1 GHz with a proven dual-path FP adder | L = 3, C = 3 | one rank and one context less; needs RTL evidence |
| INT8 only | `PARA_DATA_PREC` 0: C = L = 1, no FP product ranks | smallest PE |
| 1.5 GHz, SS, margin 0.3 | mul 3, drain 1, epilogue 12, post 2, ctrl 6, `acc_cs` 1, L = C = 6, xbar 2 on tier X | more ranks and contexts; see the study |
| The host also reaches the target | `clk_tensor_async` 0 | removes the crossing |
| Slow SRAM macro or a large die | raise `pipe_depth_mem`, `pipe_depth_xbar` | latency only |
| 2 GHz, SS, margin 0.3 | not reachable by pipeline alone (the carry-save loop 0.34 ns exceeds the 0.305 ns budget) | needs margin 0 or a faster node |

### 10.3 Rules

- Results, status codes and error priority do not depend on any depth, on `acc_cs` or on C and L (REQ-TIME-001). Within one context the FP32 order and rounding of DEC-068 hold.
- `pipeline_cuts` (for the capability register `tcop_cap_bus`) derives from the depths: bit 0 input, 1 multiplier, 2 epilogue, 3 post, 4 memory response.
- A build without floating point has C = L = 1. A target above `HOST_FMAX_MHZ_SS` (550 MHz, from the worst cluster path of 1.77 ns) needs `clk_tensor_async`.
- `tcop_cap_pipe` (0x44) reports all of them so the driver and the compiler performance model can read the build; the compiler uses `Profile.fp_rate()` and `Profile.pipeline_latency_cycles()`.
- A profile with `timing_closure=1` is checked against the model minimum for its target by `python scripts/check_tensor_spec.py` (REQ-TIME-004). That is not a replacement for STA.

## 11. Sizing: TOPS, RAM and pipeline of each configuration

One module, `project_support/tensor_coprocessor/tcop_sizing.py`, implements every equation below. `scripts/generate_sizing_tables.py` regenerates the tables of section 11.6 from the profiles, and `check_tensor_spec.py` fails when the companion and the code differ. A new size is derived with `scale_profile(base, name, R, C, A, MHz, margin)`; the generator then checks legality, including the SRAM minimum.

### 11.1 Scale parameters

R = `mac_row`, C = `mac_col`, A = `array_count`, g = `array_grid_m`, Kt = `tile_k`, W = `axi_data_w`, f = `target_freq_mhz`. The tile of the array grid is Mt = R x g by Nt = C x A / g. e = 2 bytes when the build has BF16/FP16, else 1.

### 11.2 Throughput

| Quantity | Equation |
|---|---|
| MACs per cycle | R x C x A |
| INT8 peak TOPS | 2 x R x C x A x f / 10^6 (f in MHz). Check: R = C = 32, A = 16 needs f = 1,953.125 MHz for 64 TOPS (PPA-001) |
| BF16/FP16 peak TFLOPS | INT8 peak x min(1, C_fp / L), with C_fp = `fp_acc_contexts` and L = `fp_acc_loop_stages` |
| AXI bandwidth (GB/s) | W / 8 x f / 1,000, the DMA runs on the tensor clock |
| Decode roofline (TOPS) | min(INT8 peak, bandwidth x 2 / b / 1,000), b = bytes per weight: 1 raw, 0.5625 table stream, 0.375 bitmap stream at 25 % density |

Peaks are ideal: every PE busy every cycle. Sparse 2:4 skips half of the products of OP-008; the dense-equivalent figure is not added to the peak.

### 11.3 SRAM

The minimum of MEM-001 follows the capacity worksheet of HDS section 10.5. Modes do not overlap, so the minimum is the descriptor storage plus the largest mode.

| Mode | Bytes |
|---|---|
| Descriptors (two raw banks) | 1,792 |
| GEMM, OP-008 as an upper bound | 2 x (Mt x Kt + Kt x Nt) x e (ping-pong A and B) + 4 x Mt x Nt (accumulator tile) + decoder buffer 2 x Nt x 72 (mode 1) or x 144 (mode 2) |
| Attention OP-005 | `attn_contexts` x 219,264 (214.125 KiB, six tile buffers, Dqk = 4,096, Dv = 128) |
| Softmax OP-006 | 4 x `max_row_len` (in-place FP32 exp row) |
| LayerNorm OP-007, plan 0 | 2 x `max_row_len` + 4,096 (streamed gamma and beta stripes) |
| LayerNorm, plan 1 | 6 x `max_row_len` (one row, gamma and beta retained) |
| LayerNorm, plan 2 | 8 x `max_row_len` (two rows, gamma and beta retained) |

Worked numbers: OP-006 257.75 KiB, OP-007 133.75, 385.75 and 513.75 KiB for plans 0, 1 and 2, OP-005 215.875, 430.0 and 858.25 KiB for one, two and four contexts, and the 128 x 128 tile (INT8, Kt = 128) with 16 KiB A and B tiles, 64 KiB ping-pong and a 64 KiB accumulator tile. Not counted: OP-002, OP-003, OP-004 and OP-009 (streaming or no worksheet), parsed fields and macro rounding. The PE accumulator state is separate (MEM-002): R x C x A x max(32 x (2 with carry-save), 32 x C_fp) bits.

### 11.4 Pipeline

| Quantity | Equation |
|---|---|
| Ranks on the result path | input + mul + drain + epilogue + post + xbar (`pipe_depth_*`) |
| First result (cycles) | 1 + (R + C - 2) + ranks on the result path; (R + C - 2) is the systolic skew |
| Command start (cycles) | `pipe_depth_mem` + `pipe_depth_ctrl` |
| First result (ns) | cycles x 1,000 / f |
| Tile efficiency without overlap | Kt / (Kt + first-result cycles); double-buffered tiles hide it when Kt is above the first-result cycles |
| Added flip-flops | per PE: mul x 38 + (FP build) mul x 40 + input x 40 + (accumulator bits - 32); epilogue: ceil(R x C x A / 256) lanes x epilogue x 160 |
| Added area | flip-flops x 5.29 um2 (mean flip-flop of the cluster netlist) |

Depths come from the timing model at the target clock (section 10); `scale_profile` fills them. Results never depend on them (REQ-TIME-001).

### 11.5 Procedure for a new size

1. Choose R, C, A, the clock and the DC margin, and a base tier for the precision, families and options.
2. Run `scale_profile`: it sets the depths, the accumulator form, L and C_fp, the tensor clock, the global wire ranks and the smallest multiple of 64 KiB SRAM that holds the minimum.
3. Add the profile file, run `python scripts/generate_sizing_tables.py`, and review the rows of section 11.6.
4. The generator rejects the profile when it is illegal. Replace the placeholder memory rank with the SRAM macro datasheet and confirm by STA.

### 11.6 Tables (generated)

<!-- SIZING-TABLES:BEGIN -->

**Table 11-1. Throughput (ideal peak at the profile clock).**

| Profile | R x C x A | MACs per cycle | MHz | INT8 TOPS | BF16/FP16 TFLOPS | FP rate C/L | AXI GB/s | Decode TOPS, raw weights | Decode TOPS, table stream |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| S | 8 x 8 x 1 | 64 | 286 | 0.037 | none | n/a | 2.3 | 0.005 | n/a |
| M | 16 x 16 x 1 | 256 | 286 | 0.146 | 0.146 | 1.0 | 4.6 | 0.009 | n/a |
| L | 32 x 32 x 4 | 4,096 | 286 | 2.343 | 2.343 | 1.0 | 9.2 | 0.018 | 0.033 |
| X | 32 x 32 x 16 | 16,384 | 286 | 9.372 | 9.372 | 1.0 | 9.2 | 0.018 | 0.033 |
| S-1G | 8 x 8 x 1 | 64 | 1000 | 0.128 | none | n/a | 8.0 | 0.016 | n/a |
| M-1G | 16 x 16 x 1 | 256 | 1000 | 0.512 | 0.512 | 1.0 | 16.0 | 0.032 | n/a |
| L-1G | 32 x 32 x 4 | 4,096 | 1000 | 8.192 | 8.192 | 1.0 | 32.0 | 0.064 | 0.114 |
| X-1G | 32 x 32 x 16 | 16,384 | 1000 | 32.768 | 32.768 | 1.0 | 32.0 | 0.064 | 0.114 |

**Table 11-2. SRAM (MEM-001 minimum by the HDS 10.5 worksheet, KiB) and PE state.**

| Profile | Tile Mt x Nt, Kt | GEMM | Attention | Softmax | LayerNorm (plan) | Largest + descriptors = minimum | Configured | Headroom | PE accumulators |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| S | 8 x 8, 128 | 4.25 | 0 | 0 | 0 (1) | 6 | 64 | 58 | 0.2 |
| M | 16 x 16, 128 | 19.25 | 214.125 | 256 | 384 (1) | 385.75 | 512 | 126.25 | 1.0 |
| L | 64 x 64, 128 | 98 | 214.125 | 256 | 512 (2) | 513.75 | 1,024 | 510.25 | 16.0 |
| X | 128 x 128, 128 | 228 | 214.125 | 256 | 512 (2) | 513.75 | 2,048 | 1,534.25 | 64.0 |
| S-1G | 8 x 8, 128 | 4.25 | 0 | 0 | 0 (1) | 6 | 64 | 58 | 0.2 |
| M-1G | 16 x 16, 128 | 19.25 | 214.125 | 256 | 384 (1) | 385.75 | 512 | 126.25 | 4.0 |
| L-1G | 64 x 64, 128 | 98 | 214.125 | 256 | 512 (2) | 513.75 | 1,024 | 510.25 | 64.0 |
| X-1G | 128 x 128, 128 | 228 | 214.125 | 256 | 512 (2) | 513.75 | 2,048 | 1,534.25 | 256.0 |

**Table 11-3. Pipeline (register ranks, latency and cost).**

| Profile | Depths in/mul/drain/epi/post/mem/xbar/ctrl | Total ranks | First result (cycles) | First result (ns) | Start (cycles) | Tile efficiency, no overlap | FP L / C | Added flip-flops (k) | Added area (mm2) |
|---|---|---:|---:|---:|---:|---:|---|---:|---:|
| S | 0/0/0/0/0/0/0/0 | 0 | 15 | 52 | 0 | 89.5% | 1 / 1 | 0.0 | 0.00 |
| M | 0/0/0/0/0/0/0/0 | 0 | 31 | 108 | 0 | 80.5% | 1 / 1 | 0.0 | 0.00 |
| L | 1/1/0/0/0/0/0/0 | 2 | 65 | 227 | 0 | 66.3% | 1 / 1 | 483.3 | 2.56 |
| X | 1/1/0/1/1/1/0/0 | 5 | 67 | 234 | 1 | 65.6% | 1 / 1 | 1,943.6 | 10.28 |
| S-1G | 0/2/1/7/1/2/0/3 | 16 | 26 | 26 | 5 | 83.1% | 1 / 1 | 6.0 | 0.03 |
| M-1G | 0/2/1/7/1/2/0/3 | 16 | 42 | 42 | 5 | 75.3% | 4 / 4 | 65.6 | 0.35 |
| L-1G | 1/2/1/7/1/2/0/3 | 17 | 75 | 75 | 5 | 63.1% | 4 / 4 | 1,214.0 | 6.42 |
| X-1G | 1/2/1/7/1/2/1/3 | 18 | 76 | 76 | 5 | 62.7% | 4 / 4 | 4,855.8 | 25.69 |

**Table 11-4. Scaling examples derived by `scale_profile` from a base tier and a target clock (SS, DC margin 30 %).**

| Example | Base | R x C x A (grid) | MHz | Tensor clock, carry-save | FP L = C | Depths in/mul/drain/epi/post/mem/xbar/ctrl | SRAM minimum, configured (KiB) | INT8 TOPS | FP TFLOPS | First result (ns) |
|---|---|---|---:|---|---:|---|---|---:|---:|---:|
| E1 | M | 12 x 12 x 1 (1x1) | 800 | async, no | 3 | 0/1/0/6/1/2/0/3 | 385.75, 448 | 0.230 | 0.230 | 39 |
| E2 | M | 24 x 24 x 6 (2x3) | 1000 | async, no | 4 | 0/2/1/7/1/2/0/3 | 385.75, 448 | 6.912 | 6.912 | 58 |
| E3 | M | 64 x 64 x 4 (2x2) | 1000 | async, no | 4 | 0/2/1/7/1/2/1/3 | 385.75, 448 | 32.768 | 32.768 | 139 |
| E4 | M | 32 x 32 x 16 (4x4) | 1500 | async, yes | 6 | 0/3/1/12/2/2/2/6 | 385.75, 448 | 49.152 | 49.152 | 55 |
| E5 | S | 16 x 16 x 2 (1x2) | 1000 | async, no | none | 0/2/1/7/1/2/0/3 | 15.75, 64 | 1.024 | none | 42 |

<!-- SIZING-TABLES:END -->

Limits: ideal peaks, not sustained values; the SRAM minimum covers the modes of the HDS worksheet; flip-flop counts and areas are first-order estimates from cluster cell areas; depths are model results, not STA.
