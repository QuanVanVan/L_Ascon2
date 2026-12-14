import time
from dataclasses import dataclass, field

from .ma_hoa import TAG_BYTES, giai_ma_kat, ma_hoa_kat
from .tep_kat import doc_tep_kat

PASS, FAIL, SKIP = "PASS", "FAIL", "SKIP"

@dataclass
class KetQuaKichBan:
    sid: str
    title: str
    status: str
    details: list = field(default_factory=list)
    seconds: float = 0.0
    note: str = ""       

@dataclass
class KichBan:
    sid: str
    title: str
    expect: str           
    func: object          

def _chay_va_do_gio(sc, call):
    t0 = time.perf_counter()
    try:
        status, details, note = call()
    except Exception as e:  
        status, details = FAIL, ["lỗi khi chạy: %s: %s" % (type(e).__name__, e)]
        note = details[0]
    return KetQuaKichBan(sc.sid, sc.title, status, details, time.perf_counter() - t0, note)

def lat_bit(b: bytes, bit: int) -> bytes:
    out = bytearray(b)
    out[bit // 8] ^= 1 << (bit % 8)
    return bytes(out)

def _noi_so(counts, limit=10):
    return ", ".join(map(str, counts[:limit]))

def _vector_khong_giai_ma_duoc(vectors, layer):
    return [v.count for v in vectors if giai_ma_kat(v.key, v.nonce, v.ad, v.ct, layer) != v.pt]

def _thong_bao_sai_tang(counts, layer):
    return ("vector số %s không giải mã được với tầng %s — tệp này có đúng tầng %s không?" % (_noi_so(counts), layer, layer), "vector số %s không giải mã được với tầng %s (sai tầng?)" % (_noi_so(counts), layer))

def _ma_hoa_ra_dung_ct(vectors, layer):
    bad = [v.count for v in vectors if ma_hoa_kat(v.key, v.nonce, v.ad, v.pt, layer) != v.ct]
    det = ["mã hoá (Key, Nonce, AD, PT) bằng tầng %s ra đúng CT trong tệp: %d/%d vector" % (layer, len(vectors) - len(bad), len(vectors))]
    if bad:
        det.append("vector số %s cho CT khác tệp — tệp này có đúng tầng %s không?" % (_noi_so(bad), layer))
        return FAIL, det, "vector số %s cho CT khác tệp (sai tầng?)" % _noi_so(bad)
    return PASS, det, ""

def _giai_ma_ra_dung_pt(vectors, layer):
    bad = _vector_khong_giai_ma_duoc(vectors, layer)
    det = ["giải mã CT bằng tầng %s: xác thực thành công, ra đúng PT: %d/%d vector" % (layer, len(vectors) - len(bad), len(vectors))]
    if bad:
        line, note = _thong_bao_sai_tang(bad, layer)
        return FAIL, det + [line], note
    return PASS, det, ""

def _moi_ban_sua_bi_tu_choi(what, cac_bien_the, empty_note="", skip_reason=""):
    def chay(vectors, layer):
        bad = _vector_khong_giai_ma_duoc(vectors, layer)
        if bad:
            line, note = _thong_bao_sai_tang(bad, layer)
            return FAIL, [line], note
        det, total, rejected, empty = [], 0, 0, []
        for v in vectors:
            cases = cac_bien_the(v)
            r = sum(giai_ma_kat(k, n, a, c, layer) is None for k, n, a, c in cases)
            total += len(cases)
            rejected += r
            if cases:
                det.append("vector số %d: %d/%d bản sửa bị từ chối" % (v.count, r, len(cases)))
            else:
                empty.append(v.count)
        if total == 0:
            return SKIP, [empty_note], empty_note
        if rejected == total:
            status, note = PASS, "%d bản sửa, đều bị từ chối" % total
        else:
            status, note = FAIL, "%d/%d bản sửa lại được chấp nhận (sai)" % (total - rejected, total)
        if empty:
            which = "vector số " + _noi_so(empty) if len(empty) <= 5 else "%d vector" % len(empty)
            note += "; bỏ qua %s (%s)" % (which, skip_reason)
        return status, ["%s: %d/%d bản sửa bị từ chối" % (what, rejected, total)] + det[:10], note
    return chay

def _do_dai_ban_ma(v):
    return len(v.ct) - TAG_BYTES          

def _lat_tung_bit_ct(v):
    return [(v.key, v.nonce, v.ad, lat_bit(v.ct, i)) for i in range(_do_dai_ban_ma(v) * 8)]

def _lat_tung_bit_tag(v):
    return [(v.key, v.nonce, v.ad, lat_bit(v.ct, i)) for i in range(_do_dai_ban_ma(v) * 8, len(v.ct) * 8)]

def _sua_ad(v):
    a = v.ad
    out = [(v.key, v.nonce, lat_bit(a, i), v.ct) for i in range(len(a) * 8)]
    out.append((v.key, v.nonce, a + bytes(1), v.ct))              # thêm 1 byte 00
    if a:
        out.append((v.key, v.nonce, a[:-1], v.ct))                # bớt 1 byte
    if len(a) > 1:
        out.append((v.key, v.nonce, b"", v.ct))                   # bỏ hẳn AD
    return out

def _lat_tung_bit_key_nonce(v):
    return ([(lat_bit(v.key, i), v.nonce, v.ad, v.ct) for i in range(128)] + [(v.key, lat_bit(v.nonce, i), v.ad, v.ct) for i in range(128)])

SCENARIOS = [
    KichBan("KB01", "Mã hoá ra đúng CT", "mã hoá Key, Nonce, AD, PT ra đúng CT trong tệp", _ma_hoa_ra_dung_ct),
    KichBan("KB02", "Giải mã ra đúng PT", "giải mã CT: xác thực thành công, ra đúng PT", _giai_ma_ra_dung_pt),
    KichBan("KB03", "Sửa CT (lật từng bit)", "mọi CT bị sửa đều bị từ chối", _moi_ban_sua_bi_tu_choi("lật lần lượt từng bit của CT", _lat_tung_bit_ct, empty_note="PT rỗng nên CT rỗng, không có bit để lật", skip_reason="PT rỗng")),
    KichBan("KB04", "Sửa Tag (lật từng bit)", "mọi Tag bị sửa đều bị từ chối", _moi_ban_sua_bi_tu_choi("lật lần lượt từng bit trong 128 bit của Tag", _lat_tung_bit_tag)),
    KichBan("KB05", "Sửa AD", "lật từng bit, thêm / bớt byte AD ⇒ từ chối", _moi_ban_sua_bi_tu_choi("lật từng bit, thêm / bớt byte, bỏ hẳn AD", _sua_ad)),
    KichBan("KB06", "Sai Key hoặc Nonce", "lật từng bit của Key, Nonce ⇒ từ chối", _moi_ban_sua_bi_tu_choi("lật lần lượt từng bit của Key (128) và Nonce (128)", _lat_tung_bit_key_nonce)),
]

def chay_kich_ban(sc: KichBan, vectors, layer) -> KetQuaKichBan:
    return _chay_va_do_gio(sc, lambda: sc.func(vectors, layer))

@dataclass
class BaoCaoKat:
    path: str
    layer: str
    total: int = 0
    enc_ok: int = 0           # mã hoá (Key, Nonce, AD, PT) == CT trong tệp
    dec_ok: int = 0           # giải mã CT == PT
    tamper_rejected: int = 0  # CT có 1 bit lật bị từ chối
    failures: list = field(default_factory=list)   # (Count, lý do)

    @property
    def dat(self):
        return self.total > 0 and self.enc_ok == self.dec_ok == self.tamper_rejected == self.total

def kiem_tra_vector_kat(v, layer):
    enc_ok = ma_hoa_kat(v.key, v.nonce, v.ad, v.pt, layer) == v.ct
    dec_ok = giai_ma_kat(v.key, v.nonce, v.ad, v.ct, layer) == v.pt
    bit = (v.count * 7) % (len(v.ct) * 8)            
    tamper_rejected = giai_ma_kat(v.key, v.nonce, v.ad, lat_bit(v.ct, bit), layer) is None
    return enc_ok, dec_ok, tamper_rejected

def kiem_tra_tep_kat(path, layer, progress=None):
    rep = BaoCaoKat(path, layer)
    vectors = doc_tep_kat(path)
    for i, v in enumerate(vectors):
        e, d, t = kiem_tra_vector_kat(v, layer)
        rep.total += 1
        rep.enc_ok += e
        rep.dec_ok += d
        rep.tamper_rejected += t
        if not (e and d and t):
            why = [text for good, text in ((e, "bản mã/thẻ khác bộ test"), (d, "giải mã không ra bản rõ"), (t, "chấp nhận bản mã bị sửa")) if not good]
            rep.failures.append((v.count, ", ".join(why)))
        if progress and (i % 25 == 0 or i == len(vectors) - 1):
            progress(i + 1, len(vectors))
    return rep
