# Review of the tensor coprocessor specification for performance, low power and scalable configuration

Date: 2026-11-30. Reviewed: `VLSIT_TENSOR_COPROCESSOR_HDS.md` (version 0.1 draft, 4,422 lines before this update), the instruction-set companion, the CSR model, `scripts/generate_tensor_descriptor_layout.py` and `scripts/check_tensor_spec.py`. Evidence: the [research report](../../../research/tensor_coprocessor_perf/vlsit_riscv_tensor_perf_research_report.md) (status INCOMPLETE) and the arithmetic of HDS section 13.

**Tóm tắt (Vietnamese).** Spec đã chặt về ABI và số học nhưng thiếu ba thứ cho yêu cầu mới: (1) một nguồn cấu hình duy nhất cho nhiều SoC, kèm khả năng để compiler đọc; (2) tùy chọn tiết kiệm năng lượng, vì chính spec tự mâu thuẫn về clock gating; (3) đòn bẩy cho decode bị giới hạn bởi băng thông. Bản cập nhật thêm companion cấu hình mở rộng, tám quyết định DEC-077..084, mười ba requirement và tám test, mà không đổi ABI release-1.

## 1. Findings

| ID | Severity | Locator | Finding | Resolution in this update |
|---|---|---|---|---|
| F-101 | Major | HDS sections 7.1, 16, 17.2 versus TD-05 and PPA-003 | The text says the IP has no internal clock gating and no clock-gating test enable, while TD-05 allows approved integrated clock gates with `i_dft_test_en` and PPA-003 counts clock-gated idle arrays. | DEC-078: optional `PARA_CLK_GATE_EN` with test enable and safety rules (REQ-PWR-002). Sections 7.1, 16 and 17.2 changed; TD-05 points to DEC-078. |
| F-102 | Major | HDS section 7.4 | Power intent is "not required", yet the product class is battery-powered edge inference and the only low-power lever was removed. | DEC-079: optional array and SRAM domains without retention, bank sleep and IF-007 Q-Channel. Section 7.4 keeps the default and adds the conditional power intent. |
| F-103 | Major | HDS section 13, RV-016 | Batch-one decode is attributed to 3.125 % row occupancy. At the same clock one active row uses about as many weight bytes per second as one 256-bit AXI port delivers (research report section 9.1, inference), so the limit on one port is weight bytes. A new matrix-vector datapath would add area without a gain. | RV-024. Decode sizing paragraph in section 13. Levers: `PARA_WDEC_MODE`, 2:4 sparsity, stacking token streams as rows (PO-4). |
| F-104 | Major | HDS sections 8 and 13 | There is no mechanism that reduces bytes per weight; the traffic model of section 13 excludes compression. D6 and D9 of the research corpus show weight compression in shipping NPU IP. | DEC-080: weight decoder streams for OP-001 (descriptor variants, merged 2026-11-30), PPA-012. Gain depends on the model's weight statistics, so it is a candidate until measured. |
| F-105 | Major | HDS sections 4 and 8.1, software duties of section 11 | Configuration exists as parameters and prose tables (CFG-BASE, CFG-FULL, CFG-64TOPS). There is no single configuration source and no way for software to discover the build; the driver constant for the DMA alignment is "compiled into IP and driver". | DEC-077/082: build-profile JSON v2 with legality rules and a CRC-32 identifier, generated constants, capability registers (DEC-081, draft). Implemented in the generator and checked by `check_tensor_spec.py`. |
| F-106 | Major | HDS section 11 and the ISA companion | The compiler flow is not specified. Only the descriptor encoder, DMA span helpers and reference models exist. The only chunking example is prose in section 8.1. | Companion section 7: strategy (framework hook, chunk planner, descriptor emitter), capability-driven lowering rules, one tier-independent package, milestones. Code: `tcop_profile.py`, `tcop_wdec_reference.py`. |
| F-107 | Minor | HDS section 10.5 against the tier sizes | A mid-size build with all families needs more than 256 KiB: one 65,536-element OP-006 row with descriptors is 257.75 KiB and the OP-007 one-row plan 385.75 KiB. A 256-KiB tier M would force a lower row cap. | Tier M profile uses 512 KiB (the HDS screening example). Every release shall rerun the section 10.5 worksheet. |
| F-108 | Minor | HDS PPA-001 versus TD-01 | PPA-001 sets 1 GHz and a 2 GHz point; TD-01 plans CLK-CORE at 3.5 ns (about 286 MHz) because the host measures 3.40 ns at the evaluation corner. The two stay unreconciled. The new tier table quotes peaks at 1 GHz and notes the 286 MHz planning factor. | Not resolved; recorded in the companion section 2.2. |
| F-109 | Minor | HDS section 11 | Mode-0 builds have no CSR, so there is no runtime check that the driver matches the hardware. | The companion states that mode 0 relies on the compiled profile header; mode 2 gains the capability registers. |
| F-110 | Minor | `scripts/check_tensor_spec.py` | The checker failed before this update at the figure check because the HDS figures 5-2 and 5-3 had no embedded source block. | The two JSON sources are embedded after their image links, as for figure 5-1. All twenty-one embedded figures now match their files. |
| F-111 | Observation | HDS size | The HDS is about 4,400 long lines and keeps growing. | New material is in a companion with cross-references; the HDS receives only rows, requirements, decisions and tests. |

## 2. What changed

| Artifact | Change |
|---|---|
| [Scalable configuration companion](../TENSOR_COPROCESSOR_SCALABLE_CONFIG.md) | New. Principles, tiers, profile JSON, structure and figure, performance and low-power options, power states, capability registers, compiler support, verification, decisions. |
| HDS | Purpose and companion note; FEAT-010..012; REQ-CFG-001..003, REQ-PERF-004, REQ-PWR-001..005, REQ-SW-001..004; tier table in section 4; blocks `m_pwr_ctrl` and `m_wdec`; IF-007; section 7.1 gating rule; section 7.4 conditional power intent; six parameters; PPA-011/012 and the decode sizing paragraph; TEST-051..058 and traceability rows; section 16 and 17.2 wording; RV-023/024; DEC-077..084; glossary; figure sources of 5-2 and 5-3. |
| Profiles | [profiles/](../profiles/tcop_tier_s.json): four tier profiles. |
| CSR 1.2 | Merged on 2026-11-30 (DEC-081) into `tcop_regs.json` and the `ASYNC_CSR` worksheet; `tcop_version` 1.2. |
| Descriptor variants | Merged on 2026-11-30 (DEC-080) into `descriptor_layout.json`, the instruction-set companion and the HDS; `TC_ERR_WEIGHT_STREAM` (0x31) added. |
| Accumulator chain | Added on 2026-11-30 (DEC-085, REQ-PERF-005, REQ-SW-005, TEST-059): `acc_out` and `acc_in` flags and `PARA_ACC_CHAIN_EN`, so a K above the cap runs as a chain; `tcop_cap_feat` bit 18, `plan_gemm_commands` in the compiler helpers. |
| Timing above 1 GHz | Study ([TENSOR_1GHZ_TIMING_STUDY.md](../../../project_support/reports/tensor_1ghz_2026-11-30/TENSOR_1GHZ_TIMING_STUDY.md)) and, after the user's instruction that the implementation be selectable, merged as parameters: depths, carry-save accumulator, FP loop ranks and contexts, separate tensor clock (DEC-086 to DEC-090, REQ-TIME-001..004, TEST-060..062, `tcop_cap_pipe` at 0x44, eight tier profiles). |
| Parametric scaling and sizing | Merged on 2026-11-30 (DEC-091, REQ-CFG-004/005, PPA-013, TEST-063): any multiple-of-4 array size, array count and grid, tile depth and row cap; `tcop_sizing.py` computes TOPS, SRAM minimum (HDS 10.5 worksheet) and pipeline; the generator rejects a build below the SRAM minimum; companion section 11 tables are generated. OP-002, OP-003, OP-004 and OP-009 have no worksheet and are not counted. |
| Scripts | Generator extended (extended profile validation, profile identifier, large SystemVerilog literals); checker gains tier, chunk-plan and weight-stream checks. |
| Compiler-side code | `project_support/tensor_coprocessor/tcop_profile.py` and `tcop_wdec_reference.py`. |
| Figure | `figures/tensor_copro_scalable_config.{svg,drawio}` generated by `generate_scalable_config_diagram.py`. |

## 3. Not changed, and why

- Variant-0 descriptors, the status codes of release 1, the instruction encoding and the registers at offsets 0x0 to 0x24. DEC-080 and DEC-081 were accepted by the user on 2026-11-30 and are merged; the descriptor `schema_minor` stays 0.
- Numeric contracts of the nine operations.
- The CVA6 host work (commit frontier). That blocker of the 2026-11-20 review is unchanged.

## 4. Limits of this review

- No RTL exists, so every statement about gating, power domains and the weight decoder is a specification claim without simulation, synthesis or power evidence.
- Tier SRAM sizes, option sets and the idle wake times are candidates.
- Gains from weight compression depend on weight statistics that were not measured here; the 2 to 2.7 times traffic reduction is arithmetic from assumed bits per weight.
- The research corpus is incomplete (five usable datasheets), so the Arm and NVIDIA comparisons describe those products only.
- The Q-Channel revision is not pinned and its document is not in the repository.
