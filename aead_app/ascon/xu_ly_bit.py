MASK64 = (1 << 64) - 1

def rotr(x: int, n: int) -> int:
    """Xoay phải từ 64 bit x đi n bit."""
    n %= 64
    return ((x >> n) | (x << (64 - n))) & MASK64 if n else x

def rotl(x: int, n: int) -> int:
    """Xoay trái từ 64 bit x đi n bit."""
    return rotr(x, 64 - (n % 64))
