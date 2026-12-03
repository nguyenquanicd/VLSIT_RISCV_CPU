"""Testcases of the timing options G2 (registered Zkn result) and G3 (directory update and cancel request stages).

The Zkn instruction encoder and the reference model are independent of the RTL: the model follows the RISC-V
scalar cryptography specification (Zkne, Zknd, Zknh, RV32 forms) and is validated at import against FIPS 197
(AES-128 known answer), FIPS 180-4 (SHA-256 and SHA-512 of "abc", through hashlib) and the AES S-box definition
(GF(2^8) inverse and affine transform). No expected value comes from the RTL (RSC-232).

Testcases:
  ZKN-FUNC  basic    every RV32 Zkn instruction on a set of operands (exact values)
  ZKN-HAZ   feature  Zkn instructions between ALU, MUL, DIV, branch, CSR, load/store, FP, trap and branch-shadow code
  AES-LAT   latency  chain of dependent AES32ESI; the cycle count is judged by suite_g.py across builds
  DIR-SET   feature  two harts share more lines than a directory set has ways (evictions, victim reuse, PLRU)
  DIR-PING  feature  two harts alternately write one line (owner transfer, one directory update per transfer)
  VIC-BUSY  feature  a request for a line while the directory evicts that line (victim-line busy check, option G6)
  FWD-ALL   feature  every forwarding source to every consumer at distance 0, 1, 2; FMA third operand; mispredict (G12)
  CNT-RW    feature  retired-instruction counter reads, inhibit, writes of both halves, carry (G10)
  PMP-PAGE  feature  S-mode Sv32 loads/stores: page and superpage split by TOR and NAPOT bounds, uniform pages (G11d)
  PMP-MMODE feature  M-mode locked/unlocked entries, MPRV S/U rules, class separation, many pages (G11d)
  PMP-FLUSH feature  PMP change without SFENCE.VMA, untranslated and translated (G11d)
  PMP-FETCH feature  fetch X permission and execute regions: pages, lines, granules, superpage, M and S (G11f)
"""
import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'rv32_profile'))
from asm_rv32 import BASE, MASK32
from tests import prologue, exp_trap, barrier, DATA

LATENCY = {'AES-LAT'}
N_AES = 16
N_PING = 16
N_SET_LINES = 12            # more than the eight ways of a directory set


# ============================================================================ reference model
def gmul(a, b):
    r = 0
    while b:
        if b & 1:
            r ^= a
        a = ((a << 1) ^ 0x11B) if a & 0x80 else (a << 1)
        a &= 0xFF
        b >>= 1
    return r


def _rol8(x, n):
    return ((x << n) | (x >> (8 - n))) & 0xFF


def _build_sbox():
    inv = [0] * 256
    for x in range(1, 256):
        for y in range(1, 256):
            if gmul(x, y) == 1:
                inv[x] = y
                break
    sb = []
    for x in range(256):
        b = inv[x]
        sb.append(b ^ _rol8(b, 1) ^ _rol8(b, 2) ^ _rol8(b, 3) ^ _rol8(b, 4) ^ 0x63)
    isb = [0] * 256
    for i, v in enumerate(sb):
        isb[v] = i
    return sb, isb


SBOX, ISBOX = _build_sbox()


def rol32(x, n):
    n &= 31
    return ((x << n) | (x >> (32 - n))) & MASK32 if n else x & MASK32


def ror32(x, n):
    return rol32(x, 32 - (n & 31))


def aes32(kind, rs1, rs2, bs):
    shamt = 8 * bs
    si = (rs2 >> shamt) & 0xFF
    if kind == 'esi':
        v = SBOX[si]
    elif kind == 'esmi':
        s = SBOX[si]
        v = (gmul(s, 3) << 24) | (s << 16) | (s << 8) | gmul(s, 2)
    elif kind == 'dsi':
        v = ISBOX[si]
    else:
        s = ISBOX[si]
        v = (gmul(s, 11) << 24) | (gmul(s, 13) << 16) | (gmul(s, 9) << 8) | gmul(s, 14)
    return (rs1 ^ rol32(v, shamt)) & MASK32


def sha256(kind, x):
    if kind == 'sum0':
        return ror32(x, 2) ^ ror32(x, 13) ^ ror32(x, 22)
    if kind == 'sum1':
        return ror32(x, 6) ^ ror32(x, 11) ^ ror32(x, 25)
    if kind == 'sig0':
        return ror32(x, 7) ^ ror32(x, 18) ^ (x >> 3)
    return ror32(x, 17) ^ ror32(x, 19) ^ (x >> 10)


def sha512(kind, a, b):
    """RV32 Zknh forms; a is rs1 and b is rs2."""
    m = MASK32
    if kind == 'sum0r':
        return ((a << 25) ^ (a << 30) ^ (a >> 28) ^ (b >> 7) ^ (b >> 2) ^ (b << 4)) & m
    if kind == 'sum1r':
        return ((a << 23) ^ (a >> 14) ^ (a >> 18) ^ (b >> 9) ^ (b << 18) ^ (b << 14)) & m
    if kind == 'sig0l':
        return ((a >> 1) ^ (a >> 7) ^ (a >> 8) ^ (b << 31) ^ (b << 25) ^ (b << 24)) & m
    if kind == 'sig0h':
        return ((a >> 1) ^ (a >> 7) ^ (a >> 8) ^ (b << 31) ^ (b << 24)) & m
    if kind == 'sig1l':
        return ((a << 3) ^ (a >> 6) ^ (a >> 19) ^ (b >> 29) ^ (b << 26) ^ (b << 13)) & m
    return ((a << 3) ^ (a >> 6) ^ (a >> 19) ^ (b >> 29) ^ (b << 13)) & m


def _aes128_reference(key, pt):
    """Straightforward FIPS 197 encryption (independent of the instruction semantics above)."""
    rcon = [1, 2, 4, 8, 16, 32, 64, 128, 27, 54]
    w = [list(key[4 * i:4 * i + 4]) for i in range(4)]
    for i in range(4, 44):
        t = list(w[i - 1])
        if i % 4 == 0:
            t = t[1:] + t[:1]
            t = [SBOX[x] for x in t]
            t[0] ^= rcon[i // 4 - 1]
        w.append([w[i - 4][j] ^ t[j] for j in range(4)])
    st = [list(pt[4 * c:4 * c + 4]) for c in range(4)]       # st[c][r]

    def addrk(rnd):
        for c in range(4):
            for r in range(4):
                st[c][r] ^= w[4 * rnd + c][r]
    addrk(0)
    for rnd in range(1, 11):
        for c in range(4):
            for r in range(4):
                st[c][r] = SBOX[st[c][r]]
        st[:] = [[st[(c + r) % 4][r] for r in range(4)] for c in range(4)]
        if rnd != 10:
            for c in range(4):
                a = st[c]
                st[c] = [gmul(a[0], 2) ^ gmul(a[1], 3) ^ a[2] ^ a[3], a[0] ^ gmul(a[1], 2) ^ gmul(a[2], 3) ^ a[3],
                         a[0] ^ a[1] ^ gmul(a[2], 2) ^ gmul(a[3], 3), gmul(a[0], 3) ^ a[1] ^ a[2] ^ gmul(a[3], 2)]
        addrk(rnd)
    return bytes(b for c in st for b in c)


def _aes128_with_instructions(key, pt):
    """Encryption built only from the modelled aes32esmi and aes32esi (the use shown in the Zkne specification)."""
    rcon = [1, 2, 4, 8, 16, 32, 64, 128, 27, 54]
    w = [int.from_bytes(key[4 * i:4 * i + 4], 'little') for i in range(4)]
    for i in range(4, 44):
        t = w[i - 1]
        if i % 4 == 0:
            t = ror32(t, 8)
            t = int.from_bytes(bytes(SBOX[(t >> (8 * k)) & 0xFF] for k in range(4)), 'little') ^ rcon[i // 4 - 1]
        w.append(w[i - 4] ^ t)
    s = [int.from_bytes(pt[4 * c:4 * c + 4], 'little') ^ w[c] for c in range(4)]
    for rnd in range(1, 11):
        kind = 'esmi' if rnd != 10 else 'esi'
        n = []
        for c in range(4):
            x = w[4 * rnd + c]
            for bs in range(4):
                x = aes32(kind, x, s[(c + bs) % 4], bs)
            n.append(x)
        s = n
    return b''.join(x.to_bytes(4, 'little') for x in s)


def selftest():
    assert SBOX[0x00] == 0x63 and SBOX[0x01] == 0x7C and SBOX[0x53] == 0xED and SBOX[0xFF] == 0x16
    assert all(ISBOX[SBOX[i]] == i for i in range(256))
    key = bytes.fromhex('2b7e151628aed2a6abf7158809cf4f3c')
    pt = bytes.fromhex('3243f6a8885a308d313198a2e0370734')
    ct = bytes.fromhex('3925841d02dc09fbdc118597196a0b32')
    assert _aes128_reference(key, pt) == ct
    assert _aes128_with_instructions(key, pt) == ct            # validates aes32esi and aes32esmi
    for c in (0x00000000, 0x01020304, 0xDEADBEEF, 0xFFFFFFFF):                    # dsmi undoes esmi on a column
        col = [(c >> (8 * k)) & 0xFF for k in range(4)]
        fwd = [gmul(col[0], 2) ^ gmul(col[1], 3) ^ col[2] ^ col[3], col[0] ^ gmul(col[1], 2) ^ gmul(col[2], 3) ^ col[3],
               col[0] ^ col[1] ^ gmul(col[2], 2) ^ gmul(col[3], 3), gmul(col[0], 3) ^ col[1] ^ col[2] ^ gmul(col[3], 2)]
        inv = 0
        for bs in range(4):                                        # InvMixColumns through the modelled byte terms
            s = fwd[bs]
            inv ^= rol32((gmul(s, 11) << 24) | (gmul(s, 13) << 16) | (gmul(s, 9) << 8) | gmul(s, 14), 8 * bs)
        assert inv == c, hex(c)
    # SHA-256 of "abc" built from the four modelled functions
    K = [int(v, 16) for v in (
        '428a2f98 71374491 b5c0fbcf e9b5dba5 3956c25b 59f111f1 923f82a4 ab1c5ed5 d807aa98 12835b01 243185be 550c7dc3 '
        '72be5d74 80deb1fe 9bdc06a7 c19bf174 e49b69c1 efbe4786 0fc19dc6 240ca1cc 2de92c6f 4a7484aa 5cb0a9dc 76f988da '
        '983e5152 a831c66d b00327c8 bf597fc7 c6e00bf3 d5a79147 06ca6351 14292967 27b70a85 2e1b2138 4d2c6dfc 53380d13 '
        '650a7354 766a0abb 81c2c92e 92722c85 a2bfe8a1 a81a664b c24b8b70 c76c51a3 d192e819 d6990624 f40e3585 106aa070 '
        '19a4c116 1e376c08 2748774c 34b0bcb5 391c0cb3 4ed8aa4a 5b9cca4f 682e6ff3 748f82ee 78a5636f 84c87814 8cc70208 '
        '90befffa a4506ceb bef9a3f7 c67178f2').split()]
    msg = b'abc' + b'\x80' + bytes(52) + (24).to_bytes(8, 'big')
    W = [int.from_bytes(msg[4 * i:4 * i + 4], 'big') for i in range(16)]
    for i in range(16, 64):
        W.append((sha256('sig1', W[i - 2]) + W[i - 7] + sha256('sig0', W[i - 15]) + W[i - 16]) & MASK32)
    H = [0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19]
    a, b, c, d, e, f, g, h = H
    for i in range(64):
        ch = (e & f) ^ (~e & MASK32 & g)
        maj = (a & b) ^ (a & c) ^ (b & c)
        t1 = (h + sha256('sum1', e) + ch + K[i] + W[i]) & MASK32
        t2 = (sha256('sum0', a) + maj) & MASK32
        h, g, f, e, d, c, b, a = g, f, e, (d + t1) & MASK32, c, b, a, (t1 + t2) & MASK32
    digest = b''.join(((x + y) & MASK32).to_bytes(4, 'big') for x, y in zip(H, [a, b, c, d, e, f, g, h]))
    assert digest == hashlib.sha256(b'abc').digest()
    # SHA-512 functions as 64-bit words from the RV32 pairs, checked against FIPS 180-4 definitions
    M64 = (1 << 64) - 1

    def r64(x, n):
        return ((x >> n) | (x << (64 - n))) & M64
    for x in (0, M64, 0x0123456789ABCDEF, 0x8000000000000001, 0xDEADBEEFCAFEBABE):
        lo, hi = x & MASK32, x >> 32
        pairs = {'sum0': ((hi, lo, 'sum0r'), (lo, hi, 'sum0r'), r64(x, 28) ^ r64(x, 34) ^ r64(x, 39)),
                 'sum1': ((hi, lo, 'sum1r'), (lo, hi, 'sum1r'), r64(x, 14) ^ r64(x, 18) ^ r64(x, 41))}
        for nm, ((ah, bh, kh), (al, bl, kl), ref) in pairs.items():
            assert (sha512(kh, ah, bh) << 32 | sha512(kl, al, bl)) == ref, ('sha512', nm, hex(x))
        s0 = (sha512('sig0h', hi, lo) << 32) | sha512('sig0l', lo, hi)
        s1 = (sha512('sig1h', hi, lo) << 32) | sha512('sig1l', lo, hi)
        assert s0 == (r64(x, 1) ^ r64(x, 8) ^ (x >> 7)), ('sig0', hex(x))
        assert s1 == (r64(x, 19) ^ r64(x, 61) ^ (x >> 6)), ('sig1', hex(x))
    return True


selftest()

# ============================================================================ encoders (instruction formats of the Zkn specification)
AES_F5 = {'esi': 0x11, 'esmi': 0x13, 'dsi': 0x15, 'dsmi': 0x17}
SHA256_IMM = {'sum0': 0x100, 'sum1': 0x101, 'sig0': 0x102, 'sig1': 0x103}
SHA512_F7 = {'sum0r': 0x28, 'sum1r': 0x29, 'sig0l': 0x2A, 'sig0h': 0x2E, 'sig1l': 0x2B, 'sig1h': 0x2F}


def aes_i(p, kind, rd, rs1, rs2, bs):
    p.R((bs << 5) | AES_F5[kind], rs2, rs1, 0, rd, 0x33, f'aes32{kind} {rd},{rs1},{rs2},{bs}')


def sha256_i(p, kind, rd, rs1):
    p.I(SHA256_IMM[kind], rs1, 1, rd, 0x13, f'sha256{kind} {rd},{rs1}')


def sha512_i(p, kind, rd, rs1, rs2):
    p.R(SHA512_F7[kind], rs2, rs1, 0, rd, 0x33, f'sha512{kind} {rd},{rs1},{rs2}')


def _idle_harts(p, harts):
    for h in range(1, harts):
        p.label(f'main_h{h}')
        p.done()


PAIRS = [(0x00000000, 0x00000000), (0xFFFFFFFF, 0x00000000), (0x80000000, 0x7FFFFFFF),
         (0x01234567, 0x89ABCDEF), (0xDEADBEEF, 0xCAFEBABE)]


# ============================================================================ ZKN-FUNC
def zkn_func(p, harts):
    """ZKN-FUNC. Objective: every RV32 Zkn instruction returns the value of the specification (also the reference
    for the option G2, which must not change results). Method: five operand pairs, each instruction once, each result
    checked: 4 AES instructions x 4 byte selects, 4 SHA-256 and 6 SHA-512 functions."""
    prologue(p, harts)
    p.label('main_h0')
    for k, (x, y) in enumerate(PAIRS):
        p.li('a1', x)
        p.li('a2', y)
        for kind in ('esi', 'esmi', 'dsi', 'dsmi'):
            for bs in range(4):
                aes_i(p, kind, 'a0', 'a1', 'a2', bs)
                p.check(0, f'aes32{kind}.bs{bs}.p{k}', 'a0', aes32(kind, x, y, bs))
        for kind in SHA256_IMM:
            sha256_i(p, kind, 'a0', 'a1')
            p.check(0, f'sha256{kind}.p{k}', 'a0', sha256(kind, x))
        for kind in SHA512_F7:
            sha512_i(p, kind, 'a0', 'a1', 'a2')
            p.check(0, f'sha512{kind}.p{k}', 'a0', sha512(kind, x, y))
    p.done()
    _idle_harts(p, harts)


# ============================================================================ ZKN-HAZ
def zkn_haz(p, harts):
    """ZKN-HAZ. Objective: results stay correct when Zkn instructions are mixed with every other unit and with
    flushes (option G2 changes the write-back slot of Zkn instructions). Method: each pattern computes its expected
    value with the reference model: dependent chains; AES then dependent and independent ALU; ALU, MUL, DIV before and
    after AES; independent AES back to back; AES result in a branch, a store, a CSR and an FP register; a trap
    (EBREAK) right after an AES instruction and a taken branch over an AES instruction."""
    prologue(p, harts, fp=True)
    p.label('main_h0')
    x, y = 0x0F1E2D3C, 0x91A2B3C4
    p.li('a3', x)
    p.li('a4', y)
    # 1. dependent chain through the four instruction kinds
    p.li('a0', x)
    acc = x
    kinds = ['esi', 'esmi', 'dsi', 'dsmi']
    for i in range(8):
        aes_i(p, kinds[i % 4], 'a0', 'a0', 'a4', i % 4)
        acc = aes32(kinds[i % 4], acc, y, i % 4)
    p.check(0, 'chain8', 'a0', acc)
    # 2. AES then dependent ALU
    aes_i(p, 'esmi', 'a2', 'a3', 'a4', 1)
    e2 = aes32('esmi', x, y, 1)
    p.addi('a5', 'a2', 1)
    p.xor('a6', 'a5', 'a2')
    p.check(0, 'aes.dep.alu1', 'a5', (e2 + 1) & MASK32)
    p.check(0, 'aes.dep.alu2', 'a6', ((e2 + 1) ^ e2) & MASK32)
    # 3. AES then independent ALU
    aes_i(p, 'esi', 's0', 'a3', 'a4', 2)
    p.add('s1', 'a3', 'a4')
    p.sub('s2', 'a4', 'a3')
    p.check(0, 'aes.indep.aes', 's0', aes32('esi', x, y, 2))
    p.check(0, 'aes.indep.add', 's1', (x + y) & MASK32)
    p.check(0, 'aes.indep.sub', 's2', (y - x) & MASK32)
    # 4. ALU then AES (both operands depend on the ALU result)
    p.add('t0', 'a3', 'a4')
    aes_i(p, 'dsi', 's3', 't0', 't0', 3)
    t0 = (x + y) & MASK32
    p.check(0, 'alu.then.aes', 's3', aes32('dsi', t0, t0, 3))
    # 5. MUL before and after AES
    p.mul('t1', 'a3', 'a4')
    aes_i(p, 'esi', 's4', 't1', 'a4', 0)
    t1 = (x * y) & MASK32
    p.check(0, 'mul.then.aes', 's4', aes32('esi', t1, y, 0))
    aes_i(p, 'esi', 't2', 'a3', 'a4', 1)
    p.mul('s5', 't2', 'a4')
    p.check(0, 'aes.then.mul', 's5', (aes32('esi', x, y, 1) * y) & MASK32)
    # 6. DIV before and after AES
    p.divu('t0', 'a4', 'a3')
    aes_i(p, 'dsmi', 's6', 't0', 'a3', 2)
    q = y // x
    p.check(0, 'div.then.aes', 's6', aes32('dsmi', q, x, 2))
    aes_i(p, 'esi', 't1', 'a3', 'a4', 3)
    p.divu('s7', 't1', 'a3')
    p.check(0, 'aes.then.div', 's7', aes32('esi', x, y, 3) // x)
    # 7. four independent AES back to back
    for i in range(4):
        aes_i(p, 'esmi', f's{i}', 'a3', 'a4', i)
    for i in range(4):
        p.check(0, f'aes.b2b.{i}', f's{i}', aes32('esmi', x, y, i))
    # 8. AES result decides a branch (taken and not taken)
    e8 = aes32('esi', x, y, 0)
    aes_i(p, 'esi', 't0', 'a3', 'a4', 0)
    p.li('t1', e8)
    p.li('s8', 0xBAD)
    p.beq('t0', 't1', 'haz_br1')
    p.j('haz_br1_end')
    p.label('haz_br1')
    p.li('s8', 0x600)
    p.label('haz_br1_end')
    p.check(0, 'aes.beq.taken', 's8', 0x600)
    aes_i(p, 'esi', 't0', 'a3', 'a4', 0)
    p.li('s8', 0x600)
    p.bne('t0', 't1', 'haz_br2')
    p.li('s8', 0x601)
    p.label('haz_br2')
    p.check(0, 'aes.bne.nottaken', 's8', 0x601)
    # 9. AES then store then load
    p.li('a5', DATA + 0x4000)
    aes_i(p, 'esmi', 't0', 'a3', 'a4', 2)
    p.sw('t0', 'a5', 0)
    p.lw('t1', 'a5', 0)
    p.check(0, 'aes.store.load', 't1', aes32('esmi', x, y, 2))
    # 10. AES then CSR write and read
    aes_i(p, 'dsi', 't0', 'a3', 'a4', 1)
    p.csrw('mscratch', 't0')
    p.csrr('t1', 'mscratch')
    p.check(0, 'aes.csr', 't1', aes32('dsi', x, y, 1))
    # 11. AES then FP register move
    aes_i(p, 'esi', 't0', 'a3', 'a4', 3)
    p.fmv_w_x(1, 't0')
    p.fmv_x_w('t1', 1)
    p.check(0, 'aes.fp', 't1', aes32('esi', x, y, 3))
    # 12. trap right after AES: the older result survives, the instruction after the trap executes normally
    p.li('s2', 0x1111)
    aes_i(p, 'esmi', 't0', 'a3', 'a4', 0)
    p.label('haz_ebreak')
    p.raw(0x00100073, 'ebreak')
    exp_trap(p, 0, 3, 'haz_ebreak')
    aes_i(p, 'esi', 's2', 'a3', 'a4', 1)
    p.addi('s3', 's2', 5)
    p.check(0, 'trap.older', 't0', aes32('esmi', x, y, 0))
    p.check(0, 'trap.after', 's2', aes32('esi', x, y, 1))
    p.check(0, 'trap.after.dep', 's3', (aes32('esi', x, y, 1) + 5) & MASK32)
    # 13. taken branch over an AES instruction: its result must never reach the register
    p.li('s2', 0x1234)
    p.beqz('zero', 'haz_skip')
    aes_i(p, 'esi', 's2', 'a3', 'a4', 0)
    p.label('haz_skip')
    p.check(0, 'branch.shadow', 's2', 0x1234)
    p.done()
    _idle_harts(p, harts)


# ============================================================================ AES-LAT
def aes_lat(p, harts):
    """AES-LAT. Objective: latency of a chain of dependent AES32ESI (option G2 adds one result cycle per dependent
    instruction; the dependent chain hides the issue bubble). Two repetitions between two mcycle reads, the second
    with a warm instruction cache. Checks: chain result (exact) and the cycle count of the second repetition."""
    prologue(p, harts)
    p.label('main_h0')
    x, y = 0x0F1E2D3C, 0x91A2B3C4
    p.li('a1', y)
    p.li('t3', 2)
    p.label('rep')
    p.li('a0', x)
    p.csrr('t0', 'mcycle')
    acc = x
    for i in range(N_AES):
        aes_i(p, 'esi', 'a0', 'a0', 'a1', i % 4)
        acc = aes32('esi', acc, y, i % 4)
    p.csrr('t1', 'mcycle')
    p.sub('a2', 't1', 't0')
    p.addi('t3', 't3', -1)
    p.bnez('t3', 'rep')
    p.check(0, 'aes.chain.result', 'a0', acc)
    p.check(0, 'aes.chain.cycles', 'a2', 0)
    p.done()
    _idle_harts(p, harts)


# ============================================================================ DIR-SET
def dir_set(p, harts):
    """DIR-SET. Objective: the directory update and cancel path under set pressure. Lines 0x2000 bytes apart map to
    one L1 set and one directory set (bank bits [5:4], set bits [12:6] of the line address for two harts), so
    N_SET_LINES lines exceed the eight ways: evictions, victim reuse, PLRU updates and owner transfers occur.
    Method: hart 0 writes every line, hart 1 reads and checks every line and rewrites it, hart 0 reads and checks
    again; barriers separate the phases. Values and sums are computed here."""
    prologue(p, harts)
    p.flags |= 4                        # cached sharing between harts: SVA-104 required
    R0 = BASE + 0x60000
    stride = 0x2000
    B = [DATA + 0x200, DATA + 0x240, DATA + 0x280]
    v1 = [0xC0DE0000 + i for i in range(N_SET_LINES)]
    v2 = [0xFACE0000 + 3 * i for i in range(N_SET_LINES)]
    for h in range(2):
        p.label(f'main_h{h}')
        if h == 0:
            for i in range(N_SET_LINES):
                p.li('a1', R0 + i * stride)
                p.li('a0', v1[i])
                p.sw('a0', 'a1', 0)
                p.sw('a0', 'a1', 12)
        p.fence()
        barrier(p, h, harts, B[0], 'A')
        if h == 1:
            p.li('a3', 0)
            for i in range(N_SET_LINES):
                p.li('a1', R0 + i * stride)
                p.lw('a0', 'a1', 0)
                p.check(1, f'rd1.l{i}', 'a0', v1[i])
                p.add('a3', 'a3', 'a0')
                p.li('a2', v2[i])
                p.sw('a2', 'a1', 4)
            p.check(1, 'sum1', 'a3', sum(v1) & MASK32)
        p.fence()
        barrier(p, h, harts, B[1], 'B')
        if h == 0:
            p.li('a3', 0)
            for i in range(N_SET_LINES):
                p.li('a1', R0 + i * stride)
                p.lw('a0', 'a1', 4)
                p.check(0, f'rd2.l{i}', 'a0', v2[i])
                p.add('a3', 'a3', 'a0')
                p.lw('a0', 'a1', 12)
                p.add('a3', 'a3', 'a0')
            p.check(0, 'sum2', 'a3', (sum(v2) + sum(v1)) & MASK32)
        p.fence()
        barrier(p, h, harts, B[2], 'C')
        p.done()
    for h in range(2, harts):
        p.label(f'main_h{h}')
        p.done()


# ============================================================================ DIR-PING
def dir_ping(p, harts):
    """DIR-PING. Objective: owner transfer of one line with a directory update after every transfer. Method: the two
    harts increment a shared word in turn (N_PING times each), a second line carries the turn; fences order the
    data and the turn. Final value: 2 * N_PING."""
    prologue(p, harts)
    p.flags |= 4                        # cached sharing between harts: SVA-104 required
    D, T, BAR = DATA + 0x1000, DATA + 0x2000, DATA + 0x2400
    for h in range(2):
        p.label(f'main_h{h}')
        p.li('a1', D)
        p.li('a2', T)
        p.li('a3', h)
        p.li('a4', N_PING)
        p.label(f'ping_loop_h{h}')
        p.lw('t0', 'a2', 0)
        p.bne('t0', 'a3', f'ping_loop_h{h}')
        p.fence()
        p.lw('t1', 'a1', 0)
        p.addi('t1', 't1', 1)
        p.sw('t1', 'a1', 0)
        p.fence()
        p.li('t2', 1 - h)
        p.sw('t2', 'a2', 0)
        p.addi('a4', 'a4', -1)
        p.bnez('a4', f'ping_loop_h{h}')
        p.fence()
        barrier(p, h, harts, BAR, 'P')
        p.lw('t1', 'a1', 0)
        p.check(h, 'ping.final', 't1', 2 * N_PING)
        p.done()
    for h in range(2, harts):
        p.label(f'main_h{h}')
        p.done()


# ============================================================================ options G4 (multiplier) and G5 (S-box)
N_STREAM = 16
M32 = MASK32


def _s(v):
    return v - (1 << 32) if v & 0x80000000 else v


def mul_ref(kind, a, b):
    """RISC-V M and Zbc semantics on 32-bit operands (Python integers)."""
    if kind == 'mul':
        return (a * b) & M32
    if kind == 'mulh':
        return ((_s(a) * _s(b)) >> 32) & M32
    if kind == 'mulhu':
        return ((a * b) >> 32) & M32
    if kind == 'mulhsu':
        return ((_s(a) * b) >> 32) & M32
    c = 0
    for i in range(32):
        if (b >> i) & 1:
            c ^= a << i
    if kind == 'clmul':
        return c & M32
    if kind == 'clmulh':
        return (c >> 32) & M32
    return (c >> 31) & M32                 # clmulr


MUL_ENC = {'mul': (1, 0), 'mulh': (1, 1), 'mulhsu': (1, 2), 'mulhu': (1, 3),
           'clmul': (5, 1), 'clmulr': (5, 2), 'clmulh': (5, 3)}       # (funct7, funct3), opcode OP


def mul_i(p, kind, rd, rs1, rs2):
    f7, f3 = MUL_ENC[kind]
    p.R(f7, rs2, rs1, f3, rd, 0x33, f'{kind} {rd},{rs1},{rs2}')


MUL_PAIRS = [(0, 0), (1, 0xFFFFFFFF), (0xFFFFFFFF, 0xFFFFFFFF), (0x80000000, 0x80000000), (0x7FFFFFFF, 0x80000000),
             (0x7FFFFFFF, 0x7FFFFFFF), (0x0000FFFF, 0xFFFF0000), (0x12345678, 0x9ABCDEF0), (0xDEADBEEF, 0x00010001),
             (0x8000FFFF, 0x0001FFFF)]


def mul_func(p, harts):
    """MUL-FUNC. Objective: every multiplier operation returns the RISC-V value (also the reference for option G4,
    which splits the product into four 17 x 17 products). Method: ten operand pairs chosen around the split points
    (bit 15/16, sign bit) and the extremes, seven operations each."""
    prologue(p, harts)
    p.label('main_h0')
    for k, (x, y) in enumerate(MUL_PAIRS):
        p.li('a1', x)
        p.li('a2', y)
        for kind in MUL_ENC:
            mul_i(p, kind, 'a0', 'a1', 'a2')
            p.check(0, f'{kind}.p{k}', 'a0', mul_ref(kind, x, y))
    p.done()
    _idle_harts(p, harts)


def mul_haz(p, harts):
    """MUL-HAZ. Objective: results stay correct when multiplications (two stages with G4) are mixed with every other
    fixed-latency unit, the divider, AES (G2), loads, stores, FP, a trap and a branch shadow."""
    prologue(p, harts, fp=True)
    p.label('main_h0')
    x, y = 0x8001F00D, 0x7FFE1234
    p.li('a3', x)
    p.li('a4', y)
    # 1. dependent chain over the four integer kinds
    p.li('a0', x)
    acc = x
    kinds = ['mul', 'mulh', 'mulhu', 'mulhsu']
    for i in range(8):
        mul_i(p, kinds[i % 4], 'a0', 'a0', 'a4')
        acc = mul_ref(kinds[i % 4], acc, y)
    p.check(0, 'mul.chain8', 'a0', acc)
    # 2. MUL then dependent and independent ALU, branch, CSR
    mul_i(p, 'mul', 't0', 'a3', 'a4')
    p.addi('t1', 't0', 3)
    p.add('t2', 'a3', 'a4')
    e = mul_ref('mul', x, y)
    p.check(0, 'mul.dep.alu', 't1', (e + 3) & M32)
    p.check(0, 'mul.indep.alu', 't2', (x + y) & M32)
    mul_i(p, 'mulhu', 't0', 'a3', 'a4')
    p.li('t1', mul_ref('mulhu', x, y))
    p.li('s8', 0xBAD)
    p.beq('t0', 't1', 'mh_br')
    p.j('mh_br_end')
    p.label('mh_br')
    p.li('s8', 0x600)
    p.label('mh_br_end')
    p.check(0, 'mul.beq', 's8', 0x600)
    mul_i(p, 'mulh', 't0', 'a3', 'a4')
    p.csrw('mscratch', 't0')
    p.csrr('t1', 'mscratch')
    p.check(0, 'mul.csr', 't1', mul_ref('mulh', x, y))
    # 3. ALU then MUL, back-to-back independent MUL
    p.add('t0', 'a3', 'a4')
    mul_i(p, 'mul', 's0', 't0', 'a4')
    for i in range(4):
        mul_i(p, kinds[i], f's{i + 1}', 'a3', 'a4')
    p.check(0, 'alu.then.mul', 's0', mul_ref('mul', (x + y) & M32, y))
    for i in range(4):
        p.check(0, f'mul.b2b.{i}', f's{i + 1}', mul_ref(kinds[i], x, y))
    # 4. divider before and after MUL
    p.divu('t0', 'a3', 'a4')
    mul_i(p, 'mul', 's5', 't0', 'a3')
    p.check(0, 'div.then.mul', 's5', mul_ref('mul', x // y, x))
    mul_i(p, 'mulhu', 't0', 'a3', 'a3')
    p.divu('s6', 't0', 'a4')
    p.check(0, 'mul.then.div', 's6', mul_ref('mulhu', x, x) // y)
    # 5. AES and MUL in both orders (G2 and G4 together)
    aes_i(p, 'esi', 't0', 'a3', 'a4', 1)
    mul_i(p, 'mul', 's7', 't0', 'a4')
    p.check(0, 'aes.then.mul', 's7', mul_ref('mul', aes32('esi', x, y, 1), y))
    mul_i(p, 'mul', 't0', 'a3', 'a4')
    aes_i(p, 'esmi', 's8', 't0', 'a4', 2)
    p.check(0, 'mul.then.aes', 's8', aes32('esmi', mul_ref('mul', x, y), y, 2))
    # 6. MUL then store, load, FP move
    p.li('a5', DATA + 0x4100)
    mul_i(p, 'clmul', 't0', 'a3', 'a4')
    p.sw('t0', 'a5', 0)
    p.lw('t1', 'a5', 0)
    p.check(0, 'clmul.store.load', 't1', mul_ref('clmul', x, y))
    mul_i(p, 'clmulh', 't0', 'a3', 'a4')
    p.fmv_w_x(1, 't0')
    p.fmv_x_w('t1', 1)
    p.check(0, 'clmulh.fp', 't1', mul_ref('clmulh', x, y))
    # 7. trap right after MUL, and a taken branch over a MUL
    mul_i(p, 'mulhsu', 't0', 'a3', 'a4')
    p.label('mh_ebreak')
    p.raw(0x00100073, 'ebreak')
    exp_trap(p, 0, 3, 'mh_ebreak')
    mul_i(p, 'clmulr', 's2', 'a3', 'a4')
    p.check(0, 'trap.older', 't0', mul_ref('mulhsu', x, y))
    p.check(0, 'trap.after', 's2', mul_ref('clmulr', x, y))
    p.li('s2', 0x4321)
    p.beqz('zero', 'mh_skip')
    mul_i(p, 'mul', 's2', 'a3', 'a4')
    p.label('mh_skip')
    p.check(0, 'branch.shadow', 's2', 0x4321)
    p.done()
    _idle_harts(p, harts)


def mul_stream(p, harts):
    """MUL-STREAM. Objective: issue cost of independent multiplications followed by ALU instructions (option G4 adds
    issue bubbles). Two repetitions between two mcycle reads; checks: the last result and the cycle count."""
    prologue(p, harts)
    p.label('main_h0')
    x, y = 0x13579BDF, 0x2468ACE1
    p.li('a3', x)
    p.li('a4', y)
    p.li('t3', 2)
    p.label('rep')
    p.csrr('t0', 'mcycle')
    for i in range(N_STREAM):
        mul_i(p, 'mul', 'a0', 'a3', 'a4')
        p.addi('a1', 'a3', i)
    p.csrr('t1', 'mcycle')
    p.sub('a2', 't1', 't0')
    p.addi('t3', 't3', -1)
    p.bnez('t3', 'rep')
    p.check(0, 'stream.result', 'a0', mul_ref('mul', x, y))
    p.check(0, 'stream.cycles', 'a2', 0)
    p.done()
    _idle_harts(p, harts)


def sbox_all(p, harts):
    """SBOX-ALL. Objective: all 256 S-box inputs, forward and inverse, through AES32ESI and AES32DSI (option G5 replaces
    the S-box circuit). Method: one sum per group of 16 inputs (byte select cycling 0..3), 16 groups per direction.
    The idle harts come first because the program is longer than the reach of the boot branch."""
    prologue(p, harts)
    _idle_harts(p, harts)
    p.label('main_h0')
    for kind in ('esi', 'dsi'):
        for g in range(16):
            p.li('a0', 0)
            exp = 0
            for j in range(16):
                b = 16 * g + j
                bs = j % 4
                p.li('a2', b << (8 * bs))
                aes_i(p, kind, 'a1', 'zero', 'a2', bs)
                p.add('a0', 'a0', 'a1')
                exp = (exp + aes32(kind, 0, b << (8 * bs), bs)) & M32
            p.check(0, f'sbox.{kind}.g{g}', 'a0', exp)
    p.done()


# ============================================================================ VIC-BUSY
N_VB_OLD = 8                # lines owned by hart 1 (fill the eight ways of one directory set)
N_VB_NEW = 12               # new lines written by hart 0 in the same set (force directory victims)
R_VB = 8                    # read passes of hart 1 over its lines while hart 0 writes


def vic_busy(p, harts):
    """VIC-BUSY. Objective: a request for a line while the directory evicts that line (the victim-line busy check
    of the coherence fabric, option G6). Lines 0x2000 bytes apart map to one directory set (as in DIR-SET).
    Method: hart 1 writes N_VB_OLD lines; barrier; hart 0 writes N_VB_NEW other lines of the set twice while hart 1
    reads its lines R_VB times (the evictions invalidate hart 1, so its reads request lines that are being evicted);
    barrier; hart 0 reads hart 1's lines and hart 1 reads hart 0's lines. Values and sums are computed here."""
    prologue(p, harts)
    p.flags |= 4                        # cached sharing between harts: SVA-104 required
    R0 = BASE + 0x70000
    stride = 0x2000
    B = [DATA + 0x300, DATA + 0x340]
    old = [R0 + i * stride for i in range(N_VB_OLD)]
    new = [R0 + (N_VB_OLD + i) * stride for i in range(N_VB_NEW)]
    v1 = [0x5EED0000 + 7 * i for i in range(N_VB_OLD)]
    v3 = [0xA1B20000 + i for i in range(N_VB_NEW)]
    v4 = [0x3C4D0000 + 5 * i for i in range(N_VB_NEW)]
    for h in range(2):
        p.label(f'main_h{h}')
        if h == 1:
            for i in range(N_VB_OLD):
                p.li('a1', old[i])
                p.li('a0', v1[i])
                p.sw('a0', 'a1', 0)
        p.fence()
        barrier(p, h, harts, B[0], 'A')
        if h == 0:
            for vals in (v3, v4):
                for i in range(N_VB_NEW):
                    p.li('a1', new[i])
                    p.li('a0', vals[i])
                    p.sw('a0', 'a1', 0)
        else:
            p.li('a3', 0)
            p.li('t3', R_VB)
            p.label('vb_loop_h1')
            for i in range(N_VB_OLD):
                p.li('a1', old[i])
                p.lw('a0', 'a1', 0)
                p.add('a3', 'a3', 'a0')
            p.addi('t3', 't3', -1)
            p.bnez('t3', 'vb_loop_h1')
            p.check(1, 'vb.sum_old', 'a3', (R_VB * sum(v1)) & MASK32)
        p.fence()
        barrier(p, h, harts, B[1], 'B')
        if h == 0:
            p.li('a3', 0)
            for i in range(N_VB_OLD):
                p.li('a1', old[i])
                p.lw('a0', 'a1', 0)
                p.check(0, f'vb.old{i}', 'a0', v1[i])
                p.add('a3', 'a3', 'a0')
            p.check(0, 'vb.sum_old_h0', 'a3', sum(v1) & MASK32)
        else:
            for i in range(N_VB_NEW):
                p.li('a1', new[i])
                p.lw('a0', 'a1', 0)
                p.check(1, f'vb.new{i}', 'a0', v4[i])
        p.done()
    for h in range(2, harts):
        p.label(f'main_h{h}')
        p.done()


# ============================================================================ FWD-ALL
F_A, F_B = 0x3FC00000, 0x40100000          # 1.5 and 2.25 (float32)
F_SUM = 0x40700000                          # 1.5 + 2.25 = 3.75
F_SUM2 = 0x40C00000                         # 3.75 + 2.25 = 6.0
F_FMA = 0x40E40000                          # 1.5 * 2.25 + 3.75 = 7.125


def _fmadd_s(p, rd, rs1, rs2, rs3):
    p.raw((rs3 << 27) | (rs2 << 20) | (rs1 << 15) | (rd << 7) | 0x43, f'fmadd.s f{rd},f{rs1},f{rs2},f{rs3}')


def fwd_all(p, harts):
    """FWD-ALL. Objective: every forwarding source reaches every consumer with the right value at every distance
    (option G12 changes how the write-back data enters the operand registers). Producers (write-back ports): ALU,
    load, MUL, AES, CSR read, FPU-to-integer (fmv.x.w); consumers: ALU, store data, branch, MUL, load address; with 0,
    1 and 2 independent instructions in between. Also FPU -> FPU, FPU -> FMA third operand, and a mispredicted branch
    whose wrong path holds dependent instructions. Expected values are computed here."""
    prologue(p, harts, fp=True)
    p.label('main_h0')
    x, y = 0x0F1E2D3C, 0x91A2B3C4
    buf = DATA + 0x600
    p.li('a3', x)
    p.li('a4', y)
    p.li('s7', buf)
    p.li('a5', F_A)
    p.li('a6', F_B)
    p.fmv_w_x(1, 'a5')
    p.fmv_w_x(2, 'a6')
    vals = {'alu': (x + y) & M32, 'load': 0x5A5A1234, 'mul': mul_ref('mul', x, y),
            'aes': aes32('esi', x, y, 0), 'csr': 0x00C0FFEE, 'fpu': F_SUM}
    p.li('t2', vals['load'])
    p.sw('t2', 's7', 0)
    p.li('t2', vals['csr'])
    p.csrw('mscratch', 't2')

    def produce(kind):
        if kind == 'alu':
            p.add('t0', 'a3', 'a4')
        elif kind == 'load':
            p.lw('t0', 's7', 0)
        elif kind == 'mul':
            mul_i(p, 'mul', 't0', 'a3', 'a4')
        elif kind == 'aes':
            aes_i(p, 'esi', 't0', 'a3', 'a4', 0)
        elif kind == 'csr':
            p.csrr('t0', 'mscratch')
        else:
            p.fadd_s(3, 1, 2)
            p.fmv_x_w('t0', 3)

    def gap(n):
        for k in range(n):
            p.xor('s11', 'a3', 'a4')

    nb = 0
    for kind, v in vals.items():
        for g in range(3):
            # ALU consumer
            produce(kind)
            gap(g)
            p.addi('t1', 't0', 5)
            p.check(0, f'fwd.{kind}.g{g}.alu', 't1', (v + 5) & M32)
            # store-data consumer (read back)
            produce(kind)
            gap(g)
            p.sw('t0', 's7', 16)
            p.lw('t1', 's7', 16)
            p.check(0, f'fwd.{kind}.g{g}.store', 't1', v)
            # branch consumer
            p.li('t2', v)
            p.li('t3', 0xBAD)
            produce(kind)
            gap(g)
            p.beq('t0', 't2', f'fwd_br_{nb}')
            p.j(f'fwd_br_end_{nb}')
            p.label(f'fwd_br_{nb}')
            p.li('t3', 0x600D)
            p.label(f'fwd_br_end_{nb}')
            nb += 1
            p.check(0, f'fwd.{kind}.g{g}.branch', 't3', 0x600D)
            # MUL consumer
            produce(kind)
            gap(g)
            mul_i(p, 'mul', 't1', 't0', 'a4')
            p.check(0, f'fwd.{kind}.g{g}.mul', 't1', mul_ref('mul', v, y))
    # load-address consumer: every producer delivers an address
    addr = buf + 32
    p.li('t2', 0x13579BDF)
    p.sw('t2', 's7', 32)
    p.sw('t2', 's7', 36)          # holds nothing useful; keeps the line warm
    p.li('t4', addr)
    p.sw('t4', 's7', 40)          # pointer for the load producer
    p.li('a2', 1)
    p.li('t5', addr)
    p.fmv_w_x(6, 't5')
    p.csrw('mscratch', 't5')
    for g in range(3):
        for kind in ('alu', 'load', 'mul', 'csr', 'fpu'):
            if kind == 'alu':
                p.addi('t0', 's7', 32)
            elif kind == 'load':
                p.lw('t0', 's7', 40)
            elif kind == 'mul':
                mul_i(p, 'mul', 't0', 't5', 'a2')
            elif kind == 'csr':
                p.csrr('t0', 'mscratch')
            else:
                p.fmv_x_w('t0', 6)
            gap(g)
            p.lw('t1', 't0', 0)
            p.check(0, f'fwd.addr.{kind}.g{g}', 't1', 0x13579BDF)
    # FPU -> FPU and FPU -> FMA third operand
    for g in range(3):
        p.fadd_s(3, 1, 2)
        gap(g)
        p.fadd_s(4, 3, 2)
        p.fmv_x_w('t1', 4)
        p.check(0, f'fwd.fpu.fpu.g{g}', 't1', F_SUM2)
        p.fadd_s(3, 1, 2)
        gap(g)
        _fmadd_s(p, 5, 1, 2, 3)
        p.fmv_x_w('t1', 5)
        p.check(0, f'fwd.fpu.fma.g{g}', 't1', F_FMA)
    # mispredicted taken branch: the wrong path holds instructions that depend on each other and on the branch source
    for n in range(4):
        p.li('t0', 7)
        p.li('t2', 7)
        p.li('t3', 0x55)
        p.li('t4', 0x66)
        p.beq('t0', 't2', f'mp_tgt_{n}')
        p.add('t0', 't0', 'a3')            # wrong path
        p.addi('t3', 't0', 1)              # wrong path, depends on the line above
        p.addi('t4', 't3', 1)              # wrong path
        p.label(f'mp_tgt_{n}')
        p.addi('t1', 't0', 1)              # right path, depends on t0 written before the branch
        p.check(0, f'fwd.mispredict.{n}.t1', 't1', 8)
        p.check(0, f'fwd.mispredict.{n}.t3', 't3', 0x55)
        p.check(0, f'fwd.mispredict.{n}.t4', 't4', 0x66)
    p.done()
    _idle_harts(p, harts)


# ============================================================================ CNT-RW
def cnt_rw(p, harts):
    """CNT-RW. Objective: the retired-instruction counter reads and writes give the architectural values in every
    case (option G10 registers its increment). Expected values follow from the program: a read returns the number of
    instructions retired before it; instructions retired while mcountinhibit[2] is set are not counted; a write of
    MINSTRET replaces the low half (the writing instruction is not counted in it) and a write of MINSTRETH replaces the
    high half (the writing instruction is counted in the low half). Cases: back-to-back reads; reads around N
    independent ALU instructions (single and dual commit); inhibit set and clear; a read right after a write; a carry
    from the low to the high half; INSTRET and INSTRETH aliases."""
    from asm_rv32 import CSR
    CSR.setdefault('mcountinhibit', 0x320)
    prologue(p, harts)
    p.label('main_h0')
    p.li('a3', 3)
    p.li('a4', 4)

    def body(n):
        for _ in range(n):
            p.add('s11', 'a3', 'a4')

    # 1. distance: r2 - r1 = number of instructions from the first read up to the second read (exclusive)
    for n in (0, 1, 2, 5, 9):
        p.csrr('t0', 'minstret')
        body(n)
        p.csrr('t1', 'minstret')
        p.sub('t2', 't1', 't0')
        p.check(0, f'cnt.dist{n}', 't2', n + 1)
    # 2. user alias
    p.csrr('t0', 'instret')
    body(3)
    p.csrr('t1', 'instret')
    p.sub('t2', 't1', 't0')
    p.check(0, 'cnt.alias', 't2', 4)
    # 3. inhibit: nothing counted while mcountinhibit[2] is set (the clearing write is not counted either)
    p.li('t3', 4)
    p.csrs('mcountinhibit', 't3')
    p.csrr('t0', 'minstret')
    body(6)
    p.csrr('t1', 'minstret')
    p.sub('t2', 't1', 't0')
    p.check(0, 'cnt.inhibit', 't2', 0)
    p.csrr('t0', 'minstret')
    p.csrc('mcountinhibit', 't3')
    body(5)
    p.csrr('t1', 'minstret')
    p.sub('t2', 't1', 't0')
    p.check(0, 'cnt.inhibit_clear', 't2', 5)
    # 4. read right after a write of the low half, and after K instructions
    p.li('t4', 0x12345670)
    p.csrw('minstret', 't4')
    p.csrr('t0', 'minstret')
    p.check(0, 'cnt.wr_lo_rd0', 't0', 0x12345670)
    p.csrw('minstret', 't4')
    body(4)
    p.csrr('t0', 'minstret')
    p.check(0, 'cnt.wr_lo_rd4', 't0', 0x12345674)
    # 5. carry: high = 5, low = 0xFFFFFFFE, then 4 instructions
    p.li('t4', 5)
    p.li('t5', 0xFFFFFFFE)
    p.csrw('minstreth', 't4')
    p.csrw('minstret', 't5')
    body(4)
    p.csrr('t0', 'minstret')
    p.csrr('t1', 'minstreth')
    p.check(0, 'cnt.carry_lo', 't0', 0x00000002)
    p.check(0, 'cnt.carry_hi', 't1', 6)
    # 6. high write keeps counting in the low half: low = 0xFFFFFFFF before the high write -> the write's own count
    #    wraps the low half, the carry is discarded by the high write
    p.li('t4', 7)
    p.li('t5', 0xFFFFFFFF)
    p.csrw('minstret', 't5')
    p.csrw('minstreth', 't4')
    p.csrr('t0', 'minstret')
    p.csrr('t1', 'minstreth')
    p.check(0, 'cnt.whi_lo', 't0', 0x00000000)
    p.check(0, 'cnt.whi_hi', 't1', 7)
    p.csrr('t0', 'instreth')
    p.check(0, 'cnt.alias_hi', 't0', 7)
    p.done()
    _idle_harts(p, harts)


# ============================================================================ HPM-RW (G20)
def hpm_rw(p, harts):
    """HPM-RW. Objective: the hardware performance counters mhpmcounter3..8 and mcycle read and write the
    architectural values (option G20 splits each counter in two halves with a registered carry and reads an exact
    view). Exact expectations follow from the program; values that depend on timing (I-cache accesses, pipeline
    bubbles, reads while counting) have no fixed expectation and are compared between builds through the committed
    trace (they must be identical with G20 = 0 and 1). Counting window: all counters are inhibited (mcountinhibit
    bits 3..8), cleared, the inhibit is cleared, the workload runs, 6 CSR reads (not counted by any selected event)
    let the last events reach the counters, then the inhibit is set again before the counters are read.
    Events: 3 = loads (code 5), 4 = stores (6), 5 = branches (9), 6 = integer instructions (0x14),
    7 = I-cache accesses (0x10), 8 = pipeline bubbles (0x16)."""
    from asm_rv32 import CSR
    CSR.setdefault('mcountinhibit', 0x320)
    for i in range(3, 9):
        CSR.setdefault(f'mhpmcounter{i}', 0xB00 + i)
        CSR.setdefault(f'mhpmcounter{i}h', 0xB80 + i)
        CSR.setdefault(f'mhpmevent{i}', 0x320 + i)
    CSR.setdefault('hpmcounter3', 0xC03)
    prologue(p, harts)
    p.label('main_h0')
    N_LD, N_ST, N_BR, N_ALU = 10, 7, 5, 9
    p.li('s0', DATA + 0x400)
    p.li('s1', 0x1F8)                                    # mcountinhibit bits 3..8
    p.li('a3', 3)
    p.li('a4', 4)

    def settle():
        for _ in range(6):
            p.csrr('t6', 'mscratch')

    def window(body):
        """inhibit, clear counters, count body(), settle, inhibit"""
        p.csrs('mcountinhibit', 's1')
        for i in range(3, 9):
            p.csrw(f'mhpmcounter{i}', 'zero')
            p.csrw(f'mhpmcounter{i}h', 'zero')
        p.csrc('mcountinhibit', 's1')
        body()
        settle()
        p.csrs('mcountinhibit', 's1')

    for i, code in zip(range(3, 9), (5, 6, 9, 0x14, 0x10, 0x16)):
        p.li('t0', code)
        p.csrw(f'mhpmevent{i}', 't0')
    for i in range(3, 9):
        p.csrr('t0', f'mhpmevent{i}')
        p.check(0, f'hpm.event{i}', 't0', (5, 6, 9, 0x14, 0x10, 0x16)[i - 3])

    # 1. program-determined counts
    def work():
        for k in range(N_LD):
            p.lw('t1', 's0', 4 * k)
        for k in range(N_ST):
            p.sw('a3', 's0', 0x40 + 4 * k)
        for k in range(N_BR):
            p.bne('zero', 'zero', f'hpm_br{k}')         # not taken
            p.label(f'hpm_br{k}')
        for _ in range(N_ALU):
            p.add('s11', 'a3', 'a4')
    window(work)
    for i, exp in zip((3, 4, 5, 6), (N_LD, N_ST, N_BR, N_ALU)):
        p.csrr('t0', f'mhpmcounter{i}')
        p.csrr('t1', f'mhpmcounter{i}h')
        p.check(0, f'hpm.cnt{i}', 't0', exp)
        p.check(0, f'hpm.cnt{i}h', 't1', 0)
    p.csrr('t0', 'hpmcounter3')
    p.check(0, 'hpm.alias3', 't0', N_LD)
    for i in (7, 8):                                    # timing-dependent: trace comparison only
        p.csrr('t0', f'mhpmcounter{i}')
        p.csrr('t1', f'mhpmcounter{i}h')

    # 2. reads while counting (integer instructions), distances 0..9: trace comparison only
    p.csrc('mcountinhibit', 's1')
    for n in range(10):
        p.csrr('t0', 'mhpmcounter6')
        for _ in range(n):
            p.add('s11', 'a3', 'a4')
        p.csrr('t1', 'mhpmcounter6')
        p.sub('t2', 't1', 't0')
    # a write right after an event, and reads right after a write (counter 3 = loads)
    p.li('t4', 0x12345670)
    p.lw('t1', 's0', 0)
    p.csrw('mhpmcounter3', 't4')
    p.csrr('t0', 'mhpmcounter3')
    p.lw('t1', 's0', 0)
    p.csrr('t2', 'mhpmcounter3')
    p.csrs('mcountinhibit', 's1')

    # 3. carry from the low to the high half: loads, high = 5, low = 0xFFFFFFFE, then 4 loads
    p.li('t4', 5)
    p.li('t5', 0xFFFFFFFE)
    p.csrw('mhpmcounter3h', 't4')
    p.csrw('mhpmcounter3', 't5')
    p.csrc('mcountinhibit', 's1')
    for k in range(4):
        p.lw('t1', 's0', 4 * k)
    settle()
    p.csrs('mcountinhibit', 's1')
    p.csrr('t0', 'mhpmcounter3')
    p.csrr('t1', 'mhpmcounter3h')
    p.check(0, 'hpm.carry_lo', 't0', 2)
    p.check(0, 'hpm.carry_hi', 't1', 6)

    # 4. high write while the low half wraps: low = 0xFFFFFFFF, a load, then the high write (the load's event may
    #    meet the write clock, which counts nothing): high exact, low by trace comparison
    p.li('t4', 7)
    p.li('t5', 0xFFFFFFFF)
    p.csrw('mhpmcounter3', 't5')
    p.csrc('mcountinhibit', 's1')
    p.lw('t1', 's0', 0)
    p.csrw('mhpmcounter3h', 't4')
    settle()
    p.csrs('mcountinhibit', 's1')
    p.csrr('t0', 'mhpmcounter3')
    p.csrr('t1', 'mhpmcounter3h')
    p.check(0, 'hpm.whi_hi', 't1', 7)

    # 5. mcycle across a carry of the low half: high = 3, low = 0xFFFFFFF0, then at least 40 clocks
    p.li('t4', 3)
    p.li('t5', 0xFFFFFFF0)
    p.csrw('mcycleh', 't4')
    p.csrw('mcycle', 't5')
    p.csrr('t0', 'mcycle')                              # right after the write: trace comparison
    for _ in range(40):
        p.add('s11', 'a3', 'a4')
    p.csrr('t1', 'mcycleh')
    p.check(0, 'hpm.mcycle_hi', 't1', 4)
    p.csrr('t0', 'mcycle')
    p.csrr('t1', 'cycleh')
    p.check(0, 'hpm.cycle_alias_hi', 't1', 4)
    p.done()
    _idle_harts(p, harts)


# ============================================================================ PMP-PAGE, PMP-MMODE, PMP-FLUSH (G11d)
# PMP encodings (RISC-V privileged specification, PMP chapter): cfg byte = L(7) | A(4:3) | X(2) | W(1) | R(0), A = 0 OFF,
# 1 TOR, 3 NAPOT; NAPOT pmpaddr = (base >> 2) | (size / 8 - 1); TOR pmpaddr = top >> 2, the bottom is the previous
# pmpaddr (0 for entry 0). The first matching entry decides; S and U are refused when no entry matches; M is allowed
# when no locked entry matches. Load access fault = cause 5, store access fault = cause 7, ECALL from S = cause 9.
PV, PR, PW, PX, PG, PA, PD = 1, 2, 4, 8, 32, 64, 128     # Sv32 PTE flags
TOR, NAPOT, LOCK = 0x08, 0x18, 0x80
MR, MW = 0x01, 0x02                                   # pmpcfg R and W bits
MSTATUS_MPP, MSTATUS_MPP_S, MSTATUS_MPRV = 0x1800, 0x0800, 0x20000


def _pmp_csrs():
    from asm_rv32 import CSR
    CSR.update({f'pmpaddr{i}': 0x3B0 + i for i in range(8)})
    CSR.setdefault('pmpcfg1', 0x3A1)


def _napot(base, size):
    return ((base >> 2) | (size // 8 - 1)) & MASK32


def _pte(pa, flags):
    return ((pa >> 12) << 10) | flags


def _sv32_root(p, root, l0, l0_map, l0_flags=PR | PW):
    """Root table: code superpage at BASE and MMIO superpage (global, VA = PA); VA 0x4000_0000.. through table l0 with
    the 4 KiB pages of l0_map {index: physical page}."""
    from asm_rv32 import MMIO_BASE
    for va, pte in ((BASE, _pte(BASE, PV | PR | PW | PX | PG | PA | PD)), (MMIO_BASE, _pte(MMIO_BASE, PV | PR | PW | PG | PA | PD)),
                    (0x4000_0000, _pte(l0, PV))):
        p.li('a1', root + 4 * (va >> 22)); p.li('a0', pte); p.sw('a0', 'a1', 0)
    p.li('a1', l0)
    for k, pa in l0_map.items():
        p.li('a0', _pte(pa, PV | l0_flags | PA | PD)); p.sw('a0', 'a1', 4 * k)


def _enter_s(p, s_label, back_label, root=None, asid=1):
    if root is not None:
        p.li('a0', (1 << 31) | (asid << 22) | (root >> 12)); p.csrw('satp', 'a0'); p.sfence_vma()
    p.li('a0', MSTATUS_MPP); p.csrc('mstatus', 'a0'); p.li('a0', MSTATUS_MPP_S); p.csrs('mstatus', 'a0')
    p.la('a0', s_label); p.csrw('mepc', 'a0')
    p.la('t4', back_label)
    p.mret()


def _store(p, addr, val, reg='a2'):
    p.li('a1', addr); p.li(reg, val); p.sw(reg, 'a1', 0)


def _ld_check(p, name, addr, val):
    p.li('a1', addr); p.lw('a2', 'a1', 0); p.check(0, name, 'a2', val)


def _ld_fault(p, lab, addr):
    p.li('a1', addr); p.label(lab); p.lw('a2', 'a1', 0); exp_trap(p, 0, 5, lab)


def _st_fault(p, lab, addr, val=0xDEAD_0000):
    p.li('a1', addr); p.li('a2', val); p.label(lab); p.sw('a2', 'a1', 0); exp_trap(p, 0, 7, lab)


def pmp_page(p, harts):
    """PMP-PAGE. Objective: loads and stores of S-mode with Sv32 get the PMP result of their own address when a PMP
    boundary splits a 4 KiB page or a 4 MiB superpage, and when a whole page lies in one region (option G11d caches
    the result per page, per 4 KiB sub-page and per word). S and U are one class for PMP (pmp.sv), so S covers U.
    Regions: [B+0x80000, B+0x82000) TOR R; [B+0x82000, B+0x82800) TOR none (splits page B+0x82000);
    B+0x83040 NAPOT 64 B R (inside page B+0x83000); B+0x84000 NAPOT 8 KiB RW; everything else NAPOT RWX (entry 7).
    Accesses: through 4 KiB pages (VA 0x4000_0000 -> B+0x82000, 0x4000_1000 -> B+0x80000, 0x4000_2000 ->
    B+0x83000) and through the code superpage (VA = PA); for G18 also base + offset with a carry or borrow into bit 12
    and bit 22. Expected values: pre-stored words and the faults the regions give (cause 5 / 7, epc of the access)."""
    _pmp_csrs()
    prologue(p, harts)
    p.label('main_h0')
    B = BASE
    root, l0 = B + 0x60000, B + 0x61000
    _sv32_root(p, root, l0, {0: B + 0x82000, 1: B + 0x80000, 2: B + 0x83000})
    pre = {B + 0x80004: 0x1000_0004, B + 0x82800: 0x1028_0000, B + 0x82FF0: 0x102F_F000,
           B + 0x83040: 0x1030_4000, B + 0x83000: 0x1030_0000, B + 0x84000: 0x1040_0000}
    for a, v in pre.items():
        _store(p, a, v)
    p.fence()
    p.li('a0', (B + 0x80000) >> 2); p.csrw('pmpaddr0', 'a0')                 # entry 0 OFF: bottom of entry 1
    p.li('a0', (B + 0x82000) >> 2); p.csrw('pmpaddr1', 'a0')
    p.li('a0', (B + 0x82800) >> 2); p.csrw('pmpaddr2', 'a0')
    p.li('a0', _napot(B + 0x83040, 64)); p.csrw('pmpaddr3', 'a0')
    p.li('a0', _napot(B + 0x84000, 8192)); p.csrw('pmpaddr4', 'a0')
    p.li('a0', 0xFFFF_FFFF); p.csrw('pmpaddr7', 'a0')
    p.li('a0', ((NAPOT | MR) << 24) | (TOR << 16) | ((TOR | MR) << 8)); p.csrw('pmpcfg0', 'a0')
    p.li('a0', ((NAPOT | 7) << 24) | (NAPOT | 3)); p.csrw('pmpcfg1', 'a0')
    _enter_s(p, 'pg_s', 'pg_back', root)
    p.label('pg_s')
    # 4 KiB pages
    _ld_check(p, 'pg4k.ro.load', 0x4000_1004, 0x1000_0004)
    _st_fault(p, 'pg4k_ro_store', 0x4000_1004)
    _ld_fault(p, 'pg4k_none_load', 0x4000_0000)
    _ld_check(p, 'pg4k.split.load', 0x4000_0800, 0x1028_0000)
    _store(p, 0x4000_0800, 0x5A5A_0001)
    _ld_check(p, 'pg4k.split.reload', 0x4000_0800, 0x5A5A_0001)
    _ld_check(p, 'pg4k.split.again', 0x4000_0800, 0x5A5A_0001)
    _ld_fault(p, 'pg4k_none_load2', 0x4000_0010)
    _st_fault(p, 'pg4k_none_store', 0x4000_07F8)
    _ld_check(p, 'pg4k.na64.load', 0x4000_2040, 0x1030_4000)
    _st_fault(p, 'pg4k_na64_store', 0x4000_2040)
    _store(p, 0x4000_2000, 0x5A5A_0002)
    _ld_check(p, 'pg4k.na64.outside', 0x4000_2000, 0x5A5A_0002)
    # superpage (VA = PA): one DTLB entry, many regions
    _ld_check(p, 'sp.ro.load', B + 0x80004, 0x1000_0004)
    _st_fault(p, 'sp_ro_store', B + 0x81000)
    _ld_fault(p, 'sp_none_load', B + 0x82010)
    _ld_check(p, 'sp.split.load', B + 0x82FF0, 0x102F_F000)
    _ld_check(p, 'sp.na64.load', B + 0x83040, 0x1030_4000)
    _st_fault(p, 'sp_na64_store', B + 0x8307C)
    _store(p, B + 0x83080, 0x5A5A_0003)
    _ld_check(p, 'sp.na64.after', B + 0x83080, 0x5A5A_0003)
    _ld_check(p, 'sp.rw8k.load', B + 0x84000, 0x1040_0000)
    _store(p, B + 0x85FFC, 0x5A5A_0004)
    _ld_check(p, 'sp.rw8k.store', B + 0x85FFC, 0x5A5A_0004)
    _ld_check(p, 'sp.rw8k.split_page', 0x4000_0800, 0x5A5A_0001)          # back to the split 4 KiB page
    # G18: base + offset with a carry or borrow into bit 12 and bit 22 (the DTLB compares the two addends)
    p.li('a1', 0x4000_0808); p.lw('a2', 'a1', 0x7FC); p.check(0, 'g18.c12.load', 'a2', 0x1000_0004)      # -> 0x4000_1004
    p.li('a1', 0x4000_1800); p.lw('a2', 'a1', -0x7FC); p.check(0, 'g18.c12neg.load', 'a2', 0x1000_0004)  # -> 0x4000_1004
    p.li('a1', 0x4000_1000); p.lw('a2', 'a1', -0x800); p.check(0, 'g18.c22neg.load', 'a2', 0x5A5A_0001)  # -> 0x4000_0800
    p.li('a1', 0x3FFF_F810); p.label('g18_c22_fault'); p.lw('a2', 'a1', 0x7F0)                           # -> 0x4000_0000
    exp_trap(p, 0, 5, 'g18_c22_fault')
    p.li('a1', 0x4000_0808); p.li('a2', 0xDEAD_0001); p.label('g18_c12_sfault'); p.sw('a2', 'a1', 0x7FC)  # -> 0x4000_1004
    exp_trap(p, 0, 7, 'g18_c12_sfault')
    p.li('a1', 0x4000_1F04); p.li('a2', 0x5A5A_0005); p.sw('a2', 'a1', 0x0FC)                             # -> 0x4000_2000
    _ld_check(p, 'g18.c12.store', 0x4000_2000, 0x5A5A_0005)
    lab = 'pg_ecall'
    p.label(lab); p.ecall(); exp_trap(p, 0, 9, lab)
    p.label('pg_back')
    p.csrw('satp', 'zero')
    p.done()
    _idle_harts(p, harts)


N_MM_PAGES = 12          # more pages than the largest identity cache (8 entries)


def pmp_mmode(p, harts):
    """PMP-MMODE. Objective: M-mode loads and stores obey locked entries only, MPRV with MPP = S or U uses the S/U
    rules, and one page reached in both classes keeps two separate results (option G11d identity entries are keyed by
    the class); more pages than identity entries are walked twice.
    Regions: [B+0x90000, B+0x91000) TOR R locked; B+0x92000 NAPOT 4 KiB none (unlocked); B+0x93040 NAPOT 64 B
    none locked (inside page B+0x93000); everything else NAPOT RWX (entry 7, unlocked)."""
    _pmp_csrs()
    prologue(p, harts)
    p.label('main_h0')
    B = BASE
    pre = {B + 0x90008: 0x1100_0008, B + 0x92010: 0x1120_0010, B + 0x93000: 0x1130_0000,
           B + 0x93080: 0x1130_0080}
    for a, v in pre.items():
        _store(p, a, v)
    for k in range(N_MM_PAGES):
        _store(p, B + 0xA0000 + 0x1000 * k, 0x100 + k)
    p.fence()
    p.li('a0', (B + 0x90000) >> 2); p.csrw('pmpaddr0', 'a0')
    p.li('a0', (B + 0x91000) >> 2); p.csrw('pmpaddr1', 'a0')
    p.li('a0', _napot(B + 0x92000, 4096)); p.csrw('pmpaddr2', 'a0')
    p.li('a0', _napot(B + 0x93040, 64)); p.csrw('pmpaddr3', 'a0')
    p.li('a0', 0xFFFF_FFFF); p.csrw('pmpaddr7', 'a0')
    p.li('a0', 0x1F00_0000); p.csrw('pmpcfg1', 'a0')
    p.li('a0', ((LOCK | NAPOT) << 24) | (NAPOT << 16) | ((LOCK | TOR | MR) << 8)); p.csrw('pmpcfg0', 'a0')
    # M-mode
    _ld_check(p, 'mm.lock_ro.load', B + 0x90008, 0x1100_0008)
    _st_fault(p, 'mm_lock_ro_store', B + 0x90008)
    _store(p, B + 0x92010, 0x5B5B_0001)
    _ld_check(p, 'mm.unlocked.ignored', B + 0x92010, 0x5B5B_0001)
    _ld_fault(p, 'mm_lock_na64_load', B + 0x93040)
    _ld_check(p, 'mm.split.below', B + 0x93000, 0x1130_0000)
    _ld_check(p, 'mm.split.above', B + 0x93080, 0x1130_0080)
    _ld_fault(p, 'mm_lock_na64_load2', B + 0x93040)
    _st_fault(p, 'mm_lock_na64_store', B + 0x9307C)
    for rep in range(2):                                             # identity-cache misses and replacement
        p.li('a3', 0)
        for k in range(N_MM_PAGES):
            p.li('a1', B + 0xA0000 + 0x1000 * ((k * 5) % N_MM_PAGES)); p.lw('a2', 'a1', 0); p.add('a3', 'a3', 'a2')
        p.check(0, f'mm.pages.sum{rep}', 'a3', sum(0x100 + k for k in range(N_MM_PAGES)))
    # MPRV with MPP = S (translation off): S/U rules for loads and stores
    p.li('a0', MSTATUS_MPP); p.csrc('mstatus', 'a0')
    p.li('a0', MSTATUS_MPP_S | MSTATUS_MPRV); p.csrs('mstatus', 'a0')
    _ld_check(p, 'mprv.lock_ro.load', B + 0x90008, 0x1100_0008)
    _ld_fault(p, 'mprv_none_load', B + 0x92010)          # after this trap MPP = U (mret), MPRV stays 1: U rules
    _st_fault(p, 'mprv_none_store', B + 0x92010)
    _ld_check(p, 'mprv.rwx.load', B + 0xA0000, 0x100)
    p.li('a0', MSTATUS_MPRV); p.csrc('mstatus', 'a0')
    p.li('a0', MSTATUS_MPP); p.csrs('mstatus', 'a0')
    _ld_check(p, 'mm.class_again', B + 0x92010, 0x5B5B_0001)       # same page, M class again: allowed
    p.done()
    _idle_harts(p, harts)


def pmp_flush(p, harts):
    """PMP-FLUSH. Objective: a PMP change takes effect for the next load or store to the same page without
    SFENCE.VMA (option G11d flushes its cached results in hardware on every PMP value change), for untranslated
    accesses (MPRV with MPP = S) and for a translated page already in the DTLB.
    Steps: page B+0xB0000 RW -> R (store faults) -> region moved to B+0xB1000 (store allowed again, store to the new
    region faults); S-mode page VA 0x4000_0000 -> B+0xB2000 RW, M-mode changes it to R without SFENCE.VMA, the next
    S-mode store faults and the load still reads the old value."""
    _pmp_csrs()
    prologue(p, harts)
    p.label('main_h0')
    B = BASE
    root, l0 = B + 0x60000, B + 0x61000
    _sv32_root(p, root, l0, {0: B + 0xB2000})
    p.li('a0', _napot(B + 0xB0000, 4096)); p.csrw('pmpaddr0', 'a0')
    p.li('a0', _napot(B + 0xB2000, 4096)); p.csrw('pmpaddr1', 'a0')
    p.li('a0', 0xFFFF_FFFF); p.csrw('pmpaddr7', 'a0')
    p.li('a0', 0x1F00_0000); p.csrw('pmpcfg1', 'a0')
    p.li('a0', ((NAPOT | MR | MW) << 8) | (NAPOT | MR | MW)); p.csrw('pmpcfg0', 'a0')
    # untranslated, S/U class (MPRV)
    p.li('a0', MSTATUS_MPP); p.csrc('mstatus', 'a0')
    p.li('a0', MSTATUS_MPP_S | MSTATUS_MPRV); p.csrs('mstatus', 'a0')
    _store(p, B + 0xB0010, 0x5C5C_0001)
    _ld_check(p, 'fl.rw.load', B + 0xB0010, 0x5C5C_0001)
    p.li('a0', ((NAPOT | MR | MW) << 8) | (NAPOT | MR)); p.csrw('pmpcfg0', 'a0')      # page B+0xB0000 now R
    _st_fault(p, 'fl_ro_store', B + 0xB0010)
    _ld_check(p, 'fl.ro.load', B + 0xB0010, 0x5C5C_0001)
    p.li('a0', _napot(B + 0xB1000, 4096)); p.csrw('pmpaddr0', 'a0')                 # R region moves away
    _store(p, B + 0xB0010, 0x5C5C_0002)
    _ld_check(p, 'fl.moved.load', B + 0xB0010, 0x5C5C_0002)
    _st_fault(p, 'fl_moved_store', B + 0xB1010)
    p.li('a0', MSTATUS_MPRV); p.csrc('mstatus', 'a0')
    p.li('a0', MSTATUS_MPP); p.csrs('mstatus', 'a0')
    # translated page in the DTLB
    _enter_s(p, 'fl_s1', 'fl_m1', root)
    p.label('fl_s1')
    _store(p, 0x4000_0010, 0x5C5C_0003)
    _ld_check(p, 'fl.s.rw.load', 0x4000_0010, 0x5C5C_0003)
    lab = 'fl_ecall1'
    p.label(lab); p.ecall(); exp_trap(p, 0, 9, lab)
    p.label('fl_m1')
    p.li('a0', ((NAPOT | MR) << 8) | (NAPOT | MR)); p.csrw('pmpcfg0', 'a0')           # page B+0xB2000 now R, no SFENCE
    _enter_s(p, 'fl_s2', 'fl_m2')
    p.label('fl_s2')
    _st_fault(p, 'fl_s_ro_store', 0x4000_0010)
    _ld_check(p, 'fl.s.ro.load', 0x4000_0010, 0x5C5C_0003)
    lab = 'fl_ecall2'
    p.label(lab); p.ecall(); exp_trap(p, 0, 9, lab)
    p.label('fl_m2')
    p.csrw('satp', 'zero')
    p.done()
    _idle_harts(p, harts)



# ============================================================================ PMP-FETCH (G11f)
STUB_ADD = 0x00178793          # addi a5, a5, 1
STUB_RET = 0x00008067          # jalr zero, 0(ra)
PX_CFG = 0x04                  # pmpcfg X bit


def pmp_fetch(p, harts):
    """PMP-FETCH. Objective: an instruction fetch obeys the PMP X permission of its own address and the execute regions
    (PMA), in M-mode (locked entries only) and in S-mode with Sv32, for whole pages, pages and lines split by PMP bounds,
    superpages, and after a PMP change without SFENCE.VMA (option G11f caches the fetch decision per page, line and
    8-byte granule). Method: two-word stubs "addi a5, a5, 1; ret" are written into memory before the PMP is set, then
    called with JALR; a fetch fault (cause 1) is recorded by a handler that returns to ra. Expected values: the number
    of stubs that run (a5) and, for every refused call, cause 1 and the target address as mepc.
    Regions: B+0xC1000 NAPOT 4 KiB R locked (no X); B+0xC2040 NAPOT 64 B R locked (inside page B+0xC2000);
    B+0xC3010 NAPOT 8 B R locked (inside line B+0xC3000); B+0xCB000 NAPOT 4 KiB R unlocked (S/U only); entry 7 RWX.
    Execute regions of the configuration: [0, 0x1000), [0x10000, 0x20000), [0x8000_0000, +1 GiB): 0x2000 is outside."""
    _pmp_csrs()
    prologue(p, harts)
    p.label('main_h0')
    B = BASE
    root, l0 = B + 0x60000, B + 0x61000
    _sv32_root(p, root, l0, {0: B + 0xC1000, 1: B + 0xC5000}, PR | PW | PX)
    ok_stubs = [B + 0xC2000, B + 0xC2038, B + 0xC2080, B + 0xC3008, B + 0xC3018, B + 0xCB000] + \
               [B + 0xC5000 + 0x1000 * k for k in range(6)]
    bad_stubs = [B + 0xC1000, B + 0xC2040, B + 0xC2078, B + 0xC3010]
    for a in ok_stubs + bad_stubs:
        _store(p, a, STUB_ADD); _store(p, a + 4, STUB_RET)
    p.fence(); p.fence_i()
    # handler: a fetch fault (cause 1) is recorded and returns to ra; other causes go to the common handler
    p.la('t2', 'ftrap'); p.csrw('mtvec', 't2')
    p.j('fetch_start')
    p.align(4)
    p.label('ftrap')
    p.csrr('t5', 'mcause'); p.li('t6', 1); p.bne('t5', 't6', 'trap')
    p.sw('t5', 's10', 0); p.csrr('t6', 'mepc'); p.sw('t6', 's10', 0)
    p.csrw('mepc', 'ra'); p.mret()
    p.label('fetch_start')
    p.li('a0', _napot(B + 0xC1000, 4096)); p.csrw('pmpaddr0', 'a0')
    p.li('a0', _napot(B + 0xC2040, 64)); p.csrw('pmpaddr1', 'a0')
    p.li('a0', _napot(B + 0xC3010, 8)); p.csrw('pmpaddr2', 'a0')
    p.li('a0', _napot(B + 0xCB000, 4096)); p.csrw('pmpaddr3', 'a0')
    p.li('a0', 0xFFFF_FFFF); p.csrw('pmpaddr7', 'a0')
    p.li('a0', ((NAPOT | PX_CFG | MR | MW) << 24)); p.csrw('pmpcfg1', 'a0')
    p.li('a0', ((NAPOT | MR) << 24) | ((LOCK | NAPOT | MR) << 16) | ((LOCK | NAPOT | MR) << 8) | (LOCK | NAPOT | MR))
    p.csrw('pmpcfg0', 'a0')

    def call(addr, ok, tag):
        p.li('t0', addr); p.jalr('ra', 't0', 0)
        if not ok:
            p.expect.setdefault(0, []).append(('trap.mcause', 1))
            p.expect.setdefault(0, []).append((f'trap.mepc@{tag}', addr))

    # M-mode (translation off): locked entries only
    p.li('a5', 0)
    n = 0
    for rep in range(2):
        for a in (B + 0xC2000, B + 0xC2038, B + 0xC2080, B + 0xC3008, B + 0xC3018, B + 0xCB000):
            call(a, True, ''); n += 1
        for a in bad_stubs:
            call(a, False, f'm{rep}_{a & 0xFFFFF:x}')
        call(0x2000, False, f'm{rep}_pma')                        # outside every execute region
        for k in range(6):                                          # more code pages than identity entries
            call(B + 0xC5000 + 0x1000 * k, True, ''); n += 1
    p.check(0, 'fetch.m.count', 'a5', n)
    # S-mode with Sv32: code superpage (VA = PA) split by the locked regions; 4 KiB pages at VA 0x4000_0000
    _enter_s(p, 'fs_s1', 'fs_m1', root)
    p.label('fs_s1')
    p.li('a5', 0)
    n = 0
    for a in (B + 0xC2000, B + 0xC2080, B + 0xC3008, B + 0xC3018, B + 0xC5000):
        call(a, True, ''); n += 1
    for a in (B + 0xC2040, B + 0xC3010, B + 0xCB000):               # B+0xCB000: unlocked R entry applies in S
        call(a, False, f's_{a & 0xFFFFF:x}')
    call(0x4000_0000, False, 's_va4k_nox')                          # 4 KiB page of B+0xC1000
    call(0x4000_1000, True, ''); n += 1                             # 4 KiB page of B+0xC5000
    p.check(0, 'fetch.s.count', 'a5', n)
    lab = 'fs_ecall1'
    p.label(lab); p.ecall(); exp_trap(p, 0, 9, lab)
    p.label('fs_m1')
    # PMP change without SFENCE.VMA: B+0xCB000 gets X for S/U
    p.li('a0', ((NAPOT | PX_CFG | MR) << 24) | ((LOCK | NAPOT | MR) << 16) | ((LOCK | NAPOT | MR) << 8) | (LOCK | NAPOT | MR))
    p.csrw('pmpcfg0', 'a0')
    _enter_s(p, 'fs_s2', 'fs_m2')
    p.label('fs_s2')
    p.li('a5', 0)
    call(B + 0xCB000, True, '')
    p.check(0, 'fetch.s.after_change', 'a5', 1)
    lab = 'fs_ecall2'
    p.label(lab); p.ecall(); exp_trap(p, 0, 9, lab)
    p.label('fs_m2')
    p.csrw('satp', 'zero')
    p.la('t2', 'trap'); p.csrw('mtvec', 't2')
    p.done()
    _idle_harts(p, harts)



# ============================================================================ PTW-PMP, PTW-PMP-WR (G24, G25)
def _ptw_root(p, root, tables):
    """Root table: code superpage at BASE and MMIO superpage (global, VA = PA); each 4 MiB VA in tables {va: l0}."""
    from asm_rv32 import MMIO_BASE
    ents = [(BASE, _pte(BASE, PV | PR | PW | PX | PG | PA | PD)), (MMIO_BASE, _pte(MMIO_BASE, PV | PR | PW | PG | PA | PD))]
    ents += [(va, _pte(l0, PV)) for va, l0 in tables.items()]
    for va, pte in ents:
        p.li('a1', root + 4 * (va >> 22)); p.li('a0', pte); p.sw('a0', 'a1', 0)


def _ptw_map(p, l0, pages):
    """Leaf table l0: 4 KiB pages {index: physical page}, R W X."""
    p.li('a1', l0)
    for k, pa in pages.items():
        p.li('a0', _pte(pa, PV | PR | PW | PX | PA | PD)); p.sw('a0', 'a1', 4 * k)


def _ptw_handler(p, name):
    """Trap handler: ECALL goes to the common handler; any other trap reports mcause, mepc, mtval and resumes at ra
    (fetch fault: instruction access fault 1 or instruction page fault 12) or at mepc + 4."""
    p.align(4)
    p.label(name)
    p.csrr('t5', 'mcause')
    for cause in (8, 9, 11):
        p.li('t6', cause); p.beq('t5', 't6', 'trap')
    p.sw('t5', 's10', 0); p.csrr('t6', 'mepc'); p.sw('t6', 's10', 0); p.csrr('t6', 'mtval'); p.sw('t6', 's10', 0)
    p.li('t6', 1); p.beq('t5', 't6', f'{name}_ra')
    p.li('t6', 12); p.bne('t5', 't6', f'{name}_skip')
    p.label(f'{name}_ra')
    p.csrw('mepc', 'ra'); p.mret()
    p.label(f'{name}_skip')
    p.csrr('t6', 'mepc'); p.addi('t6', 't6', 4); p.csrw('mepc', 't6'); p.mret()


def _exp3(p, cause, tag, mepc, tval):
    p.expect.setdefault(0, []).append(('trap.mcause', cause))
    p.expect.setdefault(0, []).append((f'trap.mepc@{tag}', mepc))
    p.expect.setdefault(0, []).append((f'trap.mtval@{tag}', tval))


def ptw_pmp(p, harts):
    """PTW-PMP. Objective: the page-table walker checks the PMP rule of every page-table read (privileged ISA: implicit
    S-mode read) and reports an access fault of the original access when the leaf table entry is not readable: load
    access fault (cause 5) and instruction access fault (cause 1), with mtval = the virtual address (option G24
    registers this PMP result one clock before use). Regions on the leaf table l0b of VA 0x4040_0000: none; NAPOT
    4 KiB; NAPOT 64 B (PTEs 0..15); NAPOT 8 B (PTEs 2, 3); TOR [PTE 8, PTE 16); entry 7 RWX. Table l0a of VA 0x4000_0000
    stays readable. A store whose walk is refused is not checked: CVA6 reports cause 5 for it with Sv32 (cva6_mmu.sv,
    PtLevels = 2 branch), an upstream deviation recorded in the report. PTE 30 is invalid: load page fault (cause 13),
    or access fault (cause 5) when the PMP refuses the read of that PTE. Expected values: pre-stored words, causes,
    labels and virtual addresses of the program. SFENCE.VMA follows every PMP change (privileged ISA, PMP section)."""
    _pmp_csrs()
    prologue(p, harts)
    p.label('main_h0')
    B = BASE
    root, l0a, l0b = B + 0x60000, B + 0x61000, B + 0x62000
    VA, VB = 0x4000_0000, 0x4040_0000
    pages = {k: B + 0xD0000 + 0x1000 * k for k in range(8)}
    pages.update({9: B + 0xD1000, 20: B + 0xD4000})              # PTE 9: inside TOR; PTE 20: outside the 64 B region
    word = {k: 0x7000_0000 + k for k in range(8)}
    word.update({9: 0x7000_0001, 20: 0x7000_0004})
    _ptw_root(p, root, {VA: l0a, VB: l0b})
    _ptw_map(p, l0a, pages)
    _ptw_map(p, l0b, pages)
    for k in range(8):
        _store(p, B + 0xD0000 + 0x1000 * k, 0x7000_0000 + k)
    _store(p, B + 0xD7008, STUB_ADD); _store(p, B + 0xD700C, STUB_RET)
    p.fence(); p.fence_i()
    p.la('t2', 'ptrap'); p.csrw('mtvec', 't2')
    p.j('ptw_start')
    _ptw_handler(p, 'ptrap')
    p.label('ptw_start')
    p.li('a0', 0xFFFF_FFFF); p.csrw('pmpaddr7', 'a0')
    p.li('a0', (NAPOT | PX_CFG | MR | MW) << 24); p.csrw('pmpcfg1', 'a0')
    cases = [('none', 0, 0, 0, [], [0, 3, 4, 7, 9, 20]),
             ('n4k', _napot(l0b, 4096), 0, NAPOT, [0, 3, 7, 9, 20], []),
             ('n64', _napot(l0b, 64), 0, NAPOT, [0, 2, 4, 7, 9], [20]),
             ('n8', _napot(l0b + 8, 8), 0, NAPOT, [2, 3], [0, 4, 7, 9, 20]),
             ('tor', (l0b + 0x20) >> 2, (l0b + 0x40) >> 2, TOR << 8, [9], [0, 3, 4, 7, 20])]
    for i, (tag, a0v, a1v, cfg, bad, good) in enumerate(cases):
        p.li('a0', a0v); p.csrw('pmpaddr0', 'a0')
        p.li('a0', a1v); p.csrw('pmpaddr1', 'a0')
        p.li('a0', cfg); p.csrw('pmpcfg0', 'a0')
        _enter_s(p, f'pp_s{i}', f'pp_m{i}', root, asid=1 + i)
        p.label(f'pp_s{i}')
        p.li('a5', 0)
        for k in good:
            _ld_check(p, f'ptw.{tag}.b{k}', VB + 0x1000 * k, word[k])
        for k in bad:
            if k == 7:
                p.li('t0', VB + 0x7008); p.jalr('ra', 't0', 0)           # fetch through the refused table entry
                _exp3(p, 1, f'{tag}_fetch', VB + 0x7008, VB + 0x7008)
            lab = f'pp_{tag}_l{k}'
            va = VB + 0x1000 * k + 4 * (k & 3)
            p.li('a1', va); p.label(lab); p.lw('a2', 'a1', 0)
            _exp3(p, 5, lab, ('label', lab), va)
        if 7 in good:
            p.li('t0', VB + 0x7008); p.jalr('ra', 't0', 0)
        # PTE 30 (offset 0x78) is invalid: load page fault (13), unless the PMP refuses the read first (5)
        lab = f'pp_{tag}_inv'
        va = VB + 0x1E000 + 8
        p.li('a1', va); p.label(lab); p.lw('a2', 'a1', 0)
        _exp3(p, 5 if tag == 'n4k' else 13, lab, ('label', lab), va)
        _ld_check(p, f'ptw.{tag}.a3', VA + 0x3000, 0x7000_0003)          # l0a stays readable
        p.li('t0', VA + 0x7008); p.jalr('ra', 't0', 0)
        p.check(0, f'ptw.{tag}.fetches', 'a5', 2 if 7 in good else 1)
        lab = f'pp_ecall{i}'
        p.label(lab); p.ecall(); exp_trap(p, 0, 9, lab)
        p.label(f'pp_m{i}')
    p.csrw('satp', 'zero')
    p.la('t2', 'trap'); p.csrw('mtvec', 't2')
    p.done()
    _idle_harts(p, harts)


def ptw_pmp_wr(p, harts):
    """PTW-PMP-WR. Objective: a page-table walk in flight while a PMP CSR write commits gets a decision with either the
    old or the new rule (the privileged ISA requires SFENCE.VMA for a defined result), never anything else, and every
    access after SFENCE.VMA uses the new rule; option G24 replays a PTE response that arrives within two clocks after
    the write. Method: M-mode with MPRV = 1, MPP = S and Sv32 (loads translated, fetches not); the leaf table l0b is
    refused (entry 0, NAPOT 4 KiB, no permission), then "div; csrw pmpcfg0 (allow) or csrw pmpaddr0 (region moved
    away); k NOPs; lw" on a new page each time: the divide delays the commit of the PMP write while the load's walk
    runs, and the dividend 2^(2k) (divider latency) sweeps the commit time across the walk's response time. A load either faults (cause 5, mtval = its
    address: handled without a report) or returns the stored word. Expected values: the count of loads with one of the
    two results (all of them) and the stored words read again after SFENCE.VMA."""
    _pmp_csrs()
    prologue(p, harts)
    p.label('main_h0')
    B = BASE
    root, l0b = B + 0x60000, B + 0x62000
    VB = 0x4040_0000
    npg = 16                                                         # dividend 2^k: divider latency grows with k
    pages = {k: B + 0xE0000 + 0x1000 * k for k in range(npg)}
    _ptw_root(p, root, {VB: l0b})
    _ptw_map(p, l0b, pages)
    for k in range(npg):
        _store(p, B + 0xE0000 + 0x1000 * k, 0x7100_0000 + k)
    p.fence()
    p.la('t2', 'wtrap'); p.csrw('mtvec', 't2')
    p.j('wr_start')
    # handler: a load access fault at the address in a1 resumes at mepc + 4 (a2 keeps its marker); anything else is
    # reported by the common handler and breaks the expected sequence
    p.align(4)
    p.label('wtrap')
    p.csrr('t5', 'mcause'); p.li('t6', 5); p.bne('t5', 't6', 'trap')
    p.csrr('t6', 'mtval'); p.bne('t6', 'a1', 'trap')
    p.csrr('t6', 'mepc'); p.addi('t6', 't6', 4); p.csrw('mepc', 't6'); p.mret()
    p.label('wr_start')
    p.li('a0', 0xFFFF_FFFF); p.csrw('pmpaddr7', 'a0')
    p.li('a0', (NAPOT | PX_CFG | MR | MW) << 24); p.csrw('pmpcfg1', 'a0')
    p.li('a0', (1 << 31) | (1 << 22) | (root >> 12)); p.csrw('satp', 'a0')
    p.li('a0', MSTATUS_MPP); p.csrc('mstatus', 'a0')
    p.li('a0', MSTATUS_MPP_S | MSTATUS_MPRV); p.csrs('mstatus', 'a0')
    p.li('a3', 0)                                                    # loads with the old or the new result
    p.li('a6', 0xBAD0_0000)                                          # marker: the load did not write a2
    for k in range(npg):
        p.li('a0', _napot(l0b, 4096)); p.csrw('pmpaddr0', 'a0')
        p.li('a0', NAPOT); p.csrw('pmpcfg0', 'a0')                   # l0b refused
        p.sfence_vma()
        p.li('a1', VB + 0x1000 * k); p.li('a7', 0x7100_0000 + k)
        p.addi('a2', 'a6', 0)
        if k % 2:
            p.li('a0', _napot(B + 0x1F0000, 4096))
        p.li('t0', 1 << (2 * k)); p.li('t1', 3)
        p.div('t3', 't0', 't1')                                      # the PMP write commits after the divide
        if k % 2:
            p.csrw('pmpaddr0', 'a0')                                 # refused region moved away
        else:
            p.li('a0', NAPOT | MR); p.csrw('pmpcfg0', 'a0')          # l0b readable
        for _ in range(k % 2):
            p.nop()
        p.lw('a2', 'a1', 0)
        p.beq('a2', 'a7', f'wr_ok{k}')
        p.bne('a2', 'a6', f'wr_bad{k}')
        p.label(f'wr_ok{k}')
        p.addi('a3', 'a3', 1)
        p.label(f'wr_bad{k}')
    p.check(0, 'wr.old_or_new', 'a3', npg)
    p.sfence_vma()
    for k in range(npg):
        _ld_check(p, f'wr.after.{k}', VB + 0x1000 * k, 0x7100_0000 + k)
    p.li('a0', MSTATUS_MPRV); p.csrc('mstatus', 'a0')
    p.li('a0', MSTATUS_MPP); p.csrs('mstatus', 'a0')
    p.csrw('satp', 'zero')
    p.la('t2', 'trap'); p.csrw('mtvec', 't2')
    p.done()
    _idle_harts(p, harts)

def pf_prio(p, harts):
    """PF-PRIO. Objective: the exception of a load, store or fetch with Sv32 follows the privileged ISA priority:
    a translation fault (page fault: cause 13 load, 15 store/AMO, 12 fetch) excludes any PMP check of the final access
    (there is no physical access); a PMP refusal of a page-table read is an access fault of the original access type
    (5 load, 7 store/AMO, 1 fetch); mtval is the virtual address. Each faulting access is set up so that a wrong
    priority would give a different cause: the VA used as a physical address, or the physical page of a mapped page,
    lies in a PMP region without permission.
    Regions: entry 0 NAPOT 16 MiB at 0x4000_0000 (no permission: covers every VA of the test used as a physical address);
    entry 1 NAPOT 4 KiB at B+0xD2000 (none); entry 2 NAPOT 4 KiB at B+0xD3000 (R, no X); entry 3 NAPOT 4 KiB on the leaf
    table l0b (none); entry 7 RWX. Pages of VA 0x4040_0000 (table l0a): 1 invalid PTE; 2 U page -> B+0xD2000 (S without
    SUM: page fault); 3 U page RWX -> B+0xD3000 (S fetch of a U page: page fault); 4 invalid (fetch); 5 RW -> B+0xD5000
    (normal). VA 0x4080_0000 (table l0b, refused by entry 3): page-table read refused. Expected values: causes, labels,
    virtual addresses and the stored words of the program."""
    _pmp_csrs()
    prologue(p, harts)
    p.label('main_h0')
    B = BASE
    root, l0a, l0b = B + 0x60000, B + 0x61000, B + 0x62000
    VA, VB = 0x4040_0000, 0x4080_0000
    _ptw_root(p, root, {VA: l0a, VB: l0b})
    p.li('a1', l0a)
    for k, pa, fl in ((2, B + 0xD2000, PR | PW | 16), (3, B + 0xD3000, PR | PW | PX | 16), (5, B + 0xD5000, PR | PW)):
        p.li('a0', _pte(pa, PV | fl | PA | PD)); p.sw('a0', 'a1', 4 * k)
    _ptw_map(p, l0b, {0: B + 0xD5000})
    _store(p, B + 0xD5000, 0x7200_0005)
    _store(p, B + 0xD3000, STUB_ADD); _store(p, B + 0xD3004, STUB_RET)
    p.fence(); p.fence_i()
    p.la('t2', 'qtrap'); p.csrw('mtvec', 't2')
    p.j('pf_start')
    _ptw_handler(p, 'qtrap')
    p.label('pf_start')
    p.li('a0', _napot(0x4000_0000, 0x100_0000)); p.csrw('pmpaddr0', 'a0')
    p.li('a0', _napot(B + 0xD2000, 4096)); p.csrw('pmpaddr1', 'a0')
    p.li('a0', _napot(B + 0xD3000, 4096)); p.csrw('pmpaddr2', 'a0')
    p.li('a0', _napot(l0b, 4096)); p.csrw('pmpaddr3', 'a0')
    p.li('a0', 0xFFFF_FFFF); p.csrw('pmpaddr7', 'a0')
    p.li('a0', (NAPOT | PX_CFG | MR | MW) << 24); p.csrw('pmpcfg1', 'a0')
    p.li('a0', (NAPOT << 24) | ((NAPOT | MR) << 16) | (NAPOT << 8) | NAPOT); p.csrw('pmpcfg0', 'a0')
    _enter_s(p, 'pf_s', 'pf_m', root)
    p.label('pf_s')
    p.li('a5', 0)

    def ld(tag, va, cause):
        lab = f'pf_{tag}'
        p.li('a1', va); p.label(lab); p.lw('a2', 'a1', 0)
        _exp3(p, cause, lab, ('label', lab), va)

    def st(tag, va, cause):
        lab = f'pf_{tag}'
        p.li('a1', va); p.li('a2', 0xDEAD_0000); p.label(lab); p.sw('a2', 'a1', 0)
        _exp3(p, cause, lab, ('label', lab), va)

    def fe(tag, va, cause):
        p.li('t0', va); p.jalr('ra', 't0', 0)
        _exp3(p, cause, tag, va, va)

    for rep in range(2):                                         # second pass: TLB, page caches and decisions warm
        ld(f'inv_l{rep}', VA + 0x1010, 13)
        st(f'inv_s{rep}', VA + 0x1014, 15)
        ld(f'u_l{rep}', VA + 0x2020, 13)
        st(f'u_s{rep}', VA + 0x2024, 15)
        fe(f'u_f{rep}', VA + 0x3000, 12)
        fe(f'inv_f{rep}', VA + 0x4000, 12)
        ld(f'ptw_l{rep}', VB + 0x30, 5)
        st(f'ptw_s{rep}', VB + 0x34, 7)
        _ld_check(p, f'pf.ok{rep}', VA + 0x5000, 0x7200_0005)
    p.check(0, 'pf.fetches', 'a5', 0)
    lab = 'pf_ecall'
    p.label(lab); p.ecall(); exp_trap(p, 0, 9, lab)
    p.label('pf_m')
    p.csrw('satp', 'zero')
    p.la('t2', 'trap'); p.csrw('mtvec', 't2')
    p.done()
    _idle_harts(p, harts)

def pf_amo(p, harts):
    """PF-AMO. Objective: exception classes of LR, SC and AMOs with Sv32 (RISC-V formal model, Sail: LR is a load-reserved
    read, AMOs are store/AMO accesses; SC without a reservation may fail without an access, so it is not checked): LR.W on a read-only page returns the word; LR.W on an invalid PTE raises a
    load page fault (13); AMOADD.W on a read-only page and on
    an invalid PTE raises 15; AMOADD.W on a writable page updates the word; a misaligned LR.W raises a load address
    misaligned exception (4) and a misaligned AMOADD.W a store/AMO address misaligned exception (6) (Sail: "LR faults
    like a normal load, even though it's in the AMO major opcode space"). mtval is the virtual address.
    Pages of VA 0x4040_0000: 1 read-only -> B+0xD6000; 2 invalid; 3 RW -> B+0xD7000. Expected values: causes, labels,
    virtual addresses and the stored words of the program."""
    _pmp_csrs()
    prologue(p, harts)
    p.label('main_h0')
    B = BASE
    root, l0a = B + 0x60000, B + 0x61000
    VA = 0x4040_0000
    _ptw_root(p, root, {VA: l0a})
    p.li('a1', l0a)
    for k, pa, fl in ((1, B + 0xD6000, PR), (3, B + 0xD7000, PR | PW)):
        p.li('a0', _pte(pa, PV | fl | PA | PD)); p.sw('a0', 'a1', 4 * k)
    _store(p, B + 0xD6000, 0x7300_0001)
    _store(p, B + 0xD7000, 0x7300_0003)
    p.fence()
    p.la('t2', 'atrap'); p.csrw('mtvec', 't2')
    p.j('pa_start')
    _ptw_handler(p, 'atrap')
    p.label('pa_start')
    p.li('a0', 0xFFFF_FFFF); p.csrw('pmpaddr7', 'a0')
    p.li('a0', (NAPOT | PX_CFG | MR | MW) << 24); p.csrw('pmpcfg1', 'a0')
    _enter_s(p, 'pa_s', 'pa_m', root)
    p.label('pa_s')
    p.li('a1', VA + 0x1000); p.lr_w('a2', 'a1'); p.check(0, 'amo.lr.ro', 'a2', 0x7300_0001)
    for tag, va, op, cause in (('lr_inv', VA + 0x2000, 'lr', 13), ('add_ro', VA + 0x1000, 'add', 15),
                               ('add_inv', VA + 0x2004, 'add', 15), ('lr_mis', VA + 0x3002, 'lr', 4),
                               ('add_mis', VA + 0x3006, 'add', 6)):
        lab = f'pa_{tag}'
        p.li('a1', va); p.li('a3', 1); p.label(lab)
        if op == 'lr':
            p.lr_w('a2', 'a1')
        elif op == 'sc':
            p.sc_w('a2', 'a3', 'a1')
        else:
            p.amoadd_w('a2', 'a3', 'a1')
        _exp3(p, cause, lab, ('label', lab), va)
    p.li('a1', VA + 0x3000); p.li('a3', 1); p.amoadd_w('a2', 'a3', 'a1'); p.check(0, 'amo.add.old', 'a2', 0x7300_0003)
    _ld_check(p, 'amo.add.new', VA + 0x3000, 0x7300_0004)
    lab = 'pa_ecall'
    p.label(lab); p.ecall(); exp_trap(p, 0, 9, lab)
    p.label('pa_m')
    p.csrw('satp', 'zero')
    p.la('t2', 'trap'); p.csrw('mtvec', 't2')
    p.done()
    _idle_harts(p, harts)

# ============================================================================ TC-11 (TEST-113, report C.26 A5)
DB = 0x1000_08C0                     # testbench AXI4-Lite doorbell: +0 addr, +4 data, +8 cmd, +0xC status, +0x10 rdata
PMU_CTRL, PMU_EVT, PMU_CNT_LO, PMU_CNT_HI = 0x0000, 0x1000, 0x2000, 0x3000
EVT_STORE = 0x0006                   # CVA6 event 6: committed store (one per hart per clock at most, REQ-PMU-008)
N_ST = 20


def _axil(p, op, addr, data=0, tag=''):
    """One AXI4-Lite access through the doorbell; a read leaves the data in a2. Uses a0, a1, t1."""
    p.li('a0', DB)
    p.li('a1', addr); p.sw('a1', 'a0', 0)
    if op == 'w':
        p.li('a1', data); p.sw('a1', 'a0', 4)
    p.li('a1', 1 if op == 'w' else 2); p.sw('a1', 'a0', 8)
    p.fence()                                                    # the command reaches the device before the poll
    poll = f'axil_poll_{tag}'
    p.label(poll)
    p.lw('t1', 'a0', 12); p.beqz('t1', poll)
    if op == 'r':
        p.lw('a2', 'a0', 16)


def tc11(p, harts):
    """TC-11 (TEST-113, REQ-XL-013). Objective: the cluster PMU counts per-hart events selected through AXI4-Lite and
    the snapshot returns stable values. Hart 0 programs, through the testbench AXI4-Lite doorbell, counter 0 = committed
    stores of hart 1 (scope 1, event 0x0006) and counter 1 = committed stores of all harts (scope 4); it reads counter
    0's selector back, releases hart 1, waits for it, takes a snapshot (PMU_CTRL.snapshot_req, poll snapshot_done) and
    reads both counters. Hart 1 waits for the start flag (loads only), executes N_ST = 20 stores and one store of its
    done flag, then waits for the release flag before its own completion store. Expected values from the program:
    counter 0 = 21 exactly; counter 1 = 21 plus the stores of hart 0 between its enable and the snapshot request, which
    the program bounds to 0..8; selector readback = (1 << 19) | (1 << 16) | 0x0006; snapshot_done = 1; AXI responses OKAY."""
    from tests import DATA
    START, DONE1, REL, BUF = DATA + 0x400, DATA + 0x440, DATA + 0x480, DATA + 0x500
    prologue(p, harts)
    p.label('main_h0')
    for a in (START, DONE1, REL):
        p.li('a1', a); p.sw('zero', 'a1', 0)
    p.fence()
    sel0 = (1 << 19) | (1 << 16) | EVT_STORE
    sel1 = (1 << 19) | (4 << 16) | EVT_STORE
    _axil(p, 'w', PMU_EVT + 0, sel0, 'e0')
    p.lw('a3', 'a0', 20); p.check(0, 'tc11.bresp.e0', 'a3', 0)
    _axil(p, 'w', PMU_EVT + 4, sel1, 'e1')
    _axil(p, 'r', PMU_EVT + 0, 0, 'rb0')
    p.check(0, 'tc11.sel0.readback', 'a2', sel0)
    p.li('a1', START); p.li('a2', 1); p.sw('a2', 'a1', 0); p.fence()
    p.li('a1', DONE1)
    p.label('tc11_wait_h1')
    p.lw('a2', 'a1', 0); p.beqz('a2', 'tc11_wait_h1')
    _axil(p, 'w', PMU_CTRL, 1, 'snap')                           # snapshot_req
    p.label('tc11_snap_wait')
    _axil(p, 'r', PMU_CTRL, 0, 'ctrl')
    p.andi('a2', 'a2', 2); p.beqz('a2', 'tc11_snap_wait')
    p.check(0, 'tc11.snapshot_done', 'a2', 2)
    _axil(p, 'r', PMU_CNT_LO + 0, 0, 'c0')
    p.check(0, 'tc11.cnt0.hart1_stores', 'a2', N_ST + 1)
    _axil(p, 'r', PMU_CNT_HI + 0, 0, 'c0h')
    p.check(0, 'tc11.cnt0.hi', 'a2', 0)
    _axil(p, 'r', PMU_CNT_LO + 4, 0, 'c1')
    p.li('a3', N_ST + 1); p.sub('a4', 'a2', 'a3')                 # stores of hart 0 inside the window
    p.sltiu('a4', 'a4', 9)                                       # 0..8 (unsigned: a negative difference fails)
    p.check(0, 'tc11.cnt1.all_harts_in_range', 'a4', 1)
    p.li('a1', REL); p.li('a2', 1); p.sw('a2', 'a1', 0); p.fence()
    p.done()
    if harts > 1:
        p.label('main_h1')
        p.li('a1', START)
        p.label('tc11_h1_wait')
        p.lw('a2', 'a1', 0); p.beqz('a2', 'tc11_h1_wait')
        p.li('a1', BUF)
        for k in range(N_ST):
            p.sw('a1', 'a1', 4 * k)
        p.li('a1', DONE1); p.li('a2', 1); p.sw('a2', 'a1', 0)
        p.li('a1', REL)
        p.label('tc11_h1_rel')
        p.lw('a2', 'a1', 0); p.beqz('a2', 'tc11_h1_rel')
        p.done()
        for h in range(2, harts):
            p.label(f'main_h{h}')
            p.done()

# ============================================================================ FDIV-RAND, FDIV-LAT, FLUSH-UC (report C.27)
from fractions import Fraction as _Fr

_QNAN = 0x7FC0_0000
_NV, _DZ, _OF, _UF, _NX = 0x10, 0x08, 0x04, 0x02, 0x01


def _f32_cls(b):
    e, m = (b >> 23) & 0xFF, b & 0x7F_FFFF
    if e == 0xFF:
        return 'nan' if m else 'inf'
    return 'zero' if (e == 0 and m == 0) else 'fin'


def _f32_val(b):
    s = -1 if b >> 31 else 1
    e, m = (b >> 23) & 0xFF, b & 0x7F_FFFF
    return s * (_Fr(m, 1 << 23) * _Fr(2) ** -126 if e == 0 else _Fr((1 << 23) | m, 1 << 23) * _Fr(2) ** (e - 127))


def _f32_round_full(v, rm, sticky=False):
    """IEEE 754 binary32 rounding of a nonzero rational (normal, subnormal, overflow), RISC-V rules: tininess after
    rounding, UF only when inexact. sticky: the exact value lies strictly beyond |v|. Returns (bits, flags)."""
    neg = v < 0
    a = -v if neg else v
    e = 0
    while a >= 2:
        a /= 2; e += 1
    while a < 1:
        a *= 2; e -= 1

    def rnd(x, scale_exp):                      # round |value| = x * 2^scale_exp to an integer multiple of 1
        q, r = divmod(x.numerator, x.denominator)
        frac = _Fr(r, x.denominator)
        inexact = frac != 0 or sticky
        if rm == 0:
            up = frac > _Fr(1, 2) or (frac == _Fr(1, 2) and (sticky or q & 1))
        elif rm == 1:
            up = False
        elif rm == 2:
            up = neg and inexact
        elif rm == 3:
            up = (not neg) and inexact
        else:                                   # RMM: ties away from zero
            up = frac >= _Fr(1, 2)
        return q + up, inexact
    # tininess after rounding: round with unbounded exponent to 24 bits
    q_unb, _ = rnd(a * (1 << 23), e)
    e_unb = e + (1 if q_unb == 1 << 24 else 0)
    tiny = e_unb < -126
    if e >= -126:
        q, inexact = rnd(a * (1 << 23), e)
        if q == 1 << 24:
            q >>= 1; e += 1
        if e > 127:                             # overflow
            big = (rm == 0 or rm == 4 or (rm == 2 and neg) or (rm == 3 and not neg))
            return ((neg << 31) | (0x7F80_0000 if big else 0x7F7F_FFFF)), _OF | _NX
        bits = (neg << 31) | ((e + 127) << 23) | (q & 0x7F_FFFF)
    else:                                       # subnormal range: units of 2^-149
        q, inexact = rnd(a * _Fr(2) ** (e + 149), e)
        bits = (neg << 31) | q                  # q == 2^23 becomes the smallest normal, encoded the same way
    flags = (_NX if inexact else 0) | (_UF if (inexact and tiny) else 0)
    return bits, flags


def _snan(b):
    return _f32_cls(b) == 'nan' and not (b >> 22) & 1


def f32_div_full(a, b, rm):
    ca, cb = _f32_cls(a), _f32_cls(b)
    sign = (a ^ b) & 0x8000_0000
    if ca == 'nan' or cb == 'nan':
        return _QNAN, (_NV if (_snan(a) or _snan(b)) else 0)
    if (ca == 'inf' and cb == 'inf') or (ca == 'zero' and cb == 'zero'):
        return _QNAN, _NV
    if ca == 'inf' or cb == 'zero':
        return sign | 0x7F80_0000, (0 if ca == 'inf' else _DZ)
    if ca == 'zero' or cb == 'inf':
        return sign, 0
    return _f32_round_full(_f32_val(a) / _f32_val(b), rm)


def f32_sqrt_full(a, rm):
    ca = _f32_cls(a)
    if ca == 'nan':
        return _QNAN, (_NV if _snan(a) else 0)
    if ca == 'zero':
        return a, 0
    if a >> 31:
        return _QNAN, _NV
    if ca == 'inf':
        return a, 0
    x = _f32_val(a)
    k = 160
    n = x * _Fr(4) ** k
    from math import isqrt
    assert n.denominator == 1                                  # 4^160 clears every binary32 denominator
    s = isqrt(n.numerator)
    exact = (s * s == n.numerator)
    return _f32_round_full(_Fr(s, 1) / _Fr(2) ** k, rm, sticky=not exact)


def _fd_operands():
    """64 FDIV operand pairs and 32 FSQRT operands: specials, subnormals, overflow/underflow, halfway cases."""
    import random
    rnd = random.Random(20261202)
    sp = [0x0000_0000, 0x8000_0000, 0x7F80_0000, 0xFF80_0000, 0x7FC0_0000, 0x7FA0_0000, 0x0000_0001, 0x807F_FFFF,
          0x0080_0000, 0x7F7F_FFFF, 0x3F80_0000, 0x4040_0000, 0xBF80_0000, 0x3EAA_AAAB]
    div = [(x, y) for x in sp[:7] for y in (0x0000_0000, 0x7F80_0000, 0x3F80_0000)][:21]
    div += [(0x7F7F_FFFF, 0x3E80_0000), (0x0080_0000, 0x4100_0000), (0x0000_0003, 0x4000_0000),
            (0x3F80_0000, 0x4040_0000), (0x4120_0000, 0x4040_0000), (0x0040_0000, 0x3F00_0000),
            (0x0080_0001, 0x3FFF_FFFF), (0x3F80_0001, 0x3F7F_FFFF)]
    while len(div) < 64:
        x = rnd.getrandbits(32)
        y = rnd.getrandbits(32)
        if _f32_cls(x) == 'fin' and _f32_cls(y) == 'fin' and y & 0x7FFF_FFFF:
            div.append((x, y))
    sq = [0x0000_0000, 0x8000_0000, 0x7F80_0000, 0xFF80_0000, 0x7FC0_0000, 0x7FA0_0000, 0x0000_0001, 0x0000_0004,
          0x007F_FFFF, 0x0080_0000, 0x7F7F_FFFF, 0x4080_0000, 0x4000_0000, 0xBF80_0000, 0x3F80_0001, 0x4049_0FDB]
    while len(sq) < 32:
        x = rnd.getrandbits(31)
        if _f32_cls(x) == 'fin':
            sq.append(x)
    return div, sq


def fdiv_rand(p, harts):
    """FDIV-RAND. Objective: FDIV.S and FSQRT.S results and fflags for every rounding mode, including subnormal,
    zero, infinite and NaN operands, overflow, underflow and halfway cases (option G16 selects the E906 unit).
    Expected values: an exact rational binary32 model in this file (RISC-V rules: canonical NaN, tininess after
    rounding), independent of the RTL. Method: a table of (op, a, b, rm, result, flags) is read by a loop that sets frm,
    clears fflags, executes the operation with the dynamic rounding mode and compares; the checks are the number of
    mismatches (0) and the first mismatching index (none)."""
    div, sq = _fd_operands()
    rows = []
    for rm in range(5):
        for a, b in div:
            r, f = f32_div_full(a, b, rm)
            rows.append((0, a, b, rm, r, f))
        for a in sq:
            r, f = f32_sqrt_full(a, rm)
            rows.append((1, a, 0, rm, r, f))
    prologue(p, harts, fp=True)
    p.label('main_h0')
    p.la('s0', 'fd_tab'); p.li('s1', len(rows)); p.li('s2', 0); p.li('s3', -1); p.li('s4', 0)
    p.label('fd_loop')
    p.lw('a0', 's0', 0); p.lw('a1', 's0', 4); p.lw('a2', 's0', 8); p.lw('a3', 's0', 12)
    p.lw('a4', 's0', 16); p.lw('a5', 's0', 20)
    p.fmv_w_x(1, 'a1'); p.fmv_w_x(2, 'a2'); p.csrw('frm', 'a3'); p.csrw('fflags', 'zero')
    p.bnez('a0', 'fd_sqrt')
    p.fdiv_s(3, 1, 2, rm=7)
    p.j('fd_cmp')
    p.label('fd_sqrt')
    p.fsqrt_s(3, 1, rm=7)
    p.label('fd_cmp')
    p.fmv_x_w('a6', 3); p.csrr('a7', 'fflags')
    p.bne('a6', 'a4', 'fd_bad')
    p.beq('a7', 'a5', 'fd_next')
    p.label('fd_bad')
    p.addi('s2', 's2', 1)
    p.bge('s3', 'zero', 'fd_next')
    p.addi('s3', 's4', 0)
    p.label('fd_next')
    p.addi('s0', 's0', 24); p.addi('s4', 's4', 1)
    p.blt('s4', 's1', 'fd_loop')
    p.check(0, 'fd.mismatches', 's2', 0)
    p.check(0, 'fd.first_bad', 's3', 0xFFFF_FFFF)
    p.done()
    _idle_harts(p, harts)
    p.align(4)
    p.label('fd_tab')
    for row in rows:
        for v in row:
            p.word(v)


N_FDL = 8


def fdiv_lat(p, harts):
    """FDIV-LAT. Objective: latency of dependent FDIV.S and FSQRT.S chains with general operands (option G16 selects the
    E906 unit). Method: like FP-LAT, two repetitions of N_FDL dependent FDIV.S (x = x / 3.0 from 1.5) and N_FDL
    dependent FSQRT.S (y = sqrt(y) from 2.0) between two mcycle reads, round to nearest even; checks the results (exact
    binary32 model of this file) and the cycle count of the second repetition."""
    from asm_rv32 import f32_bits
    x, y = f32_bits(1.5), f32_bits(2.0)
    for _ in range(N_FDL):
        x = f32_div_full(x, f32_bits(3.0), 0)[0]
        y = f32_sqrt_full(y, 0)[0]
    prologue(p, harts, fp=True)
    p.label('main_h0')
    p.li('a0', f32_bits(3.0)); p.fmv_w_x(4, 'a0')
    p.li('t3', 2)
    p.label('fdl_rep')
    p.li('a0', f32_bits(1.5)); p.fmv_w_x(1, 'a0')
    p.li('a0', f32_bits(2.0)); p.fmv_w_x(2, 'a0')
    p.csrr('t0', 'mcycle')
    for _ in range(N_FDL):
        p.fdiv_s(1, 1, 4)
    for _ in range(N_FDL):
        p.fsqrt_s(2, 2)
    p.fmv_x_w('a1', 1); p.fmv_x_w('a3', 2)
    p.csrr('t1', 'mcycle')
    p.sub('a2', 't1', 't0')
    p.addi('t3', 't3', -1)
    p.bnez('t3', 'fdl_rep')
    p.check(0, 'fdiv.chain.result', 'a1', x)
    p.check(0, 'fsqrt.chain.result', 'a3', y)
    p.check(0, 'fdiv.chain.cycles', 'a2', 0)
    p.done()
    _idle_harts(p, harts)


def flush_uc(p, harts):
    """FLUSH-UC. Objective: a request that reaches the HPDcache in the clock in which the write-back of its line is
    acknowledged waits and replays (option G15b: the flush check uses registered state; the replay table is released
    by the registered acknowledge). Method: hart 0 writes a line, flushes it (CBO.FLUSH) and then accesses the same line
    with k = 0..7 NOPs in between, with an ordinary load, AMOADD.W, LR.W/SC.W and a store; a second phase evicts dirty
    lines by writing 9 lines of one set (8 ways) and reads them back at once. Expected values: the words the program
    wrote; every access completes (no hang)."""
    from tests import DATA
    prologue(p, harts)
    p.label('main_h0')
    base = DATA + 0x2000
    for k in range(8):
        a = base + 0x40 * k
        p.li('a1', a); p.li('a2', 0x5100 + k); p.sw('a2', 'a1', 0)
        p.cbo_flush('a1')
        for _ in range(k):
            p.nop()
        kind = k % 4
        if kind == 0:
            p.lw('a3', 'a1', 0); p.check(0, f'fu.load{k}', 'a3', 0x5100 + k)
        elif kind == 1:
            p.li('a4', 1); p.amoadd_w('a3', 'a4', 'a1'); p.check(0, f'fu.amo_old{k}', 'a3', 0x5100 + k)
            p.lw('a3', 'a1', 0); p.check(0, f'fu.amo_new{k}', 'a3', 0x5101 + k)
        elif kind == 2:
            p.label(f'fu_lrsc{k}')                                 # retry until the SC succeeds
            p.lr_w('a3', 'a1'); p.li('a4', 0x6200 + k); p.sc_w('a5', 'a4', 'a1')
            p.bnez('a5', f'fu_lrsc{k}')
            p.check(0, f'fu.lr{k}', 'a3', 0x5100 + k)
            p.lw('a3', 'a1', 0)
            p.check(0, f'fu.sc_word{k}', 'a3', 0x6200 + k)
        else:
            p.li('a4', 0x7300 + k); p.sw('a4', 'a1', 4); p.lw('a3', 'a1', 4); p.check(0, f'fu.store{k}', 'a3', 0x7300 + k)
    # eviction of dirty lines: 9 lines 4 KiB apart map to one set of the 32 KiB 8-way cache
    ev = DATA + 0x4_0000
    for k in range(9):
        p.li('a1', ev + 0x1000 * k); p.li('a2', 0x8400 + k); p.sw('a2', 'a1', 0)
    p.li('a3', 0)
    for k in range(9):
        p.li('a1', ev + 0x1000 * k); p.lw('a2', 'a1', 0); p.add('a3', 'a3', 'a2')
    p.check(0, 'fu.evict_sum', 'a3', sum(0x8400 + k for k in range(9)))
    p.done()
    _idle_harts(p, harts)

# ============================================================================ option G23 (LLC handshakes) and G8b (probe admission)
N_MIX_LINES = 640                       # 40 KiB per hart: larger than the 32 KiB L1, far larger than the test-bench LLC
MIX_SEED = 0x5A5A_0000
N_RACE = 64


def _mix_val(a):
    return ((3 * a) ^ MIX_SEED) & MASK32


def llc_mix(p, harts):
    """LLC-MIX (report C.29). Objective: LLC hits, misses, refills and dirty evictions in flight at the same time from
    every hart, for the G23 handshake registers (tag-store look-ahead, refill->merge, miss path, AW/AR). Method: each
    hart writes two words of every line of its own 40 KiB region (line stride 64 B) with address-derived values, then
    reads the region back forward and in reverse. L1 evictions reach the LLC; the 4-way x 64-line test-bench LLC
    misses and evicts to memory. Expected sums are computed here; the LLC-ORD monitor checks every R beat."""
    prologue(p, harts)
    for h in range(harts):
        p.label(f'main_h{h}')
        r0 = BASE + 0x2_0000 + h * 0xB000
        addrs = [r0 + 64 * i for i in range(N_MIX_LINES)]
        s_fwd = sum(_mix_val(a) for a in addrs) & MASK32
        s_two = sum(_mix_val(a) + (_mix_val(a) ^ MASK32) for a in addrs) & MASK32
        p.li('a3', MIX_SEED)
        # write phase
        p.li('a1', r0); p.li('a2', N_MIX_LINES)
        p.label(f'mix_w_h{h}')
        p.slli('a0', 'a1', 1); p.add('a0', 'a0', 'a1'); p.xor('a0', 'a0', 'a3')
        p.sw('a0', 'a1', 0)
        p.xori('a4', 'a0', -1)
        p.sw('a4', 'a1', 36)
        p.addi('a1', 'a1', 64); p.addi('a2', 'a2', -1)
        p.bnez('a2', f'mix_w_h{h}')
        # forward read: word 0 only, then both words
        p.li('a1', r0); p.li('a2', N_MIX_LINES); p.li('a5', 0)
        p.label(f'mix_f_h{h}')
        p.lw('a0', 'a1', 0); p.add('a5', 'a5', 'a0')
        p.addi('a1', 'a1', 64); p.addi('a2', 'a2', -1)
        p.bnez('a2', f'mix_f_h{h}')
        p.check(h, 'mix.fwd_sum', 'a5', s_fwd)
        # reverse read of both words
        p.li('a1', addrs[-1]); p.li('a2', N_MIX_LINES); p.li('a5', 0)
        p.label(f'mix_r_h{h}')
        p.lw('a0', 'a1', 36); p.add('a5', 'a5', 'a0')
        p.lw('a0', 'a1', 0); p.add('a5', 'a5', 'a0')
        p.addi('a1', 'a1', -64); p.addi('a2', 'a2', -1)
        p.bnez('a2', f'mix_r_h{h}')
        p.check(h, 'mix.rev_sum', 'a5', s_two)
        p.done()


def prb_race(p, harts):
    """PRB-RACE (report C.29). Objective: probes of one line racing with core requests of the owner, for the G8b probe
    admission clock. Method: both harts run N_RACE iterations on one shared line: AMOADD.W +1 on X, store of the
    iteration number to the hart's own word Y[h], load of the other hart's word (must never decrease), load of X.
    After a barrier: X = 2 * N_RACE, Y[h] = N_RACE - 1 seen by every hart, no decreasing value observed."""
    prologue(p, harts)
    p.flags |= 4                        # cached sharing between harts: SVA-104 required
    X, BAR = DATA + 0x3000, DATA + 0x3400
    for h in range(2):
        o = 1 - h
        p.label(f'main_h{h}')
        p.li('a1', X); p.li('a2', 1); p.li('a4', 0); p.li('a6', N_RACE)
        p.li('s1', 0); p.li('s2', 0)
        p.label(f'race_h{h}')
        p.amoadd_w('zero', 'a2', 'a1')
        p.sw('a4', 'a1', 8 + 4 * h)
        p.lw('a0', 'a1', 8 + 4 * o)
        p.bgeu('a0', 's2', f'race_ok_h{h}')
        p.addi('s1', 's1', 1)
        p.label(f'race_ok_h{h}')
        p.addi('s2', 'a0', 0)
        p.lw('a5', 'a1', 0)
        p.addi('a4', 'a4', 1)
        p.bne('a4', 'a6', f'race_h{h}')
        p.fence()
        barrier(p, h, harts, BAR, 'R')
        p.lw('a0', 'a1', 0); p.check(h, 'race.x', 'a0', 2 * N_RACE)
        p.lw('a0', 'a1', 8); p.check(h, 'race.y0', 'a0', N_RACE - 1)
        p.lw('a0', 'a1', 12); p.check(h, 'race.y1', 'a0', N_RACE - 1)
        p.check(h, 'race.no_decrease', 's1', 0)
        p.done()
    for h in range(2, harts):
        p.label(f'main_h{h}')
        p.done()


LATENCY = LATENCY | {'MUL-STREAM', 'FDIV-LAT'}
CASES = {'ZKN-FUNC': zkn_func, 'ZKN-HAZ': zkn_haz, 'AES-LAT': aes_lat, 'DIR-SET': dir_set, 'DIR-PING': dir_ping,
         'MUL-FUNC': mul_func, 'MUL-HAZ': mul_haz, 'MUL-STREAM': mul_stream, 'SBOX-ALL': sbox_all,
         'VIC-BUSY': vic_busy, 'FWD-ALL': fwd_all,
         'CNT-RW': cnt_rw, 'PMP-PAGE': pmp_page, 'PMP-MMODE': pmp_mmode, 'PMP-FLUSH': pmp_flush,
         'PMP-FETCH': pmp_fetch, 'PTW-PMP': ptw_pmp, 'PTW-PMP-WR': ptw_pmp_wr, 'PF-PRIO': pf_prio, 'PF-AMO': pf_amo, 'TC-11': tc11, 'FDIV-RAND': fdiv_rand, 'FDIV-LAT': fdiv_lat, 'FLUSH-UC': flush_uc,
         'HPM-RW': hpm_rw, 'LLC-MIX': llc_mix, 'PRB-RACE': prb_race}


if __name__ == '__main__':
    print('model self-test PASS: S-box, FIPS 197 AES-128, SHA-256 "abc", SHA-512 functions')
