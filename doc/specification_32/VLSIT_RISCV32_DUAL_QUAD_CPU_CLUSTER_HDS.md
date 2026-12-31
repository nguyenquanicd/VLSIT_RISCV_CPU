---
document_type: asic_ip_design_specification
document_id: "VLSIT-RISCV32-DUAL-QUAD-CPU-CLUSTER"
title: "VLSIT RISC-V 32-bit Dual/Quad CPU Cluster Design Specification"
ip_name: "VLSIT RISC-V 32-bit Dual/Quad CPU Cluster"
version: "0.9"
status: "Draft - RV32 profile of the 64-bit cluster; RTL in rtl/rv32_profile (lint clean), directed simulation in verification/rv32_profile"
language: "English"
rtl_rules: "VLSIT_RTL_Design_Rule.md v2"
csr_spec: "../specification/VLSIT_RISCV_CPU_Cluster_CSR.xlsx"
---

# VLSIT RISC-V 32-bit Dual/Quad CPU Cluster Design Specification

**Revision 0.1, 2026-11-25.** First draft. Defines a 32-bit (RV32) profile of the VLSIT dual/quad CPU cluster. The cluster architecture, coherence protocol, interfaces and CSR map are those of the 64-bit cluster; only the CVA6 core configuration and the CPU tile adapter change. The Vietnamese companion summary is [README.md](README.md).

**Revision 0.9, 2026-11-30.** Section 8.4 adds the timing option `PARA_TIMING_G10` (retired-instruction counter with a registered increment and an exact view for CSR reads; cycle-neutral) with Figure 8.4-M; later subsections are renumbered.

**Revision 0.10, 2026-11-30.** Section 8.4 adds the timing option `PARA_TIMING_G11D` with `PARA_TIMING_G11D_ID_ENTRIES` and `PARA_TIMING_G11D_SUB_ENTRIES` (PMP result of loads and stores cached per page; not cycle-neutral) in Section 8.4.13 with Figures 8.4-N to 8.4-P; later subsections are renumbered.

**Revision 0.11, 2026-12-01.** Section 8.4 adds the timing option `PARA_TIMING_G11F` with `PARA_TIMING_G11F_ID_ENTRIES` and `PARA_TIMING_G11F_SUB_ENTRIES` (PMP and execute-region result of instruction fetches cached per page; requires G11d; not cycle-neutral) in Section 8.4.14 with Figures 8.4-Q to 8.4-S; later subsections are renumbered.

**Revision 0.12, 2026-12-01.** New Section 8.4.17: change history of the timing options, recommended configuration for 1.282 ns, and the estimated number of violating endpoints resolved by each option step (from the path analysis of DC run tp2; not a synthesis result). New Section 8.4.18: per-stage budgets for 600 MHz and 1 GHz, the one-cycle loops of the pipeline and the proposed (not implemented) closure options G13 to G23.

**Revision 0.13, 2026-12-01.** Sections 8.4.19 and 8.4.20 add the timing options `PARA_TIMING_G14A` (directory array read with the lookup set only) and `PARA_TIMING_G17` (scoreboard write-back result register with an exact view), both cycle-exact, with Figures 8.4-T and 8.4-U; 8.4.17 and 8.4.18 updated.

**Revision 0.14, 2026-12-01.** Section 8.4.15 describes S2, S5, S7 and S11 in full (path, change, reason, cost); Section 14.2 lists the corrective changes BUG-001a (TLB multiple-hit assertion, verification only) and BUG-001b (HPDcache fixed-arbiter grant, REF-001 DEC-049 and Section 14.9); the timing reports are consolidated in `project_support/reports/RV32_TIMING_REPORT.md`.

**Revision 0.25, 2027-01-01.** New Section 14.7 (BUG-037 to BUG-041): writes of the interrupt CSRs flush the pipeline, WFI is followed directly by the waking interrupt, `mstatus.FS` follows the FP flags, a `minstret` write replaces the increment of its instruction (Sections 8.4.12 and 8.4.27 adapted), and load/store triggers compare the operation in the load/store unit.

**Revision 0.24, 2026-12-30.** Hardware triggers (`Sdtrig` = 1) in `rtl/rv32_profile`: six rows of the configuration table in Section 8.2 change, and `t_rv32d_swp_csr` checks the trigger CSRs instead of an illegal instruction. The store unit keeps a store that is directly before a store that matches a trigger. The pipeline profile (`rtl/pipe_profile`) has its own configuration package and keeps `Sdtrig` = 0, because option G10 requires it.

**Revision 0.23, 2026-12-26.** The file table entry of `hpdcache_fxarb.sv` follows the correction of BUG-034 (REF-001 Section 14.9 and DEC-049).

**Revision 0.22, 2026-12-03.** Sections 8.4.28 and 8.4.29 add the timing options `PARA_TIMING_G23` (LLC internal handshakes: tag-store blocking from the look-ahead index, registers on refill->merge, the miss path and AW/AR), `PARA_TIMING_G23R` (spill register on the LLC R channel, with G7) and `PARA_TIMING_G8B` (probe admission without the stage-0 accept), with Figures 8.4-AD and 8.4-AE; 8.4.1, 8.4.2, 8.4.17 and 8.4.18 updated.

**Revision 0.21, 2026-12-03.** Section 8.4.27 adds the timing option `PARA_TIMING_G20` (performance counters as two 32-bit halves with a registered carry and an exact view; event register before the HPM selector; PMU source register moved to the source; cycle-exact) with Figure 8.4-AB. Section 8.4.18 closes G21 as covered by G24 (Figure 8.4-AC); 8.4.2 and 8.4.17 updated.

**Revision 0.20, 2026-12-03.** Sections 8.4.25 and 8.4.26 add the timing options `PARA_TIMING_G15` (HPDcache stage-1 paths: per-way victim lock match, flush check from registered state with a late acknowledge to the replay table) and `PARA_TIMING_G16` (E906 FP32 divide/square-root unit instead of the C910 unit), with Figures 8.4-Z and 8.4-AA; 8.4.2, 8.4.17 and 8.4.18 updated.

**Revision 0.19, 2026-12-02.** Report C.26 (implementation review `vlsit_impl_2026-12-02`):
- REQ-XL-011 is enforced in RTL: `m_vlsit_riscv_addr_decode` takes `PARA_PA_WIDTH` (34 in the RV32 tiles) and stops elaboration on an invalid region table; the RV32 tiles check the execute regions of the configuration package (TEST-111 script).
- Section 4 gives the implementation state of each configuration.
- Section 7 records the clock and reset ports of the TOP.
- Section 15.6 records the scripted TEST-110, TEST-111 and TEST-114 evidence.
- Section 20.1 updates the open items.

**Revision 0.18, 2026-12-02.** DEC-110 and Section 14.6 (Figure 14-1): BUG-003, exception class and priority of data accesses in the pipeline build. A data PMP fault no longer replaces an MMU exception; the walker's PMP fault of a store is a store/AMO access fault with Sv32; LR is a load for translation permissions, PMP and exception causes; a misaligned LR raises a load address-misaligned exception. Sections 8.4.13 and 8.4.23 updated.

**Revision 0.17, 2026-12-02.** Sections 8.4.23 and 8.4.24 add the timing options `PARA_TIMING_G24` (PMP check of the page-table walker with the precomputed NAPOT mask, registered one clock before use, with replay after a PMP CSR write) and `PARA_TIMING_G25` (NAPOT cache computed from the stored `pmpaddr`; requires G11d and G11f), with Figures 8.4-X and 8.4-Y. Correction: S4 never applied to the walker's own PMP check (the third-party walker was compiled unchanged); 8.4.2, 8.4.13, 8.4.17 and 8.4.18 updated.

**Revision 0.16, 2026-12-02.** Adds the TOP parameter `PARA_LRSC_HOLD_CYCLES` (LR/SC probe hold, default 64) of the multi-hart synchronization fixes; the fixes themselves are specified in main HDS Section 14.10 (DEC-050).

**Revision 0.15, 2026-12-01.** Sections 8.4.21 and 8.4.22 add the timing options `PARA_TIMING_G18` (LSU address and sum-addressed DTLB lookup) and `PARA_TIMING_G19` (register-file write register with an exact read view), both cycle-exact, with Figures 8.4-V and 8.4-W; 8.4.17 and 8.4.18 updated.

**Revision 0.8, 2026-11-30.** Section 8.4 adds the timing option `PARA_TIMING_G12` (one-level write-back forwarding, scoreboard payload written without the mispredict flush, no operand silencing of the one-cycle units; cycle-neutral), with before-and-after logic diagrams (Figures 8.4-J to 8.4-L); later subsections are renumbered.

**Revision 0.7, 2026-11-29.** Section 8.4 adds the timing options `PARA_TIMING_G6` (registered victim-line match matrix in the coherence fabric) and `PARA_TIMING_G7` (fall-through register on the LLC read-data channel), neither of which costs a cycle, with Figures 8.4-H and 8.4-I; the overview figure and the selection guidance include them.

**Revision 0.6, 2026-11-29.** Adds Section 8.4: the timing options of the pipeline build `rtl/pipe_profile` (`PARA_TIMING_PIPE` items S2 to S11 and `PARA_TIMING_G2` to `PARA_TIMING_G5`), what each option changes, its cost, its verification and block diagrams of each fix (Figures 8.4-A to 8.4-G).

**Revision 0.5, 2026-11-29.** Adds DEC-109 (adopt REF-001 DEC-048): the HPDcache data-array conflict between a flush allocation and a refill grant in the same clock (BUG-002) is fixed in the RV32 copy `rtl/rv32_profile/hpdcache/hpdcache.sv`, which all 32-bit builds compile; Section 14.2 lists it.

**Revision 0.4, 2026-11-27.** The REF-001 coherence fixes (DEC-046, DEC-047; REF-001 Section 14.7) are merged into `rtl/common/`; the RV32 filelists use the merged files directly. Section 14.2 lists the shared fixed files.

**Revision 0.3, 2026-11-26.** Adds DEC-108 (adopt REF-001 DEC-047) and closes OPEN-X32-CBO4: TC-07 passes with 4 harts after three base-cluster fixes (REF-001 DEC-046 and DEC-047).

**Revision 0.2, 2026-11-26.** Adds DEC-106 and Section 14.5: with FLEN=32 the operands of the FPU divide/square-root unit are NaN-boxed with ones before the 64-bit C910 divider. Found by TC-03 of the RV32 testbench; Section 14.5 records the failure, the root cause, the change and the reason for it.

## Document map

- Sections 1 to 4: purpose, references, requirements and configurations of the RV32 profile.
- Section 5: what changes in the architecture (only the CPU tile) and what is reused.
- Section 8: the complete CVA6 configuration, field by field, and every derived width.
- Sections 6, 9, 10: interface, width and ISA-level behavior differences.
- Sections 13 to 15: PPA expectations, the RTL change contract and the verification plan.
- Section 20: decisions, assumptions and open items.
- Base specification (64-bit, normative for everything not changed here): [VLSIT_RISCV_DUAL_QUAD_CPU_CLUSTER_HDS.md](../specification/VLSIT_RISCV_DUAL_QUAD_CPU_CLUSTER_HDS.md).

## 1. Purpose, scope, and product context

### 1.1 Purpose and scope

This specification defines the RV32 profile of the VLSIT RISC-V dual/quad CPU cluster. It integrates two or four identical 32-bit application-class CVA6 harts into one internally cache-coherent cluster, with the same MESI D-cache coherence, CCU, sharer directory, shared LLC, AXI4 memory and MMIO boundaries, AXI4-Lite control, PMU and per-hart debug as the 64-bit cluster.

The profile is built on one design rule: **change the core, keep the cluster**. Every interface that the cluster sees stays as in the 64-bit design: AXI data 64-bit, AXI address 64-bit, native AXI ID 4-bit, 16-byte cache line, 52-bit cluster line address, HPDcache write-back. The CVA6 core is rebuilt from an RV32 configuration package, and the CPU tile gains two width adapters between the core and the unchanged cluster ports.

Included: two/four-hart elaboration; CVA6 RV32 configuration with Sv32 MMU and caches; RV32 tile adaptation; all cluster components of the base specification without functional change.

Excluded: a cache-less or M-mode-only core (this is not the FU3 MCU configuration); RV32 double-precision floating point; 64-bit software compatibility (RV64 binaries do not run); any change to the CCU, directory, LLC, router, PMU or CSR behavior; an external coherent (ACE) port.

### 1.2 Deployment assumptions

- Target software: an RV32 Linux kernel with Sv32 virtual memory, or an RV32 RTOS. The cluster stays Linux-capable (S-mode, U-mode, MMU, atomics).
- Physical address space: 34-bit (16 GiB) from the core. Every address region of the SoC that the cores use shall lie below 2^34.
- Memory size: Sv32 gives 4 GiB of virtual address space per process. A Linux kernel needs high memory above roughly 1 GiB of RAM (INFERENCE from the Sv32 kernel/user split); the product should size RAM accordingly.
- Library, corner, SRAM and workload are the same open dependencies as in the base specification (base DEP-007, OPEN-ASIC).

### 1.3 Feature summary

| Feature ID | Feature | Required / optional | Configuration condition | Requirements |
|---|---|---|---|---|
| FEAT-101 | Two- or four-hart CVA6 RV32 cluster | Required | PARA_CPU_NUM is 2 or 4 | REQ-XL-001, REQ-XL-002 |
| FEAT-102 | RV32IMAFC with B, Zcb, Zicond, Zicbom, Zicntr, Zihpm and Zkn | Required | RV32 configuration package | REQ-XL-003, REQ-XL-004 |
| FEAT-103 | Sv32 virtual memory, S-mode and U-mode | Required | MmuPresent=1, RVS=1, RVU=1 | REQ-XL-005 |
| FEAT-104 | Internal MESI coherence of the D-caches, unchanged | Required | Same CCU, directory and probe engine | REQ-XL-009 |
| FEAT-105 | Unchanged 64-bit AXI and 52-bit coherence interfaces at the tile boundary | Required | Tile width adapters | REQ-XL-006, REQ-XL-007, REQ-XL-008 |
| FEAT-106 | Same TOP port list and CSR map as the 64-bit cluster | Required | AXI TOP | REQ-XL-010 |

### 1.4 Real-world applications of the features

Values are proposal baselines of this specification, not measured workload limits.

| Feature ID | Real-world application | What the application needs | Proposed measurable values | Consequence if missing or wrong | Requirements | Source |
|---|---|---|---|---|---|---|
| FEAT-101 | SMP Linux or multi-core RTOS on an industrial controller or edge device with modest RAM | Two or four coherent harts without 64-bit software | 2 or 4 harts; XLEN=32 | Software cannot use the harts in parallel | REQ-XL-001, REQ-XL-002 | ASM-101 |
| FEAT-102 | Control, protocol and crypto code compiled for RV32 | Compact code and fast bit, crypto and single-float operations | RV32IMAFC + B + Zcb + Zkn; ABI ilp32f | Larger code or software emulation of these operations | REQ-XL-003, REQ-XL-004 | DEC-102 |
| FEAT-103 | Process isolation under Linux | Virtual memory and privilege levels | Sv32, S-mode, U-mode, PMP 8 | No Linux user space or isolation | REQ-XL-005 | REF-002 |
| FEAT-104 | Workers sharing queues and descriptors in normal memory | Coherent ownership of shared lines | MESI, 16-byte line, as base | Stale data between harts | REQ-XL-009 | REF-001 |
| FEAT-105 | Reuse of the verified 64-bit cluster | No change at the cluster interfaces | 64-bit AXI, 52-bit line ports at the tile | Cluster blocks must be redesigned | REQ-XL-006, REQ-XL-007, REQ-XL-008 | DEC-104 |
| FEAT-106 | Same SoC integration and driver as the 64-bit cluster | Identical ports and CSR map | 111 ports, same CSR workbook | SoC and driver need a second integration | REQ-XL-010 | DEC-105 |

The profile trades 64-bit data processing speed (about twice the instructions for 64-bit operations) for a smaller register file, narrower datapaths and narrower cache and TLB tags.

## 2. Normative references and precedence

### 2.1 Normative references

| ID | Document | Use |
|---|---|---|
| REF-001 | VLSIT RISC-V Dual/Quad CPU Cluster Design Specification, revision 0.36 ([base HDS](../specification/VLSIT_RISCV_DUAL_QUAD_CPU_CLUSTER_HDS.md)) | Normative for every section, requirement, interface, FSM, register and test that this document does not change |
| REF-002 | RISC-V Unprivileged ISA (RV32I base, M, A, F, C, B, Zcb, Zicond, Zicbom, Zkn) and Privileged ISA (Sv32, PMP) | ISA behavior of the RV32 harts |
| REF-003 | OpenHW CVA6 source as pinned in `rtl/common/modified/cva6` and `rtl/common/third_party/cva6` | Core implementation; `build_config_pkg.sv` derives the RV32 widths |
| REF-004 | Upstream CVA6 RV32 packages `cv32a65x_config_pkg.sv` and `cv32a6_imac_sv32_config_pkg.sv` | Evidence that CVA6 RV32 is used with 64-bit AXI data and with Sv32 |
| REF-005 | AMBA AXI4 / AXI4-Lite IHI 0022H and PULP AWATOP extension | Unchanged boundary protocols (see REF-001 Section 2.3) |

### 2.2 Source-of-truth and conflict handling

This document overrides REF-001 only where it states a change. Everything else in REF-001 applies to the RV32 profile without restatement. When the two documents conflict on a point this document does not mention, REF-001 wins and the conflict is recorded as an open item. Requirement and test identifiers of REF-001 are written here as "base" identifiers (for example base SYS-002) to keep them apart from the RV32 identifiers.

**Naming rule:** VLSIT RTL Design Rule v2 (the default rule of vlsit-rtl-generator), the same rule as REF-001: m_ module prefix, i_/o_ port prefixes, lowercase snake_case. The new adapter signals follow it.

### 2.3 Compliance declaration

| Standard | Revision / profile | Role implemented | Options | Deviations |
|---|---|---|---|---|
| RISC-V ISA | RV32IMAFC + Zba/Zbb/Zbc/Zbs (RVB) + Zcb + Zicond + Zicbom + Zicntr + Zihpm + Zkn | Two/four application harts | XLEN=32, FLEN=32, Sv32, PMP 8 entries | No D extension; misa.MXL, mstatus.SXL/UXL fixed to 32-bit |
| AMBA AXI4 + AWATOP | As REF-001 | Manager on memory and MMIO | 64-bit address and data, native ID 4 bits | None: core physical addresses use bits 33:0, bits 63:34 are zero |
| AMBA AXI4-Lite | As REF-001 | Subordinate for control | 32-bit address and data | None |

## 3. Requirements and traceability

### 3.1 Normative requirements

| ID | Requirement using shall/should/may | Source | Applies to | Verification method |
|---|---|---|---|---|
| REQ-XL-001 | Every active tile shall instantiate CVA6 with the RV32 configuration package of Section 8.2 (proposed file `cv32a6_imafc_sv32_hpdcache_wb_config_pkg.sv`). This replaces base SYS-002 for this profile only. | This specification; DEC-101 | CFG-RV32-2/4 | TEST-101 |
| REQ-XL-002 | The cluster shall support PARA_CPU_NUM equal to 2 or 4, with the same hart indexing, boot address fanout and per-hart interrupt and debug vectors as REF-001. | REF-001 base SYS-001, SYS-003 | CFG-RV32-2/4 | TEST-102 |
| REQ-XL-003 | The harts shall implement XLEN=32 with misa.MXL=1 and mstatus.SXL/UXL equal to the 32-bit encoding. RV64-only instructions (for example ADDW, LD, SD, AMO*.D, LR.D, SC.D) shall raise an illegal-instruction exception. | REF-002; DEC-101 | All | TEST-103 |
| REQ-XL-004 | The harts shall implement F without D (FLEN=32). Software shall use an ABI with single-precision hardware floating point (ilp32f). | DEC-102 | All | TEST-104 |
| REQ-XL-005 | The harts shall implement S-mode, U-mode and an Sv32 MMU with a 2-level page-table walk and 34-bit physical addresses. | REF-002; REF-003 build_config_pkg.sv:31-43, 200-202 | All | TEST-105 |
| REQ-XL-006 | The CVA6 AXI configuration shall stay at 64-bit address, 64-bit data, 4-bit ID and 64-bit user width, so the AXI records and every AXI port of the tile and cluster are unchanged. Core physical addresses shall appear on bits 33:0 with bits 63:34 zero. | DEC-103 | All | TEST-106 |
| REQ-XL-007 | The tile shall zero-extend each 30-bit cache-line address leaving the core to the 52-bit cluster width, and shall pass only bits 29:0 of each 52-bit line address entering the core. Bits 51:30 of every entering line address shall be zero; an assertion shall check it. | DEC-104 | All | TEST-107, SVA-101 |
| REQ-XL-008 | The tile shall pass bits 31:0 of i_boot_addr and i_hart_id to the core and zero-extend the 32-bit CMO virtual address and PC outputs to the 64-bit tile ports. Bits 63:32 of i_boot_addr shall be zero; an assertion shall check it. | DEC-104 | All | TEST-108, SVA-102 |
| REQ-XL-009 | The CCU, sharer directory, probe scheduler, transaction table, line locks, CMO controller, LLC, router, PMU and CSR blocks shall be reused without functional change. Their behavior shall match REF-001 with line addresses whose bits 51:30 are zero. | DEC-105 | All | TEST-109 |
| REQ-XL-010 | The AXI TOP port list, port widths and CSR workbook shall be identical to REF-001 Section 6.2 and the cluster CSR workbook. | DEC-105 | AXI TOP | TEST-110 |
| REQ-XL-011 | Every active entry of the shared address-region table (PARA_ADDR_REGION_*) shall satisfy base + size <= 2^34. The static executable regions of the configuration package shall satisfy the same bound. | REQ-XL-005 consequence | All | TEST-111 |
| REQ-XL-012 | The HPDcache shall operate with a 32-bit word (wordWidth=XLEN) and unchanged 16-byte lines and 64-bit memory data. Probe, dirty-owner writeback, flush and CMO results shall be identical in content and AXI beat count (two 64-bit beats per line) to REF-001. | REF-003 cva6_hpdcache_subsystem.sv:284-293 | All | TEST-112 |
| REQ-XL-013 | The 64-bit counters (mcycle, minstret, mhpmcounter) shall be readable through the RV32 high/low CSR pairs, and the cluster PMU shall receive the same per-hart event vector as in REF-001 (PerfCounterEn=1). | REF-002; DEC-102 | All | TEST-113 |
| REQ-XL-014 | The three timing profiles (PARA_TIMING_PROFILE 0, 1, 2) of REF-001 shall elaborate and pass lint for 2 and 4 harts with the RV32 configuration. | REF-001 Section 8.3 | All profiles | TEST-114 |

**Disposition of base requirements.** All base requirements apply unchanged except: base SYS-002 is replaced by REQ-XL-001; base FEAT-001 "64-bit XLEN" reads "32-bit XLEN"; base requirements that name 64-bit or 56-bit address widths apply with the widths of Section 9. No base requirement is removed.

### 3.2 Requirement change control

Any change to the RV32 configuration package, the AXI widths, the line width or the tile adapters requires a new revision of this document and of the traceability in Section 19. A change to a reused cluster block is made in REF-001 first and then inherited.

## 4. Features and configurations

| Configuration | Contents | Selection mechanism | Status |
|---|---|---|---|
| CFG-RV32-2 | Two RV32 harts, AXI TOP | RV32 filelist + PARA_CPU_NUM=2 | Implemented (task-start `rtl/rv32_profile/filelist_rv32.f`, pipeline `rtl/pipe_profile/filelist_pipe_rv32.f`); linted (TEST-114, 2026-12-02); directed simulation TC-01 to TC-10 and the pipeline suites pass (Section 15.5, report Part C); synthesized only as DC trial runs (report Parts B and F); not signed off |
| CFG-RV32-4 | Four RV32 harts, AXI TOP | RV32 filelist + PARA_CPU_NUM=4 | Implemented; linted (TEST-114); TC-01 to TC-10 and the sync tests pass with 4 harts; not synthesized; not signed off |
| CFG-AXI-2/4 (base) | 64-bit harts | Base filelist | Implemented (REF-001) |

The XLEN choice is a compile-time filelist choice, not a TOP parameter: CVA6 takes its configuration from the package `cva6_config_pkg`, and SystemVerilog cannot select a package by parameter. The RV32 filelist replaces only the configuration package file and adds the adapted tile source; every other file is shared with the 64-bit filelist.

## 5. Architecture

### 5.1 Overview and block responsibilities

| Block | RV32 status | Change |
|---|---|---|
| m_vlsit_riscv_cluster_axi_top, m_vlsit_riscv_cluster_core | Reused | None |
| m_vlsit_riscv_cpu_tile_array | Reused | None (instantiates the RV32 tile through the shared module name) |
| m_vlsit_riscv_cpu_tile | Modified | CVA6 built from the RV32 package; new line-address and virtual-address adapters (Section 14.3) |
| CVA6 core and HPDcache (modified sources) | Reused source, new configuration | No source change expected; widths follow XLEN/PLEN/VLEN |
| Coherence: coh_fabric, sharer_directory, coh_txn_table, probe_scheduler, coh_bank_arb, tile_coh_adapter, cache_line_locks, hpd_probe_engine | Reused | None; line addresses carry zero upper bits |
| Interconnect: axi_route, axi_mem_mux, axi_mmio, axi_dw_adapter | Reused | None; AXI stays 64-bit |
| LLC (m_vlsit_axi_llc), CMO arbiter/controller, PMU, fault record, CSR, AXI4-Lite bridge | Reused | None |

### 5.2 Block diagram

The cluster block diagram is that of REF-001 Section 5.2 ([cluster core connectivity](../specification/figures/post_a06/m_vlsit_riscv_cluster_core.svg)). The only internal change is inside each CPU tile:

![RV32 CPU tile with width adapters](figures/m_vlsit_riscv_cpu_tile_rv32.svg)

*Figure 5-1. RV32 CPU tile. The two adapters are new; the CVA6 instance takes the RV32 configuration package; the AXI record slicer and region decode are reused. Sources: [draw.io](figures/m_vlsit_riscv_cpu_tile_rv32.drawio), [JSON](figures/m_vlsit_riscv_cpu_tile_rv32.json).*

### 5.3 Transaction and dataflow

Every transaction flow of REF-001 Section 5.3 and 10.5 is unchanged: ownership request, directory lookup, two-phase probe, owner writeback of a 16-byte line as two 64-bit AXI beats, refill, CMO and MMIO. The only difference is the address content: a core physical address has 34 significant bits, so the line address has 30 significant bits and bits 51:30 are zero everywhere in the cluster.

### 5.4 Invariants

- I-X32-1: every line address in the cluster has bits 51:30 equal to zero.
- I-X32-2: every AXI address issued by a hart has bits 63:34 equal to zero.
- I-X32-3: AXI beat counts, IDs and ordering are identical to the 64-bit cluster for the same access.
- All invariants of REF-001 Section 5.4 hold.

### 5.5 Component provenance

Only `m_vlsit_riscv_cpu_tile` (MODIFY), `m_vlsit_riscv_hpd_probe_engine` (MODIFY, line-width parameter), `fpnew_divsqrt_th_64_multi` (MODIFY in an RV32 copy, operand NaN boxing, Section 14.5) and the RV32 configuration package (NEW, derived from the 64-bit package) are new for this profile. Provenance of every other component is as in REF-001 Section 5.5.

## 6. External interfaces and ports

### 6.1 Interface inventory

The interface inventory of REF-001 Section 6.1 applies without change: AXI4-Lite control, AXI4 MMIO, PULP AXI4 memory with AWATOP, boot address, per-hart interrupts, per-hart debug and the PMU/fatal interrupt outputs.

### 6.2 Complete AXI-profile port list

The port list is identical to REF-001 Section 6.2 (111 ports, same names, directions and widths). The meaning changes only as follows:

| Port | Direction | Width | Signal type | Clock domain | Meaning / function |
|---|---|---|---|---|---|
| i_boot_addr | Input | 64 | Data, static | CLK-CLUSTER | Bits 31:0 are the shared boot address; bits 63:32 shall be zero (REQ-XL-008). |
| o_axi_mem_awaddr | Output | 64 | Data, AXI address | CLK-CLUSTER | Bits 33:0 carry the physical address; bits 63:34 are zero. |
| o_axi_mem_araddr | Output | 64 | Data, AXI address | CLK-CLUSTER | Bits 33:0 carry the physical address; bits 63:34 are zero. |
| o_axi_mmio_awaddr | Output | 64 | Data, AXI address | CLK-CLUSTER | Bits 33:0 carry the physical address; bits 63:34 are zero. |
| o_axi_mmio_araddr | Output | 64 | Data, AXI address | CLK-CLUSTER | Bits 33:0 carry the physical address; bits 63:34 are zero. |

Every other port (AXI data, strobe, ID, AWATOP, responses, interrupts, debug, AXI4-Lite, PMU and fatal outputs) keeps the meaning of REF-001 Section 6.2. RV32 AMOs use only 4-byte AWATOP accesses.

### 6.3 Internal interface contracts

The tile-to-core interface changes width; the tile-to-cluster interface does not:

| Signal group | Core side (RV32) | Tile port (unchanged) | Adapter rule |
|---|---|---|---|
| Boot address, hart ID | 32 bits (VLEN, XLEN) | 64 bits | Pass bits 31:0; assert boot address bits 63:32 are zero |
| CMO request and entry virtual address, CMO PC | 32 bits (VLEN) | 64 bits | Zero-extend |
| CMO request and entry line address | 30 bits (PLEN-4) | 52 bits | Zero-extend |
| D-cache flush-ack line, coherence access/victim/own-request line, probe-response line | 30 bits | 52 bits | Zero-extend |
| Line locks (16 entries), probe-request line, probe-query line, grant line | 30 bits | 52 bits | Pass bits 29:0; assert bits 51:30 are zero |
| AXI request and response records | 470 / 210 bits | 470 / 210 bits | None (AxiUserWidth kept at 64) |

### 6.4 Interrupt and debug obligations

Unchanged from REF-001 Section 6.4. The irq_i mapping (bit 0 MEIP, bit 1 SEIP) is the same for RV32.

## 7. Clock, reset, and power

### 7.1 Clock domains

One synchronous cluster clock, as in REF-001 Section 7.1. The TOP has exactly one clock input, `i_clk_cluster`, and one reset input, `i_rst_n_cluster` (active low); every other TOP port is synchronous to `i_clk_cluster` (checked on `m_vlsit_riscv_cluster_axi_top.sv` of both RV32 filelists, 2026-12-02). CDC and RDC sign-off of the SoC crossings at these ports belongs to the SoC integration plan.

### 7.2 CDC and RDC

No new crossing. The adapters are combinational wiring inside the tile clock domain.

### 7.3 Reset domains and sequencing

Unchanged from REF-001 Section 7.3. i_boot_addr shall be stable and its bits 63:32 zero while reset is asserted and through reset release.

### 7.4 Power intent

Unchanged from REF-001 Section 7.4.

## 8. Parameters and elaboration configurations

### 8.1 TOP parameters

All TOP parameters, ranges and defaults are those of REF-001 Section 8.1, with one added bound:

| Parameter | RV32 rule |
|---|---|
| PARA_CPU_NUM | 2 or 4, default 4 (unchanged) |
| PARA_ADDR_REGION_BASE_*/SIZE_* | Every active region below 2^34 (REQ-XL-011). The default cacheable region 0x8000_0000, 1 GiB, satisfies it. |
| PARA_TIMING_PROFILE, PARA_COH_TXN_NUM, PARA_LLC_*, PARA_AXI_MEM_DATA_W, PARA_PMU_*, PARA_AXIL_BASE_ADDR | Unchanged |

### 8.2 CVA6 configuration package (complete)

The RV32 package is a copy of `rtl/common/modified/cva6/core/include/cv64a6_imafdc_sv39_hpdcache_wb_config_pkg.sv` with three localparam changes:

| Localparam | 64-bit package | RV32 package |
|---|---|---|
| CVA6ConfigXlen | 64 | 32 |
| CVA6ConfigRVD | 1 | 0 |
| CVA6ConfigDataUserWidth | CVA6ConfigXlen | 64 (fixed, no longer CVA6ConfigXlen) |

The table below lists every field of `cva6_cfg` as it resolves in each package. "Changed" marks a different value; "Pinned" marks a field whose value is kept but whose definition no longer follows XLEN. The cached and non-idempotent region fields are overridden at elaboration by `build_config_with_addr_regions` from the shared region table (REF-001 DEC-037); the executable region fields are not.

| Field | 64-bit value | RV32 value | Status | Reason |
|---|---|---|---|---|
| XLEN | 64 | 32 | Changed | Selects the 32-bit integer ISA (RV32). CVA6 derives PLEN=34, VLEN-based Sv32 and 2-level page walk from it. |
| VLEN | 64 | 32 | Changed | Virtual address width equals XLEN for Sv32. |
| FpgaEn | 0 | 0 | Same |  |
| FpgaAlteraEn | 0 | 0 | Same |  |
| TechnoCut | 0 | 0 | Same |  |
| SuperscalarEn | 0 | 0 | Same |  |
| ALUBypass | 0 | 0 | Same |  |
| NrCommitPorts | 2 | 2 | Same |  |
| AxiAddrWidth | 64 | 64 | Same |  |
| AxiDataWidth | 64 | 64 | Same |  |
| AxiIdWidth | 4 | 4 | Same |  |
| AxiUserWidth | 64 | 64 | Pinned | Kept at 64 instead of following XLEN so that the packed AXI request (470 bits) and response (210 bits) records sliced at fixed offsets in the tile do not move. AXI user is disabled (DataUserEn=0). |
| MemTidWidth | 4 | 4 | Same |  |
| NrLoadBufEntries | 8 | 8 | Same |  |
| RVF | 1 | 1 | Same |  |
| RVD | 1 | 0 | Changed | No CVA6 RV32 package in the repository (cv32a60x, cv32a65x, cv32a6_imac_sv32, cv32a6_imafc_sv32) enables D; FLEN becomes 32. Keeps the FPU in its upstream-proven RV32 form (ABI ilp32f). |
| XF16 | 0 | 0 | Same |  |
| XF16ALT | 0 | 0 | Same |  |
| XF8 | 0 | 0 | Same |  |
| RVA | 1 | 1 | Same |  |
| RVB | 1 | 1 | Same |  |
| ZKN | 1 | 1 | Same |  |
| RVV | 0 | 0 | Same |  |
| RVC | 1 | 1 | Same |  |
| RVH | 0 | 0 | Same |  |
| RVZCB | 1 | 1 | Same |  |
| RVZCMP | 0 | 0 | Same |  |
| RVZCMT | 0 | 0 | Same |  |
| XFVec | 0 | 0 | Same |  |
| CvxifEn | 0 | 0 | Same |  |
| CoproType | config_pkg::COPRO_NONE | config_pkg::COPRO_NONE | Same |  |
| RVZiCond | 1 | 1 | Same |  |
| RVZiCbom | 1 | 1 | Same |  |
| RVZicntr | 1 | 1 | Same |  |
| RVZihpm | 1 | 1 | Same |  |
| NrScoreboardEntries | 8 | 8 | Same |  |
| PerfCounterEn | 1 | 1 | Same |  |
| MmuPresent | 1 | 1 | Same |  |
| RVS | 1 | 1 | Same |  |
| RVU | 1 | 1 | Same |  |
| SoftwareInterruptEn | 1 | 1 | Same |  |
| HaltAddress | 64'h800 | 64'h800 | Same |  |
| ExceptionAddress | 64'h808 | 64'h808 | Same |  |
| RASDepth | 2 | 2 | Same |  |
| BTBEntries | 32 | 32 | Same |  |
| BPType | config_pkg::BHT | config_pkg::BHT | Same |  |
| BHTEntries | 128 | 128 | Same |  |
| BHTHist | 3 | 3 | Same |  |
| DmBaseAddress | 64'h0 | 64'h0 | Same |  |
| TvalEn | 1 | 1 | Same |  |
| DirectVecOnly | 0 | 0 | Same |  |
| NrPMPEntries | 8 | 8 | Same |  |
| PMPCfgRstVal | {64{64'h0}} | {64{64'h0}} | Same |  |
| PMPAddrRstVal | {64{64'h0}} | {64{64'h0}} | Same |  |
| PMPEntryReadOnly | 64'd0 | 64'd0 | Same |  |
| PMPNapotEn | 1 | 1 | Same |  |
| NOCType | config_pkg::NOC_TYPE_AXI4_ATOP | config_pkg::NOC_TYPE_AXI4_ATOP | Same |  |
| NrNonIdempotentRules | 2 | 2 | Same |  |
| NonIdempotentAddrBase | 1024'({64'b0, 64'b0}) | 1024'({64'b0, 64'b0}) | Same |  |
| NonIdempotentLength | 1024'({64'b0, 64'b0}) | 1024'({64'b0, 64'b0}) | Same |  |
| NrExecuteRegionRules | 3 | 3 | Same |  |
| ExecuteRegionAddrBase | 1024'({64'h8000_0000, 64'h1_0000, 64'h0}) | 1024'({64'h8000_0000, 64'h1_0000, 64'h0}) | Same |  |
| ExecuteRegionLength | 1024'({64'h40000000, 64'h10000, 64'h1000}) | 1024'({64'h40000000, 64'h10000, 64'h1000}) | Same |  |
| NrCachedRegionRules | 1 | 1 | Same |  |
| CachedRegionAddrBase | 1024'({64'h8000_0000}) | 1024'({64'h8000_0000}) | Same |  |
| CachedRegionLength | 1024'({64'h40000000}) | 1024'({64'h40000000}) | Same |  |
| MaxOutstandingStores | 7 | 7 | Same |  |
| DebugEn | 1 | 1 | Same |  |
| Sdtrig | 0 | 1 | Changed | Four hardware triggers for an external debugger (030_RISCV_Debug TBD-005). |
| SdtrigMcontrol6 | 0 | 1 | Changed | Trigger type 6 (address match). |
| SdtrigMcontrol6ExecAddr | 0 | 1 | Changed | Hardware breakpoint. |
| SdtrigMcontrol6ExecData | 0 | 0 | Same |  |
| SdtrigMcontrol6Store | 0 | 1 | Changed | Watchpoint on the store address; no data match. |
| SdtrigMcontrol6LoadAddr | 0 | 1 | Changed | Watchpoint on the load address. |
| SdtrigMcontrol6LoadData | 0 | 0 | Same |  |
| SdtrigIcount | 0 | 0 | Same |  |
| SdtrigEtrigger | 0 | 0 | Same |  |
| SdtrigItrigger | 0 | 0 | Same |  |
| SdtrigNrTriggers | 4 | 4 | Same |  |
| SdtrigTriggerChaining | 0 | 0 | Same |  |
| SdtrigSupportedActions | 2'b01 | 2'b11 | Changed | Action 0 (breakpoint exception) and action 1 (enter Debug Mode, dcsr.cause 2; needs dmode = 1). |
| SdtrigSupportedMatch | 10'b00_0000_0001 | 10'b00_0000_0001 | Same |  |
| SdtrigSupportTextra | 0 | 0 | Same |  |
| AxiBurstWriteEn | 0 | 0 | Same |  |
| IcacheByteSize | 16384 | 16384 | Same |  |
| IcacheSetAssoc | 4 | 4 | Same |  |
| IcacheLineWidth | 128 | 128 | Same |  |
| DCacheType | config_pkg::HPDCACHE_WB | config_pkg::HPDCACHE_WB | Same |  |
| DcacheByteSize | 32768 | 32768 | Same |  |
| DcacheSetAssoc | 8 | 8 | Same |  |
| DcacheLineWidth | 128 | 128 | Same |  |
| DcacheFlushOnFence | 1'b0 | 1'b0 | Same |  |
| DcacheFlushOnFenceI | 1'b1 | 1'b1 | Same |  |
| DcacheInvalidateOnFlush | 1'b0 | 1'b0 | Same |  |
| DcacheEccEnable | 0 | 0 | Same |  |
| DcacheEccScrubberEnable | 0 | 0 | Same |  |
| DataUserEn | 0 | 0 | Same |  |
| WtDcacheWbufDepth | 7 | 7 | Same |  |
| FetchUserWidth | 64 | 32 | Changed | Follows XLEN as in the source package; fetch user is disabled (FetchUserEn=0) and is not part of the AXI record. |
| FetchUserEn | 0 | 0 | Same |  |
| InstrTlbEntries | 16 | 16 | Same |  |
| DataTlbEntries | 16 | 16 | Same |  |
| UseSharedTlb | 0 | 0 | Same |  |
| SvnapotEn | 0 | 0 | Same |  |
| SharedTlbDepth | 64 | 64 | Same |  |
| NrLoadPipeRegs | 1 | 1 | Same |  |
| NrStorePipeRegs | 0 | 0 | Same |  |
| DcacheIdWidth | 3 | 3 | Same |  |

### 8.3 Derived widths

CVA6 derives the following values from XLEN in `build_config_pkg.sv`; they are listed so that every width in the profile is explicit.

| Derived value | 64-bit | RV32 | Source |
|---|---|---|---|
| PLEN (physical address) | 56 | 34 | build_config_pkg.sv:38 |
| GPLEN | 41 | 34 | build_config_pkg.sv:39 |
| Virtual-memory mode | Sv39 | Sv32 | build_config_pkg.sv:200-202 |
| VPN length / page-table levels | 27 / 3 | 20 / 2 | build_config_pkg.sv:31-32 |
| ASID_WIDTH (as implemented by CVA6) | 16 | 1 | build_config_pkg.sv:43 |
| FLEN | 64 | 32 | build_config_pkg.sv:10 (RVD=0) |
| I-cache index / tag width | 12 / 44 | 12 / 22 | ICACHE_TAG_WIDTH = PLEN - 12 (16 KiB, 4-way) |
| D-cache index / tag width | 12 / 44 | 12 / 22 | DCACHE_TAG_WIDTH = PLEN - 12 (32 KiB, 8-way) |
| HPDcache word width | 64 | 32 | cva6_hpdcache_subsystem.sv:285 |
| HPDcache data ways per RAM word | 2 | 4 | min(8, 128/XLEN), cva6_hpdcache_subsystem.sv:293 |
| Core cache-line address (PLEN-4) | 52 | 30 | cva6.sv ports |
| Cluster cache-line address | 52 | 52 (bits 51:30 zero) | REQ-XL-007 |
| AXI address / data / ID / user | 64 / 64 / 4 / 64 | 64 / 64 / 4 / 64 | REQ-XL-006 |

### 8.4 Timing options of the pipeline build

The pipeline build `rtl/pipe_profile` (filelist `rtl/pipe_profile/filelist_pipe_rv32.f`) adds compile-time options that shorten the long paths found in the 32-bit synthesis runs (`project_support/reports/RV32_TIMING_REPORT.md` (Part A)). Every option defaults to 0, and with all options at 0 the pipeline build behaves exactly like `rtl/rv32_profile`. The options are orthogonal to `PARA_TIMING_PROFILE` (REF-001 Section 8.3), which cuts the cluster boundary, the PMU and the reset release; the options of this section act inside the CPU tile, the coherence fabric, the sharer directory and at the LLC read port.

#### 8.4.1 Parameters

| TOP parameter | Values | Carried as | Meaning |
|---|---|---|---|
| `PARA_TIMING_PIPE` | 0 = `PIPE_NONE`, 1 = `PIPE_SAFE`, 2 = `PIPE_PMP`, 3 = `PIPE_FULL`; cumulative | `VlsitPipe` in CVA6; `PARA_TIMING_PIPE` in the coherence modules | 1: S2, S3, S5; 2: adds S4; 3: adds S7, S8, S11 |
| `PARA_TIMING_G2` | 0 or 1 | `VlsitG2` in CVA6 | registered result of the scalar crypto (Zkn) unit |
| `PARA_TIMING_G3` | 0 or 1 | `PARA_TIMING_G3` in the coherence modules | request stages for the directory update and cancel |
| `PARA_TIMING_G4` | 0 or 1 | `VlsitG4` in CVA6, `mult`, `multiplier` | two-stage integer multiplier (XLEN = 32 only; elaboration error otherwise) |
| `PARA_TIMING_G5` | 0 or 1 | `VlsitG5` in CVA6, `aes` | table form of the AES S-box |
| `PARA_TIMING_G6` | 0 or 1 | `PARA_TIMING_G6` in the CPU tile array, the coherence tile array and the fabric | registered victim-line match matrix in the coherence fabric |
| `PARA_TIMING_G7` | 0 or 1 | used in `m_vlsit_riscv_cluster_core.sv` | fall-through register on the LLC read-data channel |
| `PARA_TIMING_G10` | 0 or 1 | `VlsitG10` in CVA6, `csr_regfile` | retired-instruction counter with a registered increment and an exact view |
| `PARA_TIMING_G12` | 0 or 1 | `VlsitG12` in CVA6, `issue_stage`, `issue_read_operands`, `scoreboard`, `ex_stage` | one-level write-back forwarding, scoreboard payload written without the mispredict flush, no operand silencing of the one-cycle units |
| `PARA_TIMING_G11D` | 0 or 1 | `VlsitG11d` in CVA6, `csr_regfile`, `ex_stage`, `load_store_unit`, `cva6_mmu`, `cva6_tlb` (data TLB), `pmp_data_if` | PMP result of loads and stores cached per page (Section 8.4.13) |
| `PARA_TIMING_G11D_ID_ENTRIES` | 1, 2, 4 (default), 8 | `VlsitG11dIdEntries` in `cva6_mmu` | identity entries of the G11d page cache (untranslated loads and stores) |
| `PARA_TIMING_G11D_SUB_ENTRIES` | 1, 2 (default), 4 | `VlsitG11dSubEntries` in `cva6_mmu` | sub-page entries of the G11d page cache (4 KiB pages inside a DTLB page that a PMP boundary splits) |
| `PARA_TIMING_G11F` | 0 or 1; 1 requires `PARA_TIMING_G11D` = 1 | `VlsitG11f` in CVA6, `ex_stage`, `load_store_unit`, `cva6_mmu`, `cva6_tlb` (instruction TLB), `pmp_data_if` | PMP and execute-region result of instruction fetches cached per page (Section 8.4.14) |
| `PARA_TIMING_G11F_ID_ENTRIES` | 1, 2 (default), 4 | `VlsitG11fIdEntries` in `cva6_mmu` | identity entries of the fetch page cache (fetches without translation) |
| `PARA_TIMING_G11F_SUB_ENTRIES` | 1 (default), 2 | `VlsitG11fSubEntries` in `cva6_mmu` | sub-page entries of the fetch page cache (4 KiB pages inside an ITLB page that a PMP boundary splits) |
| `PARA_TIMING_G14A` | 0 or 1 | `PARA_TIMING_G14A` in the CPU tile array, coherence tile array, fabric and sharer directory | synchronous directory array read with the lookup set only; read stage loads when its slot is free (Section 8.4.19) |
| `PARA_TIMING_G17` | 0 or 1 | `VlsitG17` in CVA6, `issue_stage`, `scoreboard` | write-back result registered per port, entry written one clock later, exact result view (Section 8.4.20) |
| `PARA_TIMING_G18` | 0 or 1 | `VlsitG18` in CVA6, `ex_stage`, `load_store_unit`, `cva6_mmu`, `cva6_tlb` (data TLB) | no LSU operand silencing; sum-addressed DTLB (and G11d) compare on the two addends of the address (Section 8.4.21) |
| `PARA_TIMING_G19` | 0 or 1 | `VlsitG19` in CVA6, `issue_stage`, `issue_read_operands` | register-file write ports registered one clock, exact read view (Section 8.4.22) |
| `PARA_TIMING_G24` | 0 or 1; 1 requires `PARA_TIMING_PIPE` >= 2 | `VlsitG24` in CVA6, `csr_regfile` (`pmp_wr`), `ex_stage`, `load_store_unit`, `cva6_mmu`, pipeline copy of `cva6_ptw` | PMP check of the page-table walker with the precomputed NAPOT mask, registered one clock before use, replay after a PMP CSR write (Section 8.4.23) |
| `PARA_TIMING_G25` | 0 or 1; 1 requires `PARA_TIMING_PIPE` >= 2, `PARA_TIMING_G11D` = 1 and `PARA_TIMING_G11F` = 1 | `VlsitG25` in CVA6, `csr_regfile`, `cva6_mmu`, `cva6_ptw` | NAPOT mask/base cache computed from `pmpaddr_q` (one clock after the write) (Section 8.4.24) |
| `PARA_TIMING_G15` | 0 or 1 | `VlsitG15` in CVA6, the HPDcache subsystem and wrapper, `hpdcache` (both copies), `hpdcache_ctrl`, `hpdcache_flush` | per-way victim lock match and flush check from registered state with a late acknowledge to the replay table (Section 8.4.25) |
| `PARA_TIMING_G16` | 0 or 1; 1 requires an FP32-only FPU | `VlsitG16` in CVA6, `ex_stage`, `fpu_wrap` | FPnew `DivSqrtSel = TH32` (E906 FP32 radix-4 divide/square root) instead of `THMULTI` (Section 8.4.26) |
| `PARA_TIMING_G20` | 0 or 1; 1 requires `PARA_TIMING_PIPE` = 3 | `VlsitG20` in CVA6, `csr_regfile`, `perf_counters`; with `PARA_TIMING_PROFILE` = 2 also `VlsitG20Pmu` / `PARA_TIMING_G20_PMU` in `perf_counters`, the coherence fabric and `m_vlsit_riscv_pmu` (derived in the cluster core) | counters as two halves with a registered carry and an exact view; event register before the HPM selector; PMU source register at the source (Section 8.4.27) |
| `PARA_TIMING_G23` | 0 or 1 | `VlsitG23` in `m_vlsit_axi_llc`, `axi_llc_reg_wrap`, `axi_llc_top`, `axi_llc_hit_miss`, `axi_llc_tag_store` | tag-store blocking from the look-ahead index; registers on refill->merge (spill), the miss path and AW/AR (fall-through) (Section 8.4.28) |
| `PARA_TIMING_G23R` | 0 or 1; 1 requires `PARA_TIMING_G7` = 1 | cluster core (type of the G7 register) | the G7 register on the LLC R channel becomes a `spill_register` (Section 8.4.28) |
| `PARA_TIMING_G8B` | 0 or 1 | `VlsitG8b` in CVA6, the HPDcache subsystem and wrapper, `hpdcache` (both copies), `hpdcache_ctrl` | probe admission flag; probe busy without the stage-0 accept; stage 0 blocked in the admission clock (Section 8.4.29) |
| `PARA_LRSC_HOLD_CYCLES` | 0, or 16 to 255; default 64 | `VlsitLrscHold` in CVA6, `LrscHoldCycles` in the HPDcache subsystem, wrapper, `hpdcache` and `hpdcache_ctrl` | not a timing option: cycles a line stays held from coherence probes after an LR (LR/SC forward progress; main HDS Section 14.10, DEC-050) |

The TOP rejects out-of-range values with `$error` (`m_vlsit_riscv_cluster_axi_top.sv`, `gen_bad_pipe`, `gen_bad_g2` to `gen_bad_g7`, `gen_bad_g10`, `gen_bad_g12`, `gen_bad_g11d`, `gen_bad_g11d_id`, `gen_bad_g11d_sub`, `gen_bad_g11f`, `gen_bad_g11f_id`, `gen_bad_g11f_sub`, `gen_bad_g14a`, `gen_bad_g17`, `gen_bad_g18`, `gen_bad_g19`, `gen_bad_g24`, `gen_bad_g25`, `gen_bad_g15`, `gen_bad_g16`, `gen_bad_g20`, `gen_bad_g23`, `gen_bad_g23r` (requires G7), `gen_bad_g8b`, `gen_bad_lrsc_hold`; `hpdcache_ctrl` adds `gen_bad_g15` and `gen_bad_g8b`, `axi_llc_top` and `axi_llc_tag_store` add `gen_bad_g23`, `fpu_wrap` adds `gen_bad_g16` (FP32-only); `perf_counters` and `m_vlsit_riscv_pmu` add `gen_bad_g20`; `cva6_ptw` adds `gen_bad_g24`, `csr_regfile` adds `gen_bad_g24_g25` and `gen_bad_g25_dep`; `cva6_tlb` adds `gen_bad_g18` and `issue_read_operands` `gen_bad_g19_fpga`; `cva6_mmu` adds `gen_bad_g11d_param`, `gen_bad_g11f_param`, `gen_bad_g11d_cfg` (Sv32, no hypervisor, no Svnapot) and `gen_bad_g11f_without_g11d`). For synthesis, the flow passes the values in the elaboration parameter string, for example `PARA_CPU_NUM=2,PARA_TIMING_PROFILE=2,PARA_TIMING_PIPE=2,PARA_TIMING_G2=1,PARA_TIMING_G4=1,PARA_TIMING_G5=1`, and reads `rtl/pipe_profile/filelist_pipe_rv32.f`.

#### 8.4.2 Option summary

The share column is the part of the endpoints that violate at 600 MHz without margin in the profile-2 synthesis run (6,955 endpoints) whose measured path passes through the logic that the option cuts. It is a target, not a measured result: the timing effect of every option still needs a synthesis run.

| Item | Enabled by | Block and file | Change | Target paths (share) | Latency and performance cost (measured) | Verification |
|---|---|---|---|---|---|---|
| S2 | PIPE >= 1 | FPU, `fpu_wrap.sv` | one more FPnew output stage: FP32 compute 2 -> 3, conversion 2 -> 3 | FMA `inp_pipe_op_q -> mid_pipe_sum_q` (2.2 %) | +1 cycle per FP operation (FP-LAT +16 over 16, CVT-LAT +16 over 8 pairs) | simulated |
| S3 | PIPE >= 1 | sharer directory, `m_vlsit_riscv_sharer_directory.sv` | elastic lookup request register per bank | fabric -> directory (with G3: 16.2 %) | LD-LAT 0 to +3 cycles over eight misses (accepted range 0 to +16) | simulated |
| S5 | PIPE >= 1 | cluster TOP, `m_vlsit_riscv_cluster_axi_top.sv` | two-entry spill register on AXI4-Lite B and R | `i_axil_bready` -> CSR FIFO (0.5 %) | +1 cycle per AXI4-Lite response | not simulated (no AXI4-Lite master in the testbench) |
| S4 | PIPE >= 2 | CSR file and PMP, `csr_regfile.sv`, `pmp*.sv` | NAPOT mask and base computed on the `pmpaddr` write and registered; used by the data and fetch checks (`pmp_data_if`) and by G11d/G11f, **not** by the page-table walker (its PMP check uses the cache only with G24) | `pmpaddr_q` -> data and fetch PMP checks, part of the frontend paths | none | simulated (PMP-NAPOT) |
| S7 | PIPE 3 | TLB, `cva6_tlb.sv` | per-entry ASID-match flag from the next ASID and the entry fill | no path in the 32-bit data | none | simulated (ASID-SW, ASID-BACK) |
| S8 | PIPE 3, asynchronous directory read only | sharer directory | PLRU update of a lookup hit applied one clock later | directory PLRU (profiles 0 and 1) | none | simulated |
| S11 | PIPE 3 | performance counters, `perf_counters.sv` | event inputs registered before counting | no path in the 32-bit data | events counted one clock later | not simulated |
| G2 | `PARA_TIMING_G2` | execute stage, `ex_stage.sv` | AES/SHA result registered, written back one clock later; `flu_ready_o` low while the unit computes | AES -> write-back -> scoreboard and forwarding (11.0 %) | Zkn only: +1 cycle for a dependent consumer, one issue bubble per instruction (AES-LAT +16 over 16) | simulated |
| G3 | `PARA_TIMING_G3` | sharer directory | elastic update and cancel request registers per bank | fabric -> directory, update and cancel side | none measured (LD-LAT +0) | simulated |
| G4 | `PARA_TIMING_G4` | multiplier, `multiplier.sv`, `mult.sv`, `ex_stage.sv` | four 17 x 17 products in stage 1, sum in stage 2; `flu_ready_o` low while stage 1 holds a multiplication | `fu_data_q -> mult_result_q` (2.5 %) | dependent MUL +1 cycle (MUL-LAT +16 over 16); one more issue bubble after each MUL (MUL-STREAM +16 over 16) | simulated |
| G5 | `PARA_TIMING_G5` | crypto unit, `aes.sv` | table S-box (16 rows of 128 bits) instead of the bitsliced circuit for the RV32 instructions | AES S-box (part of the 11.0 % of G2) | none (same latency and results) | simulated (SBOX-ALL) |
| G6 | `PARA_TIMING_G6` | coherence fabric, `m_vlsit_riscv_coh_fabric.sv` | victim-line compares moved to the write side into a registered 8 x 8 match matrix | `reg_ctx_victim_line`, `reg_ctx_pa_line` -> busy -> allocation and FSM (0.3 %) | none (cycle-exact; every cycle count equal) | simulated (VIC-BUSY, invariant probe) |
| G10 | `PARA_TIMING_G10` | CSR file, `csr_regfile.sv` | instret takes `instret_q + inc_q` (registered increment); CSR reads and RVFI use this exact view | commit decision + 64-bit addition into `instret_q` (96 endpoints) | none (values read by software identical in every clock) | simulated (G10-EQ, CNT-RW) |
| G12 | `PARA_TIMING_G12` | issue and execute stages, `issue_read_operands.sv`, `scoreboard.sv`, `ex_stage.sv` | write-back data enters the operand registers through one AND-OR level; scoreboard payload enable without the branch flush; no operand silencing | ALU -> operand register loop (39 cells), branch -> scoreboard (48 cells), write-back -> forwarding (369 reported endpoints) | none (cycle-exact; every cycle count equal) | simulated (G12-EQ, FWD-ALL) |
| G11d | `PARA_TIMING_G11D` | MMU and PMP data interface, `cva6_mmu.sv`, `cva6_tlb.sv`, `pmp_data_if.sv`; flush from `csr_regfile.sv` | PMP decision of a load or store taken in clock 1 from cached page summaries (DTLB bits, page cache, exact-access entry) and registered; clock 2 only selects the access fault | `lsu_vaddr_q` / `pmpaddr_q` -> PMP check -> access fault -> HPDcache tag/kill and load pipeline (119 + 52 endpoints, 14 to 28 cells of PMP logic) | DTLB refill +2 cycles; first access to a page without a cached result about +5; new word of a 4 KiB page split by a PMP boundary about +4; cached accesses 0 (Section 8.4.13) | simulated (G11D-EQ, G11D-COV, PMP-PAGE, PMP-MMODE, PMP-FLUSH) |
| G11f | `PARA_TIMING_G11F` (with G11d) | MMU instruction interface and PMP data interface, `cva6_mmu.sv`, `cva6_tlb.sv`, `pmp_data_if.sv` | X decision of a fetch (PMP X and execute region) taken from cached summaries (ITLB bits, fetch page cache, line and exact entries) looked up with the I-cache `vaddr_q` in parallel with the ITLB; `fetch_valid` low until it is available | `i_itlb_tags_q` and `vaddr_q` -> PMP and PMA -> fetch exception -> I-cache valid and `npc_q` (31 + 25 endpoints, 14 to 16 cells) | ITLB refill +2 cycles; new code page (untranslated, or in a split superpage) about +4; new line or granule of code split by a PMP bound about +4 / +3; cached fetches 0 (Section 8.4.14) | simulated (G11F-EQ, G11F-COV, PMP-FETCH) |
| G14a | `PARA_TIMING_G14A` | sharer directory, `m_vlsit_riscv_sharer_directory.sv` | read address of the synchronous array = lookup set (no write decision); read-stage registers load when the read slot is free | fabric FSM / update arbitration -> RAM address -> `reg_read_entry` (799 endpoints, 39 cells after G3) | none (cycle-exact) | simulated (G14A-EQ, identical traces) |
| G17 | `PARA_TIMING_G17` | scoreboard, `scoreboard.sv` | write-back result registered per port (`wbq`) and written into the entry one clock later; forwarding and commit read `result_view` | execution unit -> `wbdata` -> entry select and enable of `sbe.result` (512 endpoints) | none (cycle-exact) | simulated (G17-EQ, identical traces) |
| G18 | `PARA_TIMING_G18` | execute stage, LSU, MMU, data TLB | no LSU operand silencing; the DTLB compares its tags with the two addends of the address (sum-addressed), so the address adder leaves the lookup path | `fu_data_q` -> adder -> DTLB -> hit -> load/store FSM -> bypass FIFO enable (336 + 48 + 16 endpoints, up to 34 cells) | none (cycle-exact) | simulated (G18-EQ, identical traces) |
| G19 | `PARA_TIMING_G19` | issue stage, `issue_read_operands.sv` | register-file write ports registered (`wq`), written one clock later; read ports return the exact view | commit decision -> write decode -> write enable of every register word (87 endpoints) | none (cycle-exact) | simulated (G19-EQ, identical traces) |
| G24 | `PARA_TIMING_G24` | page-table walker (pipeline copy `cva6_ptw.sv`), CSR file | walker PMP check with the cached NAPOT mask; result registered (`allow_q`) one clock before `PTE_LOOKUP` uses it; replay of a response while the result is not exact | `pmpaddr_q` -> walker PMP -> TLB entry fill (1,899 endpoints at 800 MHz TT) | none, except at most two clocks for a PTE response within two clocks after a PMP CSR write | simulated (G24-EQ, PTW-PMP, PTW-PMP-WR) |
| G15 | `PARA_TIMING_G15` | HPDcache controller, flush unit, replay table | victim lock matched per way in parallel with the victim selection; flush check from registered state, replay-table flush dependency also cleared by the registered acknowledge | victim LFSR -> lock compare -> stage-1 decision -> replay table (about 140 endpoints); memory write response -> flush check -> uncached unit (111 endpoints) | none measured (cycle-exact for G15a; G15b only when a request meets the acknowledge clock of its line's write-back, not reached in the regression) | simulated (G15-EQ, FLUSH-UC, identical traces) |
| G16 | `PARA_TIMING_G16` | FPU, `fpu_wrap.sv` | E906 FP32 divide/square-root unit (radix-4, TH32) instead of the C910 unit (radix-16, THMULTI) | divide/square-root iteration (308 endpoints) | FDIV.S/FSQRT.S chain of 16 with general operands +67 clocks (about +4 per operation); with trivial operands (x / 1.0, sqrt(1.0)) 39 clocks fewer | simulated (FDIV-RAND, FDIV-LAT, TC-03) |
| G20 | `PARA_TIMING_G20` | `csr_regfile.sv`, `perf_counters.sv`, coherence fabric, PMU | `mcycle`, `mhpmcounter3..8` and (with G10) `minstret` as two 32-bit halves with a registered carry (and a registered increment), read through an exact view; raw events and selectors registered before the HPM selector (PIPE_FULL); with TP2 the CVA6 events and the CCU counts registered at the source instead of the PMU | counter self-loops (16 endpoints at 800 MHz TT); event register (12) and PMU sample (7) | none (every value read and every PMU count identical) | simulated (G20-EQ, G20B-EQ, HPM-RW, CNT-RW, TC-11, traces) |
| G25 | `PARA_TIMING_G25` | CSR file, `csr_regfile.sv` | NAPOT cache computed from `pmpaddr_q` instead of `pmpaddr_next` | commit -> CSR write -> `lzc` -> NAPOT cache (669 endpoints at 800 MHz TT) | none (with G11d and G11f) | simulated (G25-EQ, G25-USE) |
| G23 | `PARA_TIMING_G23` | LLC (`axi_llc_top`, `axi_llc_hit_miss`, `axi_llc_tag_store`) | tag-store `request_blocked` from the look-ahead index; `spill_register` refill->merge; `fall_through_register` on the miss path and on AW/AR | descriptor and spill registers, bloom, miss and AW/AR in-flight counters (about 390 endpoints at 800 MHz TT) | +1 clock per LLC miss (refill); none when the fall-through registers are empty; regression of 36 tests +2.2 % cycles, SYNC-LLC +1.0 % (cold-start tests; report C.29.11) | simulated (G23A-EQ, LLC-ORD, LLC-MIX, SYNC-LLC) |
| G23R | `PARA_TIMING_G23R` | cluster core | the G7 register on LLC R becomes a `spill_register` | LLC R in-flight counters (58 endpoints) | +1 clock on every LLC read response; measured only together with G7, G23 and G8b | simulated (LLC-ORD, LD-LAT) |
| G8b | `PARA_TIMING_G8B` | HPDcache controller | probe admission flag; busy from registered terms; stage 0 blocked in the admission clock | LSU -> stage-0 accept -> probe busy -> line locks, probe engine, scheduler (52 endpoints) | +1 clock per probe admission, one core clock lost per admission; regression without PRB-RACE +0.6 % cycles, SYNC-LLC +1.5 %, PRB-RACE (worst-case probe contention) +28 % | simulated (G8B-EQ, PRB-RACE, DIR-PING, SYNC tests) |
| G7 | `PARA_TIMING_G7` | cluster core, `m_vlsit_riscv_cluster_core.sv` | `fall_through_register` on the LLC R channel; RREADY to the LLC from a flip-flop | LLC R -> HPDcache -> RREADY -> LLC in-flight counters (2.0 %) | none (no added cycle; every cycle count equal) | simulated (beat scoreboard, stand-alone stall test) |

Verification of every simulated item: lint 0 warnings and 0 errors, and the regression of `verification/pipe_profile` (TC-01 to TC-10, PMP-NAPOT, ASID-SW, Zkn, multiplier, S-box and directory tests, latency tests) on profiles 0 and 2 with PIPE 0 and 3 and the option combinations listed in `project_support/reports/RV32_TIMING_REPORT.md` sections C.9, C.12, C.13, C.15, C.16, C.17, C.19, C.20 and C.21.

#### 8.4.3 Where the options act

![Where each timing option acts in the CPU tile and the cluster](figures/timing_options/overview.svg)

**Figure 8.4-A.** The S-items and the G options on the CPU tile and the cluster. The AES and multiplier results reach the issue stage through the fixed-latency write-back multiplexer, the scoreboard and the operand forwarding, which is why G2 and G4 also act on the issue handshake (`flu_ready_o`).

#### 8.4.4 S4: PMP mask precompute

![S4 before and after](figures/timing_options/s4_pmp.svg)

**Figure 8.4-B.** The NAPOT decode (trailing-ones count, mask and base) moves from the PMP check to the clock edge that writes `pmpaddr`. `mask_q` and `base_q` are written at the same edge as `pmpaddr_q`, so there is no window in which a check uses a stale mask. TOR and NA4 entries keep their compare. This is the largest single target: the measured path from `pmpaddr_q` through the page-table walker's PMP check into the TLB entries had 37 logic levels.

#### 8.4.5 S3, G3 and S8: directory request stages

![Directory request stages](figures/timing_options/dir_stages.svg)

**Figure 8.4-C.** S3 registers the lookup request; G3 registers the update and the cancel request. Each stage is one entry per bank and elastic (`o_*_ready = ~stage_valid | w_in_*_ready`), so the ready returned to the fabric no longer depends on the fabric's own valid, which also breaks the fabric -> directory -> fabric loop through the bank arbiter. The set stays reserved from the lookup until the staged update or cancel is applied (`reg_dir_resv_valid`), so a lookup of that set waits and cannot read the state being changed; lookups of other sets are independent. S8 applies the PLRU update of a lookup hit one clock later; it is only active with the asynchronous directory read (profiles 0 and 1). The directory-internal logic (set reservation, round-robin arbitration, way compare, about 31 to 36 cells) remains; the expected directory path after S3 and G3 is about 1.45 to 1.55 ns [estimate].

#### 8.4.6 G2: registered crypto result

![G2 registered crypto result](figures/timing_options/g2_aes.svg)

**Figure 8.4-D.** Without G2 the AES or SHA result goes from the unit through the fixed-latency multiplexer into the scoreboard and back into the operand registers in one clock. With G2 the result and its transaction id are registered at the end of the execute clock and presented on the write-back port one clock later, the slot that the multiplier result already uses. During the execute clock `flu_ready_o` is low, so the issue stage acknowledges no ALU, branch, CSR, AES or multiplier instruction whose result would land in that slot. A flush clears the pending result; a simulation-only check reports any collision on the write-back port. The issue stage, the scoreboard and the decoder are unchanged.

#### 8.4.7 G4: two-stage multiplier

![G4 two-stage multiplier](figures/timing_options/g4_mul.svg)

**Figure 8.4-E.** The 33 x 33 signed product is split as A = Ah * 2^16 + Al and B = Bh * 2^16 + Bl, with Al = {0, a[15:0]} and Ah = {sign_a & a[31], a[31:16]} (17-bit signed, the same for B). Stage 1 registers the four 17 x 17 products; stage 2 computes pp0 + ((pp1 + pp2) << 16) + (pp3 << 32) into the existing `mult_result_q`, whose low or high half the result multiplexer selects as before. The carry-less products (CLMUL, CLMULH, CLMULR) keep their logic and get one delay register. The cut is explicit because the synthesis runs show that retiming did not balance the existing FMA pipeline. `mult_pending` (stage-1 valid) lowers `flu_ready_o` for one clock, so no other fixed-latency result lands in the multiplier's write-back clock; this is what the earlier single-register attempt (S6, dropped on 2026-11-28) lacked, and its missing protection let an ALU result overwrite a multiplication result. Expected stage delay about 1.0 to 1.1 ns against 1.49 ns [estimate].

#### 8.4.8 G5: table S-box

![G5 table S-box](figures/timing_options/g5_sbox.svg)

**Figure 8.4-F.** The bitsliced S-box of `aes_pkg` (top linear layer, GF inversion, bottom linear layer) is replaced, for the RV32 AES instructions, by the table form used in the VLSIT AES-128/256 core: the high nibble selects one of 16 rows of 128-bit FIPS 197 constants and the low nibble selects the byte. A relative gate-level comparison gave a depth of 13 for the forward plus inverse pair, against 18 for the bitsliced circuit and 28 for the composite-field circuit of the VLSIT single AES-128 core, at about 800 more gates per hart. The measured AES path shows about ten XOR2/XNOR2 cells of 0.085 to 0.107 ns each in the linear layers, which the table form avoids. Latency and results are unchanged. G2 and G5 together target the whole AES path: expected about 1.15 to 1.25 ns against 1.66 to 1.72 ns [estimate].

#### 8.4.9 G6: registered victim-line match

![G6 registered victim-line match matrix](figures/timing_options/g6_vbmatch.svg)

**Figure 8.4-H.** A context of the coherence fabric that must evict a directory victim waits (`ENUM_ST_EVICT_ALLOC`) or retries (`ENUM_ST_RETRY_CANCEL`) while another valid context works on the victim line (`w_victim_line_busy`). Without G6 the fabric compares the 52-bit victim line of every context with the line of every other context in the same clock, and the result feeds the internal pick, `w_alloc_ready`, the allocation and the context state machines: 39 gates in the worst measured path, of which the compare and the OR are the first 7. With G6 a register matrix `reg_vb_match[s][o]` holds the result of every compare. Its invariant is `reg_vb_match[s][o] == (reg_ctx_victim_line[s] == w_ctx_pa_line[o])` in every clock: only an allocation (the line of the new context, a zero victim line) and a directory lookup response (the victim line from the bank, which wins over the allocation as in `p_ff_ctx_data`) write the two operands, and the next matrix value is built from those next values. The compares (44 instead of 56) work on flip-flops and on the directory response; the late allocation and response enables only select their results. `w_victim_line_busy[s]` becomes the OR over o != s of `reg_vb_match[s][o] & w_ctx_valid[o]`. The behavior is cycle-exact, so there is no performance cost. Cost: 64 flip-flops. A new path from the directory response through a compare into the matrix (about 8 gates) is to be checked in synthesis. Target: about 23 of the 160 fabric endpoints that violate at 600 MHz (0.3 %); 40 of the other fabric paths cross the HPDcache probe-busy signal and are not covered (timing report Section 12, proposal G8).

#### 8.4.10 G7: fall-through register on the LLC read channel

![G7 fall-through register on the LLC read channel](figures/timing_options/g7_llc_r.svg)

**Figure 8.4-I.** The HPDcache miss handler makes its read-response ready depend on the response valid in the same clock, so a read beat of the LLC closes a loop in one clock: LLC way switch and bypass demux, `o_axi_cpu_r*`, memory multiplexer, AXI route, HPDcache, RREADY back through the route into the per-ID in-flight counters of the LLC bypass demux (67 gates; 33 of the 95 sampled LLC paths, all on R, none on B). With G7 a `fall_through_register` (common_cells, 73 payload bits) sits between `u_vlsit_axi_llc` and the memory multiplexer in `m_vlsit_riscv_cluster_core.sv`. An empty register passes the beat in the same clock; it stores a beat only while the multiplexer is not ready, which is exactly when the LLC would hold it without G7. RREADY to the LLC becomes `~full`, a flip-flop output, so the loop ends at the register. One FIFO serves every ID, so the AXI order is kept; the in-flight counter now decrements when the beat enters the register, after the beat has left the LLC. No cycle is added: in a stand-alone test of 20,000 beats under random stalls every beat leaves in the same clock as on a direct connection, and every simulated cycle count is equal. Cost: 74 flip-flops. Target: about 137 of the 395 LLC endpoints that violate at 600 MHz (2.0 %); the paths inside the LLC (lock box, way switch, refill counters) are not covered.

#### 8.4.11 G12: write-back forwarding and scoreboard issue

G12 targets the two loops of the issue and execute stages that limit the clock after G2, G4 and S2: the back-to-back ALU loop (ALU result -> operand register of the next instruction) and the branch-resolution path into the scoreboard. It consists of three parts, all selected by `PARA_TIMING_G12`; none adds a cycle, and G12a and G12c are cycle-exact.

**Measured paths (synthesis run tp2, 1.282 ns, SS corner).**

| Path | Cells | Segments | Slack |
|---|---:|---|---:|
| A: `alu_valid_q` -> ALU -> FLU result -> forwarding -> `fu_data_q` | 39 | 1 to 5 operand silencing; 5 to 26 ALU; 26 to 28 FLU multiplexer; 28 to 39 forwarding and operand multiplexer | −0.475 ns |
| B: `alu_valid_q` -> ALU branch compare -> `resolved_branch` -> `flush_unissued_instr` -> scoreboard entry enable | 48 | 1 to 6 silencing; 6 to 26 compare; 29 resolved branch; 31 flush; 45 to 48 entry write condition and clock-gating enable | −0.478 ns |

A stage holds about 30 cells at 1.282 ns (timing detail report, Section 6.1).

##### 8.4.11.1 G12a: one-level forwarding of the write-back data

![G12a before and after](figures/timing_options/g12a_forwarding.svg)

**Figure 8.4-J.** Forwarding before and after G12a.

*Before.* `issue_read_operands` builds `fwd_res[e]` for every scoreboard entry e from `sbe[e].result`, and for every write-back port p overrides it with `wb[p].data` when `wb[p].valid & ~wb[p].ex_valid & (wb[p].trans_id == e)` (a chain of 2:1 multiplexers, the last port wins). `rs1_res = fwd_res[idx_hzd_rs1]` (8:1 by the hazard index of the raw checker) then enters the operand multiplexer (`forward_rs1`, then `use_pc`, `use_zimm`, which win), and `fu_data_q` registers the result. A write-back result therefore crosses three multiplexer structures, about 11 cells.

*After.* The operand multiplexer is unchanged but is fed with `rs1_res_sb = sbe[idx_hzd_rs1].result`, a value that comes only from registers (the scoreboard entries and the hazard index). In parallel, `wbm[p] = wb[p].valid & ~wb[p].ex_valid & (wb[p].trans_id == idx_hzd_rs1)`, reduced so that only the highest matching port stays set, and `sel = forward_rs1 & |wbm & ~use_pc & ~use_zimm` are computed from control signals only. The operand is `sel ? OR_p(wbm[p] & wb[p].data) : base`. The write-back data crosses one AND, one OR and one 2:1 level (about 2 to 3 cells).

*Equivalence.* When `sel` is 1 the original code would have forwarded `fwd_res[idx]`, which is exactly the data of the highest matching port; when `sel` is 0 either no port matches (then `fwd_res[idx] = sbe[idx].result = rs1_res_sb`), or `use_pc`/`use_zimm` override the operand in both versions, or the operand is not forwarded. The same holds for operand b (the immediate case `use_imm` on non-store, non-control-flow, non-accelerator, non-FP-rs2 instructions wins) and for the third operand (FMA, `forward_rs3`). `rs1_forwarding_o` (SFENCE.VMA address and ASID) is taken from the new operand. `rs*_valid`, the stall logic and the issue handshake are unchanged. A simulation-only check in `issue_read_operands` compares the operands with the original expression in every clock (`G12-EQ`).

##### 8.4.11.2 G12b: scoreboard payload written without the mispredict flush

![G12b before and after](figures/timing_options/g12b_scoreboard.svg)

**Figure 8.4-K.** Scoreboard entry write enables before and after G12b.

*Before.* `scoreboard.sv` writes the whole entry (status bits `issued`, `cancelled`, `sbe.valid`, `sbe.ex.valid` and the payload `rd`, `rs1`, `rs2`, `op`, `fu`, `pc`, `result`, branch prediction, exception cause and tval) only when `decoded_instr_valid & decoded_instr_ack & !flush_unissued_instr`. The flush comes from the branch unit in the same clock (Path B), so the clock-gating enables of every payload field wait for the branch compare.

*After.* The payload is written on `decoded_instr_valid & decoded_instr_ack` alone. The status bits and the issue pointer keep the flush term: if the instruction is flushed, `issued` stays 0, `sbe.valid` and `sbe.ex.valid` keep their old value and the pointer does not advance.

*Why this is invisible.* The slot at the issue pointer is free (issue is only acknowledged when the scoreboard is not full). Every reader of an entry qualifies it with a status bit first:

| Reader | Qualification |
|---|---|
| raw checker (`rd`) | `still_issued = issued & ~cancelled` |
| forwarding (`result`) | only through the hazard index of an issued entry, and `sbe.valid` |
| "FU NONE completes" | `issued` |
| write-back | `wt_valid & issued` |
| commit (`commit_instr_o`) | every state change needs `commit_instr.valid`; `pc_o` and the transaction id act only through a committed valid instruction (exception, debug request, FENCE, FENCE.I, SFENCE.VMA, CSR flush, AMO) |

Only the content of a free slot can differ (the payload of a squashed wrong-path instruction instead of the stale payload of an older one). The committed trace and every cycle count are unchanged.

##### 8.4.11.3 G12c: no operand silencing of the one-cycle units

![G12c before and after](figures/timing_options/g12c_silencing.svg)

**Figure 8.4-L.** Operand silencing before and after G12c.

*Before.* `ex_stage.sv` forwards the operands to the ALU, branch unit, CSR buffer and AES unit as `one_cycle_data = (alu_valid | branch_valid | csr_valid | aes_valid) ? fu_data : 0`, which saves switching power but places the valid OR and its buffer tree (about 100 operand bits) in front of the ALU (cells 1 to 5 of Paths A and B).

*After.* `one_cycle_data = fu_data`. Every user already qualifies its result with its own valid: the FLU result multiplexer selects the ALU, branch or CSR result only with `alu_valid`, `branch_valid` or `csr_valid`; `flu_trans_id` is used only with `flu_valid`; the branch unit sets `resolved_branch.valid` and its exception only with `branch_valid`; the CSR buffer latches the address only with `csr_valid`; the AES result and transaction id are latched only with `aes_valid`. Cost: the one-cycle units also switch when `fu_data_q` holds an LSU, multiplier or FPU instruction (operands change only at issue) [small dynamic power, not quantified].

##### 8.4.11.4 Expected effect, files and verification

| Path | Before | After G12 (estimate, cells at SS) |
|---|---:|---:|
| A: ALU -> operand register | 39 | about 27 (−4 G12c, −8 G12a) |
| B: branch -> scoreboard payload enable | 48 | removed (the enable no longer depends on the branch) |
| branch -> scoreboard status bits and issue pointer | about 35 [estimate] | about 31 (−4 G12c); to be confirmed by synthesis |

No multiplexer is added at the start of the execute stage, so no path that starts at `fu_data_q` (ALU, branch, LSU address, MUL, FPU, CSR, AES) becomes longer; the new select logic uses the control signals that already drive the old override multiplexer and `rs*_valid`.

Files (pipeline build): `issue_read_operands.sv`, `scoreboard.sv` and `issue_stage.sv` (new pipeline copies under `rtl/pipe_profile/common/`), `ex_stage.sv`, `cva6.sv`, the two CPU tiles, the CPU tile array, the cluster core and the TOP (parameter `PARA_TIMING_G12`, range check `gen_bad_g12`, carried as `VlsitG12`).

Verification: `G12-EQ` (operands equal to the original expression in every clock), test `FWD-ALL` (every write-back source to every consumer at distance 0, 1 and 2, FPU to FMA third operand, mispredicted branches with dependent wrong-path instructions), the regression of `verification/pipe_profile` with G12 off and on (every cycle count equal), and lint. Results: `project_support/reports/RV32_TIMING_REPORT.md` Section C.16.10.

#### 8.4.12 G10: retired-instruction counter

![G10 before and after](figures/timing_options/g10_instret.svg)

**Figure 8.4-M.** The retired-instruction counter before and after G10.

*Path.* `csr_regfile.sv` adds, every clock, the number of `commit_ack_i[i] & !ex_i.valid` (outside debug mode and when `mcountinhibit[2]` is clear) to the 64-bit `instret_q`, and replaces one half on a CSR write of MINSTRET or MINSTRETH. `commit_ack_i` carries the whole commit decision (CSR exception check, store buffer, commit head), so the commit decision and a 64-bit carry chain share one clock: 96 endpoints of `instret_q` (both tiles) in synthesis run tp2, worst −0.426 ns at 1.282 ns (about 10.5 cells too long; the reports hold no full path, so the split is estimated at about 28 to 30 cells of commit logic and about 10 to 12 cells of addition and write multiplexer).

*Change.* `inc_n` (0 to 2) is today's increment of the clock, 0 in a clock that writes MINSTRET or MINSTRETH; it is registered in `inc_q`. The counter takes `instret_view = instret_q + inc_q`, an addition of registered values. On a write of MINSTRET it takes `{instret_view[63:32], csr_wdata}`, on a write of MINSTRETH `{csr_wdata, instret_view[31:0]}`: the write replaces the increment of the writing instruction (BUG-040, Section 14.7). CSR reads (MINSTRET, MINSTRETH, INSTRET, INSTRETH) and the RVFI port use `instret_view`.

*Why the values are exact.* `instret_view` equals, in every clock, the value `instret_q` has without G10: without a write, `view(t+1) = view(t) + count(t)`, the same recurrence as today. In a write clock the CSR instruction is the commit head and retires alone (the commit stage does not commit a second instruction after a CSR head), and its increment is dropped with and without G10 (Section 14.7), so both halves are the same. Software therefore reads the same counter value in the same clock as without G10; no read is delayed. A simulation-only shadow counter computed with today's equation is compared with `instret_view` in every clock (`G10-EQ`).

*Effect and cost.* The 96 counter endpoints are fed by `instret_q + inc_q` (about 12 cells); the commit decision now ends at the two `inc_q` bits, as long as the existing commit -> register-file write paths. The CSR read multiplexer gets the view adder at one input, in parallel with the CSR address decode [to be confirmed by synthesis]. Cost: two flip-flops per tile. Restriction: the icount trigger (`instr_count`) would see the registered counter; `Sdtrig` is 0 in this configuration and G10 raises an elaboration error otherwise. Parameter `PARA_TIMING_G10` (range check `gen_bad_g10`, carried as `VlsitG10` to `csr_regfile`). Verification: `G10-EQ`, test `CNT-RW` (reads at distances 0 to 9, user aliases, `mcountinhibit` set and clear, read right after a write, carry from the low to the high half, high write with a wrapping low half), committed traces identical with G10 off and on, regression and lint (`project_support/reports/RV32_TIMING_REPORT.md` Section C.17.8).

#### 8.4.13 G11d: PMP result of loads and stores cached per page

![G11d data access path before and after](figures/timing_options/g11d_path.svg)

**Figure 8.4-N.** The data access path before and after G11d.

*Path.* A load or store is translated in clock 1 (DTLB lookup; `lsu_dtlb_hit_o` returns in the same clock, always 1 when translation is off). In clock 2, `cva6_mmu` forms the physical address from the registered DTLB result, and `pmp_data_if` runs the full PMP check of the 8 entries on it (`i_pmp_data`); a refusal becomes a load or store access fault, which the load unit uses to kill the HPDcache request or send the tag. In synthesis run tp2 at 1.282 ns, 119 endpoints have their worst path through this check (14 to 28 cells of PMP logic, worst −0.474 ns) and 52 more start at `pmpaddr_q` and run through PMP logic merged into the LSU (`project_support/reports/RV32_TIMING_REPORT.md` Section C.18.2). The PMP check of the page-table walker (G24, Section 8.4.23) and of the instruction fetch (G11f) are not changed by G11d. Since BUG-003 F1 (Section 14.6) the cached decision applies only to an access without an MMU exception, so a page fault keeps its cause with and without G11d.

*Change.* The decision is taken in clock 1 from cached information and registered (`allow_q`, `ready_q`); in clock 2 `pmp_data_if` raises the access fault from `allow_q` (one AND-OR level). The cached information has three levels:

| Level | Key | Value | Used when |
|---|---|---|---|
| DTLB summary bits (16 entries, data TLB only) | the DTLB entry | `{uni, w, r}` of the whole page (4 KiB or 4 MiB), class S/U | translated access, `uni` = 1 |
| Page cache, identity entries (`PARA_TIMING_G11D_ID_ENTRIES`) | page number, class (M, or S/U) | `{uni, w, r}` of the 4 KiB page | untranslated access (M-mode, MPRV with translation off, bare mode) |
| Page cache, sub-page entries (`PARA_TIMING_G11D_SUB_ENTRIES`) | virtual page number, ASID | `{uni, w, r}` of the 4 KiB page | translated access, DTLB page not uniform (a PMP boundary inside a superpage) |
| Exact-access entry (one) | word address, load or store, translated, class, ASID | allow | the 4 KiB page itself is not uniform |

`uni` = 1 means that the first PMP entry applicable to the class that intersects the page contains the whole page, or that no applicable entry intersects it; `r` and `w` are then the permissions of that entry (or, with no entry, allowed in M and refused in S/U), exactly as `pmp.sv` decides for every address of the page. An access is *ready* in clock 1 when a translated access hits a uniform DTLB entry, when the page cache has a uniform entry for its page, when the exact entry matches, or when it has a misaligned exception (which keeps its priority). `lsu_dtlb_hit_o` = (DTLB hit when translated, else 1) AND ready.

![G11d summary unit, exact check and flush](figures/timing_options/g11d_fill.svg)

**Figure 8.4-O.** The page summary unit, the exact check, the page cache and the flush.

*Filling.* An access that is not ready sees a DTLB miss: the load unit goes through `ABORT_TRANSACTION` and `WAIT_TRANSLATION`, the store unit through `WAIT_TRANSLATION`, and both retry every clock, as after a real DTLB miss (no handshake is added). Meanwhile:

- the summary unit computes the summary of a page in three register stages: request register (page number, superpage, class, target); classification of every PMP entry against the page `[pb, pe)` (TOR `[A(i−1), A(i))` with bit 0 of `pmpaddr` cleared, as `pmp_entry.sv` does for G = 1: disjoint if `A(i) <= pb`, `A(i−1) >= pe` or empty, contains if `A(i−1) <= pb` and `A(i) >= pe`; NAPOT with the mask `~(pmpaddr ^ (pmpaddr + 1)) << 2`, the same mask and base as `pmp_entry.sv` without a leading-zero counter: contains if the region overlaps the page and is at least as large, partial if smaller; NA4 and OFF never match in this CVA6 and are disjoint); and the priority over the 8 entries, whose result is written directly into the DTLB entry or the page-cache entry;
- a DTLB update from the shared TLB enters the summary unit with priority, is held two clocks and is written with its summary (class S/U, because a translated access never runs with M privilege); while it is held, the shared TLB does not see a new DTLB request, so no second refill of the same page starts; a second update that arrives meanwhile is dropped and refilled later;
- a word of a non-uniform 4 KiB page fills the exact entry through a `pmp` instance on registered inputs (address, load or store, class) in one clock.

Every fill starts and ends at registers, so no new single-clock path from an address to an access decision is created.

*Flush.* `csr_regfile` registers `pmp_written` = some `pmpcfg` or `pmpaddr` value changed; it is high in the clock in which the new values become visible. It invalidates every DTLB entry (input `flush_all_i` of the data-TLB copy), the page cache, the exact entry and every fill in flight, blocks the writes of that clock and forces ready = 0 in clock 1 of that clock. SFENCE.VMA (`flush_tlb_i`) does the same, because the sub-page and exact entries have virtual keys. Software therefore never uses a stale result, even when it omits SFENCE.VMA after a PMP write.

*Rule that keeps the load and store units correct.* An access that saw `lsu_dtlb_hit_o` = 1 always gets its decision in clock 2 (`ready_q` = 1): the load unit goes to `SEND_TAG` and the store unit to `VALID_STORE` without checking valid again. An access that saw 0 is not valid in clock 2 and carries no exception (`cva6_mmu.sv`: `lsu_valid_o` gated by `ready_q`, and a DTLB hit without a decision is held).

*Check point.* The decision is taken in clock 1 instead of clock 2. An access whose clock 1 precedes the clock in which new PMP values become visible uses the previous values, as an access issued before a PMP CSR write commits does today (a PMP write does not flush the pipeline in CVA6); the privileged specification asks for SFENCE.VMA after a PMP change when results may be cached, and SFENCE.VMA orders every later access.

![G11d clock-by-clock behaviour](figures/timing_options/g11d_timing.svg)

**Figure 8.4-P.** A load clock by clock: cached decision, page-cache miss, exact check and DTLB refill, before and after G11d.

*Cost.*

| Case | Extra cycles | Example |
|---|---|---|
| translated access to a page that one PMP region covers (or none), DTLB hit | 0 | Linux user and kernel code with PMP boundaries on page boundaries |
| DTLB refill | +2 per refill | 0.04 % / 0.22 % / 0.86 % of throughput at 0.1 % / 0.5 % / 2 % DTLB misses per access |
| untranslated access to a page without a cached result | about +5 per new page | M-mode loop within `PARA_TIMING_G11D_ID_ENTRIES` pages: 0 after the first access |
| translated access to a 4 KiB page inside a non-uniform superpage | about +5 per new 4 KiB page | firmware region inside a 4 MiB superpage: 0.02 % |
| new word of a 4 KiB page that a PMP boundary splits | about +4 per new word | rare (PMP boundaries inside a 4 KiB page) |

Model: 0.32 loads and stores per instruction, base CPI 1.48 (`project_support/reports/RV32_TIMING_REPORT.md` Section C.19.9). Area: 3 bits x 16 DTLB entries, `ID + SUB` page-cache entries of about 35 bits, one exact entry of about 45 bits, the summary-unit registers (about 30 flip-flops plus one held DTLB update) and one more `pmp` checker. The full check in `pmp_data_if` remains in the RTL only for the simulation-only comparison `G11D-EQ` (every access that reaches clock 2 has the cached decision equal to the full check); its output is unused with G11d, so synthesis removes it.

*Parameters.* `PARA_TIMING_G11D` (0 or 1), `PARA_TIMING_G11D_ID_ENTRIES` (1, 2, 4, 8) and `PARA_TIMING_G11D_SUB_ENTRIES` (1, 2, 4); more entries reduce misses in M-mode code that touches many pages, or in a superpage with PMP boundaries, at the cost of area and a wider compare in clock 1 (in parallel with the DTLB lookup). Scope: Sv32, no hypervisor, no Svnapot (elaboration error otherwise).

*Verification.* `G11D-EQ` and the coverage counters `G11D-COV` (simulation only), tests `PMP-PAGE` (S-mode Sv32: 4 KiB pages and a superpage split by TOR and NAPOT bounds, uniform pages, repeated words), `PMP-MMODE` (locked and unlocked entries in M-mode, MPRV with S and U rules, one page in both classes, more pages than identity entries) and `PMP-FLUSH` (PMP change without SFENCE.VMA, untranslated and for a page already in the DTLB), the regression with G11d off and on and with the page-cache sizes 1/1 and 8/4, and lint (`project_support/reports/RV32_TIMING_REPORT.md` Section C.19.11).

#### 8.4.14 G11f: PMP result of instruction fetches cached per page

![G11f fetch path before and after](figures/timing_options/g11f_path.svg)

**Figure 8.4-Q.** The fetch path before and after G11f.

*Path.* In the I-cache `READ` clock the I-cache sends `fetch_req` with its registered `vaddr_q`; in the same clock the MMU looks up the ITLB and forms `fetch_paddr` (translation off: the address itself), `pmp_data_if` checks the execute regions (PMA) and the PMP (8 entries, access type X, privilege `priv_lvl_i`) and sets `INSTR_ACCESS_FAULT`, and the I-cache returns a hit or the exception to the frontend, which updates `npc_q`. In synthesis run tp2 at 1.282 ns, 31 endpoints starting at `i_itlb_tags_q` (16 cells of PMP logic, worst −0.479 ns) and 25 starting at `i_cva6_icache.vaddr_q` (14 cells, worst −0.476 ns) run through this check (`project_support/reports/RV32_TIMING_REPORT.md` Section C.18.2). When `fetch_valid` is low (ITLB miss) the I-cache stays in `READ` and repeats the request every clock (`KILL_ATRANS` also waits for `fetch_valid`), so the fetch can wait without any new handshake.

*Change.* G11f requires G11d (elaboration error otherwise) and uses its summary unit and its flush. The fetch decision `{uni, x}` is looked up with `vaddr_q` in parallel with the ITLB; `x` = PMP X permission of the first applicable entry AND the range lies inside one execute region; `uni` = the decision is the same for every address of the range. `fetch_valid` = (ITLB hit when translated, else `fetch_req`) AND ready; the fetch access fault in `pmp_data_if` = NOT `x` (page faults keep their priority). Levels, first uniform one decides:

| Level | Key | Range | Fill and cost |
|---|---|---|---|
| ITLB summary bits (2 per entry) | the ITLB entry | 4 KiB or 4 MiB page, class S/U | ITLB update held in the summary unit: +2 cycles per refill |
| Fetch page cache, identity entries (`PARA_TIMING_G11F_ID_ENTRIES`) | page number, class (M or S/U) | 4 KiB | summary unit: about +4 cycles per new page |
| Fetch page cache, sub-page entries (`PARA_TIMING_G11F_SUB_ENTRIES`) | virtual page number, ASID | 4 KiB inside a non-uniform ITLB page | summary unit: about +4 cycles per new page |
| Line entry (one) | virtual line address, translated, class, ASID | 64 B of a non-uniform 4 KiB page | summary unit with a 64-byte range: about +4 cycles per new line |
| Exact entry (one) | virtual 8-byte granule, translated, class, ASID | 8 B (the PMP granule, G = 1) | `pmp` instance (X) and execute-region check on registered inputs: about +3 cycles per new granule |

![G11f lookup levels and the shared summary unit](figures/timing_options/g11f_levels.svg)

**Figure 8.4-R.** The fetch lookup levels and the summary unit shared with G11d.

*Summary unit.* Stage 0 takes, in priority order, a DTLB update, an ITLB update, a data page miss and a fetch page or line miss (one request per clock; a request that loses is repeated by its source). The range is 4 MiB, 4 KiB or 64 B. Stage 1 also classifies the range against the execute regions of the configuration (`ExecuteRegionAddrBase`, `ExecuteRegionLength`: inside one region, overlapping a region); stage 2 gives `{uni, x, w, r}`, from which the data side takes `{uni, w, r}` and the fetch side `{uni AND (inside OR NOT overlapping), x AND inside}`. While an ITLB update is held, the shared TLB does not see a new ITLB request.

*Flush and correctness.* `pmp_written` and SFENCE.VMA clear the ITLB (`flush_all_i` of the instruction-TLB copy), the fetch page cache, the line and exact entries and every fill in flight, and force ready = 0 in that clock. Unlike the data side, the fetch decision is used in the clock in which it is looked up, so a fetch always sees the PMP values of its own clock, as without G11f. In the clock in which a page-table walk for the fetch ends with an error, `fetch_valid` and the exception come from the walk as today and no cached decision is used.

![G11f clock-by-clock behaviour](figures/timing_options/g11f_timing.svg)

**Figure 8.4-S.** A fetch clock by clock: cached decision, page or line miss, granule miss and ITLB refill.

*Cost.*

| Case | Extra cycles | Example (base CPI 1.48) |
|---|---|---|
| translated code in pages that one PMP region covers, ITLB hit | 0 | Linux user and kernel code |
| ITLB refill | +2 per refill | 0.01 % / 0.07 % / 0.27 % at 0.01 % / 0.05 % / 0.2 % ITLB misses per instruction |
| new code page without a cached result | about +4 | M-mode straight-line code, new page every 1,024 instructions: 0.26 %; loops within `ID_ENTRIES` pages: 0 |
| code in a 4 KiB page split by a PMP bound | about +4 per new 64-byte line | about 17 % while executing in that page only |
| code in a 64-byte line split by a PMP bound | about +3 per new 8-byte granule | rare |

Area: 2 bits x 16 ITLB entries; `ID + SUB` fetch page entries, one line and one exact entry (about 40 bits each); the range selection and execute-region compares of the summary unit; one more `pmp` checker. The full fetch checks in `pmp_data_if` remain only for `G11F-EQ` (every fetch whose decision comes from the caches has it equal to the full PMP and execute-region checks); synthesis removes them.

*Parameters.* `PARA_TIMING_G11F` (0 or 1; 1 requires `PARA_TIMING_G11D` = 1), `PARA_TIMING_G11F_ID_ENTRIES` (1, 2, 4) and `PARA_TIMING_G11F_SUB_ENTRIES` (1, 2).

*Verification.* `G11F-EQ`, coverage counters `G11F-COV`, test `PMP-FETCH` (M-mode: locked page without X, 64-byte and 8-byte regions without X inside code pages and lines, a fetch outside the execute regions, more code pages than identity entries; S-mode Sv32: the code superpage split by the locked regions, an unlocked S-only region, 4 KiB pages with and without X; PMP change without SFENCE.VMA), the regression with G11d and G11d + G11f and the fetch page-cache sizes 1/1 and 4/2, and lint (`project_support/reports/RV32_TIMING_REPORT.md` Section C.20.12).

#### 8.4.15 S2, S5, S7 and S11

![S2, S5, S7 and S11](figures/timing_options/s_misc.svg)

**Figure 8.4-G.** One register stage each: the FPU output register (S2), the AXI4-Lite response cut (S5), the per-entry TLB ASID-match flag (S7) and the registered performance-counter events (S11).

| Item | Enabled by | Path | Change | Why it is correct | Cost |
|---|---|---|---|---|---|
| S2 | `PARA_TIMING_PIPE` ≥ 1 | FMA and conversion of FPnew -> FPU result arbiter -> write-back (154 FMA endpoints, 49 cells in tp2) | `fpu_wrap.sv` raises the FPnew pipeline depth: `LAT_COMP_FP32` 2 -> 3, `LAT_CONV` 2 -> 3 (`LAT_COMP_FP64` 3 -> 4, not used by RV32); `ariane_pkg.sv` is untouched | FPnew carries valid and ready through its pipeline registers (`PipeRegs`), so a deeper setting changes only when the result arrives; the issue logic already handles the variable FPU latency through the FPU handshake | +1 cycle per FP operation (FP-LAT +16 over 16, CVT-LAT +16 over 8 pairs) |
| S5 | `PARA_TIMING_PIPE` ≥ 1 | `i_axil_bready` -> cluster CSR response FIFO (`m_vlsit_riscv_cluster_axi_top.sv`) | two-entry `spill_register` on the AXI4-Lite B and R channels between the core and the TOP ports, the same cut style as the profile-2 AXI cuts | a spill register is a valid/ready elastic buffer: it keeps order and accepts a new beat every clock, so the AXI4-Lite protocol is unchanged | +1 cycle per AXI4-Lite response (configuration accesses only) |
| S7 | `PARA_TIMING_PIPE` = 3, no hypervisor | `satp.asid` -> ASID compare of every TLB entry -> hit -> fetch (`satp.asid -> npc_q`, 42 levels in the 64-bit data) | `cva6_tlb.sv`: each entry keeps a flag `asid_eq` = (entry ASID == current ASID), written from the next ASID (`asid_next` from `csr_regfile`) and the next tag; the lookup uses the flag instead of comparing | the flag changes only when an entry is filled or `satp` is written; a `satp` write flushes the pipeline, so no lookup sees a stale flag (tests ASID-SW, ASID-BACK) | none |
| S11 | `PARA_TIMING_PIPE` = 3 | core event sources -> `mhpmcounter` increment | `perf_counters.sv`: one register per event input before the increment | software reads and writes of the counters are unchanged; each event is counted one clock later | events counted one clock late |

S6 (a second multiplier output register, `mult.sv`) was part of the first plan of `PIPE_SAFE` and was dropped on 2026-11-28: a dependent MUL chain deadlocked because the issue stage assumes the fixed one-cycle multiplier latency, and an ALU result could overwrite a multiplication result in the shared write-back slot. G4 (Section 8.4.7) replaces it with an explicit two-stage multiplier that lowers `flu_ready_o`. S7 and S11 address paths that do not appear in the 32-bit synthesis data; they are kept in `PIPE_FULL` without a measured target. Verification: `project_support/reports/RV32_TIMING_REPORT.md` Sections C.9 and C.10.

#### 8.4.16 Selection guidance

| Goal | Recommended setting | Reason |
|---|---|---|
| Lowest risk, no performance cost | `PARA_TIMING_PROFILE=2`, `PARA_TIMING_PIPE=2`, `PARA_TIMING_G3=1`, `PARA_TIMING_G5=1`, `PARA_TIMING_G6=1`, `PARA_TIMING_G7=1`, `PARA_TIMING_G10=1`, `PARA_TIMING_G12=1` | S3, S4, G3, G5, G6, G7, G10 and G12 add no latency to instructions (S3 and G3 only delay directory operations by one clock; G6, G7, G10 and G12 add no cycle at all); S2 and S5 add one cycle to FP operations and AXI4-Lite responses |
| Closest to the 1.282 ns synthesis clock | add `PARA_TIMING_G2=1` and `PARA_TIMING_G4=1` | they cut the AES and multiplier paths at the cost of one cycle on Zkn and MUL instructions |
| Remove the PMP check from the load and store path | add `PARA_TIMING_G11D=1` (default sizes 4 and 2) | cuts the data-side PMP paths; costs +2 cycles per DTLB refill and a few cycles per page whose PMP result is not cached yet (Section 8.4.13); not in the no-cost row |
| Remove the PMP check from the fetch path as well | add `PARA_TIMING_G11F=1` (with G11d; default sizes 2 and 1) | cuts the fetch-side PMP and execute-region paths; costs +2 cycles per ITLB refill and a few cycles per code page whose result is not cached yet (Section 8.4.14) |
| Reproduce the baseline | all options 0 | identical to `rtl/rv32_profile` |

Open items: the timing effect of every option is unmeasured until a synthesis run with the pipeline filelist; the remaining long paths after these options (LSU address translation, frontend decode, LLC-internal logic, divider and square root, HPDcache victim selection and probe-busy signal) have no option yet (timing report Sections 7 and 12). The 64-bit build accepts the parameters but is not verified with them.

#### 8.4.17 Change history and estimated effect

*Change history* (pipeline build `rtl/pipe_profile`; every option defaults to 0):

| Commit | Date | Option | Change | Cycle behaviour |
|---|---|---|---|---|
| (several) | 2026-11-28 to 29 | `PARA_TIMING_PIPE` (S2 to S11), G2 to G5 | pipeline stages and registered results (Sections 8.4.4 to 8.4.8, 8.4.15) | S2, S3, S5, G2, G4 add cycles; S4, S7, S8, G3, G5 do not |
| `557f5f0` | 2026-11-30 | G6, G7 | registered victim-line match; fall-through register on the LLC read channel (8.4.9, 8.4.10) | cycle-exact / no added cycle |
| `51894b9` | 2026-11-30 | G12 | one-level write-back forwarding, scoreboard payload without the flush, no operand silencing (8.4.11) | cycle-exact |
| `7dfb3e9` | 2026-11-30 | G10 | registered `instret` increment with an exact view (8.4.12) | cycle-exact |
| `68a7b0c` | 2026-11-30 | G11d | PMP decision of loads and stores from cached page summaries (8.4.13) | +2 per DTLB refill, a few per page without a cached result |
| `10cc62c` | 2026-12-01 | G11f | X decision of fetches from cached summaries (8.4.14) | +2 per ITLB refill, a few per code page without a cached result |
| `8df847c` | 2026-12-01 | G14a, G17 | directory read address from the lookup set; scoreboard result register with view (8.4.19, 8.4.20) | cycle-exact |
| `b057eed` | 2026-12-01 | G18, G19 | sum-addressed DTLB lookup, no LSU silencing; register-file write register with view (8.4.21, 8.4.22) | cycle-exact |
| `c3879b9` | 2026-12-02 | G24, G25 | walker PMP result registered with replay; NAPOT cache from `pmpaddr_q` (8.4.23, 8.4.24) | cycle-exact except a PTE response within two clocks after a PMP CSR write |
| `ac8821a` | 2026-12-03 | G15, G16 | per-way victim lock match and late flush acknowledge; E906 FP32 divider (8.4.25, 8.4.26) | G15 cycle-exact except a rare flush-acknowledge coincidence; G16 about +4 clocks per FDIV.S/FSQRT.S |
| `d9c0cda` | 2026-12-03 | G20; G21 closed | split counters with an exact view, event and PMU source registers (8.4.27); G21 covered by G24 | none |
| (this revision) | 2026-12-03 | G23, G23R, G8b | LLC handshake registers; LLC R spill register; probe admission (8.4.28, 8.4.29) | G23 +1 clock per LLC miss; G23R +1 per LLC read; G8b +1 per probe admission (2-hart regression: G23 +2.2 %, G8b +2.3 %, all three with G7 +3.4 % cycles) |

*Recommended configuration for 1.282 ns (600 MHz with the 30 % margin):* `PARA_TIMING_PROFILE=2`, `PARA_TIMING_PIPE=3`, `PARA_TIMING_G2` to `PARA_TIMING_G7` = 1, `PARA_TIMING_G10=1`, `PARA_TIMING_G12=1`, `PARA_TIMING_G11D=1` (sizes 4 and 2), `PARA_TIMING_G11F=1` (sizes 2 and 1). The configuration without cycle cost is the first row of 8.4.16. Measured cycle effect of the whole regression (TP2 PIPE3, first touch of every page included): reference 84,308 cycles, G11d 84,994 (+0.8 %), G11d + G11f 85,580 (+1.5 %); the latency chains of S2, G2 and G4 grow as listed in 8.4.2, all other chains are unchanged.

*Estimated effect on timing* (`project_support/reports/timing_analysis_rv32_2026-11-29/scripts/margin30_coverage_v2.py`; DC run tp2 at 1.282 ns has 39,242 violating paths, the detailed list holds the 10,000 worst endpoints, slack −0.482 to −0.304 ns; gains are estimated from the reported paths, about 0.0404 ns per cell at SS; not a synthesis result):

| Options (cumulative) | Endpoints at slack ≥ 0, 1.282 ns (of 10,000) | Endpoints at slack ≥ −0.385 ns, 600 MHz without margin (of 6,955) |
|---|---:|---:|
| up to G7 (PROFILE 2, PIPE 3, G2 to G7) | 4,620 (46.2 %) | 5,399 (77.6 %) |
| + G12 | 4,859 (48.6 %) | 5,471 (78.7 %) |
| + G10 | 4,936 (49.4 %) | 5,510 (79.2 %) |
| + G11d | 5,140 (51.4 %) | 5,594 (80.4 %) |
| + G11f | 5,199 (52.0 %) | 5,641 (81.1 %) |

| Endpoint family (1.282 ns) | Endpoints | Closed with all options | Remaining |
|---|---:|---:|---:|
| PMP -> TLB entries (see note) | 3,185 | 3,185 | 0 |
| Sharer directory | 1,455 | 455 | 1,000 |
| Write-back loop (scoreboard result, operands, flush address) | 768 | 171 | 597 |
| Frontend, I-cache, commit, CSR | 754 | 237 | 517 |
| HPDcache | 702 | 43 | 659 |
| Coherence fabric | 610 | 75 | 535 |
| LSU bypass and load pipe | 574 | 116 | 458 |
| LLC | 476 | 167 | 309 |
| FPU divide and square root | 395 | 0 | 395 |
| Directory clock-gate enable | 280 | 280 | 0 |
| Multiplier and divider | 212 | 148 | 64 |
| Other (register-file write, `ptw_pptr_q`, performance counters) | 204 | 13 | 191 |
| Scoreboard (rd, cause) | 160 | 90 | 70 |
| FPU FMA | 154 | 154 | 0 |
| CSR block | 65 | 65 | 0 |
| PMU counters | 6 | 0 | 6 |
| **Total** | **10,000** | **5,199** | **4,801** |

Note (2026-12-02): the "PMP -> TLB entries" row assumed that S4 shortens the walker's PMP check; it does not (the walker compiled the third-party file unchanged), and the DC run at 800 MHz TT still shows 1,899 such endpoints; G24 and G25 (8.4.23, 8.4.24) address them.

Assuming the 29,242 less critical endpoints (slack −0.30 ns to 0) close at least at the same rate, the recommended configuration resolves at least about 20,400 of the 39,242 violating paths; **1.282 ns is not reached**. Section 8.4.18 analyses what remains.

#### 8.4.18 Remaining paths and closure plan (proposal; G14a, G17, G18, G19, G24, G25, G15, G16, G20, G23 and G8b implemented in 8.4.19 to 8.4.29)

Per-stage budget in SS-equivalent cells (40.4 ps per cell, clock-to-Q 92 ps; TT figures assume a TT/SS speed ratio of 1.45, 50 ps uncertainty and +10 % wire delay, to be confirmed with a TT library): 600 MHz SS with 30 % margin 29.5; 1 GHz TT without margin 28.9; 1 GHz TT with 30 % margin 21.4; 1 GHz SS with 30 % margin 16.8. The pipeline has six stages (PC generation, fetch with a two-clock I-cache, decode, issue, execute, commit). The families still failing at 1.282 ns (8.4.17) lie outside the one-cycle loops (ALU -> ALU, load -> use, taken branch), so they can be closed without adding cycles to those loops; adding a stage inside a loop would cost CPI (first-order model: ALU -> ALU +9.3 %, taken branch +6.1 %, load -> use +5.2 %, branch mispredict +1.0 %, L1 miss path +0.3 %).

| Proposed option | Family | Technique | Cycle cost |
|---|---|---|---|
| G14a (implemented, 8.4.19) | sharer directory | the array read uses the lookup set only (the write decision leaves the read path); read stage loads when its slot is free | none |
| G17 (implemented, 8.4.20) | write-back loop, scoreboard rd/cause | scoreboard result written one clock after write-back; readers see an exact view | none |
| G18 (implemented, 8.4.21) | LSU | sum-addressed DTLB lookup (no address adder before the tag compare) and no LSU operand silencing | none |
| G15 (implemented, 8.4.25) | HPDcache | per-way victim lock match; flush check from registered state with a late acknowledge | none (G15b: a few clocks on a rare coincidence) |
| G8b (implemented, 8.4.29) | fabric | probe admission flag, busy without the stage-0 accept | +1 clock per probe admission |
| G16 (implemented, 8.4.26) | FPU divide and square root | E906 FP32 radix-4 unit (TH32); the carry-save C910 rewrite stays a later option | about +4 clocks per FDIV.S/FSQRT.S (measured) |
| G19 (implemented, 8.4.22) | register-file write | write one clock after commit, read view from the write register | none |
| G20 (implemented, 8.4.27) | performance and PMU counters | split counters with an exact view; event and PMU source registers | none |
| G21 (covered by G24, Figure 8.4-AC) | page-table walker | the `ptw_pptr_q` loop through the PMP check is cut by the registered PMP result of G24 (8.4.23); no own RTL | none |
| G13 | frontend | RVC predecode at I-cache refill | none |
| G23, G23R (implemented, 8.4.28) | LLC internal | look-ahead tag-store blocking; registers on refill, miss path, AW/AR; R spill register | +1 per LLC miss; G23R +1 per LLC read |
| G24 (implemented, 8.4.23) | walker PMP -> TLB fill | cached NAPOT mask in the walker, PMP result registered one clock before use, replay after a PMP CSR write | none (replay only after a PMP CSR write) |
| G25 (implemented, 8.4.24) | NAPOT cache | cache computed from `pmpaddr_q`; the stale clock is covered by the G11d/G11f hold | none |

1 GHz TT without margin needs the same plan. 1 GHz TT with 30 % margin needs a deeper pipeline (about nine to ten stages: three-stage fetch with a next-line predictor, two issue stages, three-clock load, split fast/slow ALU): first-order CPI 1.60 instead of 1.48, absolute performance 1.54 times the 600 MHz design, 1.99 times with dual issue. 1 GHz SS with 30 % margin is not considered practical on this process (the ALU alone exceeds 16.8 cells). Details: `project_support/reports/RV32_TIMING_REPORT.md` (Part D). Except G8b, G14a, G15, G16, G17, G18, G19, G20, G23, G24 and G25, none of these options is implemented (G21 is covered by G24); each needs its own approved plan.

#### 8.4.19 G14a: directory array read with the lookup set

![G14a before and after](figures/timing_options/g14a_dir_read.svg)

**Figure 8.4-T.** Read address and read-stage enable of the synchronous directory array before and after G14a.

*Path.* With `PARA_DIR_SYNC_READ = 1` (profile 2) each way of each bank is a flip-flop array addressed by `w_ram_addr = w_write_way ? w_update_set : w_lookup_set`, written on `w_write_way` and read into `reg_read_entry` on `!w_write_way & w_lookup_hs` (`m_vlsit_riscv_sharer_directory.sv`). `w_write_way` and `w_lookup_hs` come from the eligibility checks and the per-bank operation arbitration, so the read path is update request -> eligibility -> arbitration -> write decision -> address multiplexer -> set multiplexer -> read register: 799 endpoints in synthesis run tp2, 39 cells inside the directory after G3.

*Change.* The per-bank arbitration (`p_com_dir_ready`) selects one operation per bank per cycle, so `w_update_hs[bank]` and `w_lookup_hs[bank]` are never both 1, and whenever the array is read the address is `w_lookup_set`. G14a reads with `w_lookup_set` only and writes with `w_update_set`. The read register and the read-stage payload (`reg_read_set`, `reg_read_tag`, `reg_read_rsp_tag`, `reg_read_plru`, `reg_read_valid_ways`) load on `w_read_slot_ready` instead of `w_lookup_hs`; `reg_read_valid` keeps today's rule.

*Why it is cycle-exact.* With `w_lookup_hs = 1` the registers load exactly today's values. With `w_read_slot_ready = 1` and no handshake they load a value that is never used, because `reg_read_valid` becomes 0 in the same clock and every consumer is qualified by it. With `w_read_slot_ready = 0` nothing loads, as today. A simulation-only copy of every read-stage register loaded with today's equations is compared whenever `reg_read_valid = 1` (`G14A-EQ`).

*Effect and cost.* The read path becomes lookup-stage register -> set multiplexer -> `reg_read_entry` (about 8 to 10 cells), with the read-slot enable instead of the arbitration [estimate; to be confirmed by synthesis]. No cycle, no area; the read-stage registers may load on idle cycles. Not changed: the array write enable (168 endpoints) and `reg_dir_valid` / `reg_dir_plru` (488 endpoints). With `PARA_DIR_SYNC_READ = 0` (profiles 0 and 1) the option has no effect. Parameter `PARA_TIMING_G14A` (range check `gen_bad_g14a`). Verification: `project_support/reports/RV32_TIMING_REPORT.md` Section C.21.10.

#### 8.4.20 G17: scoreboard write-back result register

![G17 before and after](figures/timing_options/g17_sb_result.svg)

**Figure 8.4-U.** Write-back result path into the scoreboard before and after G17.

*Path.* Every write-back port writes `mem_q[trans_id].sbe.result = wbdata` in the write-back clock (`scoreboard.sv`), so the result of an execution unit passes the FLU result multiplexer, the entry select by `trans_id` and the write enable (clock gate) of the result field in one clock: 512 endpoints in synthesis run tp2, up to 41 cells.

*Change.* Each write-back port loads a register `wbq` = {valid, trans_id, data} in the write-back clock (valid under today's condition `wt_valid & mem_q[trans_id].issued`); in the next clock `wbq` writes the entry. Every reader of the result, the forwarding base operands (`fwd_o.sbe[i].result`) and the commit ports (`commit_instr_o[k].result`, used for the register-file write data, CSR write data and exception tval), sees `result_view[i] = (some wbq valid with trans_id i) ? wbq data : mem_q[i].sbe.result`. The status fields written at write-back (`valid`, `ex`, `bp.predict_address`, CVXIF `rd`) and the forwarding of the current write-back data (including G12) are unchanged.

*Why it is cycle-exact.* Invariant: `result_view[i]` equals in every clock the value `mem_q[i].sbe.result` has without G17. A write-back in clock t is visible in clock t+1 through `wbq` and from clock t+2 in the entry; a second write-back to the same entry in clock t+1 reloads `wbq` and wins in clock t+2, as today; an issue to the entry in the clock in which `wbq` writes it overwrites the payload, as today (the `wbq` write is applied first). A simulation-only shadow array written with today's equations is compared with `result_view` for every entry in every clock (`G17-EQ`).

*Effect and cost.* The write-back data ends at `wbq` (no entry select, no enable): about 3 to 5 cells leave the 512 result endpoints [estimate]. New logic: 3-bit compares of registered `trans_id`s and one 2:1 multiplexer in front of the forwarding base operands and the commit result, both from registers. Cost: (XLEN + 4) flip-flops per write-back port per tile (144 with four ports). Parameter `PARA_TIMING_G17` (range check `gen_bad_g17`, carried as `VlsitG17`). Verification: `project_support/reports/RV32_TIMING_REPORT.md` Section C.21.10.

#### 8.4.21 G18: LSU address and sum-addressed DTLB lookup

![G18 before and after](figures/timing_options/g18_lsu_dtlb.svg)

**Figure 8.4-V.** The load/store address and the DTLB lookup before and after G18.

*Path.* A load or store computes `vaddr = imm + operand_a` in `load_store_unit.sv`; the bypass FIFO passes the request through when it is empty; the MMU compares the virtual page numbers of the 16 DTLB entries with `vaddr`, forms the hit (`lsu_dtlb_hit_o`) and the load or store unit decides in the same clock whether to request the cache, which drives the pop and the clock gates of the bypass FIFO. Worst path in synthesis run tp2: 34 cells (4 from `fu_data_q` through the LSU operand silencing, 10 for the adder and the FIFO multiplexer, 12 for the DTLB compare and hit, 8 for the state machine and enable); 400 endpoints of the bypass FIFO, load buffer and store-buffer commit queue still fail after the other options (up to 4.7 cells).

*Change.* G18a: `lsu_data = fu_data` without silencing (`ex_stage.sv`); every LSU consumer is qualified by `lsu_valid`, as for G12c. G18b: the MMU receives the two addends of the address, `A = operand_a` and `B = imm` of the issued instruction when the bypass FIFO is empty, otherwise `A` = the registered `lsu_ctrl.vaddr` and `B` = 0. Each DTLB entry compares each VPN field `K` with `A + B` without forming the sum: for a field of n bits with carry-in `c`, `A + B + c == K` exactly when `(A xor B xor K) == {g[n-2:0], c}` with `g = (A and B) or ((A or B) and not K)`, the carry that each bit must produce if the sum equals `K`. The carries into bit 12 and bit 22 (Sv32) are computed from the low address bits in parallel with the compares. With G11d on, its page-cache compare (20 bits, carry into bit 12) and exact-entry compare (30 bits, carry into bit 2) use the same form. Everything else (cache index, misaligned check, `lsu_vaddr_q`, physical address, ITLB, flush compares) keeps the adder output.

*Why it is cycle-exact.* `A + B` equals the address sent to the MMU in every case (empty FIFO: the adder output; FIFO entry: the registered address plus 0), and the sum-addressed compare is an identity, so every DTLB match bit, hit and selected entry equal today's in every clock. Simulation-only checks (`G18-EQ`): on every translation request the addends sum to `lsu_vaddr_i`, and on every DTLB lookup every sum-addressed match bit equals the compare of `lsu_vaddr_i`.

*Effect and cost.* The adder and the compare XOR (about 7 cells) leave the lookup path; the carry-generate stage adds about 2 cells: about 5 to 6 cells less [estimate]. Cost: about 16 x 20 carry-generate cells, the two carry chains (12 and 22 bits) and the addend multiplexer; the LSU operands toggle with non-LSU instructions. Scope: Sv32, no hypervisor, no Svnapot (elaboration error otherwise); without an MMU or with the accelerator port the option has no effect. Parameter `PARA_TIMING_G18` (range check `gen_bad_g18`). Verification: `project_support/reports/RV32_TIMING_REPORT.md` Section C.22.

#### 8.4.22 G19: register-file write register

![G19 before and after](figures/timing_options/g19_regfile.svg)

**Figure 8.4-W.** The register-file write ports and the read view before and after G19.

*Path.* The commit stage drives `we_gpr`, `we_fpr`, `waddr` and `wdata` of its two commit ports in the commit clock; `ariane_regfile_ff.sv` decodes the address into a write enable (clock gate) for each of the 32 words. The whole commit decision (exception check, CSR, store buffer, commit head) and the decode share one clock: 87 register-file endpoints (integer 35, floating point 52) fail by 8 to 12 cells after the other options.

*Change.* In `issue_read_operands.sv` the write ports are registered (`wq`: `we_gpr`, `we_fpr`, `waddr`, `wdata` per commit port) and drive the integer and floating-point register files one clock later. Every read port (two integer, three floating point) returns a view: the data of the latest `wq` port that writes the read address in this clock (integer: address not 0), otherwise the register-file data; the later commit port wins, as in the register file.

*Why it is cycle-exact.* Today a commit in clock t is visible in the register file from clock t+1; with G19 it is in `wq` at t+1, where the view returns it, and in the register file from t+2. A commit to the same register in t+1 reloads `wq` and wins at t+2, as today; `x0` is never forwarded. Simulation-only shadow register files written with today's rule are compared with every read port in every clock (`G19-EQ`).

*Effect and cost.* The commit decision ends at the two `wq` write-enable bits (as `inc_q` of G10); the decode and the word enables start at `wq` [estimate: the 87 endpoints close]. New logic: a 5-bit compare per read port and commit port and one 2:1 multiplexer on the register-file read data in front of the operand multiplexer, from registered sources. Cost: 2 x (1 + 1 + 5 + 32) flip-flops per tile. ASIC register files only (`gen_bad_g19_fpga` with `FpgaEn`). Parameter `PARA_TIMING_G19` (range check `gen_bad_g19`). Verification: `project_support/reports/RV32_TIMING_REPORT.md` Section C.22.

#### 8.4.23 G24: PMP check of the page-table walker

![G24 before and after](figures/timing_options/g24_ptw_pmp.svg)

**Figure 8.4-X.** The walker's PMP path before and after G24, and the replay after a PMP CSR write.

*Path.* The walker checks every page-table read against the PMP as an S-mode read (`i_pmp_ptw` on `ptw_pptr_q`). Before G24 the pipeline build compiled the third-party walker unchanged, so this instance computed the NAPOT mask of every entry itself (`lzc` and shifter): S4 did not reach it. In `PTE_LOOKUP` the result decides whether the TLB is updated, so the path ran `pmpaddr_q` -> PMP (27 cells) -> walker decision -> shared TLB update -> DTLB / ITLB entry (7 cells): 1,899 failing endpoints in the DC run at 800 MHz TT (`project_support/reports/RV32_TIMING_REPORT.md` Part F).

*Change.* A pipeline copy of the walker (`rtl/pipe_profile/common/modified/cva6/core/cva6_mmu/cva6_ptw.sv`, identical at `VlsitG24` = 0) uses the precomputed NAPOT mask and base of S4 and registers the result every clock (`allow_q`), with `allow_vld_q` = "the address has not changed since the last clock" (state `WAIT_GRANT`, or `PTE_LOOKUP` without a response, or a replay). `PTE_LOOKUP` decides with `allow_q`. A response is replayed (the PTE data register holds, the registered valid is set again, the PTE is evaluated one clock later) when the result is not exact: `allow_vld_q` low, or `pmp_wr[0]` (a CSR write to `pmpcfg*`/`pmpaddr*` committed at the last clock edge), or with G25 `pmp_wr[1]` (the same one edge earlier). `pmp_wr` is decoded in the CSR file from the committing operation and the CSR address only (0x3A0 to 0x3EF), without a value compare.

*Why the decisions are exact.* The response is registered and comes at the earliest two clocks after `ptw_pptr_q` is set (tag one clock after the grant), so `allow_q` of the consuming clock belongs to the same address; the PMP configuration of the previous clock equals the current one unless a PMP CSR write committed in between, and then the response is replayed. Every decision therefore equals the full PMP check of the consuming clock; a simulation-only reference check with the NAPOT computed from `pmpaddr` compares them (`G24-EQ`) and counts replays.

*Effect and cost.* Paths about 15 to 18 cells to `allow_q` and 8 to 10 cells from `allow_q` to the TLB entries [estimate, to be confirmed by DC]. Cycles: none, except that a PTE response within two clocks after a committed PMP CSR write is evaluated one or two clocks later (software executes SFENCE.VMA after a PMP change, privileged ISA PMP section). Area: three flip-flops and the hold of the 32-bit PTE register per walker; the walker's own NAPOT logic is removed. Parameter `PARA_TIMING_G24` (range checks `gen_bad_g24` in the TOP and the walker). Verification: `project_support/reports/RV32_TIMING_REPORT.md` Section C.24 (PTW-PMP, PTW-PMP-WR, `G24-EQ`).

The store whose page-table read is refused by the PMP is reported as a store/AMO access fault (cause 7) since BUG-003 F2 (Section 14.6); before it, Sv32 reported cause 5.

#### 8.4.24 G25: NAPOT cache from the stored address

![G25 before and after](figures/timing_options/g25_napot.svg)

**Figure 8.4-Y.** The input of the NAPOT cache before and after G25, and its stale clock.

*Path.* S4 computes the NAPOT mask and base of every entry from `pmpaddr_next`, the value written in the committing clock, so that the cache changes at the same edge as `pmpaddr_q`. The path therefore contains the commit decision and the CSR write (`commit_pointer_q` -> commit -> CSR decode and lock rules -> `pmpaddr_next`, about 28 cells) followed by `lzc`, `size + 3` and the shift (about 12 cells): 669 failing endpoints at 800 MHz TT.

*Change.* The cache takes `pmpaddr_q` as its input (`csr_regfile.sv`, `gen_pmp_napot_cache`); it equals the NAPOT of `pmpaddr_q` in every clock except the first clock after a value change, the clock in which G11d's `pmp_written` is high. In that clock G11d takes no load or store decision and completes no fill, G11f takes no fetch decision and completes no fill (their flush), and G24 replays a walker response. G25 therefore requires `PARA_TIMING_PIPE` >= 2, G11d and G11f (range checks `gen_bad_g25` in the TOP, `gen_bad_g25_dep` in the CSR file); without G11d and G11f the data and fetch checks of `pmp_data_if` would read the stale cache.

*Why it is exact.* Outside the stale clock the cache content is a function of `pmpaddr_q` only, and in the stale clock no consumer uses it. Simulation-only checks: `G25-EQ` compares the cache with the NAPOT of `pmpaddr_q` in every clock without a value change; `G25-USE` reports any G11d/G11f decision or fill in a stale clock.

*Effect and cost.* The cache endpoints start at `pmpaddr_q` (about 12 to 14 cells) [estimate]; no cycle is added to the G11d/G11f build; no area is added. G11d's `pmp_written` value compare stays on the commit path (about 34 cells at TT; to be confirmed by DC). Parameter `PARA_TIMING_G25`. Verification: `project_support/reports/RV32_TIMING_REPORT.md` Section C.24.

#### 8.4.25 G15: HPDcache stage-1 paths

![G15 before and after](figures/timing_options/g15_hpdcache.svg)

**Figure 8.4-Z.** The victim lock match and the flush check before and after G15, with the late acknowledge.

*Path.* At 800 MHz TT, 421 endpoints of the HPDcache fail by up to 52 ps (report Part F and C.27.2):

| Group | Endpoints | Path | Cells |
|---|---:|---|---:|
| H1 | about 140 | random-victim LFSR -> victim way one-hot -> victim tag multiplexer -> 30-bit compare with the 16 coherence line locks (`st1_coh_victim_locked`) -> stage-1 decision -> replay-table allocation | 34 to 36 |
| H2 | 111 | memory write response -> LLC and AXI route -> `flush_check_hit` (its same-clock acknowledge term) -> stage-1 uncached decision -> uncached unit | 43 |

*Change.*
- **G15a.** `hpdcache_memctrl` exports the directory read tag of every way. `hpdcache_ctrl` matches each `{tag[w], set}` with the 16 locks in parallel with the victim selection (`st1_way_locked`) and selects the match with the victim way.
- **G15b.**
  - `hpdcache_flush` computes `flush_check_hit_o` from the registered entry state only.
  - `hpdcache_ctrl` registers the ordinary flush acknowledge.
  - `hpdcache_rtab` clears a flush dependency also with that registered acknowledge. Without this, an entry allocated in the acknowledge clock would wait forever, because the replay table clears dependencies only for entries that exist when the acknowledge arrives.

*Why it is exact or bounded.*
- G15a computes the same Boolean function, because the victim way is one-hot or zero; `G15-EQ` compares it with the reference in every clock.
- G15b changes behaviour only when a request meets the acknowledge clock of its line's write-back. The request then waits in the replay table and is released one clock later; `G15-LATEACK` counts these releases.

*Effect and cost.*
- About 8 to 10 cells leave the H1 path, and the H2 path starts at registered state [estimate, to be confirmed by DC].
- Cost: about 128 tag compares per hart (8 ways x 16 locks) and one acknowledge register.
- Measured on 2 harts at TP0 PIPE0:
  - `G15-EQ` 0 mismatches;
  - every non-floating-point test has an identical trace;
  - the late-acknowledge window was not reached (FLUSH-UC included).

Parameter `PARA_TIMING_G15`. Verification: `project_support/reports/RV32_TIMING_REPORT.md` Section C.27.

#### 8.4.26 G16: FP32 divide and square root

![G16 before and after](figures/timing_options/g16_fdiv.svg)

**Figure 8.4-AA.** The C910 radix-16 and E906 radix-4 divide/square-root loops.

*Path.* The C910 unit (`THMULTI`) iterates one radix-16 SRT step per clock: `bound_sel_reg` -> bound table -> digit selection -> remainder and on-the-fly quotient, 27 to 32 cells. Its 308 endpoints miss up to 11.8 cells at 1.282 ns SS, the largest deficit of any family.

*Change.* `fpu_wrap.sv` passes `DivSqrtSel = TH32` to FPnew. This selects the E906 FDSU, a radix-4 FP32 unit, which the upstream FPnew supports for FP32-only configurations. The RV32 profile is FP32-only (F, no D; range check `gen_bad_g16`). The NaN-boxing copy of the C910 wrapper (DEC-106) is then not instantiated.

*Results.*
- FDIV-RAND: FDIV.S and FSQRT.S over 64 operand pairs, 32 operands and the five rounding modes, with zero, subnormal, infinity and NaN operands, overflow and underflow. Results and fflags match an exact rational binary32 model (RISC-V rules) with G16 = 0 and 1. The model itself matches host IEEE arithmetic on 39,763 random cases.
- FDIV-LAT, a chain of 8 FDIV.S (x / 3.0) and 8 FSQRT.S (from 2.0): 234 clocks with the C910 unit and 301 with the E906 unit, so about +4 clocks per operation. With trivial operands (x / 1.0, sqrt(1.0)) the E906 unit is faster: 121 against 160 clocks.
- First-order CPI effect: about +0.1 % (0.0003 FDIV/FSQRT per instruction, base CPI 1.48).
- Timing effect [estimate]: the radix-4 step is about half as deep, to be confirmed by DC.

Parameter `PARA_TIMING_G16`. Verification: report Section C.27.

#### 8.4.27 G20: performance counters and PMU event sources

![G20 before and after](figures/timing_options/g20_counters.svg)

**Figure 8.4-AB.** The split counter with its exact view, the event register before the selector and the PMU source register at the source.

*Path.* At 800 MHz TT (report Part F, C.28.2):

| Group | Endpoints | Worst | Path |
|---|---:|---:|---|
| counter self-loops | 16 | −42 ps (`mcycle`), −20 ps (`mhpmcounter`) | 64-bit increment and write multiplexer |
| S11 event register | 12 | −52 ps | event source, e.g. I-cache miss after the ITLB and the fetch PMP, then the HPM selector |
| PMU sample registers (TP2) | 7 | −52 ps | CCU same-line lock stall and bank-conflict stall, CVA6 I-cache miss, then the inter-module route to the PMU |

At 600 MHz SS (PIPE 0), 24 counter clock-gate enables miss by about 12 cells.

*Change.*
- **G20a.** `mcycle`, `mhpmcounter3..8` and, with G10, `minstret` become two 32-bit halves `lo_q`, `hi_q` with a carry `c_q` pending into the high half. `mhpmcounter` also gets a pending increment `i_q`; `minstret` uses G10's `inc_q`. Software reads `view = {hi_q + (c_q | carry(lo_q + i_q)), lo_q + i_q}`. A write replaces one half of the view, applying the same rules as without G20 (`perf_counters` and `minstret` count nothing in a write clock; `mcycle` adds the increment of the write clock).
- **G20b** (PIPE_FULL). The 22 raw events and the 6 selectors are registered, and the selector follows them. The selected value is the same as the S11 register in every clock.
- **G20c** (TP2 only). `perf_event_o` is the registered raw vector, and the coherence fabric registers its CCU event counts. The PMU uses both without its own sample register, so it counts them in the same clock as before.

*Why it is exact.*
- Without a write, `view(t+1) = view(t) + inc(t)`, the same recurrence as the 64-bit register.
- At most 2 are counted per clock, so a wrap of the low half leaves `lo_q` at most 1, and `c_q` and the low carry are never 1 together.
- `G20-EQ` compares each view with the reference counter, which is still computed in simulation, in every clock. `G20B-EQ` compares the selected event with the S11 register.

*Effect and cost.*
- The self-loops become 32-bit increments, about 6 to 7 cells instead of 10 to 12 [estimate, to be confirmed by DC].
- The counter enables come from registers.
- The event register and the PMU sample lose the selector and the inter-module route, about 2 to 4 cells [estimate].
- The read multiplexers get one view incrementer per counter, in parallel with the address decode.
- About 1,500 to 2,000 gates per hart [estimate].
- The source paths themselves (fetch PMP, LSU forwarding, line-lock compare) belong to G11F, G18 and G23.

Parameter `PARA_TIMING_G20`; range checks `gen_bad_g20` in TOP, `perf_counters` and `m_vlsit_riscv_pmu`. The PMU parameter defaults to 0, so the 64-bit build is unchanged. Verification: report Section C.28.

#### G21: closed as covered by G24

![G21 loop before and after G24](figures/timing_options/g21_ptw_loop.svg)

**Figure 8.4-AC.** The `ptw_pptr_q` loop through the walker's PMP check without and with G24.

Without G24, a PMP refusal holds the address (`if (!ptw_allow) ptw_pptr_n = ptw_pptr_q`, `cva6_ptw.sv`). This closes a loop `ptw_pptr_q` -> PMP check (25 to 27 cells) -> `ptw_pptr_q`, which gave 48 endpoints at −0.337 ns at 600 MHz SS.

G24 (Section 8.4.23) uses the PMP result registered one clock earlier (`g24_allow_q`). The remaining inputs of the next address are registered (`data_rdata_q`, `ptw_lvl_q`, `vaddr_q`, `shared_tlb_*_q`), so G21 needs no RTL, no parameter and no cycle. The next DC run with `TIMING_G24 = 1` confirms it (report C.28.4).

#### 8.4.28 G23 and G23R: LLC internal handshakes

![G23 before and after](figures/timing_options/g23_llc.svg)

**Figure 8.4-AD.** The tag-store blocking from the look-ahead index (G23a) and the register stages on refill->merge (G23b), the miss path (G23c), AW/AR (G23d) and the LLC R channel (G23R).

*Path.* At 800 MHz TT with G7 (report Part F, C.29.2):

| Group | Endpoints | Worst | Path |
|---|---:|---:|---|
| L1: `desc_q`, `req_q`, `rw_spill` | about 190 | −47 ps | spill register -> tag-store `request_blocked` -> hit-miss ready chain -> merge and refill handshakes |
| L2: bloom counters | 79 | −47 ps | the same chain into the bloom filter of the miss detection |
| L3: miss counters | 34 | −45 ps | evict-unit ready -> miss handshake -> `cnt_up` |
| L4: AW/AR in-flight counters | 44 | −47 ps | channel splitter ready -> bypass demux -> AX handshake -> counters |
| L5: R in-flight counters | 58 | −44 ps | HPDcache R handshake -> G7 register -> LLC R counters |
| L6: W FIFO | 226 | −20 ps | AW handshake -> W routing |

*Change* (`PARA_TIMING_G23`, `VlsitG23` in the LLC files; `PARA_TIMING_G23R` in the cluster core):
- **G23a** (cycle-exact). The tag store computes `request_blocked` (part of the VLSIT deferred tag write) from `lookahead_index_i`, the index of the hit-miss input `desc_i` (0 and BIST mode before initialization), instead of from `req_i`. In every clock with `load_req` the index is the same, so `ready_o` and `load_req` are unchanged; the compare now runs from registers.
- **G23b.** A `spill_register` between the refill unit and the merge unit. `refill_done_i` of the tag store keeps the handshake of the refill unit, so the pending-entry release is unchanged. The refill descriptor reaches the merge unit one clock later.
- **G23c.** A `fall_through_register` on the miss path between the hit-miss unit and the evict unit; `miss_ready` becomes a flip-flop output. The line lock and the miss count are taken when the descriptor enters the register.
- **G23d.** A `fall_through_register` on AW and on AR between the bypass demultiplexer and the two channel splitters.
- **G23R** (requires `PARA_TIMING_G7` = 1). The G7 register on the LLC R channel becomes a `spill_register`, which cuts `valid` as well as `ready`.

*Ordering.*
- The miss counters (counted on entry to the G23c register) send a later hit with the same AXI ID to the miss path, so same-ID responses keep their order; a hit with another ID may overtake a waiting miss, as AXI allows.
- A register on the hit path was rejected: the refill of a later same-ID miss could overtake the buffered hit at the round-robin merge unit.
- G23b, G23d and G23R are FIFOs on one channel each and keep its order.

*Verification* (report C.29.11). `G23A-EQ` compares the look-ahead `request_blocked` with the original term in every clock with a request (simulation only). The `LLC-ORD` monitor of the test bench keeps a shadow of every DRAM word written through the LLC port and checks the data of every R beat and the R order per AXI ID. New tests LLC-MIX (hits, misses, refills and dirty evictions of both harts in flight) and PRB-RACE; regression with the options 0 and 1. Measured (2 harts, TP2 PIPE3): 36 functional tests and 6 SYNC tests pass with G23 = 0 and 1 and with G7 + G23 + G23R + G8b; `G23A-EQ` 0 mismatches in 72 runs (38,829 checks in the regression); `LLC-ORD` 0 mismatches in every run (23,402 compared beats in the 172 regression runs, 16,404 in each SYNC-LLC run).

*Effect and cost.*
- L1 to L4: the handshake chains start at registers (G23a, G23c, G23d) or end at a register (G23b) [estimate: about 8 to 12 cells shorter, to be confirmed by DC]. L5 (G23R): the R counters see a registered `valid`.
- Cycles: G23b +1 clock per LLC miss; G23c and G23d none while the register is empty; G23R +1 clock on every LLC read response. Measured: LD-LAT +21 clocks on 8 LLC misses. The trace of the LLC ports shows +1 clock per miss inside the LLC (memory R last to CPU R: 3 clocks instead of 2); the other 2 come from the test-bench memory, which raises ARREADY only every third clock (the 45-clock loop locks onto the worst phase). Whole tests +2.2 % (cold-start tests, every instruction fetch misses the LLC), SYNC-LLC +1.0 %.
- Area: one two-entry spill register for the refill descriptor, three one-entry fall-through registers (miss descriptor, AW, AR), one look-ahead compare; G23R adds one R stage (about 73 bits).

Parameters `PARA_TIMING_G23`, `PARA_TIMING_G23R`; range checks `gen_bad_g23` (TOP, `axi_llc_top`, `axi_llc_tag_store`) and `gen_bad_g23r` (TOP, requires G7). The LLC parameter defaults to 0, so the 64-bit build is unchanged. Verification: report Section C.29.

#### 8.4.29 G8b: probe admission without the stage-0 accept

![G8b before and after](figures/timing_options/g8b_probe.svg)

**Figure 8.4-AE.** The probe-busy answer of the HPDcache controller from registered terms and the admission clock that blocks stage 0.

*Path.* At 800 MHz TT (report C.29.4), 52 endpoints cross `coh_probe_line_busy_o`: tile-adapter line locks (34, −53 ps), the HPDcache probe engine (14, −52 ps) and the probe scheduler (4, −51 ps). The busy term contains `st0_req_accept & (st0_req_nline == coh_probe_query_nline_i)`, and `st0_req_accept` includes the core handshake, so the whole LSU request path (about 0.55 ns) lies in front of the probe admission.

*Change* (`hpdcache_ctrl.sv` only, `VlsitG8b`):
- `coh_probe_busy_reg` holds the busy terms that come from registers (stage 1, atomic, LR hold, flush allocation, MSHR, flush unit, uncached atomic).
- Admission flag: `g8b_adm_q <= coh_probe_query_valid_i & ~coh_probe_busy_reg & ~g8b_adm_q`.
- Busy output: `coh_probe_query_valid_i & (~g8b_adm_q | coh_probe_busy_reg)`. Without the flag the line is reported busy, which only delays the probe.
- In the admission clock (`g8b_blk = g8b_adm_q`) stage 0 accepts no core, scrub or replay request (valid and ready masked). `st0_req_accept` is then 0, so `coh_probe_busy_reg` equals the original formula exactly.

*Why it is correct.* Every admission happens in a clock in which the original formula, evaluated in the same state, also admits. `G8B-EQ` checks in every admission clock that stage 0 accepts nothing and that the busy answer equals the original formula (simulation only). The flag is never set two clocks in a row, so the core port loses at most every second clock and only while a probe waits on a line that is not busy; the LR hold of Section 14.10 still lets the SC enter.

*Effect and cost.* The busy-to-admission paths start at registers, about 15 to 18 cells instead of 37 to 44 [estimate]; the new stall input of stage 0 is a flip-flop. +1 clock per probe admission and one core clock lost per admission; probes occur on shared lines and on directory evictions. Measured: LD-LAT and the single-hart latency tests unchanged; DIR-PING +2.0 %, SYNC-LLC +1.5 % (admissions also come from directory evictions), PRB-RACE +28 % (both harts hit one line in every iteration); regression without PRB-RACE +0.6 %. Area: one flip-flop and the masks.

Parameter `PARA_TIMING_G8B`; range check `gen_bad_g8b` (TOP, `hpdcache_ctrl`). Verification: report Section C.29.


## 9. Data representation and arithmetic

| Quantity | Width | Encoding / range | Extension / truncation | Overflow / invalid behavior |
|---|---|---|---|---|
| Integer register | 32 | Two's complement | None | RV32 ISA rules |
| FP register | 32 | IEEE 754 binary32 | NaN-boxed with ones to 64 bits at the input of the 64-bit divide/square-root unit only (Section 14.5) | RV32F rules |
| Virtual address | 32 | Unsigned | Zero-extended to 64 at CMO tile ports | Sv32 page fault |
| Physical address (core) | 34 | Unsigned | Zero-extended to 64 on AXI | PMP/PMA access fault |
| Cache-line address (core) | 30 | PA[33:4] | Zero-extended to 52 in the cluster | Bits 51:30 nonzero on entry is an assertion failure |
| AXI data | 64 | As REF-001 | None | As REF-001 |
| Hart index | 2-bit vector index | 0 to PARA_CPU_NUM-1 | None | As REF-001 |

## 10. Detailed functional behavior

### 10.1 Modes and state transitions

All FSMs of REF-001 Section 10.1 (CCU context, CMO controller, HPDcache probe, AXI4-Lite bridge, miss permission, flush capture) are reused without change. The privilege modes M, S and U are as in REF-001; there is no 32-bit compatibility mode switching because XLEN is fixed.

### 10.2 Operations

| Operation | RV32 behavior | Difference from REF-001 |
|---|---|---|
| Integer and FP instructions | RV32IMFC + B + Zcb + Zicond + Zkn | No 64-bit forms (W-suffixed, LD/SD); no D |
| Atomics | LR.W, SC.W, AMO*.W; uncached AMO via AWATOP with 4-byte size | No .D forms; AXI exclusive and AWATOP paths unchanged |
| Counters | cycle/cycleh, instret/instreth, mhpmcounterN/mhpmcounterNh | 64-bit counters read as two 32-bit halves |
| Virtual memory | Sv32, 4 KiB and 4 MiB pages, 2-level walk, 32-bit PTE | Shorter walk than Sv39 |
| PMP | 8 entries, pmpaddr holds PA[33:2], NAPOT enabled | Address range 34-bit |
| CBO.CLEAN/FLUSH/INVAL, FENCE.I | Same CMO path; line address 30 bits zero-extended | None in protocol |
| MESI coherence, probes, owner writeback | As REF-001 Section 10.2.1 | None |

### 10.3 Waveform plan

The waveforms of REF-001 Section 10.3 apply. One RV32 waveform is added to the plan. Until it is drawn, its figure cell points to the base waveform WF-002, whose cycle behavior is identical.

| Waveform ID | Function / operation | Scenario | Signals shown | Figure | Confirmed by user |
|---|---|---|---|---|---|
| WF-101 | Dirty-owner transfer, RV32 | Hart 1 reads a line above 0x8000_0000 held dirty by hart 0 | Core 30-bit line address, cluster 52-bit line address, PREPARE/COMMIT, two 64-bit AXI W beats, grant | ![WF-002 base dirty-owner transfer](../specification/figures/waveforms/WF-002_mesi_dirty_owner.svg) (base waveform; RV32 differs only in the line-address width) | No |


### 10.4 Timing boundaries

The adapters add no register and no latency. Cycle behavior at every cluster interface is identical to REF-001.

### 10.5 End-to-end working flows and storage ownership

Unchanged from REF-001 Section 10.5.

## 11. Register and programming model

### 11.1 Canonical workbook and generator

The cluster CSR workbook and generated RTL are unchanged ([workbook](../specification/VLSIT_RISCV_CPU_Cluster_CSR.xlsx)). The AXI4-Lite port is 32-bit in both profiles.

### 11.2 Software programming and use flow

- Toolchain: `-march=rv32imafc_zba_zbb_zbc_zbs_zcb_zicond_zicbom_zkn` (adjust to the toolchain's spelling), `-mabi=ilp32f`.
- Boot: all harts start at i_boot_addr[31:0]; software branches on mhartid (REQ-XL-002).
- Fault records and PMU snapshots that hold line or physical addresses report the same fields as REF-001; the upper bits are zero.
- A 64-bit PMU counter read over AXI4-Lite uses the snapshot sequence of REF-001 Section 11.2, unchanged.

### 11.3 Field connections and storage ownership

Unchanged from REF-001 Section 11.3.

### 11.4 Access and update behavior

Unchanged from REF-001 Section 11.4.

### 11.5 ABI preservation

The register ABI is identical to the 64-bit cluster. Software can detect the profile from misa.MXL.

## 12. Error handling and recovery

Unchanged from REF-001 Section 12. A nonzero upper line-address bit at the tile input (I-X32-1) is a design error caught by SVA-101 in simulation and formal; it has no run-time recovery path.

## 13. Performance, power, and area

No measured number exists for this profile. The table states the expected direction of each change and its basis.

| Item | Expected effect | Basis |
|---|---|---|
| Integer register file | Half the flops: 31 x 32 instead of 31 x 64 bits per hart | Arithmetic |
| FP register file | Half the flops: 32 x 32 instead of 32 x 64 bits per hart | Arithmetic (RVD=0) |
| Cache tag SRAM | Tag width 22 instead of 44 bits in I-cache and D-cache | Section 8.3 |
| TLB tags, page walk | Narrower VPN (20 bits); 2-level walk | Section 8.3 |
| Sharer directory | No change by default. Bits 51:30 of every stored tag are constant zero; synthesis may remove them, otherwise an optional tag-width parameter saves 22 bits per entry (about 90,000 bits for 4,096 entries, INFERENCE) | Section 14.4 |
| Core critical path | Likely shorter (32-bit adders, multiplier, divider, TLB compare); size unknown | INFERENCE; to be measured with the REF-001 sweep |
| Software performance | About twice the instructions for 64-bit data operations; same IPC structure otherwise | ISA |
| Cluster bandwidth, coherence latency | Unchanged (same line, AXI width, CCU) | REQ-XL-009 |

## 14. RTL implementation contract

### 14.1 Required coding baseline

As REF-001 Section 14.1 (VLSIT_RTL_Design_Rule.md v2).

### 14.2 Source changes

| File | Change | Notes |
|---|---|---|
| rtl/common/modified/cva6/core/include/cv32a6_imafc_sv32_hpdcache_wb_config_pkg.sv | NEW (copy of the 64-bit package, Section 8.2) | Declares package cva6_config_pkg like the 64-bit file; only one of the two may be in a filelist |
| rtl/common/vlsit/cpu/m_vlsit_riscv_cpu_tile.sv | MODIFY: adapters of Section 6.3 and assertions SVA-101/02 | About 15 64-bit and 12 52-bit connection points; AXI slicing unchanged |
| RV32 filelist (new) next to rtl/non_coherence_cluster/filelist.f | NEW | Same as the 64-bit filelist except the configuration package |
| rtl/common/vlsit/coherence/m_vlsit_riscv_hpd_probe_engine.sv and its instance in rtl/common/modified/hpdcache/rtl/src/hpdcache.sv | MODIFY: parameter PARA_NLINE_W (default 52) replaces the fixed 52-bit line ports; the instance passes HPDcacheCfg.nlineWidth | Removes the 30-to-52-bit port width mismatch in RV32; 64-bit behavior unchanged. Implemented in rtl/rv32_profile/ |
| rtl/common/modified/cvfpu/src/fpnew_divsqrt_th_64_multi.sv | MODIFY in the copy rtl/rv32_profile/cvfpu/fpnew_divsqrt_th_64_multi.sv: the two operand inputs of the C910 divider are extended with ones instead of zeros (Section 14.5, DEC-106) | The RV32 filelist points to the copy; the 64-bit filelist keeps the original. In the 64-bit build WIDTH=64, so the extension is empty and both versions are identical |
| rtl/common/modified/hpdcache/rtl/src/hpdcache_ctrl.sv, hpdcache_rtab.sv and rtl/common/vlsit/coherence/m_vlsit_riscv_coh_fabric.sv | Shared with the 64-bit cluster; fixed by REF-001 DEC-046 and DEC-047 (merged 2026-11-27, REF-001 Section 14.7) | (1) an AMO no longer blocks probes after a Shared grant; (2) the RTAB fence holds while an AMO/uncacheable/CMO entry is queued; (3) a fabric context leaves DIR_UPDATE/DIR_CANCEL only on its own-tag handshake. Without them TC-07 deadlocks with 4 harts. `rtl/rv32_profile/hpdcache/hpdcache.sv` carries the same one-line connection as the 64-bit `hpdcache.sv` |
| rtl/rv32_profile/hpdcache/hpdcache.sv (RV32 copy of the HPDcache top) | MODIFY: REF-001 DEC-048, refill start withheld in a flush allocation clock (DEC-109, 2026-11-29) | The common `rtl/common/modified/hpdcache/rtl/src/hpdcache.sv` carries the same change for the 64-bit builds; the copies differ only in the `PARA_NLINE_W` connection |
| rtl/common/modified/hpdcache/rtl/src/common/hpdcache_fxarb.sv (NEW, modified copy of the third-party file) | MODIFY: a held grant is qualified with the request (BUG-001b, 2026-11-29), and the arbiter chooses again when the holder has withdrawn (BUG-034, 2026-12-26): `hold = wait_q & (\|(gnt_q & req_i))`, `gnt_o = hold ? gnt_q : gnt` (REF-001 DEC-049) | Removes the phantom LOAD accepted after a load withdrawn by a flush; identical while a requester holds its request; REF-001 Section 14.9 and Figure 14-9 |
| rtl/common/modified/cva6/core/cva6_mmu/cva6_tlb.sv and rtl/pipe_profile/common/modified/cva6/core/cva6_mmu/cva6_tlb.sv | MODIFY (verification only): the multiple-hit assertion is checked only on a translating lookup (BUG-001a, 2026-11-28) | With translation off every entry of the same page "hits" by construction (`match_asid` forced to 1) and the result is unused; no synthesized signal changes |
| rtl/pipe_profile/common/third_party/cva6/core/pmp/src/pmp_data_if.sv, rtl/pipe_profile/common/modified/cva6/core/cva6_mmu/cva6_mmu.sv, rtl/pipe_profile/common/modified/cva6/core/load_store_unit.sv (pipeline copies) | MODIFY: BUG-003 F1 to F4 (DEC-110, Section 14.6, 2026-12-02) | Applies to every pipeline build; the task-start RTL `rtl/rv32_profile` is not changed |
| Every other source | No change | Compiled with the RV32 package |

### 14.3 Tile adapter rules

- Outputs toward the cluster: `o_x_nline = 52'(w_core_x_nline)` (zero-extension), `o_cmo_req_vaddr = 64'(w_core_cmo_vaddr)`.
- Inputs toward the core: `w_core_x_nline = i_x_nline[29:0]`. The check that bits 51:30 are zero when the matching valid is high is SVA-101 in the verification bind file `verification/rv32_profile/sva/m_vlsit_riscv_cpu_tile_rv32_sva.sv` (design RTL holds no assertion, rule R-010).
- Boot and identity: `boot_addr_i = i_boot_addr[31:0]`, `hart_id_i = i_hart_id[31:0]`; SVA-102 in the same bind file checks `i_boot_addr[63:32] == 0` while reset is asserted.
- Widths come from header localparams `LPARA_CORE_XLEN` (= `cva6_config_pkg::CVA6ConfigXlen`), `LPARA_CORE_VLEN` (= XLEN) and `LPARA_CORE_NLINE_W` (30 for RV32, 52 for RV64, following `build_config_pkg.sv:38`), so the same tile source compiles for both profiles; in the 64-bit build every adapter is an identity connection (lint of the 64-bit TOP with this tile: 0 warnings, 2 and 4 harts).
- Implemented in `rtl/rv32_profile/cpu/m_vlsit_riscv_cpu_tile.sv`; the configuration package `rtl/rv32_profile/cva6/cv32a6_imafc_sv32_hpdcache_wb_config_pkg.sv` changes XLEN, RVD, DataUserWidth and the `VLEN` field (64 to 32).

### 14.4 Optional area optimization (not required)

Parameterize the stored tag width of `m_vlsit_riscv_sharer_directory` (currently `52 - 2 - SET_W`) from the line width actually used, after confirming in synthesis that the constant-zero bits are not already removed. This is a separate change that affects both profiles and is made in REF-001 first.

### 14.5 FPU divide/square-root operand boxing with FLEN=32 (DEC-106)

**Failure observed.** TC-03 of the RV32 testbench (TEST-104, 2 harts, 2026-11-25) returned the canonical NaN `0x7FC00000` for every FDIV.S and FSQRT.S (for example FDIV.S 7.0/2.0 gave `7FC00000` instead of `40600000`), and fflags read `00001` (NX) after exact operations. FADD.S, FMUL.S, FCVT.W.S and FLT.S on the same registers were correct, so the register file and the operand path were not at fault.

**Root cause.** CVA6 instantiates `fpnew_top` with the default divider `DivSqrtSel = THMULTI`, the T-Head C910 unit `ct_vfdsu_top`, which always works on 64-bit operands. The wrapper `fpnew_divsqrt_th_64_multi` sizes its operands with `WIDTH = max_fp_width(FpFmtConfig)`. With RVD=0 (DEC-102) the widest enabled format is FP32, so WIDTH=32, and the wrapper extended each operand to 64 bits with **zeros**:

```systemverilog
.dp_vfdsu_ex1_pipex_srcf0 ( {{(64-WIDTH){1'b0}}, srcf0_q} ),
.dp_vfdsu_ex1_pipex_srcf1 ( {{(64-WIDTH){1'b0}}, srcf1_q} ),
```

The C910 unit follows the RISC-V NaN-boxing rule (ISA Volume I, "NaN Boxing of Narrower Values"): a single-precision value held in a 64-bit register is valid only when bits 63:32 are all ones. `ct_vfdsu_prepare.v` lines 330-331 compute `ex1_operX_high_all1 = &ex1_operX[63:32]` for single format, and lines 370-377 mark the operand as a canonical NaN (`ex1_opX_cnan`) when those bits are not all ones. Every zero-extended FP32 operand is therefore read as NaN, and the unit returns the canonical NaN. In the 64-bit profile WIDTH=64, the extension is empty, and FP32 values arrive already NaN-boxed by the FPU, which is why the defect never appeared there. The upstream file `rtl/common/third_party/cvfpu/src/fpnew_divsqrt_th_64_multi.sv` (lines 353-354) has the same code: no upstream CVA6 configuration combines FLEN=32 with the THMULTI divider.

**Change.** In a copy used only by the RV32 build, `rtl/rv32_profile/cvfpu/fpnew_divsqrt_th_64_multi.sv`, the two operand inputs are extended with **ones**:

```systemverilog
.dp_vfdsu_ex1_pipex_srcf0 ( {{(64-WIDTH){1'b1}}, srcf0_q} ), // Input for operand 0, NaN-boxed
.dp_vfdsu_ex1_pipex_srcf1 ( {{(64-WIDTH){1'b1}}, srcf1_q} ), // Input for operand 1, NaN-boxed
```

`rtl/rv32_profile/filelists/cva6_rv32.Flist` points to the copy; the 64-bit filelist keeps the original file. No other line changes. The result path needs no change: the wrapper takes `unit_result[WIDTH-1:0]`, the C910 unit places a single result in bits 31:0, and the wrapper already reports `extension_bit_o = 1` (result NaN-boxed by the FPU).

**Why this change.** The C910 unit expects exactly the operand form that a 64-bit RISC-V FPU holds in its registers, so boxing with ones is the input contract of the unit, not a workaround. The change is two constant bits per operand: it adds no logic, no register and no latency, keeps the same divider as the 64-bit profile (same timing paths, same verification history), and is a no-op in the 64-bit build, so the 64-bit product cannot be affected. Alternatives considered:

| Option | Effect | Reason not chosen |
|---|---|---|
| Select `DivSqrtSel = TH32` (E906 32-bit divider) when FLEN=32, in a copy of `fpu_wrap.sv` | Correct results with a different divider | Different unit, latency and timing paths from the 64-bit profile; needs a new timing and verification baseline |
| Set RVD=1 (FLEN=64) | WIDTH becomes 64 and the issue disappears | Reverses DEC-102: adds the D extension, a 64-bit FP register file and area that the RV32 product does not need |
| Leave as is and document | None | FDIV.S and FSQRT.S return NaN, which violates REQ-XL-004 |

**Verification.** TEST-104 (TC-03) checks every divide and square-root result together with its own fflags value, so a correct flag cannot pass with a wrong result. The cases cover exact and inexact results, division by zero (DZ, signed infinity), 0/0 and the square root of a negative number (NV, canonical NaN), and the static rounding modes RNE, RTZ, RDN and RUP. Expected values come from an exact rational rounding model in `verification/rv32_profile/tests.py` (`f32_round`), cross-checked against the host IEEE 754 single-precision arithmetic for the RNE cases. Results are in Section 15.5.

### 14.6 Exception class and priority of data accesses (BUG-003, DEC-110)

![BUG-003 before and after](figures/timing_options/bug003_exc_priority.svg)

**Figure 14-1.** Exception selection of loads, stores, LR and AMOs before and after BUG-003, with the measured causes.

| Fix | Defect | Change | Reason |
|---|---|---|---|
| F1 | `pmp_data_if` replaced every MMU exception except a misalignment with a data access fault when the PMP decision was 0; with G11d the cached decision is 0 for an access without a translated page, so every walker page fault became an access fault; without G11d a page fault on a PMP-refused page did | the data access fault applies only to an access without an MMU exception | a translation fault has no physical access, so no PMP check applies (privileged ISA) |
| F2 | the walker's PMP fault of a store was a store access fault only for `PtLevels == 3` | a store/AMO access fault for every `PtLevels` | the cause follows the original access type |
| F3 | LR is executed by the store unit and was translated and PMP-checked as a store (W and D required, store causes) | `lsu_is_store` of the MMU excludes LR (`load_store_unit.sv`) | LR is a load-reserved read (RISC-V formal model: "LR faults like a normal load") |
| F4 | a misaligned LR raised a store/AMO address-misaligned exception | load address-misaligned (and the load page fault for an address overflow) | as F3 |

Evidence and verification: `project_support/reports/RV32_TIMING_REPORT.md` Section C.25 (tests PTW-PMP, PF-PRIO, PF-AMO; measured before the fix in three configurations, all pass after; every other test unchanged).

### 14.7 Interrupt CSRs, WFI, FP state, retired-instruction counter and load/store triggers (BUG-037 to BUG-041)

These rules apply to `rtl/common/modified/cva6/core` and, except the last one, to its copy in `rtl/pipe_profile`. No parameter selects them.

| Bug | Rule | Source | Implementation |
|---|---|---|---|
| BUG-037 | A write of mie, mip, mideleg, sie or sip (and of vsie, vsip, hie, hip, hvip and hideleg with H) takes effect for the next instruction: an interrupt that it enables is taken there, and one that it disables is not taken any more | Privileged ISA, interrupt conditions of mip and mie | `csr_regfile.sv` raises `flush_o` with the write, so younger instructions are decoded again |
| BUG-038 | An enabled interrupt that ends WFI is taken with `mepc` = address of the WFI + 4 | Privileged ISA, Wait for Interrupt | WFI flushes the pipeline when it retires, and `cva6.sv` gives no instruction to the decoder while the hart waits. A debug request that ends WFI is taken at the same place |
| BUG-039 | An instruction that raises an FP flag sets `mstatus.FS` to Dirty, also when its result goes to an integer register or nowhere | Privileged ISA, FS field | `csr_regfile.sv` also tests a non-zero flag write of the commit stage |
| BUG-040 | A write of minstret or minstreth replaces the increment of the writing instruction; nothing carries into the other half | Privileged ISA, hardware performance monitor | `csr_regfile.sv`; also the G10 and G20 counters |
| BUG-041 | A load or store trigger reports the matching instruction exactly once, also when it waits behind older loads and stores | Debug Specification, Sdtrig | `load_store_unit.sv` and `ex_stage.sv` give the trigger module the operation that the load or store unit works on, in its first cycle. Only builds with `Sdtrig` = 1 |

*Cost.* An interrupt CSR write and a WFI each cost one refill of the pipeline. The trigger comparator is now behind the `lsu_bypass` output and in front of the store unit; its timing has not been measured. No synthesis was run.

*Verification.* `t_rv32d_csr_irq_order`, `t_rv32d_trigger_lsu` and `t_rv32d_trigger_debug` in `verification/rv32_dual`.

## 15. Verification specification

### 15.1 Scope and strategy

Verification reuses the REF-001 environment and its independent reference models with an RV32 toolchain. The highest-risk area is the VLSIT-modified HPDcache path (probe engine, flush, CMO) running with a 32-bit word for the first time (REQ-XL-012). Lint, elaboration and the CPU regression shall be run for CFG-RV32-2 and CFG-RV32-4 before any other qualification claim.

### 15.2 Requirement-based test plan

| Test ID | Requirements | Stimulus | Expected result | Method | Configuration |
|---|---|---|---|---|---|
| TEST-101 | REQ-XL-001 | Elaborate the TOP with the RV32 filelist | Elaboration and lint clean; misa reads RV32 | Lint + directed | CFG-RV32-2/4 |
| TEST-102 | REQ-XL-002 | Boot all harts from one address; per-hart interrupt and debug requests | Each hart identifies itself and services its own vectors | Directed CPU | CFG-RV32-2/4 |
| TEST-103 | REQ-XL-003 | Execute RV64-only encodings | Illegal-instruction trap for each | Directed CPU | CFG-RV32-2 |
| TEST-104 | REQ-XL-004 | F arithmetic, fflags, D encodings; FDIV.S/FSQRT.S corner cases and rounding modes (Section 14.5) | Every F result bit-exact and checked with its own fflags value; D encodings trap | Directed CPU + exact rational rounding model | CFG-RV32-2 |
| TEST-105 | REQ-XL-005 | Sv32 page walks for 4 KiB and 4 MiB pages, faults, S/U transitions; Linux RV32 boot | Correct translation and faults; kernel reaches user space | Directed CPU + OS boot | CFG-RV32-2/4 |
| TEST-106 | REQ-XL-006 | Cached, uncached and MMIO accesses near 2^34 | AXI address bits 63:34 zero; same beat counts as 64-bit | Protocol checker | CFG-RV32-2 |
| TEST-107 | REQ-XL-007 | Probes, locks and grants on lines above 0x8000_0000 | Correct zero-extension and truncation; no assertion fires | Directed + SVA | CFG-RV32-2/4 |
| TEST-108 | REQ-XL-008 | Boot address with bits 63:32 zero and nonzero | Boot from bits 31:0; assertion fires for nonzero upper bits | Directed + SVA | CFG-RV32-2 |
| TEST-109 | REQ-XL-009 | Rerun the REF-001 coherence regression (base tests 002, 020 to 025, 044 to 049, 056, 058, 060) | Same pass criteria as REF-001 | Regression with RV32 programs | CFG-RV32-2/4 |
| TEST-110 | REQ-XL-010 | Compare the TOP port list and CSR map with REF-001 | Identical | Script comparison | AXI TOP |
| TEST-111 | REQ-XL-011 | Region tables with entries ending at and above 2^34 | At the bound accepted; above rejected or flagged | Elaboration check | CFG-RV32-2 |
| TEST-112 | REQ-XL-012 | Dirty-owner transfer, flush, CBO and FENCE.I with 32-bit HPDcache words | Line data identical to the reference model; two 64-bit W beats per line | Directed + scoreboard | CFG-RV32-2/4 |
| TEST-113 | REQ-XL-013 | Read 64-bit counters across a low-word carry; PMU event counting | Consistent high/low values; PMU counts match events | Directed + PMU scoreboard | CFG-RV32-2 |
| TEST-114 | REQ-XL-014 | Elaborate profiles 0, 1 and 2 for 2 and 4 harts | Lint clean for all six combinations | Lint | CFG-RV32-2/4 |

### 15.3 Assertions and coverage

| ID | Property | Kind | Requirement |
|---|---|---|---|
| SVA-101 | Bits 51:30 of every valid line address entering the core are zero | assert | REQ-XL-007 |
| SVA-102 | Bits 63:32 of i_boot_addr are zero while reset is asserted | assert | REQ-XL-008 |
| SVA-103 | AXI address bits 63:34 issued by each hart are zero | assert | REQ-XL-006 |
| SVA-104 | A coherence-fabric context leaves DIR_UPDATE only on the directory update handshake of its bank that carries its own tag (testbench assertion A46, required in TC-04 to TC-07) | assert | REQ-XL-009; REF-001 DEC-047 |
| SVA-105 | A coherence-fabric context leaves DIR_CANCEL only when it holds no reservation or on the cancel handshake that carries its own tag (A47) | assert | REQ-XL-009; REF-001 DEC-047 |

All properties and coverage thresholds of REF-001 Section 15.3 apply.

### 15.4 Formal, CDC, and RDC

As REF-001 Section 15.4, run on CFG-RV32-2. No new CDC or RDC crossing exists.

### 15.5 Simulation results

Testbench `verification/rv32_profile/` (Verilator 5.053, `--timing --assert`, timing profile 0). Detailed results, assertion counts and fault qualification are in `verification/rv32_profile/REPORT.md`; engineer review is tracked in `REVIEW_LEDGER.md`.

| Date | Configuration | Result | Notes |
|---|---|---|---|
| 2026-11-25 | 2 harts, before DEC-106 | TC-01, 02, 04 to 10 PASS; TC-03 FAIL | FDIV.S/FSQRT.S return canonical NaN (Section 14.5) |
| 2026-11-26 | 2 harts, with DEC-106 | TC-01 to TC-10 PASS (TC-03: 76 checks, 0 failed) | Controlled fault 7 (FPU flags forced to zero) detected by 12 flag checks |
| 2026-11-26 | 4 harts, with DEC-106 | TC-01, 02, 03 PASS; TC-04 to 06, 08 to 10 PASS on 2026-11-25 (the divider change does not touch their paths); TC-07 FAIL (hang) | TC-07 hang is open: OPEN-X32-CBO4 |
| 2026-11-26 | Same testbench on the original 64-bit cluster | 2 harts: TC-04 to 07 PASS; 4 harts: TC-07 FAIL (same hang) | The hang is in the shared cluster: OPEN-X32-CBO4 |
| 2026-11-26 | With DEC-107 (REF-001 DEC-046) | RV32 2 harts: TC-01 to 10 PASS, waveforms bit-identical; RV32 4 harts: TC-01 to 06, 08 to 10 PASS, TC-07 FAIL at FENCE.I (defect 3); 64-bit 2 and 4 harts: TC-04 to 07, 09, 10 PASS | Remaining RV32 hang: OPEN-X32-CBO4 / REF-001 OPEN-DIR-UPD-TAG |
| 2026-11-26 | With DEC-107 and DEC-108 (REF-001 DEC-046, DEC-047) | RV32 2 and 4 harts: TC-01 to TC-10 PASS (TC-07 also with 2 and 3 harts in the barrier); 64-bit 2 and 4 harts: TC-04 to 07, 09, 10 PASS; 36 existing 64-bit suite runs PASS | OPEN-X32-CBO4 closed. Assertion SVA-104 (fabric tag check) qualified: fails on the unfixed fabric at the defect cycle |

During the DEC-106 rerun, one test defect was found and fixed: the original TC-03 read fflags after FCVT.W.S 3.75 (RTZ) and expected 0, but the conversion is inexact and must set NX. The check now reads fflags before the conversion (0 expected) and after it (NX expected).

### 15.6 Scripted acceptance evidence (2026-12-02)

| Test | Script | Result |
|---|---|---|
| TEST-110 | `verification/rv32_profile/test110/test110.py` | PASS: the TOP of both RV32 filelists has the 111 ports of the base TOP with equal names, directions and ranges; both use the same CSR block source `rtl/common/vlsit/csr/RTL/m_vlsit_cpucl_csr.sv` with equal instance parameters |
| TEST-111 | `verification/rv32_profile/test111/test111.py` | PASS 6 of 6: region ending exactly at 2^34 accepted; ending at 2^34 + 16, base at 2^34, and a 64-bit sum overflow rejected at elaboration; the 64-bit build accepts a region ending at 2^40 |
| TEST-114 | `verification/rv32_profile/test114/test114.py` | PASS 18 of 18 with 0 warnings and 0 errors: task-start filelist, pipeline PIPE 0 and pipeline PIPE 3 with all options, each at timing profiles 0, 1, 2 with 2 and 4 harts (`test114/evidence/2026-12-02/manifest.json`) |
| TEST-113 (TC-11) | `verification/pipe_profile/tests_g.py` TC-11 (AXI4-Lite doorbell of the pipeline testbench) | PASS with 2 harts at TP0 PIPE0: counter 0 counts exactly the 21 committed stores of hart 1, snapshot done, selector readback and AXI responses correct; 4 harts not yet run |

## 16. DFT and testability

Unchanged from REF-001 Section 16, including the DFT hand-off and PD-05. Scan insertion, memory BIST and test modes are owned by the SoC DFT plan; this package contains no DFT-specific RTL, and no DFT sign-off has been run for the RV32 profile.

## 17. Physical design and timing integration

### 17.1 Timing constraints and budgets

Same constraints and interface contract as REF-001 Section 17.1. The accepted period is found with the same sweep (REF-001 Section 8.3, PD-01). The planning period of PD-01 (3.5 ns) applies until the RV32 sweep exists.

### 17.2 Physical assumptions

Unchanged from REF-001 Section 17.2. SRAM tag macros of the L1 caches are narrower (Section 8.3).

## 18. Security, safety, and reliability

Unchanged from REF-001 Section 18. PMP covers a 34-bit physical space; regions above it are unreachable.

## 19. Requirement-to-verification traceability

| Requirement ID | RTL module/location | Test/property | Verification method / analysis | Configuration |
|---|---|---|---|---|
| REQ-XL-001 | RV32 configuration package, RV32 filelist | TEST-101 | Elaboration, lint, misa read | CFG-RV32-2/4 |
| REQ-XL-002 | m_vlsit_riscv_cpu_tile_array | TEST-102 | Directed CPU | CFG-RV32-2/4 |
| REQ-XL-003 | CVA6 decoder and CSR file | TEST-103 | Directed CPU | CFG-RV32-2 |
| REQ-XL-004 | CVA6 FPU | TEST-104 | Directed CPU + model | CFG-RV32-2 |
| REQ-XL-005 | CVA6 MMU | TEST-105 | Directed CPU + OS boot | CFG-RV32-2/4 |
| REQ-XL-006 | Tile AXI slicer | TEST-106, SVA-103 | Protocol checker | CFG-RV32-2 |
| REQ-XL-007 | Tile line-address adapter | TEST-107, SVA-101 | Directed + SVA | CFG-RV32-2/4 |
| REQ-XL-008 | Tile virtual-address adapter | TEST-108, SVA-102 | Directed + SVA | CFG-RV32-2 |
| REQ-XL-009 | All reused cluster blocks | TEST-109 | Regression | CFG-RV32-2/4 |
| REQ-XL-010 | AXI TOP, CSR | TEST-110 | Script comparison | AXI TOP |
| REQ-XL-011 | Region table, configuration package | TEST-111 | Elaboration check | CFG-RV32-2 |
| REQ-XL-012 | HPDcache and probe engine | TEST-112 | Directed + scoreboard | CFG-RV32-2/4 |
| REQ-XL-013 | CVA6 CSR file, perf_counters, PMU | TEST-113 | Directed + scoreboard | CFG-RV32-2 |
| REQ-XL-014 | TOP with timing profiles | TEST-114 | Lint | CFG-RV32-2/4 |

## 20. Assumptions, dependencies, and decisions

| ID | Type | Content | Impact | Status |
|---|---|---|---|---|
| DEC-101 | Decision | Change only XLEN (and VLEN) of the CVA6 configuration; keep every other field unless a row of Section 8.2 says otherwise | Minimal core change | Confirmed by the designer, 2026-11-25 (RV32 change plan v1) |
| DEC-102 | Decision | RVD=0 (F only, ABI ilp32f); keep ZKN=1 (aes.sv has an RV32 path, aes.sv:76, 195); keep PerfCounterEn=1 | Avoids an unproven RV32D FPU form; keeps crypto and PMU | Confirmed by the designer, 2026-11-25 (RV32 change plan v1) |
| DEC-103 | Decision | Keep AXI 64-bit address and data, 4-bit ID, and pin AxiUserWidth at 64 | AXI records and every cluster AXI port unchanged | Confirmed by the designer, 2026-11-25 (RV32 change plan v1) |
| DEC-104 | Decision | Adapt widths only inside the tile (zero-extend out, truncate in, assert) | No change to CCU, directory, LLC, router | Confirmed by the designer, 2026-11-25 (RV32 change plan v1) |
| DEC-105 | Decision | Reuse every cluster block, port list and CSR map without change | One shared source base for both profiles | Confirmed by the designer, 2026-11-25 (RV32 change plan v1) |
| DEC-106 | Decision | Keep the C910 divide/square-root unit (`DivSqrtSel = THMULTI`) and NaN-box its FP32 operands with ones to 64 bits (Section 14.5) | Correct FDIV.S/FSQRT.S with FLEN=32; same divider, latency and area as the 64-bit profile; no change to the 64-bit build | Confirmed by the designer, 2026-11-26 (RV32 change plan v3) |
| DEC-107 | Decision | Adopt REF-001 DEC-046 (HPDcache coherent-atomic deadlock fix F1 and F2) in the RV32 profile: `rtl/rv32_profile/hpdcache/hpdcache.sv` passes the grant uniqueness, and `rtl/rv32_profile/filelists/hpdcache_rv32.Flist` uses the fixed `hpdcache_ctrl.sv` and `hpdcache_rtab.sv` (merged into `rtl/common/` on 2026-11-27) | Removes the two TC-07 deadlocks of Section 15.5; behavior with 2 harts unchanged (bit-identical waveforms) | Confirmed by the designer, 2026-11-26 (change plan `doc/specification/HPDCACHE_ATOMIC_DEADLOCK_CHANGE_PLAN.md` v1) |
| DEC-108 | Decision | Adopt REF-001 DEC-047 (fabric DIR_UPDATE/DIR_CANCEL tag check): `rtl/rv32_profile/filelists/filelist_vlsit_cluster_rv32.f` uses the fixed `m_vlsit_riscv_coh_fabric.sv` (merged into `rtl/common/` on 2026-11-27) | Removes the lost directory update and set-reservation leak; TC-07 passes with 4 harts | Confirmed by the designer, 2026-11-26 (change plan v2) |
| DEC-110 | Decision | BUG-003 F1 to F4 (Section 14.6) in the pipeline copies of `pmp_data_if.sv`, `cva6_mmu.sv` and `load_store_unit.sv`, for every pipeline build without a parameter | ISA-conformant exception class and priority of data accesses; builds without the corrected cases are cycle-identical | Approved by the designer on 2026-12-02 (report C.25 version 2) |
| DEC-109 | Decision | Adopt REF-001 DEC-048 (HPDcache: no refill start in a flush allocation clock) in `rtl/rv32_profile/hpdcache/hpdcache.sv`. All RV32 builds, including the pipeline build `rtl/pipe_profile`, compile this copy through `rtl/rv32_profile/filelists/hpdcache_rv32.Flist`, not the common file | Removes the data-array conflict found as BUG-002 (TEST-065 of REF-001 fails at profile 2 with pipeline PIPE 1 to 3 before the fix, passes after; RV32 regression 28/28 PASS at profiles 0 and 2; REF-001 Section 14.8) | Approved by the designer on 2026-11-29 |
| ASM-101 | Assumption | Target software is RV32 Linux (Sv32) or an RV32 RTOS; RAM sized for Sv32 | Defines feature set | Proposed |
| DEP-101 | Dependency | Same PDK, SRAM, SDC, corner and workload inputs as REF-001 | PPA and timing | Open |

### 20.1 Open items

| ID | Issue | Next action |
|---|---|---|
| OPEN-X32-HPD | RV32 lint (2026-11-26, Verilator 5.053) is clean for 2 and 4 harts and timing profiles 0, 1 and 2, with 68 per-line waivers of upstream XLEN/Sv39 constant-selection patterns (`rtl/rv32_profile/lint/rv32_upstream_waivers.md`), the probe engine parameterized and the divider copy of Section 14.5. Directed simulation passes on 2 harts (Section 15.5) | Close after TC-07 on 4 harts (OPEN-X32-CBO4) and TC-11/TC-12 |
| OPEN-X32-USER | AxiUserWidth=64 with XLEN=32 is a configuration no upstream package uses; CVA6 may assume user width equals XLEN somewhere | Confirm in lint and TEST-106; fall back to recomputing the AXI slice offsets |
| OPEN-X32-OS | No RV32 Linux image or RTOS port is selected; TEST-105 (boot to user space) has no evidence | Product owner selects the software stack (report C.26 A6) |
| OPEN-X32-PPA | DC trial runs exist (600 MHz SS tp0/1/2, 800 MHz TT with G2 to G7; report Parts B and F); none closes timing, none uses all options, no power and no physical sign-off | Rerun with all options and realistic constraints (report C.26 A7) |
| OPEN-X32-PMU | TC-11 (cluster PMU through AXI4-Lite, TEST-113) passes with 2 harts (Section 15.6); 4 harts and the option matrix not yet run | Run TC-11 with 4 harts and all options (report C.26.5) |
| OPEN-X32-SDC | The synthesis constraint file exists only on the synthesis server (`asic/blocks/cluster_rv32_pipe/sdc/constraint.sdc`) | Copy it into the repository (report C.26 A7) |
| OPEN-X32-PATH | The repository filelists keep the absolute paths of one workstation (shared by many flows); the verification scripts build from a per-checkout flat filelist with a source manifest (`scripts/flat_filelist.py`, report C.26.5 A9) | The synthesis server flow may adopt the same tool |
| OPEN-X32-DIR | Directory tag bits 51:30 are constant zero | Check synthesis; decide on Section 14.4 |

## 21. Glossary

| Term | Meaning |
|---|---|
| RV32 / RV64 | RISC-V base integer ISA with 32-bit / 64-bit registers (XLEN) |
| PLEN, VLEN | Physical and virtual address widths of the core |
| Sv32, Sv39 | RISC-V page-table formats for 32-bit and 39-bit virtual addresses |
| ilp32f | RV32 ABI: 32-bit int, long and pointer; single-precision float in FP registers |
| Line address (nline) | Physical address without the 4 byte-offset bits of a 16-byte line |
| Base / REF-001 | The 64-bit cluster specification that this document extends |

## 22. References used to shape this template

- REF-001 to REF-005 in Section 2.1.
- RTL evidence read for this draft: `build_config_pkg.sv` (derived widths), `cva6.sv` (port widths), `cva6_hpdcache_subsystem.sv` (word width), `aes.sv` (RV32 path), `m_vlsit_riscv_cpu_tile.sv` (tile ports and AXI record slicing).
