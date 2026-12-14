import os
from dataclasses import dataclass

DATA_DIR = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data"))
OFFICIAL_KAT = os.path.join(DATA_DIR, "LWC_AEAD_KAT_128_128.txt")             # bộ test chính thức của Ascon
L_ASCON2_KAT = os.path.join(DATA_DIR, "LWC_AEAD_KAT_128_128_L_Ascon2.txt")    # bộ test L_Ascon2
KAT_FIELDS = ("Count", "Key", "Nonce", "PT", "AD", "CT")

@dataclass
class VectorKat:
    count: int
    key: bytes
    nonce: bytes
    pt: bytes
    ad: bytes
    ct: bytes 

class LoiDinhDangKat(ValueError):
    pass

def doc_tep_kat(path):
    vectors, cur = [], {}
    with open(path, encoding="ascii", errors="strict") as f:
        for lineno, raw in enumerate(f, 1):
            line = raw.strip()
            if not line:
                continue
            if "=" not in line:
                raise LoiDinhDangKat("Dòng %d không đúng dạng 'Tên = giá trị': %r" % (lineno, line))
            name, val = (t.strip() for t in line.split("=", 1))
            if name not in KAT_FIELDS:
                raise LoiDinhDangKat("Dòng %d: trường lạ %r" % (lineno, name))
            if name == "Count":
                if cur:
                    vectors.append(_tao_vector(cur, lineno))
                cur = {"Count": int(val)}
            else:
                try:
                    cur[name] = bytes.fromhex(val)
                except ValueError:
                    raise LoiDinhDangKat("Dòng %d: %s không phải chuỗi hex hợp lệ" % (lineno, name))
    if cur:
        vectors.append(_tao_vector(cur, "cuối tệp"))
    if not vectors:
        raise LoiDinhDangKat("Tệp không có vector nào")
    return vectors

def _tao_vector(d, where):
    missing = [k for k in KAT_FIELDS[1:] if k not in d]
    if missing:
        raise LoiDinhDangKat("Vector Count=%s (trước %s) thiếu trường %s" % (d.get("Count"), where, missing))
    return VectorKat(d["Count"], d["Key"], d["Nonce"], d["PT"], d["AD"], d["CT"])

def doan_tang(path):
    return "L_Ascon2" if "l_ascon2" in os.path.basename(path).lower() else "ascon"
