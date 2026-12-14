from .xu_ly_bit import MASK64, rotl, rotr

ROUND_CONSTANTS = (0x3c, 0x2d, 0x1e, 0x0f, 0xf0, 0xe1, 0xd2, 0xc3, 0xb4, 0xa5, 0x96, 0x87, 0x78, 0x69, 0x5a, 0x4b)

def p_c(s, c):
    s[2] ^= c

def p_s(s):
    """p_S dạng bitslice"""
    x0, x1, x2, x3, x4 = s
    x0 ^= x4
    x4 ^= x3
    x2 ^= x1
    t0 = x0 ^ (~x1 & x2)
    t1 = x1 ^ (~x2 & x3)
    t2 = x2 ^ (~x3 & x4)
    t3 = x3 ^ (~x4 & x0)
    t4 = x4 ^ (~x0 & x1)
    t1 ^= t0
    t0 ^= t4
    t3 ^= t2
    t2 = ~t2
    s[:] = [t0 & MASK64, t1 & MASK64, t2 & MASK64, t3 & MASK64, t4 & MASK64]

ASCON_ROTATIONS = ((19, 28), (61, 39), (1, 6), (10, 17), (7, 41))

def p_l_ascon(s):
    for i, (a, b) in enumerate(ASCON_ROTATIONS):
        s[i] ^= rotr(s[i], a) ^ rotr(s[i], b)

def p_l_l_ascon2(s):
    x = s
    # Pha 1: pha gương
    x[4] ^= rotl(x[1], 21)
    x[1] ^= rotl(x[0], 22)
    x[0] ^= rotl(x[2], 15)
    x[2] ^= rotl(x[3], 23)
    x[3] ^= rotl(x[4], 31)
    x[4] ^= rotl(x[1], 45)
    # Pha 2: D — xoay từng hàng
    x[1] = rotl(x[1], 39)
    x[2] = rotl(x[2], 2)
    x[3] = rotl(x[3], 16)
    x[4] = rotl(x[4], 7)
    # Pha 3: Pha trộn
    x[1] ^= rotl(x[4], 45)
    x[4] ^= rotl(x[3], 31)
    x[3] ^= rotl(x[2], 23)
    x[2] ^= rotl(x[0], 15)
    x[0] ^= rotl(x[1], 22)
    x[1] ^= rotl(x[4], 21)

class TangTuyenTinh:
    def __init__(self, key, title, func, xor_count):
        self.key = key
        self.title = title
        self.func = func
        self.xor_count = xor_count

LAYERS = {
    "ascon": TangTuyenTinh(
        "ascon", "Ascon", p_l_ascon, 10),
    "L_Ascon2": TangTuyenTinh(
        "L_Ascon2", "L_Ascon2", p_l_l_ascon2, 12),
}

def lay_tang(layer) -> TangTuyenTinh:
    if isinstance(layer, TangTuyenTinh):
        return layer
    try:
        return LAYERS[layer]
    except KeyError:
        raise ValueError("Tầng tuyến tính không hợp lệ: %r (chỉ có %s)" % (layer, ", ".join(LAYERS)))

def ascon_p(s, rounds, layer="L_Ascon2"):
    assert 1 <= rounds <= 16
    lin = lay_tang(layer)
    for i in range(rounds):
        c = ROUND_CONSTANTS[16 - rounds + i]
        p_c(s, c)
        p_s(s)
        lin.func(s)
    return s
