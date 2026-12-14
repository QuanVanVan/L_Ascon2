import hmac
from .hoan_vi import ascon_p, lay_tang

IV = 0x00001000808C0001         # IV của Ascon-AEAD128
KEY_BYTES = 16
NONCE_BYTES = 16
TAG_BYTES = 16
RATE_BYTES = 16                 # rate = (x0, x1)
DOMAIN_SEP = 1 << 63
MASK64 = (1 << 64) - 1

def byte_sang_tu(b):
    return int.from_bytes(bytes(b), "little")

def byte_sang_cac_tu(b):
    """16 byte -> hai từ 64 bit."""
    return [byte_sang_tu(b[i:i + 8]) for i in range(0, len(b), 8)]

def tu_sang_byte(x):
    return (x & MASK64).to_bytes(8, "little")

def doc_rate(s):
    """(x0, x1) dưới dạng 16 byte."""
    return tu_sang_byte(s[0]) + tu_sang_byte(s[1])

def chia_khoi(data):
    return [data[i:i + RATE_BYTES] for i in range(0, len(data), RATE_BYTES)]

def dem_du_lieu(data):
    """Đệm: thêm byte 0x01 rồi các byte 0 cho đủ bội của 16 byte."""
    return bytes(data) + b"\x01" + bytes(-(len(data) + 1) % RATE_BYTES)

def xor_vao_rate(s, khoi):
    s[0] ^= byte_sang_tu(khoi[0:8])
    s[1] ^= byte_sang_tu(khoi[8:16])

def khoi_tao(key, nonce, layer):
    if len(key) != KEY_BYTES or len(nonce) != NONCE_BYTES:
        raise ValueError("Key và Nonce phải dài 16 byte")
    k0, k1 = byte_sang_cac_tu(key)
    n0, n1 = byte_sang_cac_tu(nonce)
    s = [IV, k0, k1, n0, n1]
    ascon_p(s, 12, layer)
    s[3] ^= k0
    s[4] ^= k1
    return s

def xu_ly_ad(s, ad, layer):
    if ad:                                          # A rỗng: bỏ qua, không đệm
        for khoi in chia_khoi(dem_du_lieu(ad)):
            xor_vao_rate(s, khoi)
            ascon_p(s, 8, layer)
    s[4] ^= DOMAIN_SEP

def xu_ly_ban_ro(s, pt, layer):
    cac_khoi = chia_khoi(dem_du_lieu(pt))
    ct = b""
    for khoi in cac_khoi[:-1]:
        xor_vao_rate(s, khoi)
        ct += doc_rate(s)
        ascon_p(s, 8, layer)
    xor_vao_rate(s, cac_khoi[-1])
    ct += doc_rate(s)[:len(pt) % RATE_BYTES]
    return ct

def xu_ly_ban_ma(s, ct, layer):
    n = len(ct) // RATE_BYTES * RATE_BYTES          # phần gồm các khối đầy đủ
    pt = b""
    for khoi in chia_khoi(ct[:n]):
        pt += bytes(a ^ b for a, b in zip(doc_rate(s), khoi))
        s[0], s[1] = byte_sang_tu(khoi[0:8]), byte_sang_tu(khoi[8:16])
        ascon_p(s, 8, layer)
    cuoi = ct[n:]
    rate = bytearray(doc_rate(s))
    pt += bytes(a ^ b for a, b in zip(rate, cuoi))
    rate[:len(cuoi)] = cuoi
    rate[len(cuoi)] ^= 0x01
    s[0], s[1] = byte_sang_tu(rate[0:8]), byte_sang_tu(rate[8:16])
    return pt

def ket_thuc(s, key, layer):
    k0, k1 = byte_sang_cac_tu(key)
    s[2] ^= k0
    s[3] ^= k1
    ascon_p(s, 12, layer)
    return tu_sang_byte(s[3] ^ k0) + tu_sang_byte(s[4] ^ k1)

def ma_hoa(key: bytes, nonce: bytes, ad: bytes, pt: bytes, layer="ascon"):
    lin = lay_tang(layer)
    s = khoi_tao(key, nonce, lin)
    xu_ly_ad(s, ad, lin)
    ct = xu_ly_ban_ro(s, pt, lin)
    return ct, ket_thuc(s, key, lin)

def _giai_ma_va_tinh_tag(key, nonce, ad, ct, lin):
    s = khoi_tao(key, nonce, lin)
    xu_ly_ad(s, ad, lin)
    pt = xu_ly_ban_ma(s, ct, lin)
    return pt, ket_thuc(s, key, lin)

def tinh_lai_tag(key: bytes, nonce: bytes, ad: bytes, ct: bytes, layer="ascon") -> bytes:
    return _giai_ma_va_tinh_tag(key, nonce, ad, ct, lay_tang(layer))[1]

def giai_ma(key: bytes, nonce: bytes, ad: bytes, ct: bytes, tag: bytes, layer="ascon"):
    lin = lay_tang(layer)
    if len(tag) != TAG_BYTES:
        return None
    pt, expected = _giai_ma_va_tinh_tag(key, nonce, ad, ct, lin)
    ok = hmac.compare_digest(expected, bytes(tag))       # so sánh thời gian hằng
    return pt if ok else None

def ma_hoa_kat(key, nonce, ad, pt, layer="ascon"):
    c, t = ma_hoa(key, nonce, ad, pt, layer)
    return c + t

def giai_ma_kat(key, nonce, ad, ct_tag, layer="ascon"):
    if len(ct_tag) < TAG_BYTES:
        return None
    return giai_ma(key, nonce, ad, ct_tag[:-TAG_BYTES], ct_tag[-TAG_BYTES:], layer)
