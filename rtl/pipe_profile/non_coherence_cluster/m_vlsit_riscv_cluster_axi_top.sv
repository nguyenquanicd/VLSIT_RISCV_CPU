/*
 * Project      : VLSIT RISC-V CPU Cluster
 * Author       : Quan Nguyen (user)
 * AI Flow      : VLSIT RTL Generator AI Automation Flow
 * AI Flow Page : https://github.com/nguyenquanicd/VLSIT_RTL_Generator_AI_Model
 * Date         : 2026-11-14
 * Change History: 2026-11-16 - Quan Nguyen and Codex - VLSI Technology page:
 *   Document the 24-KiB control aperture and its maximum legal base address.
 * Description  : Structural AXI-profile top with an external memory width adapter.
 * Change History:
 * 2026-11-20 - Modified by Quan Nguyen and Codex - VLSI Technology page:
 *              Clarify that the AXI4-Lite CSR and LLC-service aperture is 24 KiB (R-18).
 * 2026-11-14 - Quan Nguyen and Codex - VLSI Technology page:
 *              Add approved sticky fault interrupt boundary (DEC-036).
 * 2026-11-14 - Quan Nguyen and Codex - VLSI Technology page:
 *              Add the shared compile-time PMA/router region table (DEC-037).
 * 2026-11-14 - Quan Nguyen and Codex - VLSI Technology page:
 *              Add parameterized memory AXI width adapter (DEC-034).
 * 2026-11-20 - Modified by Quan Nguyen and Codex - VLSI Technology page:
 *              Add compile-time low-latency/cluster-timing profile selection;
 *              profile 1 enables AXI cuts outside CVA6 internals.
 * History      : Quan Nguyen and Codex - VLSI Technology page.
 *                DEC-045: Add optional cluster boundary timing profile support.
 *                HDS 0.34: Reject unsupported AXI TOP parameter values.
 * History      : Quan Nguyen and Codex - VLSI Technology page.
 *                HDS 0.35: Size external hart IRQ/debug vectors by PARA_CPU_NUM.
 * 2026-11-28 - Modified by Quan Nguyen and Codex - VLSI Technology page:
 *              Pipeline-profile copy: add PARA_TIMING_PIPE (PIPE_NONE/SAFE/PMP/FULL), pass it to the
 *              cluster core, and cut the AXI4-Lite response channels when it is not PIPE_NONE.
 * 2026-11-29 - Modified by Quan Nguyen and Codex - VLSI Technology page:
 *              Timing options PARA_TIMING_G2 and PARA_TIMING_G3: range check and pass to the cluster core.
 * 2026-11-29 - Modified by Quan Nguyen and Codex - VLSI Technology page:
 *              Timing options PARA_TIMING_G4 and PARA_TIMING_G5: range check and pass to the cluster core.
 * 2026-11-29 - Modified by Quan Nguyen and Codex - VLSI Technology page:
 *              Timing options PARA_TIMING_G6 and PARA_TIMING_G7: range check and pass to the cluster core.
 * 2026-11-30 - Modified by Quan Nguyen and Claude - VLSI Technology page:
 *              Timing option PARA_TIMING_G12: range check and pass to the cluster core.
 * 2026-11-30 - Modified by Quan Nguyen and Claude - VLSI Technology page:
 *              Timing option PARA_TIMING_G10: range check and pass to the cluster core.
 * 2026-11-30 - Modified by Quan Nguyen and Claude - VLSI Technology page:
 *              Timing option PARA_TIMING_G11D (with the page-cache sizes): range check and pass to the cluster core.
 * 2026-12-01 - Modified by Quan Nguyen and Claude - VLSI Technology page:
 *              Timing option PARA_TIMING_G11F (with the fetch page-cache sizes): range check and pass to the cluster core.
 * 2026-12-01 - Modified by Quan Nguyen and Claude - VLSI Technology page:
 *              Timing options PARA_TIMING_G14A and PARA_TIMING_G17: range check and pass to the cluster core.
 * 2026-12-01 - Modified by Quan Nguyen and Claude - VLSI Technology page:
 *              Timing options PARA_TIMING_G18 and PARA_TIMING_G19: range check and pass to the cluster core.
 * 2026-12-01 - Modified by Quan Nguyen and Claude - VLSI Technology page:
 *              PARA_LRSC_HOLD_CYCLES (report C.23): range check and pass to the cluster core.
 * 2026-12-02 - Modified by Quan Nguyen and Claude - VLSI Technology page:
 *              Timing options PARA_TIMING_G24 and PARA_TIMING_G25: range check and pass to the cluster core.
 * 2026-12-02 - Modified by Quan Nguyen and Claude - VLSI Technology page:
 *              Pass PARA_TIMING_G15 and PARA_TIMING_G16 (report C.27).
 * 2026-12-03 - Modified by Quan Nguyen and Claude - VLSI Technology page:
 *              Timing option PARA_TIMING_G20: range check and pass to the cluster core (report C.28).
 * 2026-12-03 - Modified by Quan Nguyen and Claude - VLSI Technology page:
 *              Timing options PARA_TIMING_G23, PARA_TIMING_G23R and PARA_TIMING_G8B: range checks and pass to the
 *              cluster core (report C.29).
 */
`timescale 1ns/1ps

module m_vlsit_riscv_cluster_axi_top #(
  // Parameter Description: number of active CVA6 harts.
  // Parameter values: 2 or 4; default is 4.
  // Parameter unit: harts.
  parameter logic [31:0] PARA_CPU_NUM = 32'd4,
  // Parameter Description: compile-time cluster timing profile; CVA6 internals are unchanged.
  // Parameter values: 0 = baseline, 1 = tile cuts, 2 = boundary profile.
  // Parameter unit: profile index.
  parameter logic [31:0] PARA_TIMING_PROFILE = 32'd0,
  // Parameter Description: compile-time internal pipeline profile, orthogonal to PARA_TIMING_PROFILE.
  // Parameter values: 0 = PIPE_NONE, 1 = PIPE_SAFE, 2 = PIPE_PMP, 3 = PIPE_FULL.
  // Parameter unit: profile index.
  parameter logic [31:0] PARA_TIMING_PIPE = 32'd0,
  // Parameter Description: compile-time option G2, a register on the scalar crypto (Zkn) result.
  // Parameter values: 0 = off, 1 = on (the result reaches the write-back port one clock later).
  // Parameter unit: mode.
  parameter logic [31:0] PARA_TIMING_G2 = 32'd0,
  // Parameter Description: compile-time option G3, request stages for the directory update and cancel.
  // Parameter values: 0 = off, 1 = on (both operations are applied one clock after they are accepted).
  // Parameter unit: mode.
  parameter logic [31:0] PARA_TIMING_G3 = 32'd0,
  // Parameter Description: compile-time option G4, two-stage integer multiplier (32-bit build).
  // Parameter values: 0 = off, 1 = on (a multiplication result reaches the write-back port one clock later).
  // Parameter unit: mode.
  parameter logic [31:0] PARA_TIMING_G4 = 32'd0,
  // Parameter Description: compile-time option G5, table form of the AES S-box of the scalar crypto unit.
  // Parameter values: 0 = off, 1 = on (same latency and results, fewer logic levels).
  // Parameter unit: mode.
  parameter logic [31:0] PARA_TIMING_G5 = 32'd0,
  // Parameter Description: compile-time option G6, registered victim-line match matrix in the coherence fabric.
  // Parameter values: 0 = off, 1 = on (cycle-exact same behavior, shorter allocation path).
  // Parameter unit: mode.
  parameter logic [31:0] PARA_TIMING_G6 = 32'd0,
  // Parameter Description: compile-time option G7, fall-through register on the LLC read-data channel.
  // Parameter values: 0 = off, 1 = on (no added cycle; RREADY to the LLC comes from a flip-flop).
  // Parameter unit: mode.
  parameter logic [31:0] PARA_TIMING_G7 = 32'd0,
  // Parameter Description: compile-time option G23, LLC internal handshakes: look-ahead pending-set block in the tag
  // store, refill spill register, miss-path and AW/AR fall-through registers (report C.29).
  // Parameter values: 0 = off, 1 = on (+1 clock per LLC miss).
  // Parameter unit: mode.
  parameter logic [31:0] PARA_TIMING_G23 = 32'd0,
  // Parameter Description: compile-time option G23R, the G7 register on the LLC read-data channel becomes a spill
  // register that also cuts RVALID (report C.29); requires PARA_TIMING_G7 = 1.
  // Parameter values: 0 = off, 1 = on (+1 clock per read response).
  // Parameter unit: mode.
  parameter logic [31:0] PARA_TIMING_G23R = 32'd0,
  // Parameter Description: compile-time option G12, one-level write-back forwarding, scoreboard payload written
  // without the mispredict flush, no operand silencing of the one-cycle units.
  // Parameter values: 0 = off, 1 = on (cycle-exact same behavior, shorter forwarding and issue paths).
  // Parameter unit: mode.
  // Parameter Description: compile-time option G10, registered increment of the retired-instruction counter with an
  // exact view for CSR reads.
  // Parameter values: 0 = off, 1 = on (counter values read by software unchanged in every clock).
  // Parameter unit: mode.
  parameter logic [31:0] PARA_TIMING_G10 = 32'd0,
  parameter logic [31:0] PARA_TIMING_G12 = 32'd0,
  // Parameter Description: compile-time option G11d, PMP result of loads and stores cached per page (DTLB summary
  // bits, page cache, exact-access entry); a missing result costs a few clocks, like a DTLB miss.
  // Parameter values: 0 = off, 1 = on.
  // Parameter unit: mode.
  parameter logic [31:0] PARA_TIMING_G11D = 32'd0,
  // Parameter Description: G11d identity entries of the page cache (loads and stores without translation).
  // Parameter values: 1, 2, 4 or 8; default is 4.
  // Parameter unit: entries.
  parameter logic [31:0] PARA_TIMING_G11D_ID_ENTRIES = 32'd4,
  // Parameter Description: G11d sub-page entries of the page cache (4 KiB pages inside a DTLB page that a PMP
  // boundary splits).
  // Parameter values: 1, 2 or 4; default is 2.
  // Parameter unit: entries.
  parameter logic [31:0] PARA_TIMING_G11D_SUB_ENTRIES = 32'd2,
  // Parameter Description: compile-time option G11f, PMP and execute-region result of instruction fetches cached per
  // page (ITLB summary bits, fetch page cache, line and exact entries); requires PARA_TIMING_G11D = 1.
  // Parameter values: 0 = off, 1 = on.
  // Parameter unit: mode.
  parameter logic [31:0] PARA_TIMING_G11F = 32'd0,
  // Parameter Description: G11f identity entries of the fetch page cache (fetches without translation).
  // Parameter values: 1, 2 or 4; default is 2.
  // Parameter unit: entries.
  parameter logic [31:0] PARA_TIMING_G11F_ID_ENTRIES = 32'd2,
  // Parameter Description: G11f sub-page entries of the fetch page cache (4 KiB pages inside an ITLB page that a PMP
  // boundary splits).
  // Parameter values: 1 or 2; default is 1.
  // Parameter unit: entries.
  parameter logic [31:0] PARA_TIMING_G11F_SUB_ENTRIES = 32'd1,
  // Parameter Description: compile-time option G14a, the synchronous directory array is read with the lookup set only
  // and the read stage loads whenever its slot is free (cycle-exact).
  // Parameter values: 0 = off, 1 = on.
  // Parameter unit: mode.
  parameter logic [31:0] PARA_TIMING_G14A = 32'd0,
  // Parameter Description: compile-time option G17, the scoreboard registers the write-back result and writes it
  // into the entry one clock later; readers see an exact view (cycle-exact).
  // Parameter values: 0 = off, 1 = on.
  // Parameter unit: mode.
  parameter logic [31:0] PARA_TIMING_G17 = 32'd0,
  // Parameter Description: compile-time option G18, no LSU operand silencing and a sum-addressed DTLB lookup on the
  // two addends of the load/store address (cycle-exact).
  // Parameter values: 0 = off, 1 = on.
  // Parameter unit: mode.
  parameter logic [31:0] PARA_TIMING_G18 = 32'd0,
  // Parameter Description: compile-time option G19, register-file write ports registered one clock with an exact
  // read view (cycle-exact).
  // Parameter values: 0 = off, 1 = on.
  // Parameter unit: mode.
  parameter logic [31:0] PARA_TIMING_G19 = 32'd0,
  // Parameter Description: compile-time option G24, PMP check of the page-table walker with the precomputed NAPOT
  // mask/base, registered one clock before use, with replay after a PMP CSR write (requires PARA_TIMING_PIPE >= 2).
  // Parameter values: 0 = off, 1 = on.
  // Parameter unit: mode.
  parameter logic [31:0] PARA_TIMING_G24 = 32'd0,
  // Parameter Description: compile-time option G25, NAPOT mask/base cache computed from the stored pmpaddr (one
  // clock after the write); requires PARA_TIMING_PIPE >= 2, PARA_TIMING_G11D = 1 and PARA_TIMING_G11F = 1.
  // Parameter values: 0 = off, 1 = on.
  // Parameter unit: mode.
  parameter logic [31:0] PARA_TIMING_G25 = 32'd0,
  // Parameter Description: compile-time option G15, HPDcache stage-1 paths: per-way victim lock match and the
  // registered flush acknowledge (report C.27).
  // Parameter values: 0 = off, 1 = on.
  // Parameter unit: mode.
  parameter logic [31:0] PARA_TIMING_G15 = 32'd0,
  // Parameter Description: compile-time option G8b, probe admission in two clocks: the HPDcache answers the probe busy
  // query from registered state and blocks stage 0 in the admission clock (report C.29).
  // Parameter values: 0 = off, 1 = on (+1 clock per PREPARE probe).
  // Parameter unit: mode.
  parameter logic [31:0] PARA_TIMING_G8B = 32'd0,
  // Parameter Description: compile-time option G16, E906 FP32 divide/square-root unit (radix-4) instead of the C910
  // unit; FDIV.S and FSQRT.S take about 4 more clocks with general operands (measured, report C.27.12).
  // Parameter values: 0 = off, 1 = on.
  // Parameter unit: mode.
  parameter logic [31:0] PARA_TIMING_G16 = 32'd0,
  // Parameter Description: compile-time option G20, counters as two halves with a registered carry and an exact view;
  // events registered before the HPM selector (requires PARA_TIMING_PIPE = 3); cycle-exact (report C.28).
  // Parameter values: 0 = off, 1 = on.
  // Parameter unit: mode.
  parameter logic [31:0] PARA_TIMING_G20 = 32'd0,
  // Parameter Description: cycles a cache line stays held from coherence probes after a load-reserved
  // (LR/SC forward progress, report Section C.23).
  // Parameter values: 0 = no hold, 16 to 255; default 64.
  // Parameter unit: clock cycles.
  parameter logic [31:0] PARA_LRSC_HOLD_CYCLES = 32'd64,
  // Parameter Description: number of independent coherence transaction contexts.
  // Parameter values: 2 through 16; default is 8.
  // Parameter unit: contexts.
  parameter logic [31:0] PARA_COH_TXN_NUM = 32'd8,
  // Parameter Description: LLC associativity.
  // Parameter values: 1 through 32; default is 4, subject to axi_llc limits.
  // Parameter unit: ways.
  parameter logic [31:0] PARA_LLC_WAY_NUM = 32'd4,
  // Parameter Description: number of cache lines in each LLC way.
  // Parameter values: power of two greater than 2; default is 4096.
  // Parameter unit: lines per way.
  parameter logic [31:0] PARA_LLC_NO_LINES = 32'd4096,
  // Parameter Description: number of 64-bit blocks in each LLC line.
  // Parameter values: power of two and at least 2; default is 2.
  // Parameter unit: blocks.
  parameter logic [31:0] PARA_LLC_BLOCK_NUM = 32'd2,
  // Parameter Description: AXI4-Lite base address for the 24-KiB cluster CSR
  // and LLC-service aperture.
  // Parameter values: 4-KiB aligned addresses from 0 through 0xFFFFA000; default is 0.
  // Parameter unit: bytes.
  parameter logic [31:0] PARA_AXIL_BASE_ADDR = 32'h0000_0000,
  // Parameter Description: AXI memory data width outside the fixed 64-bit LLC interface.
  // Parameter values: 32, 64, 128, or 256; default is 64.
  // Parameter unit: bits.
  parameter logic [31:0] PARA_AXI_MEM_DATA_W = 32'd64,
  // Parameter Description: number of programmable cluster performance counters.
  // Parameter values: 1 through 32; default is 16.
  // Parameter unit: counters.
  parameter logic [31:0] PARA_PMU_COUNTER_NUM = 32'd16,
  // Parameter Description: width of each programmable counter.
  // Parameter values: 32 or 64; default is 64.
  // Parameter unit: bits.
  parameter logic [31:0] PARA_PMU_COUNTER_W = 32'd64,
  // Parameter Description: number of active physical-address regions shared by PMA and router.
  // Parameter values: 1 through 16; default is the CVA6 cacheable range only.
  // Parameter unit: regions.
  parameter logic [31:0] PARA_ADDR_REGION_NUM = 32'd1,
  // Parameter Description: low 32 bits of each region base address.
  // Parameter values: active entries are 16-byte aligned and below 2^56.
  // Parameter unit: bytes.
  parameter logic [31:0] PARA_ADDR_REGION_BASE_LO [0:15] = '{default:32'd0, 0:32'h8000_0000},
  // Parameter Description: high 32 bits of each region base address.
  // Parameter values: active entries are 16-byte aligned and below 2^56.
  // Parameter unit: bytes.
  parameter logic [31:0] PARA_ADDR_REGION_BASE_HI [0:15] = '{default:32'd0},
  // Parameter Description: low 32 bits of each region byte length.
  // Parameter values: active lengths are non-zero 16-byte multiples.
  // Parameter unit: bytes.
  parameter logic [31:0] PARA_ADDR_REGION_SIZE_LO [0:15] = '{default:32'd0, 0:32'h4000_0000},
  // Parameter Description: high 32 bits of each region byte length.
  // Parameter values: active lengths are 16-byte multiples.
  // Parameter unit: bytes.
  parameter logic [31:0] PARA_ADDR_REGION_SIZE_HI [0:15] = '{default:32'd0},
  // Parameter Description: bits [1:0] carry class; upper bits must be zero.
  // Parameter values: 0 cacheable, 1 normal uncached, 2 MMIO; 3 is reserved.
  // Parameter unit: none.
  parameter logic [31:0] PARA_ADDR_REGION_TYPE [0:15] = '{default:32'd0},
  localparam logic [31:0] LPARA_TIMING_PROFILE_BOUNDARY = 32'd2,
  localparam logic [31:0] LPARA_TIMING_PIPE_SAFE = 32'd1,
  localparam logic [31:0] LPARA_TIMING_PIPE_FULL = 32'd3
) (
  // Clock and reset
  input  wire                              i_clk_cluster,
  input  wire                              i_rst_n_cluster,

  // Boot, interrupt, debug, and PMU status
  input  wire  [63:0]                      i_boot_addr,
  input  wire  [PARA_CPU_NUM-1:0]          i_int_msip,
  input  wire  [PARA_CPU_NUM-1:0]          i_int_mtip,
  input  wire  [PARA_CPU_NUM-1:0]          i_int_meip,
  input  wire  [PARA_CPU_NUM-1:0]          i_int_ssip,
  input  wire  [PARA_CPU_NUM-1:0]          i_int_stip,
  input  wire  [PARA_CPU_NUM-1:0]          i_int_seip,
  input  wire  [PARA_CPU_NUM-1:0]          i_hart_debug_req,
  output logic [PARA_CPU_NUM-1:0]          o_hart_debug_mode,
  output logic                             o_int_pmu,
  output logic                             o_int_fault,

  // AXI4-Lite subordinate interface
  input  wire  [31:0]                      i_axil_awaddr,
  input  wire  [2:0]                       i_axil_awprot,
  input  wire                              i_axil_awvalid,
  output logic                             o_axil_awready,
  input  wire  [31:0]                      i_axil_wdata,
  input  wire  [3:0]                       i_axil_wstrb,
  input  wire                              i_axil_wvalid,
  output logic                             o_axil_wready,
  output logic [1:0]                       o_axil_bresp,
  output logic                             o_axil_bvalid,
  input  wire                              i_axil_bready,
  input  wire  [31:0]                      i_axil_araddr,
  input  wire  [2:0]                       i_axil_arprot,
  input  wire                              i_axil_arvalid,
  output logic                             o_axil_arready,
  output logic [31:0]                      o_axil_rdata,
  output logic [1:0]                       o_axil_rresp,
  output logic                             o_axil_rvalid,
  input  wire                              i_axil_rready,

  // AXI4 MMIO manager interface
  output logic [5:0]                       o_axi_mmio_awid,
  output logic [63:0]                      o_axi_mmio_awaddr,
  output logic [7:0]                       o_axi_mmio_awlen,
  output logic [2:0]                       o_axi_mmio_awsize,
  output logic [1:0]                       o_axi_mmio_awburst,
  output logic                             o_axi_mmio_awlock,
  output logic [3:0]                       o_axi_mmio_awcache,
  output logic [2:0]                       o_axi_mmio_awprot,
  output logic [3:0]                       o_axi_mmio_awqos,
  output logic [3:0]                       o_axi_mmio_awregion,
  output logic                             o_axi_mmio_awvalid,
  input  wire                              i_axi_mmio_awready,
  output logic [63:0]                      o_axi_mmio_wdata,
  output logic [7:0]                       o_axi_mmio_wstrb,
  output logic                             o_axi_mmio_wlast,
  output logic                             o_axi_mmio_wvalid,
  input  wire                              i_axi_mmio_wready,
  input  wire  [5:0]                       i_axi_mmio_bid,
  input  wire  [1:0]                       i_axi_mmio_bresp,
  input  wire                              i_axi_mmio_bvalid,
  output logic                             o_axi_mmio_bready,
  output logic [5:0]                       o_axi_mmio_arid,
  output logic [63:0]                      o_axi_mmio_araddr,
  output logic [7:0]                       o_axi_mmio_arlen,
  output logic [2:0]                       o_axi_mmio_arsize,
  output logic [1:0]                       o_axi_mmio_arburst,
  output logic                             o_axi_mmio_arlock,
  output logic [3:0]                       o_axi_mmio_arcache,
  output logic [2:0]                       o_axi_mmio_arprot,
  output logic [3:0]                       o_axi_mmio_arqos,
  output logic [3:0]                       o_axi_mmio_arregion,
  output logic                             o_axi_mmio_arvalid,
  input  wire                              i_axi_mmio_arready,
  input  wire  [5:0]                       i_axi_mmio_rid,
  input  wire  [63:0]                      i_axi_mmio_rdata,
  input  wire  [1:0]                       i_axi_mmio_rresp,
  input  wire                              i_axi_mmio_rlast,
  input  wire                              i_axi_mmio_rvalid,
  output logic                             o_axi_mmio_rready,

  // AXI4 memory manager interface
  output logic [6:0]                       o_axi_mem_awid,
  output logic [5:0]                       o_axi_mem_awatop,
  output logic [63:0]                      o_axi_mem_awaddr,
  output logic [7:0]                       o_axi_mem_awlen,
  output logic [2:0]                       o_axi_mem_awsize,
  output logic [1:0]                       o_axi_mem_awburst,
  output logic                             o_axi_mem_awlock,
  output logic [3:0]                       o_axi_mem_awcache,
  output logic [2:0]                       o_axi_mem_awprot,
  output logic [3:0]                       o_axi_mem_awqos,
  output logic [3:0]                       o_axi_mem_awregion,
  output logic                             o_axi_mem_awvalid,
  input  wire                              i_axi_mem_awready,
  output logic [PARA_AXI_MEM_DATA_W-1:0]   o_axi_mem_wdata,
  output logic [PARA_AXI_MEM_DATA_W/8-1:0] o_axi_mem_wstrb,
  output logic                             o_axi_mem_wlast,
  output logic                             o_axi_mem_wvalid,
  input  wire                              i_axi_mem_wready,
  input  wire  [6:0]                       i_axi_mem_bid,
  input  wire  [1:0]                       i_axi_mem_bresp,
  input  wire                              i_axi_mem_bvalid,
  output logic                             o_axi_mem_bready,
  output logic [6:0]                       o_axi_mem_arid,
  output logic [63:0]                      o_axi_mem_araddr,
  output logic [7:0]                       o_axi_mem_arlen,
  output logic [2:0]                       o_axi_mem_arsize,
  output logic [1:0]                       o_axi_mem_arburst,
  output logic                             o_axi_mem_arlock,
  output logic [3:0]                       o_axi_mem_arcache,
  output logic [2:0]                       o_axi_mem_arprot,
  output logic [3:0]                       o_axi_mem_arqos,
  output logic [3:0]                       o_axi_mem_arregion,
  output logic                             o_axi_mem_arvalid,
  input  wire                              i_axi_mem_arready,
  input  wire  [6:0]                       i_axi_mem_rid,
  input  wire  [PARA_AXI_MEM_DATA_W-1:0]   i_axi_mem_rdata,
  input  wire  [1:0]                       i_axi_mem_rresp,
  input  wire                              i_axi_mem_rlast,
  input  wire                              i_axi_mem_rvalid,
  output logic                             o_axi_mem_rready
);

  // Reject unsupported external configurations before elaborating the AXI TOP.
  if ((PARA_CPU_NUM != 32'd2) & (PARA_CPU_NUM != 32'd4)) begin : gen_bad_cpu_num
    $error("PARA_CPU_NUM must be 2 or 4");
  end
  if (PARA_TIMING_PROFILE > LPARA_TIMING_PROFILE_BOUNDARY) begin : gen_bad_profile
    $error("PARA_TIMING_PROFILE must be 0, 1, or 2");
  end
  if (PARA_TIMING_PIPE > LPARA_TIMING_PIPE_FULL) begin : gen_bad_pipe
    $error("PARA_TIMING_PIPE must be 0, 1, 2, or 3");
  end
  if (PARA_TIMING_G2 > 32'd1) begin : gen_bad_g2
    $error("PARA_TIMING_G2 must be 0 or 1");
  end
  if (PARA_TIMING_G3 > 32'd1) begin : gen_bad_g3
    $error("PARA_TIMING_G3 must be 0 or 1");
  end
  if (PARA_TIMING_G4 > 32'd1) begin : gen_bad_g4
    $error("PARA_TIMING_G4 must be 0 or 1");
  end
  if (PARA_TIMING_G5 > 32'd1) begin : gen_bad_g5
    $error("PARA_TIMING_G5 must be 0 or 1");
  end
  if (PARA_TIMING_G6 > 32'd1) begin : gen_bad_g6
    $error("PARA_TIMING_G6 must be 0 or 1");
  end
  if (PARA_TIMING_G7 > 32'd1) begin : gen_bad_g7
    $error("PARA_TIMING_G7 must be 0 or 1");
  end
  if (PARA_TIMING_G10 > 32'd1) begin : gen_bad_g10
    $error("PARA_TIMING_G10 must be 0 or 1");
  end
  if (PARA_TIMING_G12 > 32'd1) begin : gen_bad_g12
    $error("PARA_TIMING_G12 must be 0 or 1");
  end
  if (PARA_TIMING_G11D > 32'd1) begin : gen_bad_g11d
    $error("PARA_TIMING_G11D must be 0 or 1");
  end
  if (!(PARA_TIMING_G11D_ID_ENTRIES inside {32'd1, 32'd2, 32'd4, 32'd8})) begin : gen_bad_g11d_id
    $error("PARA_TIMING_G11D_ID_ENTRIES must be 1, 2, 4 or 8");
  end
  if (!(PARA_TIMING_G11D_SUB_ENTRIES inside {32'd1, 32'd2, 32'd4})) begin : gen_bad_g11d_sub
    $error("PARA_TIMING_G11D_SUB_ENTRIES must be 1, 2 or 4");
  end
  if ((PARA_TIMING_G11F > 32'd1) || ((PARA_TIMING_G11F == 32'd1) && (PARA_TIMING_G11D != 32'd1))) begin : gen_bad_g11f
    $error("PARA_TIMING_G11F must be 0 or 1, and 1 requires PARA_TIMING_G11D = 1");
  end
  if (!(PARA_TIMING_G11F_ID_ENTRIES inside {32'd1, 32'd2, 32'd4})) begin : gen_bad_g11f_id
    $error("PARA_TIMING_G11F_ID_ENTRIES must be 1, 2 or 4");
  end
  if (!(PARA_TIMING_G11F_SUB_ENTRIES inside {32'd1, 32'd2})) begin : gen_bad_g11f_sub
    $error("PARA_TIMING_G11F_SUB_ENTRIES must be 1 or 2");
  end
  if (PARA_TIMING_G14A > 32'd1) begin : gen_bad_g14a
    $error("PARA_TIMING_G14A must be 0 or 1");
  end
  if (PARA_TIMING_G17 > 32'd1) begin : gen_bad_g17
    $error("PARA_TIMING_G17 must be 0 or 1");
  end
  if (PARA_TIMING_G18 > 32'd1) begin : gen_bad_g18
    $error("PARA_TIMING_G18 must be 0 or 1");
  end
  if (PARA_TIMING_G19 > 32'd1) begin : gen_bad_g19
    $error("PARA_TIMING_G19 must be 0 or 1");
  end
  if ((PARA_TIMING_G24 > 32'd1) || ((PARA_TIMING_G24 != 32'd0) && (PARA_TIMING_PIPE < 32'd2))) begin : gen_bad_g24
    $error("PARA_TIMING_G24 must be 0 or 1 and requires PARA_TIMING_PIPE >= 2");
  end
  if (PARA_TIMING_G23 > 32'd1) begin : gen_bad_g23
    $error("PARA_TIMING_G23 must be 0 or 1");
  end
  if ((PARA_TIMING_G23R > 32'd1) || ((PARA_TIMING_G23R != 32'd0) && (PARA_TIMING_G7 == 32'd0))) begin : gen_bad_g23r
    $error("PARA_TIMING_G23R must be 0 or 1 and requires PARA_TIMING_G7 = 1");
  end
  if (PARA_TIMING_G8B > 32'd1) begin : gen_bad_g8b
    $error("PARA_TIMING_G8B must be 0 or 1");
  end
  if (PARA_TIMING_G15 > 32'd1) begin : gen_bad_g15
    $error("PARA_TIMING_G15 must be 0 or 1");
  end
  if (PARA_TIMING_G16 > 32'd1) begin : gen_bad_g16
    $error("PARA_TIMING_G16 must be 0 or 1");
  end
  if ((PARA_TIMING_G20 > 32'd1) || ((PARA_TIMING_G20 != 32'd0) && (PARA_TIMING_PIPE != 32'd3))) begin : gen_bad_g20
    $error("PARA_TIMING_G20 must be 0 or 1 and requires PARA_TIMING_PIPE = 3");
  end
  if ((PARA_TIMING_G25 > 32'd1) || ((PARA_TIMING_G25 != 32'd0) &&
      ((PARA_TIMING_PIPE < 32'd2) || (PARA_TIMING_G11D != 32'd1) || (PARA_TIMING_G11F != 32'd1)))) begin : gen_bad_g25
    $error("PARA_TIMING_G25 must be 0 or 1 and requires PARA_TIMING_PIPE >= 2, PARA_TIMING_G11D = 1 and PARA_TIMING_G11F = 1");
  end
  if ((PARA_LRSC_HOLD_CYCLES != 32'd0) &&
      ((PARA_LRSC_HOLD_CYCLES < 32'd16) || (PARA_LRSC_HOLD_CYCLES > 32'd255))) begin : gen_bad_lrsc_hold
    $error("PARA_LRSC_HOLD_CYCLES must be 0 or 16 to 255");
  end
  if ((PARA_COH_TXN_NUM < 32'd2) | (PARA_COH_TXN_NUM > 32'd16)) begin : gen_bad_contexts
    $error("PARA_COH_TXN_NUM must be in 2..16");
  end
  if ((PARA_AXI_MEM_DATA_W != 32'd32) & (PARA_AXI_MEM_DATA_W != 32'd64)
      & (PARA_AXI_MEM_DATA_W != 32'd128) & (PARA_AXI_MEM_DATA_W != 32'd256)) begin : gen_bad_axi_width
    $error("PARA_AXI_MEM_DATA_W must be 32, 64, 128, or 256");
  end
  if ((PARA_PMU_COUNTER_NUM < 32'd1) | (PARA_PMU_COUNTER_NUM > 32'd32)
      | ((PARA_PMU_COUNTER_W != 32'd32) & (PARA_PMU_COUNTER_W != 32'd64))) begin : gen_bad_pmu
    $error("PMU requires 1..32 counters with width 32 or 64");
  end
  if ((PARA_ADDR_REGION_NUM < 32'd1) | (PARA_ADDR_REGION_NUM > 32'd16)) begin : gen_bad_region_num
    $error("PARA_ADDR_REGION_NUM must be in 1..16");
  end
  if ((|PARA_AXIL_BASE_ADDR[11:0]) | (PARA_AXIL_BASE_ADDR > 32'hffff_a000)) begin : gen_bad_csr_base
    $error("PARA_AXIL_BASE_ADDR must be 4-KiB aligned and no higher than 0xffffa000");
  end
  if ((PARA_LLC_WAY_NUM < 32'd1) | (PARA_LLC_WAY_NUM > 32'd32)
      | (PARA_LLC_NO_LINES <= 32'd2) | ($countones(PARA_LLC_NO_LINES) != 32'd1)
      | (PARA_LLC_BLOCK_NUM < 32'd2) | ($countones(PARA_LLC_BLOCK_NUM) != 32'd1)) begin : gen_bad_llc
    $error("LLC requires 1..32 ways, power-of-two lines per way >2 and blocks per line >=2");
  end

  // Fixed-width memory-side signals connect the core's 64-bit LLC port to the converter.
  logic [6:0]                             w_axi_llc_awid;
  logic [5:0]                             w_axi_llc_awatop;
  logic [63:0]                            w_axi_llc_awaddr;
  logic [7:0]                             w_axi_llc_awlen;
  logic [2:0]                             w_axi_llc_awsize;
  logic [1:0]                             w_axi_llc_awburst;
  logic                               w_axi_llc_awlock;
  logic [3:0]                             w_axi_llc_awcache;
  logic [2:0]                             w_axi_llc_awprot;
  logic [3:0]                             w_axi_llc_awqos;
  logic [3:0]                             w_axi_llc_awregion;
  logic                               w_axi_llc_awvalid;
  logic                               w_axi_llc_awready;
  logic [63:0]                            w_axi_llc_wdata;
  logic [7:0]                             w_axi_llc_wstrb;
  logic                               w_axi_llc_wlast;
  logic                               w_axi_llc_wvalid;
  logic                               w_axi_llc_wready;
  logic [6:0]                             w_axi_llc_bid;
  logic [1:0]                             w_axi_llc_bresp;
  logic                               w_axi_llc_bvalid;
  logic                               w_axi_llc_bready;
  logic [6:0]                             w_axi_llc_arid;
  logic [63:0]                            w_axi_llc_araddr;
  logic [7:0]                             w_axi_llc_arlen;
  logic [2:0]                             w_axi_llc_arsize;
  logic [1:0]                             w_axi_llc_arburst;
  logic                               w_axi_llc_arlock;
  logic [3:0]                             w_axi_llc_arcache;
  logic [2:0]                             w_axi_llc_arprot;
  logic [3:0]                             w_axi_llc_arqos;
  logic [3:0]                             w_axi_llc_arregion;
  logic                               w_axi_llc_arvalid;
  logic                               w_axi_llc_arready;
  logic [6:0]                             w_axi_llc_rid;
  logic [63:0]                            w_axi_llc_rdata;
  logic [1:0]                             w_axi_llc_rresp;
  logic                               w_axi_llc_rlast;
  logic                               w_axi_llc_rvalid;
  logic                               w_axi_llc_rready;

  logic [6:0] w_axi_top_mem_awid;
  logic [5:0] w_axi_top_mem_awatop;
  logic [63:0] w_axi_top_mem_awaddr;
  logic [7:0] w_axi_top_mem_awlen;
  logic [2:0] w_axi_top_mem_awsize;
  logic [1:0] w_axi_top_mem_awburst;
  logic w_axi_top_mem_awlock;
  logic [3:0] w_axi_top_mem_awcache;
  logic [2:0] w_axi_top_mem_awprot;
  logic [3:0] w_axi_top_mem_awqos;
  logic [3:0] w_axi_top_mem_awregion;
  logic w_axi_top_mem_awvalid;
  logic w_axi_top_mem_awready;
  logic [PARA_AXI_MEM_DATA_W-1:0] w_axi_top_mem_wdata;
  logic [PARA_AXI_MEM_DATA_W/8-1:0] w_axi_top_mem_wstrb;
  logic w_axi_top_mem_wlast;
  logic w_axi_top_mem_wvalid;
  logic w_axi_top_mem_wready;
  logic [6:0] w_axi_top_mem_bid;
  logic [1:0] w_axi_top_mem_bresp;
  logic w_axi_top_mem_bvalid;
  logic w_axi_top_mem_bready;
  logic [6:0] w_axi_top_mem_arid;
  logic [63:0] w_axi_top_mem_araddr;
  logic [7:0] w_axi_top_mem_arlen;
  logic [2:0] w_axi_top_mem_arsize;
  logic [1:0] w_axi_top_mem_arburst;
  logic w_axi_top_mem_arlock;
  logic [3:0] w_axi_top_mem_arcache;
  logic [2:0] w_axi_top_mem_arprot;
  logic [3:0] w_axi_top_mem_arqos;
  logic [3:0] w_axi_top_mem_arregion;
  logic w_axi_top_mem_arvalid;
  logic w_axi_top_mem_arready;
  logic [6:0] w_axi_top_mem_rid;
  logic [PARA_AXI_MEM_DATA_W-1:0] w_axi_top_mem_rdata;
  logic [1:0] w_axi_top_mem_rresp;
  logic w_axi_top_mem_rlast;
  logic w_axi_top_mem_rvalid;
  logic w_axi_top_mem_rready;
  logic [5:0] w_axi_top_mmio_awid;
  logic [63:0] w_axi_top_mmio_awaddr;
  logic [7:0] w_axi_top_mmio_awlen;
  logic [2:0] w_axi_top_mmio_awsize;
  logic [1:0] w_axi_top_mmio_awburst;
  logic w_axi_top_mmio_awlock;
  logic [3:0] w_axi_top_mmio_awcache;
  logic [2:0] w_axi_top_mmio_awprot;
  logic [3:0] w_axi_top_mmio_awqos;
  logic [3:0] w_axi_top_mmio_awregion;
  logic w_axi_top_mmio_awvalid;
  logic w_axi_top_mmio_awready;
  logic [63:0] w_axi_top_mmio_wdata;
  logic [7:0] w_axi_top_mmio_wstrb;
  logic w_axi_top_mmio_wlast;
  logic w_axi_top_mmio_wvalid;
  logic w_axi_top_mmio_wready;
  logic [5:0] w_axi_top_mmio_bid;
  logic [1:0] w_axi_top_mmio_bresp;
  logic w_axi_top_mmio_bvalid;
  logic w_axi_top_mmio_bready;
  logic [5:0] w_axi_top_mmio_arid;
  logic [63:0] w_axi_top_mmio_araddr;
  logic [7:0] w_axi_top_mmio_arlen;
  logic [2:0] w_axi_top_mmio_arsize;
  logic [1:0] w_axi_top_mmio_arburst;
  logic w_axi_top_mmio_arlock;
  logic [3:0] w_axi_top_mmio_arcache;
  logic [2:0] w_axi_top_mmio_arprot;
  logic [3:0] w_axi_top_mmio_arqos;
  logic [3:0] w_axi_top_mmio_arregion;
  logic w_axi_top_mmio_arvalid;
  logic w_axi_top_mmio_arready;
  logic [5:0] w_axi_top_mmio_rid;
  logic [63:0] w_axi_top_mmio_rdata;
  logic [1:0] w_axi_top_mmio_rresp;
  logic w_axi_top_mmio_rlast;
  logic w_axi_top_mmio_rvalid;
  logic w_axi_top_mmio_rready;

  // Each external AXI channel has an independent elastic cut.
  if (PARA_TIMING_PROFILE == LPARA_TIMING_PROFILE_BOUNDARY) begin : gen_mem_aw_cut
    typedef logic [$bits({o_axi_mem_awid, o_axi_mem_awatop, o_axi_mem_awaddr, o_axi_mem_awlen, o_axi_mem_awsize, o_axi_mem_awburst, o_axi_mem_awlock, o_axi_mem_awcache, o_axi_mem_awprot, o_axi_mem_awqos, o_axi_mem_awregion})-1:0] payload_type_def;
    spill_register #(.T(payload_type_def)) u_dont_touch_spill_register (
      .clk_i(i_clk_cluster), .rst_ni(i_rst_n_cluster),
      .valid_i(w_axi_top_mem_awvalid), .ready_o(w_axi_top_mem_awready),
      .data_i({w_axi_top_mem_awid, w_axi_top_mem_awatop, w_axi_top_mem_awaddr, w_axi_top_mem_awlen, w_axi_top_mem_awsize, w_axi_top_mem_awburst, w_axi_top_mem_awlock, w_axi_top_mem_awcache, w_axi_top_mem_awprot, w_axi_top_mem_awqos, w_axi_top_mem_awregion}),
      .valid_o(o_axi_mem_awvalid), .ready_i(i_axi_mem_awready),
      .data_o({o_axi_mem_awid, o_axi_mem_awatop, o_axi_mem_awaddr, o_axi_mem_awlen, o_axi_mem_awsize, o_axi_mem_awburst, o_axi_mem_awlock, o_axi_mem_awcache, o_axi_mem_awprot, o_axi_mem_awqos, o_axi_mem_awregion})
    );
  end else begin : gen_mem_aw_direct
    assign o_axi_mem_awvalid = w_axi_top_mem_awvalid;
    assign w_axi_top_mem_awready = i_axi_mem_awready;
    assign {o_axi_mem_awid, o_axi_mem_awatop, o_axi_mem_awaddr, o_axi_mem_awlen, o_axi_mem_awsize, o_axi_mem_awburst, o_axi_mem_awlock, o_axi_mem_awcache, o_axi_mem_awprot, o_axi_mem_awqos, o_axi_mem_awregion} = {w_axi_top_mem_awid, w_axi_top_mem_awatop, w_axi_top_mem_awaddr, w_axi_top_mem_awlen, w_axi_top_mem_awsize, w_axi_top_mem_awburst, w_axi_top_mem_awlock, w_axi_top_mem_awcache, w_axi_top_mem_awprot, w_axi_top_mem_awqos, w_axi_top_mem_awregion};
  end

  if (PARA_TIMING_PROFILE == LPARA_TIMING_PROFILE_BOUNDARY) begin : gen_mem_w_cut
    typedef logic [$bits({o_axi_mem_wdata, o_axi_mem_wstrb, o_axi_mem_wlast})-1:0] payload_type_def;
    spill_register #(.T(payload_type_def)) u_dont_touch_spill_register (
      .clk_i(i_clk_cluster), .rst_ni(i_rst_n_cluster),
      .valid_i(w_axi_top_mem_wvalid), .ready_o(w_axi_top_mem_wready),
      .data_i({w_axi_top_mem_wdata, w_axi_top_mem_wstrb, w_axi_top_mem_wlast}),
      .valid_o(o_axi_mem_wvalid), .ready_i(i_axi_mem_wready),
      .data_o({o_axi_mem_wdata, o_axi_mem_wstrb, o_axi_mem_wlast})
    );
  end else begin : gen_mem_w_direct
    assign o_axi_mem_wvalid = w_axi_top_mem_wvalid;
    assign w_axi_top_mem_wready = i_axi_mem_wready;
    assign {o_axi_mem_wdata, o_axi_mem_wstrb, o_axi_mem_wlast} = {w_axi_top_mem_wdata, w_axi_top_mem_wstrb, w_axi_top_mem_wlast};
  end

  if (PARA_TIMING_PROFILE == LPARA_TIMING_PROFILE_BOUNDARY) begin : gen_mem_b_cut
    typedef logic [$bits({i_axi_mem_bid, i_axi_mem_bresp})-1:0] payload_type_def;
    spill_register #(.T(payload_type_def)) u_dont_touch_spill_register (
      .clk_i(i_clk_cluster), .rst_ni(i_rst_n_cluster),
      .valid_i(i_axi_mem_bvalid), .ready_o(o_axi_mem_bready),
      .data_i({i_axi_mem_bid, i_axi_mem_bresp}),
      .valid_o(w_axi_top_mem_bvalid), .ready_i(w_axi_top_mem_bready),
      .data_o({w_axi_top_mem_bid, w_axi_top_mem_bresp})
    );
  end else begin : gen_mem_b_direct
    assign w_axi_top_mem_bvalid = i_axi_mem_bvalid;
    assign o_axi_mem_bready = w_axi_top_mem_bready;
    assign {w_axi_top_mem_bid, w_axi_top_mem_bresp} = {i_axi_mem_bid, i_axi_mem_bresp};
  end

  if (PARA_TIMING_PROFILE == LPARA_TIMING_PROFILE_BOUNDARY) begin : gen_mem_ar_cut
    typedef logic [$bits({o_axi_mem_arid, o_axi_mem_araddr, o_axi_mem_arlen, o_axi_mem_arsize, o_axi_mem_arburst, o_axi_mem_arlock, o_axi_mem_arcache, o_axi_mem_arprot, o_axi_mem_arqos, o_axi_mem_arregion})-1:0] payload_type_def;
    spill_register #(.T(payload_type_def)) u_dont_touch_spill_register (
      .clk_i(i_clk_cluster), .rst_ni(i_rst_n_cluster),
      .valid_i(w_axi_top_mem_arvalid), .ready_o(w_axi_top_mem_arready),
      .data_i({w_axi_top_mem_arid, w_axi_top_mem_araddr, w_axi_top_mem_arlen, w_axi_top_mem_arsize, w_axi_top_mem_arburst, w_axi_top_mem_arlock, w_axi_top_mem_arcache, w_axi_top_mem_arprot, w_axi_top_mem_arqos, w_axi_top_mem_arregion}),
      .valid_o(o_axi_mem_arvalid), .ready_i(i_axi_mem_arready),
      .data_o({o_axi_mem_arid, o_axi_mem_araddr, o_axi_mem_arlen, o_axi_mem_arsize, o_axi_mem_arburst, o_axi_mem_arlock, o_axi_mem_arcache, o_axi_mem_arprot, o_axi_mem_arqos, o_axi_mem_arregion})
    );
  end else begin : gen_mem_ar_direct
    assign o_axi_mem_arvalid = w_axi_top_mem_arvalid;
    assign w_axi_top_mem_arready = i_axi_mem_arready;
    assign {o_axi_mem_arid, o_axi_mem_araddr, o_axi_mem_arlen, o_axi_mem_arsize, o_axi_mem_arburst, o_axi_mem_arlock, o_axi_mem_arcache, o_axi_mem_arprot, o_axi_mem_arqos, o_axi_mem_arregion} = {w_axi_top_mem_arid, w_axi_top_mem_araddr, w_axi_top_mem_arlen, w_axi_top_mem_arsize, w_axi_top_mem_arburst, w_axi_top_mem_arlock, w_axi_top_mem_arcache, w_axi_top_mem_arprot, w_axi_top_mem_arqos, w_axi_top_mem_arregion};
  end

  if (PARA_TIMING_PROFILE == LPARA_TIMING_PROFILE_BOUNDARY) begin : gen_mem_r_cut
    typedef logic [$bits({i_axi_mem_rid, i_axi_mem_rdata, i_axi_mem_rresp, i_axi_mem_rlast})-1:0] payload_type_def;
    spill_register #(.T(payload_type_def)) u_dont_touch_spill_register (
      .clk_i(i_clk_cluster), .rst_ni(i_rst_n_cluster),
      .valid_i(i_axi_mem_rvalid), .ready_o(o_axi_mem_rready),
      .data_i({i_axi_mem_rid, i_axi_mem_rdata, i_axi_mem_rresp, i_axi_mem_rlast}),
      .valid_o(w_axi_top_mem_rvalid), .ready_i(w_axi_top_mem_rready),
      .data_o({w_axi_top_mem_rid, w_axi_top_mem_rdata, w_axi_top_mem_rresp, w_axi_top_mem_rlast})
    );
  end else begin : gen_mem_r_direct
    assign w_axi_top_mem_rvalid = i_axi_mem_rvalid;
    assign o_axi_mem_rready = w_axi_top_mem_rready;
    assign {w_axi_top_mem_rid, w_axi_top_mem_rdata, w_axi_top_mem_rresp, w_axi_top_mem_rlast} = {i_axi_mem_rid, i_axi_mem_rdata, i_axi_mem_rresp, i_axi_mem_rlast};
  end

  if (PARA_TIMING_PROFILE == LPARA_TIMING_PROFILE_BOUNDARY) begin : gen_mmio_aw_cut
    typedef logic [$bits({o_axi_mmio_awid, o_axi_mmio_awaddr, o_axi_mmio_awlen, o_axi_mmio_awsize, o_axi_mmio_awburst, o_axi_mmio_awlock, o_axi_mmio_awcache, o_axi_mmio_awprot, o_axi_mmio_awqos, o_axi_mmio_awregion})-1:0] payload_type_def;
    spill_register #(.T(payload_type_def)) u_dont_touch_spill_register (
      .clk_i(i_clk_cluster), .rst_ni(i_rst_n_cluster),
      .valid_i(w_axi_top_mmio_awvalid), .ready_o(w_axi_top_mmio_awready),
      .data_i({w_axi_top_mmio_awid, w_axi_top_mmio_awaddr, w_axi_top_mmio_awlen, w_axi_top_mmio_awsize, w_axi_top_mmio_awburst, w_axi_top_mmio_awlock, w_axi_top_mmio_awcache, w_axi_top_mmio_awprot, w_axi_top_mmio_awqos, w_axi_top_mmio_awregion}),
      .valid_o(o_axi_mmio_awvalid), .ready_i(i_axi_mmio_awready),
      .data_o({o_axi_mmio_awid, o_axi_mmio_awaddr, o_axi_mmio_awlen, o_axi_mmio_awsize, o_axi_mmio_awburst, o_axi_mmio_awlock, o_axi_mmio_awcache, o_axi_mmio_awprot, o_axi_mmio_awqos, o_axi_mmio_awregion})
    );
  end else begin : gen_mmio_aw_direct
    assign o_axi_mmio_awvalid = w_axi_top_mmio_awvalid;
    assign w_axi_top_mmio_awready = i_axi_mmio_awready;
    assign {o_axi_mmio_awid, o_axi_mmio_awaddr, o_axi_mmio_awlen, o_axi_mmio_awsize, o_axi_mmio_awburst, o_axi_mmio_awlock, o_axi_mmio_awcache, o_axi_mmio_awprot, o_axi_mmio_awqos, o_axi_mmio_awregion} = {w_axi_top_mmio_awid, w_axi_top_mmio_awaddr, w_axi_top_mmio_awlen, w_axi_top_mmio_awsize, w_axi_top_mmio_awburst, w_axi_top_mmio_awlock, w_axi_top_mmio_awcache, w_axi_top_mmio_awprot, w_axi_top_mmio_awqos, w_axi_top_mmio_awregion};
  end

  if (PARA_TIMING_PROFILE == LPARA_TIMING_PROFILE_BOUNDARY) begin : gen_mmio_w_cut
    typedef logic [$bits({o_axi_mmio_wdata, o_axi_mmio_wstrb, o_axi_mmio_wlast})-1:0] payload_type_def;
    spill_register #(.T(payload_type_def)) u_dont_touch_spill_register (
      .clk_i(i_clk_cluster), .rst_ni(i_rst_n_cluster),
      .valid_i(w_axi_top_mmio_wvalid), .ready_o(w_axi_top_mmio_wready),
      .data_i({w_axi_top_mmio_wdata, w_axi_top_mmio_wstrb, w_axi_top_mmio_wlast}),
      .valid_o(o_axi_mmio_wvalid), .ready_i(i_axi_mmio_wready),
      .data_o({o_axi_mmio_wdata, o_axi_mmio_wstrb, o_axi_mmio_wlast})
    );
  end else begin : gen_mmio_w_direct
    assign o_axi_mmio_wvalid = w_axi_top_mmio_wvalid;
    assign w_axi_top_mmio_wready = i_axi_mmio_wready;
    assign {o_axi_mmio_wdata, o_axi_mmio_wstrb, o_axi_mmio_wlast} = {w_axi_top_mmio_wdata, w_axi_top_mmio_wstrb, w_axi_top_mmio_wlast};
  end

  if (PARA_TIMING_PROFILE == LPARA_TIMING_PROFILE_BOUNDARY) begin : gen_mmio_b_cut
    typedef logic [$bits({i_axi_mmio_bid, i_axi_mmio_bresp})-1:0] payload_type_def;
    spill_register #(.T(payload_type_def)) u_dont_touch_spill_register (
      .clk_i(i_clk_cluster), .rst_ni(i_rst_n_cluster),
      .valid_i(i_axi_mmio_bvalid), .ready_o(o_axi_mmio_bready),
      .data_i({i_axi_mmio_bid, i_axi_mmio_bresp}),
      .valid_o(w_axi_top_mmio_bvalid), .ready_i(w_axi_top_mmio_bready),
      .data_o({w_axi_top_mmio_bid, w_axi_top_mmio_bresp})
    );
  end else begin : gen_mmio_b_direct
    assign w_axi_top_mmio_bvalid = i_axi_mmio_bvalid;
    assign o_axi_mmio_bready = w_axi_top_mmio_bready;
    assign {w_axi_top_mmio_bid, w_axi_top_mmio_bresp} = {i_axi_mmio_bid, i_axi_mmio_bresp};
  end

  if (PARA_TIMING_PROFILE == LPARA_TIMING_PROFILE_BOUNDARY) begin : gen_mmio_ar_cut
    typedef logic [$bits({o_axi_mmio_arid, o_axi_mmio_araddr, o_axi_mmio_arlen, o_axi_mmio_arsize, o_axi_mmio_arburst, o_axi_mmio_arlock, o_axi_mmio_arcache, o_axi_mmio_arprot, o_axi_mmio_arqos, o_axi_mmio_arregion})-1:0] payload_type_def;
    spill_register #(.T(payload_type_def)) u_dont_touch_spill_register (
      .clk_i(i_clk_cluster), .rst_ni(i_rst_n_cluster),
      .valid_i(w_axi_top_mmio_arvalid), .ready_o(w_axi_top_mmio_arready),
      .data_i({w_axi_top_mmio_arid, w_axi_top_mmio_araddr, w_axi_top_mmio_arlen, w_axi_top_mmio_arsize, w_axi_top_mmio_arburst, w_axi_top_mmio_arlock, w_axi_top_mmio_arcache, w_axi_top_mmio_arprot, w_axi_top_mmio_arqos, w_axi_top_mmio_arregion}),
      .valid_o(o_axi_mmio_arvalid), .ready_i(i_axi_mmio_arready),
      .data_o({o_axi_mmio_arid, o_axi_mmio_araddr, o_axi_mmio_arlen, o_axi_mmio_arsize, o_axi_mmio_arburst, o_axi_mmio_arlock, o_axi_mmio_arcache, o_axi_mmio_arprot, o_axi_mmio_arqos, o_axi_mmio_arregion})
    );
  end else begin : gen_mmio_ar_direct
    assign o_axi_mmio_arvalid = w_axi_top_mmio_arvalid;
    assign w_axi_top_mmio_arready = i_axi_mmio_arready;
    assign {o_axi_mmio_arid, o_axi_mmio_araddr, o_axi_mmio_arlen, o_axi_mmio_arsize, o_axi_mmio_arburst, o_axi_mmio_arlock, o_axi_mmio_arcache, o_axi_mmio_arprot, o_axi_mmio_arqos, o_axi_mmio_arregion} = {w_axi_top_mmio_arid, w_axi_top_mmio_araddr, w_axi_top_mmio_arlen, w_axi_top_mmio_arsize, w_axi_top_mmio_arburst, w_axi_top_mmio_arlock, w_axi_top_mmio_arcache, w_axi_top_mmio_arprot, w_axi_top_mmio_arqos, w_axi_top_mmio_arregion};
  end

  if (PARA_TIMING_PROFILE == LPARA_TIMING_PROFILE_BOUNDARY) begin : gen_mmio_r_cut
    typedef logic [$bits({i_axi_mmio_rid, i_axi_mmio_rdata, i_axi_mmio_rresp, i_axi_mmio_rlast})-1:0] payload_type_def;
    spill_register #(.T(payload_type_def)) u_dont_touch_spill_register (
      .clk_i(i_clk_cluster), .rst_ni(i_rst_n_cluster),
      .valid_i(i_axi_mmio_rvalid), .ready_o(o_axi_mmio_rready),
      .data_i({i_axi_mmio_rid, i_axi_mmio_rdata, i_axi_mmio_rresp, i_axi_mmio_rlast}),
      .valid_o(w_axi_top_mmio_rvalid), .ready_i(w_axi_top_mmio_rready),
      .data_o({w_axi_top_mmio_rid, w_axi_top_mmio_rdata, w_axi_top_mmio_rresp, w_axi_top_mmio_rlast})
    );
  end else begin : gen_mmio_r_direct
    assign w_axi_top_mmio_rvalid = i_axi_mmio_rvalid;
    assign o_axi_mmio_rready = w_axi_top_mmio_rready;
    assign {w_axi_top_mmio_rid, w_axi_top_mmio_rdata, w_axi_top_mmio_rresp, w_axi_top_mmio_rlast} = {i_axi_mmio_rid, i_axi_mmio_rdata, i_axi_mmio_rresp, i_axi_mmio_rlast};
  end

  // AXI4-Lite response cuts (PIPE_SAFE and above): the response channels are the ones whose
  // ready input arrives late from the SoC, so only B and R are registered.
  logic [1:0] w_axil_bresp;
  logic       w_axil_bvalid;
  logic       w_axil_bready;
  logic [31:0] w_axil_rdata;
  logic [1:0] w_axil_rresp;
  logic       w_axil_rvalid;
  logic       w_axil_rready;

  if (PARA_TIMING_PIPE >= LPARA_TIMING_PIPE_SAFE) begin : gen_axil_b_cut
    typedef logic [$bits(w_axil_bresp)-1:0] payload_type_def;
    spill_register #(.T(payload_type_def)) u_dont_touch_spill_register (
      .clk_i(i_clk_cluster), .rst_ni(i_rst_n_cluster),
      .valid_i(w_axil_bvalid), .ready_o(w_axil_bready),
      .data_i(w_axil_bresp),
      .valid_o(o_axil_bvalid), .ready_i(i_axil_bready),
      .data_o(o_axil_bresp)
    );
  end else begin : gen_axil_b_direct
    assign o_axil_bvalid = w_axil_bvalid;
    assign w_axil_bready = i_axil_bready;
    assign o_axil_bresp = w_axil_bresp;
  end

  if (PARA_TIMING_PIPE >= LPARA_TIMING_PIPE_SAFE) begin : gen_axil_r_cut
    typedef logic [$bits({w_axil_rdata, w_axil_rresp})-1:0] payload_type_def;
    spill_register #(.T(payload_type_def)) u_dont_touch_spill_register (
      .clk_i(i_clk_cluster), .rst_ni(i_rst_n_cluster),
      .valid_i(w_axil_rvalid), .ready_o(w_axil_rready),
      .data_i({w_axil_rdata, w_axil_rresp}),
      .valid_o(o_axil_rvalid), .ready_i(i_axil_rready),
      .data_o({o_axil_rdata, o_axil_rresp})
    );
  end else begin : gen_axil_r_direct
    assign o_axil_rvalid = w_axil_rvalid;
    assign w_axil_rready = i_axil_rready;
    assign {o_axil_rdata, o_axil_rresp} = {w_axil_rdata, w_axil_rresp};
  end

  // Adapt the external hart count to the four internal tile slots.
  logic [3:0] w_hart_debug_mode;
  assign o_hart_debug_mode = w_hart_debug_mode[PARA_CPU_NUM-1:0];

  // The cluster core keeps its native LLC memory interface at 64 bits.
  m_vlsit_riscv_cluster_core #(
    .PARA_CPU_NUM(PARA_CPU_NUM),
    .PARA_TIMING_PROFILE(PARA_TIMING_PROFILE),
    .PARA_TIMING_PIPE(PARA_TIMING_PIPE),
    .PARA_TIMING_G2(PARA_TIMING_G2),
    .PARA_TIMING_G3(PARA_TIMING_G3),
    .PARA_TIMING_G4(PARA_TIMING_G4),
    .PARA_TIMING_G5(PARA_TIMING_G5),
    .PARA_TIMING_G6(PARA_TIMING_G6),
    .PARA_TIMING_G7(PARA_TIMING_G7),
    .PARA_TIMING_G23(PARA_TIMING_G23),
    .PARA_TIMING_G23R(PARA_TIMING_G23R),
    .PARA_TIMING_G10(PARA_TIMING_G10),
    .PARA_TIMING_G12(PARA_TIMING_G12),
    .PARA_TIMING_G11D(PARA_TIMING_G11D),
    .PARA_TIMING_G11D_ID_ENTRIES(PARA_TIMING_G11D_ID_ENTRIES),
    .PARA_TIMING_G11D_SUB_ENTRIES(PARA_TIMING_G11D_SUB_ENTRIES),
    .PARA_TIMING_G11F(PARA_TIMING_G11F),
    .PARA_TIMING_G11F_ID_ENTRIES(PARA_TIMING_G11F_ID_ENTRIES),
    .PARA_TIMING_G11F_SUB_ENTRIES(PARA_TIMING_G11F_SUB_ENTRIES),
    .PARA_TIMING_G14A(PARA_TIMING_G14A),
    .PARA_TIMING_G17(PARA_TIMING_G17),
    .PARA_TIMING_G18(PARA_TIMING_G18),
    .PARA_TIMING_G19(PARA_TIMING_G19),
    .PARA_TIMING_G24(PARA_TIMING_G24),
    .PARA_TIMING_G25(PARA_TIMING_G25),
    .PARA_TIMING_G15(PARA_TIMING_G15),
    .PARA_TIMING_G8B(PARA_TIMING_G8B),
    .PARA_TIMING_G16(PARA_TIMING_G16),
    .PARA_TIMING_G20(PARA_TIMING_G20),
    .PARA_LRSC_HOLD_CYCLES(PARA_LRSC_HOLD_CYCLES),
    .PARA_COH_TXN_NUM(PARA_COH_TXN_NUM),
    .PARA_LLC_WAY_NUM(PARA_LLC_WAY_NUM),
    .PARA_LLC_NO_LINES(PARA_LLC_NO_LINES),
    .PARA_LLC_BLOCK_NUM(PARA_LLC_BLOCK_NUM),
    .PARA_AXIL_BASE_ADDR(PARA_AXIL_BASE_ADDR),
    .PARA_PMU_COUNTER_NUM(PARA_PMU_COUNTER_NUM),
    .PARA_PMU_COUNTER_W(PARA_PMU_COUNTER_W),
    .PARA_ADDR_REGION_NUM(PARA_ADDR_REGION_NUM),
    .PARA_ADDR_REGION_BASE_LO(PARA_ADDR_REGION_BASE_LO),
    .PARA_ADDR_REGION_BASE_HI(PARA_ADDR_REGION_BASE_HI),
    .PARA_ADDR_REGION_SIZE_LO(PARA_ADDR_REGION_SIZE_LO),
    .PARA_ADDR_REGION_SIZE_HI(PARA_ADDR_REGION_SIZE_HI),
    .PARA_ADDR_REGION_TYPE(PARA_ADDR_REGION_TYPE)
  ) u_vlsit_riscv_cluster_core (
    .i_clk_cluster(i_clk_cluster),
    .i_rst_n_cluster(i_rst_n_cluster),
    .i_boot_addr(i_boot_addr),
    .i_int_msip(4'(i_int_msip)),
    .i_int_mtip(4'(i_int_mtip)),
    .i_int_meip(4'(i_int_meip)),
    .i_int_ssip(4'(i_int_ssip)),
    .i_int_stip(4'(i_int_stip)),
    .i_int_seip(4'(i_int_seip)),
    .i_hart_debug_req(4'(i_hart_debug_req)),
    .o_hart_debug_mode(w_hart_debug_mode),
    .o_int_pmu(o_int_pmu),
    .o_int_fault(o_int_fault),
    .i_axil_awaddr(i_axil_awaddr),
    .i_axil_awprot(i_axil_awprot),
    .i_axil_awvalid(i_axil_awvalid),
    .o_axil_awready(o_axil_awready),
    .i_axil_wdata(i_axil_wdata),
    .i_axil_wstrb(i_axil_wstrb),
    .i_axil_wvalid(i_axil_wvalid),
    .o_axil_wready(o_axil_wready),
    .o_axil_bresp(w_axil_bresp),
    .o_axil_bvalid(w_axil_bvalid),
    .i_axil_bready(w_axil_bready),
    .i_axil_araddr(i_axil_araddr),
    .i_axil_arprot(i_axil_arprot),
    .i_axil_arvalid(i_axil_arvalid),
    .o_axil_arready(o_axil_arready),
    .o_axil_rdata(w_axil_rdata),
    .o_axil_rresp(w_axil_rresp),
    .o_axil_rvalid(w_axil_rvalid),
    .i_axil_rready(w_axil_rready),
    .o_axi_mmio_awid(w_axi_top_mmio_awid),
    .o_axi_mmio_awaddr(w_axi_top_mmio_awaddr),
    .o_axi_mmio_awlen(w_axi_top_mmio_awlen),
    .o_axi_mmio_awsize(w_axi_top_mmio_awsize),
    .o_axi_mmio_awburst(w_axi_top_mmio_awburst),
    .o_axi_mmio_awlock(w_axi_top_mmio_awlock),
    .o_axi_mmio_awcache(w_axi_top_mmio_awcache),
    .o_axi_mmio_awprot(w_axi_top_mmio_awprot),
    .o_axi_mmio_awqos(w_axi_top_mmio_awqos),
    .o_axi_mmio_awregion(w_axi_top_mmio_awregion),
    .o_axi_mmio_awvalid(w_axi_top_mmio_awvalid),
    .i_axi_mmio_awready(w_axi_top_mmio_awready),
    .o_axi_mmio_wdata(w_axi_top_mmio_wdata),
    .o_axi_mmio_wstrb(w_axi_top_mmio_wstrb),
    .o_axi_mmio_wlast(w_axi_top_mmio_wlast),
    .o_axi_mmio_wvalid(w_axi_top_mmio_wvalid),
    .i_axi_mmio_wready(w_axi_top_mmio_wready),
    .i_axi_mmio_bid(w_axi_top_mmio_bid),
    .i_axi_mmio_bresp(w_axi_top_mmio_bresp),
    .i_axi_mmio_bvalid(w_axi_top_mmio_bvalid),
    .o_axi_mmio_bready(w_axi_top_mmio_bready),
    .o_axi_mmio_arid(w_axi_top_mmio_arid),
    .o_axi_mmio_araddr(w_axi_top_mmio_araddr),
    .o_axi_mmio_arlen(w_axi_top_mmio_arlen),
    .o_axi_mmio_arsize(w_axi_top_mmio_arsize),
    .o_axi_mmio_arburst(w_axi_top_mmio_arburst),
    .o_axi_mmio_arlock(w_axi_top_mmio_arlock),
    .o_axi_mmio_arcache(w_axi_top_mmio_arcache),
    .o_axi_mmio_arprot(w_axi_top_mmio_arprot),
    .o_axi_mmio_arqos(w_axi_top_mmio_arqos),
    .o_axi_mmio_arregion(w_axi_top_mmio_arregion),
    .o_axi_mmio_arvalid(w_axi_top_mmio_arvalid),
    .i_axi_mmio_arready(w_axi_top_mmio_arready),
    .i_axi_mmio_rid(w_axi_top_mmio_rid),
    .i_axi_mmio_rdata(w_axi_top_mmio_rdata),
    .i_axi_mmio_rresp(w_axi_top_mmio_rresp),
    .i_axi_mmio_rlast(w_axi_top_mmio_rlast),
    .i_axi_mmio_rvalid(w_axi_top_mmio_rvalid),
    .o_axi_mmio_rready(w_axi_top_mmio_rready),
    .o_axi_mem_awid(w_axi_llc_awid),
    .o_axi_mem_awatop(w_axi_llc_awatop),
    .o_axi_mem_awaddr(w_axi_llc_awaddr),
    .o_axi_mem_awlen(w_axi_llc_awlen),
    .o_axi_mem_awsize(w_axi_llc_awsize),
    .o_axi_mem_awburst(w_axi_llc_awburst),
    .o_axi_mem_awlock(w_axi_llc_awlock),
    .o_axi_mem_awcache(w_axi_llc_awcache),
    .o_axi_mem_awprot(w_axi_llc_awprot),
    .o_axi_mem_awqos(w_axi_llc_awqos),
    .o_axi_mem_awregion(w_axi_llc_awregion),
    .o_axi_mem_awvalid(w_axi_llc_awvalid),
    .i_axi_mem_awready(w_axi_llc_awready),
    .o_axi_mem_wdata(w_axi_llc_wdata),
    .o_axi_mem_wstrb(w_axi_llc_wstrb),
    .o_axi_mem_wlast(w_axi_llc_wlast),
    .o_axi_mem_wvalid(w_axi_llc_wvalid),
    .i_axi_mem_wready(w_axi_llc_wready),
    .i_axi_mem_bid(w_axi_llc_bid),
    .i_axi_mem_bresp(w_axi_llc_bresp),
    .i_axi_mem_bvalid(w_axi_llc_bvalid),
    .o_axi_mem_bready(w_axi_llc_bready),
    .o_axi_mem_arid(w_axi_llc_arid),
    .o_axi_mem_araddr(w_axi_llc_araddr),
    .o_axi_mem_arlen(w_axi_llc_arlen),
    .o_axi_mem_arsize(w_axi_llc_arsize),
    .o_axi_mem_arburst(w_axi_llc_arburst),
    .o_axi_mem_arlock(w_axi_llc_arlock),
    .o_axi_mem_arcache(w_axi_llc_arcache),
    .o_axi_mem_arprot(w_axi_llc_arprot),
    .o_axi_mem_arqos(w_axi_llc_arqos),
    .o_axi_mem_arregion(w_axi_llc_arregion),
    .o_axi_mem_arvalid(w_axi_llc_arvalid),
    .i_axi_mem_arready(w_axi_llc_arready),
    .i_axi_mem_rid(w_axi_llc_rid),
    .i_axi_mem_rdata(w_axi_llc_rdata),
    .i_axi_mem_rresp(w_axi_llc_rresp),
    .i_axi_mem_rlast(w_axi_llc_rlast),
    .i_axi_mem_rvalid(w_axi_llc_rvalid),
    .o_axi_mem_rready(w_axi_llc_rready)
  );

  // The adapter preserves the 64-bit LLC interface while converting the external bus width.
  m_vlsit_riscv_axi_dw_adapter #(
    .PARA_AXI_MEM_DATA_W(PARA_AXI_MEM_DATA_W)
  ) u_vlsit_riscv_axi_dw_adapter (
    .i_clk_cluster(i_clk_cluster),
    .i_rst_n_cluster(i_rst_n_cluster),
    .i_axi_llc_awid(w_axi_llc_awid),
    .i_axi_llc_awatop(w_axi_llc_awatop),
    .i_axi_llc_awaddr(w_axi_llc_awaddr),
    .i_axi_llc_awlen(w_axi_llc_awlen),
    .i_axi_llc_awsize(w_axi_llc_awsize),
    .i_axi_llc_awburst(w_axi_llc_awburst),
    .i_axi_llc_awlock(w_axi_llc_awlock),
    .i_axi_llc_awcache(w_axi_llc_awcache),
    .i_axi_llc_awprot(w_axi_llc_awprot),
    .i_axi_llc_awqos(w_axi_llc_awqos),
    .i_axi_llc_awregion(w_axi_llc_awregion),
    .i_axi_llc_awvalid(w_axi_llc_awvalid),
    .o_axi_llc_awready(w_axi_llc_awready),
    .i_axi_llc_wdata(w_axi_llc_wdata),
    .i_axi_llc_wstrb(w_axi_llc_wstrb),
    .i_axi_llc_wlast(w_axi_llc_wlast),
    .i_axi_llc_wvalid(w_axi_llc_wvalid),
    .o_axi_llc_wready(w_axi_llc_wready),
    .o_axi_llc_bid(w_axi_llc_bid),
    .o_axi_llc_bresp(w_axi_llc_bresp),
    .o_axi_llc_bvalid(w_axi_llc_bvalid),
    .i_axi_llc_bready(w_axi_llc_bready),
    .i_axi_llc_arid(w_axi_llc_arid),
    .i_axi_llc_araddr(w_axi_llc_araddr),
    .i_axi_llc_arlen(w_axi_llc_arlen),
    .i_axi_llc_arsize(w_axi_llc_arsize),
    .i_axi_llc_arburst(w_axi_llc_arburst),
    .i_axi_llc_arlock(w_axi_llc_arlock),
    .i_axi_llc_arcache(w_axi_llc_arcache),
    .i_axi_llc_arprot(w_axi_llc_arprot),
    .i_axi_llc_arqos(w_axi_llc_arqos),
    .i_axi_llc_arregion(w_axi_llc_arregion),
    .i_axi_llc_arvalid(w_axi_llc_arvalid),
    .o_axi_llc_arready(w_axi_llc_arready),
    .o_axi_llc_rid(w_axi_llc_rid),
    .o_axi_llc_rdata(w_axi_llc_rdata),
    .o_axi_llc_rresp(w_axi_llc_rresp),
    .o_axi_llc_rlast(w_axi_llc_rlast),
    .o_axi_llc_rvalid(w_axi_llc_rvalid),
    .i_axi_llc_rready(w_axi_llc_rready),
    .o_axi_mem_awid(w_axi_top_mem_awid),
    .o_axi_mem_awatop(w_axi_top_mem_awatop),
    .o_axi_mem_awaddr(w_axi_top_mem_awaddr),
    .o_axi_mem_awlen(w_axi_top_mem_awlen),
    .o_axi_mem_awsize(w_axi_top_mem_awsize),
    .o_axi_mem_awburst(w_axi_top_mem_awburst),
    .o_axi_mem_awlock(w_axi_top_mem_awlock),
    .o_axi_mem_awcache(w_axi_top_mem_awcache),
    .o_axi_mem_awprot(w_axi_top_mem_awprot),
    .o_axi_mem_awqos(w_axi_top_mem_awqos),
    .o_axi_mem_awregion(w_axi_top_mem_awregion),
    .o_axi_mem_awvalid(w_axi_top_mem_awvalid),
    .i_axi_mem_awready(w_axi_top_mem_awready),
    .o_axi_mem_wdata(w_axi_top_mem_wdata),
    .o_axi_mem_wstrb(w_axi_top_mem_wstrb),
    .o_axi_mem_wlast(w_axi_top_mem_wlast),
    .o_axi_mem_wvalid(w_axi_top_mem_wvalid),
    .i_axi_mem_wready(w_axi_top_mem_wready),
    .i_axi_mem_bid(w_axi_top_mem_bid),
    .i_axi_mem_bresp(w_axi_top_mem_bresp),
    .i_axi_mem_bvalid(w_axi_top_mem_bvalid),
    .o_axi_mem_bready(w_axi_top_mem_bready),
    .o_axi_mem_arid(w_axi_top_mem_arid),
    .o_axi_mem_araddr(w_axi_top_mem_araddr),
    .o_axi_mem_arlen(w_axi_top_mem_arlen),
    .o_axi_mem_arsize(w_axi_top_mem_arsize),
    .o_axi_mem_arburst(w_axi_top_mem_arburst),
    .o_axi_mem_arlock(w_axi_top_mem_arlock),
    .o_axi_mem_arcache(w_axi_top_mem_arcache),
    .o_axi_mem_arprot(w_axi_top_mem_arprot),
    .o_axi_mem_arqos(w_axi_top_mem_arqos),
    .o_axi_mem_arregion(w_axi_top_mem_arregion),
    .o_axi_mem_arvalid(w_axi_top_mem_arvalid),
    .i_axi_mem_arready(w_axi_top_mem_arready),
    .i_axi_mem_rid(w_axi_top_mem_rid),
    .i_axi_mem_rdata(w_axi_top_mem_rdata),
    .i_axi_mem_rresp(w_axi_top_mem_rresp),
    .i_axi_mem_rlast(w_axi_top_mem_rlast),
    .i_axi_mem_rvalid(w_axi_top_mem_rvalid),
    .o_axi_mem_rready(w_axi_top_mem_rready)
  );

endmodule
