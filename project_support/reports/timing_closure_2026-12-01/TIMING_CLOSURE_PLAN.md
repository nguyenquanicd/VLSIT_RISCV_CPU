# Phân tích để đóng 100 % timing: 600 MHz có margin 30 % và 1 GHz có margin

Ngày: 2026-12-01. Phạm vi: cluster 32-bit, build pipeline `rtl/pipe_profile` (đến commit `10cc62c`). Đây là phân tích và đề xuất, **chưa sửa RTL**; mỗi fix sẽ có plan riêng và cần APPROVE. Mọi số timing là **ước lượng từ path của lần chạy DC tp2** (HHGrace 40LP, M31 HSSC1200 LVT, SS 0,99 V 125 °C, 40,4 ps mỗi cell, clock-to-Q 92 ps); số CPI là **mô hình bậc một** (`scripts/cpi_model.py`). Dữ liệu: `timing_analysis_rv32_2026-11-29/data/margin30_coverage_v2_tp2.log`, `deficit_tp2.log`.

## 0. Tóm tắt

| Câu hỏi | Trả lời |
|---|---|
| Pipeline hiện tại có bao nhiêu tầng | **6 tầng**: PC gen, IF (I-cache 2 clock), ID, IS, EX, COM; ALU 1 clock, load 2 clock |
| Các option đã cài giải quyết được bao nhiêu ở 600 MHz có margin | khoảng **52 %** của 10.000 endpoint xấu nhất (5.199), khoảng 81 % ở 600 MHz không margin |
| Ngân sách một tầng | 600 MHz SS có margin 30 %: **29,5 cell**; 1 GHz TT không margin: 28,9; 1 GHz TT có margin 30 %: **21,4**; 1 GHz SS có margin 30 %: **16,8** (hệ số TT/SS 1,45 là giả định) |
| Tăng tầng pipeline có giúp không | **Chỉ giúp cho path không nằm trong vòng lặp một chu kỳ.** Thêm một tầng vào vòng ALU -> ALU làm CPI tăng 9,3 %, vào load -> use 5,2 %, vào taken branch 6,1 %; vào đường miss chỉ 0,3 % |
| 600 MHz có margin 100 % mà không giảm hiệu năng được không | **Được, theo phân tích**: phần còn lại thiếu 1 đến 12 cell và đều có kỹ thuật không thêm chu kỳ (đăng ký + bypass, tính trước, cắt reset, tra TLB không cần cộng địa chỉ, che độ trễ trên đường miss). Không cần thêm tầng trong vòng lặp. Cần 11 fix mới (Mục 4) |
| 1 GHz có margin | 1 GHz TT không margin gần như **trùng ngân sách** với 600 MHz SS có margin (28,9 so với 29,5 cell): làm xong Mục 4 là đạt. 1 GHz TT có margin 30 % (21,4 cell) cần **pipeline sâu hơn** (khoảng 9 đến 10 tầng) và tách ALU nhanh/chậm; IPC giảm khoảng 8 % nhưng hiệu năng tuyệt đối vẫn tăng **1,54 lần** so với 600 MHz, **2 lần** nếu thêm dual issue. 1 GHz ở SS có margin (16,8 cell) không thực tế trên 40LP LVT |
| Việc cần làm trước khi sửa tiếp | một lần DC tp2 với cấu hình tối ưu (đo thay ước lượng, và lấy dữ liệu của khoảng 29.000 endpoint ít tới hạn mà hiện không có path chi tiết) |

## 1. Hiện trạng sau các option đã cài

Cấu hình tối ưu: `PARA_TIMING_PROFILE=2`, `PIPE=3`, `G2`–`G7`, `G10`, `G12`, `G11D`, `G11F` = 1 (RV32 HDS Mục 8.4.17). Số cell còn thiếu ở 1,282 ns (theo từng endpoint, sau mọi option; `deficit_tp2.log`):

| Họ endpoint | Endpoint còn vi phạm (trong 10.000) | Thiếu: trung vị / p90 / tối đa (cell) | Path xấu nhất | Có phải vòng 1 chu kỳ |
|---|---:|---|---|---|
| Sharer directory | 1.000 | 2,4 / 2,8 / 2,9 | FSM fabric (`reg_fsm_ctx_current_state`) -> chọn địa chỉ update -> đọc entry directory (46 cell, −0,48 ns) | không (đường miss) |
| HPDcache (replay table, probe lock) | 665 | 2,3 / 4,4 / 4,9 | quyết định stage 1 -> replay table | không (miss, hazard) |
| Vòng write-back (kết quả scoreboard, toán hạng, flush addr) | 614 | 2,5 / 3,3 / 11,8 | `alu_valid_q` -> ALU/AES -> `wbdata` -> ghi `result` của scoreboard | ghi scoreboard: **không** (kết quả đã được bypass); ALU -> toán hạng: **có** (27 cell, đạt) |
| LSU bypass / load pipe | 518 | 3,2 / 3,9 / 4,7 | `fu_data_q` -> cộng địa chỉ -> DTLB -> hit -> FSM load/store -> enable ICG của FIFO bypass | có (vòng issue -> LSU) |
| FPU chia/căn | 395 | 10,7 / 11,3 / 11,8 | một bước lặp radix-16 | có (vòng lặp nội bộ) |
| Frontend, commit, CSR | 324 | −0,9 / 1,5 / 1,9 | decode RVC, redirect | có (next PC) |
| Fabric | 255 | −0,3 / 1,9 / 2,9 | tín hiệu probe-busy của HPDcache -> lập lịch probe | không (probe) |
| Khác (ghi register file 87, `ptw_pptr_q` 48, perf counters 47) | 191 | 8,0 / 9,8 / 11,9 | quyết định commit -> enable ghi; PTE -> địa chỉ bước walk kế; cộng 64 bit | không |
| Scoreboard (rd, cause) | 92 | 0,9 / 9,7 / 11,8 | như vòng write-back | không |
| PMU counters | 6 | 10,2 / 11,6 / 11,6 | cộng 64 bit | không |
| LLC (logic trong LLC) | 309 (ước lượng theo tỷ lệ; mô hình theo path chưa đủ dữ liệu) | | lock box, chuyển way, bộ đếm refill | không (đường miss) |

Endpoint có slack từ −0,30 ns đến 0 (khoảng 29.000) không có path chi tiết; chúng chỉ thiếu tối đa khoảng 7 cell và thuộc cùng các khối, nên được kỳ vọng đóng cùng các fix dưới đây [cần DC xác nhận].

## 2. Ngân sách một tầng theo mục tiêu

Số cell (quy về SS) vừa một chu kỳ = (chu kỳ − clock-to-Q) / 40,4 ps ở SS; ở TT: (chu kỳ − clock-to-Q/k − 50 ps uncertainty) / (40,4 ps / k x 1,10 dây), k = 1,45 [giả định, chưa có thư viện TT].

| Mục tiêu | Chu kỳ | Ngân sách (cell) | Endpoint còn vi phạm sau các option đã cài (trong 10.000) |
|---|---|---:|---:|
| 600 MHz SS, margin 30 % | 1,282 ns ở SS | 29,5 | 4.060 [theo từng endpoint; theo mô hình họ: 4.801] |
| 1 GHz TT, không margin | 1,0 ns ở TT | 28,9 | 4.451 |
| 1 GHz TT, margin 30 % | 0,769 ns ở TT | 21,4 | 9.519 |
| 1 GHz SS, margin 30 % | 0,769 ns ở SS | 16,8 | 9.791 |

Nhận xét quan trọng: **600 MHz SS có margin và 1 GHz TT không margin gần như cùng một mục tiêu**. Margin 30 % ở 1 GHz TT đòi thêm khoảng 8 cell nữa ở mọi path, tức là tái cấu trúc pipeline.

## 3. Pipeline và câu hỏi "thêm tầng có giúp không"

![Pipeline và các vòng một chu kỳ](figures/pipeline_loops.svg)

**Hình 3-1.** Sáu tầng của CVA6 trong cluster và các vòng lặp quyết định tần số (số cell là path xấu nhất sau các option đã cài).

Một path chỉ được "thêm tầng miễn phí" khi nó **không nằm trong vòng lặp** (vòng: kết quả của chu kỳ này cần ngay ở chu kỳ sau cho lệnh kế tiếp). Chi phí của một chu kỳ thêm vào từng vòng (`cpi_model.log`, giả định mã số nguyên, CPI nền 1,48):

| Vòng | Tần suất / lệnh | CPI tăng khi thêm 1 chu kỳ |
|---|---:|---:|
| ALU -> ALU (lệnh phụ thuộc liền kề) | 0,138 | **+9,3 %** |
| taken branch / jump -> fetch (khi không có dự đoán next-line) | 0,090 | **+6,1 %** |
| load -> use | 0,077 | **+5,2 %** |
| dự đoán nhánh sai | 0,015 | +1,0 % |
| FP phụ thuộc | 0,015 | +1,0 % |
| MUL phụ thuộc | 0,010 | +0,7 % |
| miss D-cache (L1 -> directory -> LLC) | 0,0044 | +0,3 % |
| miss I-cache | 0,005 | +0,3 % |
| DIV số nguyên | 0,005 | +0,3 % |
| FDIV/FSQRT chậm gấp đôi (khoảng +10 chu kỳ) | 0,0003 | +0,2 % |
| refill TLB / một mức page walk | 0,002 | +0,1 % |

Kết luận:

- Ở 600 MHz có margin, **các họ còn vi phạm không nằm trong vòng ALU -> ALU, load -> use hay taken branch** (Mục 1): ghi kết quả scoreboard, directory, HPDcache, fabric, LLC, register file, counters đều là đường tiến hoặc đường miss. Vì vậy không cần thêm tầng vào vòng lặp; dùng các kỹ thuật ở Mục 4 thì CPI không đổi.
- Thêm tầng vào **front end trước decode** (tách hàng đợi fetch) chỉ tốn khi dự đoán sai (+1,0 %) nếu có dự đoán next-line; **không cần** cho 600 MHz.
- Ở 1 GHz TT có margin, mọi vòng đều vượt 21,4 cell, nên **bắt buộc** phải thêm tầng vào một số vòng (Mục 5).

## 4. Kế hoạch đóng 100 % ở 600 MHz có margin, không giảm hiệu năng

Mỗi fix là một option có tham số (mặc định 0), làm theo quy trình plan -> APPROVE -> RTL -> regression như G2 đến G11f.

| ID đề xuất | Họ (endpoint còn vi phạm) | Kỹ thuật | Giảm (cell) / cần | Chi phí CPI | Mức thay đổi |
|---|---|---|---|---|---|
| **G14a** | directory (1.000) | địa chỉ update tính trước từ trạng thái kế tiếp của FSM fabric (thanh ghi "look-ahead"), directory đọc bằng địa chỉ đã đăng ký | khoảng 4–6 / 2,9 | 0 (cùng chu kỳ) | nhỏ |
| **G17** | vòng write-back (614) và scoreboard rd/cause (92) | ghi `result` (và payload chậm khác) vào scoreboard **một chu kỳ sau** write-back; kết quả của chu kỳ đó được forward từ thanh ghi write-back như một nguồn AND-OR nữa của G12a | 9–12 (đoạn ALU -> scoreboard rời khỏi chu kỳ) / 11,8; vòng ALU -> toán hạng: +1 cell (27 -> 28 ≤ 29,5) | 0 (lệnh phụ thuộc vẫn nhận kết quả đúng chu kỳ) | trung bình (issue_read_operands, scoreboard, commit đọc kết quả) |
| **G18** | LSU (518) | (a) tra DTLB bằng **so khớp tổng** (sum-addressed: so sánh base + offset với tag mà không cần bộ cộng 32 bit), cộng địa chỉ chạy song song cho địa chỉ vật lý; (b) FIFO bypass của LSU không dùng ICG tự động (flow G9, Phụ lục A.4 của nghiên cứu 1 GHz) | (a) khoảng 6–8, (b) khoảng 1–2 / 4,7 | 0 | trung bình (MMU, DTLB) |
| **G15** | HPDcache (665) | so sánh probe-lock và phụ thuộc replay table chuyển sang **phía ghi** (ma trận khớp đăng ký, như G6); nếu không đủ: quyết định stage 1 chậm 1 chu kỳ chỉ khi miss | 3–5 / 4,9 | 0 (cách 1) / +1 chu kỳ mỗi miss: +0,3 % (cách 2) | trung bình (third-party HPDcache) |
| **G8b** | fabric (255) | probe-busy của HPDcache được đăng ký, fabric coi line là bận thêm một chu kỳ sau khi hết bận (bảo thủ) | khoảng 8 / 2,9 | chỉ khi một probe gặp line vừa hết bận (hiếm): gần 0 | nhỏ |
| **G16** | FPU chia/căn (395) | bước lặp dùng phần dư **dạng carry-save** (SRT radix-4 x 2 mỗi chu kỳ), bỏ bộ cộng truyền nhớ khỏi vòng lặp; cùng số chu kỳ | khoảng 12–15 / 11,8 | 0 | lớn (thay khối chia của FPnew). Phương án nhẹ G16b: radix-4, FDIV/FSQRT chậm gấp đôi: +0,2 % (gần 0 với mã số nguyên) |
| **G19** | ghi register file (87) | ghi register file một chu kỳ sau commit, đọc register file trong chu kỳ đó lấy từ thanh ghi ghi (forward) | 9–12 / 11,9 | 0 | trung bình (regfile, issue) |
| **G20** | perf counters (47), PMU (6) | tăng đăng ký và giá trị đọc chính xác (kỹ thuật G10) | khoảng 10–12 / 11,6 | 0 | nhỏ |
| **G21** | `ptw_pptr_q` (48) | tính địa chỉ bước walk kế tiếp sau một thanh ghi | khoảng 10 / 11,9 | +1 chu kỳ mỗi mức page walk: +0,1 % | nhỏ |
| **G13** | frontend (324) | giải mã sẵn lệnh nén khi nạp I-cache (predecode), bỏ mở rộng RVC khỏi decode | 3–4 / 1,9 | 0 | trung bình (I-cache thêm bit) |
| **G23** | LLC trong (khoảng 309) | thanh ghi ở các quyết định nội bộ của LLC (lock box, chọn way); hoặc đọc LLC sớm song song với directory để che độ trễ | cần phân tích riêng | 0 nếu che được bằng đọc song song; +1 chu kỳ mỗi miss L1 (+0,3 %) nếu không | trung bình (third-party LLC) |

Ước lượng sau kế hoạch: mọi họ có path xấu nhất có fix đủ số cell, nên **100 % của 10.000 endpoint xấu nhất** đóng được trên lý thuyết, với tổng chi phí CPI **0 %** (nếu chọn G15 cách 1, G16 dạng carry-save, G23 có che độ trễ) hoặc **dưới 1 %** (nếu dùng các phương án nhẹ). Rủi ro: (1) các path mới lộ ra sau khi cắt (path xấu thứ hai của mỗi endpoint) chưa biết; (2) 29.000 endpoint không có path chi tiết; (3) mô hình 40,4 ps mỗi cell là trung bình. Vì vậy mỗi bước phải được đo bằng DC.

Thứ tự đề xuất (lợi lớn, rủi ro thấp trước): G14a -> G17 -> G20 -> G21 -> G8b -> G13 -> G18 -> G19 -> G15 -> G23 -> G16; DC sau G14a + G17 (nhắm khoảng 1.700 endpoint của 4.801 còn lại).

## 5. 1 GHz có margin

### 5.1 1 GHz TT không margin

Ngân sách 28,9 cell, chỉ kém 600 MHz có margin 0,6 cell: **kế hoạch Mục 4 cũng đạt mục tiêu này**, với điều kiện k ≥ 1,45. Cần thư viện TT để xác nhận.

### 5.2 1 GHz TT có margin 30 % (21,4 cell)

| Vòng | Hiện tại sau option (cell) | Cách đạt 21,4 | Chi phí CPI |
|---|---:|---|---|
| ALU -> toán hạng | 27 | **tách ALU nhanh/chậm**: cộng/trừ/logic/so sánh dùng mạng bypass 1 chu kỳ (khoảng 18–20 cell); dịch, Zbb (clz, cpop), Zkn đi 2 chu kỳ | lệnh dịch/Zbb phụ thuộc +1: khoảng +0,8 % |
| next PC | khoảng 28 | dự đoán next-line (L0 BTB 1 chu kỳ) + dự đoán chính 2 chu kỳ ghi đè | dự đoán sai +1: +1,0 % (bù bằng predictor lớn hơn) |
| I-cache READ | khoảng 26 (G11f) | fetch 3 tầng (tag/data, chọn way, căn lệnh) + hàng đợi fetch | chỉ khi dự đoán sai (đã tính ở trên) |
| load -> use | khoảng 30 (G11d, G18) | load 3 chu kỳ (AGU + DTLB, tag/data, chọn way + căn byte) | **+5,2 %** |
| MUL, FPU | 12–33 | multiplier 3 tầng, FMA 4 tầng | +0,7 %, +1,0 % |
| issue (scoreboard, hazard) | khoảng 25 | tách IS1 (hazard) và IS2 (đọc regfile, chọn bypass) | đã tính trong load-use và branch |
| directory, HPDcache, fabric, LLC | 30–34 | thêm một tầng trên đường miss, đọc song song để che | +0,3 % đến +1 % |

Kết quả theo mô hình (`cpi_model.log`):

| Phương án | Tần số | CPI | Hiệu năng so với 600 MHz đóng timing |
|---|---:|---:|---:|
| B: 600 MHz có margin, kế hoạch Mục 4 | 600 MHz | 1,48 | 1,00 |
| C: 1 GHz TT có margin, pipeline khoảng 9–10 tầng, single issue | 1.000 MHz | 1,60 | **1,54** |
| D: C + predictor lớn hơn và next-line | 1.000 MHz | 1,57 | 1,57 |
| E: D + dual issue (`SuperscalarEn` của CVA6) | 1.000 MHz | 1,24 | **1,99** |

IPC giảm khoảng 8 % so với pipeline 6 tầng, nhưng hiệu năng tuyệt đối vẫn tăng; nếu yêu cầu "không giảm IPC" thì phải đi kèm dual issue (E). Đây là thay đổi kiến trúc mức trung bình (pipeline front end, LSU, issue), không còn là "thay đổi nhẹ".

### 5.3 1 GHz SS có margin 30 % (16,8 cell)

ALU riêng đã khoảng 18–21 cell nên vòng ALU -> ALU không thể là 1 chu kỳ; cần ALU 2 chu kỳ (+9,3 %) cùng pipeline khoảng 12–14 tầng. **Không khuyến nghị trên 40LP LVT**; nếu cần đạt ở SS thì phải đổi process hoặc dùng AVS/binning (nghiên cứu 1 GHz, Mục 1).

## 6. Quyết định cần bạn

1. "Không giảm performance" ở 1 GHz nghĩa là **hiệu năng tuyệt đối** (lệnh/giây, phương án C hoặc E đạt) hay **không giảm IPC** (cần E)?
2. "1 GHz có margin" là 1 GHz ở **TT với margin 30 %** (Mục 5.2) hay ở **SS** (Mục 5.3, không khuyến nghị)?
3. Cho chạy **một lần DC tp2 với cấu hình tối ưu** trước khi làm tiếp, để có số đo và path của 29.000 endpoint còn thiếu dữ liệu.
4. Bắt đầu Mục 4 theo thứ tự đề xuất với **G14a và G17** (plan riêng từng option), hay chọn thứ tự khác.
5. Với G15, G16, G23: chọn phương án không tốn chu kỳ (công sức lớn hơn, sửa khối third-party) hay phương án nhẹ (dưới 1 % CPI tổng).

## Phụ lục. Ghi chú kiểm tra

- Path từ cổng reset `i_rst_n_cluster` vào thanh ghi của directory có slack dương (+0,19 ns, 8 cell): đó là path duy nhất được báo cáo cho 892 thanh ghi không vi phạm, không phải nguyên nhân vi phạm (đã kiểm bằng `paths_by_end.py tp2 u_vlsit_riscv_sharer_directory 1 i_rst_n_cluster`).
- `margin30_coverage_v2.py` cộng mức lợi của S2/G2/G4 cho path đi qua đầu ra của FPU, AES hay bộ nhân bằng số cell sau đầu ra khối đó; lần đầu tôi chỉ xét startpoint và bỏ sót path `alu_valid_q` -> khối AES -> scoreboard, nay đã sửa (con số ở Mục 14 của báo cáo timing và RV32 HDS Mục 8.4.17 đã cập nhật: 52,0 %).
- `deficit.py` dùng mức lợi lớn nhất của họ cho mọi endpoint (lạc quan hơn mô hình theo tỷ lệ): 4.060 so với 4.801 endpoint còn vi phạm.

