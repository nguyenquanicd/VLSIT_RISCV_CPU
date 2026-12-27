#!/usr/bin/env python3
# AI-GENERATED (Claude Opus 5.6). BUG-005: writes waiver_review_sheet.md from waiver_audit.json and the current table.
import json
import re
from pathlib import Path
W = Path(__file__).resolve().parent
MD = W.parents[4] / 'rtl/rv32_profile/lint/rv32_upstream_waivers.md'
assert all(w['messages'] and len(w['configs']) == 6 for w in json.loads((W / 'waiver_audit.json').read_text(encoding='utf-8'))['waivers'])
aud = {w['n']: w for w in json.loads((W / 'waiver_audit.json').read_text(encoding='utf-8'))['waivers']}
rows = {}
for ln in MD.read_text(encoding='utf-8').splitlines():
    c = [x.strip() for x in ln.strip().strip('|').split(' | ')]
    if len(c) == 5 and c[0].isdigit():
        rows[int(c[0])] = c
GROUPS = [
 ('A. Nhánh không được chọn trong cấu hình RV32', 'XLEN=32, RVH=0, RVD=0, SuperscalarEn=0, SvnapotEn=0', 'Chấp nhận',
  [4, 5, 6, 7, 8, 15, 16, 18, 19, 20, 21, 22, *range(25, 52), 53, 54, 55, 56, 57, 58, *range(64, 79)]),
 ('B. Nhánh có chạy, bit bị cắt hoặc mở rộng không làm đổi giá trị', 'Cần đọc kỹ nhất', 'Chấp nhận',
  [1, 2, 3, 9, 10, 11, 12, 17, 24, 52, 59, 60, 61, 62, 63]),
 ('C. Chỉ là cách thụt dòng', 'Không ảnh hưởng chức năng', 'Chấp nhận', [79, 80]),
 ('D. Assertion luôn đúng trên RV32', 'Không ảnh hưởng RTL tổng hợp, nhưng hai assertion này không kiểm tra gì trên RV32', 'Chấp nhận, có ghi chú', [13, 14])]
GROUPS = [(a, b, c, [n - (n > 23) for n in ns]) for a, b, c, ns in GROUPS]      # numbers above are those before waiver 23 was removed
assert sorted(n for g in GROUPS for n in g[3]) == list(range(1, 80)) == sorted(rows)
o = ['# BUG-005 - Bản review 79 waiver lint RV32', '',
 '**Đây là bản rà trước do AI (Claude Opus 5.6) lập ngày 2026-12-23, cập nhật 2026-12-24, chỉ để tham khảo. Nó không phải là review của kỹ sư (R-113).**', '',
 '| Mục | Giá trị |', '|---|---|',
 '| Waiver | `rtl/rv32_profile/lint/rv32_upstream_waivers.vlt` và `.md` |',
 '| Cách đối chiếu | Lint không dùng waiver trên 6 cấu hình (2 và 4 hart, profile 0, 1, 2), Verilator 5.055; kết quả ở `waiver_audit.json` |',
 '| Kết quả | cả 79 waiver khớp đúng một dòng có cảnh báo trên cả 6 cấu hình; không cảnh báo nào thiếu waiver; không waiver nào che cảnh báo ở file khác |',
 '| Lý do đã sửa | 6, 7, 8, 12, 13, 14, 17, 23, 51, 56, 61, 63, 64, 65, 66, 67 |', '| Đã xóa | Waiver 23 cũ (`cva6_icache.sv:167`), không còn che cảnh báo nào; các số từ 24 trở đi giảm 1 |', '',
 '## Phần kỹ sư điền', '', '| Mục | Giá trị |', '|---|---|', '| Người review | Chủ dự án, quyết định qua chat (AI ghi lại, chưa có tên riêng) |', '| Ngày | 2026-12-24 |', '| Waiver chấp nhận | Cả 79 |', '| Waiver từ chối và lý do | Không có |', '']
for title, note, verdict, ns in GROUPS:
    o += ['## %s (%d)' % (title, len(ns)), '', '%s. Ý kiến AI: **%s**.' % (note, verdict), '', '| # | Luật | Vị trí | Cảnh báo | Lý do |', '|---|---|---|---|---|']
    for n in ns:
        r, a = rows[n], aud[n]
        assert (r[1], r[3]) == (a['rule'], str(a['line'])), n
        msg = re.sub(r"Operator (\w+) expects (.+?) bits on the (.+?), but .*? generates (\d+) bits\.", r'\1: cần \2 bit, có \4 bit', '; '.join(a['messages'])) or '(không còn)'
        o.append('| %d | %s | `%s:%s` | %s | %s |' % (n, r[1], r[2], r[3], msg.replace('|', '\\|'), re.sub(r' (Reason corrected|Added) for BUG-\d+, 2026-12-23\.', '', r[4])))
    o.append('')
(W / 'waiver_review_sheet.md').write_text('\n'.join(o), encoding='utf-8', newline='\n')
