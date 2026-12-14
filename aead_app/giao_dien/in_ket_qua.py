from ascon.ma_hoa import TAG_BYTES
from ascon.kich_ban import FAIL, PASS, SCENARIOS, SKIP

HEX_PER_LINE = 48                      
STATUS_TEXT = {PASS: "ĐẠT", FAIL: "KHÔNG ĐẠT", SKIP: "BỎ QUA"}
COL_GAP = "  "                          

def _chia_hex(b: bytes, width: int):
    h = b.hex().upper()
    return [h[i:i + width] for i in range(0, len(h), width)]

class BangChu:

    def __init__(self, cols, rows=()):
        self.align = [a for _, a, _ in cols]
        self.width = [max([len(h), w] + [len(str(r[i])) for r in rows]) for i, (h, _, w) in enumerate(cols)]
        self.headers = [h for h, _, _ in cols]

    def dong(self, cells):
        parts = []
        for s, a, w in zip(cells, self.align, self.width):
            s = str(s)
            parts.append(s.ljust(w) if a == "l" else s.rjust(w) if a == "r" else s.center(w))
        return COL_GAP.join(parts).rstrip()

    def in_dau_bang(self, out):
        out.in_dong(self.dong(self.headers), ("table", "thead"))
        out.in_dong("-" * len(self.dong(["x" * w for w in self.width])), ("table", "dim"))

    def in_hang(self, out, cells, tag="data"):
        out.in_dong(self.dong(cells), ("table", tag))

def in_vector_kat(out, v):
    out.in_tieu_de("Vector số %d" % v.count)
    out.in_truong("Count", [(str(v.count), "mono")])
    for name, b in (("Key", v.key), ("Nonce", v.nonce), ("PT", v.pt), ("AD", v.ad), ("CT", v.ct)):
        for i, chunk in enumerate(_chia_hex(b, HEX_PER_LINE) or [""]):
            out.in_truong(name if i == 0 else "", [(chunk, "mono")])
    prefix = "\u2192 CT  = "                              
    split = HEX_PER_LINE - len(prefix)
    for name, b in (("CT ", v.ct[:-TAG_BYTES]), ("Tag", v.ct[-TAG_BYTES:])):
        for i, chunk in enumerate(_chia_hex(b, split) or ["(rỗng)"]):
            out.in_truong("", [("\u2192 %s = " % name if i == 0 else " " * len(prefix), "mono"), (chunk, "mono")])
    out.in_ke_ngang()

def _gon_so(ns):
    """[1, 2, 3, 4] -> '1-4';  [1, 3] -> '1, 3'."""
    if len(ns) > 2 and ns == list(range(ns[0], ns[-1] + 1)):
        return "%d\u2013%d" % (ns[0], ns[-1])
    return ", ".join(map(str, ns))

SCENARIO_TABLE = BangChu((("Mã", "l", 0), ("Kịch bản", "l", 0), ("Kết quả", "c", 9), ("Thời gian", "r", 0), ("Ghi chú", "l", 40)), [(sc.sid, sc.title, "", "", "") for sc in SCENARIOS])
MAX_COUNTS_SHOWN = 8

def in_dau_bang_kich_ban(out, sids, vector_kind, counts):
    out.in_tieu_de("Kịch bản %s" % _gon_so([int(s[2:]) for s in sids]))
    shown = ", ".join(map(str, counts[:MAX_COUNTS_SHOWN]))
    if len(counts) > MAX_COUNTS_SHOWN:
        shown += ", \u2026 (%d vector)" % len(counts)
    out.in_dong("Vector %s số %s" % (vector_kind, shown), "strong")
    out.in_dong("")
    SCENARIO_TABLE.in_dau_bang(out)

def in_dong_kich_ban(out, r):
    SCENARIO_TABLE.in_hang(out, (r.sid, r.title, STATUS_TEXT[r.status], "%.1f s" % r.seconds, r.note), "fail" if r.status == FAIL else "data")

def in_cuoi_bang_kich_ban(out):
    out.in_ke_ngang()
