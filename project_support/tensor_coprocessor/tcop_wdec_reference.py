"""Bit-exact reference for the optional weight-decoder streams (PARA_WDEC_MODE, companion section 3.6).

Weights are signed INT8 values of a K-by-N matrix B. Each output column n has its own stream, so one packed
blob serves every array geometry. Columns are stored in order and every column stream is padded with zero
bytes to a multiple of four. Variant 1 (bitmap) groups 64 weights along K; variant 2 (table) groups 256.
"""

GROUP_BITMAP = 64
GROUP_TABLE = 256
TABLE_GROUP_BYTES = 16 + GROUP_TABLE // 2


def _signed(value):
    if not -128 <= value <= 127:
        raise ValueError("weights must be signed INT8")
    return value & 0xFF


def _pad4(stream):
    return stream + bytes(-len(stream) % 4)


def _column_groups(column, group):
    padded = list(column) + [0] * (-len(column) % group)
    return [padded[start:start + group] for start in range(0, len(padded), group)]


def encode_bitmap(matrix_kn):
    """Return (stream, offsets) for variant 1. offsets has N + 1 little-endian u32 byte offsets."""
    k = len(matrix_kn)
    n = len(matrix_kn[0]) if k else 0
    stream = bytearray()
    offsets = [0]
    for col in range(n):
        column_stream = bytearray()
        for weights in _column_groups([matrix_kn[row][col] for row in range(k)], GROUP_BITMAP):
            bitmap = bytearray(GROUP_BITMAP // 8)
            for index, weight in enumerate(weights):
                if weight:
                    bitmap[index // 8] |= 1 << (index % 8)
            column_stream += bitmap + bytes(_signed(w) for w in weights if w)
        stream += _pad4(bytes(column_stream))
        offsets.append(len(stream))
    return bytes(stream), offsets


def decode_bitmap(stream, offsets, k):
    """Decode variant 1 back to a K-by-N list of lists, checking every stated bound."""
    n = len(offsets) - 1
    out = [[0] * n for _ in range(k)]
    if offsets[0] != 0 or offsets[-1] != len(stream) or any(b < a or a % 4 for a, b in zip(offsets, offsets[1:])):
        raise ValueError("invalid offset table")
    for col in range(n):
        position, end = offsets[col], offsets[col + 1]
        for group_start in range(0, k, GROUP_BITMAP):
            if position + 8 > end:
                raise ValueError("column stream ends inside a bitmap")
            bitmap = stream[position:position + 8]
            position += 8
            for index in range(GROUP_BITMAP):
                if bitmap[index // 8] >> (index % 8) & 1:
                    if position >= end:
                        raise ValueError("column stream ends inside packed weights")
                    value = stream[position]
                    position += 1
                    if group_start + index < k:
                        out[group_start + index][col] = value - 256 if value > 127 else value
                    elif value:
                        raise ValueError("nonzero padding weight")
        if any(stream[position:end]):
            raise ValueError("nonzero column padding")
    return out


def encode_table_exact(matrix_kn):
    """Encode variant 2 when each 256-weight group holds at most 16 distinct values; otherwise raise."""
    k = len(matrix_kn)
    n = len(matrix_kn[0]) if k else 0
    stream = bytearray()
    for col in range(n):
        for weights in _column_groups([matrix_kn[row][col] for row in range(k)], GROUP_TABLE):
            codebook = sorted(set(weights))
            if len(codebook) > 16:
                raise ValueError("group has more than 16 distinct weights; quantize first")
            codebook += [0] * (16 - len(codebook))
            indices = [codebook.index(w) for w in weights]
            stream += bytes(_signed(v) for v in codebook)
            stream += bytes(indices[i] | indices[i + 1] << 4 for i in range(0, GROUP_TABLE, 2))
    return bytes(stream)


def decode_table(stream, k, n):
    """Decode variant 2 to a K-by-N list of lists. The stream length is fixed by K and N."""
    groups = -(-k // GROUP_TABLE)
    if len(stream) != groups * n * TABLE_GROUP_BYTES:
        raise ValueError("table stream length does not match K and N")
    out = [[0] * n for _ in range(k)]
    position = 0
    for col in range(n):
        for group_start in range(0, groups * GROUP_TABLE, GROUP_TABLE):
            codebook = [v - 256 if v > 127 else v for v in stream[position:position + 16]]
            packed = stream[position + 16:position + TABLE_GROUP_BYTES]
            position += TABLE_GROUP_BYTES
            for index in range(GROUP_TABLE):
                nibble = packed[index // 2] >> (4 * (index % 2)) & 0xF
                if group_start + index < k:
                    out[group_start + index][col] = codebook[nibble]
    return out


def bitmap_bytes_per_group(zero_fraction_numerator, zero_fraction_denominator=64):
    """Stream bytes for one 64-weight group with the given number of zero weights."""
    return GROUP_BITMAP // 8 + GROUP_BITMAP - zero_fraction_numerator * GROUP_BITMAP // zero_fraction_denominator
