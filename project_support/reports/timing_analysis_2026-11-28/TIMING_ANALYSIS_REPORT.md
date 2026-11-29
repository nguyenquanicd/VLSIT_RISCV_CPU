# Báo cáo phân tích timing: cluster 64-bit 2 hart, FPGA (VP1902) và ASIC (M31 40 nm), kèm suy luận cho cluster 32-bit

Ngày phân tích: 2026-11-28. Ngôn ngữ: tiếng Việt, giữ nguyên thuật ngữ tiếng Anh của công cụ.
Nguồn: 5 file zip kết quả tổng hợp, liệt kê ở mục 1. Mọi con số ở mục 0 đến 5 đọc trực tiếp từ các báo cáo trong zip. **Mục 6 (cluster 32-bit) là suy luận** từ RTL và cấu hình, chưa có lần tổng hợp nào của bản 32-bit; mọi câu trong mục 6 đều mang mức tin cậy riêng.

## 0. Tóm tắt

### 0.1 Đây là cluster nào

**Cả 5 zip (1 FPGA, 4 ASIC) là cluster 64-bit (RV64, Sv39), 2 hart. Không có số liệu tổng hợp nào của cluster 32-bit.** Mục 6 suy luận cho bản 32-bit từ kết quả này.

Tên module TOP không phân biệt được hai bản: cả hai dùng chung `m_vlsit_riscv_cluster_axi_top`, filelist mới quyết định core. Vì vậy kết luận dựa vào độ rộng thanh ghi có trong báo cáo (đọc lại từ tên thanh ghi trong các báo cáo thô):

| Đặc trưng | Giá trị trong báo cáo | Giá trị nếu là bản 32-bit |
|---|---|---|
| `mult_result_q` của multiplier (ASIC), chỉ số bit lớn nhất | **127** (128 bit) | 64 bit (nhân 32×32) |
| `satp.asid` (ASIC), chỉ số bit lớn nhất | **15** (16 bit, ASID của Sv39) | 9 bit (ASID của Sv32) |
| Slice FMA của FPU (ASIC) | Có **cả hai**: `parallel_slices_0` (FP32) và `parallel_slices_1` (FP64; `mid_pipe_sum_q` có chỉ số bit lớn nhất 162, tức 163 bit) | Chỉ còn slice FP32 (`RVD = 0`) |
| Số hart | 2 (chỉ có `gen_tile_0` và `gen_tile_1`) | 2 (cùng cấu hình `PARA_CPU_NUM = 2`) |
| Timing profile | FPGA: 1 và 2; ASIC: 1 và 2 | 0, 1, 2 đều có |

Cấu hình đã đối chiếu trong repo: bản 64-bit dùng `cv64a6_imafdc_sv39_hpdcache_wb_config_pkg.sv` (XLEN 64, RVD 1); bản 32-bit dùng `cv32a6_imafc_sv32_hpdcache_wb_config_pkg.sv` (XLEN 32, RVD 0, Sv32, PLEN 34). Hai gói giống nhau về kích thước cache (I$ 16 KB 4-way, D$ 32 KB 8-way, dòng 128 bit), số entry scoreboard (8), số entry PMP (8) và số entry TLB (16 lệnh, 16 dữ liệu).

**Cấu hình đã phân tích:**

| | FPGA | ASIC |
|---|---|---|
| Cluster | 64-bit, 2 hart | 64-bit, 2 hart |
| Profile | 1 (`tile_cuts`) và 2 (`boundary`) | 1 (`tp1`) và 2 (`tp2`) |
| Tần số | 100 và 200 MHz | "600" và "800" (chu kỳ tổng hợp 1,389 và 1,042 ns) |
| Công cụ, đích | Vivado 2025.1, `xcvp1902-vsva6865-2MP-e-S`, OOC | Design Compiler X-2025.06-SP5, M31 40 nm SS 0,99 V 125 °C |

### 0.2 Tóm tắt

| Cluster 64-bit, 2 hart | FPGA (Vivado, VP1902) | ASIC (Design Compiler, M31 40 nm) |
|---|---|---|
| Tần số xem xét | 100 MHz và 200 MHz (10 ns, 5 ns) | "600" và "800 MHz", tổng hợp ở chu kỳ **1,389 ns** và **1,042 ns** vì SDC cộng margin 20% (hiệu dụng 720 và 960 MHz) |
| Kết quả tốt nhất | Sau route, 100 MHz, tile cuts: **WNS −0,697 ns**, 76.030 endpoint vi phạm | 600 MHz: **WNS −0,63 ns**; 800 MHz: **WNS −1,01 ns** |
| Số lượng vi phạm | 76.030 đến 2.879.985 endpoint (tùy cấu hình) | 58.213 đến 101.919 endpoint |
| Path vi phạm chính nằm ở | Đường FPU (cast/FMA) vào issue stage; mảng SRAM bằng flip-flop của HPDcache; CSR/PMP vào scoreboard | FPU FMA; CCU fabric vào sharer directory; MMU/TLB; scoreboard; multiplier; issue read-operands |
| Nguyên nhân gốc | **Bộ nhớ L1 và directory được hiện thực bằng flip-flop** (Block RAM và URAM đều bằng 0); routing chiếm 74 đến 85% độ trễ | **Độ sâu logic của chính RTL**: critical path luôn khoảng **2,0 ns** bất kể mục tiêu, nên không đạt 1,39 ns hay 1,04 ns |
| Đề xuất ngắn | Ánh xạ SRAM vào BRAM/URAM; thêm tầng pipeline cho FPU; dùng profile 1 | Dùng profile 2; thêm tầng pipeline cho FPU, lookup của directory và PMP; loại directory khỏi auto clock gating |

**Kết luận về tần số.** Ở corner này (SS, 0,99 V, 125 °C), RTL hiện tại đạt critical path khoảng 2,0 ns. Với quy ước margin 20% của SDC, điều đó tương ứng `CLK_FREQ` khoảng **415 MHz**. Mục tiêu 600 MHz cần giảm path khoảng 31%, mục tiêu 800 MHz cần giảm khoảng 50%. Mục tiêu 800 MHz **không đạt được bằng thay đổi nhỏ**. Đây là ước lượng từ chu kỳ và critical path, chưa có lần chạy xác nhận.

**Cluster 32-bit (mục 6, suy luận).** Rất có thể bản 32-bit bị **cùng vấn đề chính** và gần như cùng giới hạn tần số: đường CCU fabric → sharer directory (RTL dùng chung, không đổi) vẫn nằm sát critical path nên bản 32-bit khó tốt hơn khoảng 1,9 đến 2,0 ns; phần FPU hầu như không đổi (bản 32-bit giữ nguyên slice FMA FP32, mà slice này **đo được** tệ ngang slice FP64 ở bản 64-bit; cast và divider cũng không đổi); chỉ multiplier hẹp hơn nên đỡ một chút; trên FPGA thì BRAM = 0 là vấn đề độc lập với XLEN. Khác biệt đáng kể nhất là directory: 22 bit tag cao bằng 0 có thể làm giảm khoảng 43% flip-flop của directory (OPEN-X32-DIR). Toàn bộ chỉ là suy luận, cách kiểm chứng ở mục 6.6.

**Tổng hợp fix (mục 5).** Mục 5 gom mọi đề xuất, giải thích từng fix và tính phần trăm endpoint mà mỗi fix nhắm tới. Năm fix chính (FPU, CCU, PMP, AXI4-Lite, multiplier) nhắm tới **28,9 đến 39,0%** (phần chắc) và tối đa **62 đến 69%** (nếu PMP xử lý toàn bộ MMU/TLB) của 10.000 endpoint tệ nhất, nhưng **WNS dự kiến gần như không đổi** vì scoreboard, `issue_read_operands`, LSU, LLC và divider vẫn nằm sát WNS và chưa có fix. FPGA: chọn profile 1 giảm 89% endpoint vi phạm ở 100 MHz.

## 1. Dữ liệu và cách đọc

| Zip | Loại | Cấu hình (đều cluster **64-bit**) | Công cụ |
|---|---|---|---|
| `vlsit_multicore_riscv_cluster_v2.zip` | FPGA | 2 hart, `xcvp1902-vsva6865-2MP-e-S`; `tile_cuts` (PARA_TIMING_PROFILE=1) và `boundary` (=2); 100 và 200 MHz; báo cáo post-synth và post-route | Vivado 2025.1 |
| `hssc1200pl_2h_600_tp1.zip` | ASIC | 2 hart, profile 1, `CLK_FREQ`=600 | Design Compiler X-2025.06-SP5 |
| `hssc1200pl_2h_600_tp2.zip` | ASIC | 2 hart, profile 2, 600 | như trên |
| `hssc1200pl_2h_800_tp1.zip` | ASIC | 2 hart, profile 1, 800 | như trên |
| `hssc1200pl_2h_800_tp2.zip` | ASIC | 2 hart, profile 2, 800 | như trên |

- **Profile** (README của FPGA): profile 1 "tile cuts" chèn AXI cut mỗi tile và pipeline cho sự kiện PMU; profile 2 "boundary" chèn cut AXI ở biên ngoài, đọc directory đồng bộ, pipeline cho PMU và cho việc nhả reset, và bỏ qua cut theo tile.
- **ASIC:** thư viện `M31HSSC1200NL040PL_40N_125CSS0P99_cworst_nldm` (corner SS, 0,99 V, 125 °C, cworst). Lệnh: `compile_ultra -gate_clock -retime -no_seq_output_inversion`, `set_critical_range 0.5`. Chu kỳ = 1000 / (CLK_FREQ × 1,2), tức `CLK_MARGIN` = 0,2 chỉ dùng khi tổng hợp.
- **Ràng buộc ASIC (SDC):** một clock `clk_cluster`; input/output delay bằng 40% chu kỳ trên các cổng AXI, AXI4-Lite, IRQ; reset cũng có input delay 40%; uncertainty setup 1% và hold 0,2%; `i_boot_addr` và `i_hart_debug_req` là false path.
- **FPGA:** chạy out-of-context (OOC); không có input/output delay trên cổng ngoài (check_timing báo 355 cổng vào và 291 cổng ra chưa có delay), nên timing giao tiếp ngoài chưa được kiểm.
- **Phạm vi danh sách path.** DC: `reg2reg` và `in2reg` mỗi nhóm 2.000 path, `violate` 200 path mỗi nhóm, `qor_timing_summary_max` 10.000 endpoint tệ nhất. Vivado: **chỉ 20 path tệ nhất** mỗi báo cáo. Các tỷ lệ theo block dưới đây là trên mẫu 10.000 endpoint tệ nhất (khoảng 10–17% tổng số vi phạm), không phải toàn bộ.
- **Dữ liệu và script:** `data/*.json` và `scripts/*.py` trong thư mục này tái tạo mọi bảng (đọc thẳng từ zip, sửa đường dẫn `BASE`).

## 2. ASIC (Design Compiler, M31 40 nm)

### 2.1 Tần số, slack, số lượng vi phạm

| Run | Profile | Chu kỳ tổng hợp (ns) | Tần số hiệu dụng | Critical path (ns) | **WNS (ns)** | TNS (ns) | **Endpoint vi phạm** | Tầng logic (path tệ nhất) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 600_tp1 | 1 | 1,389 | 720 MHz | 2,01 | **−0,63** | −18.639,69 | **58.213** | 34 |
| 600_tp2 | 2 | 1,389 | 720 MHz | 1,94 | **−0,63** | −17.022,37 | **59.301** | 30 |
| 800_tp1 | 1 | 1,042 | 960 MHz | 2,07 | **−1,05** | −41.782,93 | **101.178** | 62 |
| 800_tp2 | 2 | 1,042 | 960 MHz | 1,97 | **−1,01** | −40.554,28 | **101.919** | 37 |

Hold (trước CTS, clock lý tưởng): 406, 156, 501 và 421 endpoint, hold WNS từ −0,03 đến −0,06 ns. Mức này nhỏ và thường được sửa ở giai đoạn P&R, nên không phải ưu tiên.

Diện tích (đơn vị của library, chưa tính SRAM vì black box): 2,506 M, 2,503 M, 2,513 M, 2,549 M; số cell 0,93 đến 0,96 triệu, trong đó 0,28 triệu flip-flop. Profile 2 lớn hơn profile 1 khoảng 1,4% ở 800 MHz.

**Quan sát chính.** Critical path chỉ dao động 1,94 đến 2,07 ns trong cả bốn lần chạy, dù mục tiêu thay đổi từ 1,389 sang 1,042 ns. Công cụ đã chạm giới hạn cấu trúc: WNS gần bằng chu kỳ trừ khoảng 2,0 ns. Hai profile gần như không khác nhau về WNS (−0,63 so với −0,63; −1,05 so với −1,01), vì các path tệ nhất nằm bên trong CVA6 và CCU, nơi hai profile không thay đổi gì.

### 2.2 Vi phạm theo nhóm path

| Run | reg2reg | in2reg (cổng vào → thanh ghi) | reg2out | in2out | Ghi chú |
|---|---|---|---|---|---|
| 600_tp1 | ≥ 2.000 (đều vi phạm, danh sách bị cắt) | ≥ 2.000 (đều vi phạm), worst −0,62 | 235 / 290, worst −0,47 | 2 / 4 | |
| 600_tp2 | ≥ 2.000, worst −0,63 | **85**, worst −0,52 | **0** | 0 | profile 2 gần như xóa vi phạm ở biên |
| 800_tp1 | ≥ 2.000, worst −1,05 | ≥ 2.000, worst −1,05 | 263 / 290, worst −0,76 | 2 / 4 | |
| 800_tp2 | ≥ 2.000, worst −1,01 | **129**, worst −0,80 | **20**, worst −0,05 | 0 | |

- Với profile 2, danh sách `in2reg` có đủ 2.000 dòng nhưng chỉ 85 hay 129 dòng âm, nên đó là **tổng số** vi phạm nhóm này. Do đó với profile 2, hơn 99,8% vi phạm là reg2reg (cộng clock gating).
- Các nhóm `mem2reg`, `reg2mem`, `reg2icg`, `mem2icg` có **0 path**: SRAM là black box (53 tham chiếu chưa resolve) nên **mọi đường truy cập SRAM chưa được phân tích**. Kết quả thật sẽ xấu hơn.

### 2.3 Path vi phạm nằm ở đâu

**Phân bố theo khối trên 10.000 endpoint tệ nhất** (worst slack trong ngoặc, ns):

| Khối | 600_tp1 | 600_tp2 | 800_tp1 | 800_tp2 |
|---|---:|---:|---:|---:|
| CVA6 MMU/TLB (`itlb`/`dtlb`: PPN, tag) | 24,4% (−0,60) | **33,4%** (−0,62) | **29,7%** (−1,02) | **30,6%** (−1,00) |
| CCU sharer directory | **26,8%** (−0,62) | 15,4% (−0,63) | 28,7% (−1,05) | 20,5% (−1,01) |
| CVA6 scoreboard (`mem_q.sbe.result`) | 10,3% | 11,4% | 9,5% | 10,2% |
| CVA6 LSU / store buffer | 7,8% | 8,1% | (nhỏ hơn) | 8,5% |
| CVA6 FPU (gộp fma, divsqrt, cast, khác) | 8,2% | 11,4% | 8,4% | 9,5% |
| CVA6 multiplier | 4,0% | 4,1% | 3,9% | 4,0% |
| CVA6 issue read-operands | 3,8% | 3,8% | 3,8% | 3,8% |
| LLC | 2,8% | 3,0% | 2,7% | 3,2% |
| ICG (clock-gating latch) của directory | 2,7% | (nhỏ) | 4,3% | (nhỏ) |

Hai tile phân bố gần đối xứng (tile 0 và tile 1), phần còn lại thuộc cluster-level. Tổng số ICG trong mẫu 10.000: **365** (600_tp1), **124** (600_tp2), **506** (800_tp1), **121** (800_tp2).

**Cặp startpoint → endpoint trong 2.000 path reg2reg tệ nhất:**

| Cặp | 600_tp1 | 600_tp2 | 800_tp1 | 800_tp2 |
|---|---:|---:|---:|---:|
| CCU coherence fabric → CCU sharer directory | 591 | 547 | 436 | **788** |
| FPU → FPU (tổng; chủ yếu FMA `inp_pipe_op_q` → `mid_pipe_sum_q`) | 491 | 608 | **514** | 481 |
| issue read-operands → issue read-operands | 159 | 162 | 297 | 176 |
| issue read-operands → multiplier (`mult_result_q`) | 158 | 142 | 190 | 128 |
| issue read-operands → scoreboard | 107 | 131 | 65 | – |
| CSR regfile → frontend/decode (`npc_q`) | – | – | 97 | 90 |
| issue read-operands → `vaddr_to_be_flushed` | 79 | – | 89 | 105 |

(Ô "–" nghĩa là không nằm trong 6–8 cặp đầu của lần chạy đó.)

**Path tệ nhất của từng nhóm (800 MHz):**
- `800_tp1`, reg2reg: FPU FMA, `...i_fma_inp_pipe_op_q_reg` → `...i_fma_mid_pipe_sum_q_reg_1__65_`, **62 tầng logic**, arrival 2,0669 ns, required 1,0127 ns, **slack −1,0541**.
- `800_tp1`, in2reg: `i_axi_mem_rvalid` → bộ đếm bloom filter/miss của LLC, 34 đến 37 tầng, −1,04 đến −1,05; và `i_rst_n_cluster` → `lsu_bypass.mem_q`, `commit_stage.cmo_fault_vaddr_q`, −0,76 đến −0,77.
- `800_tp2`, in2reg: duy nhất `i_axil_bready` → `u_vlsit_cpucl_csr` FIFO (`axi_rd_rsp_fifo`), 27 tầng, −0,80 (−0,52 ở 600). Các path từ `i_rst_n_cluster` trong danh sách đều có slack ≥ −0,005.

### 2.4 Nguyên nhân gốc (ASIC)

| # | Nguyên nhân | Bằng chứng | Mức độ |
|---|---|---|---|
| A-1 | **FPU FMA không chia pipeline đủ**: FP64 có 3 tầng thanh ghi (`LAT_COMP_FP64 = 3`, FP32 là 2, cast là 2, kiểu `DISTRIBUTED`). Tầng `inp_pipe → mid_pipe` chứa cả nhân, so sánh số mũ và cộng, 30 đến 62 tầng logic | 490 path FMA → FMA trong 2.000 (514 nếu tính cả FPU → FPU), tp1 800 MHz; worst −1,054; **slice FP32 và FP64 đều tệ ngang nhau** (600_tp1: −0,624 và −0,625; 800_tp1: −1,052 và −1,054; mỗi slice 24 đến 62 tầng logic, tính trên 2.000 path reg2reg); 8 đến 11% endpoint tệ nhất thuộc FPU (FMA, divsqrt C910, cast); `-retime` đã bật mà vẫn không cân bằng được | Chính |
| A-2 | **CCU: lookup của sharer directory quá sâu.** Từ FSM ngữ cảnh/`reg_gnt_slot` của fabric, qua chọn slot, địa chỉ, so sánh 8 way × 4 bank, chọn nạn nhân PLRU, đến `reg_dir_plru`/`reg_lookup_victim_pa_line` (profile 1) hoặc `read_entry_reg_tag` (profile 2); 39 đến 43 tầng | 436 đến 788 path trong 2.000; 21 đến 29% endpoint tệ nhất | Chính |
| A-3 | **MMU/TLB**: 24 đến 33% endpoint tệ nhất nằm ở `itlb`/`dtlb` (PPN, tag). Trong 3 path TLB nằm trong danh sách của `800_tp2`, startpoint là `csr_regfile/pmpaddr_q`, 43 đến 48 tầng. RTL `pmp_entry.sv` tính lại `trail_ones` (bộ đếm bit 1) rồi `mask = '1 << size` từ `pmpaddr` ngay trong mỗi lần kiểm tra, nối tiếp với phép so sánh địa chỉ | Startpoint của phần lớn endpoint TLB ở profile 1 **không có trong danh sách path**, nên việc quy cho PMP là **suy luận** | Chính (suy luận) |
| A-4 | **Reset ở profile 1**: cổng `i_rst_n_cluster` có input delay 40% chu kỳ và phải đi qua cây buffer tới ~283 nghìn flip-flop (28 đến 34 tầng). Profile 2 thêm tầng thanh ghi cho reset-release | in2reg: ≥ 2.000 vi phạm ở tp1, chỉ 85 và 129 ở tp2 | Đã có lời giải (profile 2) |
| A-5 | **Biên AXI ở profile 1**: `i_axi_mem_rvalid` → LLC (34 đến 37 tầng) | Profile 2 xóa, nhờ cut AXI ngoài | Đã có lời giải (profile 2) |
| A-6 | **AXI4-Lite chưa có cut** ở cả hai profile: `i_axil_bready` → CSR FIFO | −0,80 (800) và −0,52 (600) ở profile 2 | Còn lại sau profile 2 |
| A-7 | **Auto clock gating** (`compile_ultra -gate_clock`): 6.218 clock gate kiểu latch, `minimum_bitwidth 4`. Enable của ICG lấy từ logic sâu (path vào ICG: 144/200 xuất phát từ CCU fabric ở profile 1) | 121 đến 506 ICG nằm trong 10.000 endpoint tệ nhất | Phụ |
| A-8 | **CVA6 nội bộ khác**: `issue_read_operands` (36 đến 39 tầng), multiplier 64×64 một chu kỳ (24 tầng nhưng ~2,0 ns), `satp.asid` → `frontend/npc_q` (42 tầng), scoreboard | 9 đến 11% endpoint (scoreboard), 4% (multiplier), 3,8% (issue) | Phụ, xuất hiện sau khi sửa A-1 đến A-3 |
| A-9 | **Không có wire delay**: model wire load `MW0K`, mọi delay của net bằng 0,0000 trong báo cáo. Sau P&R path sẽ chậm hơn, mức độ không xác định từ dữ liệu này | Quan sát trực tiếp trong path report | Hạn chế của kết quả |

### 2.5 Đề xuất khắc phục (ASIC), thứ tự ưu tiên, ít thay đổi design

Quy ước: **Mức đổi** = thay đổi nhỏ nhất cần làm; **Rủi ro** = ảnh hưởng chức năng/hiệu năng. Tác động là **ước lượng**, phải chạy lại để xác nhận.

| Ưu tiên | Việc | Xử lý nguyên nhân | Mức đổi | Rủi ro / chi phí |
|---|---|---|---|---|
| 1 | **Chọn profile 2 cho ASIC** | A-4, A-5 | Không đổi RTL (tham số `PARA_TIMING_PROFILE=2`) | Diện tích +1,4%; đã có verification plan riêng (TEST-057 đến 061) |
| 2 | **Thêm tầng pipeline cho FPU**: tăng **cả** `LAT_COMP_FP64` và `LAT_COMP_FP32` (FMA, nguồn chính trên ASIC; slice FP32 xấu ngang FP64 nên không thể chỉ sửa FP64) và `LAT_CONV` (cast) khi tạo `PipeRegs` trong `fpu_wrap.sv`, ví dụ FP64 từ 3 lên 4 hoặc 5 | A-1; cũng là path tệ nhất của FPGA | Một bản sao `fpu_wrap.sv` (đã là file modified), đổi hằng số; FPnew dùng handshake `valid/ready` nên chấp nhận độ trễ khác | Chỉ thêm 1 đến 2 chu kỳ cho lệnh FP; thêm flip-flop; cần chạy lại test FPU (TC-03, atomic/FP). Kỳ vọng: giảm FMA từ ~2,0 ns xuống khoảng 1,3 đến 1,5 ns (ước lượng) |
| 3 | **Tách tầng cho lookup directory**: thanh ghi hóa yêu cầu lookup (địa chỉ, tag) giữa bộ chọn slot của fabric và `m_vlsit_riscv_sharer_directory`; cập nhật PLRU lệch một chu kỳ | A-2 | Thay đổi cục bộ ở giao tiếp fabric–directory (`m_vlsit_riscv_coh_fabric.sv`, `m_vlsit_riscv_sharer_directory.sv`) | Giao dịch coherence vốn kéo dài hàng chục chu kỳ nên ảnh hưởng hiệu năng thấp; cần sửa assertion SVA-104/105 và chạy lại TC-07, TEST-063/064 |
| 4 | **Lưu sẵn mask/giới hạn của PMP khi ghi CSR** thay vì tính lại từ `pmpaddr` mỗi lần: đăng ký `mask` (hoặc `base`/`end`) vào thanh ghi phụ | A-3 (suy luận) | Sửa `pmp_entry.sv` và `csr_regfile.sv` (đều là bản modified/third-party CVA6); thêm 8 thanh ghi mask | Không đổi chức năng nếu mask luôn đồng bộ với `pmpaddr`; cần thử ca ghi CSR liên tiếp. **Chưa xác nhận** rằng đây là nguồn chính của path TLB ở profile 1 |
| 5 | **Cut cho AXI4-Lite** (register slice trên kênh response) ở profile 2 | A-6 | Một khối `spill_register` sẵn có ở biên TOP | AXI4-Lite không nhạy hiệu năng; thêm một chu kỳ cho truy cập CSR |
| 6 | **Loại directory và bộ đếm hiệu năng khỏi auto clock gating** (`set_clock_gating_...`/tăng `minimum_bitwidth`), hoặc bỏ `-gate_clock` cho các khối này | A-7 | Chỉ sửa script DC, không đổi RTL | Tăng công suất động của directory (210 nghìn flip-flop trong bản FPGA tương ứng); đo lại power. **Hiệu chỉnh (mục 5.3, S9):** chỉ bỏ endpoint ICG; cone enable sâu vẫn còn và chuyển thành mux ở đầu D của flip-flop, nên chỉ có tác dụng thật khi cone được rút ngắn (mục 3 ở trên) |
| 7 | **Đặt lại mục tiêu tần số cho khớp thực tế** rồi nâng dần: `CLK_FREQ` ≈ 400 MHz (chu kỳ 2,08 ns kể cả margin) cho baseline; sau các mục 2 đến 4 chạy lại để xem còn lại bao nhiêu | Tất cả | Chỉ sửa biến môi trường | Không có |
| – | Sau khi làm mục 2 đến 4: multiplier, `issue_read_operands`, `satp` → `npc_q`, scoreboard sẽ lộ ra (A-8). Mục tiêu **800 MHz** (1,04 ns) đòi hỏi tái pipeline sâu CVA6, **không thuộc "ít thay đổi"** | | | |

**Mục tiêu khả thi theo thứ tự** (ước lượng từ chu kỳ và critical path, cần xác nhận bằng chạy lại): 400 MHz không cần đổi RTL (mục 1 và 7); 500 MHz cần mục 2 đến 4; 600 MHz cần thêm các sửa cho A-8; 800 MHz cần thiết kế lại pipeline CVA6.

### 2.6 Hạn chế của kết quả ASIC

- SRAM là black box: không có timing cho các đường truy cập cache/LLC; thêm khoảng nhiều path ở bước sau.
- Không có wire delay (model `MW0K`), chưa có CTS (clock lý tưởng), nên số thật sau P&R sẽ xấu hơn.
- Danh sách path bị cắt (2.000 mỗi nhóm; 10.000 endpoint): tỷ lệ theo khối là trên mẫu tệ nhất.
- `aes_valid_q` xuất hiện làm startpoint của nhiều path issue; tên thanh ghi có thể bị `-retime` đổi, nên **không kết luận** về chức năng AES từ tên này.
- Chỉ một corner (SS, 0,99 V, 125 °C, cworst) và chỉ setup tổng hợp; chưa có kết quả hold sau CTS hay MCMM.

## 3. FPGA (Vivado, VP1902)

### 3.1 Tần số, slack, số lượng vi phạm

| Cấu hình | Tần số | Giai đoạn | **WNS (ns)** | TNS (ns) | **Endpoint vi phạm** / tổng | WHS (ns) |
|---|---:|---|---:|---:|---:|---:|
| tile_cuts (profile 1) | 100 MHz | post-synth | +1,372 | 0 | 0 / 2.969.937 | +0,032 |
| | | **post-route** | **−0,697** | −9.611 | **76.030** / 2.965.411 | +0,013 |
| tile_cuts | 200 MHz | post-synth | −3,623 | −2.572.734 | 1.676.206 / 2.970.199 | +0,032 |
| | | **post-route** | **−6,722** | −10.193.890 | **2.830.736** / 2.972.346 | +0,013 |
| boundary (profile 2) | 100 MHz | post-synth | +1,372 | 0 | 0 / 3.019.288 | +0,032 |
| | | **post-route** | **−1,203** | −230.794 | **700.918** / 3.015.264 | +0,011 |
| boundary | 200 MHz | post-synth | −3,623 | −2.740.728 | 1.911.320 / 3.026.326 | +0,032 |
| | | **post-route** | **−6,659** | −11.000.730 | **2.879.985** / 3.027.180 | +0,011 |

Hold và pulse width đạt trong cả 8 báo cáo. `check_timing`: không có register không clock, không có endpoint nội bộ chưa ràng buộc. Nhận xét: kết quả khớp với bảng trong README của FPGA (các con số WNS, TNS, endpoint trùng nhau).

**Quan sát chính.**
- Sau synth, 100 MHz đạt (+1,372 ns) nhưng sau route lại thành −0,697 ns: routing cộng thêm **khoảng 2,1 ns**, và ở 200 MHz thêm khoảng 3,1 ns (−3,623 → −6,722).
- Ở 200 MHz, path dài khoảng **11 ns** (11,0 và 11,2 ns), nghĩa là chỉ khoảng 90 MHz. 200 MHz **không khả thi** với thiết kế hiện tại.
- **Profile 2 (boundary) tệ hơn profile 1 trên FPGA** ở 100 MHz: WNS −1,203 so với −0,697 và 700.918 so với 76.030 endpoint vi phạm. Với profile 2, số flip-flop tăng 26 nghìn (1.056.697 so với 1.030.504).

### 3.2 Path vi phạm nằm ở đâu (20 path tệ nhất mỗi lần)

| Run (post-route) | Path tệ nhất | Tầng LUT | Route | Các cặp chính trong 20 path |
|---|---|---:|---:|---|
| tile_cuts 100 MHz | **Bộ cast của FPU** (`i_fpnew_cast_multi`, opgroup 3, 10/20 path) hart 0 → `issue_read_operands.fu_data_q[0].operand_a[1]`; slack −0,697 | 31 | 74% | FPU cast → `vaddr_to_be_flushed` 6, FPU cast → issue operands 4, HPDcache → HPDcache 4, issue → HPDcache 2 |
| tile_cuts 200 MHz | `csr_regfile.pmpaddr_q[3][1]` → `scoreboard.mem_q[0].sbe.rd`; −6,722 | 26 | 80% | CSR → scoreboard 9, CSR → HPDcache 6, I-cache → I-cache 2 |
| boundary 100 MHz | **FMA của FPU** (`i_fma`, opgroup 0) hart 1 → `fu_data_q.operand_a[30]`; −1,203. Trong 20 path có thêm 3 path từ bộ cast | 23 | 78% | issue read-operands → HPDcache 10, FPU cast → issue 3, CSR → HPDcache 3 |
| boundary 200 MHz | `pmpaddr` → scoreboard; −6,659 | 24 | 79% | CSR → scoreboard 17 |

Số tầng LUT median của 20 path: 27,5 (tile_cuts 100), 24 (tile_cuts 200), 19 (boundary 100), 23 (boundary 200). Sau synth, cả 4 lần có **cùng một** path tệ nhất: FPU cast → `vaddr_to_be_flushed`, 36 tầng LUT, độ trễ 8,28 ns, route 62%, nên hai profile không thay đổi path này.

Path tệ nhất thứ ba của tile_cuts 100 MHz là HPDcache: `gen_dir_sram[2].dir_sram...rdata_reg` → `gen_data_sram_row[2]...data_sram`, chỉ 13 tầng nhưng route **88%**, slack −0,584. Đây là đường qua **mảng flip-flop** chứ không phải BRAM (xem nguyên nhân F-1).

### 3.3 Tài nguyên và nguyên nhân gốc (FPGA)

| Tài nguyên (post-route, tile_cuts 100 MHz) | Số lượng | % thiết bị |
|---|---:|---:|
| CLB LUT | 696.662 (LUT logic 594.454; **LUT làm RAM phân tán 102.208**) | 8,23% |
| CLB Register | **1.030.504** | 6,09% |
| **Block RAM** | **0** | 0% |
| **URAM** | **0** | 0% |
| DSP | 40 | 0,58% |

| Khối | FF | % FF | LUT |
|---|---:|---:|---:|
| `cpu_tile_array` (2 tile) | 1.017.548 | 98,7% | 538.757 |
| &nbsp;&nbsp;mỗi tile CVA6 | 401.778 đến 402.010 | 39,0% | 217.000 |
| &nbsp;&nbsp;&nbsp;&nbsp;`cva6_hpdcache_subsystem` (cache L1) | **378.442** | **36,7% mỗi tile** | 168.000 |
| &nbsp;&nbsp;&nbsp;&nbsp;`ex_stage` | 9.180 | 0,9% | 22.800 |
| `coh_tile_array` → `sharer_directory` | **210.826** | **20,5%** | 77.606 |

| # | Nguyên nhân | Bằng chứng | Mức độ |
|---|---|---|---|
| F-1 | **Bộ nhớ L1 và directory được hiện thực bằng flip-flop, không phải BRAM/URAM.** Cache của mỗi tile chiếm 378 nghìn FF (cỡ vài trăm Kbit, phù hợp với việc L1 I-cache và D-cache nằm trong flip-flop; chưa tách riêng từng mảng), directory chiếm 211 nghìn FF; tổng cộng ≥ 90% FF nằm trong hai cấu trúc này (cận trên, vì có cả flip-flop điều khiển) | BRAM = 0, URAM = 0, 1,03 triệu FF; clock net fanout **1.132.718**; routing 74 đến 85% độ trễ; path HPDcache chỉ 13 tầng nhưng route 88% | **Chính** |
| F-2 | **FPU → issue operand/forwarding**, nguồn chủ yếu là **bộ cast** (`i_fpnew_cast_multi`, `LAT_CONV = 2`), một phần là FMA: 31 đến 36 tầng LUT | Worst path của tile_cuts 100 MHz (10/20 path từ cast); worst path sau synth của cả 4 lần (cast → `vaddr_to_be_flushed`) | Chính |
| F-3 | **CSR/PMP → scoreboard và HPDcache** ở 200 MHz: 21 đến 26 tầng, 15 đến 17 trong 20 path | tile_cuts và boundary, 200 MHz | Chính ở 200 MHz |
| F-4 | **Clock phân phối rất rộng**: một clock toàn cục tới 1,13 triệu load trên nhiều SLR; clock net delay 3,7 đến 3,9 ns; skew từ −0,02 đến −0,72 ns trên các path tệ nhất; clock uncertainty 0,12 ns (jitter 0,237 ns) | Chi tiết path (`BUFGCE`, `CLOCK_ROOT S0X3Y3`, `fo=1132718`) | Phụ, giảm khi F-1 được xử lý |
| F-5 | **Profile 2 thêm flip-flop mà không có lợi trên FPGA**: +26 nghìn FF; worst chuyển sang issue → HPDcache | Mục 3.1 và 3.2. Cơ chế chưa được chứng minh (**suy luận**) | Phụ |

### 3.4 Đề xuất khắc phục (FPGA)

| Ưu tiên | Việc | Xử lý | Mức đổi | Rủi ro / chi phí |
|---|---|---|---|---|
| 1 | **Ánh xạ các SRAM vào BRAM/URAM**: sửa wrapper bộ nhớ (`tc_sram`/wrapper SRAM của HPDcache, các mảng directory) để Vivado suy ra RAM, ví dụ `(* ram_style = "block" *)` hoặc `"ultra"`, kiểu đọc đồng bộ có enable, không reset bất đồng bộ trong process của RAM; kiểm tra bằng `report_utilization` (BRAM/URAM > 0) | F-1 | Chỉ ở wrapper bộ nhớ, **không đổi chức năng** | Cần đọc log synth (không có trong zip) để biết vì sao chưa suy ra BRAM: dữ liệu hiện tại chỉ cho biết kết quả (BRAM = 0), chưa biết nguyên nhân. Kỳ vọng: giảm FF tới ~90% và fanout clock, kéo routing xuống (ước lượng) |
| 2 | **Thêm tầng pipeline cho FPU**, ưu tiên **`LAT_CONV`** (cast, hiện 2) vì đó là nguồn chính trên FPGA, sau đó `LAT_COMP_FP64`/`FP32` (cùng thay đổi với ASIC mục 2) | F-2 | Một hằng số trong `fpu_wrap.sv` | Như ASIC |
| 3 | **Dùng profile 1 cho FPGA**, giữ profile 2 cho ASIC | F-5 | Chỉ chọn tham số | Cần ghi rõ trong spec là hai mục tiêu dùng profile khác nhau |
| 4 | **PMP lưu sẵn mask** (cùng thay đổi với ASIC mục 4) | F-3 | như ASIC | như ASIC |
| 5 | **Ràng buộc vật lý**: confine cluster vào một SLR (pblock), thêm input/output delay thật khi vào tích hợp; chạy lại với `-directive` tối ưu timing | F-4 | Chỉ XDC/flow | Cần chạy lại |

**Mục tiêu khả thi.** 100 MHz gần đạt (−0,697 ns); mục 1 và 2 có khả năng đưa nó vào đạt; 200 MHz đòi hỏi path ≤ 5 ns, hiện là 11 ns nên **không thực tế** cho cluster này.

### 3.5 Hạn chế của kết quả FPGA

- Chỉ 20 path tệ nhất mỗi báo cáo; phân bố theo khối của 76.030 đến 2,9 triệu endpoint vi phạm cần một truy vấn timing riêng.
- Chạy OOC, không có delay cổng ngoài; chưa có kết quả tích hợp.
- Không có log synthesis/implementation trong zip, nên không biết lý do BRAM không được suy ra.
- Chưa có lần chạy profile 0, nên không tách được hiệu quả riêng của từng profile (cũng như README của FPGA đã ghi).

## 4. So sánh FPGA và ASIC

| Khía cạnh | FPGA | ASIC |
|---|---|---|
| Bộ nhớ L1/directory | Hiện thực bằng FF (1,03 triệu FF) | SRAM là **black box**, không có timing; toàn thiết kế có 283 nghìn FF (các thanh ghi PLRU và lookup của directory là FF; chưa rõ phần mảng directory còn lại) |
| Path tệ nhất | FPU cast/FMA → issue; mảng FF của HPDcache; CSR/PMP | FPU FMA; CCU fabric → directory; MMU/TLB |
| Giới hạn chính | Routing (74 đến 85%) | Độ sâu logic (không có wire delay trong DC) |
| Profile hiệu quả hơn | 1 (tile cuts) | 2 (boundary), nhờ reset-release và cut biên |
| Sửa chung | **Thêm pipeline FPU**; **PMP lưu sẵn mask** | |

Hai kết quả bổ sung cho nhau: FPGA bị chặn bởi cách hiện thực bộ nhớ và routing, ASIC bị chặn bởi độ sâu logic của core và CCU. FPU và PMP là hai nguyên nhân xuất hiện ở cả hai nền tảng, nên sửa chúng có lợi cho cả hai.

## 5. Tổng hợp đề xuất fix: giải thích, rủi ro hiệu năng và mức giải quyết vi phạm

Mục này gom **mọi** đề xuất của báo cáo (mục 2.5, 3.4, 6) và các tùy chọn bổ sung về pipeline không tốn chu kỳ. Mục 2.5 và 3.4 giữ nguyên làm ghi chú gốc; **mục 5 là danh mục chính**.

### 5.1 Cách đọc cột "% giải quyết" (đọc trước khi dùng số)

1. **ASIC.** % = số endpoint nằm trong khối mà fix nhắm tới, chia cho 10.000 endpoint tệ nhất của run đó. Đây là **cận trên** của mức fix có thể gỡ (fix đặt đúng chỗ nhưng chưa chắc đủ để path đạt chu kỳ), không phải bảo đảm. 10.000 endpoint chỉ là 10 đến 17% tổng số vi phạm (58.213 đến 101.919); tỷ lệ của phần đuôi chưa biết.
2. Các khối rời nhau nên các % **cộng được** (trừ PMP: dùng cận trên là toàn bộ MMU/TLB, xem 5.3).
3. **% endpoint không phải % cải thiện WNS.** Mọi khối còn lại đều chỉ cách WNS 3 đến 25 ps (mục 5.4), nên gỡ một khối không làm WNS tốt hơn nếu khối khác vẫn nằm sát WNS.
4. **FPGA.** Vivado chỉ cho 20 path tệ nhất, nên % là trên 20 path (5.5), rất thô.
5. Mọi con số "sau fix" là **ước lượng** từ phân bố khối; chưa có lần tổng hợp nào sau fix.

### 5.2 Danh mục fix cho ASIC

Cột % là % của 10.000 endpoint tệ nhất, theo thứ tự 600_tp1 / 600_tp2 / 800_tp1 / 800_tp2.

| ID | Fix | % giải quyết (cận trên) | Hiệu năng | Rủi ro | Mức đổi |
|---|---|---|---|---|---|
| S1 | **Profile 2** (reset-release pipeline, cut AXI ngoài, đọc directory đồng bộ) | Nhóm biên: in2reg từ ≥ 2.000 xuống 85 (600) và 129 (800); reg2out từ 235 xuống 0 (600) và 263 xuống 20 (800). Tức **≥ 3,7%** (600) và **≥ 2,1%** (800) tổng số endpoint (cận dưới vì danh sách cắt ở 2.000). **Tổng số endpoint không giảm** (58.213 → 59.301; 101.178 → 101.919). Không gỡ endpoint nào trong mẫu 10.000 | Thêm vài chu kỳ trên AXI ngoài; delta chưa đo (TEST-046) | Thấp (đã có TEST-057 đến 061) | Tham số |
| S2 | **FPU: thêm stage, đặc biệt thanh ghi ra** (`LAT_COMP_FP32` 2→3, `LAT_CONV` 2→3, `LAT_COMP_FP64` 3→4) | **6,2 / 8,9 / 6,1 / 6,8%** (FMA, cast, các thanh ghi FPU bị retime; không gồm divider) | +1 chu kỳ độ trễ lệnh FP; số nguyên không đổi | Thấp | Hằng số trong `fpu_wrap.sv` |
| S3 | **CCU: thanh ghi hóa yêu cầu lookup giữa fabric và sharer directory** | **27,4 / 15,9 / 29,0 / 21,0%** (directory, fabric, tile adapter); thêm 2,7% (600_tp1) và 4,3% (800_tp1) ICG của directory vì enable lấy từ cùng cone | +1 đến 2 chu kỳ trên transaction coherence 12 chu kỳ; L1 hit không đổi | Trung bình (sửa SVA-104/105, TC-07) | Cục bộ fabric ↔ directory |
| S4 | **PMP lưu sẵn mask** khi ghi CSR | **≤ 24,4 / 33,4 / 29,7 / 30,6%** (toàn bộ MMU/TLB; thực tế **0%** nếu path TLB không xuất phát từ `pmpaddr`) | Không đổi | Thấp | `pmp_entry.sv`, `csr_regfile.sv` |
| S5 | **Cut AXI4-Lite → CSR** (spill register trên kênh response) | 0% trong mẫu; gỡ **85 / 129 endpoint** nhóm in2reg còn lại ở profile 2 (≈ 0,14% và 0,13% tổng số), worst −0,52 và −0,80 | +1 chu kỳ truy cập CSR | Rất thấp | Một khối có sẵn ở biên TOP |
| S6 | **Multiplier: thêm thanh ghi ra** | **4,0 / 4,1 / 3,9 / 4,0%** | +1 chu kỳ lệnh MUL (đã có `mult_valid_o`) | Thấp | `multiplier.sv`, `mult.sv` |
| S7 | **Cờ ASID-match tính sẵn cho từng entry TLB** và **bản sao các CSR hiếm ghi** (`mtvec`, `stvec`, trường `mstatus`, chế độ `satp`) | **≤ 2,8 / 2,8 / 2,7 / 2,8%** (khối frontend/decode, nơi có `satp.asid → npc_q` và `csr_regfile → npc_q`); phần còn lại nằm trong phạm vi MMU/TLB đã tính ở S4, **không cộng thêm** | Không đổi nếu mỗi CSR gây flush khi ghi | Thấp đến trung bình | TLB, `csr_regfile.sv` |
| S8 | **Ghi PLRU của directory trễ một chu kỳ** (chỉ profile 0/1) | Nằm trong phạm vi S3 (không cộng thêm): 438 trên 2.000 (**21,9%**) path reg2reg tệ nhất ở 600_tp1 và 233 (**11,7%**) ở 800_tp1 kết thúc tại `reg_dir_plru`; **0** ở profile 2 | Không đổi | Thấp | `m_vlsit_riscv_sharer_directory.sv` |
| S9 | **Loại directory và bộ đếm hiệu năng khỏi auto clock gating** | Endpoint ICG: 3,6 / 1,2 / 5,1 / 1,2%, nhưng xem hiệu chỉnh ở 5.3 | Không đổi (tăng công suất động) | Thấp | Script DC |
| S10 | **Đặt lại mục tiêu tần số** (baseline ~400 MHz) | Không có endpoint nào; chỉ làm cho mục tiêu khớp thực tế | Không | Không | Biến môi trường |
| S11 | Thanh ghi hóa sự kiện của `perf_counters` CVA6 và PMU | ≤ 0,2% (PMU 16 endpoint, ICG perf_counters 12 endpoint trong mẫu) | Không đổi | Rất thấp | Dọn dẹp, không ưu tiên |

**Không được fix** (không có đề xuất nào cho khối này):

| Khối | % mẫu (600_tp1 / 600_tp2 / 800_tp1 / 800_tp2) | Lý do |
|---|---|---|
| Scoreboard (`mem_q.sbe.result`) | 10,3 / 11,4 / 9,5 / 10,2% | Nằm trong vòng ALU → ghi kết quả → forwarding; thêm stage làm tăng CPI |
| LSU / store buffer | 7,8 / 8,1 / 1,9 / 8,5% | Chưa đọc RTL; có thể là chuỗi ready/valid (cắt được bằng spill register đủ băng thông) |
| `issue_read_operands` | 3,8 / 3,8 / 3,8 / 3,8% | Mạng forwarding, nằm trong vòng lặp |
| LLC | 2,8 / 3,0 / 2,7 / 3,2% | Chưa rõ path trong profile 2 |
| Divider C910 `ct_vfdsu` | 1,9 / 2,4 / 2,2 / 2,7% | Lặp nhiều chu kỳ; thêm stage tốn 1 chu kỳ mỗi phép chia; chưa đề xuất |
| HPDcache / cache subsystem | 1,8 / 2,1 / 0,7 / 1,9% | Chưa phân tích riêng |
| `vaddr_to_be_flushed` | 1,3% mỗi run | Cùng mạng forwarding nuôi `fu_data_q.operand_a`, `operand_b`, `imm`; chỉ đỡ sau S2 |
| I-cache và khối khác | mỗi khối dưới 1% | Nhỏ |

### 5.3 Giải thích chi tiết từng fix

**S1. Profile 2.** Nguyên nhân là cổng `i_rst_n_cluster` có input delay 40% chu kỳ và phải đi qua cây buffer tới ~283 nghìn flip-flop (28 đến 34 tầng), và `i_axi_mem_rvalid` đi thẳng vào bộ đếm LLC (34 đến 37 tầng). Profile 2 thêm thanh ghi nhả reset, cut AXI ở biên ngoài và đọc directory đồng bộ. Kết quả đo được: nhóm in2reg và reg2out gần như biến mất. **Giới hạn thật:** profile 2 không làm giảm tổng số endpoint (còn tăng 1,9% ở 600 MHz và 0,7% ở 800 MHz) và WNS gần như không đổi (−0,63 so với −0,63; −1,05 so với −1,01), vì path tệ nhất nằm trong CVA6 và CCU. Nên chọn profile 2 cho ASIC, nhưng không kỳ vọng nó đóng timing.

**S2. FPU.** FPnew chia `NumPipeRegs` theo công thức `NUM_INP = (N+1)/3`, `NUM_MID = (N+2)/3`, `NUM_OUT = N/3` (`DISTRIBUTED`). Hiện FP32 (N = 2) và cast (N = 2) có 1/1/0: **không có thanh ghi ra**, nên kết quả đi thẳng vào mạng forwarding và `fu_data_q`. Đó là đường tệ nhất của FPGA (cast → `vaddr_to_be_flushed`, 36 tầng LUT) và là nguồn lớn của ASIC. Đặt N = 3 cho FP32 và cast cho 1/1/1; N = 4 cho FP64 cho 1/2/1. Trên ASIC, slice FMA FP32 và FP64 tệ **ngang nhau** (−0,624 và −0,625 ns ở 600_tp1; −1,052 và −1,054 ở 800_tp1), nên phải sửa **cả hai**. FPU dùng handshake valid/ready (`fpu_out_ready` nối cố định bằng 1, `fpu_in_ready` có áp ngược), và chỉ `fpu_wrap.sv` dùng các hằng `LAT_*`, nên độ trễ lớn hơn an toàn về chức năng. Hiệu năng: +1 chu kỳ độ trễ cho lệnh FP, throughput giữ nguyên theo thiết kế pipeline; không ảnh hưởng chương trình số nguyên. Nên đặt thành tham số trong bản `fpu_wrap.sv` đã modified, không sửa `ariane_pkg.sv` của third_party. Kiểm chứng: test FP (độ trễ thay đổi), TC-03.

**S3. CCU.** Path: FSM ngữ cảnh/`reg_gnt_slot` của fabric → chọn slot → địa chỉ → so sánh tag 8 way × 4 bank → chọn nạn nhân → `reg_lookup_victim_pa_line` (profile 1) hoặc `read_entry_reg_tag` (profile 2), 30 đến 43 tầng. Đặt một thanh ghi sau bộ chọn slot, trước khi đọc directory. Chi phí: spec đo một transaction coherence tới một hart là **12 chu kỳ** (ideal cache), nên +1 đến 2 chu kỳ là khoảng +8 đến 17% trên phần transaction đó, và chỉ khi miss L1 có liên quan ownership; L1 hit không đi qua directory (spec). Rủi ro trung bình vì đây là phần đã có sửa deadlock (DEC-046/047): cần sửa SVA-104/105 và chạy lại TC-07, TEST-063/064. ICG của directory (2,7% và 4,3% ở profile 1) có enable lấy từ chính cone này nên được xử lý cùng lúc.

**S4. PMP.** `pmp_entry.sv` tính lại `trail_ones` rồi `mask = '1 << size` từ `pmpaddr` trong mỗi lần kiểm tra, nối tiếp với phép so sánh địa chỉ. Lưu mask khi ghi CSR thì kiểm tra chỉ còn so sánh. Không đổi chức năng nếu mask luôn đồng bộ với `pmpaddr`. **Điểm chưa chắc:** trong ASIC chỉ 3 path TLB trong danh sách có startpoint `pmpaddr`, nên 24 đến 33% là cận trên. Trên FPGA bằng chứng mạnh hơn (CSR → scoreboard chiếm 9 đến 17 trên 20 path ở 200 MHz).

**S5. AXI4-Lite.** `i_axil_bready` → FIFO response của `u_vlsit_cpucl_csr`, 27 tầng, vì ở profile 2 chưa có cut. Một spill register trên kênh response. Chi phí +1 chu kỳ khi truy cập CSR (không nhạy hiệu năng).

**S6. Multiplier.** `mult_result_q` được nạp trong một chu kỳ từ `fu_data_q.operand_a/b`, 24 đến 27 tầng, 4% endpoint. Thêm thanh ghi ra; `mult.sv` đã có `mult_valid_o` nên chịu được độ trễ thay đổi. +1 chu kỳ cho lệnh MUL; ảnh hưởng phụ thuộc tỷ lệ MUL trong chương trình.

**S7. ASID-match và bản sao CSR.** Hai phép so sánh nằm trong đường tra cứu TLB: `lu_asid_i == tags_q[i].asid` (`tlb.sv` dòng 73), và các CSR như `satp`, `mtvec`, `stvec` đi vào `npc_q`. Tính sẵn một bit "ASID khớp" cho từng entry khi nạp entry hoặc sau khi ghi `satp`; tương tự, lưu một bản sao đã suy ra của các CSR hiếm ghi. Không tốn chu kỳ vì ghi `satp` luôn flush pipeline (`csr_regfile.sv` dòng 1483), nên bản sao trễ một chu kỳ không bao giờ bị thấy. **Điều kiện:** phải xác nhận từng CSR trong danh sách đều gây flush khi ghi (mới xác nhận `satp`); CSR nào không flush thì bỏ khỏi danh sách.

**S8. PLRU.** Ở profile 0/1, việc ghi `reg_dir_plru` phụ thuộc kết quả so sánh tag của lookup hit (`w_lookup_hit_way` → `fun_plru_update`). PLRU chỉ là gợi ý chọn nạn nhân, và set bị giữ (`reg_dir_resv_valid`) từ lookup đến update nên lookup thứ hai vào cùng set không thể thấy giá trị cũ. Đăng ký (set, way) rồi ghi ở chu kỳ sau. Cần một assertion xác nhận hai lần ghi vào cùng set không bao giờ trùng chu kỳ. Với profile 2 không cần.

**S9. Clock gating (hiệu chỉnh mục 2.5 mục 6).** Tắt ICG chỉ bỏ endpoint ICG; cone enable sâu không biến mất mà chuyển thành mux ở đầu D của từng flip-flop. Vì vậy % ICG (3,6 / 1,2 / 5,1 / 1,2%) **không phải mức giải quyết thật**. Phần ICG của directory sẽ được gỡ khi cone được rút ngắn bằng S3. Tắt gating còn là điểm cần đối chiếu với spec (mục 7.1 chỉ cho clock gating qua ICG do SoC duyệt) và làm tăng công suất động.

**S10 và S11** như bảng.

### 5.4 Tác dụng cộng dồn và phần còn lại (ASIC)

| Tập fix | 600_tp1 | 600_tp2 | 800_tp1 | 800_tp2 |
|---|---:|---:|---:|---:|
| Năm fix bạn chọn (S2, S3, S4, S5, S6): chỉ tính phần chắc (không có PMP) | 37,6% | 28,9% | 39,0% | 31,8% |
| Năm fix bạn chọn, kể cả PMP (cận trên) | 62,1% | 62,3% | 68,7% | 62,4% |
| Tất cả fix ở 5.2, không PMP | 44,1% | 33,0% | 46,9% | 35,8% |
| Tất cả fix ở 5.2, kể cả PMP (cận trên) | 68,5% | 66,4% | 76,5% | 66,5% |
| **Còn lại sau tất cả fix** (không PMP / có PMP) | 55,9 / 31,5% | 67,0 / 33,6% | 53,1 / 23,5% | 64,2 / 33,5% |

(Hàng "Tất cả fix" gồm S2, S3 (và ICG), S4, S5, S6, S7, S9; S1, S8, S10, S11 không có phần riêng trong mẫu.)

Phần còn lại gồm scoreboard, LSU, `issue_read_operands`, LLC, divider và HPDcache (bảng "Không được fix" ở 5.2). Mỗi khối trong số này đều có worst slack chỉ cách WNS 3 đến 25 ps, ví dụ 600_tp1: `issue_read_operands` −0,625, scoreboard −0,623, frontend −0,624, trong khi WNS là −0,625. **Do đó WNS dự kiến gần như không đổi sau tất cả fix ở 5.2.** Có hai cách giải thích dữ liệu: (a) các khối đó thật sự có độ sâu gần nhau; (b) DC đã đẩy mọi path về cùng "bức tường" khi khôi phục diện tích, và các khối đó thực ra nhanh hơn. Dữ liệu hiện chưa phân biệt được hai cách đọc. **Cách kiểm chứng rẻ nhất, không sửa RTL:** chạy DC với `set_multicycle_path 2 -setup` trên các thanh ghi của các khối đã sửa để mô phỏng việc thêm stage, rồi xem bức tường kế tiếp nằm ở đâu.

Ở 800 MHz (chu kỳ 1,042 ns), một stage cân bằng đưa path 2,0 ns xuống khoảng 1,0 đến 1,4 ns nên vẫn có thể vi phạm; các % ở cột 800 vì vậy càng là cận trên.

### 5.5 Danh mục fix cho FPGA

% là trên **20 path tệ nhất** của báo cáo post-route (chỉ để tham khảo).

| ID | Fix | tile_cuts 100 MHz | tile_cuts 200 MHz | boundary 100 MHz | boundary 200 MHz |
|---|---|---:|---:|---:|---:|
| FP1 | **Chọn profile 1** cho FPGA | Số endpoint vi phạm: 700.918 (profile 2) → **76.030** (profile 1), **−89%**; WNS −1,203 → −0,697 | 2.879.985 → 2.830.736, −1,7%; WNS −6,66 → −6,72 (không đổi ý nghĩa) | — | — |
| FP2 | **FPU: thanh ghi ra** (S2) | 10/20 (50%) | 0/20 | 4/20 (20%) | 1/20 (5%) |
| FP3 | **PMP lưu sẵn mask / bản sao CSR** (S4, S7) | 0/20 | 15/20 (75%) | 3/20 (15%) | 17/20 (85%) |
| FP4 | **Ánh xạ SRAM vào BRAM/URAM** (mảng HPDcache và I-cache) | 4/20 (20%) | 3/20 (15%) | 3/20 (15%) | 1/20 (5%) |
| FP5 | Thanh ghi hóa sự kiện `perf_counters` (S11) | 2/20 (10%) | 0 | 0 | 0 |
| — | **Không có fix** | issue → HPDcache 2, HPDcache → PMU 1 | scoreboard → HPDcache 2 | **issue → HPDcache 10/20 (50%)** | other → HPDcache 1 |

**Giải thích.**
- **FP1.** Profile 2 thêm 26 nghìn flip-flop mà không có lợi trên FPGA. Đây là fix có hiệu quả đo được lớn nhất của toàn báo cáo.
- **FP2 và FP3.** Cùng cơ chế như S2 và S4. Ở 200 MHz, CSR/PMP chiếm 75 đến 85% path tệ nhất.
- **FP4.** Fix có tác động lớn nhất trên tài nguyên: BRAM = 0 và URAM = 0 trong toàn bộ 8 báo cáo; cache L1 chiếm 378 nghìn FF mỗi tile; routing chiếm 74 đến 85% độ trễ. Dữ liệu không cho biết số endpoint vi phạm thuộc mảng SRAM, nên cột % chỉ là 20 path. Nguyên nhân Vivado không suy ra BRAM chưa rõ (không có log synth); macro `behav/hpdcache_sram_*.sv` viết bằng `always_ff` là một nghi vấn.
- **Còn lại sau FP1 đến FP5.** Ở boundary 100 MHz, 10/20 path là `issue_read_operands → HPDcache` (đường request vào cache) không có fix nào; WNS dự kiến không tốt hơn −1,135 ns. Ở tile_cuts 100 MHz, path thứ ba đã là HPDcache −0,584 ns, nên WNS dự kiến khoảng −0,58 ns sau khi bỏ cast. **Các fix này đưa FPGA gần 100 MHz nhưng chưa đạt**, và 200 MHz không khả thi (path ~11 ns).

### 5.6 Phương án đã xét và không khuyến nghị

| Phương án | Lý do |
|---|---|
| **Chia cluster thành các clock domain async** (mỗi CPU một clock) | Không rút ngắn path nào: mọi path tệ nhất nằm trong một khối (FMA, directory, TLB). Mỗi domain vẫn mang path 2,0 ns. Chi phí: một round trip coherence băng qua ranh giới ≥ 4 lần, ước tính thêm 8 đến 12 chu kỳ trên 12 chu kỳ hiện tại (gần gấp đôi) so với +1 đến 2 chu kỳ của S3. Spec mục 7.1 ghi không có domain async nội bộ; cần thiết kế lại giao thức coherence, thêm CDC/RDC và kiểm chứng lại từ đầu. FPGA không hưởng lợi (nguyên nhân là SRAM bằng flip-flop). Chỉ hợp lý ở biên AXI với SoC hoặc để DVFS, không phải để đóng timing |
| Sửa riêng `vaddr_to_be_flushed` | Cùng mạng forwarding nuôi `fu_data_q.operand_a`, `operand_b`, `imm` (71, 61, 65 path ở 800_tp1 so với 59 path vào `vaddr_to_be_flushed`); chỉ có tác dụng sau S2 |
| Thêm stage vào ALU → scoreboard, mạng forwarding của `issue_read_operands`, đường TLB → D$ | Nằm trong vòng lặp load-to-use hoặc forwarding; thêm stage tăng CPI trực tiếp. Chỉ làm nếu mục tiêu tần số bắt buộc, kèm đo CPI |
| Mục tiêu 800 MHz bằng thay đổi nhỏ | Cần ≥ 2 stage cho mỗi cấu trúc tệ nhất và chạm vào các vòng lặp ở trên |

### 5.7 Thứ tự làm, kiểm soát rủi ro

1. **Chốt tần số mục tiêu trước** (S10): 400 MHz không cần đổi RTL (S1 + S10); 500 MHz cần S2, S3, S4; 600 MHz cần thêm nhóm "Không được fix"; 800 MHz cần thiết kế lại pipeline CVA6.
2. **Lấy toàn bộ endpoint vi phạm từ `.ddc` có sẵn** (`report_timing -path end -max_paths ~150000`, không cần tổng hợp lại) và chạy **what-if multicycle** (5.4) để biết bức tường kế tiếp trước khi sửa RTL.
3. **Gói các tùy chọn vào một profile mới** (ví dụ `PARA_TIMING_PROFILE=3`); số stage FPU, stage lookup directory là tham số. Khi tắt tùy chọn, RTL giữ nguyên; chứng minh bằng LEC với RTL hiện tại. Không cho phép tổ hợp tùy ý.
4. **Thứ tự theo rủi ro tăng dần:** S1, S10 → S2, S6, S5 → S4, S7, S8 → S3. Các khối trong bảng "Không được fix" chỉ đụng vào sau cùng và có đo CPI.
5. **Đo CPI** bằng PMU counter của cluster, với một tải số nguyên và một tải FP, trước và sau; chốt ngưỡng chấp nhận cùng người thiết kế.
6. **Kiểm chứng:** chạy lại `verification/rv32_profile` (hai profile), `verification/rv32_dual` và 36 lần chạy suite 64-bit; thêm test FP với độ trễ thay đổi, test `sfence.vma`, test ghi CSR liên tiếp; cập nhật SVA-104/105 khi đổi S3. Mọi fix chạm vào RTL dùng chung của cluster 64-bit và 32-bit (FPU, `fpu_wrap.sv`, CCU, PMP).
7. Chạy lại cả bốn cấu hình ASIC và hai cấu hình FPGA cho **cả hai bản** (64-bit và 32-bit, mục 6.6), lập lại các bảng này.

## 6. Suy luận timing cho cluster 32-bit (chưa có số liệu tổng hợp)

**Trạng thái.** Mục này là **suy luận**: chưa có lần tổng hợp nào cho `filelist_rv32.f` (spec RV32 ghi rõ ở OPEN-X32-PPA: "chưa có số area, power, timing cho profile RV32"). Mỗi dòng nêu căn cứ trong RTL và mức tin cậy (Cao / Trung bình / Thấp). Tin cậy "Cao" nghĩa là đọc được trực tiếp từ RTL rằng phần đó không đổi; **không** có dòng nào là số đo.

### 6.1 Cái gì dùng chung, cái gì khác giữa hai bản

| Thành phần | Bản 32-bit so với 64-bit | Căn cứ |
|---|---|---|
| CCU (coherence fabric, sharer directory, probe scheduler), LLC, PMU, AXI4-Lite, CSR cluster | **Cùng RTL**, cùng cấu hình (DEC-105) | Spec RV32 DEC-104/105; filelist 32-bit gọi lại `filelist_llc_unique.f` và các khối cluster dùng chung |
| `fpu_wrap.sv` (bảng `PipeRegs`), `fpnew_fma.sv`, `fpnew_cast_multi.sv`, hằng `LAT_*` | **Cùng file**; chỉ khác tập định dạng bật (RVD = 0 nên chỉ FP32) | `cva6_rv32.Flist` dòng 72, 73, 140, 44 trỏ vào `rtl/common/...`; `ariane_pkg.sv` không phụ thuộc XLEN |
| Divider FP | **Cùng khối C910 `ct_vfdsu`**; toán hạng FP32 được nhồi (NaN-box) lên 64 bit | Spec RV32 DEC-106 |
| Macro SRAM của HPDcache | **Cùng macro hành vi** `behav/hpdcache_sram_*.sv` (viết bằng `always_ff`) | Cả `cva6_rv32.Flist` và `cva6_modified_cache.Flist` đều liệt kê cùng các file này |
| Kích thước cache, số entry TLB/scoreboard/PMP | **Giống nhau** | Hai gói cấu hình |
| Độ rộng dữ liệu core (XLEN 32 so với 64), PLEN (34 so với 56), tag cache, PPN, ASID | **Hẹp hơn** | Gói cấu hình; `LPARA_CORE_NLINE_W` = 30 so với 52 trong tile |
| Địa chỉ dòng vào CCU | 30 bit thật, nới (zero-extend) lên 52 bit tại tile; 22 bit cao luôn bằng 0 | `m_vlsit_riscv_cpu_tile.sv` (`o_coh_*_nline = 52'(w_core_*_nline)`) |

### 6.2 ASIC (Design Compiler, M31 40 nm): từng nguyên nhân A-1 đến A-8

| # | Nguyên nhân ở bản 64-bit | Dự đoán cho bản 32-bit | Căn cứ | Tin cậy |
|---|---|---|---|---|
| A-1 | FPU FMA: tầng `inp → mid` quá sâu (30 đến 62 tầng) | **Không đổi.** Bản 32-bit giữ **đúng slice FMA FP32** của bản 64-bit (cùng module, cùng độ chính xác 24 bit, `LAT_COMP_FP32 = 2` với `DISTRIBUTED` cho 1 thanh ghi vào, 1 thanh ghi giữa, **0 thanh ghi ra**; công thức `NUM_INP = (N+1)/3`, `NUM_MID = (N+2)/3`, `NUM_OUT = N/3`). Trong số liệu 64-bit, trong 2.000 path reg2reg tệ nhất, slice FP32 xấu **ngang** slice FP64: worst −0,624 (FP32) và −0,625 (FP64) ở 600_tp1, −1,052 và −1,054 ở 800_tp1, −1,009 và −1,010 ở 800_tp2, 24 đến 62 tầng logic; số path FP32 trong 2.000 là 164 đến 171 ở cả bốn lần chạy. Bỏ FP64 vì vậy **không** làm FMA đỡ hơn | Số đo mới (mục 2.4, A-1); `fpu_wrap.sv`, `rtl/common/modified/cvfpu/src/fpnew_fma.sv` dòng 85 đến 98, `ariane_pkg.sv` dòng 46 đến 53 | Cao |
| A-1' | Bộ cast (nguồn chính trên FPGA) | **Gần như không đổi.** `IntFmtMask` cố định bật INT64 (`INT64: 1'b1` trong `fpu_wrap.sv`), nên dù RVD = 0 bộ cast vẫn có đường số nguyên 64 bit; bộ dịch/chuẩn hóa không thu hẹp tương ứng. Bộ cast dùng `LAT_CONV = 2` (1/1/0), giữ nguyên | `fpu_wrap.sv`; `rv32_profile` không có bản sao riêng của cast | Trung bình |
| A-1'' | Divider C910 `ct_vfdsu` | **Không đổi** (cùng khối, toán hạng 64 bit) | DEC-106 | Cao |
| A-2 | CCU fabric → sharer directory (39 đến 43 tầng; 436 đến 788 path; worst −0,62 đến −1,05) | **Gần như không đổi, vẫn là critical path hoặc sát critical path.** RTL không đổi. Ở các lần chạy 600_tp2 và 800_tp2, worst slack của directory (−0,63 và −1,01) **bằng** WNS toàn thiết kế nên chính nó đặt trần. Chỉ khác: nếu 22 bit tag cao là hằng 0 được cắt bỏ, phép so sánh tag của 8 way rộng 21 thay vì 43 bit, bớt khoảng 1 tầng logic trong hàng chục tầng | Spec RV32 DEC-105; mục 2.3 của báo cáo này; `LPARA_DIR_TAG_W = 52 − 2 − log2(sets)` = 43 cho 2 hart | Cao về "không cứu được"; Thấp về mức giảm |
| A-3 | MMU/TLB + PMP (24 đến 33% endpoint tệ nhất) | **Giảm nhẹ nhưng còn.** Sv32 và PLEN 34: `pmpaddr` 32 bit thay vì 54 bit nên `trail_ones` và phép so sánh bớt khoảng 1 tầng; cấu trúc `mask = '1 << size` tính lại mỗi lần truy cập vẫn y nguyên; PPN và tag TLB hẹp hơn nên **số endpoint vi phạm giảm** nhưng số entry TLB và PMP giữ nguyên | `pmp_entry.sv`; hai gói cấu hình | Trung bình |
| A-4, A-5 | Reset và biên AXI ở profile 1 | **Giống hệt** (nằm ở cấp cluster, không phụ thuộc XLEN); profile 2 xử lý như bản 64-bit | RTL dùng chung | Cao |
| A-6 | AXI4-Lite → CSR FIFO | **Giống hệt** | RTL dùng chung | Cao |
| A-7 | Auto clock gating (6.218 ICG, directory) | **Tương tự**, số ICG ít hơn nếu directory thu nhỏ; vấn đề enable lấy từ logic sâu của CCU vẫn còn | `-gate_clock` là tùy chọn của DC, không phụ thuộc XLEN | Trung bình |
| A-8 | Multiplier 64×64 một chu kỳ, scoreboard, issue read-operands, `satp` → `npc_q` | **Đỡ hơn:** multiplier 32×32 (`mult_result` 64 bit thay vì 128) bớt khoảng 2 đến 3 tầng nén và bộ cộng cuối ngắn hơn; scoreboard, `issue_read_operands` và `npc_q` hẹp một nửa nhưng độ sâu logic gần như không đổi; ASID 9 bit thay vì 16 bit | Cấu trúc RTL của CVA6 | Thấp |

**Kết luận ASIC (suy luận).**
- Critical path của bản 32-bit **rất có khả năng vẫn khoảng 1,9 đến 2,0 ns (bằng bản 64-bit)**, vì cả hai nguồn tệ nhất đều còn nguyên: CCU (RTL không đổi) và FMA FP32 (cùng module, đo được −0,62 ở 600 và −1,05 ở 800). Nên baseline cũng ở khoảng **415 đến 430 MHz** với quy ước margin 20% (cùng cách tính ở mục 0.2); **600 MHz và 800 MHz không đạt** nếu chưa sửa RTL, giống bản 64-bit.
- **Số endpoint vi phạm** của bản 32-bit **ít hơn** (nhiều thanh ghi hẹp một nửa) nhưng cùng bậc độ lớn; không có cơ sở để ước lượng tỷ lệ.
- Danh sách sửa ở mục 2.5 **vẫn áp dụng nguyên văn**: mục 1 (profile 2), 2 (pipeline FPU, thêm `LAT_COMP_FP32` thay vì chỉ FP64 vì bản 32-bit chỉ có FP32 và FMA đó không có thanh ghi ra), 3 (lookup directory), 4 (PMP), 5 (AXI4-Lite), 6 (clock gating). Mục 3 và 5 là RTL dùng chung nên sửa một lần cho cả hai bản.
- Với cả hai bản, mục 2 phải tăng **`LAT_COMP_FP32` cùng với `LAT_COMP_FP64`** (slice FP32 xấu ngang FP64). Với bản 32-bit, `LAT_COMP_FP32` từ 2 lên 3 thêm hẳn một thanh ghi đầu ra (hiện 0) cho đường FMA, và là thay đổi FPU duy nhất cần cho bản này.

### 6.3 FPGA (Vivado, VP1902): từng nguyên nhân F-1 đến F-5

| # | Nguyên nhân ở bản 64-bit | Dự đoán cho bản 32-bit | Căn cứ | Tin cậy |
|---|---|---|---|---|
| F-1 | SRAM của L1 và directory là flip-flop (BRAM = 0, URAM = 0), routing 74 đến 85% | **Vẫn còn.** Cả hai bản dùng cùng macro SRAM hành vi (`behav/hpdcache_sram_*.sv`, `always_ff`) và cùng mảng directory; kích thước cache giống nhau nên mảng dữ liệu không nhỏ đi. Chưa rõ vì sao Vivado không suy ra BRAM (không có log), nên chưa thể nói sửa ở đâu; nhưng nguyên nhân không phụ thuộc XLEN | Hai filelist; hai gói cấu hình | Cao |
| F-1b | Số flip-flop (1.030.504 tổng) | **Giảm, tối đa khoảng 22 đến 24% (cận trên).** Tính: directory 4.096 entry (4 bank × 8 way × 128 set) × 22 bit tag cao bằng 0 = **90.112 FF** nếu bị cắt (trên 210.826, tức −43%). Tag L1 (D$ 2.048 entry, I$ 1.024 entry, mỗi entry hẹp đi 22 bit = 44 − 22) = tối đa 67.584 bit mỗi tile, 135.168 bit cho 2 tile. Phần core còn lại hẹp một nửa. Cận trên vì (a) tag L1 có thể nằm trong LUT RAM (102.208 LUT làm RAM trong bản 64-bit) chứ không phải FF, (b) việc cắt 22 bit cao của directory chưa được xác nhận qua tổng hợp (OPEN-X32-DIR) | Mục 3.3; `m_vlsit_riscv_sharer_directory.sv` (`LPARA_DIR_TAG_W`, 43 bit, 4 bank, 8 way); spec RV32 OPEN-X32-DIR | Thấp (cận trên) |
| F-2 | FPU cast/FMA → issue operand (31 đến 36 tầng LUT) | **Vẫn còn.** Cast gần như không đổi (A-1') và FMA FP32 không đổi (A-1). Path tệ nhất sau synth (cast → `vaddr_to_be_flushed`) rất có thể vẫn là cast | Như A-1, A-1' | Trung bình (FPGA chưa có số đo theo slice) |
| F-3 | CSR/PMP → scoreboard, HPDcache ở 200 MHz | **Vẫn còn, nhẹ hơn một chút** (PLEN 34, PMP hẹp hơn) | Như A-3 | Trung bình |
| F-4 | Clock phân phối rất rộng (1,13 triệu load) | **Nhẹ hơn** nếu F-1b xảy ra (ít flip-flop hơn), nhưng cùng bậc độ lớn | Phụ thuộc F-1b | Thấp |
| F-5 | Profile 2 kém profile 1 ở 100 MHz | **Không có cơ sở để dự đoán khác**; cơ chế bản 64-bit cũng chưa được chứng minh | Mục 3.1 | Thấp |

**Kết luận FPGA (suy luận).** Bản 32-bit vẫn bị chặn bởi routing của mảng flip-flop (F-1), nên **dự đoán cùng lớp kết quả**: 100 MHz chỉ gần đạt (WNS âm cỡ vài trăm ps đến khoảng 1 ns sau route), 200 MHz không khả thi. Số flip-flop và số endpoint vi phạm giảm, nhưng không đủ để đổi kết luận. Sửa F-1 (ánh xạ SRAM vào BRAM/URAM) và FPU vẫn là hai việc đáng làm nhất; sửa wrapper bộ nhớ dùng chung nên làm một lần cho cả hai bản.

### 6.4 Tóm tắt nhanh theo khối

| Khối | 64-bit (đo) | 32-bit (suy luận) | Ghi chú |
|---|---|---|---|
| CCU fabric → directory | 436 đến 788 path, 21 đến 29% endpoint | **Cùng mức** | RTL không đổi |
| MMU/TLB + PMP | 24 đến 33% | **Thấp hơn nhưng còn** | Hẹp hơn, cấu trúc giữ nguyên |
| FPU cast/FMA | 8 đến 11% (FMA FP32 và FP64 ngang nhau) | **Cast và FMA FP32 cùng mức; mất slice FP64 nên ít endpoint hơn, đỉnh không giảm** | INT64 vẫn bật; FMA FP32 đo được −0,62 / −1,05 |
| Multiplier | ~4% | **Nhẹ hơn** | 32×32 |
| Scoreboard, issue read-operands | 10% và 3,8% | **Cùng độ sâu, ít endpoint hơn** | Dữ liệu hẹp một nửa |
| Reset, biên AXI, AXI4-Lite | Giải quyết bằng profile 2, trừ AXI4-Lite | **Giống hệt** | Cấp cluster |
| FPGA: BRAM = 0 | Nguyên nhân chính | **Giống hệt** | Macro SRAM dùng chung |

### 6.5 Điều có thể làm thay đổi kết luận

- Nếu tổng hợp bản 32-bit cho FMA FP32 **nhanh hơn** số đo ở bản 64-bit (ví dụ do `-retime` hoặc chia sẻ logic khác đi trong ngữ cảnh mới), trần tần số sẽ chỉ còn do CCU quyết định, vẫn khoảng 1,9 đến 2,0 ns.
- Nếu tổng hợp **không** cắt được 22 bit tag cao của directory (ví dụ vì một đường vào chưa bị ép bằng 0, hoặc `-retime` hay thanh ghi có reset khác 0 chặn việc xóa hằng), lợi ích F-1b không có, và độ rộng so sánh tag giữ nguyên 43 bit (OPEN-X32-DIR).
- Nếu P&R hoặc wire load thật được thêm vào, cả hai bản đều xấu hơn cùng lúc (mục 2.6); thứ tự tương đối giữa hai bản không đổi theo suy luận này.

### 6.6 Cách kiểm chứng (một lần chạy, dùng lại script hiện có)

1. ASIC: chạy cùng flow DC (cùng `compile_ultra`, cùng SDC, cùng corner) trên `rtl/rv32_profile/filelist_rv32.f` với `PARA_CPU_NUM = 2`, `PARA_TIMING_PROFILE = 2`, hai tần số 600 và 800. Chạy lại `scripts/asic_run.py` và `scripts/asic_regpairs.py` để dựng lại bảng 2.1 và 2.3 cho bản 32-bit.
2. Kiểm tra hai điểm chốt của suy luận: (a) thanh ghi tag của `sharer_directory` trong netlist có còn 43 bit hay chỉ 21 bit (đếm flip-flop tên `...tag...`); (b) path FMA FP32 của bản 32-bit có vẫn −0,62 (600) và −1,05 (800) như slice FP32 của bản 64-bit không.
3. FPGA: tổng hợp `filelist_rv32.f` với 2 hart, profile 1, 100 MHz; so sánh Block RAM/URAM (dự đoán vẫn bằng 0), tổng FF (dự đoán giảm tối đa 22 đến 24%), và đường FPU cast.
4. Ghi kết quả vào OPEN-X32-PPA của spec RV32 (hiện còn mở).

## 7. Tái tạo số liệu

```sh
python scripts/asic_run.py        # phân bố endpoint và path theo nhóm (đọc thẳng từ zip)
python scripts/asic_regpairs.py   # cặp thanh ghi startpoint -> endpoint
python scripts/fpga_run.py        # 20 path tệ nhất của 8 báo cáo Vivado (cần giải nén zip FPGA vào fpga/)
```

`scripts/asic_lib.py` chứa bộ phân tích định dạng DC (đọc stream từ zip, không cần giải nén các file 35 đến 100 MB). Sửa hằng `BASE` cho đúng thư mục chứa các file zip.
