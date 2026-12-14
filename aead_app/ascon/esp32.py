import os
import sys
import threading
import time

_THIRD_PARTY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "third_party")
if os.path.isdir(_THIRD_PARTY) and _THIRD_PARTY not in sys.path:
    sys.path.insert(0, _THIRD_PARTY)          

MAX_MSG = 1024                                 
MAX_AD = 256                                   
BO_QUA_TU_KIEM_TRA = ("KB4",)                  
BAUD = 115200
AEAD_LENGTHS = (16, 64, 256, 1024)

class LoiEsp32(Exception):
    """Lỗi giao tiếp hoặc thiết bị trả lời không như giao thức."""

class DuongTruyenSerial:
    def __init__(self, port, baud=BAUD):
        import serial                      
        self.port = port
        ser = serial.Serial()
        ser.port, ser.baudrate, ser.timeout = port, baud, 0.1
        ser.dtr = False                       
        ser.rts = False
        try:
            ser.open()
        except serial.SerialException as e:
            raise LoiEsp32("không mở được %s: %s" % (port, e))
        self.ser = ser
        self._buf = b""

    def ghi_dong(self, line):
        self.ser.write(line.encode("ascii") + b"\n")
        self.ser.flush()

    def doc_dong(self, timeout):
        end = time.monotonic() + timeout
        while True:
            i = self._buf.find(b"\n")
            if i >= 0:
                line, self._buf = self._buf[:i], self._buf[i + 1:]
                return line.decode("utf-8", "replace").strip("\r")
            if time.monotonic() > end:
                return None
            try:
                chunk = self.ser.read(self.ser.in_waiting or 1)
            except Exception as e:  # noqa: BLE001 — rút cáp giữa chừng
                raise LoiEsp32("mất kết nối %s: %s" % (self.port, e))
            self._buf += chunk

    def xoa_dem(self):
        try:
            self.ser.reset_input_buffer()
        except Exception:  
            pass
        self._buf = b""

    def dong(self):
        try:
            self.ser.close()
        except Exception:  
            pass

def liet_ke_cong():
    from serial.tools import list_ports as lp         
    return [(p.device, p.description or "") for p in sorted(lp.comports(), key=lambda p: p.device)]

def _sang_hex(b):
    return b.hex() if b else "-"

def _tu_hex(s):
    return b"" if s == "-" else bytes.fromhex(s)

def _rut_gon(line, limit=120):

    return line if len(line) <= limit else line[:limit - 3] + "…"

class KetNoiEsp32:

    def __init__(self, transport, khi_co_dong=None):
        self.t = transport
        self.khi_co_dong = khi_co_dong or (lambda direction, text: None)
        self.lock = threading.Lock()
        self.version = None
        self.cpu_mhz = None

    @property
    def port(self):
        return self.t.port

    def dong(self):
        self.t.dong()

    def _gui(self, line):
        self.khi_co_dong(">", _rut_gon(line))
        self.t.ghi_dong(line)

    def _cho_dong(self, accept, timeout, what):
        end = time.monotonic() + timeout
        while True:
            left = end - time.monotonic()
            if left <= 0:
                raise LoiEsp32("thiết bị không trả lời %s sau %.0f s" % (what, timeout))
            line = self.t.doc_dong(left)
            if line is None:
                continue
            self.khi_co_dong("<", _rut_gon(line))
            if line.startswith("Lenh khong ro") or line.startswith("ERR,lenh khong ro"):
                raise LoiEsp32("firmware không hiểu lệnh %s — cần nạp firmware có lệnh của aead_app" % what)
            if accept(line):
                return line

    def gui_lenh(self, line, prefix, timeout=10.0):
        with self.lock:
            self._gui(line)
            return self._cho_dong(lambda s: s.startswith(prefix), timeout, line.split()[0])

    def bat_tay(self, wait=8.0):
        """Gửi /ping tới khi có PONG (board có thể đang khởi động). Trả (phiên bản, cpu_mhz)."""
        end = time.monotonic() + wait
        last = None
        with self.lock:
            self.t.xoa_dem()
            while time.monotonic() < end:
                self._gui("/ping")
                try:
                    line = self._cho_dong(lambda s: s.startswith("PONG,"), min(1.5, max(0.2, end - time.monotonic())), "/ping")
                except LoiEsp32 as e:
                    last = e
                    if "không hiểu" in str(e):
                        raise
                    continue
                parts = line.split(",")
                self.version = int(parts[2])
                self.cpu_mhz = int(parts[3].split("=")[1])
                return self.version, self.cpu_mhz
        raise LoiEsp32("không nhận được phản hồi /ping (%s). Kiểm tra cổng, cáp và firmware." % (last or "hết giờ"))

    def doc_thong_tin(self):
        env = {}
        with self.lock:
            self._gui("/info")
            self._gui("/ping")

            def nhan_dong(s):
                if s.startswith("ENV,"):
                    f = s.split(",")
                    for k in range(1, len(f) - 1, 2):
                        env[f[k]] = f[k + 1]
                return s.startswith("PONG,")
            self._cho_dong(nhan_dong, 5.0, "/info")
        return env

    def doc_bo_nho(self):
        line = self.gui_lenh("/mem", "MEM,", 3.0)
        out = {}
        for kv in line.split(",")[1:]:
            if "=" in kv:
                k, v = kv.split("=", 1)
                out[k] = int(v)
        return out

    def ma_hoa(self, layer, key, nonce, ad, pt):
        self._kiem_tra_do_dai(key, nonce, ad, pt, MAX_MSG)
        line = self.gui_lenh("/enc %s %s %s %s %s" % (layer, key.hex(), nonce.hex(), _sang_hex(ad), _sang_hex(pt)), "ENC,", 10.0)
        f = line.split(",")
        if f[1] != "OK":
            raise LoiEsp32("ESP32 báo lỗi: %s" % ",".join(f[2:]))
        return _tu_hex(f[2]), int(f[3].split("=")[1])

    def giai_ma(self, layer, key, nonce, ad, ct_tag):
        self._kiem_tra_do_dai(key, nonce, ad, ct_tag, MAX_MSG + 16)
        line = self.gui_lenh("/dec %s %s %s %s %s" % (layer, key.hex(), nonce.hex(), _sang_hex(ad), _sang_hex(ct_tag)), "DEC,", 10.0)
        f = line.split(",")
        if f[1] == "OK":
            return _tu_hex(f[2]), int(f[3].split("=")[1])
        if f[1] == "FAIL":
            return None, int(f[2].split("=")[1])
        raise LoiEsp32("ESP32 báo lỗi: %s" % ",".join(f[2:]))

    def do_hieu_nang(self):
        table = {}
        with self.lock:
            self._gui("/bench")

            def nhan_dong(s):
                f = s.split(",")
                if f[0] == "BENCH" and f[1] != "END" and len(f) == 4:
                    table[(f[1], f[2])] = int(f[3])
                return s.startswith("BENCH,END")
            end = self._cho_dong(nhan_dong, 120.0, "/bench")
        kv = dict(x.split("=") for x in end.split(",")[2:])
        return table, int(kv["runs"]), int(kv["cpu_mhz"])

    def tu_kiem_tra(self):
        results = []
        with self.lock:
            self._gui("/selftest")

            def nhan_dong(s):
                if s.startswith("RESULT,"):
                    f = s.split(",")
                    if not f[1].startswith(BO_QUA_TU_KIEM_TRA):
                        results.append(f)
                return s.startswith("SELFTEST:")
            self._cho_dong(nhan_dong, 120.0, "/selftest")
        return results, bool(results) and all(f[3] == "PASS" for f in results)

    @staticmethod
    def _kiem_tra_do_dai(key, nonce, ad, data, max_data):
        if len(key) != 16 or len(nonce) != 16:
            raise LoiEsp32("Key và Nonce phải dài 16 byte")
        if len(ad) > MAX_AD:
            raise LoiEsp32("ESP32 chỉ nhận AD ≤ %d byte (đang %d byte)" % (MAX_AD, len(ad)))
        if len(data) > max_data:
            raise LoiEsp32("ESP32 chỉ nhận ≤ %d byte (đang %d byte)" % (max_data, len(data)))

def ket_noi_esp32(port, khi_co_dong=None):
    link = KetNoiEsp32(DuongTruyenSerial(port), khi_co_dong)
    try:
        link.bat_tay()
    except Exception:
        link.dong()
        raise
    return link
