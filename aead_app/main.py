import argparse
import os
import sys

from ascon.tep_kat import L_ASCON2_KAT, OFFICIAL_KAT, doan_tang, doc_tep_kat
from ascon.hoan_vi import LAYERS
from ascon.kich_ban import FAIL, SCENARIOS, kiem_tra_tep_kat, chay_kich_ban

def chay_kiem_tra_kat(a):
    layer = a.layer or doan_tang(a.kat)
    rep = kiem_tra_tep_kat(a.kat, layer)
    print("Tệp %s, tầng %s: %d vector; mã hoá khớp %d, giải mã đúng %d, bản sửa bị từ chối %d → %s" % (a.kat, layer, rep.total, rep.enc_ok, rep.dec_ok, rep.tamper_rejected, "PASS" if rep.dat else "FAIL"))
    for f in rep.failures[:20]:
        print("  Count=%d: %s" % f)
    return 0 if rep.dat else 1

SCENARIO_VECTORS = (11, 545, 1089)        # PT rỗng / 16 byte / 32 byte (AD 10 / 16 / 32 byte)

def chay_kiem_tra_kich_ban():
    """Chạy KB01..KB06 trên vector số 11, 545, 1089 của hai tệp KAT (mỗi tệp với tầng của nó)."""
    n_fail = 0
    counts = {}
    for path, layer in ((OFFICIAL_KAT, "ascon"), (L_ASCON2_KAT, "L_Ascon2")):
        for v in (v for v in doc_tep_kat(path) if v.count in SCENARIO_VECTORS):
            print("== %s, vector số %d, tầng %s" % (os.path.basename(path), v.count, layer))
            for sc in SCENARIOS:
                r = chay_kich_ban(sc, [v], layer)
                counts[r.status] = counts.get(r.status, 0) + 1
                n_fail += r.status == FAIL
                print("[%s] %-28s %s  (%.1f s)" % (r.sid, r.title, r.status, r.seconds))
                for d in r.details:
                    print("        " + d)
    print("TỔNG KẾT: %s" % ", ".join("%d %s" % (v, k) for k, v in sorted(counts.items())))
    return 1 if n_fail else 0

def main():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description="Minh hoạ Ascon-AEAD128: Ascon và L_Ascon2")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--kat", metavar="TỆP", help="kiểm tra một tệp bộ test")
    g.add_argument("--scenarios", action="store_true", help="chạy các kịch bản kiểm thử")
    ap.add_argument("--layer", choices=list(LAYERS), help="tầng tuyến tính cho --kat (mặc định: đoán theo tên tệp)")
    a = ap.parse_args()
    if a.kat:
        return chay_kiem_tra_kat(a)
    if a.scenarios:
        return chay_kiem_tra_kich_ban()
    from giao_dien.cua_so_chinh import chay_ung_dung
    chay_ung_dung()
    return 0

if __name__ == "__main__":
    sys.exit(main())
