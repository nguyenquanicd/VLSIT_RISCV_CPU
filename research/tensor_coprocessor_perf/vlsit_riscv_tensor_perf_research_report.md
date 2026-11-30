# Feature research for a very high-performance RISC-V tensor coprocessor

**Status: INCOMPLETE.** The evidence gate (`check`) reports datasheets 6 of 10 and papers 11 of 10. After manual qualification only five datasheets are usable and only three of those describe a microarchitecture in enough depth to assess features. Percentages for the product corpus are therefore not given; raw counts are.
Report date and search date: 2026-11-30. Language: English. Source mode: A (user documents first); the user supplied none, so a supplementary search was approved and run. Companion files: [research_log.md](research_log.md), `vlsit_source_manifest.csv`, `vlsit_sources/`, figure [figures/tensor_coprocessor_improvement_map.drawio](figures/tensor_coprocessor_improvement_map.drawio).

## 1. Scope (R-001)

| Item | Statement |
|---|---|
| Target block | The tensor coprocessor of this repository: a CV-X-IF (Core-V eXtension Interface) accelerator for the CVA6 RISC-V core, with a systolic multiply-accumulate (MAC) array, non-coherent AXI4 (Advanced eXtensible Interface 4) DMA (Direct Memory Access) to banked SRAM (Static Random-Access Memory) and an optional APB4 (Advanced Peripheral Bus 4) register block. Source: `doc/tensor_coprocessor/VLSIT_TENSOR_COPROCESSOR_HDS.md` (HDS), version 0.1 draft. |
| Question | Which features of Arm and other architectures could raise the sustained, not only the peak, performance of that block, and what would each cost? |
| Priority areas (user) | Matrix/tensor instruction set and host coupling; compute microarchitecture; memory and data movement; edge neural-processing-unit (NPU) product comparison. |
| Not covered | Patent search (not run, see section 8), process-technology choice, a target model. These inputs are still open. |

Why the question matters: the HDS reaches 65.536 TOPS (tera-operations per second) only as an ideal dense peak. Its own roofline puts a 128-by-128 tile at about 8.2 TOPS with one 256-bit AXI port, and batch-one decode at about 0.13 TOPS (HDS section 13). The gap between peak and sustained throughput is the design problem.

## 2. Protocol and evidence base (R-002 to R-007)

The protocol, queries, access basis, rejected downloads and gaps are in [research_log.md](research_log.md). Corpus selection is by availability of a directly downloadable, open document, so it is biased toward vendors that publish documents openly and toward edge-class products.

### 2.1 Product documents (datasheets and architecture manuals)

| ID | Family key | Document | Manual qualification |
|---|---|---|---|
| D6 | `arm_ethos_u85` | Arm Ethos-U85 NPU Technical Overview, 102684_0000_03_en, Issue 03, 2025-01-31 | Counts. Architecture-level (DMA, weight decoder, MAC, output unit). High authority, vendor claims only. |
| D9 | `nvidia_nvdla` | NVDLA Hardware Architectural Specification (HTML) | Counts. Architecture-level and parameterised. |
| D5 | `nvidia_jetson_agx_orin` | NVIDIA Jetson AGX Orin technical brief (document revision not confirmed) | Counts, partial. Describes tensor-core sparsity and the second-generation NVDLA at brief level. |
| D3 | `synopsys_arc_npx6` | ARC NPX6 NPU datasheet (SNPS1613955750), 41 KB | Counts as a family but is a block diagram only. Not enough to assess features. |
| D4 | `nvidia_h100` | NVIDIA H100 PCIe datasheet PB-11133-001 v02, 2022-11 | Counts as a family but is a board datasheet: no tensor-core feature content. Not enough to assess features. |
| D11 | `intel_xeon_amx` | Intel Architecture Instruction Set Extensions Programming Reference 319433-063 | **Context only.** An instruction-set reference, not a product datasheet. Cited for AMX (Advanced Matrix Extensions) behaviour but excluded from the corpus count. |

Counts: script 6 of 10; manual qualification 5 of 10 (D3, D4, D5, D6, D9); feature-assessable 3 (D5, D6, D9). **Missing (R-004): at least five distinct datasheet families.** Families sought but not retrieved: Google Coral Edge TPU (Tensor Processing Unit), Hailo-8, Graphcore Mk2, AMD Versal AI Engine, Tenstorrent Blackhole, Arm SME (Scalable Matrix Extension) guide, SiFive X280/XM, CEVA NeuPro-M, Andes NX27V, Cadence Neo.

### 2.2 Scholarly papers

All eleven are peer-reviewed at the venue shown. Several were read as arXiv or author copies of the published work; the published text may differ (flagged in the manifest notes). Review status is taken from the venue named in the source, not independently verified against proceedings.

| ID | Work | Venue, year | Relevant to |
|---|---|---|---|
| P1 | TPU in-datacenter performance analysis (Jouppi et al.) | ISCA 2017 | Weight/buffer organisation, roofline, memory-bound inference |
| P2 | Gemmini (Genc et al.) | DAC 2021 | Generator, host coupling over RoCC, scratchpad, address translation |
| P3 | Ara (Cavalcante et al.) | IEEE TVLSI 2020 | RISC-V vector unit, lane utilisation |
| P4 | Spatz (Cavalcante et al.) | ICCAD 2022 | Compact RVV (RISC-V Vector extension) unit, energy per MAC |
| P5 | MX (Perotti et al.) | DATE 2024 | Matrix tiles on the vector register file |
| P6 | Dual-side Sparse Tensor Core (Wang et al.) | ISCA 2021 | Outer-product sparse tensor core, ISA extension |
| P7 | SIGMA (Qin et al.) | HPCA 2020 | Flexible interconnect for irregular and sparse GEMM (general matrix-matrix multiplication) |
| P8 | SpAtten (Wang, Zhang, Han) | HPCA 2021 | Token and head pruning for attention |
| P9 | DFX (Hong et al.) | MICRO 2022 | Low-latency text generation, matrix-vector datapath |
| P12 | A3 (Ham et al.) | HPCA 2020 | Approximate attention accelerator |
| P13 | ELSA (Ham et al.) | ISCA 2021 | Hash-based approximate self-attention |

Count: 11 of 10 required. Reading depth: abstracts, introductions and targeted passages only; full-text section verification of every paper is not done.

## 3. Glossary

| Term | Meaning here |
|---|---|
| TOPS | Tera (10^12) operations per second; one multiply and one add count as two operations. |
| GEMM / GEMV | General matrix-matrix / matrix-vector multiplication. |
| 2:4 structured sparsity | Two of every four weights are zero by construction, so a MAC unit can skip them. |
| Roofline | Performance bound as the lesser of compute peak and memory bandwidth times arithmetic intensity (operations per byte). |
| Prefill / decode | The prompt-processing phase (matrix-matrix, compute-bound) and the token-by-token phase (matrix-vector, memory-bound) of language-model inference. |
| RoCC | Rocket Custom Coprocessor interface of Rocket Chip. |
| CV-X-IF | Core-V eXtension Interface, the CVA6 coprocessor interface used by the HDS. |
| NVDLA | NVIDIA Deep Learning Accelerator. |
| Epilogue | Post-MAC stage: scaling, bias, activation, residual add. |

## 4. Feature taxonomy and evidence matrix (R-008 to R-011)

Rules used: explicit presence needs a statement in the document; silence is "not reported", never "absent"; a vague label is "ambiguous" and is not counted. The product denominator N is the number of documents with architecture-level content (D5, D6, D9), so N = 3 and every product rate is "not enough evidence for a percentage". Paper rates use all 11 papers, judged from abstract and introduction-level reading.

### 4.1 Product-corpus occurrence (raw counts)

| Feature | Present (n) | Evidence | Not reported or ambiguous |
|---|---|---|---|
| F1 2:4 structured sparsity in the MAC datapath | 2 of 3 | D6 §2.5 (p. 23): two of four weights zero, DPUs process twice the input depth per clock. D5 section "3rd Generation Tensor Cores and Sparsity" and section "DLA" (DLA 2.0 adds structured sparsity). | D9: sparse *compression* only (see F2). D3, D4: not reported. |
| F2 Compression to cut memory traffic | 3 of 3 | D6 §2.3.4 and §2.4 (lossless weight compression; high-sparsity weights can fall below 3 bits per weight). D9 "Direct Convolution Mode" (60 % sparse data roughly halves bandwidth). D5 tensor-core sparsity text (reduced memory storage). | D3: a "Data compression" label in the diagram only (ambiguous). |
| F3 Sub-8-bit data support | 2 of 3 | D6 §2.4 (fast weight decoder with 4-bit and 2-bit table modes). D9 "Data type supporting" parameter lists Binary and INT4. | D5: not reported. |
| F4 Software-managed local buffer with its own DMA | 3 of 3 | D6 §2.3.4 and §1 (DMA reads weights, feature maps, writes outputs, on-chip SRAM and DRAM ports). D9 convolution buffer and SRAM interface (SRAMIF); D5 section "DLA" (increased local buffering). | D3: labelled blocks only. D4: not reported. |
| F5 Output unit with scale, LUT (look-up table) activation and operator chaining | 2 of 3 | D6 §2.6 to §2.6.3 (pp. 24 to 26): per-channel scale and shift, 8-bit LUTs, 16-bit piecewise-linear LUT, chaining buffer that reduces AXI traffic. D9 "Single Data Point Operations" (linear functions plus LUT for non-linear). | D5: layer types listed, no unit described (ambiguous). |
| F6 Command-stream or register-and-interrupt autonomy | 3 of 3 | D6 §1 (compiled command stream, NPU runs autonomously, raises IRQ (interrupt request)). D9 integration section (CSB register bus, IRQ pin, own DMA). D5 section "DLA" (hardware scheduler in DLA 2.0). | None among assessable documents. |
| F7 Scalable MAC count per IP | 3 of 3 | D6 Table 2-2 (128 to 2,048 MACs per cycle configurations). D9 parameters Atomic-C and Atomic-K. D5 (two DLA engines). | D3: "1K MAC to 96K MAC" in the diagram only. |

Cross-check: the HDS already contains F1 (OP-008, 2:4 sparse), F5 (OP-002 epilogue with LUT), F6 (descriptor plus result channel) and F7 (`PARA_ARRAY_COUNT`, `PARA_MAC_ROW/COL`). It does not contain F2 or F3 (HDS section 13 states compression is excluded from its traffic model).

### 4.2 Paper-corpus occurrence (raw counts, abstract level)

| Feature | Papers (n of 11) | Which |
|---|---|---|
| G1 Sparsity or approximation exploited in compute | 5 | P6, P7, P8, P12, P13 |
| G2 Attention or transformer-specific hardware | 4 | P8, P9, P12, P13 |
| G3 Matrix operations integrated with a host instruction set or register file | 3 | P2 (RoCC), P5 (vector register file), P6 (ISA extension) |
| G4 Software-managed on-chip buffer | 2 verified | P1 (24 MiB unified buffer, weight FIFO), P2 (banked scratchpad) |
| G5 Explicit utilisation analysis | 5 | P1, P3, P5, P7, P9 |
| G6 Memory-bandwidth-bound analysis | 3 | P1 (roofline), P8 (DRAM access), P9 (generation stage) |

These are rates in the researched corpus, not market share, and they are not blended with the product counts.

### 4.3 Quantitative facts used below

| Fact | Source and locator | Type |
|---|---|---|
| TPU: 65,536 8-bit MACs, 92 TOPS peak, 24 MiB unified buffer; roofline knee near 1,350 operations per byte; faster memory would triple achieved TOPS | P1 abstract, architecture section, roofline section | Documented fact (measured by the authors) |
| Ara: 97 % FPU (floating-point unit) utilisation on a 256-by-256 double-precision matrix multiply with 16 lanes | P3 abstract | Documented fact |
| MX: under 3 % area, FPU utilisation 50.4 % to 78.7 %, +56 % performance and +25 % energy efficiency on the cluster | P5 abstract and evaluation | Documented fact |
| Spatz: 7.9 pJ per 32-bit integer MAC, 40 % below an equivalent cluster | P4 abstract | Documented fact |
| Dual-side Sparse Tensor Core: up to 7.49 times (convolution) and 8.45 times (sparse GEMM) at 1.5 % area | P6 abstract | Documented fact; simulator-based |
| SpAtten: token and head pruning reduce DRAM access 3.8 times and 1.1 times; the latest arXiv text states 10.0 times on average with progressive quantisation | P8 text (arXiv version) | **Conflict:** versions differ; published HPCA text not checked |
| ELSA: geomean 58.1 times speedup on approximate self-attention (baseline as defined in the paper) | P13 abstract | Documented fact, self-reported by the authors |
| Intel AMX: eight tile registers, 16 rows by 64 bytes (1 KB) each; tile loads are restartable with a `start_row` field; tile instructions are synchronous and coherent with host memory | D11 chapter 3, pp. 3-1 to 3-2 | Documented fact (context source) |

## 5. Function, application and neighbours (R-012)

| Feature | Function and need | Neighbouring blocks and relationship | Evidence for the relationship |
|---|---|---|---|
| Weight decoder and compression (F2, F3) | Fetch fewer bytes per weight so a memory-bound layer runs faster. | Sits between the DMA read channel and the MAC input registers; double-buffered. | D6 §2.4 (weight decoder reads the DMA stream, writes a double-buffered register). Fact. |
| Matrix-vector (decode) datapath (G2, G5) | Keep utilisation high when one row is multiplied by a large weight matrix. | Reads weight tiles from SRAM; bypasses the output-stationary array. | P9 describes a datapath for the generation stage and states GPU under-utilisation there. HDS RV-016 states 3.125 % row occupancy. The inference that a separate vector datapath fixes this is mine and is weakened by the sizing check in section 9.1. |
| Tile registers on a vector register file (G3) | Reuse accumulator tiles without a new register file. | Uses the host core's vector unit. | P5 (hybrid vector/matrix engine, under 3 % area). Fact; applies to a vector unit, not to a CV-X-IF coprocessor. |
| Output unit with operator chaining (F5) | Avoid a trip through external memory between consecutive pointwise operations. | Between accumulator buffer and DMA write channel. | D6 §2.6.3. Fact. |
| Flexible reduction network (G1, P7) | Keep processing elements busy for irregular or sparse shapes. | Replaces the fixed systolic drain path. | P7 abstract. Fact; training-oriented evaluation. |
| Token and head pruning (G2, P8) | Cut attention DRAM traffic with long contexts. | A top-k engine ahead of the K/V fetch. | P8 abstract. Fact; needs model-level accuracy validation. |

## 6. External interfaces (R-013)

| Interface | Documented | Unknown |
|---|---|---|
| Arm Ethos-U85 (D6) | Two AXI manager kinds, `AXI_EXT` for off-chip and `AXI_SRAM` for on-chip memory, 128-bit ports and 40-bit addresses (Table 2-2), APB programming, IRQ output, configuration pins for SRAM striping. | Pad cells, voltage, package, board. Not stated in an IP document. |
| NVDLA (D9) | CSB (configuration space bus), IRQ pin, DBBIF (data backbone interface) with own DMA, optional SRAMIF. | Bus widths for a specific build; electrical properties. |
| Jetson AGX Orin (D5) | 256-bit LPDDR5 (low-power double data rate 5), 204 GB/s (overview). | Pad and package details beyond the module. |
| H100 PCIe (D4) | PCIe Gen5 card, HBM2e (high-bandwidth memory) above 2,000 GB/s, NVLink bridges. | Not an IP-level interface. |
| NPX6 (D3) | Not documented in the retained file. | All. |

Nothing here supports a claim about pad or PHY (physical-layer interface) cells for this project. Logical interface names do not establish electrical compatibility.

## 7. Integration trade-offs (R-014)

| Category | Assessment | Evidence or open question |
|---|---|---|
| Performance and bandwidth | The dominant constraint. Peak MAC rate is not the limit for decode or for one 256-bit AXI port. | HDS section 13; P1 roofline; P9. |
| Power and area | Sparse and compression logic is small in the cited designs. Absolute numbers are process-specific. | P6 (1.5 % area), P5 (under 3 %). Open for this project: no process chosen. |
| Clock and reset | The tensor block shares the host clock in the HDS; new decoder pipelines add stages but no new clock. | HDS section 7.1. Open: timing at the target clock. |
| Memory | Weight compression needs a compiler-side pre-processing step and a bounded decode buffer. | D6 §2.3.4 (offline compiler compresses weights). |
| Security | Compressed streams add a parser that must bound its reads. | Inference. The HDS requires bounded descriptor reads. |
| Safety | Not covered by the sources. | Open. |
| Test | A decoder needs bit-exact reference vectors against the compiler. | Inference. |
| Software | Compression and pruning require a toolchain; the HDS provides a generator for descriptor constants only. | D6 §1 (open-source compiler); HDS README. |
| Backward compatibility | A new operation ID and descriptor schema are needed; existing schemas stay fixed. | HDS section 10.2.1. |
| Package and process | Not applicable at RTL level; open for pads and macros. | Open. |

## 8. Licensing, standards and patents (R-016, R-017, R-023)

I am not a lawyer and this section is not legal advice.

| Item | Finding |
|---|---|
| Document notices | D6 is Arm "Non-Confidential" with a Proprietary Notice that conditions use on acceptance (document front matter). Other notices read as "Not stated; review source notice" in the manifest and must be reviewed before any reuse. All files are retained locally for research only and are not to be redistributed. |
| Access basis | All files were directly downloadable without credentials on 2026-11-30. No bypass was attempted; failed downloads are listed in the log. |
| Implementation licences | Not assessed. No implementation or RTL licence text (including NVDLA's) was retrieved or read. |
| Standards | CV-X-IF and RISC-V are referenced by the HDS. The HDS itself notes that the cited CV-X-IF revision is a development release. No new standards lookup was run here. |
| Patents | **No patent database was searched.** There is no statement about whether any feature in this report is patented, royalty-free or clear to implement. Sparse tensor cores, compressed weight formats and attention-pruning engines are active areas, so a search by qualified counsel is required before adoption. Jurisdictions and databases unchecked: all. |

## 9. Improvement proposals (R-015)

Every proposal is a hypothesis. Novelty is not claimed; prior-art review is pending. Confidence: H high, M medium, L low, based on the number of independent sources, directness and consistency.

| ID | Proposal | Unmet need and evidence | Benefit | Cost and impact | Risks | Alternative | Validation experiment | Confidence |
|---|---|---|---|---|---|---|---|---|
| IP-1 | Weight decoder in the DMA path (lossless compression and 4-bit or 2-bit table weights) | HDS section 13: batch-one decode is about 2 operations per byte and about 0.13 TOPS at 64 GB/s; its traffic model excludes compression. D6 §2.3.4 and §2.4 and D9 show compression used for this exact limit. P1 shows memory bandwidth, not MACs, limits inference. | Fewer bytes per weight on the memory-bound path. | New descriptor schema and operation flag, compiler support, one decoder stage plus a double-buffered register, extra verification. | Compression ratio depends on weight statistics (D6 says pruned or clustered weights compress better). Accuracy loss for sub-8-bit tables. | Higher-bandwidth memory (P1 shows memory speed triples TOPS). | Take a real INT8 weight matrix, compress offline, run a cycle model of the AXI read path with and without the decoder, report bytes per token and decode latency. | M |
| IP-2 | Dedicated matrix-vector datapath for decode | HDS RV-016: a 1-by-K by K-by-V projection occupies one array row (3.125 %). P9 reports GPU under-utilisation in the generation stage and designs for it; P7 reports systolic under-utilisation on irregular shapes. **Revised after the sizing check in section 9.1:** at the HDS candidate clock and port width one active row already consumes as many weight bytes per second as one AXI port delivers, so low row occupancy is not the limiter. | Utilisation for decode without enlarging the array, only if memory bandwidth rises well above one 256-bit port. | A vector-lane datapath, split-K merge, new numeric-order rules, area. | Duplicate datapath area for no gain while the port is the limit; numeric order must match the array. | Direct mapping on the existing array (enough for up to about three active rows, section 9.1). | Cycle-model OP-004 fused on three options (direct, split-K, vector lanes) at hidden size 4,096 with the memory bandwidth swept upward; find the bandwidth at which direct mapping stops being sufficient. | L |
| IP-3 | Output-unit operator chaining | D6 §2.6.3 states chaining lowers AXI traffic, power and SRAM area. | Fewer DMA round trips for pointwise chains. | Control logic in the epilogue; HDS already fuses some epilogues. | Smaller gain where the HDS already fuses. | None needed if fusion already covers the chains. | List the HDS epilogue chains in a transformer block and count the AXI trips that remain. | L |
| IP-4 | Alternative for edge scale: RVV matrix tiles (MX style) on a vector unit | P5: under 3 % area, +56 % performance, +25 % energy efficiency; P3 and P4 give RISC-V vector baselines. | A far smaller solution for the CVA6 32-bit cluster than a 16-array coprocessor. | Host-side RTL change; loses decoupled execution. | Not comparable at 64 TOPS; evidence is from small clusters. | Keep the coprocessor, size it down. | Compare CFG-BASE (8-by-8 INT8) against an MX-style vector unit on one INT8 GEMM and one decode GEMV for cycles, area and energy. | M |
| IP-5 | Optional attention-pruning engine | P8, P12 and P13 report large attention DRAM or speed gains. HDS OP-005 is exact attention at 2,048 context. | Less K/V traffic at long context. | A top-k engine, accuracy validation per model, new operation. | Accuracy loss, not exact; the HDS requires exact numeric contracts. P8 versions disagree on the traffic gain. | Linear attention (HDS OP-009). | Run pruning on the target model offline first and measure accuracy before any RTL. | L |

### 9.1 Decode sizing check for IP-1 and IP-2 (researcher's arithmetic, inference)

Inputs, all from the HDS unless noted: batch-one decode matrix M=1, N=K=4,096, INT8 weights read once per command (HDS section 13); one 256-bit AXI port, 32 bytes per cycle, 64 GB/s per direction at the 2 GHz candidate (HDS section 6.1.1); a 32-by-32 array has 32 PE rows (HDS section 13). Compression ratios are assumptions, not measurements: 4 bits per weight is the table mode of D6 §2.4, and 3 bits per weight is the figure D6 §2.3.4 gives for weight streams with more than 75 % zeros.

| Weight stream | Bytes per 4,096 by 4,096 matrix | Time at 64 GB/s (ideal) |
|---|---|---|
| 8 bits | 16,777,216 | 262.1 microseconds |
| 4 bits | 8,388,608 | 131.1 microseconds |
| 3 bits | 6,291,456 | 98.3 microseconds |

Compute side: one active PE row does 32 MACs per cycle, which is 524,288 cycles or 262.1 microseconds at 2 GHz, equal to the 8-bit memory time. Sixteen arrays each using one row take 16.4 microseconds. Conclusions:

1. **IP-1 is the lever, IP-2 is not, at this port width.** A single active row already matches one AXI port, so the 3.125 % occupancy figure of RV-016 is not what limits decode; bytes per weight and port bandwidth are. This lowers the confidence of IP-2 from medium to low.
2. **Compression shifts the demand onto the array.** At 4 bits a 256-bit read carries 64 weights per cycle and at 3 bits about 85, so two to three active rows are needed to keep up. That is still under 10 % of 32 rows, so direct mapping suffices; no new datapath is required for this range.
3. **The gain is conditional.** D6 states that pruned or clustered weights compress better, so the 3-bit case needs a pruned model and the 4-bit table case needs quantisation that the model tolerates. For an unpruned INT8 model the lossless ratio is unknown here and could be close to 1.
4. **Caveats.** The numbers assume the ideal port rate, no refresh or contention, no descriptor and scale-coefficient traffic, and no weight reuse across commands. They check a ratio; they are not a latency prediction.

Rejected idea: add Winograd convolution (D9). The HDS target is transformers, and the sources show Winograd as a convolution feature.

## 10. Evidence limits and confidence (R-009, R-025)

- **Sample size.** Five datasheets qualify and three are feature-assessable. Product rates are raw counts only; no percentage is given because the denominator is three.
- **Selection bias.** Sources are those directly downloadable. Vendors that gate documents (SiFive, CEVA, Andes, Cadence, Hailo) are absent, so RISC-V commercial matrix products are not represented in the product corpus.
- **Depth.** Papers were read at abstract and targeted-passage level. Counts in section 4.2 may change with full reading.
- **Version risk.** P1, P2, P3, P4, P5, P8 and P9 were read as arXiv text; published versions may differ. P8 conflicts on the DRAM-access figure.
- **Vendor claims.** D5, D6 and D9 are vendor documents and are not independent validation of performance.
- **Transferability.** The cited designs target convolutional networks or small clusters. Transformer-decode results (P9, P8) are on FPGA or simulation platforms.
- **Not done.** Patent search, licence-text review, full-text verification, any measurement on the HDS design.
- **Overall confidence.** High for the descriptive feature facts, medium for the decode-bandwidth analysis and IP-1, low for IP-2 and the pruning proposal.
- **Status kept.** At the user's request work continued on the current data set, but the INCOMPLETE label stays (rule R-004): the counts above did not change.

## 11. Verification against the rules

| Check | Result |
|---|---|
| Script gate | `check` on 2026-11-30: `INCOMPLETE`, datasheets 6/10, papers 11/10, no duplicate hashes. Checks only metadata, hashes and file presence. |
| Source mode (R-026) | A recorded; no search or download preceded user approval. |
| Manual counts | Datasheets 5 of 10 after removing D11; three feature-assessable; papers 11 of 10. |
| Not verified | Patent coverage, licence terms, published-versus-arXiv differences, proceedings-level review status. |
