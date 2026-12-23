#!/usr/bin/env python3
# AI-GENERATED (Claude Opus 5.6). BUG-005: corrects waiver reasons that do not describe the waived line. Rule, file and
# line stay the same; the .vlt file is not changed.
from pathlib import Path
F = Path(__file__).resolve().parents[5] / 'rtl/rv32_profile/lint/rv32_upstream_waivers.md'
NAPOT = 'Svnapot term (64 KiB pages, third VPN level); SvnapotEn = 0 in this configuration, so it is not selected (upstream).'
RVH = 'Second page-size level inside if (RVH); RVH = 0 in this configuration, so the branch is not selected (upstream).'
NEW = {6: NAPOT, 7: NAPOT, 8: NAPOT, 68: NAPOT, 64: RVH, 65: RVH, 66: RVH, 67: RVH,
       17: 'xperm4 nibble index: the 6-bit expression is wider than the 5-bit select of a 32-bit operand; the compare with XLEN/4 limits it to 28, so no used bit is lost.',
       24: 'aes32 byte select, active when XLEN=32: operand_b shifted right by 0, 8, 16 or 24; the assignment to the 8-bit sbox_in keeps the wanted byte.',
       52: 'FP status flags in the 64-bit pattern {59 zeros, 5 flags} assigned to the 32-bit cause; only zero bits are dropped.',
       12: 'AMO result: the word arm is sign-extended to 64 bits, the other arm is the 32-bit read data; the core uses the low 32 bits, which hold the word in both arms.',
       13: 'Assertion only: the 2-bit RV32 alignment field is compared with 5, which is always true, so this assertion checks nothing on RV32.',
       14: 'Assertion only: the 2-bit RV32 alignment field is compared with 7, which is always true, so this assertion checks nothing on RV32.',
       57: 'tval padding to 64 bits inside if (SuperscalarEn); SuperscalarEn = 0 in this configuration, so the branch is not selected (upstream).',
       62: 'Unsized constant 1 in a fetch-address concatenation: the sum becomes 32 bits wide, the result 34 bits; the low 32 bits kept in npc_d are the next aligned address (upstream).'}
b = F.read_bytes(); nl = '\r\n' if b'\r\n' in b else '\n'; L = b.decode('utf-8').split(nl); n = 0
for i, ln in enumerate(L):
    c = ln.split(' | ')
    k = c[0].strip('| ')
    if k.isdigit() and int(k) in NEW and len(c) == 5:
        L[i] = ' | '.join(c[:4] + [NEW[int(k)] + ' Reason corrected for BUG-005, 2026-12-23. |']); n += 1
assert n == len(NEW), n
F.write_bytes(nl.join(L).encode('utf-8'))
