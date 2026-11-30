# Nghiên cứu timing: tensor coprocessor chạy trên 1 GHz, pipeline nào cần thêm và khi nào

Ngày: 2026-11-30. Phạm vi: datapath, bộ nhớ và giao diện của tensor coprocessor (HDS 0.1 draft, các tier S/M/L/X của companion cấu hình). Đây là nghiên cứu mức đặc tả, chưa có RTL, chưa chạy synthesis: mọi trễ của khối tensor là **ước lượng bậc một** dựng từ các trễ cell **đã đo** trong lần chạy DC của cluster RV32. Mô hình: `scripts/timing_model.py`, hình: `scripts/gen_figs.py`, số liệu: `data/timing_model.json`. Chỗ nào là giả định hay suy luận đều được ghi rõ.

## 0. Tóm tắt

| Câu hỏi | Trả lời |
|---|---|
| Tensor IP có chạy trên 1 GHz được không trong thư viện hiện có | **Được cho đường INT8**, với 1 đến 2 tầng cắt ở bộ nhân, accumulator vẫn một chu kỳ (bộ cộng 32 bit đóng đến 1,38 GHz khi margin 0,3). **Không được cho đường FP32** nếu giữ vòng accumulate một chu kỳ: vòng này chỉ đóng ở 0,35 đến 0,45 GHz |
| Điều gì chặn đầu tiên | (1) **CVA6 dùng chung CLK-CORE**: path xấu nhất của cluster là 1,77 ns ở SS, tức khoảng 0,55 GHz; (2) **vòng FP32 làm tròn từng bước** (DEC-068); (3) **năm cut nhị phân không đủ sâu** |
| Cần thêm những pipeline nào | Chuyển từ 5 cut nhị phân sang **độ sâu** từng ranh giới. Ở 1 GHz, margin 0,3: input 0, nhân 2, drain 1, epilogue 7, post 1, điều khiển 3, bộ nhớ 2 đến 3, dây toàn cục: tier X thêm 1 hạng, tier S, M, L không |
| Có đổi kiến trúc không | **Có ba thay đổi**: clock tensor tách khỏi host (CLK-TENSOR), vòng accumulator FP có nhiều context xen kẽ, và accumulator INT8 dạng carry-save khi lên 1,5 GHz |
| Chi phí | Mỗi hạng cắt trong PE thêm khoảng 38 flip-flop, hai hạng khoảng +40 % diện tích PE INT8; độ trễ thêm vài chục ns; decode batch một bị chặn bởi băng thông nên không mất hiệu năng |
| Điều kiện để tiếp tục | Quyết định mục tiêu (tần số, corner, margin), thư viện TT, timing SRAM macro, và một đợt synthesis ba khối nhỏ để thay các ước lượng này: Mục 8 |

## 1. Mục tiêu, dữ liệu và giả định

| Hạng mục | Giá trị | Ghi chú |
|---|---|---|
| Mục tiêu | "hơn 1 GHz", chưa nói corner và margin | bảng dưới trình bày 1,0 / 1,25 / 1,5 / 2,0 GHz với margin DC 0, 0,1 và 0,3 |
| Dữ liệu đo | SS 0,99 V 125 °C cworst, HHGrace 40LP, M31 HSSC1200 LVT: cell trung bình 40,4 ps, clock-to-Q 92 ps, setup −16 ps, full adder 145 ps, XOR 84 ps, MUX2 53 ps, buffer 81 ps | `timing_analysis_rv32_2026-11-29/TIMING_DETAIL_RV32_REPORT.md`, Mục 6 |
| Uncertainty | 1 % chu kỳ, như các lần chạy DC | |
| Dây | **không có**: wire-load model `MW0K` cho trễ dây bằng 0 | Mục 5.6 dùng ước lượng riêng cho dây toàn cục |
| Margin | 0,3 là quy ước của mục tiêu 600 MHz (chu kỳ DC = 1 / (f x 1,3)); 0,1 là sign-off thường dùng | áp dụng cùng quy ước cho 1 GHz: chu kỳ DC 0,769 ns |

**Mâu thuẫn cần xử lý.** HDS TD-01 nêu công nghệ đánh giá là ARM sc12 55LPx RVT, corner `ss_nominal_max_1p08v_125c`, "giống cluster". Các lần chạy DC của cluster lại dùng HHGrace 40LP M31 LVT. Hai công nghệ khác nhau cho ra trễ cell khác nhau. Nghiên cứu này dùng số đo thật của lần chạy 40LP; HDS cần sửa TD-01 hoặc cho biết công nghệ nào đúng.

### 1.1 Ngân sách một tầng

Logic của một tầng = chu kỳ − clock-to-Q − setup − uncertainty, chu kỳ = 1 / (f x (1 + margin)).

| f (GHz) | margin 0 (ns, cell) | margin 0,1 | margin 0,3 |
|---:|---|---|---|
| 1,0 | 0,914 (22,6) | 0,824 (20,4) | **0,686 (17,0)** |
| 1,25 | 0,716 (17,7) | 0,644 (15,9) | 0,533 (13,2) |
| 1,5 | 0,584 (14,5) | 0,524 (13,0) | 0,432 (10,7) |
| 2,0 | 0,419 (10,4) | 0,374 (9,3) | 0,305 (7,5) |

Một tầng được cắt thành n phần chỉ dùng được 90 % ngân sách mỗi phần (giả định cân bằng không hoàn hảo). Số tầng cần = ceil(trễ / (0,9 x ngân sách)).

## 2. Hiệu chuẩn mô hình

| Kiểm tra | Mô hình | Đo | Nhận xét |
|---|---:|---:|---|
| Bộ nhân 33 x 33 có dấu cùng bộ cộng cuối | 1,67 ns | 1,53 ns (19 cell, `mult_result_q`) | mô hình cao hơn 9 %, nghiêng về an toàn |
| Tầng đầu của FMA FP32 (FPnew, đầu vào đến thanh ghi `mid_pipe_sum`) | cùng bậc | 1,634 ns, 56 cell | khớp bậc độ lớn; FMA FP32 đầy đủ cần ít nhất ba tầng như vậy |

Các khối khác (PE INT8 8 x 8, vòng FP32, requant) không có số đo để so sánh; sai số có thể ±25 % [giả định]. Kết luận của báo cáo chỉ dựa vào chênh lệch lớn hơn mức đó.

## 3. Kết quả theo từng path

![Số tầng cần theo path](figures/stages_needed.svg)

Bảng dưới là các cột chính (số tầng cần; 1 nghĩa là vừa một chu kỳ). Danh sách đầy đủ ở hình và `data/timing_model.json`.

| Path | Trễ (ns) | 1,0 GHz m0 | 1,0 m0,3 | 1,25 m0,3 | 1,5 m0,3 | 2,0 m0 | Cơ sở |
|---|---:|---:|---:|---:|---:|---:|---|
| PE INT8: cây tích Booth, dạng carry-save | 0,69 | 1 | 2 | 2 | 2 | 2 | ước lượng |
| PE INT8: tích có bộ cộng 16 bit | 1,05 | 2 | 2 | 3 | 3 | 3 | ước lượng |
| PE INT8 thưa: hai tích kết hợp | 0,98 | 2 | 2 | 3 | 3 | 3 | ước lượng |
| Vòng accumulator INT8, bộ cộng 32 bit | 0,48 | 1 | 1 | 1 | **không vừa** | không vừa | ước lượng |
| Vòng accumulator INT8, carry-save | 0,34 | 1 | 1 | 1 | 1 | 1 | ước lượng |
| Tích chính xác BF16/FP16 | 1,26 | 2 | 3 | 3 | 4 | 4 | ước lượng |
| **Vòng FP32 làm tròn từng bước** | **2,11** | 3 | 4 | 5 | 6 | 6 | ước lượng, cấu trúc nối tiếp |
| Vòng FP32, hai nhánh far/close | 1,60 | 2 | 3 | 4 | 5 | 5 | giả định bớt 24 % |
| FMA FP32 đầy đủ (exp, rsqrt, reciprocal) | 4,12 | 6 | 7 | 9 | 11 | 11 | ước lượng |
| Epilogue INT8 (cộng, nhân requant, dịch, bão hòa, LUT8) | 3,46 | 5 | 6 | 8 | 9 | 10 | ước lượng |
| Epilogue FP (hai phép cộng FP32 và chuyển định dạng) | 4,82 | 6 | 8 | 11 | 13 | 13 | ước lượng |
| Địa chỉ 64 bit, kiểm tra ranh giới 4 KiB và span | 1,05 | 2 | 2 | 3 | 3 | 3 | ước lượng |
| Kiểm tra descriptor: tích M x N x K và bound | 2,40 | 3 | 4 | 5 | 7 | 7 | ước lượng |
| Trọng tài bank SRAM (8 requester) | 0,38 | 1 | 1 | 1 | 1 | 1 | ước lượng |

Vòng accumulator FP32 1 chu kỳ chỉ đóng được ở 0,45 GHz (margin 0), 0,41 (0,1) và 0,35 (0,3). Vòng accumulator INT8 bằng bộ cộng 32 bit đóng đến 1,79 / 1,63 / 1,38 GHz, dạng carry-save đến 2,36 / 2,15 / 1,82 GHz.

## 4. Phát hiện chính

### 4.1 Host dùng chung CLK-CORE chặn mọi mục tiêu trên 1 GHz

HDS (đoạn Host/tensor timing boundary) đặt CVA6 và IF-001 chung CLK-CORE với datapath tensor, và TD-01 lập kế hoạch 3,5 ns vì host đo được 3,40 ns. Với cluster RV32 hiện tại, path xấu nhất là 1,77 ns ở SS (khoảng 0,55 GHz), và nghiên cứu 1 GHz của cluster cần khoảng 10 tầng pipeline mới tới được 1 GHz ở corner typical (`arch_1ghz_2026-11-30/ARCH_1GHZ_STUDY.md`). Tensor chạy trên 1 GHz mà host chưa đạt thì không có ý nghĩa nếu hai bên chung clock.

Đề xuất: **CLK-TENSOR không đồng bộ với CLK-CORE của host**. Điểm cắt tự nhiên đã có trong HDS: lệnh chỉ khởi chạy DMA sau commit, và hàng đợi lệnh (`PARA_CMD_QUEUE_DEPTH`) đã tách việc nhận lệnh khỏi việc thực thi. Giao diện CV-X-IF coupled (issue, register, commit, kill, result) ở lại clock host; sau commit, descriptor pointer và metadata đi qua FIFO bất đồng bộ sang miền tensor; kết quả và trạng thái quay lại bằng handshake bundled như CSR đã dùng. Credit đếm ở miền host để `issue_ready` không phụ thuộc trực tiếp vào trạng thái miền kia. Chi phí [ước lượng]: 2 đến 3 chu kỳ của clock chậm hơn mỗi chiều, cỡ 5 đến 10 ns cho mỗi lệnh có kết quả vô hướng (OP-003, OP-004); không đáng kể với lệnh GEMM hàng trăm µs.

### 4.2 INT8: đóng được, cần cắt bộ nhân và đúng dạng accumulator

- Cây tích Booth (0,69 ns) vừa một tầng ở 1 GHz margin 0, cần hai tầng ở margin 0,3 hoặc từ 1,25 GHz trở lên. Cắt sau cây carry-save, trước bộ cộng, để thanh ghi chỉ giữ hai vector 16 bit.
- Vòng accumulator bằng bộ cộng 32 bit (0,48 ns) đóng đến 1,38 GHz với margin 0,3. **Trên mức đó cần accumulator dạng carry-save** (0,34 ns, nén 4:2 gồm hai tầng full adder): kết quả vẫn chính xác từng bit vì bộ cộng cuối chạy khi xả (drain), không phải mỗi chu kỳ. Chi phí: accumulator 64 flip-flop thay vì 32 mỗi PE và một bộ cộng nằm ở đường drain (1 đến 2 hạng ở 2,0 GHz).
- Ở 2,0 GHz margin 0,3 (ngân sách 0,305 ns), **cả vòng carry-save (0,34 ns) cũng không vừa**. Mục tiêu 2 GHz với margin 0,3 không đạt được trong thư viện này bằng cách thêm pipeline; chỉ đạt khi margin 0 (ngân sách 0,419 ns).

### 4.3 Vòng FP32 ordered: giới hạn thật của đường BF16/FP16

DEC-068 yêu cầu mỗi k một phép FMA FP32 làm tròn RNE theo thứ tự tăng. Phần tích có thể tính trước, nhưng phần cộng, chuẩn hóa và làm tròn phụ thuộc kết quả bước trước: vòng khép kín khoảng 2,1 ns [ước lượng]. HDS (bảng cut và phần ordered FP32 feedback) đã nêu hệ quả (công thức I, L, C; ví dụ L = 4) và quyết định giữ vòng cố định, "tránh rủi ro throughput". Quyết định đó đúng ở 0,35 đến 0,45 GHz và chính là lý do kế hoạch 286 MHz tồn tại; **từ 1 GHz trở lên nó không còn đứng được**.

Khoảng cách phụ thuộc L và số context C cần để giữ một FMA mỗi chu kỳ:

| f / margin | L (vòng nối tiếp) | L (hai nhánh) | tốc độ FP khi C = 1 |
|---|---:|---:|---:|
| 1,0 GHz / 0 | 3 | 2 | 0,33 |
| 1,0 / 0,3 | 4 | 3 | 0,25 |
| 1,25 / 0,3 | 5 | 4 | 0,20 |
| 1,5 / 0,3 | 6 | 5 | 0,17 |
| 2,0 / 0 | 6 | 5 | 0,17 |

Lựa chọn, kèm hệ quả:

| Lựa chọn | Ý nghĩa | Chi phí và rủi ro |
|---|---|---|
| A. Xen kẽ C >= L context mỗi PE | mỗi PE giữ L output độc lập, lịch tile xen kẽ; **không đổi số học** | thêm (C − 1) x 32 flip-flop mỗi PE: tier X thêm khoảng 1,57 triệu flip-flop với C = 4 (khoảng 8 mm2 chỉ riêng flip-flop [ước lượng]); tile output lớn gấp C lần, cần thêm SRAM staging |
| B. Chấp nhận tốc độ FP = 1/L | FP chậm hơn INT8 L lần | không tốn diện tích; peak FP của tier M ở 1 GHz margin 0,3 là 0,128 TFLOPS thay vì 0,512 TOPS INT8 |
| C. Bộ cộng hai nhánh, gộp làm tròn | rút vòng khoảng 24 % [giả định] | cần bằng chứng RTL, giảm L một bậc |
| D. Đổi hợp đồng số: accumulator cố định rộng, làm tròn một lần cuối | vòng chỉ còn một bộ cộng số nguyên rộng (khoảng 0,5 ns) | **đổi kết quả FP**: không bit-exact với DEC-068; cần quyết định của bạn và mô hình tham chiếu mới |

Khuyến nghị: bắt đầu bằng A với C = L cho tier M, L, X khi mục tiêu >= 1 GHz và dùng B cho tier S (không có FP). Nêu D như phương án dự phòng nếu diện tích của A quá lớn.

### 4.4 Năm cut nhị phân không đủ

Mỗi ranh giới trong REQ-PARAM-005 là một thanh ghi (0 hoặc 1). Bảng cho thấy một thanh ghi không đủ:

| Ranh giới | Cần ở 1,0 GHz m0 | 1,0 m0,3 | 1,25 m0,3 | 1,5 m0,3 | 2,0 m0 |
|---|---:|---:|---:|---:|---:|
| Input (mở gói BF16/FP16) | 0 | 0 | 0 | 0 | 0 |
| Nhân, vào accumulator | 1 | 2 | 2 | 3 | 3 |
| Drain (bộ cộng cuối, mux cột) | 0 | 1 | 1 | 1 | 1 |
| Epilogue | 5 | 7 | 10 | 12 | 12 |
| Post (địa chỉ, trọng tài, ghi) | 1 | 1 | 2 | 2 | 2 |
| Điều khiển (kiểm tra descriptor) | 2 | 3 | 4 | 6 | 6 |
| Dạng accumulator INT8 | bộ cộng | bộ cộng | bộ cộng | carry-save | carry-save |

Epilogue sâu nhưng **rẻ**: tốc độ output của một array là R x C / K mỗi chu kỳ (tối đa 4 khi K >= 256 với 32 x 32), nên epilogue dùng chung E = arrays x R x C / K_min lane (M 1, L 16, X 64 lane khi K_min = 256). Mỗi lane khoảng 7 hạng x 160 flip-flop, tổng bé hơn 1 mm2 ở tier X [ước lượng], và chỉ tăng độ trễ vài ns. Kiểm tra descriptor (tích M x N x K có phát hiện tràn, bound accumulator) chạy một lần mỗi lệnh, nên làm thành FSM nhiều chu kỳ với bộ nhân lặp chứ không thêm pipeline.

### 4.5 Bộ nhớ SRAM: chưa có dữ liệu

Các SRAM là hộp đen trong lần chạy DC (nhóm `reg2mem` và `mem2reg` trống). Số chu kỳ đọc cần cho thời gian truy cập giả định t_acc, cộng 0,15 ns đệm địa chỉ và dữ liệu:

| t_acc (ns, SS) | 1,0 GHz m0 | 1,0 m0,3 | 1,25 m0,3 | 1,5 m0,3 | 2,0 m0 |
|---:|---:|---:|---:|---:|---:|
| 0,8 | 2 | 2 | 2 | 3 | 3 |
| 1,0 | 2 | 2 | 3 | 3 | 3 |
| 1,3 | 2 | 3 | 3 | 4 | 4 |
| 1,6 | 2 | 3 | 4 | 4 | 4 |

Cần datasheet macro thật. Quy tắc dành chỗ trước khi đọc (HDS, quy tắc dành chỗ trước khi đọc SRAM) đã cho phép độ trễ đọc bất kỳ, nên chỉ cần một tham số độ trễ và địa chỉ được đăng ký trước macro.

### 4.6 Dây toàn cục ở tier L và X

DC không thấy dây. Ước lượng riêng [giả định: PE INT8 khoảng 1.000 µm2, PE đa độ chính xác khoảng 2.500 µm2 từ diện tích cell trung bình của netlist (flip-flop 5,29, full adder 5,14, XOR 2,48 µm2), mật độ 0,7, SRAM 0,45 µm2/bit, dây có repeater 0,15 ns/mm ở SS]:

| Tier | PE (mm2) | SRAM (mm2) | Cạnh (mm) | Dây phân phối qua nửa cạnh (ns) | Chu kỳ qua dây, 1,0 GHz m0,3 | 1,5 GHz m0,3 |
|---|---:|---:|---:|---:|---:|---:|
| S | 0,09 | 0,24 | 0,57 | 0,04 | 1 | 1 |
| M | 0,91 | 1,89 | 1,67 | 0,13 | 1 | 1 |
| L | 14,6 | 3,8 | 4,3 | 0,32 | 1 | 2 |
| X | 58,5 | 7,5 | 8,1 | 0,61 | 2 | 3 |

Tier X cần thêm một hạng thanh ghi trên mạng phân phối toán hạng và kết quả ở 1 GHz, hai hạng ở 1,5 GHz. Tier L cần một hạng từ khoảng 1,5 GHz.

### 4.7 Giao diện và nhóm ràng buộc

SDC của cluster đặt input và output delay 40 % chu kỳ. Ở 1 GHz mỗi biên AXI, APB và CV-X-IF của IP phải được đăng ký ngay ở biên (skid buffer), tức thêm 1 tầng cho mỗi kênh AXI; với AXI 256 bit ở 1 GHz băng thông đỉnh là 32 GB/s, hơn mức fabric 600 MHz thường cung cấp, nên cầu nối bất đồng bộ phía fabric là việc của SoC.

### 4.8 Hệ quả cho hiệu năng thực

HDS Mục 13 và RV-024 cho thấy decode batch một bị chặn bởi băng thông trọng số (131 đến 262 µs cho ma trận 4.096 x 4.096). Tổng độ trễ thêm của toàn bộ cut ở 1 GHz margin 0,3 (nhân 2 + drain 1 + epilogue 7 + post 1 + bộ nhớ 3 + dây 1 = khoảng 15 chu kỳ, tức 15 ns) là khoảng 0,01 % của một ma trận như vậy. Với prefill, độ trễ này chỉ ảnh hưởng khi tile không chồng lên nhau (double buffer); khi chồng lên, nó bị che. Quy tắc so sánh theo thời gian chứ không theo chu kỳ của HDS Mục 13 vẫn áp dụng.

## 5. Đề xuất

### 5.1 Thang cấu hình timing

| Bậc | Mục tiêu | Điều kiện | Vector đề xuất |
|---|---|---|---|
| T0 | khoảng 0,3 đến 0,5 GHz, chung clock host | hiện tại | cut nhị phân đều 0, vòng accumulator một chu kỳ |
| T1 | **1,0 GHz, margin 0,3** | CLK-TENSOR tách riêng | nhân 2, drain 1, epilogue 7 (E lane dùng chung), post 1, điều khiển FSM 3, bộ nhớ theo macro, dây (tier X) 1; INT8 accumulator bộ cộng; FP: C = 4 |
| T2 | 1,25 đến 1,5 GHz, margin 0,3 | T1 và dữ liệu SRAM | nhân 2 đến 3, epilogue 10 đến 12, post 2, dây L 1 và X 2; INT8 carry-save từ 1,5 GHz; FP: C = 5 đến 6 |
| T3 | 2 GHz | margin 0 hoặc công nghệ nhanh hơn | vòng carry-save (0,34 ns) vượt ngân sách 0,305 ns của margin 0,3; chỉ đạt margin 0 |

### 5.2 Tham số chọn theo hoàn cảnh (đã vào HDS, companion mục 10, generator và checker, 2026-11-30)

Theo yêu cầu "phải có tham số chọn cách implementation tùy hoàn cảnh", mọi lựa chọn dưới đây là tham số build chứ không phải quyết định cố định (DEC-087 đến DEC-090). Bảng hoàn cảnh và giá trị tương ứng nằm ở companion mục 10.2; có tám profile: bốn tier bring-up và bốn tier `_1ghz`. Thanh ghi `tcop_cap_pipe` (0x44) báo cấu hình cho driver.

| Tham số | Giá trị | Ý nghĩa |
|---|---|---|
| `PARA_PIPE_DEPTH_{INPUT,MUL,EPILOGUE,POST,MEM,XBAR,CTRL}` | 0 đến 2, 0 đến 3, 0 đến 12, 0 đến 3, 1 đến 5, 0 đến 3, 0 đến 8 | độ sâu mỗi ranh giới; giá trị 1 của bit cũ tương đương độ sâu 1 |
| `PARA_ACC_CS_EN` | 0, 1 | accumulator INT8 dạng carry-save, bộ cộng cuối ở drain |
| `PARA_FP_ACC_CONTEXTS` | 1 đến 8 | số context FP32 xen kẽ mỗi PE (C) |
| `PARA_CLK_TENSOR_ASYNC_EN` | 0, 1 | miền clock tensor riêng, FIFO bất đồng bộ ở sau commit |
| `PARA_AXI_REG_EN` | luôn 1 từ T1 | đăng ký đầu vào và đầu ra tại biên |

Quy tắc hợp lệ: độ sâu chỉ ảnh hưởng độ trễ, **không đổi kết quả** (INT8 chính xác từng bit, FP giữ thứ tự theo từng context); `PARA_FP_ACC_CONTEXTS` bằng hoặc lớn hơn L của build; `PARA_CLK_TENSOR_ASYNC_EN` bắt buộc khi mục tiêu vượt tần số host.

### 5.3 Cách đóng timing bằng flow hiện có

Flow DC đã dùng `compile_ultra -retime`. Chèn các hạng thanh ghi **trong RTL** theo độ sâu rồi để retiming cân bằng vị trí là cách chuẩn: retiming không thêm độ trễ, nên số hạng phải nằm sẵn trong RTL. Với vòng accumulator, retiming không thể chia nhỏ khi C = 1, nên dùng C context xen kẽ (lựa chọn A) để vòng có đủ thanh ghi.

### 5.4 Điểm thiết kế đã chọn: 1 GHz, SS, margin 0,3 (DEC-086, 2026-11-30)

Mục tiêu: SS 0,99 V 125 °C cworst, chu kỳ DC 0,769 ns, ngân sách logic 0,686 ns (17 cell). Vector đề xuất cho mỗi tier, giả định cùng bộ tham số cho tier có FP:

| Hạng mục | S | M | L | X |
|---|---|---|---|---|
| Clock | CLK-TENSOR riêng | riêng | riêng | riêng |
| Nhân (hạng sau cây tích) | 2 | 2 | 2 | 2 |
| Mở gói BF16/FP16 | không có FP | 0 | 0 | 0 |
| Drain | 1 | 1 | 1 | 1 |
| Epilogue (hạng) và lane dùng chung | 7, 1 lane | 7, 1 lane | 7, 16 lane | 7, 64 lane |
| Post, điều khiển (FSM nhiều chu kỳ) | 1, 3 | 1, 3 | 1, 3 | 1, 3 |
| Đọc SRAM (chu kỳ, theo t_acc 0,8 đến 1,6 ns) | 2 đến 3 | 2 đến 3 | 2 đến 3 | 2 đến 3 |
| Dây toàn cục thêm | 0 | 0 | 0 | 1 hạng |
| Accumulator INT8 | bộ cộng | bộ cộng | bộ cộng | bộ cộng |
| Context FP32 mỗi PE (C, L = 4) | không có FP | 4 | 4 | 4 |

Chi phí diện tích PE [ước lượng từ diện tích cell trung bình: flip-flop 5,29 µm2]:

| Tier | Thêm mỗi PE | Diện tích PE | Mật độ hiệu năng INT8 so với 286 MHz không cut |
|---|---:|---|---:|
| S | 402 µm2 (+40 %), chỉ hai hạng tích INT8 | 0,09 đến 0,13 mm2 | x2,5 |
| M | 1.333 µm2 (+53 %), thêm hai hạng tích FP và ba context FP32 | 0,91 đến 1,40 mm2 | x2,3 |
| L | như M | 14,6 đến 22,4 mm2 | x2,3 |
| X | như M | 58,5 đến 89,7 mm2 | x2,3 |

Mật độ hiệu năng = (1 GHz / 0,286 GHz) chia cho tỷ lệ diện tích PE; chỉ tính PE, chưa tính SRAM và epilogue, nên mức tăng thật của cả die nhỏ hơn. Đây là so sánh với kế hoạch 286 MHz của TD-01, không phải với một phép đo.

## 6. Kiểm chứng cần có

| Kiểm tra | Mục đích |
|---|---|
| Quét vector độ sâu với backpressure ngẫu nhiên | kết quả không đổi theo độ sâu (mở rộng TEST-010, hiện chỉ kiểm một cấu hình bật) |
| Tương đương hình thức giữa độ sâu 0 và độ sâu n cho đường INT8 | bắt lỗi căn thẳng hàng control và data |
| FP: so sánh C = 1 và C = L với cùng input | chứng minh xen kẽ không đổi thứ tự làm tròn |
| FIFO bất đồng bộ và handshake bundled | CDC, reset (IF-004), kill và commit sau khi tách clock |
| STA: tensor đứng riêng, margin 0,3, mỗi bậc T1 đến T3 | thay các ước lượng |

## 7. Rủi ro và giới hạn

- Mọi trễ của khối tensor là ước lượng; không có RTL. Sai số khoảng ±25 % [giả định]. Kết luận định tính (FP32 phải xen kẽ, host phải tách clock, cut nhị phân không đủ) bền vững trước sai số này; con số độ sâu thì không.
- Thư viện chỉ có SS: hệ số TT/SS chưa đo (xem nghiên cứu 1 GHz của cluster).
- Ước lượng diện tích và dây dựa trên diện tích cell trung bình, không có PE thật.
- Năng lượng: thêm flip-flop và clock tree; chưa định lượng.
- Đưa clock thứ hai vào là thay đổi tích hợp SoC (CDC, constraints, test).

## 8. Bước tiếp theo đề xuất

1. **Mục tiêu đã chốt (DEC-086, 2026-11-30): 1 GHz, SS, margin 0,3.** Mục 5.4 là điểm thiết kế tương ứng.
2. **Đo thay cho ước lượng** (cần bạn duyệt chạy DC): tổng hợp ba khối nhỏ trong flow hiện có ở chu kỳ 0,769 ns: PE INT8 (có và không carry-save), vòng accumulate FP32 BF16 và epilogue requant.
3. Cấp datasheet macro SRAM dự kiến và thư viện TT.
4. Đã quyết định (2026-11-30): tách CLK-TENSOR, vòng FP và độ sâu đều là tham số chọn theo hoàn cảnh. Còn mở: phương án D (accumulator rộng, làm tròn một lần) cần hợp đồng số riêng nên đang bị khóa (`PARA_FP_NUMERIC_MODE` = 1 bị từ chối).

## Nguồn

- `project_support/reports/timing_analysis_rv32_2026-11-29/TIMING_DETAIL_RV32_REPORT.md` (trễ cell đo, Mục 6, 7, 8.9).
- `project_support/reports/arch_1ghz_2026-11-30/ARCH_1GHZ_STUDY.md` (phương pháp ngân sách, path xấu nhất của host).
- `doc/tensor_coprocessor/VLSIT_TENSOR_COPROCESSOR_HDS.md`: REQ-PARAM-005, Mục 4 (cut), DEC-068, TD-01, PPA-001, Mục 13.
- `doc/tensor_coprocessor/TENSOR_COPROCESSOR_SCALABLE_CONFIG.md`: tier và tham số.
