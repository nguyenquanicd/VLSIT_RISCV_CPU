// TEST-111 (REQ-XL-011): elaboration wrapper of the cluster TOP with a two-entry address-region table.
// Region 0 is the default cacheable window [0x8000_0000, +1 GiB); region 1 is an MMIO region whose base and size
// are given by the parameters below (defaults: a legal region below 2^34). Used only by test111.py (lint only).
// 2026-12-02 - Quan Nguyen and Claude - VLSI Technology page: report C.26 A1-T.
module test111_wrap #(
  parameter logic [31:0] R1_BASE_HI = 32'd0,
  parameter logic [31:0] R1_BASE_LO = 32'h1000_0000,
  parameter logic [31:0] R1_SIZE_HI = 32'd0,
  parameter logic [31:0] R1_SIZE_LO = 32'h0001_0000
);
  m_vlsit_riscv_cluster_axi_top #(
    .PARA_ADDR_REGION_NUM(32'd2),
    .PARA_ADDR_REGION_BASE_LO('{default:32'd0, 0:32'h8000_0000, 1:R1_BASE_LO}),
    .PARA_ADDR_REGION_BASE_HI('{default:32'd0, 1:R1_BASE_HI}),
    .PARA_ADDR_REGION_SIZE_LO('{default:32'd0, 0:32'h4000_0000, 1:R1_SIZE_LO}),
    .PARA_ADDR_REGION_SIZE_HI('{default:32'd0, 1:R1_SIZE_HI}),
    .PARA_ADDR_REGION_TYPE('{default:32'd0, 1:32'd2})
  ) u_dut ();
endmodule
