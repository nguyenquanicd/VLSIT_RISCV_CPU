# Báo cáo lỗi thống nhất: các bug đã sửa của cluster RV32 hai hart

| Mục | Giá trị |
|---|---|
| Ngày lập | 2027-01-01 |
| Trạng thái mã nguồn | nhánh `main`, commit `ffe193e` |
| Phạm vi | 41 bug của đợt kiểm chứng `rv32_dual` (BUG-001 đến BUG-041) và 17 lỗi RTL được sửa ngoài đợt này (phần 8) |
| Người viết | AI agent Claude Opus 5.6 (claude-opus-5-6); chưa có kỹ sư rà soát báo cáo này |
| Nguồn | `bug_report.md`, `bug_fix/*/fix_plan.md`, đặc tả 32-bit và 64-bit, diff của các commit sửa |

`bug_report.md` (tiếng Anh) vẫn là hồ sơ gốc: quyết định của chủ dự án và danh sách đầy đủ các lần chạy nằm ở đó. Báo cáo này giải thích nguyên nhân và cách sửa.

## 1. Cách đọc

**Viết tắt đường dẫn**

| Viết tắt | Thư mục |
|---|---|
| `CVA6/` | `rtl/common/modified/cva6/core/` |
| `HPD/` | `rtl/common/modified/hpdcache/rtl/src/` |
| `COH/` | `rtl/common/vlsit/coherence/` |
| `PIPE/` | `rtl/pipe_profile/common/modified/cva6/core/` |
| `V/` | `verification/rv32_dual/` |

**Số dòng.** Dòng ở mục "Nguyên nhân" thuộc mã trước khi sửa. Dòng ở mục "Cách sửa" thuộc commit `ffe193e`.

**Thuật ngữ**

- *Hart*: một luồng lệnh phần cứng; ở đây mỗi lõi là một hart.
- *M, E, S, I*: trạng thái của một dòng cache. M là bản duy nhất đã sửa, E là bản duy nhất chưa sửa, S là bản dùng chung, I là không có.
- *Grant*: quyền giữ dòng cache mà khối coherence cấp. *Probe*: yêu cầu khối coherence gửi tới một cache để hạ hoặc thu hồi quyền.
- *P0, P1, P2*: ba giá trị của `PARA_TIMING_PROFILE`. *Bản pipe*: bản RTL có thêm tầng pipeline trong `rtl/pipe_profile`.
- *Commit* trong phần mô tả lõi: bước lệnh hoàn tất và đổi trạng thái kiến trúc.

## 2. Tổng hợp

### 2.1 Số lượng

| Nhóm | Số bug | Critical | High | Medium | Low |
|---|---:|---:|---:|---:|---:|
| RTL | 22 | 3 | 4 | 11 | 4 |
| Công cụ, filelist | 2 | 0 | 0 | 1 | 1 |
| Đặc tả, waiver | 2 | 0 | 0 | 1 | 1 |
| Testbench | 15 | 0 | 0 | 1 | 14 |
| **Tổng** | **41** | **3** | **4** | **14** | **20** |

Cả 41 bug đã đóng.

### 2.2 Danh sách

| Bug | Mức | Nhóm | Lỗi | Cách sửa | Commit |
|---|---|---|---|---|---|
| BUG-001 | Low | Testbench | BFM dùng `pc` trước khi khai báo | Dời phép gán xuống sau khai báo | `08d939f` |
| BUG-002 | Medium | Công cụ | 24 chỗ dùng tín hiệu trước khai báo, Verilator 5.055 dừng build | Dời 11 khai báo trong 9 file | `cee7838` |
| BUG-003 | Low | Testbench | Script báo sai là RTL nhận cấu hình cấm | Đọc thông báo lỗi, không chỉ mã thoát | `08d939f` |
| BUG-004 | Medium | Đặc tả | Lint `-Wall` không sạch vì chưa định nghĩa bộ cảnh báo | Chốt `-Wall -Wno-style`, thêm 12 waiver có lý do | `08d939f` |
| BUG-005 | Low | Đặc tả | Bảng lý do waiver lệch file, thiếu hồ sơ duyệt | Sửa bảng, kiểm lại từng waiver | `08d939f`, `bdccab3` |
| BUG-006 | Low | RTL | Hai bản `coherence_fix` cũng dùng tín hiệu trước khai báo | Dời một dòng trong mỗi file | `40fb0bc` |
| BUG-007 | Low | Công cụ | Luồng `coherence_fix` không dựng được | Đóng băng 8 file đúng phiên bản | `40fb0bc` |
| BUG-008 | High | RTL | Load miss xin quyền M | Xóa cờ độc quyền ở nhánh load | `c9a36f2` |
| BUG-009 | Medium | RTL | Load bị lỗi bus báo cause 19 | Đổi sang cause 5 | `c9a36f2` |
| BUG-010 | High | RTL | Store uncached bị lỗi bus mà không có trap | Store chờ phản hồi rồi mới hoàn tất | `c9a36f2` |
| BUG-011 | Low | Testbench | Luật kiểm AXI sai với atomic uncached | Tách cửa sổ kiểm, thêm kênh R cho atomic | `08d939f` |
| BUG-012 | Low | Testbench | Dòng dữ liệu cần kiểm không nằm trong bản dump | Thêm vùng dump | `08d939f` |
| BUG-013 | Low | Testbench | Giới hạn số sự kiện FP tính thiếu | Đếm cả lệnh chuyển toán hạng | `08d939f` |
| BUG-014 | Low | Testbench | Vòng chờ ngắt đọc sai địa chỉ | Dùng thanh ghi không bị ghi đè | `08d939f` |
| BUG-015 | Low | Testbench | Bộ chấm gộp trap của nhiều vị trí | Lọc theo địa chỉ lệnh | `08d939f` |
| BUG-016 | Low | Testbench | Cửa sổ đếm chứa một store miss khác | Dời store ra sau lúc chụp bộ đếm | `08d939f` |
| BUG-017 | Low | Testbench | Bộ đếm 11 được kiểm nhưng không được đọc | Đọc đủ 12 bộ đếm | `08d939f` |
| BUG-018 | Low | Testbench | Test giữ bộ nhớ làm hart 1 thiếu lệnh | Nạp sẵn cache của hart 1 | `08d939f` |
| BUG-019 | Medium | Testbench | Test lỗi ghi LLC dựa vào hart bị chặn | Hart 1 điều khiển, một gốc thời gian | `08d939f` |
| BUG-020 | Low | Testbench | Cờ của test MMU nằm ngoài trang đã ánh xạ | Đặt cờ trong trang | `08d939f` |
| BUG-021 | Critical | RTL | Hai hart cùng ghi một dòng S thì treo | Cho probe qua khi miss chưa có grant | `c9a36f2` |
| BUG-022 | Low | Testbench | TC-09 không còn tạo tình huống chờ | Thêm 8 NOP | `b82c9af` |
| BUG-023 | Medium | RTL | `hpmcounter3h` luôn đọc 0 | Sửa phép so sánh và chỉ số | `bdaadee` |
| BUG-024 | Medium | RTL | 12 mã lệnh crypto RV64 chạy trên RV32 | Thêm điều kiện XLEN = 64 | `c9181ff` |
| BUG-025 | Medium | RTL | AMO trả giá trị cũ sai thứ tự byte khi MBE = 1 | MBE chỉ đọc, bằng 0 | `c9181ff` |
| BUG-026 | Low | RTL | `pmpaddr` NAPOT 8 byte đọc về thành 16 byte | Trả bit đã lưu | `c9181ff` |
| BUG-027 | Medium | RTL | `ebreak` vào Debug Mode vẫn ghi đè `mepc` | Tách hai điều kiện | `c9181ff` |
| BUG-028 | Low | RTL | Assertion dừng mô phỏng khi chạy từng bước qua store | Assertion kiểm việc mất store | `c9181ff`, `0530212` |
| BUG-029 | Medium | RTL | Chạy từng bước qua lệnh gây trap thì dừng muộn | Trap cũng kết thúc bước | `c9181ff` |
| BUG-030 | Critical | RTL | Load dữ liệu của chính mình bị access fault | Cấp E thay cho M cũ | `c9181ff` |
| BUG-031 | Medium | RTL | TLB hit bỏ qua việc xóa MXR | Kiểm quyền đọc cả khi hit | `c9181ff` |
| BUG-032 | Low | Testbench | BFM cắt kịch bản dài hơn 255 lệnh | 1024 mục, quá thì dừng có báo | `bdccab3` |
| BUG-033 | Medium | RTL | Chạy từng bước qua `mret`/`sret` cho `dpc` sai | Dùng `mret`, `sret` thay cho `eret_o` | `c9181ff` |
| BUG-034 | Critical | RTL | FENCE.I không bao giờ xong | Arbiter chọn lại khi bên giữ quyền rút yêu cầu | `c9181ff` |
| BUG-035 | Low | Testbench | Assertion báo sai khi vào Debug Mode bằng phần mềm | Test khai báo số lần vào | `f0fe55c` |
| BUG-036 | Medium | RTL | 53 cảnh báo lint từ khối trigger | Một nguồn gán cho mỗi biến, ép kiểu rõ | `746a9a3` |
| BUG-037 | High | RTL | Vẫn nhận ngắt sau khi đã tắt | Flush khi ghi CSR ngắt | `746a9a3` |
| BUG-038 | Medium | RTL | Ngắt đánh thức WFI đến muộn 9 lệnh | Flush ở WFI, ngừng giải mã khi ngủ | `746a9a3` |
| BUG-039 | Medium | RTL | FS không thành Dirty khi chỉ cờ FP đổi | Tính cả việc ghi cờ | `746a9a3` |
| BUG-040 | Low | RTL | Ghi `minstret` làm `minstreth` tăng theo | Phép ghi thay cho phép tăng | `746a9a3` |
| BUG-041 | High | RTL | Trigger load/store báo sai lệnh hoặc mất | So sánh ở đầu ra của LSU | `746a9a3` |

### 2.3 Các bug liên quan nhau

Năm bug xuất hiện hoặc lộ ra vì một lần sửa trước đó:

| Thay đổi trước | Bug kéo theo | Quan hệ |
|---|---|---|
| BUG-008 | BUG-021 | Lỗi có sẵn. Trước đó load luôn lấy M nên hai hart hiếm khi cùng giữ S. Sửa BUG-008 làm tình huống này thường xuyên |
| BUG-008 | BUG-030 | Lỗi có sẵn trong khối coherence. Trước đó load xin M nên nhận M là hợp lệ. Sau khi sửa, load từ chối M và thành lỗi |
| Bản sửa BUG-001b cũ (`47b76b3`) | BUG-034 | Lỗi mới do bản sửa đó tạo ra |
| BUG-010 | BUG-022 | Thời điểm hoàn tất store đổi, test cũ mất tác dụng |
| Thêm trigger (`301d159`) | BUG-036 | Mã mới chưa sạch lint |

Bài học: khi sửa logic coherence hoặc arbiter, cần chạy cả các test đẩy dòng cache rồi đọc lại, hai hart cùng ghi, và FENCE.I khi còn miss. Các test này nay đã nằm trong bộ hồi quy.

## 3. Nhóm coherence và cache

### BUG-008: load miss xin quyền M

**Triệu chứng.** CBO.CLEAN và CBO.FLUSH trên dòng mà hai hart chỉ đọc vẫn ghi dữ liệu ra bộ nhớ ngoài.

**Nguyên nhân.** Cờ `st2_mshr_alloc_exclusive_o` mặc định giữ giá trị của thanh ghi (`HPD/hpdcache_ctrl_pe.sv:380`). Nhánh load miss chỉ đặt cờ lên 1 cho AMO mà không bao giờ đặt về 0. Sau một store miss, cờ giữ mức 1, nên mọi load miss sau đó cũng xin quyền độc nhất. Dòng nhận về ở trạng thái M và bản của hart kia bị thu hồi.

**Cách sửa.** Thêm một dòng ở `HPD/hpdcache_ctrl_pe.sv:934`:

```systemverilog
st2_mshr_alloc_dirty_o     = 1'b0;
st2_mshr_alloc_exclusive_o = 1'b0;   // thêm
if (st1_req_is_amo_i) begin          // AMO vẫn đặt lại lên 1 như cũ
```

**Vì sao đúng.** Mỗi lần cấp phát miss phải tự quyết định đủ các thuộc tính của nó. Cờ `dirty` ngay bên cạnh đã làm như vậy. Đường AMO và store không đổi.

**Tác động phụ.** Các trạng thái E và S xuất hiện nhiều hơn hẳn. Điều này làm lộ BUG-021 và BUG-030.

**Bằng chứng.** `t_rv32d_cbo_matrix` từ FAIL (`20261223_full_p0`) thành PASS (`20261223_bug008_after`). Số lần ghi ra ngoài giảm từ 7 xuống 5.

### BUG-021: hai hart cùng ghi một dòng dùng chung thì treo

**Triệu chứng.** Cả hai hart ngừng hoàn tất lệnh quanh chu kỳ 43800, không còn giao dịch AXI. Với 12 seed: 7 seed treo ở P0, 6 ở P1, 9 ở P2.

**Nguyên nhân.** Một vòng chờ khép kín:

1. Hai hart cùng giữ dòng ở S và cùng ghi. Cả hai cache xin quyền M.
2. Khối coherence nhận yêu cầu của hart 1 và gửi probe tới hart 0.
3. Hart 0 có miss đang chờ trên chính dòng đó, nên trả lời "bận" (`HPD/hpdcache_miss_handler.sv:678`).
4. Khối coherence chưa nhận yêu cầu của hart 0 khi giao dịch của hart 1 chưa xong. Hart 0 không có grant, hart 1 không có trả lời probe.

Mã cũ đã có ngoại lệ cho probe đi qua khi miss chưa có grant, nhưng chỉ cho trường hợp AMO nâng quyền.

**Cách sửa.** Bỏ giới hạn đó ở `HPD/hpdcache_miss_handler.sv:680`:

```systemverilog
// trước
!(mshr_alloc_probe_shared_q && (probe_check_nline_i == mshr_alloc_nline_q) &&
// sau
!(  (probe_check_nline_i == mshr_alloc_nline_q) &&
    (miss_req_fsm_q inside {MISS_REQ_OWN_REQ, MISS_REQ_OWN_WAIT}))
```

**Vì sao đúng.** Khi chưa có grant, cache chưa sở hữu gì trên dòng này nên không có gì phải giữ. Trả lời probe ngay là an toàn và phá vòng chờ. Tín hiệu `probe_upgrade_pending_o` vẫn chỉ dành cho AMO, vì miss thường chỉ có tag của dòng sắp bị thay và probe phải thấy trạng thái I.

**Phương án đã loại.** Hoàn tác BUG-008: chỉ che lỗi, load lại lấy M.

**Giới hạn.** Lập luận "probe không thể đến sau grant" dựa trên đọc mã, chưa có assertion chứng minh.

**Bằng chứng.** `t_rv32d_mesi_random_litmus` ở P1: FAIL (`20261223_bug008_after_p1`) thành PASS (`20261223_bug021_r3_p1_a1`). 24 seed trên mỗi profile: 72/72 PASS.

### BUG-030: load dữ liệu của chính mình bị access fault

**Triệu chứng.** Hart ghi một dòng, dòng bị đẩy khỏi L1, hart đọc lại thì nhận trap cause 5 trên bộ nhớ bình thường. Không có lỗi nào trên bus.

**Nguyên nhân.** Khi L1 đẩy một dòng M, thư mục coherence vẫn ghi hart đó là chủ ở M (đặc tả cho phép ghi nhận cũ kiểu này). Khi hart đọc lại, khối coherence chép nguyên trạng thái cũ vào grant (`COH/m_vlsit_riscv_coh_fabric.sv:1238`). Load chỉ chấp nhận S hoặc E, nên miss handler coi M là lỗi và báo access fault.

**Cách sửa.** Ở `COH/m_vlsit_riscv_coh_fabric.sv:1238`, M đã ghi được đổi thành E:

```systemverilog
reg_ctx_gnt_state[...] <=
  (w_dir_lookup_state[bank_idx] == 2'(LPARA_MESI_M)) ? 2'(LPARA_MESI_E)
                                                     : w_dir_lookup_state[bank_idx];
```

**Vì sao đúng.** Hart đang xin load miss nghĩa là nó không còn giữ dòng. Bản M đã được ghi về LLC, nên LLC có dữ liệu mới nhất và không hart nào khác giữ dòng. Đó đúng là điều kiện của E.

**Phương án đã loại.**
- Cho miss handler nhận M: dòng sạch sẽ bị đánh dấu là đã sửa và sinh thêm một lần ghi về.
- Hoàn tác BUG-008: load lại lấy M.

**Phạm vi.** Sửa cả bản chung và bản pipe. Lỗi có trên `main` từ `c9a36f2` đến `c9181ff`.

**Bằng chứng.** `t_rv32d_evicted_owner` (test mới, tái hiện tối giản): FAIL với 20 grant bị từ chối (`20261224_covF_p0_a1`), PASS sau sửa (`20261225_bug030_p0_a1`).

### BUG-034: FENCE.I không bao giờ hoàn tất

**Triệu chứng.** FENCE.I khi còn miss đang chạy và có load trẻ hơn phía sau thì hart dừng vĩnh viễn. Chỉ reset mới thoát.

**Nguyên nhân.** Bộ phân xử cổng của HPDcache (`HPD/common/hpdcache_fxarb.sv`) lưu quyền đã cấp khi cache chưa sẵn sàng:

1. Load trẻ hơn chờ ở cổng 1 và giữ quyền đã lưu.
2. FENCE.I che yêu cầu của load đó.
3. Bản sửa BUG-001b cũ tính `gnt_o = wait_q ? (gnt_q & req_i) : gnt`, nên quyền ra bằng 0.
4. `ready_i` chỉ lên khi có yêu cầu được cấp quyền. Vì vậy `wait_q` không bao giờ xóa, và yêu cầu của FENCE.I ở cổng 3 không được cấp.

**Cách sửa.** Arbiter chỉ giữ quyền khi bên giữ còn yêu cầu (`HPD/common/hpdcache_fxarb.sv:65` đến `:79`):

```systemverilog
assign hold  = wait_q & (|(gnt_q & req_i));
assign gnt_o = hold ? gnt_q : gnt;          // hết giữ thì chọn lại ngay trong chu kỳ này
...
wait_q <= ~ready_i & (|req_i);
if (!ready_i && !hold && (|req_i)) gnt_q <= gnt;
```

**Vì sao đúng.** Hai tính chất phải cùng đúng: chỉ cấp cho bên đang yêu cầu (BUG-001b), và luôn có một bên được cấp khi có yêu cầu (BUG-034). Chứng minh hình thức cho riêng arbiter, với 2, 3 và 5 cổng:

| Tính chất | Bản gốc | Sau BUG-001b | Hiện tại |
|---|---|---|---|
| Chỉ cấp cho bên đang yêu cầu | sai | đúng | đúng |
| Có yêu cầu thì có bên được cấp | đúng | sai | đúng |
| Nhiều nhất một bên được cấp | đúng | đúng | đúng |

**Tác động phụ.** Thêm một cổng OR trên đường cấp quyền của mọi truy cập L1; timing chưa đo. Bên giữ nguyên yêu cầu không thấy khác biệt.

**Bằng chứng.** `t_rv32d_cvl_fencei_younger_load`, `t_rv32d_cvl_fencei_storm`, `t_rv32d_cvl_probe_race`: FAIL (`20261226_cvl_p0_a1`) thành PASS (`20261226_bug034_p0_a1`).

## 4. Nhóm lỗi bus, MMU và PMP

### BUG-009: load bị lỗi bus báo sai cause

**Triệu chứng.** `mcause` = 19 (hardware error); `mepc` và `mtval` đúng.

**Nguyên nhân.** `CVA6/load_unit.sv:500` và `:511` chọn `HARDWARE_ERROR` cho mọi `data_error`. Mã gốc CVA6 cũng như vậy.

**Cách sửa.** Hai chỗ đổi thành `riscv::LD_ACCESS_FAULT` (`CVA6/load_unit.sv:550` và `:561`). Cause 5 theo câu trả lời Q-G0-06 của chủ dự án, vì đặc tả không nêu số.

**Tác động phụ.** Lỗi cache không sửa được trên một load cũng báo cause 5, do dùng chung tín hiệu.

**Bằng chứng.** `t_rv32d_mmio_error`, `t_rv32d_region_routing`: FAIL (`20261223_full_p0`) thành PASS (`20261223_bug010_after_p0_a1`).

### BUG-010: store uncached bị lỗi mà không có trap

**Triệu chứng.** Store tới MMIO hoặc địa chỉ không ánh xạ nhận DECERR nhưng phần mềm không biết.

**Nguyên nhân.** Có hai lớp:

1. Store thường được gửi với `need_rsp = 0`, nên `hpdcache_uncached.sv` bỏ lỗi ghi.
2. Dù lỗi có quay về, store đã hoàn tất từ trước. Trap chính xác không còn lệnh để gắn vào.

**Cách sửa.** Store uncached chỉ hoàn tất sau khi có phản hồi. Ba file phối hợp:

| File | Thay đổi |
|---|---|
| `CVA6/store_buffer.sv:105` | FSM mới. Store nằm lại hàng đợi suy đoán cho đến khi có phản hồi |
| `CVA6/commit_stage.sv:246` | Nhận ra store uncached ở đầu hàng commit, chờ store cũ xong rồi mới gửi |
| `CVA6/cache_subsystem/cva6_hpdcache_if_adapter.sv:287` | Yêu cầu phản hồi cho store uncached và chuyển lỗi về |

Các trạng thái của FSM:

| Trạng thái | Ý nghĩa | Rời khi |
|---|---|---|
| `UC_IDLE` | Không có store uncached | Commit đưa store ra |
| `UC_REQ` | Đang gửi yêu cầu | Cache nhận |
| `UC_WAIT` | Chờ phản hồi | Phản hồi tốt thì sang `UC_OK`, lỗi thì sang `UC_ERR` |
| `UC_OK` | Cho phép commit | Store hoàn tất |
| `UC_ERR` | Commit phát trap cause 7 | Pipeline flush |

Khi có lỗi, `CVA6/commit_stage.sv:670` tạo ngoại lệ `ST_ACCESS_FAULT` với `mtval` là địa chỉ ảo.

**Vì sao đúng.** Trap chính xác đòi hỏi lệnh gây lỗi chưa hoàn tất. Giữ store ở đầu hàng commit bảo đảm điều đó. Một store đã gửi đi không được flush trước khi có phản hồi, nếu không thiết bị có thể nhận hai lần ghi; điều này được khóa ở `CVA6/commit_stage.sv:669` và kiểm bằng assertion `uc_store_not_flushed`.

**Phương án đã loại.** Báo lỗi qua thanh ghi lỗi và `o_int_fault` (không chính xác), hoặc chỉ ghi vào tài liệu.

**Tác động phụ.**
- Mỗi store MMIO giữ hart đến khi có phản hồi. Chương trình thử nặng chậm thêm 2,3 %.
- Thiết bị không trả lời sẽ làm hart dừng ở store đó.
- Store thường vào cache không đổi. Nếu lần nạp dòng của nó bị lỗi thì hart vẫn không được báo; đặc tả chưa định nghĩa trường hợp này.

**Bằng chứng.** `t_rv32d_mmio_error`, `t_rv32d_region_routing`: FAIL (`20261223_bug021_r3_p0_a1`) thành PASS (`20261223_bug010_after_p0_a1`). Chương trình thử 7 lỗi store kèm ngắt: 36/36 PASS.

### BUG-026: `pmpaddr` NAPOT 8 byte đọc về thành 16 byte

**Triệu chứng.** Ghi 0x20010404, đọc 0x20010405. Phần bảo vệ vẫn dùng đúng 8 byte.

**Nguyên nhân.** `CVA6/csr_regfile.sv:1016` đến `:1022` ép bit 0 bằng 1 khi đọc ở chế độ NA4 và NAPOT. Đặc tả chỉ yêu cầu các bit G-2:0 bằng 1 khi G ≥ 2. Ở đây G = 1, nên không có bit nào như vậy.

**Cách sửa.** Trả nguyên giá trị đã lưu (`CVA6/csr_regfile.sv:1030`). Chế độ TOR và OFF không đổi.

**Tác động phụ.** Không có. Trước đây phần mềm đọc rồi ghi lại sẽ vô tình nhân đôi vùng bảo vệ.

**Bằng chứng.** `t_rv32d_swp_csr`: FAIL (`20261225_bug024_before2_p0_a1`) thành PASS (`20261225_bug024r_p0_a1`).

### BUG-031: trang chỉ thực thi vẫn đọc được sau khi xóa MXR

**Triệu chứng.** U-mode đọc trang execute-only khi MXR = 0 mà vẫn nhận dữ liệu, thay vì cause 13.

**Nguyên nhân.** Quyền đọc (R, hoặc X khi MXR = 1) chỉ được kiểm lúc duyệt bảng trang. Khi TLB hit, `CVA6/cva6_mmu/cva6_mmu.sv:670` chỉ kiểm U/SUM. Trang được nạp lúc MXR = 1 vì thế vẫn đọc được sau khi MXR bị xóa.

**Cách sửa.** Lặp lại phép kiểm đó khi hit (`CVA6/cva6_mmu/cva6_mmu.sv:565` và `:675`):

```systemverilog
load_access_ok = (dtlb_pte_q.r && !(CVA6Cfg.RVH && hlvx_inst_q)) ||
                 (dtlb_pte_q.x && (mxr_i || ...));
...
end else if (daccess_err || canonical_addr_check || (en_ld_st_translation_i && !load_access_ok))
```

**Vì sao đúng.** MXR có hiệu lực ngay, không cần SFENCE.VMA, nên phải tính tại lúc truy cập. PTE lưu trong TLB có sẵn bit R và X. Store đã kiểm W và D khi hit nên không có lỗi tương tự.

**Tác động phụ.** Thêm một điều kiện trên đường ngoại lệ của load; timing chưa đo.

**Bằng chứng.** `t_rv32d_swp_mmu`: FAIL trên bản thử chỉ có bản sửa BUG-030, PASS sau sửa (`20261225_bug030_p0_a1`).

## 5. Nhóm CSR, bộ giải mã và ngắt

### BUG-023: `hpmcounter3h` luôn đọc 0

**Triệu chứng.** Ghi 0xA0000003 vào `mhpmcounter3h`; đọc lại đúng ở đó nhưng `hpmcounter3h` trả 0.

**Nguyên nhân.** Hai lỗi trong `CVA6/perf_counters.sv`: dòng 211 dùng `>` thay vì `>=` nên địa chỉ đầu tiên 0xC83 không khớp nhánh nào, và dòng 213 trừ nhầm gốc của dải `mhpmcounter` nên chỉ số vượt khỏi mảng 6 phần tử.

**Cách sửa.**

```systemverilog
// :211   addr_i >  CSR_HPM_COUNTER_3H   ->  addr_i >= CSR_HPM_COUNTER_3H
// :213   addr_i - CSR_MHPM_COUNTER_3H+1 ->  addr_i - CSR_HPM_COUNTER_3H+1
```

**Vì sao đúng.** Các dải còn lại trong cùng file đã dùng đúng dạng này. Lỗi thứ hai bị che vì Verilator bỏ các bit cao của chỉ số; công cụ khác có thể trả X.

**Phạm vi.** Bản chung và bản pipe. Bản 64-bit không có CSR nửa cao nên không bị ảnh hưởng.

**Bằng chứng.** `t_rv32d_counters_pmu` (đã thêm phép đọc này): FAIL (`20261224_bug023_before_p0`) thành PASS (`20261224_bug023_after_p0`).

### BUG-024: lệnh crypto của RV64 chạy trên RV32

**Triệu chứng.** 12 mã lệnh `aes64*` và `sha512*` ghi kết quả thay vì trap illegal instruction.

**Nguyên nhân.** 11 nhánh trong `CVA6/decoder.sv` (từ dòng 913 đến 1221) chỉ kiểm `CVA6Cfg.ZKN`.

**Cách sửa.** Cả 11 nhánh đổi thành `CVA6Cfg.ZKN && CVA6Cfg.IS_XLEN64`. Trên RV32 lệnh rơi xuống nhánh illegal sẵn có.

**Tác động phụ.** Không có trên RV64, vì điều kiện mới luôn đúng ở đó.

**Bằng chứng.** `t_rv32d_swp_illegal`: FAIL (`20261225_bug024_before2_p0_a3`) thành PASS (`20261225_bug024r_p0_a1`).

**Còn mở.** Chiều ngược lại, `aes32*` chạy trên RV64, được thấy khi đọc mã. Chưa mô phỏng và chưa sửa.

### BUG-025: AMO sai thứ tự byte ở chế độ big-endian

**Triệu chứng.** Với MBE = 1, `amoadd.w rd, zero` trả 0x44332211 thay vì 0x11223344.

**Nguyên nhân.** `CVA6/store_unit.sv:298` đảo byte toán hạng của AMO, nhưng đường kết quả ở `CVA6/commit_stage.sv:341` thì không. Cache còn tính toán trên số đã đảo, nên phép cộng có nhớ và phép so sánh cũng sai.

**Cách sửa.** Không hỗ trợ big-endian: MBE luôn bằng 0 khi ghi `mstatus` (`CVA6/csr_regfile.sv:1692`) và `mstatush` (`CVA6/csr_regfile.sv:1702`).

**Vì sao chọn cách này.** Đặc tả RISC-V cho phép MBE chỉ đọc, và đặc tả cluster không yêu cầu big-endian. Sửa AMO cho đúng cần đổi đường AMO trong HPDcache, lớn hơn nhiều.

**Tác động phụ.** Load và store big-endian trước đây chạy được, nay không còn. Đây là thay đổi hành vi có chủ ý, chủ dự án đã duyệt. Phép kiểm CK-SCS-08 được đổi theo: nay nó chờ MBE = 0.

**Bằng chứng.** `t_rv32d_swp_csr`: FAIL (`20261225_bug024_before2_p0_a1`) thành PASS (`20261225_bug024r_p0_a1`).

### BUG-037: vẫn nhận ngắt sau khi đã tắt

**Triệu chứng.** Lệnh ngay sau `csrc mie` hoặc `csrc mip` vẫn trap bằng ngắt vừa bị tắt. 4 trong 8 trường hợp thử bị lỗi.

**Nguyên nhân.** Bộ giải mã gắn ngắt vào lệnh lúc giải mã. Khi lệnh ghi CSR hoàn tất, các lệnh phía sau đã được giải mã với trạng thái ngắt cũ. Các mục ghi này trong `CVA6/csr_regfile.sv` không yêu cầu flush.

**Cách sửa.** Thêm `flush_o = 1'b1` vào 11 mục ghi: `mie`, `mip`, `mideleg`, `sie`, `sip`, và `vsie`, `vsip`, `hie`, `hip`, `hvip`, `hideleg`. Ví dụ `CVA6/csr_regfile.sv:1760` (`mie`) và `CVA6/csr_regfile.sv:1823` (`mip`).

**Vì sao đúng.** Flush buộc các lệnh phía sau được nạp và giải mã lại với giá trị mới. Bật và tắt ngắt đều có hiệu lực đúng ở lệnh kế tiếp. Các CSR khác có tác dụng phụ cũng dùng cơ chế này.

**Tác động phụ.** Mỗi lần ghi các CSR này tốn một lần nạp lại pipeline.

**Bằng chứng.** `t_rv32d_csr_irq_order`, CK-CIO-01 đến -03: FAIL (`20270101_old_rtl_p0_r2`), PASS trên P0, P1, P2.

### BUG-038: ngắt đánh thức WFI đến muộn

**Triệu chứng.** `mepc` lệch 36 byte, tức 9 lệnh sau WFI đã chạy trước khi ngắt được nhận.

**Nguyên nhân.** Các lệnh sau WFI đã được giải mã trước khi hart ngủ, lúc chưa có ngắt. Khi hart thức, chúng hoàn tất hết rồi ngắt mới tới bước commit.

**Cách sửa.** Hai phần:

1. Flush khi WFI hoàn tất (`CVA6/csr_regfile.sv:1097`), bỏ các lệnh đã giải mã sớm.
2. Không đưa lệnh vào bộ giải mã khi hart đang ngủ (`CVA6/cva6.sv:886`):

```systemverilog
assign fetch_valid_id    = halt_csr_ctrl ? '0 : fetch_valid_if_id;
assign fetch_ready_id_if = halt_csr_ctrl ? '0 : fetch_ready_id;
```

**Vì sao cần cả hai.** Chỉ flush thì lệnh sau WFI được nạp lại và giải mã ngay trong lúc ngủ, vẫn không mang ngắt. Chặn cả `valid` và `ready` giữ lệnh ở hàng nạp cho đến khi hart thức; lúc đó lệnh đầu tiên mang ngắt và `mepc` = `pc` + 4.

**Tác động phụ.** WFI tốn thêm một lần nạp lại pipeline.

**Bằng chứng.** CK-CIO-04 của `t_rv32d_csr_irq_order`: FAIL (`20270101_old_rtl_p0_r2`), PASS trên P0, P1, P2.

### BUG-039: FS không thành Dirty khi chỉ có cờ FP đổi

**Triệu chứng.** `fcvt.w.s` bật cờ NX nhưng `mstatus.FS` vẫn là Clean.

**Nguyên nhân.** FS chỉ thành Dirty khi ghi thanh ghi F hoặc ghi CSR của FP (`CVA6/csr_regfile.sv:2089`). Lệnh FP có kết quả số nguyên chỉ ghi cờ, qua `csr_write_fflags_i`, và bị bỏ sót.

**Cách sửa.** Thêm điều kiện ở `CVA6/csr_regfile.sv:2112`:

```systemverilog
if (CVA6Cfg.FpPresent && (dirty_fp_state_csr || dirty_fp_state_i ||
    (csr_write_fflags_i && (|csr_wdata_i[4:0])))) begin
```

**Vì sao đúng.** `fcsr` là một phần trạng thái FP. Điều kiện "cờ khác 0" tránh đánh dấu Dirty khi lệnh không bật cờ nào. Trước khi sửa, hệ điều hành chỉ lưu trạng thái khi FS là Dirty sẽ mất cờ lúc chuyển tiến trình.

**Bằng chứng.** CK-CIO-06 của `t_rv32d_csr_irq_order`: FAIL (`20270101_old_rtl_p0_r2`), PASS trên P0, P1, P2.

### BUG-040: ghi `minstret` làm `minstreth` tăng

**Triệu chứng.** `minstret` đang là 0xFFFFFFFF. Ghi vào nó xong thì `minstreth` = 1 thay vì 0.

**Nguyên nhân.** Bộ đếm 64 bit được cộng 1 trước, rồi phép ghi mới thay 32 bit (`CVA6/csr_regfile.sv:1849`). Phần nhớ của phép cộng ở lại nửa kia.

**Cách sửa.** Phép ghi bắt đầu từ giá trị chưa tăng (`CVA6/csr_regfile.sv:1864`):

```systemverilog
riscv::CSR_MINSTRET: begin
  instret_d = instret_q;                    // thêm: bỏ phép tăng của lệnh này
  instret_d[CVA6Cfg.XLEN-1:0] = csr_wdata;
end
```

`minstreth` làm tương tự. Trong bản pipe, hai bộ đếm tách tầng G10 và G20 từng cố ý bắt chước hành vi cũ bằng số hạng `k`; số hạng này được bỏ.

**Vì sao đúng.** Theo Zicsr, phép ghi bộ đếm thay cho phép tăng của chính lệnh ghi.

**Tác động phụ.** Ba giá trị chờ đợi của test pipe `CNT-RW` mô tả hành vi cũ nên được đổi theo đặc tả.

**Bằng chứng.** CK-CIO-07 của `t_rv32d_csr_irq_order`: FAIL (`20270101_old_rtl_p0_r2`), PASS trên P0, P1, P2. Phép so sánh bóng của G10 và G20: 0 sai khác.

## 6. Nhóm debug và trigger

### BUG-027: `ebreak` vào Debug Mode vẫn ghi đè CSR trap

**Triệu chứng.** Với `dcsr.ebreakm` = 1, sau `ebreak` thì `mepc`, `mcause`, `mtval` bị ghi. Breakpoint đặt trong trình xử lý trap sẽ phá trạng thái của nó.

**Nguyên nhân.** Nhánh nhận trap trong `CVA6/csr_regfile.sv` chạy với mọi ngoại lệ ngoài Debug Mode, kể cả breakpoint mà đoạn mã phía sau chuyển thành vào Debug Mode.

**Cách sửa.** Tách hai khái niệm thành tín hiệu riêng (`CVA6/csr_regfile.sv:2168` đến `:2181`):

- `ebreak_to_debug`: đây là breakpoint và `ebreakm`, `ebreaks` hoặc `ebreaku` của mức đặc quyền hiện tại bằng 1.
- `trap_taken`: có ngoại lệ, không phải `ebreak_to_debug`, và không phải yêu cầu debug.

Chỉ `trap_taken` mới ghi CSR trap.

**Vì sao đúng.** Đặc tả debug quy định vào Debug Mode chỉ cập nhật `dpc` và `dcsr`. Hai tín hiệu loại trừ nhau nên không còn trường hợp làm cả hai việc.

**Bằng chứng.** CK-SDB-04 của `t_rv32d_swp_debug`: FAIL (`20261225_bug024_before2_p0_a1`) thành PASS (`20261225_bug024r_p0_a1`).

### BUG-029: chạy từng bước qua lệnh gây trap thì dừng muộn

**Triệu chứng.** Bước qua `ecall` thì `dpc` = địa chỉ trình xử lý + 4. Bước qua `mret` xuống U-mode thì `dcsr.prv` = 3 thay vì 0, và mã U-mode sau đó chạy ở M-mode.

**Nguyên nhân.** Điều kiện kết thúc bước chỉ xét `commit_ack_i[0]` (`CVA6/csr_regfile.sv:2331`). Lệnh gây ngoại lệ không được báo là đã commit, nên bước chỉ kết thúc ở lệnh kế tiếp. Ngoài ra `dcsr.prv` lấy mức đặc quyền trước lệnh.

**Cách sửa.**

1. Trap cũng kết thúc bước, và `dpc` lấy địa chỉ vector trap (`CVA6/csr_regfile.sv:2380` đến `:2385`).
2. Sau khi `mret`, `sret` và trap đã tính xong mức mới, ghi lại `dcsr.prv` bằng `priv_lvl_d` (`CVA6/csr_regfile.sv:2530`).

**Vì sao đúng.** Đặc tả yêu cầu vào Debug Mode ngay sau khi `pc` đổi sang trình xử lý và CSR trap đã cập nhật. Đoạn thứ hai đặt sau mọi nhánh đổi mức đặc quyền nên luôn thấy giá trị cuối cùng.

**Bằng chứng.** `t_rv32d_swp_debug`, `t_rv32d_debug_step_mode`: FAIL (`20261225_bug024_before2_p0_a1`) thành PASS (`20261225_bug024r_p0_a1`).

### BUG-033: chạy từng bước qua `mret`/`sret` cho `dpc` sai

**Triệu chứng.** `dpc` = địa chỉ `mret` + 4 thay vì địa chỉ trả về. Cả 7 trường hợp thử đều sai.

**Nguyên nhân.** Nhánh chọn địa chỉ trả về kiểm `eret_o` (`CVA6/csr_regfile.sv:2345`). Trong cùng khối `always_comb`, `eret_o` còn ở giá trị mặc định 0 tại điểm đó; `mret` và `sret` gán nó ở phía dưới. Nhánh này không bao giờ chạy.

**Cách sửa.** Dùng trực tiếp tín hiệu giải mã (`CVA6/csr_regfile.sv:2395`):

```systemverilog
end else if (mret || sret) begin   // trước: eret_o
  dpc_d = {{CVA6Cfg.XLEN - CVA6Cfg.VLEN{epc_o[CVA6Cfg.VLEN-1]}}, epc_o};
```

**Vì sao đúng.** `mret` và `sret` được tính ở một khối `always_comb` riêng (`csr_op_logic`), nên không phụ thuộc thứ tự câu lệnh ở đây. Phần mở rộng dấu của địa chỉ cũng được sửa cùng lúc.

**Vì sao test của BUG-029 không thấy.** `mret` trong test đó trả về đúng địa chỉ kế tiếp, nên hai giá trị trùng nhau.

**Bằng chứng.** `t_rv32d_cvc_debug_xret`: FAIL (`20261226_cvc_p0_a1`) thành PASS (`20261226_bug034_p0_a1`).

### BUG-028: assertion dừng mô phỏng khi bước qua store

**Triệu chứng.** Mô phỏng dừng ở store đầu tiên được chạy từng bước.

**Nguyên nhân.** Assertion cũ trong `CVA6/store_buffer.sv` cấm commit và flush trong cùng chu kỳ. Chạy từng bước làm đúng việc đó một cách hợp lệ: store hoàn tất và pipeline flush để vào Debug Mode. Logic vẫn đúng, store không mất.

**Cách sửa.** Thay bằng hai assertion:

- `commit_and_flush` (`CVA6/store_buffer.sv:367`) nay kiểm điều thực sự cần: store được commit trong chu kỳ flush phải đã vào hàng commit, hoặc là store uncached đã xong.
- `store_commit_flush_only_in_step` (`CVA6/cva6.sv:2259`) bổ sung sau: chỉ chạy từng bước mới được gây ra trùng hợp này.

**Vì sao cần assertion thứ hai.** Chỉ có assertion đầu thì một lỗi flush trùng commit ngoài chế độ từng bước sẽ không còn bị phát hiện.

**Tác động phụ.** Không có; chỉ là mã mô phỏng.

**Bằng chứng.** `t_rv32d_debug_step_store`: FAIL (`20261225_bug024_before2_p0_a1`) thành PASS (`20261225_bug024r_p0_a1`). Khi cố ý tạo lỗi, assertion thứ hai dừng mô phỏng ở cả hai bộ RTL.

### BUG-041: trigger load/store báo sai lệnh hoặc bị mất

**Triệu chứng.** Khi còn load hoặc store cũ đang chờ, trigger load báo ở load đứng trước, trigger store bị mất. Mỗi loại đúng 22 trong 28 trường hợp.

**Nguyên nhân.** Địa chỉ được so sánh ở lúc phát lệnh (`CVA6/ex_stage.sv:660`). Lệnh đó có thể còn nằm trong bộ đệm `lsu_bypass`, trong khi load unit và store unit áp kết quả so sánh cho lệnh đang ở đầu ra bộ đệm.

**Cách sửa.** Chuyển điểm so sánh tới đầu ra của bộ đệm:

- `CVA6/ex_stage.sv:663` lấy địa chỉ, dữ liệu và loại lệnh từ `rvfi_lsu_ctrl_o`.
- `CVA6/load_store_unit.sv:954` chỉ báo hợp lệ ở chu kỳ đầu tiên lệnh xuất hiện:

```systemverilog
else sdtrig_seen_q <= lsu_ctrl.valid && !pop_ld && !pop_st && !flush_i;
...
assign sdtrig_lsu_valid_o = lsu_ctrl.valid && !sdtrig_seen_q;
```

**Vì sao đúng.** Phép so sánh và nơi áp kết quả nay nhìn cùng một lệnh. `sdtrig_seen_q` ngăn một lệnh đứng chờ nhiều chu kỳ bị tính nhiều lần.

**Phạm vi.** Chỉ có tác dụng ở bản RV32 gốc. Bản pipe và bản 64-bit không bật trigger.

**Tác động phụ.** Phép so sánh nằm sau `lsu_bypass` và trước store unit; timing chưa đo.

**Bằng chứng.** `t_rv32d_trigger_lsu` FAIL (`20270101_old_rtl_p0_r3`), `t_rv32d_trigger_debug` FAIL (`20270101_old_rtl_p0`); cả hai PASS trên P0, P1, P2.

### BUG-036: khối trigger không sạch lint

**Triệu chứng.** 53 cảnh báo ở mỗi cấu hình: SELRANGE 30, WIDTHEXPAND 12, WIDTHTRUNC 9, MULTIDRIVEN 2.

**Nguyên nhân.** 51 cảnh báo ở `CVA6/trigger_module.sv`: hai biến có hai nguồn gán, và nhánh dành cho RV64 vẫn được dựng trên RV32 với bit vượt độ rộng. Hai cảnh báo còn lại do waiver của `CVA6/csr_regfile.sv` trỏ tới số dòng cũ.

**Cách sửa.**

| Loại cảnh báo | Cách sửa |
|---|---|
| Hai nguồn gán | Mỗi biến chỉ còn một nguồn, giá trị mặc định đặt ngay trong khối đó |
| Bit vượt độ rộng | Tạo bản sao 64 bit `tdata1_64`, `tdata3_64` rồi lấy bit từ đó |
| Lệch độ rộng | Ép kiểu rõ ràng |
| Waiver | Cập nhật số dòng, không thêm waiver mới |

**Vì sao đúng.** Module cũ và mới được chứng minh tương đương trong cấu hình RV32 cho mọi ngõ ra trừ `tdata3_o`, ngõ mà module cũ không gán. Một thay đổi cố ý bị phép chứng minh phát hiện.

**Bằng chứng.** Ma trận lint: FAIL (`20261231_95dd956_static`) thành 0 cảnh báo trên 6 cấu hình (`20270101_036fix_static`).

## 7. Nhóm công cụ, đặc tả và testbench

Các bug này không đổi chức năng RTL.

### 7.1 Công cụ và đặc tả

**BUG-002: 24 chỗ dùng tín hiệu trước khai báo.** Verilator 5.055 coi đây là lỗi (IEEE 1800-2023 mục 6.5), bản 5.053 thì không.
- *Cách sửa:* dời 11 khai báo lên trước chỗ dùng đầu tiên trong 9 file. Ví dụ `debug_mode` trong `CVA6/cva6.sv` dời từ dòng 742 lên 494. Mỗi thay đổi chỉ là dời dòng.
- *Bằng chứng:* dựng nghiêm ngặt bốn nhánh từ 24, 24, 27, 27 lỗi về 0. Log, vết lệnh và sóng của hai test giống từng byte trước và sau.

**BUG-006: lỗi giống BUG-002 trong hai bản `coherence_fix`.**
- *Cách sửa:* dời khai báo `st2_flush_alloc_nline_q` lên trước chỗ dùng trong hai file `hpdcache_ctrl.sv`, cập nhật mã băm trong hồ sơ.
- *Bằng chứng:* sau khi có cả BUG-007, hai luồng dựng được. Bản `cf_fix` đạt các test đã chạy; bản `cf_pre` vẫn treo ở TC-07 với 4 hart, đúng mục đích lưu lại lỗi cũ.

**BUG-007: luồng `coherence_fix` không dựng được.** Filelist trộn `hpdcache.sv` cũ với wrapper mới, wrapper truyền ba tham số mà bản cũ không có.
- *Cách sửa:* đóng băng 8 file HPDcache ở phiên bản `ca3f3e5` vào `rtl/coherence_fix/frozen_ca3f3e5/` kèm mã băm, và trỏ 6 filelist tới đó.
- *Vì sao:* luồng này dùng để tái hiện lỗi cũ, nên mọi file phải cùng thời điểm. Thêm tham số vào bản cũ sẽ làm sai lịch sử.

**BUG-004: lint `-Wall` không sạch.** Kế hoạch yêu cầu "lint sạch" nhưng không nói bộ cảnh báo nào; phần lớn cảnh báo là văn phong trong mã bên thứ ba.
- *Cách sửa:* chủ dự án chốt `-Wall -Wno-style`. Còn 17 cảnh báo trên 12 dòng; từng dòng được đọc mã và ghi waiver có lý do.
- *Lưu ý:* `-Wno-style` cũng ẩn cảnh báo UNDRIVEN (36 mục lúc đó). Các mục này chưa được rà riêng.

**BUG-005: hồ sơ waiver sai và thiếu.**
- *Cách sửa:* dòng 834 sửa thành 841; 16 lý do không khớp dòng mã được viết lại; bỏ một waiver không còn che gì; 79 waiver còn lại đều khớp một cảnh báo thật. Chủ dự án đã chấp nhận cả 79.

### 7.2 Testbench

| Bug | Nguyên nhân | Cách sửa | Vì sao là lỗi testbench |
|---|---|---|---|
| BUG-001 | `V/env/bfm/bfm_axil_mgr.sv` đọc `pc` trước khai báo | Dời phép gán `ops_done` xuống sau khai báo | Lỗi cú pháp của BFM |
| BUG-003 | Script chỉ xét mã thoát; Verilator báo `$error` lúc dựng là cảnh báo USERERROR | `chk_static.py` đếm USERERROR, USERFATAL và `%Error`; bản mẫu hợp lệ phải không có thông báo nào | RTL đã từ chối đúng |
| BUG-011 | Cửa sổ kiểm AxLOCK chứa cả store khởi tạo; scoreboard không biết atomic trả dữ liệu qua kênh R | Thêm mốc 0xE2 để chỉ còn cặp LR/SC; `V/env/scoreboards/axi_sb_core.py` ghép R với AW của atomic và báo lỗi nếu thiếu R | Lưu lượng đúng chuẩn AXI |
| BUG-012 | Dòng `fa` không nằm trong vùng dump | Thêm vùng dump theo nhãn | Không có dữ liệu để kiểm |
| BUG-013 | Giới hạn 34 bỏ sót `fmv`; thực tế 65 lệnh FP | Tính giới hạn từ từng vector: toán hạng, phép tính, kết quả | Đặc tả sự kiện đếm mọi lệnh FP |
| BUG-014 | `Prog.irq()` ghi đè `t5`, `t6`; vòng chờ dùng `t5` làm địa chỉ | Dùng `s6` | Chương trình đọc sai địa chỉ |
| BUG-015 | Bộ chấm lọc theo cause; 13 vị trí cùng cause 2 | Lọc theo `mepc` hoặc `sepc` (`match="epc"`) | Mỗi phép kiểm nhận trap của nhóm khác |
| BUG-016 | Store ghi kết quả của hart 1 nằm trong cửa sổ đếm | Dời ra sau lúc chụp bộ đếm | Store đó miss và có grant riêng |
| BUG-017 | Chụp bộ đếm 0 đến 10 | Chụp 0 đến 11 | Bộ đếm được kiểm chưa được đọc |
| BUG-018 | Các lần nạp dùng chung AXI ID 9, nên giữ một lần thì lần nạp lệnh của hart 1 cũng bị giữ | Hàm `warmed_ckpts`: chạy mã hai lượt, lượt đầu nạp cache | AXI yêu cầu giữ thứ tự cùng ID |
| BUG-019 | Hart 0 điều khiển mốc nhưng có thể bị chính dòng lỗi chặn; so hai đồng hồ lệch khoảng 17 chu kỳ; lỗi tiêm quá sớm ở P1 | Hart 1 điều khiển mốc; chỉ dùng log của monitor; tiêm lỗi từ lần ghi thứ 400 | Đặc tả yêu cầu dòng lỗi bị khóa đến reset |
| BUG-020 | Cờ `go` nằm sau `.org`, ngoài trang 4 MiB | Khai báo cờ trong trang | Page fault là đúng |
| BUG-022 | Sau BUG-010, store MMIO chờ phản hồi; 0 đến 3 NOP nằm gọn trong scoreboard 8 mục | 8 đến 11 NOP | Mọi giá trị vẫn đúng, chỉ tình huống chờ không còn xảy ra |
| BUG-032 | Vòng đọc dừng ở 255 mục, không báo; hart 0 chờ mãi | 1024 mục, quá thì `$fatal` | DUT đã trả lời mọi yêu cầu nhận được |
| BUG-035 | `a_dbg_mode` chỉ chấp nhận vào Debug Mode do yêu cầu ngoài; bộ chấm bỏ qua assertion mà test không liệt kê | Test khai báo số lần vào bằng `+DBG_SW_ENTRIES`, thừa hay thiếu đều lỗi; phép kiểm `SVA-ALL` làm FAIL mọi assertion hỏng không được liệt kê | `ebreak` và chạy từng bước là cách vào hợp lệ |

Bằng chứng chung của BUG-011 đến BUG-018 và BUG-020: FAIL ở `20261223_full_p0`, PASS ở `20261223_tbfix1` trên cùng RTL. BUG-019: FAIL ở `20261223_full_p1`, PASS ở `20261223_bug008_after_p1`. BUG-032: `20261224_swpE_p0_a1` thành `20261224_covF_p0_a1`. BUG-035: `20261228_bug035_p0_a1`; khai báo sai 0, 3 và 5 đều cho FAIL.

## 8. Lỗi RTL được sửa ngoài đợt BUG-001 đến BUG-041

> **Chú ý trùng số.** Các đợt trước dùng cách đánh số riêng. BUG-001a, BUG-001b, BUG-002 và BUG-003 trong phần này **không phải** BUG-001, BUG-002, BUG-003 ở trên.

### 8.1 Danh sách

| Mã gốc | Lỗi | Commit |
|---|---|---|
| DEC-046 (1) | AMO giữ quyền dù chỉ nhận S, gây treo | `ca3f3e5` |
| DEC-046 (2) | Rào của RTAB hạ quá sớm, gây treo | `ca3f3e5` |
| DEC-047 | Một lần bắt tay thư mục kết thúc hai giao dịch | `ca3f3e5` |
| BUG-001a (cũ) | Assertion TLB báo sai khi tắt dịch địa chỉ | `47b76b3` |
| BUG-001b (cũ), DEC-049 | Arbiter cấp quyền cho yêu cầu đã rút | `47b76b3` |
| BUG-002 (cũ), DEC-048 | Flush và refill cùng dùng mảng dữ liệu | `5dc552c` |
| BUG-003 (cũ), DEC-110 | Sai loại và thứ tự ngoại lệ truy cập dữ liệu; **chỉ sửa ở bản pipe** | `d5f9d6a` |
| DEC-050 B1 đến B7 | Bảy lỗi đồng bộ nhiều hart | `1c31cb7` |
| 030 BUG-014 | Trigger load báo vào sai mục scoreboard | `92b904c` |
| 030 BUG-043 | Trigger store làm mất store trước | `35622e1` |
| 030 BUG-044 | Khối trigger chưa dùng được với debugger ngoài | `301d159` |

"030" là dự án 030_RISCV_Debug, nơi phát hiện ba lỗi cuối.

### 8.2 Treo coherence: DEC-046 và DEC-047

**DEC-046 (1).** AMO nhận S đã đặt `atomic_permission_q`, làm cache từ chối mọi probe của dòng. AMO không chạy được từ S nên lại xin quyền độc nhất, và yêu cầu này xếp sau đúng giao dịch có probe đang bị từ chối.
*Sửa:* chỉ đặt quyền khi grant là E hoặc M.

**DEC-046 (2).** `fence_o` chỉ lên khi mục còn phụ thuộc. Khi AMO hết phụ thuộc, một load trẻ hơn được nhận và nối sau AMO, rồi AMO bị đưa lại hàng chờ; hai bên chờ nhau.
*Sửa:* `fence_o = (|fence_bv) | (|(valid_q & fence_type_bv))`, tức là giữ rào khi còn bất kỳ AMO, uncached hoặc CMO nào trong hàng.

**DEC-047.** Hai giao dịch cùng bank ở trạng thái DIR_UPDATE cùng thoát khi bank bắt tay một lần. Giao dịch thứ hai mất lần cập nhật thư mục và không trả chỗ đã giữ.
*Sửa:* chỉ thoát khi tag của lần bắt tay trùng với giao dịch. Ngoài việc hết treo, lỗi hart không được ghi trong thư mục (sẽ không bị probe) cũng hết.

### 8.3 HPDcache: BUG-001a, BUG-001b, BUG-002 (cũ)

**BUG-001a.** Khi tắt dịch địa chỉ, `match_asid` bị ép bằng 1 nên hai mục khác ASID cùng khớp. Kết quả không được dùng.
*Sửa:* assertion chỉ kiểm khi dịch địa chỉ bật (`CVA6/cva6_mmu/cva6_tlb.sv:531`). Không đổi logic.

**BUG-001b.** Load bị flush rút yêu cầu trước khi cache nhận, nhưng arbiter vẫn giữ quyền. Cache nhận một load không có thật, cỡ 3, byte enable 0.
*Sửa:* `gnt_o = wait_q ? (gnt_q & req_i) : gnt`. Bản sửa này đúng về an toàn nhưng gây BUG-034; dạng hiện tại xem ở BUG-034.

**BUG-002.** Bộ flush đọc từ đầu tiên ngay trong chu kỳ được cấp, trước khi `flush_busy` lên. Refill được cấp trong cùng chu kỳ sẽ ghi vào mảng một cổng ở chu kỳ sau, trùng lần đọc thứ hai.
*Sửa:* chặn refill trong chu kỳ đó (`rtl/rv32_profile/hpdcache/hpdcache.sv:1328` và bản chung):

```systemverilog
assign refill_req_ready_mh = refill_req_ready & ~(flush_alloc & flush_alloc_ready);
```

Đây là điểm duy nhất mà cả ba nguồn flush và refill gặp nhau, nên một chỗ sửa bao hết. Refill chậm nhiều nhất hai chu kỳ.

### 8.4 Ngoại lệ truy cập dữ liệu: BUG-003 (cũ)

| Phần | Lỗi | Cách sửa trong bản pipe |
|---|---|---|
| F1 | PMP thay page fault bằng access fault | Chỉ báo access fault khi MMU chưa có ngoại lệ |
| F2 | Store bị PMP từ chối lúc duyệt bảng trang báo cause 5 trên Sv32 | Store luôn báo cause 7 |
| F3 | LR bị kiểm quyền như store | LR được coi là load |
| F4 | LR lệch địa chỉ báo cause 6 | Báo cause 4 |

**Chưa sửa ở RTL chung.** Quyết định DEC-110 chỉ áp dụng cho bản pipe. Khi lập báo cáo này tôi đọc lại mã mà bản RV32 gốc đang dùng và thấy cả bốn phần còn nguyên:

| Phần | Vị trí trong bản RV32 gốc |
|---|---|
| F1 | `rtl/common/third_party/cva6/core/pmp/src/pmp_data_if.sv:138` chỉ loại trừ ngoại lệ lệch địa chỉ |
| F2 | `CVA6/cva6_mmu/cva6_mmu.sv:759` còn điều kiện `PtLevels == 3` |
| F3 | `CVA6/load_store_unit.sv:313` truyền `st_translation_req` không loại LR |
| F4 | `CVA6/load_store_unit.sv:827` luôn báo `ST_ADDR_MISALIGNED` |

Đây là kết quả đọc mã, chưa mô phỏng trên bản RV32 gốc. Bản 64-bit dùng chung các file này; riêng F2 không ảnh hưởng vì nó dùng ba mức bảng trang. Mục này chưa có trong `bug_report.md`.

### 8.5 Đồng bộ nhiều hart: DEC-050

| Lỗi | Nguyên nhân | Cách sửa |
|---|---|---|
| B1 | AMO và LR đọc mảng dữ liệu cùng lúc store ghi cùng cột; giá trị đọc sai | Một điều kiện `st0_req_reads_data` điều khiển cả lần đọc lẫn việc chèn chờ |
| B2 | LR chỉ lấy S và mất dòng ngay sau phản hồi; LR/SC lặp vô hạn | LR lấy quyền độc nhất và giữ dòng tối đa `LrscHoldCycles` (64) chu kỳ, có nhường |
| B3 | LLC: rút hàng chờ đúng lúc bàn giao một hit làm mất lần đọc SRAM; LLC bận mãi | Chỉ rút khi lần tra hiện tại là miss bị chặn vì hàng đầy |
| B4 | Probe xóa bit `fetch` của dòng đang chờ nâng quyền; hai refill vào một way | Giữ `fetch` khi còn chờ nâng quyền |
| B5 | SC miss vẫn có thể thành công | SC miss luôn thất bại |
| B6 | Probe thấy S ở way đang chờ refill trong khi thư mục ghi M; giao dịch kẹt | Probe bỏ qua way đang chờ và đợi lần ghi về của dòng đó |
| B7 | AMO bị xếp sau miss khác vẫn từ chối probe | Chỉ giữ dòng khi AMO thực sự chạy được |

Mỗi lỗi có test tái hiện trước khi sửa trong `verification/pipe_profile/tests_sync.py`.

### 8.6 Trigger: ba lỗi từ dự án 030_RISCV_Debug

**BUG-014.** Tín hiệu hủy load đến sau lúc phát lệnh một chu kỳ, khi load có thể đã rời bộ đệm. Load unit lấy nhầm mã lệnh, load thật không bao giờ hoàn tất và hart treo.
*Sửa:* lấy mã và địa chỉ từ mục load buffer ghi gần nhất nếu load đã rời đi; đợi nếu cổng ghi về đang bận.

**BUG-043.** Trigger store trúng khi store trước đang ở chu kỳ thứ hai đã chiếm máy trạng thái, làm store trước mất.
*Sửa:* báo cáo trigger đợi một chu kỳ rồi mới chiếm cổng; store trúng trigger được lấy khỏi hàng đợi.

**BUG-044.** *Sửa:* trigger có nguyên nhân riêng để `dcsr.cause` = 2, không khớp trong Debug Mode, `tdata1` chỉ nhận giá trị hợp lệ, `tinfo` chỉ liệt kê loại đã dựng. Bản RV32 bật 4 trigger `mcontrol6`.

## 9. Kết quả kiểm chứng sau khi sửa

| Phạm vi | Kết quả | Lần chạy |
|---|---|---|
| Hồi quy sau BUG-041, 2 hart, seed 1 | 66/66 PASS trên mỗi profile P0, P1, P2 | `20270101_036fix_p0_*`, `_p1_*`, `_p2_*` |
| Đo coverage trên `746a9a3` | 84/84 PASS | `20270101_covY*` |
| Ma trận lint, 6 cấu hình (2 và 4 hart) | 0 lỗi, 0 cảnh báo | `20270101_036fix_static` |
| Bản pipe 32-bit, mặc định và PIPE 3 + G10 + G20 | 15/15 PASS ở mỗi cấu hình | xem BUG-036 trong `bug_report.md` |
| Lint bản pipe32, pipe64, rv64 | Không có thông báo mới | như trên |

## 10. Giới hạn và việc còn lại

**Chưa chạy**
- Mô phỏng 4 hart cho các bản sửa RTL của đợt này. Ngoại lệ là vài test TC trên cluster 4 hart ở BUG-006 và BUG-022.
- Mô phỏng bản 64-bit cho BUG-023 đến BUG-041. Bản này dùng chung nhiều file đã sửa và mới chỉ được dựng và lint.
- Tổng hợp mạch và timing. Các bản sửa có thêm logic trên đường dài: BUG-010, BUG-027, BUG-029, BUG-031, BUG-034, BUG-041.

**Còn mở**

| Việc | Nguồn |
|---|---|
| BUG-003 (cũ), F1 đến F4, trong RTL chung | Phần 8.4 |
| `aes32*` chạy trên RV64 | BUG-024 |
| Store vào cache mà nạp dòng bị lỗi thì hart không được báo; đặc tả chưa định nghĩa | BUG-010 |
| Assertion chứng minh không có probe đến sau grant | BUG-021 |
| 36 mục UNDRIVEN bị `-Wno-style` ẩn | BUG-004 |
