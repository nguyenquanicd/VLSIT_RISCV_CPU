# Báo cáo phân tích timing: cluster 32-bit, 2 hart, ASIC (Design Compiler, M31 40 nm) và kế hoạch fix

Ngày phân tích: 2026-11-29. Ngôn ngữ: tiếng Việt, giữ nguyên thuật ngữ tiếng Anh của công cụ.
Nguồn: ba file zip `rv32_2h_600_tp0.zip`, `rv32_2h_600_tp1.zip`, `rv32_2h_600_tp2.zip` ở thư mục gốc repo. Mọi con số đọc trực tiếp từ các báo cáo trong zip bằng script trong `scripts/` (không giải nén, bỏ qua file SDF 1 GB). Nhãn **[đo]** là số đọc từ báo cáo, **[suy luận]** là kết luận từ số đo cộng RTL, **[chưa kiểm]** là điều cần chạy thêm mới biết.

Trạng thái: **đây là phân tích và kế hoạch, chưa sửa RTL, chưa mô phỏng, chưa commit.** Cuối báo cáo (mục 9) có các quyết định cần bạn duyệt trước khi tôi làm tiếp.

## 0. Tóm tắt

### 0.1 Đây là cluster nào

**Cluster 32-bit (RV32IMAFC + B + Zkn, Sv32), 2 hart, RTL gốc chưa có `PARA_TIMING_PIPE`.** Bằng chứng trong zip [đo]:

| Kiểm tra | Kết quả |
|---|---|
| Module và tham số elaborate | `m_vlsit_riscv_cluster_axi_top_PARA_CPU_NUM2_PARA_TIMING_PROFILE{0,1,2}` |
| Thư mục RTL tổng hợp | `rtl/non_coherence_cluster`, `rtl/common/modified`, `rtl/common/third_party`, `rtl/rv32_profile` (5 file); **không có `rtl/pipe_profile`** |
| `hpdcache_fxarb.sv` | bản third-party cũ (chưa có fix BUG-001b) |
| Tham số truyền cho DC | chỉ `PARA_CPU_NUM` và `PARA_TIMING_PROFILE`; **không truyền `PARA_TIMING_PIPE`** |
| Core | `cv32a6_imafc_sv32_hpdcache_wb_config_pkg.sv`: XLEN 32, **không có D**, `ZKN = 1`; slice FMA duy nhất là FP32; `mult_result_q` 64 bit |
| Thời điểm chạy | 2026-11-28 10:27 đến 12:57, trước khi bản `pipe_profile` tồn tại |

Hệ quả: **kết quả này là đường cơ sở (baseline) của bản 32-bit**, đo trước mọi fix trong `rtl/pipe_profile`. Nó chưa đo được tác dụng của `PARA_TIMING_PIPE`.

### 0.2 Kết luận chính

1. **Mục tiêu và ràng buộc.** Script DC đặt `CLK_FREQ800 = 600 MHz` và `CLK_MARGIN = 0,3` (chế độ "synthesis only"), nên chu kỳ tổng hợp là 1000 / (600 × 1,3) = **1,282 ns** (tương đương 780 MHz), không phải 1,667 ns. Chế độ sign-off (`LEGACY_SIGNOFF`) dùng margin 0,1, tức 1,515 ns. [đo, từ `command.log`]
2. **Kết quả.** Profile 1 tốt nhất về WNS: **−0,455 ns** (tp0 −0,621; tp2 −0,482). Số endpoint vi phạm 43.266 / 38.198 / 39.242. Critical path (độ trễ tuyệt đối) **1,77 / 1,66 / 1,68 ns**.
3. **Bản 32-bit nhanh hơn bản 64-bit 13 đến 17%** (critical path 1,66 đến 1,68 so với 1,94 đến 2,01 ns của 64-bit ở 600). Dự đoán cũ trong báo cáo 64-bit, mục 6, rằng 32-bit "khó tốt hơn 1,9 đến 2,0 ns" là **sai** (mục 5).
4. **Ba nguyên nhân gốc chiếm phần lớn vi phạm** [đo]: (a) đường `pmpaddr_q` → bộ kiểm tra PMP của PTW → ghi entry TLB (**24 đến 32%** mẫu 10.000 endpoint); (b) CCU fabric → sharer directory (**31,7 / 36,9 / 14,6%**); (c) **AES (Zkn) chạy combinational một chu kỳ rồi đi thẳng vào scoreboard và bypass operand (7,2 đến 7,7%)**, phát hiện mới, báo cáo 64-bit không tách ra.
5. **Các fix đã có trong `rtl/pipe_profile` nhắm đúng hai nguyên nhân đầu** (S4 cho PMP, S3 cho directory), kết hợp profile 2 trên tp2 sẽ nhắm tới **55,4%** endpoint đang vi phạm ở mức 600 MHz không margin. Thêm AES (mục fix mới N1) lên **66,4%**.
6. **WNS ở chu kỳ 1,282 ns khó cải thiện chỉ bằng các fix này**, vì phần còn lại (multiplier, FMA, div/sqrt, LSU, LLC, frontend, HPDcache) cùng nằm trong khoảng 3 đến 30 ps quanh WNS. Phần đó chỉ biết có phải giới hạn thật hay do công cụ ngừng tối ưu sau khi chạy một lần thử rẻ không cần RTL: **`CRITICAL_RANGE` đang bằng 0 (tắt)** trong cả ba lần chạy (mục 7, bước G0).
7. **Khoảng cách so với mục tiêu phụ thuộc margin bạn chọn** (mục 4): ở 600 MHz không margin, tp1 chỉ thiếu **−0,070 ns** và tp2 **−0,097 ns**; ở margin 10% thiếu −0,22 đến −0,25 ns; ở margin 30% (ràng buộc hiện tại) thiếu −0,46 đến −0,48 ns. Margin 30% là quyết định của bạn, tôi không thay đổi.

### 0.3 Bảng số liệu ba lần chạy

| Chỉ số [đo] | tp0 (profile 0) | tp1 (profile 1) | tp2 (profile 2) |
|---|---:|---:|---:|
| Chu kỳ tổng hợp (ns) / tương đương | 1,282 / 780 MHz | 1,282 / 780 MHz | 1,282 / 780 MHz |
| **WNS (ns)** | **−0,621** | **−0,455** | **−0,482** |
| TNS (ns) | −12.026,93 | −9.425,44 | −8.370,92 |
| **Endpoint vi phạm** | 43.266 | 38.198 | 39.242 |
| Critical path (ns) / tầng logic | 1,77 / 45 | 1,66 / 33 | 1,68 / 49 |
| Chu kỳ khả thi = 1,282 + \|WNS\| (ns) | 1,903 | 1,737 | 1,764 |
| Tần số khả thi không margin (MHz) | 525 | 576 | 567 |
| Tần số khả thi với margin 10% (MHz) | 478 | 523 | 515 |
| Tần số khả thi với margin 30% (MHz) | 404 | 443 | 436 |
| Hold: WNS (ns) / TNS (ns) / số endpoint | −0,05 / −6,36 / 573 | −0,05 / −3,16 / 383 | −0,02 / −0,55 / 87 |
| Cell lá / flip-flop | 561.681 / 165.940 | 561.395 / 167.421 | 572.228 / 168.355 |
| Diện tích (đơn vị library) | 1.488.712 | 1.498.342 | 1.483.628 |
| Vi phạm max fanout | 421 | 563 | 479 |
| 10.000 endpoint tệ nhất nằm trong khoảng slack | −0,621 đến −0,512 | −0,455 đến −0,371 | −0,482 đến −0,304 |

Ghi chú: "tần số khả thi" là ước lượng bậc một (giữ nguyên netlist, dời chu kỳ), vì DC sẽ tổng hợp lại khác khi nới ràng buộc. Hold nhỏ và thường được sửa ở P&R, không phải ưu tiên.

## 1. Dữ liệu và cách đọc

- **Công cụ và thư viện:** Design Compiler X-2025.06-SP5; `M31HSSC1200NL040PL_40N_125CSS0P99_cworst_nldm` (SS, 0,99 V, 125 °C). Lệnh biên dịch: `compile_ultra -gate_clock -retime -no_seq_output_inversion` rồi một lần `compile_ultra -incremental`; `USE_SPG = 0`, `USE_BOUNDARY_OPT = 1`, `USE_AUTOUNGROUP = 1`. [đo]
- **Retiming đã bật.** Nghĩa là tầng pipeline của FPU có thể được công cụ cân bằng lại; vì vậy việc thêm một thanh ghi ở cuối FMA (S2) có cơ sở hoạt động (mục 6).
- **`CRITICAL_RANGE = 0`** (không gọi `set_critical_range`). Báo cáo 64-bit cũ đã chạy `set_critical_range 0.5`, nên **hai bộ số không so được trực tiếp về WNS**.
- **Ràng buộc (SDC):** một clock `clk_cluster` 1,28205 ns; input delay và output delay bằng **40% chu kỳ (0,5128 ns)** trên mọi cổng bus, IRQ, reset; uncertainty setup 1%, hold 0,2%; `i_boot_addr` và `i_hart_debug_req` là false path. [đo]
- **Giới hạn của mô hình timing:** wire load model (`MW0K`), clock lý tưởng, **SRAM là black box** (53 tham chiếu chưa resolve), nên các nhóm `reg2mem`, `mem2reg`, `reg2icg`, `mem2icg` đều **0 path**: mọi đường truy cập SRAM chưa được phân tích và kết quả thật sẽ xấu hơn.
- **Phạm vi danh sách:** `reg2reg` và `in2reg` mỗi nhóm 2.000 path, `violate` 805/802/484 path, và **10.000 endpoint tệ nhất**. Mọi tỷ lệ theo khối dưới đây là trên **mẫu 10.000 endpoint** (23 đến 26% tổng số vi phạm), không phải toàn bộ.
- **Cách phân loại.** Mỗi endpoint được gán vào một nhóm nguyên nhân gốc theo tên thanh ghi (`scripts/categories.py`); các nhóm lớn được kiểm lại bằng path đầy đủ (`scripts/path_by_end.py`). Riêng nhóm PMP→TLB, path đầy đủ được xác nhận ở tp0 và tp2 (đều bắt đầu từ `csr_regfile/pmpaddr_q`); ở tp1 các path TLB không nằm trong danh sách nên được suy ra cùng nguyên nhân [suy luận].

## 2. Bốn nhóm path

| Nhóm [đo] | tp0 | tp1 | tp2 |
|---|---|---|---|
| reg2reg (2.000 path) | worst −0,617 | worst −0,455 | worst −0,482 |
| in2reg (cổng vào → thanh ghi) | 2.000/2.000 vi phạm, worst −0,610; **1.024** path `i_axi_mem_bid` → PMU | 2.000/2.000 vi phạm, worst −0,450; chủ yếu `i_axi_mem_rvalid` → LLC và `i_rst_n_cluster` → HPDcache/LSU | chỉ **84** path âm, worst −0,397: **81** là `i_axil_bready` → FIFO của `u_vlsit_cpucl_csr`, 2 là `i_axil_bready` → PMU, 1 là `i_int_ssip`; không path nào từ `i_rst_n_cluster` âm |
| reg2out | 238/363 vi phạm, worst −0,592 | 234/290 vi phạm, worst −0,440 | 0/290 vi phạm, worst **+0,001** |
| in2out | 5/5 vi phạm | 2/4 vi phạm | 0 path |

Profile 2 xóa gần hết vi phạm ở biên (reset, AXI memory, đầu ra); còn lại 84 path `in2reg`, hầu hết từ `i_axil_bready` (đúng nơi S5 nhắm tới). Profile 1 giữ lại vi phạm ở biên nhưng sửa PMU và cắt trong tile.

## 3. Phân bố theo nguyên nhân gốc

### 3.1 Tỷ lệ trên 10.000 endpoint tệ nhất [đo]

| Nhóm nguyên nhân | tp0 | tp1 | tp2 | Fix hiện có | Fix mới |
|---|---:|---:|---:|---|---|
| PMP → ghi entry TLB (`dtlb`/`itlb` content, tags) | **30,4%** | **24,5%** | **31,9%** | S4 | |
| Directory: PLRU, victim, thanh ghi đọc đồng bộ | **31,7%** | **36,9%** | 14,6% | S3, S8 (S8 chỉ profile 0 và 1) | |
| ICG (clock gating) của directory | 5,1% | 5,1% | 2,8% | S9 (chưa chạy thử) | |
| **AES: kết quả → scoreboard, operand, `vaddr_to_be_flushed`** | 7,2% | 7,6% | 7,7% | | **N1** |
| PMU (`pmu_cnt_val`, `i_axi_mem_bid`, sự kiện từ tile) | **10,2%** | 0,4% | 0,1% | profile 1 và 2 đã sửa | |
| Frontend, I-cache, commit, CSR regfile | 2,1% | 5,0% | 7,5% | S4 giúp một phần | cần phân tích thêm |
| LSU: `lsu_bypass`, `i_pipe_reg_load`, store buffer | 1,3% | 5,0% | 5,7% | | cần phân tích thêm |
| HPDcache: `probe_lock_nline`, `rtab` (ICG) | 0,3% | 1,2% | 7,0% | | cần phân tích thêm |
| CCU fabric: txn table, bank arbiter | 0,3% | 2,0% | 6,1% | S3 giúp một phần | |
| LLC (bộ đếm in-flight, bloom filter, `desc_q`) | 3,5% | 3,3% | 4,8% | profile 2 cắt đầu vào | |
| FPU div/sqrt (`srt_remainder`, `total_qt_rt`) | 1,9% | 3,2% | 4,0% | | không có fix an toàn |
| Multiplier (`mult_result_q`, divider) | 1,7% | 1,7% | 2,1% | S6 đã bỏ theo yêu cầu | |
| FPU FMA (`mid_pipe_sum_q`) | 1,5% | 1,5% | 1,5% | S2 | |
| Scoreboard khác (`rd`, `ex.cause`) | 1,4% | 1,4% | 1,6% | | |
| CSR block (FIFO `axi_rd_rsp_fifo`) | 0,7% | 0,6% | 0,7% | S5 | |
| Khác | 0,5% | 0,4% | 2,0% | | |

### 3.2 Path tiêu biểu của từng nhóm [đo, từ path đầy đủ]

| Nhóm | Startpoint → endpoint | Độ dài |
|---|---|---|
| PMP→TLB (tp0, tp2) | `csr_regfile/pmpaddr_q` → `mmu/i_ptw/i_pmp_ptw` → `mmu` → `i_dtlb_content_q` hoặc `i_itlb_tags_q` | 37 tầng: PMP 27 cell (1,36 ns, tp0) hoặc 25 cell (1,13 ns, tp2), rồi 10 cell MMU (0,33 đến 0,38 ns) |
| Directory (tp0, tp1) | `coh_fabric/R_xxx` (FSM, arbiter) → fabric (10 đến 11 cell, 0,3 đến 0,4 ns) → `sharer_directory` (31 cell, 1,23 ns) → `reg_dir_plru` | 41 tầng, 1,52 ns trừ flip-flop |
| Directory (tp2) | `reg_fsm_ctx_current_state` → fabric (9 cell) → `sharer_directory` (36 cell, 1,34 ns) → `gen_sync_ram_reg_read_entry_reg_tag` | 46 tầng |
| AES | `alu_valid_q`, `aes_valid_q` hoặc `csr_valid_q` → `ex_stage` (4 đến 6 cell) → **`aes_gen_aes_i` (32 đến 36 cell, 1,22 đến 1,25 ns)** → `scoreboard mem_q.sbe.result`, `fu_data_q.operand_a/b/imm`, `vaddr_to_be_flushed` | 40 đến 49 tầng |
| FMA | `inp_pipe_op_q` → `mid_pipe_sum_q` | 47 đến 49 cell, 1,56 đến 1,58 ns (slice FP32 duy nhất) |
| Multiplier | `fu_data_q.operand_a` → `i_multiplier` (19 cell, 1,49 ns) → `mult_result_q` | 22 tầng |
| LSU → ICG (tp2) | `fu_data_q.imm` → `lsu_i` (10 cell) → `mmu` (12 cell, 0,57 ns) → `lsu_i` (8 cell) → ICG của `lsu_bypass.mem_q` | 33 tầng |
| HPDcache → ICG (tp2) | LFSR chọn victim → `hpdcache_memctrl` (17 cell) → `hpdcache_ctrl` (17 cell) → `rtab` → ICG của `probe_lock_nline_q` | 39 tầng |
| Frontend (tp1) | `itlb_tags_q` → `mmu` (16 cell) → **`i_pmp_data_if` (11 cell, 0,49 ns)** → cache subsystem → `i_frontend/npc_q`; và `misaligned_ex_q` → `i_pmp_data_if` (16 cell, 0,69 ns) → `store_unit` → `issue_read_operands` → `instr_queue` | 37 đến 40 tầng |
| Reset (tp1) | `i_rst_n_cluster` (input delay 0,51 ns) → `hpdcache gen_flush_flush_i` (9 cell) → `hpdcache_ctrl` (11 cell) → `load_unit` → `lsu_bypass.mem_q` | 33 tầng; profile 2 xóa |
| LLC (tp1) | `i_axi_mem_rvalid` (input delay 0,51 ns) → LLC ways, tag store → `hit_miss_unit/desc_q` | 41 tầng; profile 2 cắt đầu vào |
| PMU (tp0) | `i_axi_mem_bid`, `icache vaddr_q`, `scoreboard`, LFSR, FSM của coh fabric → `pmu_cnt_val` | 36 đến 51 tầng; profile 1 và 2 xóa |

### 3.3 Diễn giải

- **PMP là nguyên nhân gốc của mảng TLB**, không phải bản thân logic TLB. Entry TLB chỉ bị ghi ở cuối đường PTW → PMP check. PMP cũng nằm trong `i_pmp_data_if` của đường lấy lệnh (frontend). Vì vậy S4 (tính trước mask NAPOT và lưu vào thanh ghi) nhắm trúng mảng lớn nhất của tp2.
- **Directory** là nguyên nhân lớn thứ hai và là nguyên nhân số một ở tp1. Phần mux đọc trong `sharer_directory` tự nó đã dài 1,2 đến 1,3 ns; S3 cắt phần fabric/arbiter phía trước (0,3 đến 0,4 ns) nên đưa path về khoảng 1,4 đến 1,5 ns, đủ cho mức 600 MHz không margin, **chưa đủ** cho 1,282 ns. Muốn xuống nữa cần tách mux đọc làm hai tầng (mục 8, tùy chọn D2).
- **AES** là mới. `ex_stage.sv:324` đưa `aes_valid_i` vào `one_cycle_select` và `ex_stage.sv:429-431` đưa `aes_result` vào mux kết quả cố định (`flu_result_o`) cùng ALU, CSR. Hậu quả: kết quả AES (S-box cộng MixColumns, khoảng 1,2 ns) đi qua mux rồi ghi vào scoreboard và bypass ngược vào `fu_data_q` ngay trong chu kỳ. Multiplier không bị tình trạng này vì kết quả của nó đã đi qua một thanh ghi và issue stage đã chặn một chu kỳ sau MUL (`issue_read_operands.sv:345-352`). Spec REQ giữ `ZKN = 1` (DEC-102), nên không thể tắt AES.
- **PMU** là vấn đề của profile 0 (10,2%); profile 1 và 2 đã xử lý (`m_vlsit_riscv_pmu.sv:102,224`).
- **Profile 2 không phải tập con lớn hơn của profile 1.** Profile 1 chèn cut `axi_route` theo tile (`m_vlsit_riscv_axi_route.sv:476`); profile 2 thay bằng cut ở biên, đọc directory đồng bộ và thanh ghi nhả reset. Vì thế tp2 mất cut theo tile nhưng xóa hết vi phạm ở biên.

## 4. Khoảng cách tới mục tiêu theo từng mức margin

Slack ở chu kỳ T ≈ slack đo ở 1,282 ns + (T − 1,282) (ước lượng bậc một).

| Mức | Chu kỳ T | WNS tp0 | WNS tp1 | WNS tp2 | Số endpoint vi phạm |
|---|---:|---:|---:|---:|---|
| Ràng buộc hiện tại (margin 30%) | 1,282 | −0,621 | −0,455 | −0,482 | 43.266 / 38.198 / 39.242 (đo) |
| Sign-off (margin 10%, `LEGACY_SIGNOFF`) | 1,515 | −0,388 | −0,222 | −0,249 | lớn hơn mẫu; **chưa biết** (mẫu 10.000 đã bão hòa) |
| 600 MHz không margin | 1,667 | −0,236 | −0,070 | −0,097 | tp0 10.000+; **tp1 8.766; tp2 6.955** (đếm chính xác trong mẫu, vì endpoint thứ 10.000 có slack −0,371 và −0,304, đều cao hơn −0,385) |

Số endpoint của hàng cuối là **số đo được**, không phải ước lượng: đó là mọi endpoint có slack dưới −0,385 ở 1,282 ns, và mẫu 10.000 đã bao trùm hết chúng ở tp1 và tp2.

## 5. Đối chiếu với dự đoán trong báo cáo 64-bit (mục 6 của báo cáo cũ)

| Dự đoán cũ [suy luận] | Kết quả đo | Đánh giá |
|---|---|---|
| 32-bit khó tốt hơn 1,9 đến 2,0 ns | Critical path **1,66 đến 1,77 ns** | **Sai**: nhanh hơn 13 đến 17% |
| Đường CCU fabric → sharer directory vẫn sát critical path | Directory 14,6 đến 36,9% mẫu | Đúng |
| Slice FMA FP32 tệ ngang slice FP64 ở bản 64 | `mid_pipe_sum_q` 47 đến 49 cell, nằm ở WNS | Đúng |
| Multiplier hẹp hơn nên đỡ một chút | Vẫn nằm ở WNS (−0,452 ở tp1) | Đúng một phần: không còn là điểm nổi bật nhưng không dư slack |
| MMU/TLB 24 đến 33% | 24,5 đến 31,9% | Đúng; nay đã biết nguyên nhân là PMP |
| AES | Không được dự đoán | **Bỏ sót**: 7,2 đến 7,7% |

Lý do sai của dự đoán đầu: báo cáo 64-bit dùng `set_critical_range 0.5` và margin 20%, lần này không dùng critical range và margin 30%, nên so sánh WNS trực tiếp không hợp lệ. Chỉ nên so sánh critical path tuyệt đối.

## 6. Đánh giá các fix đã có (`rtl/pipe_profile`) theo số liệu 32-bit

Tất cả đã được cài và mô phỏng ở bước trước; ở đây chỉ đối chiếu với số đo mới.

| Fix | Bằng chứng trong dữ liệu 32-bit | Mức nhắm tới (tp2, trong 6.955 endpoint dưới −0,385) | Nhận định |
|---|---|---|---|
| **S4** PMP lưu sẵn mask | Mạnh: path 27 cell PMP → TLB (mục 3.2) | 2.537 (**36,5%**) cộng một phần frontend | **Giữ, ưu tiên cao nhất** |
| **S3** tầng request cho directory lookup | Mạnh: directory 41 đến 46 tầng | 966 + 160 (fabric) = 1.126 (**16,2%**) | Giữ |
| **S8** PLRU ghi trễ | Mạnh ở profile 0 và 1 (PLRU 3.065 đến 3.528 endpoint); **không áp dụng ở profile 2** (đã đọc đồng bộ) | 0 ở tp2; lớn ở tp1 | Giữ, chỉ có ích nếu chọn profile 0 hoặc 1 |
| **S2** thanh ghi đầu ra FPU (FP32 2→3 chu kỳ) | Trung bình: FMA 154 endpoint, `inp→mid` 47 đến 49 cell. S2 thêm thanh ghi **sau** FMA; vì retiming đã bật, công cụ có thể cân bằng lại ba tầng, nhưng **không bảo đảm** cắt được tầng `inp→mid` | 154 (**2,2%**) | Giữ, **chưa kiểm** hiệu quả; cần chạy DC |
| **S5** AXI4-Lite B/R spill | Yếu: 63 đến 68 endpoint, worst −0,397 ở tp2 | 33 (**0,5%**) | Giữ, chi phí rất thấp |
| **S7** cờ ASID theo entry TLB | **Không có path ASID nào** trong danh sách | 0 | Không có bằng chứng; chỉ nằm trong `PIPE_FULL` |
| **S11** sự kiện perf counter có thanh ghi | **Không có path perf counter nào** (PMU của cluster khác `perf_counters` của CVA6, đã sửa bằng profile 1 và 2) | 0 | Không có bằng chứng; chỉ nằm trong `PIPE_FULL` |
| **S9** loại ICG của directory (script, chưa chạy) | ICG directory 5,1% (tp0, tp1), 2,8% (tp2, không vi phạm ở mức 600 MHz) | 0 ở tp2 | Chỉ chuyển vi phạm sang mux, theo chính script; **không khuyến nghị** |
| S6 multiplier | Multiplier 1,7 đến 2,1% | bỏ theo yêu cầu "Bỏ hẳn S6" | Giữ nguyên quyết định |

**Tổng hợp ở tp2** (số endpoint dưới −0,385, cơ sở 6.955):

| Cấu hình | Nhắm tới | Phần trăm |
|---|---:|---:|
| `PIPE_SAFE` (S2, S3, S5) | 1.126 + 154 + 33 = 1.313 | **18,9%** |
| `PIPE_PMP` (cộng S4) | 3.850 | **55,4%** |
| `PIPE_FULL` (cộng S7, S8, S11) | 3.850 | **55,4%** (S7, S11 không có bằng chứng, S8 không áp dụng) |
| `PIPE_PMP` + N1 (AES) | 4.615 | **66,4%** |

Ở tp1 (cơ sở 8.766): S3+S8 cho directory và fabric 3.746, S4 1.595, S2 154, S5 47, N1 711, tổng **71,3%** (thêm ICG directory 512 thì 77,2%).

Các con số trên là **số endpoint bị nhắm tới**, không phải cam kết endpoint hết vi phạm: sau khi cắt một cone, endpoint có thể vẫn vi phạm bởi cone ngắn hơn nhưng vẫn quá dài. Mức cải thiện WNS chỉ đo được sau khi chạy lại DC.

## 7. Kế hoạch fix, theo cổng (gate)

Nguyên tắc: làm từ rẻ và ít rủi ro đến đắt; mỗi cổng có tiêu chí để quyết định có làm cổng sau không; chưa mô phỏng gì trước khi bạn duyệt.

### G0. Không đổi RTL, bạn chạy DC (rẻ nhất, nên làm trước)

| Việc | Cách làm | Câu hỏi nó trả lời |
|---|---|---|
| G0-a | Chạy lại **cùng RTL tp1 và tp2** với `CRITICAL_RANGE=0.3` (biến môi trường đã có sẵn trong `dc_main.tcl`; hiện đang là 0) | "Vách" −0,45 là giới hạn cấu trúc hay do công cụ chỉ tối ưu path tệ nhất? Nếu WNS cải thiện hơn 0,1 ns thì phần lớn nhóm ở 3.1 không phải giới hạn thật |
| G0-b | Thêm vào `dc_main.tcl` một báo cáo `report_timing -path end -max_paths 50000` | Thấy phần đuôi (hiện chỉ thấy 10.000 trong 38.000 đến 43.000 endpoint), cần cho mức margin 10% |
| G0-c | Truyền thêm `PARA_TIMING_PIPE` vào `ELAB_PARAMS` trong `user_setup.tcl` và trỏ `filelist.f` sang `rtl/pipe_profile/filelist_pipe_rv32.f` | Chưa có số đo nào của `PARA_TIMING_PIPE`; đây là điều kiện để đo S2, S3, S4, S5 |

Hai thay đổi G0-b, G0-c nằm trong flow tổng hợp của bạn (thư mục `asic/` ngoài repo mà tôi không có), nên tôi không tự sửa.

### G1. RTL đã có, chỉ cần tổng hợp (không viết thêm RTL)

- Cấu hình đề xuất: **`PARA_TIMING_PROFILE = 2` cộng `PARA_TIMING_PIPE = 2` (`PIPE_PMP`)**.
- Lý do chọn profile 2 làm nền: số endpoint dưới −0,385 thấp nhất (6.955 so với 8.766 của tp1), xóa hết vi phạm ở biên và reset, TNS tốt nhất (−8.371). Đổi lại WNS kém hơn tp1 0,027 ns.
- So sánh G1 với tp2: kỳ vọng mảng PMP→TLB (31,9%) và directory (14,6%) biến mất khỏi top; kiểm tra WNS và số endpoint vi phạm.
- Tiêu chí: nếu số endpoint dưới −0,385 giảm xuống còn khoảng 3.000 đến 3.200 và WNS không tệ hơn −0,48 thì S3, S4, S2, S5 hoạt động đúng như dự kiến.

### G2. RTL mới, cần bạn duyệt trước khi viết

**N1. Thanh ghi kết quả AES, dùng khe ghi ngược của MUL (độ trễ +1 chu kỳ)**

- Đây là fix mới duy nhất có bằng chứng mạnh mà chưa có trong `pipe_profile`: 7,2 đến 7,7% mẫu, 11,0% số endpoint dưới −0,385 ở tp2.
- Thiết kế: giữ kết quả AES trong một thanh ghi `aes_result_q` ở `ex_stage`, đưa ra mux `flu_result_o` ở cùng khe với `mult_valid` (một chu kỳ sau), và cho issue stage chặn ALU, ctrl_flow, CSR một chu kỳ sau khi phát lệnh AES, đúng như quy tắc đang có sau lệnh MUL (`issue_read_operands.sv:345-352`).
- **Vì sao rủi ro thấp hơn S6 đã bỏ:** S6 là multiplier hai chu kỳ, còn cửa sổ chặn của issue stage chỉ một chu kỳ nên hai lệnh va nhau trên bus cố định. N1 giữ **đúng hợp đồng một chu kỳ trễ thêm giống MUL hiện tại**, nên không cần mở rộng cửa sổ chặn.
- Ảnh hưởng hiệu năng: chỉ lệnh Zkn (AES, SHA) tăng độ trễ +1 chu kỳ và chặn một chu kỳ phát ALU/branch/CSR sau nó. Mọi chương trình không dùng Zkn không đổi.
- Hiệu quả dự kiến: bỏ khỏi path đoạn mux kết quả, ghi scoreboard và bypass (**khoảng 0,22 đến 0,29 ns**, đã hiệu chỉnh ngày 2026-11-29 sau khi đọc sâu RTL; con số 0,3 đến 0,4 ns ban đầu quá cao); phần AES tự nó (1,2 ns) còn lại. [suy luận, chưa kiểm]
- **Cập nhật 2026-11-29:** N1 được đặt thành tùy chọn `PARA_TIMING_G2`, cách làm chi tiết (kể cả việc dùng `flu_ready_o` để chặn khe ghi ngược, không sửa issue stage) nằm ở mục 12 của `project_support/reports/pipe_profile_2026-11-28/rtl_ip_report.md`. Một hệ quả cần biết: lệnh Zkn liên tiếp không phát được mỗi chu kỳ (một bubble sau mỗi lệnh).
- Cần kiểm chứng riêng: test lệnh AES và SHA với đáp án tính độc lập bằng Python, chuỗi AES→AES phụ thuộc, AES→ALU và ALU→AES liên tiếp, MUL→AES và AES→MUL, AES rồi branch sai, AES rồi trap, so với đường cơ sở.
- Đề xuất đặt thành tham số trực giao `PARA_TIMING_AES` (0/1) để không đổi nghĩa bốn mức `PARA_TIMING_PIPE` đã duyệt.

### G3. Chỉ làm nếu G0 đến G2 cho thấy vẫn còn vi phạm ở mức bạn chọn

| Mục | Điều kiện làm | Ghi chú |
|---|---|---|
| ~~D2. Tách mux đọc directory làm hai tầng~~ **rút lại 2026-11-29**; thay bằng tầng request cho update và cancel của directory (tùy chọn `PARA_TIMING_G3`, mục 12 của `rtl_ip_report.md`) | Directory vẫn dẫn ở G1 | Path đo được bắt đầu từ flip-flop trạng thái của fabric, không phải từ địa chỉ mảng, nên tách mux đọc không cắt được path. Tầng mới thêm 1 chu kỳ trước khi update/cancel được áp dụng; lookup cùng set ngay sau commit chờ thêm 1 chu kỳ |
| Frontend, LSU, HPDcache: phân tích riêng | Còn dưới −0,385 ở G1 | Mỗi họ là một vector 64 endpoint với nguồn khác nhau, cần xem path từng họ; một phần là PMP nên có thể tự biến mất sau S4 |
| LLC | Vẫn dưới mức | `axi_llc_locked` là mã third-party; chưa biết có được sửa không |
| Div/sqrt | Vẫn dưới mức | Vòng lặp một chu kỳ của T-Head `ct_vfdsu` radix-16; không có cách pipeline an toàn mà không đổi thuật toán |
| Multiplier | Chỉ khi bạn mở lại S6 | Quyết định S6 là của bạn |

## 8. Việc tôi không đề xuất và lý do

- **Tách clock theo từng CPU, không đồng bộ:** đã phân tích ở báo cáo 64-bit, các path vi phạm nằm trong từng tile và trong CCU, nên chia clock không giảm tầng logic.
- **Thêm S7, S11, S9 vào cấu hình mặc định:** không có path nào trong dữ liệu 32-bit chứng minh lợi ích (S7, S11) hoặc chỉ chuyển vi phạm (S9).
- **Hạ margin 30% xuống 10% để "đạt":** là quyết định ràng buộc của bạn; tôi chỉ nêu khoảng cách ở từng mức (mục 4).

## 9. Điều cần bạn quyết định

| # | Quyết định | Đề xuất của tôi |
|---|---|---|
| 1 | Mục tiêu timing nào là chuẩn để đánh giá "đạt": 1,282 ns (margin 30%), 1,515 ns (margin 10%), hay 1,667 ns (không margin)? | Tôi đánh giá theo cả ba mức; cần bạn chọn mức chính để quyết định cổng nào đủ |
| 2 | Chạy G0-a (critical range) và G0-c (truyền `PARA_TIMING_PIPE` vào flow) trước? | Có; tôi không thể chạy DC trong môi trường này |
| 3 | Duyệt viết kế hoạch chi tiết và RTL cho N1 (AES), kèm bộ test mới? | Có, sau khi G1 xác nhận S4 và S3 hoạt động |
| 4 | Giữ `PIPE_FULL` như hiện tại (có S7, S11 không bằng chứng) hay chỉ dùng `PIPE_PMP` làm mức mặc định cho 32-bit ASIC? | Dùng `PIPE_PMP`, giữ `PIPE_FULL` nguyên trạng |
| 5 | Nền profile: 2 (đề xuất) hay 1? | Profile 2 |

## 10. Hạn chế

- Mô hình timing là trước layout: wire load model, clock lý tưởng, SRAM black box. Kết quả sau P&R sẽ khác và thường xấu hơn.
- Mọi tỷ lệ theo nhóm tính trên mẫu 10.000 endpoint tệ nhất; phần đuôi (28.000 đến 33.000 endpoint) chưa nhìn thấy.
- Nhóm PMP→TLB ở tp1 được suy ra từ tp0 và tp2, chưa có path đầy đủ ở tp1.
- Các mức "tần số khả thi" và "WNS ở chu kỳ khác" là ước lượng bậc một.
- Phân loại endpoint theo tên thanh ghi là heuristic; một số vector (frontend, LSU) gom nhiều nguồn khác nhau.
- Chưa chạy DC ở đây; mọi nhận định về hiệu quả của fix là **[suy luận]** cho tới khi G1 có số đo.

## 11. Tái tạo số liệu

Thư mục `scripts/` (chạy bằng `python -I`, đọc thẳng từ zip, `BASE` trong `asic_lib.py` là thư mục gốc repo):

| Script | Việc |
|---|---|
| `asic_lib.py` | Bộ phân tích báo cáo DC (đổi `RUNS` thành ba zip này) |
| `asic_run.py` | Phân bố theo khối và nhóm path, ghi `data/asic_dist.json` |
| `asic_regpairs.py` | Cặp thanh ghi đầu → cuối, ghi `data/asic_regpairs.json` |
| `ep_groups.py` | Gom 10.000 endpoint theo thanh ghi |
| `categories.py` | Gán nguyên nhân gốc, đếm dưới −0,385, kịch bản fix; ghi `data/categories.json` |
| `path_by_end.py` | Path đầy đủ theo endpoint, gộp theo module |
| `worst_paths.py` | Path tệ nhất mỗi nhóm khối |
| `icg_groups.py` | Endpoint clock gating theo thanh ghi được gate |
| `show.py` | In bảng từ `asic_dist.json` |
| `neg_counts.py` | Đếm path âm của từng nhóm báo cáo, ghi `data/neg_counts.log` |

## 12. Phân tích sâu phần còn lại (khoảng 31%) và đề xuất fix không ảnh hưởng hiệu năng (2026-11-29)

Yêu cầu: đề xuất fix cho phần vi phạm chưa có fix, **không được ảnh hưởng hiệu năng**, mỗi fix có tham số chọn. Cơ sở: 6.955 endpoint vi phạm ở 600 MHz không margin của lần chạy tp2 (profile 2). Chưa sửa RTL.

### 12.1 Cách phân tích

Script `scripts/remaining_cones.py` lấy mọi path đầy đủ có trong báo cáo (reg2reg, violate, in2reg) của các họ endpoint còn lại và xếp mỗi path vào khối logic đầu tiên nó đi qua (PMP, FPU, AES, div/sqrt, decoder, instruction queue, MMU/TLB, HPDcache controller, LLC, fabric, bộ đếm CSR). Có 844 path. Tỷ lệ theo khối được nhân lên số endpoint của từng họ [suy luận: giả định path được báo cáo đại diện cho họ của nó].

| Họ endpoint (số endpoint dưới −0,385) | Khối mà path đi qua (số path) |
|---|---|
| Frontend, I-cache, commit, CSR (449) | MMU/TLB 65, decoder 49, PMP 48, khác 15, bộ đếm CSR 4, instruction queue 2 |
| HPDcache (322) | HPDcache controller 95, PMP 38, MMU/TLB 15, fabric 1 |
| Scoreboard khác (144) | khác (ALU/AES vào scoreboard) 53, FPU 48, PMP 18 |
| LLC (395) | LLC 95 (vòng bắt tay LLC với HPDcache khoảng 1/3, logic trong LLC khoảng 2/3) |
| LSU (484) | PMP 68, MMU/TLB 8, HPDcache 3, khác 1 |
| CCU fabric (160) | HPDcache controller sang fabric 38, logic trong fabric 24 |
| Div/sqrt (328) | FPU div/sqrt 35 |

### 12.2 Hai phát hiện làm thay đổi con số trước

1. **Một phần lớn "phần còn lại" đi qua PMP hoặc FMA**, tức là đã được S4 hoặc S2 cắt. Ví dụ path đến `lsu_i/i_pipe_reg_load` và `scoreboard.sbe.rd` bắt đầu ở `csr_regfile/pmpaddr_q`; path đến `scoreboard.sbe.ex.cause` bắt đầu ở `fma/mid_pipe_sum_q`. Ước lượng thêm khoảng 708 endpoint (10,2%) đã được nhắm tới.
2. **Hiệu chỉnh:** 160 endpoint "CCU fabric" trước đây được tính vào S3/G3 thực ra **không** đi qua directory: 61% đi từ HPDcache controller vào probe scheduler của fabric, 39% là logic trong fabric. Chúng được chuyển sang đề xuất G6 và G8.

Sau hai điều chỉnh này, các fix đã cài (S2, S3, S4, S5, G2 đến G5) nhắm tới khoảng **5.340 endpoint (76,8%)** thay vì 68,9%.

### 12.3 Đề xuất fix không thêm chu kỳ, có tham số chọn

| ID | Tham số đề xuất | Path nhắm tới | Cách sửa | Vì sao không ảnh hưởng hiệu năng | Ước lượng | Mức chắc chắn |
|---|---|---|---|---|---:|---|
| **G6** | `PARA_TIMING_G6` | Fabric: `reg_ctx_pa_line` qua 37 cell tới `reg_ctx_phase_done` | `w_victim_line_busy` hiện so sánh 8 x 8 địa chỉ line 52 bit mỗi chu kỳ (`m_vlsit_riscv_coh_fabric.sv:372-388`). Thay bằng ma trận thanh ghi `busy[slot][other]`, cập nhật từ giá trị kế tiếp của `valid`, `pa_line` và `victim_line` khi cấp phát, ghi victim hoặc giải phóng | Ma trận tính từ giá trị kế tiếp nên mỗi chu kỳ bằng đúng giá trị so sánh tổ hợp hiện tại: không trễ, không đổi hành vi | khoảng 23 (0,3%) (hiệu chỉnh: 9 trong 62 path mẫu của họ fabric; 62 là cỡ mẫu) | Cao về tính đúng |
| **G7** | `PARA_TIMING_G7` | Vòng bắt tay LLC, router, HPDcache rồi về bộ đếm in-flight của `axi_demux_simple` trong LLC (67 tầng; cả 33 path mẫu đi qua RREADY, không path nào qua BREADY) | Đặt `fall_through_register` (common_cells) trên kênh R (và B) giữa LLC và router, trong wrapper của dự án `m_vlsit_axi_llc.sv` | Thanh ghi fall-through chỉ cắt đường READY; VALID và dữ liệu đi thẳng khi đầu ra sẵn sàng, nên không thêm chu kỳ; khi đầu ra dừng, nhịp dữ liệu được giữ sẵn nên thông lượng không giảm | khoảng 137 (2,0%) | Cao: đã xác nhận là kênh R |
| **G8** | `PARA_TIMING_G8` | HPDcache `rtab`, controller, tile rồi tới probe scheduler của fabric (ICG) | `fall_through_register` trên kênh probe vào HPDcache (ở tile coherence adapter), để fabric thấy READY của bộ đệm thay vì READY tổ hợp của HPDcache | Như G7: không thêm chu kỳ cho probe | khoảng 98 (1,4%) | Trung bình: tín hiệu chính xác cần xác nhận |
| **G9** | biến script DC `SYN_EXCLUDE_GATING_LIST` (không đổi RTL) | Endpoint là latch clock gating (ICG): `npc_q`, `icache_data_q`, `scoreboard.sbe.rd`, `cmo_fault_vaddr_q`, `lsu_bypass.mem_q`, `probe_lock_nline_q`, ICG trong LLC | Loại các thanh ghi này khỏi clock gating tự động (`set_clock_gating_registers -exclude_instances`) | Không đổi RTL hay chu kỳ; đổi lại tốn công suất động | khoảng 141 endpoint ICG (2,0%), chỉ giảm phần phụ trội của ICG (khoảng 0,05 đến 0,1 ns) | Thấp: cone enable vẫn dài, có thể chỉ chuyển vi phạm |
| **G10** | `PARA_TIMING_G10` | `csr_regfile/instret_q` (tăng 64 bit theo số lệnh commit) | Chia bộ đếm 64 bit thành nửa thấp và nửa cao với carry được đăng ký; khi đọc `instret`/`instreth` thì cộng carry đang treo | Đếm và đọc vẫn đúng từng chu kỳ | khoảng 10 (0,1%) | Cao, nhưng phần nhỏ |
| G11 (gần bằng 0) | `PARA_TIMING_G11` | TLB, PMP rồi I-cache/HPDcache/frontend (phần còn lại sau S4) | Lưu kết quả kiểm tra PMP của cả trang vào entry TLB khi PTW nạp; lookup chỉ dùng bit đã lưu. Ghi PMP thì xóa TLB (privileged spec yêu cầu SFENCE.VMA sau khi đổi PMP) | Không thêm chu kỳ khi vùng PMP căn theo trang 4 KiB (cách hệ điều hành thường dùng). **Khi biên một vùng PMP nằm giữa trang, cần một chu kỳ chờ** để kiểm tra đầy đủ: ảnh hưởng hiệu năng trong trường hợp hiếm, cần bạn quyết định | khoảng 250 (3,6%) | Trung bình; sửa PTW, TLB, MMU |

Tổng các đề xuất không thêm chu kỳ (G6, G7, G8, G10): khoảng **268 endpoint (3,9%)**; G9 giúp thêm một phần chưa định lượng; G11 thêm khoảng 3,6% nếu chấp nhận chu kỳ chờ trong trường hợp hiếm.

### 12.4 Phần không có fix nào thỏa "không ảnh hưởng hiệu năng" (khoảng 15%)

| Khối | Endpoint | Lý do |
|---|---:|---|
| FPU div/sqrt (`ct_vfdsu` radix-16 SRT) | 328 | Mỗi chu kỳ là một bước lặp: chọn chữ số thương từ bảng (12 cell) rồi cập nhật phần dư (21 đến 24 cell). Muốn ngắn hơn phải tách bước lặp thành hai chu kỳ hoặc giảm radix, cả hai làm phép chia/căn chậm hơn |
| LLC: logic bên trong (bloom filter, `desc_q`, tag store, FIFO trạng thái) | khoảng 265 | Chuỗi bắt tay bên trong khối third-party `axi_llc`; không có điểm cắt không trễ ở biên. Riêng bộ đếm BIST của tag (`i_tag_pattern_gen`, 17 cell) chỉ chạy lúc khởi động: có thể cho nó chạy mỗi hai chu kỳ (khởi động lâu gấp đôi một lần, không ảnh hưởng lúc chạy) |
| HPDcache controller: chọn victim (LFSR), quyết định stage 1, `rtab` | khoảng 205 | Logic quyết định của bộ điều khiển miss; đăng ký ở giữa sẽ thêm một chu kỳ cho mỗi miss |
| Decoder: `instr_queue`, id_stage, decoder, `issue_q` | khoảng 120 | Chuyển giải mã lệnh nén sang phía ghi của hàng đợi lệnh không thêm chu kỳ, nhưng phía ghi cũng đã sát giới hạn (`icache_data_q` −0,469), nên chỉ chuyển vi phạm |
| ALU/AES vào scoreboard (phần không thuộc G2) và các họ nhỏ khác | khoảng 140 | Đường ALU một chu kỳ cố hữu của CVA6 |

### 12.5 Tổng kết

| Nhóm | Endpoint | Tỷ lệ |
|---|---:|---:|
| Đã có fix (S2, S3, S4, S5, G2 đến G5), sau hiệu chỉnh | khoảng 5.340 | 76,8% |
| Đề xuất mới, không thêm chu kỳ (G6, G7, G8, G10) | khoảng 268 | 3,9% |
| Đề xuất gần bằng 0 (G11, chờ một chu kỳ khi biên PMP nằm giữa trang) | khoảng 250 | 3,6% |
| G9 (script DC, giảm phụ trội ICG) | một phần của 141 | chưa định lượng |
| Không có fix thỏa ràng buộc hiệu năng | khoảng 1.060 | 15,2% |

Với ràng buộc "không ảnh hưởng hiệu năng", mức tối đa đạt được ở 600 MHz không margin là khoảng **81%** (85% nếu chấp nhận G11). Phần còn lại cần đánh đổi chu kỳ (div/sqrt, HPDcache, decoder) hoặc chấp nhận tần số thấp hơn. Mọi con số là ước lượng từ path được báo cáo; chỉ lần chạy DC mới cho kết quả thật.

Thứ tự đề xuất: G6 và G7 trước (bằng chứng rõ, rủi ro thấp, không đổi giao thức), rồi G8 sau khi xác nhận tín hiệu, G10; G9 khi chạy DC; G11 chỉ khi bạn chấp nhận chu kỳ chờ trong trường hợp hiếm.


## 13. Đánh giá lại ở mục tiêu thật: 600 MHz có margin 30 % (chu kỳ 1,282 ns) (2026-11-30)

**Hiệu chỉnh.** Mục tiêu của các fix 600 MHz là **slack ≥ 0 ở 1,282 ns** (`CLK_MARGIN 0.3`, đúng như các lần chạy DC), không phải 600 MHz không margin. Các tỷ lệ ở Mục 11 và 12 (68,9 %, 76,8 %, khoảng 79 %, 81 %) được tính theo ngưỡng không margin (slack < −0,385 ns, 6.955 endpoint), nên **không phải tỷ lệ đạt mục tiêu**. Ở 1,282 ns, tp2 có 39.242 path vi phạm; danh sách endpoint chỉ chứa 10.000 endpoint xấu nhất (slack −0,482 đến −0,304 ns), các endpoint có slack từ −0,30 ns đến 0 không có trong dữ liệu chi tiết. Một tầng vừa khoảng **30 cell** ở 1,282 ns (báo cáo timing chi tiết, Mục 6.1).

Cách tính (`scripts/margin30_coverage.py`, kết quả `data/margin30_coverage_tp2.log`): với mỗi endpoint trong 10.000, cộng mức lợi ước lượng của các fix đã cài cho họ của nó (số cell bỏ được x 0,0404 ns, hoặc chỉ cho phần path mà fix tác động), rồi đếm endpoint có slack ≥ 0. Đây là ước lượng, chưa phải kết quả tổng hợp.

| Họ endpoint | Endpoint (trong 10.000) | Đóng được bằng fix đã cài | Slack path xấu nhất: hiện tại -> sau fix tốt nhất | Còn thiếu (cell) |
|---|---:|---:|---|---:|
| PMP -> TLB entries (S4) | 3.185 | 100 % | −0,466 -> +0,100 | 0 |
| Sharer directory (S3, G3, S8) | 1.455 | 31 % | −0,479 -> −0,116 | 2,9 |
| Vòng write-back AES/MUL/FPU (S2, G2, G4) | 768 | 0 % | −0,482 -> −0,159 | 3,9 |
| Frontend / I-cache / commit / CSR (S4 một phần) | 754 | 12 % | −0,481 -> −0,077 | 1,9 |
| HPDcache (S4 một phần) | 702 | 0 % | −0,482 -> −0,199 | 4,9 |
| Coherence fabric (S3/G3, G6) | 610 | 12 % | −0,480 -> −0,117 | 2,9 |
| LSU bypass / load pipe (S4) | 574 | 0 % | −0,474 -> −0,192 | 4,7 |
| LLC (G7, vòng R) | 476 | 35 % | −0,473 -> +0,093 (vòng R) | 0 ở vòng R, chưa có fix cho phần trong LLC |
| FPU chia/căn | 395 | 0 % | −0,476 -> −0,476 | 11,8 |
| Directory ICG enable | 280 | 100 % | −0,341 -> +0,023 | 0 |
| Multiplier / divider (G4) | 212 | 70 % | −0,482 -> +0,318 | 0 (multiplier) |
| Khác: ghi register file (int 35, FP 52), `ptw_pptr_q` (48), perf counters (47), FPU cast (9) | 204 | 0 % (tính bảo thủ) | −0,481 | khoảng 12 |
| Scoreboard (rd, cause) | 160 | 0 % | −0,478 -> −0,155 | 3,8 |
| FPU FMA (S2) | 154 | 100 % | −0,482 -> +0,165 | 0 |
| CSR block (S5) | 65 | 100 % | −0,397 -> +0,203 | 0 |
| PMU counters | 6 | 0 % | −0,470 | 11,6 |
| **Tổng** | **10.000** | **khoảng 46 %** | | |

Nhận xét:

- Ở mục tiêu thật, các fix đã cài đóng khoảng **46 %** của 10.000 endpoint xấu nhất [ước lượng]. Các endpoint có slack từ −0,30 ns đến 0 (khoảng 29.000) cần mức lợi nhỏ hơn và phần lớn thuộc các họ đã có fix, nhưng dữ liệu không cho phân loại chúng.
- Năm họ chỉ còn thiếu **2 đến 5 cell** ở path xấu nhất: directory, fabric, frontend, write-back/scoreboard, LSU, HPDcache. Đây là mục tiêu của các fix tiếp theo.
- FPU chia/căn (12 cell), perf counters, ghi register file và PMU thiếu khoảng 12 cell: cần cắt cả một tầng.
- Giới hạn "không ảnh hưởng hiệu năng" ở 1,282 ns thấp hơn nhiều so với ước lượng 81 % trước đây.

### 13.1 Ứng viên fix tiếp theo cho mục tiêu 1,282 ns

| ID đề xuất | Thay đổi | Họ nhắm tới | Ảnh hưởng hiệu năng |
|---|---|---|---|
| G12 | Ghi register file và scoreboard một chu kỳ sau write-back, kết quả vẫn được bypass từ thanh ghi kết quả (lệnh phụ thuộc không chờ thêm) | vòng write-back, scoreboard, ghi register file (int, FP) | không (CPI giữ nguyên nếu bypass đầy đủ) [cần kiểm tra trên RTL] |
| G13 | Giải mã sẵn lệnh nén (RVC) khi nạp I-cache, bỏ khỏi đường decode | frontend (phần decoder) | không |
| G8 | Fall-through register trên kênh probe vào HPDcache | fabric (64 % path của họ) | không |
| G11 | Bit PMP của cả trang lưu trong entry TLB | LSU, frontend, HPDcache (phần qua PMP), `ptw_pptr_q` | chờ 1 chu kỳ khi biên vùng PMP nằm giữa trang (hiếm) |
| G10 | Bộ đếm `instret` và perf counters: carry và sự kiện đăng ký | perf counters | không (đếm chậm 1 chu kỳ, như S11) |
| G14 | Đọc directory 2 tầng pipelined | sharer directory (2,9 cell còn thiếu) | +1 chu kỳ cho mỗi miss L1 đi qua directory |
| G15 | Tách quyết định stage 1 của HPDcache (chọn victim, cập nhật replay table chậm 1 chu kỳ) | HPDcache | +1 chu kỳ cho mỗi miss |
| G16 | Chia/căn FPU radix-4 thay vì radix-16 | FPU chia/căn | FDIV/FSQRT chậm hơn khoảng 2 lần (lệnh hiếm trong mã số nguyên) |

G12, G13, G8 và G10 không ảnh hưởng hiệu năng; G11, G14, G15 và G16 có chi phí nhỏ trong trường hợp hiếm hoặc chỉ khi miss, cần bạn quyết định.

## 14. Cấu hình timing tối ưu, đánh giá impact và số vi phạm được giải quyết (2026-12-01)

Mục này tổng hợp mọi option đã cài trong `rtl/pipe_profile` (đến commit `10cc62c`, G11f), chọn cấu hình tối ưu cho mục tiêu thật **600 MHz có margin 30 % (chu kỳ 1,282 ns)** và ước lượng số vi phạm được giải quyết. Tất cả con số timing ở đây là **ước lượng từ phân tích path của lần chạy DC tp2 (chưa có lần tổng hợp nào bật các option)**; số chu kỳ là **đo bằng mô phỏng**.

### 14.1 Bảng cấu hình

| Parameter (TOP) | Giá trị tối ưu | Cấu hình "không tốn hiệu năng" | Tác dụng | Chi phí hiệu năng (đo) | Kiểm chứng |
|---|---|---|---|---|---|
| `PARA_TIMING_PROFILE` | 2 | 2 | cắt biên cluster, PMU, reset release (REF-001 Mục 8.3) | độ trễ biên +1..2 chu kỳ (đã chấp nhận trước) | DC tp2, regression |
| `PARA_TIMING_PIPE` | 3 (`PIPE_FULL`) | 2 (`PIPE_PMP`) | 1: S2 (FPU +1 tầng), S3 (directory), S5 (AXI4-Lite); 2: +S4 (mask/base NAPOT); 3: +S7, S8, S11 | S2: +1 chu kỳ mỗi lệnh FP (FP-LAT +16/16, CVT-LAT +16/8 cặp); S3: LD-LAT 0..+3 trên 8 miss; S5: +1 chu kỳ mỗi response AXI4-Lite; S11: sự kiện perf đếm chậm 1 chu kỳ | regression |
| `PARA_TIMING_G2` | 1 | 0 | thanh ghi kết quả Zkn (AES/SHA) | +1 chu kỳ cho lệnh phụ thuộc Zkn (AES-LAT +16/16) | regression |
| `PARA_TIMING_G3` | 1 | 1 | thanh ghi request update/cancel của directory | không đo được (LD-LAT +0) | regression |
| `PARA_TIMING_G4` | 1 | 0 | nhân 2 tầng | MUL phụ thuộc +1 chu kỳ (MUL-LAT +16/16, MUL-STREAM +16/16) | regression |
| `PARA_TIMING_G5` | 1 | 1 | S-box AES dạng bảng | không | SBOX-ALL |
| `PARA_TIMING_G6` | 1 | 1 | ma trận so khớp victim line đăng ký trong fabric | không (cycle-exact) | VIC-BUSY |
| `PARA_TIMING_G7` | 1 | 1 | fall-through register trên kênh R của LLC | không (không thêm chu kỳ) | regression, test stall |
| `PARA_TIMING_G10` | 1 | 1 | bộ đếm `instret` với increment đăng ký | không (giá trị đọc giống hệt mỗi chu kỳ) | G10-EQ, CNT-RW |
| `PARA_TIMING_G12` | 1 | 1 | forwarding write-back 1 tầng, payload scoreboard không phụ thuộc flush, bỏ silencing toán hạng | không (cycle-exact) | G12-EQ, FWD-ALL |
| `PARA_TIMING_G11D` (+ `_ID_ENTRIES` 4, `_SUB_ENTRIES` 2) | 1 | 0 | quyết định PMP của load/store lấy từ cache trang | +2 chu kỳ mỗi refill DTLB; khoảng +5 mỗi trang chưa có trong cache | G11D-EQ, PMP-PAGE, PMP-MMODE, PMP-FLUSH |
| `PARA_TIMING_G11F` (+ `_ID_ENTRIES` 2, `_SUB_ENTRIES` 1) | 1 | 0 | quyết định X (PMP + vùng thực thi) của fetch lấy từ cache | +2 chu kỳ mỗi refill ITLB; khoảng +4 mỗi trang code chưa có trong cache | G11F-EQ, PMP-FETCH |

Chuỗi tham số cho DC (cấu hình tối ưu, 2 hart):
`PARA_CPU_NUM=2,PARA_TIMING_PROFILE=2,PARA_TIMING_PIPE=3,PARA_TIMING_G2=1,PARA_TIMING_G3=1,PARA_TIMING_G4=1,PARA_TIMING_G5=1,PARA_TIMING_G6=1,PARA_TIMING_G7=1,PARA_TIMING_G10=1,PARA_TIMING_G12=1,PARA_TIMING_G11D=1,PARA_TIMING_G11F=1`, filelist `rtl/pipe_profile/filelist_pipe_rv32.f`.

Tổ hợp này đã lint sạch (`verification/pipe_profile/lint_g11f_summary.log`, dòng G3/G5/G6/G7/G10/G12/G11d/G11f). Regression đầy đủ đã chạy cho từng option và cho G11d + G11f; **tổ hợp đầy đủ chưa được chạy regression một lần** (mỗi option đã kiểm chứng riêng; các option không dùng chung RTL ngoài phần nối parameter, trừ G11d/G11f vốn đã chạy chung).

### 14.2 Tác động hiệu năng tổng hợp

| Nhóm | Option | Ảnh hưởng CPI |
|---|---|---|
| Không tốn chu kỳ | S4, S7, S8, G3, G5, G6, G7, G10, G12 | 0 (G6, G10, G12 chứng minh cycle-exact bằng trace và EQ) |
| Tốn khi dùng lệnh cụ thể | S2 (FP), G2 (Zkn), G4 (MUL) | +1 chu kỳ cho lệnh phụ thuộc loại đó; mã số nguyên không dùng FP/Zkn/MUL thì 0 |
| Tốn khi miss | S3 (miss L1 qua directory, 0..+3 / 8 miss), G11d (+2 / refill DTLB, khoảng +5 / trang dữ liệu mới), G11f (+2 / refill ITLB, khoảng +4 / trang code mới) | Linux (trang đồng nhất, miss TLB 0,1–0,5 %): khoảng 0,05–0,3 %; firmware M-mode chạy thẳng: khoảng 0,3–0,5 % |
| Tốn ở bus cấu hình | S5 | +1 chu kỳ mỗi response AXI4-Lite |

Đo trên regression (cả bài test, gồm lần chạm đầu mọi trang, TP2 PIPE3): bản gốc 84.308 chu kỳ, G11d 84.994 (+0,8 %), G11d + G11f 85.580 (+1,5 %); đây là cận trên vì chương trình test ngắn và đổi trang liên tục (`project_support/reports/pipe_profile_2026-11-28/rtl_ip_report.md` Mục 19.11, 20.12).

### 14.3 Số vi phạm được giải quyết

Cách tính: `scripts/margin30_coverage_v2.py` (kết quả `data/margin30_coverage_v2_tp2.log`, `data/margin30_coverage_v2_tp2_nomargin.log`). Các option đến G7 dùng mô hình họ endpoint của Mục 13, với một hiệu chỉnh: trong hai họ write-back, endpoint có path đầy đủ được cộng từ S2/G2/G4 đúng số cell của path **sau đầu ra** của FPU, AES hay bộ nhân mà path đi qua (các option này đăng ký đầu ra khối đó); path không qua khối nào thì không được cộng (Mục 13 cộng 8 cell cho cả họ). G12, G10, G11d, G11f được tính theo **path thực** của từng endpoint (2.363 trong 10.000 endpoint có path đầy đủ trong báo cáo DC): số cell PMP mà path đi qua, path qua `resolved_branch` vào payload scoreboard, số cell forwarding, `instret_q`. Endpoint không có path được ngoại suy theo nhóm (họ + tên thanh ghi endpoint); nhóm không có path nào thì không được cộng lợi mới (bảo thủ).

**Ở mục tiêu thật, 1,282 ns (tp2: 39.242 path vi phạm; danh sách chi tiết gồm 10.000 endpoint xấu nhất, slack −0,482 đến −0,304 ns):**

| Bước (cộng dồn) | Endpoint đạt slack ≥ 0 (trên 10.000) | Tỷ lệ | Tăng thêm |
|---|---:|---:|---:|
| Các option đến G7 (PROFILE 2, PIPE 3, G2–G7) | 4.620 | 46,2 % | |
| + G12 | 4.859 | 48,6 % | +239 |
| + G10 | 4.936 | 49,4 % | +77 |
| + G11d | 5.140 | 51,4 % | +204 |
| + G11f | **5.199** | **52,0 %** | +59 |

**Ở 600 MHz không margin (1,667 ns; 6.955 endpoint có slack < −0,385 ns ở 1,282 ns):** đến G7 5.399 (77,6 %), + G12 5.471, + G10 5.510, + G11d 5.594, + G11f **5.641 (81,1 %)**.

Theo họ (1,282 ns, cấu hình tối ưu):

| Họ endpoint | Endpoint | Đạt sau tất cả option | Option đóng góp chính | Còn lại | Còn thiếu ở path xấu nhất (ước lượng) |
|---|---:|---:|---|---:|---|
| PMP -> TLB entries | 3.185 | 3.185 | S4 | 0 | |
| Sharer directory | 1.455 | 455 | S3, G3, S8 | 1.000 | khoảng 3 cell |
| Vòng write-back (scoreboard result, toán hạng, flush addr) | 768 | 171 | G2, G12 | 597 | path ALU -> kết quả scoreboard: khoảng 4–8 cell |
| Frontend / I-cache / commit / CSR | 754 | 237 | G10 (`instret`), G11f, S4 | 517 | khoảng 2–4 cell (decode, redirect) |
| HPDcache | 702 | 43 | G11d | 659 | khoảng 5 cell (probe lock, replay table) |
| Coherence fabric | 610 | 75 | S3/G3, G6 | 535 | khoảng 3 cell (probe-busy, G8 chưa làm) |
| LSU bypass / load pipe | 574 | 116 | G11d | 458 | khoảng 3–5 cell (bypass FIFO) |
| LLC | 476 | 167 | G7 | 309 | logic trong LLC: chưa có option |
| FPU chia/căn | 395 | 0 | | 395 | khoảng 12 cell |
| Directory ICG enable | 280 | 280 | S3, G3 | 0 | |
| Multiplier / divider | 212 | 148 | G4 | 64 | divider: chưa có option |
| Khác (ghi register file, `ptw_pptr_q`, perf counters) | 204 | 13 | G11f | 191 | khoảng 12 cell |
| Scoreboard (rd, cause) | 160 | 90 | G12, G11d | 70 | khoảng 4 cell |
| FPU FMA | 154 | 154 | S2 | 0 | |
| CSR block | 65 | 65 | S5 | 0 | |
| PMU counters | 6 | 0 | | 6 | khoảng 12 cell |
| **Tổng** | **10.000** | **5.199** | | **4.801** | |

**Toàn bộ 39.242 path vi phạm.** 29.242 endpoint có slack từ −0,30 ns đến 0 không có trong dữ liệu chi tiết nên không đếm trực tiếp được. Chúng cần mức lợi nhỏ hơn (dưới khoảng 7 cell), nên tỷ lệ đóng của chúng ít nhất bằng tỷ lệ của 10.000 endpoint xấu nhất **nếu** phân bố theo họ tương tự. Với giả thiết đó, cấu hình tối ưu giải quyết **ít nhất khoảng 20.400 / 39.242 (khoảng 52 %)** path vi phạm, và còn **khoảng 18.800** [ước lượng, cần lần chạy DC xác nhận].

### 14.4 Nhận định

1. Với cấu hình tối ưu, khoảng một nửa số vi phạm ở 1,282 ns được giải quyết; ở 600 MHz không margin là khoảng 81 %. **Chưa đủ để đạt 600 MHz có margin.**
2. G12, G10, G11d, G11f cộng thêm 5,8 điểm phần trăm ở 1,282 ns (579 endpoint xấu nhất), ít hơn mức kỳ vọng khi lập plan, vì phần lớn endpoint của các họ đó có path xấu nhất không đi qua logic mà option cắt (ví dụ path ALU -> kết quả scoreboard, FIFO bypass của LSU, probe lock của HPDcache).
3. Phần còn lại tập trung ở: sharer directory (1.000), vòng write-back và scoreboard (667), HPDcache (659), fabric (535), frontend (517), LSU (458), FPU chia/căn (395), LLC (309). Ứng viên tiếp theo theo Mục 13.1: G8 (fabric), G13 (decode RVC sẵn), G14 (directory 2 tầng), G15 (HPDcache), G16 (chia/căn radix-4), cùng một option mới cho đường ALU -> kết quả scoreboard.
4. Bước kiểm chứng cần làm tiếp: một lần chạy DC tp2 với chuỗi tham số của Mục 14.1 để thay các ước lượng trên bằng số đo.

