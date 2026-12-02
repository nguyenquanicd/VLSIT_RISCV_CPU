# Review of the tensor coprocessor specification for 1 GHz, low latency, module diagrams and pipeline clock gating

Date: 2026-12-02. Reviewed: `VLSIT_TENSOR_COPROCESSOR_HDS.md`, the scalable-configuration companion (sections 10 and 11), the figures folder, `tcop_sizing.py`, the generator and the checker. Target: 1 GHz, SS, DC margin 0.3 (DEC-086). Result: [microarchitecture companion](../TENSOR_COPROCESSOR_MICROARCH_1GHZ.md).

**Tóm tắt (Vietnamese).** Spec đã có mục tiêu 1 GHz và tham số pipeline, nhưng còn thiếu ba thứ cho yêu cầu mới: (1) không có ngân sách độ trễ, nên không biết pipeline sâu ảnh hưởng thế nào đến một lệnh; (2) clock gating chỉ có ở mức khối khi rảnh, trong lúc chạy mọi PE vẫn nhận clock dù không có dữ liệu (decode M = 1 lãng phí 31 trên 32 hàng); (3) thiếu sơ đồ khối cho PE, array, epilogue, đường lệnh và cây gating, và thiếu waveform về hiệu năng. Bản cập nhật thêm companion kiến trúc vi mô, sáu sơ đồ, sáu waveform, hai tham số gating, ba requirement, hai test và hai quyết định.

## 1. Findings

| ID | Severity | Locator | Finding | Resolution |
|---|---|---|---|---|
| R-201 | High | HDS sections 9 to 13, PPA-006 | No latency requirement or budget per command. A small command at 1 GHz is dominated by two AXI round trips and a write response (about 66 % of 690 ns for GEMM 16 x 16 x 256 on tier M), so the pipeline depth matters less than prefetch. Descriptor prefetch appears only as an SRAM-sizing remark. | REQ-PERF-006, options LL-1 to LL-6, Table U-1 generated from `latency_budget`, WP-4. DEC-093 makes prefetch the default with a queue of two or more |
| R-202 | High | LP-1, HDS section 7.1 | Gating is per unit and only after idle hysteresis. While a command runs, every PE of an active array is clocked even without valid data: decode (M = 1) uses one row of 32 on tiers L and X. | REQ-PWR-006 (L2 rank gating) and REQ-PWR-007 (L3 row/column groups), parameters `stage_clk_gate` and `cg_group` (DEC-092), Table U-2 |
| R-203 | High | REQ-PARAM-005, section 10 of the scalable companion | Pipeline ranks are specified as register insertion, without a rule for their enables. At 1 GHz the ICG enable path is a timing group of its own (`reg2icg` in the cluster runs); a combinational enable from the previous stage would fail it. | Rules CG-1 to CG-6: registered enables one cycle ahead, ICG instead of a hold multiplexer, valid and pointers never gated, test enable |
| R-204 | Medium | figures/ | Diagrams exist for the top level (release-1 view), the adapter, the memory path and the control FSM. None shows the PE, the array with drain and epilogue lanes, the command path with its crossing, or the gating hierarchy; the top level does not show CLK-TENSOR. | Figures U-1 to U-6, SVG and draw.io, generated |
| R-205 | Medium | WF-001 to WF-017 | All waveforms are handshake and ordering sequences; none shows throughput, latency or gating. | WP-1 to WP-6, WaveJSON and SVG, generated from the tier M 1 GHz profile |
| R-206 | Medium | HDS host/tensor timing boundary | The text still reads as if the shared CLK-CORE were fixed. With `clk_tensor_async` the 1 GHz profiles use their own clock; the shared clock remains the default for builds within the host limit. | Stated in the companion section 2 and REQ-TIME-002; the HDS paragraph is kept for the synchronous default |
| R-207 | Medium | HDS section 10.2.2, PPA-008 | Ordered FP32 sums in softmax and LayerNorm have the same loop limit as the PE (2.1 ns, L = 4), but the lanes are not required to interleave rows. | Companion section 4.5: interleave at least L independent rows per lane |
| R-208 | Low | timing study only | The epilogue lane count rule E = ceil(R x C x A / 256) was only in the study. | Companion section 4.3 |
| R-209 | Observation | all numbers | Latency, activity and rank counts are first-order estimates. | Listed as limits; RTL, STA and power analysis replace them |

## 2. What changed

| Artifact | Change |
|---|---|
| [Microarchitecture companion](../TENSOR_COPROCESSOR_MICROARCH_1GHZ.md) | New: module table, per-module pipeline tables, latency budget and options, clock-gating levels and rules, pipeline options per boundary |
| Figures | `ua1g_top`, `ua1g_pe`, `ua1g_array`, `ua1g_mem`, `ua1g_cmd`, `ua1g_cg` (SVG, draw.io); `wp01` to `wp06` (WaveJSON, SVG) |
| Scripts | `diagram_lib.py`, `generate_microarch_diagrams.py`, `wavejson_svg.py`, `generate_perf_waveforms.py`; `latency_budget` and `clocked_fraction` in `tcop_sizing.py`; latency tables in `generate_sizing_tables.py` |
| Profiles, generator, CSR | `stage_clk_gate`, `cg_group`; `tcop_cap_feat` bits 19 to 21 |
| HDS | REQ-PERF-006, REQ-PWR-006, REQ-PWR-007, TEST-064, TEST-065, DEC-092, DEC-093, two parameter rows |
| Checker | latency and activity tables, diagrams and waveforms regenerated and compared, gating legality |

## 3. Limits

- No RTL; no STA or power analysis of the gating.
- The AXI latency and the host clock of the latency model are assumptions.
- The SRAM macro timing is unknown.
