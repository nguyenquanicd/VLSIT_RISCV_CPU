# BUG-005 - Bản review 80 waiver lint RV32

**Đây là bản rà trước do AI (Claude Opus 5.6) lập ngày 2026-12-23, chỉ để tham khảo. Nó không phải là review của kỹ sư (R-113).**

| Mục | Giá trị |
|---|---|
| Waiver | `rtl/rv32_profile/lint/rv32_upstream_waivers.vlt` và `.md` |
| Cách đối chiếu | Lint không dùng waiver trên 6 cấu hình (2 và 4 hart, profile 0, 1, 2), Verilator 5.055; kết quả ở `waiver_audit.json` |
| Kết quả | 79 waiver khớp đúng một dòng có cảnh báo trên cả 6 cấu hình; 1 waiver (23) không còn cảnh báo; không cảnh báo nào thiếu waiver; không waiver nào che cảnh báo ở file khác |
| Lý do đã sửa | 6, 7, 8, 12, 13, 14, 17, 24, 52, 57, 62, 64, 65, 66, 67, 68 |

## Phần kỹ sư điền

| Mục | Giá trị |
|---|---|
| Người review | |
| Ngày | |
| Waiver chấp nhận | |
| Waiver từ chối và lý do | |

## A. Nhánh không được chọn trong cấu hình RV32 (60)

XLEN=32, RVH=0, RVD=0, SuperscalarEn=0, SvnapotEn=0. Ý kiến AI: **Chấp nhận**.

| # | Luật | Vị trí | Cảnh báo | Lý do |
|---|---|---|---|---|
| 4 | SELRANGE | `third_party/cva6/core/cva6_mmu/cva6_ptw.sv:536` | Selection index out of range: 22:21 outside 21:0; [21:22] Slice range has ascending bit ordering, perhaps you wanted [22:21] | Sv39/hypervisor index slices in branches disabled for Sv32 (upstream). |
| 5 | SELRANGE | `third_party/cva6/core/cva6_mmu/cva6_ptw.sv:598` | Selection index out of range: 22:21 outside 21:0; [21:22] Slice range has ascending bit ordering, perhaps you wanted [22:21] | Sv39/hypervisor index slices in branches disabled for Sv32 (upstream). |
| 6 | SELRANGE | `modified/cva6/core/cva6_mmu/cva6_shared_tlb.sv:246` | Selection index out of range: 2:2 outside 1:0 | Svnapot term (64 KiB pages, third VPN level); SvnapotEn = 0 in this configuration, so it is not selected (upstream). |
| 7 | SELRANGE | `modified/cva6/core/cva6_mmu/cva6_tlb.sv:171` | Selection index out of range: 2:2 outside 1:0 | Svnapot term (64 KiB pages, third VPN level); SvnapotEn = 0 in this configuration, so it is not selected (upstream). |
| 8 | WIDTHTRUNC | `modified/cva6/core/cva6_mmu/cva6_tlb.sv:327` | ASSIGN: cần 20 bit, có 30 bit | Svnapot term (64 KiB pages, third VPN level); SvnapotEn = 0 in this configuration, so it is not selected (upstream). |
| 15 | SELRANGE | `modified/cva6/core/cva6_mmu/cva6_mmu.sv:408` | Selection index out of range: 34:31 outside 31:0; [31:34] Slice range has ascending bit ordering, perhaps you wanted [34:31] | G-stage translation term guarded by IS_XLEN64 and RVH=0 (upstream). |
| 16 | WIDTHTRUNC | `third_party/cva6/core/multiplier.sv:132` | ASSIGN: cần 32 bit, có 64 bit | MULW branch guarded by IS_XLEN64 (upstream). |
| 18 | WIDTHEXPAND | `modified/cva6/core/alu.sv:401` | COND: cần 64 bit, có 32 bit | Constant IS_XLEN32/IS_XLEN64 selection; the unselected 64-bit arm is wider than XLEN. |
| 19 | WIDTHTRUNC | `modified/cva6/core/alu.sv:401` | ASSIGN: cần 32 bit, có 64 bit | Constant IS_XLEN32/IS_XLEN64 selection; the unselected 64-bit arm is wider than XLEN. |
| 20 | WIDTHEXPAND | `modified/cva6/core/alu.sv:403` | COND: cần 64 bit, có 32 bit | Constant IS_XLEN32/IS_XLEN64 selection; the unselected 64-bit arm is wider than XLEN. |
| 21 | WIDTHTRUNC | `modified/cva6/core/alu.sv:403` | ASSIGN: cần 32 bit, có 64 bit | Constant IS_XLEN32/IS_XLEN64 selection; the unselected 64-bit arm is wider than XLEN. |
| 22 | WIDTHTRUNC | `modified/cva6/core/alu.sv:410` | ASSIGN: cần 32 bit, có 64 bit | Constant IS_XLEN32/IS_XLEN64 selection; the unselected 64-bit arm is wider than XLEN. |
| 25 | WIDTHTRUNC | `modified/cva6/core/aes.sv:216` | ASSIGN: cần 32 bit, có 64 bit | Zkn: RV64-only AES64/SHA512 case arms and the shared S-box shift are elaborated but not selected when XLEN=32 (CVA6 upstream code). |
| 26 | WIDTHTRUNC | `modified/cva6/core/aes.sv:217` | ASSIGN: cần 32 bit, có 64 bit | Zkn: RV64-only AES64/SHA512 case arms and the shared S-box shift are elaborated but not selected when XLEN=32 (CVA6 upstream code). |
| 27 | WIDTHTRUNC | `modified/cva6/core/aes.sv:218` | ASSIGN: cần 32 bit, có 64 bit | Zkn: RV64-only AES64/SHA512 case arms and the shared S-box shift are elaborated but not selected when XLEN=32 (CVA6 upstream code). |
| 28 | WIDTHTRUNC | `modified/cva6/core/aes.sv:219` | ASSIGN: cần 32 bit, có 64 bit | Zkn: RV64-only AES64/SHA512 case arms and the shared S-box shift are elaborated but not selected when XLEN=32 (CVA6 upstream code). |
| 29 | WIDTHTRUNC | `modified/cva6/core/aes.sv:220` | ASSIGN: cần 32 bit, có 64 bit | Zkn: RV64-only AES64/SHA512 case arms and the shared S-box shift are elaborated but not selected when XLEN=32 (CVA6 upstream code). |
| 30 | WIDTHTRUNC | `modified/cva6/core/aes.sv:221` | ASSIGN: cần 32 bit, có 64 bit | Zkn: RV64-only AES64/SHA512 case arms and the shared S-box shift are elaborated but not selected when XLEN=32 (CVA6 upstream code). |
| 31 | WIDTHTRUNC | `modified/cva6/core/aes.sv:222` | ASSIGN: cần 32 bit, có 64 bit | Zkn: RV64-only AES64/SHA512 case arms and the shared S-box shift are elaborated but not selected when XLEN=32 (CVA6 upstream code). |
| 32 | WIDTHTRUNC | `modified/cva6/core/aes.sv:223` | ASSIGN: cần 32 bit, có 64 bit | Zkn: RV64-only AES64/SHA512 case arms and the shared S-box shift are elaborated but not selected when XLEN=32 (CVA6 upstream code). |
| 33 | WIDTHTRUNC | `modified/cva6/core/aes.sv:224` | ASSIGN: cần 32 bit, có 64 bit | Zkn: RV64-only AES64/SHA512 case arms and the shared S-box shift are elaborated but not selected when XLEN=32 (CVA6 upstream code). |
| 34 | WIDTHTRUNC | `modified/cva6/core/aes.sv:225` | ASSIGN: cần 32 bit, có 64 bit | Zkn: RV64-only AES64/SHA512 case arms and the shared S-box shift are elaborated but not selected when XLEN=32 (CVA6 upstream code). |
| 35 | WIDTHTRUNC | `modified/cva6/core/aes.sv:226` | ASSIGN: cần 32 bit, có 64 bit | Zkn: RV64-only AES64/SHA512 case arms and the shared S-box shift are elaborated but not selected when XLEN=32 (CVA6 upstream code). |
| 36 | WIDTHTRUNC | `modified/cva6/core/aes.sv:227` | ASSIGN: cần 32 bit, có 64 bit | Zkn: RV64-only AES64/SHA512 case arms and the shared S-box shift are elaborated but not selected when XLEN=32 (CVA6 upstream code). |
| 37 | WIDTHTRUNC | `modified/cva6/core/aes.sv:228` | ASSIGN: cần 32 bit, có 64 bit | Zkn: RV64-only AES64/SHA512 case arms and the shared S-box shift are elaborated but not selected when XLEN=32 (CVA6 upstream code). |
| 38 | WIDTHTRUNC | `modified/cva6/core/aes.sv:229` | ASSIGN: cần 32 bit, có 64 bit | Zkn: RV64-only AES64/SHA512 case arms and the shared S-box shift are elaborated but not selected when XLEN=32 (CVA6 upstream code). |
| 39 | WIDTHTRUNC | `modified/cva6/core/aes.sv:230` | ASSIGN: cần 32 bit, có 64 bit | Zkn: RV64-only AES64/SHA512 case arms and the shared S-box shift are elaborated but not selected when XLEN=32 (CVA6 upstream code). |
| 40 | WIDTHEXPAND | `modified/cva6/core/fpu_wrap.sv:410` | COND: cần 64 bit, có 32 bit | FP operand replication: constant RVD/FLEN ternary; the unselected RVD=1 arm is 64-bit (upstream pattern, lint-cleaned copy). |
| 41 | WIDTHTRUNC | `modified/cva6/core/fpu_wrap.sv:410` | ASSIGN: cần 32 bit, có 64 bit | FP operand replication: constant RVD/FLEN ternary; the unselected RVD=1 arm is 64-bit (upstream pattern, lint-cleaned copy). |
| 42 | WIDTHEXPAND | `modified/cva6/core/fpu_wrap.sv:412` | COND: cần 64 bit, có 32 bit | FP operand replication: constant RVD/FLEN ternary; the unselected RVD=1 arm is 64-bit (upstream pattern, lint-cleaned copy). |
| 43 | WIDTHTRUNC | `modified/cva6/core/fpu_wrap.sv:412` | ASSIGN: cần 32 bit, có 64 bit | FP operand replication: constant RVD/FLEN ternary; the unselected RVD=1 arm is 64-bit (upstream pattern, lint-cleaned copy). |
| 44 | WIDTHEXPAND | `modified/cva6/core/fpu_wrap.sv:414` | COND: cần 64 bit, có 32 bit | FP operand replication: constant RVD/FLEN ternary; the unselected RVD=1 arm is 64-bit (upstream pattern, lint-cleaned copy). |
| 45 | WIDTHTRUNC | `modified/cva6/core/fpu_wrap.sv:414` | ASSIGN: cần 32 bit, có 64 bit | FP operand replication: constant RVD/FLEN ternary; the unselected RVD=1 arm is 64-bit (upstream pattern, lint-cleaned copy). |
| 46 | WIDTHEXPAND | `modified/cva6/core/fpu_wrap.sv:419` | COND: cần 64 bit, có 32 bit | FP operand replication: constant RVD/FLEN ternary; the unselected RVD=1 arm is 64-bit (upstream pattern, lint-cleaned copy). |
| 47 | WIDTHTRUNC | `modified/cva6/core/fpu_wrap.sv:419` | ASSIGN: cần 32 bit, có 64 bit | FP operand replication: constant RVD/FLEN ternary; the unselected RVD=1 arm is 64-bit (upstream pattern, lint-cleaned copy). |
| 48 | WIDTHEXPAND | `modified/cva6/core/fpu_wrap.sv:421` | COND: cần 64 bit, có 32 bit | FP operand replication: constant RVD/FLEN ternary; the unselected RVD=1 arm is 64-bit (upstream pattern, lint-cleaned copy). |
| 49 | WIDTHTRUNC | `modified/cva6/core/fpu_wrap.sv:421` | ASSIGN: cần 32 bit, có 64 bit | FP operand replication: constant RVD/FLEN ternary; the unselected RVD=1 arm is 64-bit (upstream pattern, lint-cleaned copy). |
| 50 | WIDTHEXPAND | `modified/cva6/core/fpu_wrap.sv:423` | COND: cần 64 bit, có 32 bit | FP operand replication: constant RVD/FLEN ternary; the unselected RVD=1 arm is 64-bit (upstream pattern, lint-cleaned copy). |
| 51 | WIDTHTRUNC | `modified/cva6/core/fpu_wrap.sv:423` | ASSIGN: cần 32 bit, có 64 bit | FP operand replication: constant RVD/FLEN ternary; the unselected RVD=1 arm is 64-bit (upstream pattern, lint-cleaned copy). |
| 53 | WIDTHTRUNC | `modified/cva6/core/mult.sv:108` | ASSIGN: cần 32 bit, có 64 bit | Constant IS_XLEN64 selection of the RV64 word-op sign extension; not selected when XLEN=32. |
| 54 | WIDTHTRUNC | `modified/cva6/core/mult.sv:109` | ASSIGN: cần 32 bit, có 64 bit | Constant IS_XLEN64 selection of the RV64 word-op sign extension; not selected when XLEN=32. |
| 55 | WIDTHEXPAND | `modified/cva6/core/mult.sv:150` | COND: cần 64 bit, có 32 bit | Constant IS_XLEN64 selection of the RV64 word-op sign extension; not selected when XLEN=32. |
| 56 | WIDTHTRUNC | `modified/cva6/core/mult.sv:150` | ASSIGNW: cần 32 bit, có 64 bit | Constant IS_XLEN64 selection of the RV64 word-op sign extension; not selected when XLEN=32. |
| 57 | WIDTHTRUNC | `third_party/cva6/core/frontend/instr_queue.sv:382` | ASSIGN: cần 32 bit, có 64 bit | tval padding to 64 bits inside if (SuperscalarEn); SuperscalarEn = 0 in this configuration, so the branch is not selected (upstream). |
| 58 | WIDTHEXPAND | `modified/cva6/core/perf_counters.sv:225` | ASSIGN: cần 64 bit, có 32 bit | 64-bit counter written from a 32-bit CSR word; RV32 writes low/high halves separately (upstream). |
| 64 | SELRANGE | `modified/cva6/core/cva6_mmu/cva6_shared_tlb.sv:670` | Selection index out of range: 1:1 outside 0:0 | Second page-size level inside if (RVH); RVH = 0 in this configuration, so the branch is not selected (upstream). |
| 65 | SELRANGE | `modified/cva6/core/cva6_mmu/cva6_tlb.sv:234` | Selection index out of range: 1:1 outside 0:0 | Second page-size level inside if (RVH); RVH = 0 in this configuration, so the branch is not selected (upstream). |
| 66 | SELRANGE | `modified/cva6/core/cva6_mmu/cva6_tlb.sv:250` | Selection index out of range: 1:1 outside 0:0 | Second page-size level inside if (RVH); RVH = 0 in this configuration, so the branch is not selected (upstream). |
| 67 | SELRANGE | `modified/cva6/core/cva6_mmu/cva6_tlb.sv:316` | Selection index out of range: 1:1 outside 0:0 | Second page-size level inside if (RVH); RVH = 0 in this configuration, so the branch is not selected (upstream). |
| 68 | SELRANGE | `modified/cva6/core/cva6_mmu/cva6_tlb.sv:327` | Selection index out of range: 2:2 outside 1:0 | Svnapot term (64 KiB pages, third VPN level); SvnapotEn = 0 in this configuration, so it is not selected (upstream). |
| 69 | SELRANGE | `modified/cva6/core/cva6_mmu/cva6_shared_tlb.sv:229` | Selection index out of range: 1:1 outside 0:0 | First-level or hypervisor arm of the page match; constants (x_gen==0, HYP_EXT==0) do not select it (upstream). |
| 70 | SELRANGE | `modified/cva6/core/cva6_mmu/cva6_shared_tlb.sv:231` | Selection index out of range: 1:1 outside 0:0 | First-level or hypervisor arm of the page match; constants (x_gen==0, HYP_EXT==0) do not select it (upstream). |
| 71 | SELRANGE | `modified/cva6/core/cva6_mmu/cva6_shared_tlb.sv:232` | Selection index out of range: 1:1 outside 0:0 | First-level or hypervisor arm of the page match; constants (x_gen==0, HYP_EXT==0) do not select it (upstream). |
| 72 | SELRANGE | `modified/cva6/core/cva6_mmu/cva6_shared_tlb.sv:233` | Selection index out of range: 1:1 outside 0:0 | First-level or hypervisor arm of the page match; constants (x_gen==0, HYP_EXT==0) do not select it (upstream). |
| 73 | SELRANGE | `modified/cva6/core/cva6_mmu/cva6_tlb.sv:161` | Selection index out of range: 1:1 outside 0:0 | First-level term replaced by the constant 1 when x_gen==0 (upstream). |
| 74 | SELRANGE | `third_party/cva6/core/frontend/instr_queue.sv:393` | Selection index out of range: 2:2 outside 1:0 | Inside if (SuperscalarEn); this configuration sets SuperscalarEn = 0, so the branch is not selected (upstream). |
| 75 | SELRANGE | `third_party/cva6/core/frontend/instr_queue.sv:458` | Selection index out of range: 2:2 outside 1:0 | Inside if (SuperscalarEn); this configuration sets SuperscalarEn = 0, so the branch is not selected (upstream). |
| 76 | SELRANGE | `modified/cva6/core/ex_stage.sv:338` | Selection index out of range: 1:1 outside 0:0 | Inside if (SuperscalarEn); this configuration sets SuperscalarEn = 0, so the branch is not selected (upstream). |
| 77 | SELRANGE | `modified/cva6/core/ex_stage.sv:339` | Selection index out of range: 1:1 outside 0:0 | Inside if (SuperscalarEn); this configuration sets SuperscalarEn = 0, so the branch is not selected (upstream). |
| 78 | SELRANGE | `modified/cva6/core/ex_stage.sv:554` | Selection index out of range: 1:1 outside 0:0 | Inside if (SuperscalarEn); this configuration sets SuperscalarEn = 0, so the branch is not selected (upstream). |

## B. Nhánh có chạy, bit bị cắt hoặc mở rộng không làm đổi giá trị (15)

Cần đọc kỹ nhất. Ý kiến AI: **Chấp nhận**.

| # | Luật | Vị trí | Cảnh báo | Lý do |
|---|---|---|---|---|
| 1 | WIDTHTRUNC | `modified/hpdcache_cva6_pinned/rtl/src/hpdcache_uncached.sv:631` | ASSIGNW: cần 32 bit, có 64 bit | 32-bit AMO and SC results are {2{word}} (prepare_amo_data_result); keeping the low 32 bits is exact. |
| 2 | WIDTHTRUNC | `modified/hpdcache_cva6_pinned/rtl/src/hpdcache_uncached.sv:824` | ASSIGNW: cần 32 bit, có 64 bit | 32-bit AMO and SC results are {2{word}} (prepare_amo_data_result); keeping the low 32 bits is exact. |
| 3 | WIDTHEXPAND | `modified/hpdcache/rtl/src/hpdcache_miss_handler.sv:841` | EQ: cần 32 bit, có 1 bit | Refill word index compare of a 1-bit select with a 32-bit counter; value range fits. |
| 9 | WIDTHTRUNC | `modified/cva6/core/cache_subsystem/cva6_hpdcache_if_adapter.sv:257` | ASSIGNW: cần 64 bit, có 96 bit | RV32 AMO path: operand_b is carried in a 64-bit field with zero upper half; low 32 bits and 4-bit byte enable are the intended word (upstream, used by CVA6 cv32a65x). |
| 10 | WIDTHTRUNC | `modified/cva6/core/cache_subsystem/cva6_hpdcache_if_adapter.sv:263` | PATTERNITEM: cần 32 bit, có 64 bit | RV32 AMO path: operand_b is carried in a 64-bit field with zero upper half; low 32 bits and 4-bit byte enable are the intended word (upstream, used by CVA6 cv32a65x). |
| 11 | WIDTHTRUNC | `modified/cva6/core/cache_subsystem/cva6_hpdcache_if_adapter.sv:265` | PATTERNITEM: cần 4 bit, có 8 bit | RV32 AMO path: operand_b is carried in a 64-bit field with zero upper half; low 32 bits and 4-bit byte enable are the intended word (upstream, used by CVA6 cv32a65x). |
| 12 | WIDTHEXPAND | `modified/cva6/core/cache_subsystem/cva6_hpdcache_if_adapter.sv:355` | COND: cần 64 bit, có 32 bit | AMO result: the word arm is sign-extended to 64 bits, the other arm is the 32-bit read data; the core uses the low 32 bits, which hold the word in both arms. |
| 17 | WIDTHTRUNC | `modified/cva6/core/alu.sv:287` | Bit extraction of var[31:0] requires 5 bit index, not 6 bits. | xperm4 nibble index: the 6-bit expression is wider than the 5-bit select of a 32-bit operand; the compare with XLEN/4 limits it to 28, so no used bit is lost. |
| 24 | WIDTHTRUNC | `modified/cva6/core/aes.sv:77` | ASSIGNW: cần 8 bit, có 32 bit | aes32 byte select, active when XLEN=32: operand_b shifted right by 0, 8, 16 or 24; the assignment to the 8-bit sbox_in keeps the wanted byte. |
| 52 | WIDTHTRUNC | `modified/cva6/core/fpu_wrap.sv:570` | ASSIGNW: cần 32 bit, có 64 bit | FP status flags in the 64-bit pattern {59 zeros, 5 flags} assigned to the 32-bit cause; only zero bits are dropped. |
| 59 | WIDTHEXPAND | `modified/cva6/core/csr_regfile.sv:421` | COND: cần 64 bit, có 32 bit | mstatus_extended / MSTATUSH handling: constant XLEN selection; RV32 arm value is correct after truncation. |
| 60 | WIDTHTRUNC | `modified/cva6/core/csr_regfile.sv:421` | ASSIGNW: cần 32 bit, có 64 bit | mstatus_extended / MSTATUSH handling: constant XLEN selection; RV32 arm value is correct after truncation. |
| 61 | WIDTHEXPAND | `modified/cva6/core/csr_regfile.sv:1676` | AND: cần 64 bit, có 32 bit | mstatus_extended / MSTATUSH handling: constant XLEN selection; RV32 arm value is correct after truncation. |
| 62 | WIDTHCONCAT | `third_party/cva6/core/frontend/frontend.sv:377` | Unsized numbers/parameters not allowed in concatenations.; Unsized numbers/parameters not allowed in replications. | Unsized constant 1 in a fetch-address concatenation: the sum becomes 32 bits wide, the result 34 bits; the low 32 bits kept in npc_d are the next aligned address (upstream). |
| 63 | WIDTHEXPAND | `modified/cva6/core/cva6.sv:1394` | EQ: cần 64 bit, có 32 bit | CMO maintenance-fault cause compared with 64-bit constant 24; exception cause is XLEN wide; zero extension is correct. |

## C. Chỉ là cách thụt dòng (2)

Không ảnh hưởng chức năng. Ý kiến AI: **Chấp nhận**.

| # | Luật | Vị trí | Cảnh báo | Lý do |
|---|---|---|---|---|
| 79 | MISINDENT | `modified/cvfpu/src/fpnew_pkg.sv:484` | Misleading indentation | Indentation only: the return after the for loop is the intended default (upstream). |
| 80 | MISINDENT | `modified/cvfpu/src/fpnew_pkg.sv:502` | Misleading indentation | Indentation only: the return after the for loop is the intended default (upstream). |

## D. Assertion luôn đúng trên RV32 (2)

Không ảnh hưởng RTL tổng hợp, nhưng hai assertion này không kiểm tra gì trên RV32. Ý kiến AI: **Chấp nhận, có ghi chú**.

| # | Luật | Vị trí | Cảnh báo | Lý do |
|---|---|---|---|---|
| 13 | WIDTHEXPAND | `modified/cva6/core/load_unit.sv:686` | LT: cần 32 or 3 bit, có 2 bit | Assertion only: the 2-bit RV32 alignment field is compared with 5, which is always true, so this assertion checks nothing on RV32. |
| 14 | WIDTHEXPAND | `modified/cva6/core/load_unit.sv:691` | LT: cần 32 or 3 bit, có 2 bit | Assertion only: the 2-bit RV32 alignment field is compared with 7, which is always true, so this assertion checks nothing on RV32. |

## E. Waiver không còn che cảnh báo nào (1)

Verilator 5.055 không báo ở dòng này trên cả 6 cấu hình. Ý kiến AI: **Đề xuất xóa**.

| # | Luật | Vị trí | Cảnh báo | Lý do |
|---|---|---|---|---|
| 23 | WIDTHEXPAND | `modified/cva6/core/cache_subsystem/cva6_icache.sv:167` | (không còn) | Line-offset computation: 32-bit virtual address shifted in a 64-bit expression; result cast to the offset width. |
