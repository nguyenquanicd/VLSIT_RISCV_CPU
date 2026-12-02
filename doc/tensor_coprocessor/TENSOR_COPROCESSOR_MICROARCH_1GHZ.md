# Tensor coprocessor microarchitecture at 1 GHz: modules, pipelines, latency and clock gating

Companion to the [Tensor HDS](VLSIT_TENSOR_COPROCESSOR_HDS.md), the [scalable configuration companion](TENSOR_COPROCESSOR_SCALABLE_CONFIG.md) (sections 10 and 11) and the [1 GHz timing study](../../project_support/reports/tensor_1ghz_2026-11-30/TENSOR_1GHZ_TIMING_STUDY.md). Date: 2026-12-02. Status: draft, normative where it says *shall*, together with REQ-PERF-006, REQ-PWR-006, REQ-PWR-007 and decisions DEC-092 and DEC-093. Review that led to it: [2026-12-02 review](review/VLSIT_TENSOR_COPROCESSOR_Review_2026-12-02_1ghz_latency_power.md).

**Tóm tắt (Vietnamese).** Mục tiêu 1 GHz (SS, margin 0,3) giữ nguyên. Tài liệu này mô tả từng module bằng sơ đồ khối, bảng tầng pipeline, độ trễ và miền clock gating, kèm sáu waveform thể hiện thông lượng, độ trễ và clock gating. Độ trễ một lệnh nhỏ do hai lượt truy cập bộ nhớ quyết định, không phải do pipeline: ở 1 GHz lệnh GEMM 16 x 16 x 256 mất khoảng 690 ns, còn 434 ns khi prefetch descriptor và tile đầu, so với 1.562 ns ở bản 286 MHz. Clock gating có bốn mức: SoC (L0), khối (L1), từng tầng pipeline theo valid (L2, mới) và nhóm hàng/cột PE theo mask của scheduler (L3, mới). Khi decode (M = 1) chỉ 25 % flip-flop PE của tier M nhận clock.

All numbers come from `tcop_sizing.py` and the timing model; they are first-order estimates without RTL. Every figure and waveform is generated: diagrams by `project_support/tensor_coprocessor/figures/generate_microarch_diagrams.py`, waveforms by `generate_perf_waveforms.py` (WaveJSON next to each SVG), tables by `scripts/generate_sizing_tables.py`.

## 1. Target and reference builds

| Item | Value |
|---|---|
| Clock target | 1 GHz, SS 0.99 V 125 C cworst, DC margin 0.3 (DEC-086): period 0.769 ns, 17 cells of 40.4 ps per stage |
| Reference profile | `tcop_tier_m_1ghz.json` (16 x 16 x 1); `tcop_tier_l_1ghz.json` and `tcop_tier_x_1ghz.json` for large builds |
| Pipeline vector of tier M | input 0, mul 2, drain 1, epilogue 7, post 1, mem 2 (placeholder), xbar 0, ctrl 3; INT8 adder accumulator; FP loop L = 4, contexts C = 4 |
| Clock domains | host CLK-CORE (CV-X-IF), CLK-TENSOR (datapath, DMA, SRAM), CLK-APB, always-on PD-AON |
| Gating | `clk_gate = 1`, `stage_clk_gate = 1`, `cg_group = 4` |

## 2. Architecture overview

![Figure U-1](figures/ua1g_top.svg)

Figure U-1 ([draw.io](figures/ua1g_top.drawio)) shows every module, its clock domain and its gating level. The command crosses from the host clock to CLK-TENSOR only after commit, so a killed command never reaches the tensor domain (REQ-TIME-002).

| Module | Function | Ranks at 1 GHz (tier M) | Clock domain | Gating | Latency it adds |
|---|---|---|---|---|---|
| m_cvxif_adapter | decode, scoreboard, commit and kill, credits, result mux | none on the CV-X-IF handshake (synchronous contract) | CLK-CORE | host ICG of the SoC | none in tensor cycles |
| Command FIFO, result return | asynchronous crossing after commit; bundled status return | 2-flop synchronisers, pointer register | both | L2 (write enable) | 2 host + 3 tensor cycles each way |
| Command control | descriptor prefetch, header-first validation, range arithmetic | ctrl 3 | CLK-TENSOR | L1, L2 | 7 cycles |
| m_mem_path | AXI skid registers, DMA, response tracker, SRAM banks, read ranks | AXI boundary 1, post 1, mem 2 | CLK-TENSOR | L1 per bank, L2 per rank, bank sleep | AXI round trip plus 4 cycles |
| Distribution network | operand and result transport between SRAM and arrays | xbar 0 (tier X 1) | CLK-TENSOR | L2 | 0 or 1 cycle |
| m_systolic_array | PEs, skew buffers, INT8 and FP paths | input 0, mul 2, accumulate 1 | CLK-TENSOR | L1 per array, L2 per rank, L3 per row/column group | 1 + (R + C - 2) + 2 cycles |
| m_accum drain | final adder (carry-save builds), column mux | drain 1 | CLK-TENSOR | L2 | 1 cycle |
| Epilogue lanes | bias, requant, LUT8, FP conversion; E shared lanes | epilogue 7 | CLK-TENSOR | L1, L2 | 7 cycles |
| m_reduce, nonlinear | softmax, LayerNorm, exp, reciprocal, rsqrt FMA lanes | FMA 7 per stage of the function | CLK-TENSOR | L1, L2 | function dependent, section 4.5 |
| m_pwr_ctrl | idle hysteresis, wake, IF-007, L1 enables | 0 | PD-AON | never gated while work is pending | none |
| m_csr | APB registers | 0 | CLK-APB | none | none |

## 3. Command path and latency

![Figure U-5](figures/ua1g_cmd.svg)

Figure U-5 ([draw.io](figures/ua1g_cmd.drawio)) lists the phases of one small command with their model values. A small command is dominated by two memory round trips (descriptor and first operands) and one write response; the deeper pipeline adds about 40 ns at 1 GHz.

![WP-4](figures/wp04_command_latency.svg)

WP-4 ([WaveJSON](figures/wp04_command_latency.json)) places the same phases on a time axis for three builds.

### 3.1 Latency budget (generated)

<!-- LATENCY-TABLES:BEGIN -->

**Table U-1. Issue-to-result latency of one OP-001 command, INT8, AXI latency 100 ns, host 600 MHz (ns).**

| Profile | MHz | 16 x 16 x 256 | same, prefetched (LL-1, LL-3) | 256 x 256 x 1,024 | GEMV 1 x 4,096 x 4,096 (us) | Compute share of 16 x 16 x 256 |
|---|---:|---:|---:|---:|---:|---:|
| M | 286 | 1,562 | 1,173 | 917,255 | 3,667.0 | 64% |
| M-1G | 1000 | 690 | 434 | 262,578 | 1,049.0 | 43% |
| L | 286 | 1,562 | 1,264 | 58,373 | 1,834.0 | 72% |
| L-1G | 1000 | 689 | 459 | 16,937 | 524.8 | 48% |
| X-1G | 1000 | 690 | 460 | 9,054 | 524.8 | 48% |

**Table U-2. Share of PE flip-flops that receive clock edges during a tile (stage gating, cg_group from the profile).**

| Profile | Stage gating | Dense tile | Half the rows valid | Decode, M = 1 | Edge tile, 1 row and 1 column valid |
|---|---|---:|---:|---:|---:|
| M | off | 100.0% | 100.0% | 100.0% | 100.0% |
| M-1G | on | 100.0% | 50.0% | 25.0% | 6.2% |
| L | off | 100.0% | 100.0% | 100.0% | 100.0% |
| L-1G | on | 100.0% | 50.0% | 12.5% | 1.6% |
| X-1G | on | 100.0% | 50.0% | 12.5% | 1.6% |

<!-- LATENCY-TABLES:END -->

### 3.2 Low-latency options

| ID | Option | Effect | Rule |
|---|---|---|---|
| LL-1 | Descriptor prefetch | Fetch the descriptor of a committed queued command while an older command computes; removes one AXI round trip | Only after commit (REQ-IF-001); the descriptor staging banks are separate from the compute working set (HDS 10.5). Needs `cmd_queue_depth` of at least 2 |
| LL-2 | Header-first validation | Check the 64-byte header and the config as their beats arrive, overlapping the rest of the descriptor fetch | Status priority of DEC-012 unchanged; no operand request before the whole schema is validated |
| LL-3 | First-tile prefetch | Fetch the first A and B tiles of the next command into the free ping-pong half during the drain of the current one | Only for a committed, validated command; ownership rules of HDS 10.5 |
| LL-4 | Synchronous tensor clock | `clk_tensor_async = 0` when the host reaches the tensor clock; removes both crossings (about 13 ns) | Generator rule: allowed only up to the host limit |
| LL-5 | Scalar result path | OP-003 and OP-004 return their scalar from the epilogue to the result FIFO without an output write | Existing scalar-result class of the HDS |
| LL-6 | No rank beyond the minimum | Depths of a timing profile equal the model minimum; each extra rank costs 1 ns | `check_tensor_spec.py` checks the minimum; reviewers check that no profile exceeds it without a reason |

## 4. Modules

### 4.1 Memory path

![Figure U-4](figures/ua1g_mem.svg)

Figure U-4 ([draw.io](figures/ua1g_mem.drawio)). Every AXI channel is registered at the IP boundary, because the SoC budget gives the IP only part of each cycle on its ports. The SRAM read latency is the macro access plus `pipe_depth_mem` ranks; reads reserve response space before launch, so any latency is legal. The descriptor staging banks receive prefetched descriptors (LL-1).

| Stage | Function | Ranks | Gating |
|---|---|---|---|
| Address generation | 64-bit add, 4 KiB split, span checks | post 1 | L2 |
| AXI boundary | AR, AW, W, R, B skid registers | 1 per channel | L2 (load enable) |
| Response tracker | ID and reservation credits | 0 | L2 |
| Weight decoder | bitmap or table groups to INT8 | 1 to 2 (decoder internal) | L1 when idle |
| Bank arbiter | grant and registered address | 1 | L2 |
| SRAM macro | access | macro cycles | L1 per bank, bank sleep (LP-4) |
| Read ranks | response pipeline | mem 2 | L2 |

### 4.2 Processing element

![Figure U-2](figures/ua1g_pe.svg)

Figure U-2 ([draw.io](figures/ua1g_pe.drawio)). The INT8 path cuts after the carry-save tree, so each rank holds two 16-bit vectors. The accumulator adder closes in one cycle up to 1.38 GHz at margin 0.3; above that `acc_cs = 1` keeps the accumulator in carry-save form. The FP path computes the exact product in its own ranks and closes the ordered FP32 sum in a loop of L ranks with C interleaved contexts.

![WP-1](figures/wp01_int8_pe_pipeline.svg)

WP-1 ([WaveJSON](figures/wp01_int8_pe_pipeline.json)): one MAC per cycle, three cycles from operand to accumulator, and no clock edge on a rank in a bubble or idle cycle.

![WP-2](figures/wp02_fp32_loop_contexts.svg)

WP-2 ([WaveJSON](figures/wp02_fp32_loop_contexts.json)): with C = L = 4 the PE issues one FMA every cycle; with C = 1 it issues one every four cycles. Inside each context the order and the rounding of DEC-068 hold, so the results are equal bit for bit.

### 4.3 Array, drain and epilogue lanes

![Figure U-3](figures/ua1g_array.svg)

Figure U-3 ([draw.io](figures/ua1g_array.drawio)). The first result of a tile appears 1 + (R + C - 2) + ranks cycles after its first operands: 42 cycles on tier M, 76 on tier X. Double-buffered tiles hide it when the tile depth Kt is larger than that latency.

![WP-3](figures/wp03_gemm_tile_pipeline.svg)

WP-3 ([WaveJSON](figures/wp03_gemm_tile_pipeline.json)): the fill of tile n+1 overlaps the compute of tile n, so the array stays busy; drain and epilogue run under the next tile, and the epilogue clock runs only while it has results.

The epilogue is shared: a tile produces R x C results every K cycles, so E = ceil(R x C x A / 256) lanes carry the 7-rank requant pipeline for K of at least 256. A lane is gated when it holds no result.

![WP-6](figures/wp06_decode_gemv.svg)

WP-6 ([WaveJSON](figures/wp06_decode_gemv.json)): batch-one decode is set by weight beats. On tier M one 16-byte beat per cycle feeds the 16 PEs of row 0; the other three row groups receive no clock.

### 4.4 Command control and scheduler

Command control validates in a pipeline of `pipe_depth_ctrl` ranks: header and config checks (4 cycles) and the range arithmetic (M x N x K with overflow, accumulator bound) in 3 ranks. These run once per command, so a multi-cycle FSM with an iterative multiplier is acceptable where area matters; the latency is 7 cycles either way. The tile scheduler computes, for every tile, the valid rows and columns and sends them as registered `row_en` and `col_en` masks one cycle before the tile's first operands (L3 enables).

### 4.5 Reduction and nonlinear lanes

| Function | Structure at 1 GHz | Throughput rule |
|---|---|---|
| exp (GELU, SiLU, softmax) | index stage and four Horner FMAs; one FP32 FMA is 4.1 ns, 7 ranks; lane latency about 29 cycles | one input per lane per cycle; buffers sized for 29 cycles in flight (PPA-008) |
| Ordered FP32 sums (softmax denominator, LayerNorm moments) | FP32 add loop of 2.1 ns, L = 4 | interleave at least 4 independent rows per lane, as the FP contexts of a PE |
| Reciprocal, rsqrt | seed and two Newton steps on the FMA lane | once per row, shared lane |

## 5. Clock gating

![Figure U-6](figures/ua1g_cg.svg)

Figure U-6 ([draw.io](figures/ua1g_cg.drawio)).

| Level | Scope | Enable | Parameter |
|---|---|---|---|
| L0 | whole IP | SoC clock or power stop after IF-007 quiesce | `pwr_handshake`, `pwr_domain` |
| L1 | array, epilogue, reduce, SRAM bank, decoder | m_pwr_ctrl: unit idle for `gate_delay` x 16 cycles, wake one cycle before the first valid data | `clk_gate` |
| L2 | every pipeline rank and FIFO entry | registered valid of the rank before (load enable) | `stage_clk_gate` |
| L3 | PE row and column groups of `cg_group` PEs | scheduler masks `row_en`, `col_en`, registered | `stage_clk_gate`, `cg_group` |

Rules:

- CG-1. Every enable is the output of a flip-flop of the same clock, one cycle ahead of the edge it controls. The ICG enable path is then one or two gates; the cluster DC runs report these paths as the `reg2icg` group and they shall close with the same 0.769 ns period.
- CG-2. An L2 ICG replaces the hold multiplexer of a rank: a stall keeps the rank's clock off instead of recirculating its data.
- CG-3. Valid bits, FIFO pointers, credit counters and the always-on control are not gated by L2 or L3.
- CG-4. `i_dft_test_en` forces every enable to 1 for scan and at-speed test.
- CG-5. Gating never changes results or timing of a transaction (REQ-TIME-001): gated and ungated builds give equal outputs cycle for cycle.
- CG-6. L1 hysteresis and wake are counted in cycles, never in absolute time (LP-7).

![WP-5](figures/wp05_clock_gating.svg)

WP-5 ([WaveJSON](figures/wp05_clock_gating.json)): the L1 enable rises one cycle before the first valid data and falls after the idle delay; with M = 1 only one row group is clocked.

The share of PE flip-flops clocked in a tile is in Table U-2 (section 3.1): every group in a dense tile, 25 % on tier M and 12.5 % on tiers L and X for decode (M = 1). Clock power of the PEs follows that share to first order; the clock tree above the ICGs and the ICGs themselves still toggle.

## 6. Pipeline options per boundary

The depths are build parameters (DEC-088); each adds one cycle and never changes results. The model minimum for the target is checked by `check_tensor_spec.py` (REQ-TIME-004).

| Boundary | 1 GHz minimum | When to add more | When to use fewer |
|---|---|---|---|
| input | 0 | 2 GHz class, or a wide FP unpack | never below the minimum |
| mul | 2 | sparse pair products at higher clocks | a slower target (0 at 0.5 GHz) |
| drain | 1 | carry-save builds above 1.5 GHz | a slower target |
| epilogue | 7 | 1.25 GHz: 10, 1.5 GHz: 12 | a target near 0.5 GHz: 2 to 3 |
| post | 1 | 1.25 GHz and above: 2 | a slower target |
| mem | macro datasheet | slow macros, banks far from the arrays | fast register-file banks |
| xbar | tier X 1 | large dies above 1.25 GHz | small tiers: 0 |
| ctrl | 3 | 1.5 GHz: 6 | an iterative FSM with the same latency |

## 7. Requirements, tests and decisions

| ID | Content |
|---|---|
| REQ-PERF-006 | latency budget per command and the low-latency options LL-1 to LL-6 |
| REQ-PWR-006 | L2 rank gating with registered enables |
| REQ-PWR-007 | L3 row and column group gating from the scheduler masks |
| TEST-064 | latency model, prefetch ordering after commit, no DMA before commit |
| TEST-065 | gated against ungated equivalence, enable timing, activity share |
| DEC-092 | stage gating parameters `stage_clk_gate`, `cg_group` and the `tcop_cap_feat` fields |
| DEC-093 | descriptor and first-tile prefetch as the default for builds with a queue of at least two |

## 8. Limits

- No RTL: ranks, latencies and activity shares are first-order estimates from the timing model and cell data of the cluster DC runs.
- AXI latency (100 ns) and the host clock (600 MHz) are assumptions; Table U-1 changes with the SoC.
- The SRAM macro timing is unknown, so `pipe_depth_mem` is a placeholder.
- Activity shares count PE flip-flops only; the clock tree, ICG power and glitch power need a power analysis.
- The waveforms show specified behaviour at cycle level; they are not simulation output.
