from dataclasses import dataclass
from .hoan_vi import LAYERS

@dataclass(frozen=True)
class BanGhiMaHoa:
    layer: str
    key: bytes
    nonce: bytes
    ad: bytes
    ct: bytes
    tag: bytes

def _mo_ta_khac_biet(old: bytes, new: bytes) -> str:
    if len(old) != len(new):
        return "độ dài %d byte → %d byte" % (len(old), len(new))
    pos = [i for i in range(len(old)) if old[i] != new[i]]
    bits = sum(bin(old[i] ^ new[i]).count("1") for i in pos)
    shown = ", ".join(str(i) for i in pos[:8]) + (" …" if len(pos) > 8 else "")
    return "%d bit khác ở byte thứ %s" % (bits, shown)

def tim_ly_do_tu_choi(rec, layer, key, nonce, ad, ct, tag):
    if rec is None:
        return []
    reasons = []
    if layer != rec.layer:
        reasons.append("Sai tầng tuyến tính: bản mã được tạo bằng %s nhưng đang giải mã bằng %s" % (LAYERS[rec.layer].title, LAYERS[layer].title))
    if key != rec.key:
        reasons.append("Key sai (khác Key lúc mã hoá: %s)" % _mo_ta_khac_biet(rec.key, key))
    if nonce != rec.nonce:
        reasons.append("Nonce sai (khác Nonce lúc mã hoá: %s)" % _mo_ta_khac_biet(rec.nonce, nonce))
    if ad != rec.ad:
        reasons.append("AD bị sửa (%s)" % _mo_ta_khac_biet(rec.ad, ad))
    if ct != rec.ct:
        reasons.append("CT bị sửa (%s)" % _mo_ta_khac_biet(rec.ct, ct))
    if tag != rec.tag:
        reasons.append("Tag sai (%s)" % _mo_ta_khac_biet(rec.tag, tag))
    return reasons
