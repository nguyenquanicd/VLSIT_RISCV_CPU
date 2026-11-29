# Báo cáo hợp nhất: vấn đề, điểm sửa và review

Ngày lập: 2026-11-29. Ngôn ngữ: tiếng Việt, giữ nguyên thuật ngữ và định danh tiếng Anh.
Phạm vi từ 2026-11-29: **chỉ cluster/core 32-bit**; bản 64-bit không còn được mô phỏng hay lint trong công việc mới (kết quả 64-bit cũ giữ nguyên trong báo cáo).
Trạng thái repository: cập nhật 2026-11-29 sau commit `93772c3` (tùy chọn timing G2 đến G5); bản sửa BUG-002 nằm ở commit kế tiếp.

## 0. Bảng tổng hợp (bug ID, fix ID, mô tả, đường dẫn RTL)

Cách đọc: **Bug / vấn đề** là mã của vấn đề; **Fix** là mã điểm sửa. Cột "RTL" ghi đường dẫn RTL đã sửa hoặc đã thêm. Trạng thái dùng sáu giá trị: `FIXED` (đã sửa và kiểm chứng), `IMPL` (đã cài đặt, kiểm chứng chưa đủ), `PLAN` (đã có kế hoạch, chưa sửa), `DROP` (bỏ theo quyết định), `NO-RTL` (xử lý bằng tham số, script hoặc spec, không đổi RTL), `OPEN` (chưa xử lý).

### 0.1 Lỗi (defect) trong RTL

| Bug ID | Fix ID | Mô tả | Trạng thái | RTL đã sửa |
|---|---|---|---|---|
| BUG-001a | FIX-001a | Assertion `More then one hit in TLB` trong `cva6_tlb` dừng mô phỏng khi dịch địa chỉ tắt (M-mode sau ECALL) mà hai entry khác ASID cùng khớp địa chỉ; kết quả TLB không được dùng lúc đó nên là assertion kiểm sai điều kiện | **FIXED** | `rtl/common/modified/cva6/core/cva6_mmu/cva6_tlb.sv` (sửa tại chỗ: +4 −1 dòng) và bản copy `rtl/pipe_profile/common/modified/cva6/core/cva6_mmu/cva6_tlb.sv` |
| BUG-001b | FIX-001b | Request "ma" ở HPDcache: `hpdcache_fxarb` giữ quyền cấp khi requester đã rút request (load bị flush lúc `ready` thấp); controller nhận payload rảnh (LOAD, size 3, byte enable 0) và assertion `bad SIZE for request` báo lỗi | **FIXED** (duyệt và cài đặt 2026-11-29) | file mới `rtl/common/modified/hpdcache/rtl/src/common/hpdcache_fxarb.sv` (bản copy của file third-party, `gnt_o = wait_q ? (gnt_q & req_i) : gnt`); filelist `rtl/common/filelists/cva6_flush_path/hpdcache_modified.Flist` và `rtl/rv32_profile/filelists/hpdcache_rv32.Flist` trỏ tới bản copy; file third-party giữ nguyên |
| BUG-002 | FIX-002 | Hai bên cùng dùng mảng data của HPDcache: bộ flush đọc word đầu ngay trong chu kỳ được cấp quyền (trước khi `flush_busy` lên), mà trong cùng chu kỳ đó stage logic cấp quyền cho một refill; chu kỳ sau refill ghi trong lúc flush đọc word thứ hai, assertion `concurrent_data_access_assert` báo lỗi. Thấy với probe flush coherence (002a, test `DIR-SET` ở profile 2, PIPE 1 đến 3); flush đẩy line bị thay ra theo DEC-036 có cùng khe hở (002b, suy ra từ mã nguồn). Sửa: bộ refill không bắt đầu trong chu kỳ có flush được cấp quyền (`refill_req_ready_mh = refill_req_ready & ~(flush_alloc & flush_alloc_ready)`) | **FIXED** (duyệt 2026-11-29; `DIR-SET` từ hỏng thành đạt, RTL gốc 28/28 đạt, hồi quy không đổi số chu kỳ) | `rtl/rv32_profile/hpdcache/hpdcache.sv` (mọi build 32-bit) và `rtl/common/modified/hpdcache/rtl/src/hpdcache.sv` (build 64-bit), mỗi file +8 −2 dòng code; spec: REF-001 DEC-048 mục 14.8 và TEST-065, spec RV32 DEC-109 |

### 0.2 Vấn đề timing (từ báo cáo timing) và các điểm sửa

Các fix này **thêm** tùy chọn pipeline vào thư mục mới `rtl/pipe_profile/` (tham số `PARA_TIMING_PIPE`, 0 đến 3); RTL gốc không đổi. Mọi đường dẫn dưới đây nằm trong `rtl/pipe_profile/`.

| Vấn đề | Fix ID | Mô tả điểm sửa | Trạng thái | RTL đã thêm/sửa |
|---|---|---|---|---|
| A-1, F-2 (FPU FMA và cast quá sâu, đầu ra FPU đi thẳng vào forwarding) | FIX-S2 | Thêm thanh ghi đầu ra: `LAT_COMP_FP32` 2→3, `LAT_CONV` 2→3, `LAT_COMP_FP64` 3→4 khi `VlsitPipe >= 1` | **IMPL** | `common/modified/cva6/core/fpu_wrap.sv` |
| A-2 (lookup sharer directory 30 đến 43 tầng) | FIX-S3 | Thanh ghi request lookup trước bước kiểm tra điều kiện, mỗi bank | **IMPL** | `common/vlsit/coherence/m_vlsit_riscv_sharer_directory.sv` |
| A-2 (đường ghi PLRU, profile 0/1) | FIX-S8 | Ghi PLRU của lookup hit trễ một chu kỳ khi `PIPE_FULL` và đọc directory bất đồng bộ | **IMPL** | `common/vlsit/coherence/m_vlsit_riscv_sharer_directory.sv` |
| A-3, F-3 (PMP/TLB, CSR → scoreboard) | FIX-S4 | Tính sẵn mask và base NAPOT của PMP lúc ghi `pmpaddr`, đăng ký lại, `pmp_entry` dùng khi `VlsitPipe >= 2` | **IMPL** | `common/modified/cva6/core/csr_regfile.sv`, `common/third_party/cva6/core/pmp/src/pmp_entry.sv`, `pmp.sv`, `pmp_data_if.sv` (+ truyền cổng qua `cva6.sv`, `ex_stage.sv`, `load_store_unit.sv`) |
| A-3 (`satp.asid → npc_q`) | FIX-S7 | Cờ ASID-match theo từng entry TLB, tính từ ASID kế tiếp (`satp_d`) và tag kế tiếp | **IMPL** | `common/modified/cva6/core/cva6_mmu/cva6_tlb.sv`, `csr_regfile.sv` (+ `cva6.sv`, `ex_stage.sv`, `load_store_unit.sv`, `cva6_mmu.sv`) |
| A-6 (`i_axil_bready` → FIFO của CSR) | FIX-S5 | `spill_register` trên kênh B và R của AXI4-Lite khi `PARA_TIMING_PIPE >= 1` | **IMPL** | `non_coherence_cluster/m_vlsit_riscv_cluster_axi_top.sv` |
| (sự kiện perf counter, nhỏ) | FIX-S11 | Đăng ký sự kiện trước bộ đếm khi `PIPE_FULL` | **IMPL** | `common/modified/cva6/core/perf_counters.sv` |
| A-8 (multiplier 64×64 một chu kỳ) | FIX-S6 | Thêm tầng sau multiplier trong `mult.sv` | **DROP** (người dùng quyết định 2026-11-28): làm treo chuỗi MUL phụ thuộc, vì `issue_read_operands.sv:345-352` chỉ chặn ALU đúng một chu kỳ sau MUL | không có RTL; `mult.sv` không được copy |
| A-4, A-5, F-5 (reset, biên AXI, profile 2 kém trên FPGA) | FIX-S1 | Chọn `PARA_TIMING_PROFILE`: 2 cho ASIC, 1 cho FPGA | **NO-RTL** (tham số đã có) | không |
| A-7 (auto clock gating, 6.218 ICG) | FIX-S9 | Script DC tùy chọn, mặc định tắt; bản đã hiệu chỉnh: tắt gating không rút ngắn cone enable | **NO-RTL**, chưa chạy thử | `verification/pipe_profile/dc/s9_exclude_directory_clock_gating.tcl` (ngoài cây RTL) |
| (mục tiêu tần số) | FIX-S10 | Đặt mục tiêu khớp thực tế (~400 MHz baseline) | **NO-RTL** | không |
| F-1 (SRAM của L1 và directory là flip-flop, BRAM = 0) | (đề xuất FP4 của báo cáo timing) | Ánh xạ SRAM vào BRAM/URAM | **OPEN** (chưa làm) | không |
| A-9, F-4 (không có wire delay, clock phân phối rộng) | — | Giới hạn của dữ liệu / phụ thuộc F-1 | **OPEN** | không |

### 0.3 Vấn đề đặc tả và kiểm chứng (campaign `rv32_dual`)

| Vấn đề | Fix ID | Mô tả | Trạng thái | Nơi sửa (không phải RTL) |
|---|---|---|---|---|
| Q-G3-01 (tham số bảng vùng địa chỉ của TOP chưa có trong spec) | FIX-Q3-01 | Thêm văn bản tham số vào REF-001 rev 0.40, mục 14.4.20 (mô tả đúng hành vi RTL hiện có) | **FIXED** (spec) | `doc/specification/VLSIT_RISCV_DUAL_QUAD_CPU_CLUSTER_HDS.md`; bản duyệt `doc/specification/DRAFT_REGION_TABLE_PARAMETERS.md` |
| Q-G0-01 đến Q-G0-16 (khoảng trống đặc tả) | — | 16 câu hỏi, đã trả lời hết; Q-G0-11 đã được chủ dự án xác nhận ở G0; 3 mục còn phụ thuộc bên ngoài (xem 5) | 13 đóng, 3 mở | `verification/rv32_dual/docs/00_plan/spec_gaps.md`, `question_log.md` |

Không có mục nào trong 0.3 sửa RTL.

## 1. Phạm vi và nguồn

Báo cáo này **hợp nhất có chọn lọc ba báo cáo** của đợt làm việc 2026-11-27 đến 2026-11-29:

| Mã | Báo cáo nguồn | Nội dung lấy vào đây |
|---|---|---|
| [A] | `project_support/reports/timing_analysis_2026-11-28/TIMING_ANALYSIS_REPORT.md` | nguyên nhân timing A-1..A-9, F-1..F-5, đề xuất fix, suy luận cho bản 32-bit |
| [B] | `project_support/reports/pipe_profile_2026-11-28/rtl_ip_report.md` | profile `PARA_TIMING_PIPE`, BUG-001a/b, kết quả lint và mô phỏng |
| [C] | `verification/rv32_dual/docs/00_plan/` và `01_qualification/` | phạm vi campaign, khoảng trống đặc tả, kết quả qualification, hồ sơ gate |

Không lấy vào: các bảng sinh tự động của [B] (hierarchy 120 module, bảng cổng của mọi module, sơ đồ Mermaid; khoảng 4.000 dòng) và các báo cáo cũ hơn trong `project_support/reports/` (khoảng 20 thư mục, ngày 2026-11-16, về các lần sửa coherence, CMO, AXI trước đó). Nếu cần hợp nhất cả các báo cáo cũ, bạn nói để tôi bổ sung.

## 2. Thống kê vấn đề

### 2.1 Số lượng theo loại và trạng thái

| Loại | Tổng | FIXED | IMPL | PLAN | DROP | NO-RTL | OPEN |
|---|---:|---:|---:|---:|---:|---:|---:|
| Lỗi RTL (BUG) | 2 | 2 | 0 | 0 | 0 | 0 | 0 |
| Nguyên nhân timing (A-1..A-9, F-1..F-5) | 14 | 0 | 6 | 0 | 1 | 4 | 3 |
| Khoảng trống đặc tả (Q-G0-01..16, Q-G3-01; cột FIXED = đã đóng) | 17 | 14 | 0 | 0 | 0 | 0 | 3 |

Cách đếm nguyên nhân timing (mỗi nguyên nhân tính một lần, theo kết quả xử lý tốt nhất): `IMPL` = A-1, A-2, A-3, A-6, F-2, F-3; `DROP` = A-8 (một phần: multiplier bị bỏ, các thành phần khác của A-8 chưa xử lý); `NO-RTL` = A-4, A-5, A-7, F-5; `OPEN` = A-9, F-1, F-4.
Khoảng trống đặc tả: 13 trong 16 câu Q-G0 đã đóng (kể cả Q-G0-11, đã được chủ dự án xác nhận ở G0 ngày 2026-11-27 rằng prefetcher của HPDcache tắt), cộng Q-G3-01 = 14 đóng; mở: Q-G0-04, Q-G0-05, Q-G0-13 (phụ thuộc đặc tả hoặc thiết kế bên ngoài).

### 2.2 Số liệu timing gốc (từ [A])

| Nền | Cấu hình | Kết quả |
|---|---|---|
| ASIC (DC, M31 40 nm SS 0,99 V 125 °C) | 600 MHz (chu kỳ 1,389 ns kể cả margin 20%) | WNS −0,63 ns; 58.213 đến 59.301 endpoint vi phạm; critical path 1,94 đến 2,01 ns |
| ASIC | 800 MHz (chu kỳ 1,042 ns) | WNS −1,01 đến −1,05 ns; 101.178 đến 101.919 endpoint vi phạm; critical path 1,97 đến 2,07 ns |
| FPGA (Vivado, VP1902, OOC) | 100 MHz, post-route | WNS −0,697 ns (profile 1), −1,203 ns (profile 2); 76.030 và 700.918 endpoint |
| FPGA | 200 MHz, post-route | WNS −6,7 ns; 2,8 đến 2,9 triệu endpoint (không khả thi) |

Khối chiếm nhiều endpoint nhất (mẫu 10.000 endpoint tệ nhất, 10 đến 17% tổng): MMU/TLB 24 đến 33%, CCU sharer directory 15 đến 29%, scoreboard ~10%, FPU 8 đến 11%, multiplier ~4%. Kết luận về tần số: baseline khoảng 415 MHz; 600 MHz cần giảm path khoảng 31%; 800 MHz không đạt bằng thay đổi nhỏ.

### 2.3 Phần endpoint mà từng profile nhắm tới (ước lượng)

Tính lại từ mục 5.2 của [A] sau khi bỏ S6 và đưa S9 ra ngoài RTL. Đơn vị: % trong 10.000 endpoint tệ nhất của từng lần chạy, theo thứ tự 600_tp1 / 600_tp2 / 800_tp1 / 800_tp2. **Đây là cận trên về phần endpoint nằm trong khối được sửa, không phải mức giảm đã đo.**

| Profile | Gồm | Phần chắc (không tính PMP) | Cận trên (nếu PMP xử lý hết MMU/TLB) |
|---|---|---|---|
| `PIPE_SAFE` | S2, S3, S5 | 33,6 / 24,8 / 35,1 / 27,8% | như bên trái (không có PMP) |
| `PIPE_PMP` | `PIPE_SAFE` + S4 | 33,6 / 24,8 / 35,1 / 27,8% | 58,0 / 58,2 / 64,8 / 58,4% |
| `PIPE_FULL` | `PIPE_PMP` + S7, S8, S11 | 36,4 / 27,6 / 37,8 / 30,6% | 60,8 / 61,0 / 67,5 / 61,2% |

**WNS dự kiến gần như không đổi** sau các profile này: scoreboard, `issue_read_operands`, LSU, LLC, divider vẫn nằm trong 3 đến 25 ps quanh WNS và chưa có fix. Chưa có tổng hợp nào sau fix, nên mọi phần trăm trên là ước lượng.

## 3. Danh mục fix chi tiết

### 3.1 Defect fix

**FIX-001a (BUG-001a), `FIXED`.** Câu lệnh thay đổi trong `cva6_tlb.sv`:
`assert property (@(posedge clk_i) ((s_st_enbl_i || g_st_enbl_i) |-> (countSetBits(lu_hit) <= 1)))`
thay cho dạng không điều kiện. Cơ chế: khi `s_st_enbl_i` = 0, `match_asid` bị ép bằng 1 (dòng 205) nên entry khác ASID cùng khớp; `cva6_mmu.sv:402` chỉ dùng kết quả khi dịch địa chỉ bật, nên không ảnh hưởng đường dữ liệu. Chỉ là cấu trúc dùng khi mô phỏng, không đổi tổng hợp, không đổi cổng. Dòng ghi chú có ngày đặt ngay trên assertion để không dịch dòng nào mà file waiver 32-bit trỏ tới. Kiểm chứng: `ASID-SW` trang code không global từ FAIL (assertion dừng) thành PASS, trên bản gốc đã sửa và trên `PARA_TIMING_PIPE` 0, 1, 2, 3; regression trước và sau giống hệt (số kiểm tra và số chu kỳ 51, 34, 49, 312); lint sạch.

**FIX-001b (BUG-001b), `FIXED`.** Nguyên nhân gốc đã chứng minh bằng probe: lúc 10.600 ns load unit phát request `LW` trong lúc flush của trap ECALL khi cache chưa sẵn sàng rồi rút request; `hpdcache_fxarb` chốt quyền cấp (`gnt_q`, `wait_q`) và giữ `gnt_o = gnt_q` cho tới `ready_i` mà không kiểm tra request còn hay không; lúc 10.650 ns `ready` lên, controller nhận payload rảnh của requester 1. Điểm sửa: `assign gnt_o = wait_q ? (gnt_q & req_i) : gnt;` trong bản copy `rtl/common/modified/hpdcache/rtl/src/common/hpdcache_fxarb.sv` (file third-party giữ nguyên), cộng hai dòng filelist. Kiểm chứng: `ASID-BACK` trang không global từ FAIL (assertion `bad SIZE for request`) thành PASS (5 kiểm tra) trên RTL gốc và trên `PARA_TIMING_PIPE` 0 đến 3, không nâng giới hạn lỗi; probe im lặng, tại 10.650 ns `ready[3:0]` = 0000 (trước đó 0010 không có request); regression trước và sau giống hệt (số kiểm tra và số chu kỳ 51, 34, 49, 312); lint sạch 2 bản gốc và 24 bản pipeline. Giới hạn: tác động của request ma lên cache chưa từng đo (sau sửa không còn request để đo); hai list độc lập `rtl/common/filelists/hpdcache_flush/filelist.f` và list upstream `hpdcache.Flist` vẫn trỏ tới arbiter cũ (ngoài kế hoạch đã duyệt).

### 3.2 Profile timing (FIX-S1..S11)

Tham số mới `PARA_TIMING_PIPE`, trực giao với `PARA_TIMING_PROFILE` (0, 1, 2): 0 = `PIPE_NONE` (như RTL hiện tại), 1 = `PIPE_SAFE`, 2 = `PIPE_PMP`, 3 = `PIPE_FULL`. Khuyến nghị: ASIC dùng `PARA_TIMING_PROFILE=2`, FPGA dùng 1. Thư mục `rtl/pipe_profile/` gồm **19 file RTL** (bản copy đã sửa, giữ CRLF) và các filelist riêng:

| Nhóm | File |
|---|---|
| Cluster | `non_coherence_cluster/m_vlsit_riscv_cluster_axi_top.sv`, `m_vlsit_riscv_cluster_core.sv` |
| Tile và coherence | `common/vlsit/cpu/m_vlsit_riscv_cpu_tile.sv`, `m_vlsit_riscv_cpu_tile_array.sv`, `rv32_profile/cpu/m_vlsit_riscv_cpu_tile.sv`, `common/vlsit/coherence/m_vlsit_riscv_coh_tile_array.sv`, `m_vlsit_riscv_coh_fabric.sv`, `m_vlsit_riscv_sharer_directory.sv` |
| CVA6 | `common/modified/cva6/core/cva6.sv`, `ex_stage.sv`, `load_store_unit.sv`, `fpu_wrap.sv`, `csr_regfile.sv`, `perf_counters.sv`, `cva6_mmu/cva6_mmu.sv`, `cva6_mmu/cva6_tlb.sv` |
| PMP (third-party copy) | `common/third_party/cva6/core/pmp/src/pmp.sv`, `pmp_entry.sv`, `pmp_data_if.sv` |

Build: `rtl/pipe_profile/filelist_pipe.f` (64-bit), `filelist_pipe_rv32.f` (32-bit) và bốn list nối `rtl/pipe_profile/filelists/`; file waiver lint 32-bit đã dịch dòng `rtl/pipe_profile/lint/rv32_upstream_waivers_pipe.vlt`. Số liệu thay đổi theo cách tính của skill: baseline 311.541 dòng code, thêm 12.730, xóa 0 = **4,09%** (ngân sách 6%); riêng phần sửa thật trong các bản copy khoảng 384 dòng thêm và 32 dòng xóa.

### 3.3 Sửa đặc tả (không phải RTL)

FIX-Q3-01: REF-001 rev 0.40 mục 14.4.20 mô tả sáu tham số bảng vùng địa chỉ của TOP, quy tắc hợp lệ (đúng một vùng cacheable, là entry 0, độ dài lũy thừa 2, base căn theo độ dài) và ràng buộc 2^34 của bản 32-bit, đúng như hành vi RTL hiện có.

## 4. Review

### 4.1 Đã kiểm chứng

| Hạng mục | Kết quả |
|---|---|
| Lint Verilator 5.053, 64-bit và 32-bit, `PARA_TIMING_PROFILE` 0/1/2 × `PARA_TIMING_PIPE` 0 đến 3, 2 hart | 24 build, 0 warning, 0 error (chạy lại sau mỗi thay đổi RTL cuối); thêm 4 hart ở hai tổ hợp; `PARA_TIMING_PIPE=4` bị từ chối đúng; RTL gốc đã sửa BUG-001a lint sạch |
| `PIPE_NONE` so với RTL gốc (32-bit, 2 hart, TP0) | Giống hệt: TC-01..TC-10, PMP-NAPOT, ASID-SW cùng số kiểm tra; số chu kỳ 51, 34, 49, 312 trùng khít |
| Mô phỏng `PIPE_SAFE`, `PIPE_PMP`, `PIPE_FULL` | Mọi test chức năng PASS; FP và chuyển đổi chậm thêm đúng +1 chu kỳ mỗi phép (+16 trên 16 phép); MUL-LAT giữ nguyên 34; PMP-NAPOT và ASID-SW PASS |
| Mô phỏng 32-bit ở `PARA_TIMING_PROFILE` 1 và 2 (2026-11-29) | Profile 2: mọi test PASS, FP/CVT +16, MUL +0, LD-LAT +3. Profile 1: mọi test PASS trừ `TC-07` ở `PIPE_SAFE` đến `PIPE_FULL` (cả 15 kiểm tra chức năng pass, chỉ thiếu một assertion bắt buộc `MEM-01` chưa được kích hoạt do thay đổi thời gian, tức hiệu ứng độ phủ của test); LD-LAT +0 ở profile 1; ASID-SW và ASID-BACK trang không global PASS ở cả hai profile |
| Tham số | 6 kiểm tra `feat_param.py` PASS |
| Qualification mô hình (campaign [C]) | 10 mô hình và checker đều pass (ví dụ `asm_rv32` 246/246 KAT, 8/8 lỗi chèn bị phát hiện) |
| Checker cấu trúc báo cáo [B] | PASS (giai đoạn implemented) |

### 4.2 Phát hiện của review

| # | Mức | Phát hiện | Việc cần làm |
|---|---|---|---|
| R1 | Đã xử lý | BUG-001b: request ma được controller HPDcache chấp nhận. Đã sửa bằng FIX-001b và kiểm chứng; tác động lên cache của request ma chưa từng đo (không còn xảy ra trên RTL đã sửa). Các list `hpdcache_flush/filelist.f` và `hpdcache.Flist` chưa được cập nhật | Cân nhắc cập nhật hai list đó nếu còn dùng; commit |
| R2 | Trung bình | Stage multiplier (S6) gây treo chuỗi MUL phụ thuộc; chỉ phát hiện nhờ test chuỗi phụ thuộc, không phải nhờ test kết quả. Nguyên nhân: issue stage giả định độ trễ MUL một chu kỳ (`issue_read_operands.sv:345-352`) | Đã bỏ S6. Muốn nhanh hơn thì phải sửa `issue_read_operands.sv`, kèm đo CPI |
| R3 | Đã xử lý | Test `LD-LAT`: stage lookup directory thêm +3 chu kỳ trên 8 lần miss (≈0,4 mỗi lần), thấp hơn kỳ vọng +8 đến +16 của kế hoạch. Người dùng chấp nhận số đo (2026-11-29): dải đổi thành 0 đến +2 chu kỳ mỗi miss, test PASS | Hạn chế còn lại: test chỉ đo miss của một lõi (đọc từ bộ nhớ ngoài); chuyển dòng giữa hai lõi chưa đo |
| R4 | Trung bình | Phạm vi kiểm chứng còn thiếu: AXI4-Lite (testbench nối cổng bằng 0), độ lệch event counter của `PIPE_FULL`, LEC (có `eqy` và `yosys` nhưng chưa dựng flow), tổng hợp. Mô phỏng 64-bit không làm nữa (ngoài phạm vi từ 2026-11-29); `PARA_TIMING_PROFILE` 1 và 2 đã mô phỏng (R11) | Làm khi có thời gian; chưa đo trường hợp một lõi lấy dòng đang nằm ở lõi khác |
| R5 | Trung bình | Lợi ích timing chưa đo: không có DC/Vivado; WNS dự kiến gần như không đổi vì các khối chưa có fix nằm sát WNS | Chạy what-if multicycle trên DC trước khi quyết định bước tiếp |
| R6 | Thấp | Cờ ASID (S7) chỉ bớt khoảng 4 đến 5 trong 42 tầng của path `satp.asid → npc_q`; không đủ để path đạt chu kỳ | Chấp nhận hoặc bỏ S7 khỏi `PIPE_FULL` |
| R7 | Thấp | PMP precompute (S4) thêm `lzc` và bộ dịch trên đường ghi CSR; chưa kiểm bằng DC. Gán 24 đến 33% endpoint TLB cho PMP chỉ là suy luận (chỉ 3 path trong danh sách có startpoint `pmpaddr`) | What-if DC |
| R8 | Thông tin | Những điều chỉnh đã làm trong quá trình: FMA FP32 xấu ngang FP64 (−0,624 so với −0,625 ns) nên phải sửa cả hai; tắt auto clock gating không rút ngắn cone enable (bản đã hiệu chỉnh ở FIX-S9); mẫu 10.000 endpoint chỉ là 10 đến 17% tổng số; kết quả bản 32-bit chỉ là suy luận từ RTL | đã ghi trong [A] và [B] |
| R9 | Thông tin | Lỗi quy trình đã sửa: bản copy ban đầu bị ghi LF thay vì CRLF (phát hiện nhờ diff báo mọi dòng đổi); số dòng waiver 32-bit bị lệch khi file đổi (đã sinh lại); snapshot baseline trong scratchpad bị mất, dựng lại từ git HEAD (cùng 1.570 file, 311.541 dòng); ngưỡng đĩa build hạ xuống 0,6 GB theo đồng ý của người dùng | không |
| R10 | Thông tin | Campaign [C]: chưa chạy mô phỏng nào; 14 hàng vplan bị chặn (Q-G0-04, Q-G0-05, Q-G0-13); gate G0 và G1 đã duyệt, G3, G5, G6 còn mở; các mô hình mới qua qualification máy, chưa có review người (R-284); xác nhận R-243 cho thay đổi vector của `chk_region_table` còn chờ | theo dõi trong `verification/rv32_dual` |
| R11 | Thấp | Mô phỏng 32-bit ở profile 1: `TC-07` báo FAIL trên `PIPE_SAFE` đến `PIPE_FULL` dù 15/15 kiểm tra chức năng pass, vì assertion bắt buộc `MEM-01` (AW ổn định khi AWREADY thấp) không có lần kích hoạt nào; thời gian đổi nên testbench không còn tạo stall ở kênh AW. Đây là hiệu ứng độ phủ của test, không phải lỗi chức năng; chưa sửa judge hay testbench | Quyết định có nới điều kiện "assertion bắt buộc" cho TC-07 ở profile 1, hoặc thêm stall AW vào testbench |

### 4.3 Ghi chú về cách làm việc

Báo cáo [B] là tài liệu duy nhất theo quy tắc skill, nên ghi bằng tiếng Anh. Mọi con số trong bảng 2.3 được tính lại từ số liệu mục 5.2 của [A] và có thể kiểm bằng `data/asic_blocks_final.json` trong thư mục [A].

## 5. Việc còn mở và quyết định cần có

| # | Việc | Ai | Ghi chú |
|---|---|---|---|
| 1 | ~~Duyệt kế hoạch sửa BUG-001b~~ đã duyệt và cài đặt; ~~cập nhật các list HPDcache~~ đã sửa bảy list live ngày 2026-11-29 (list upstream third-party và list snapshot `coherence_fix` giữ nguyên có chủ ý) | Bạn | đã xong |
| 2 | ~~Dải kỳ vọng độ trễ directory (`LD-LAT`)~~ đã chấp nhận số đo 2026-11-29 | Bạn | đã xong |
| 3 | ~~Commit và push~~ đã commit và push đến `b5ad448`; các thay đổi sau đó (bảy filelist, mô phỏng profile 1 và 2, báo cáo) nằm ở commit mới | Bạn | cần push commit mới |
| 4 | Q-G0-04 (bảng thanh ghi dịch vụ LLC), Q-G0-05 (hook chèn lỗi CSR, thay đổi thiết kế), Q-G0-13 (bảng điểm quan sát SVA) | Chủ đặc tả | đang chặn 14 hàng vplan |
| 5 | Xác nhận R-243 cho thay đổi vector của `chk_region_table`; điền tên người duyệt trong `signoff.md`; review người R-284 | Bạn | campaign [C] |
| 6 | Giải phóng dung lượng đĩa (ổ C chỉ còn vài GB; `verification/sim` chiếm 2,8 GB) | Bạn | cần cho build và mô phỏng tiếp |

## 6. Bản đồ file

| Nội dung | Đường dẫn |
|---|---|
| Báo cáo timing [A] | `project_support/reports/timing_analysis_2026-11-28/TIMING_ANALYSIS_REPORT.md` |
| Báo cáo RTL pipeline và BUG-001 [B] | `project_support/reports/pipe_profile_2026-11-28/rtl_ip_report.md` |
| Kế hoạch và hồ sơ campaign [C] | `verification/rv32_dual/docs/00_plan/`, `01_qualification/` |
| RTL pipeline (19 file) | `rtl/pipe_profile/` |
| Testbench, test, bằng chứng BUG-001 | `verification/pipe_profile/` (`tests_pipe.py`, `suite.py`, `run.py`, `evidence/`, `diag_bug001b/probe.sv`) |
| RTL gốc đã sửa (BUG-001a, BUG-001b) | `rtl/common/modified/cva6/core/cva6_mmu/cva6_tlb.sv`; `rtl/common/modified/hpdcache/rtl/src/common/hpdcache_fxarb.sv` (mới); `rtl/common/filelists/cva6_flush_path/hpdcache_modified.Flist`; `rtl/rv32_profile/filelists/hpdcache_rv32.Flist` |
| Văn bản spec đã thêm (FIX-Q3-01) | `doc/specification/VLSIT_RISCV_DUAL_QUAD_CPU_CLUSTER_HDS.md` (mục 14.4.20) |
