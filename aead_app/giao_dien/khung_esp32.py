import tkinter as tk
from tkinter import ttk

from ascon.esp32 import AEAD_LENGTHS, ket_noi_esp32, liet_ke_cong
from ascon.hoan_vi import LAYERS

from .thanh_phan import GREEN, RED, UI_BOLD, ViecNen, dinh_dang_so

MUTED, INK = "#6b7280", "#1f2937"
SELFTEST_NAMES = {"KB1": "Bộ test Ascon gốc (1089 vector)", "KB2": "Bộ test L_Ascon2 (1089 vector)", "KB3": "Khứ hồi mã hoá \u2192 giải mã, nhiều độ dài"}

def _dau_phay(s):
    return s.replace(".", ",")

def _phan_tram_tang(a, b):
    if not a:
        return "\u2014"
    p = (b / a - 1) * 100
    if round(p, 2) == 0:
        return "0,00 %"
    return _dau_phay("%s%.2f %%" % ("+" if p > 0 else "\u2212", abs(p)))

class KhungEsp32(ttk.Frame):
    def __init__(self, master):
        super().__init__(master)
        self.link = None
        self.job = None
        self._listeners = []
        self._tao_giao_dien()
        self.lam_moi_cong()

    def _tao_giao_dien(self):
        bar = ttk.Frame(self)
        bar.pack(fill="x")
        ttk.Label(bar, text="Thiết bị ESP32 (USB Serial)", font=UI_BOLD).pack(side="left", padx=4)

        con = ttk.LabelFrame(self, text="Kết nối", padding=8)
        con.pack(fill="x", pady=(4, 6))
        row = ttk.Frame(con)
        row.pack(fill="x")
        ttk.Label(row, text="Cổng").pack(side="left")
        self.port = ttk.Combobox(row, width=40, state="readonly")
        self.port.pack(side="left", padx=6)
        ttk.Button(row, text="Làm mới", command=self.lam_moi_cong).pack(side="left")
        self.con_btn = ttk.Button(row, text="Kết nối", command=self.bat_tat_ket_noi)
        self.con_btn.pack(side="left", padx=6)
        st = ttk.Frame(con)
        st.pack(fill="x", pady=(8, 0))
        self.dot = tk.Label(st, text="\u25cf", fg=MUTED, font=("Segoe UI", 12))
        self.dot.pack(side="left")
        self.state_label = ttk.Label(st, text="Chưa kết nối \u2014 mã hoá / giải mã đang chạy trên máy tính.")
        self.state_label.pack(side="left", padx=4)

        perf = ttk.LabelFrame(self, text="Đo hiệu năng trên thiết bị", padding=8)
        perf.pack(fill="x", pady=(0, 6))
        prow = ttk.Frame(perf)
        prow.pack(fill="x")
        self.bench_btn = ttk.Button(prow, text="\u25b6  Đo", command=self.chay_do_hieu_nang, state="disabled")
        self.bench_btn.pack(side="left")
        self.bench_note = ttk.Label(prow, text="Trung vị 1000 lần đo; đơn vị: chu kỳ CPU.", foreground=MUTED)
        self.bench_note.pack(side="left", padx=8)
        cols = (("op", "Phép", 230, "w"), ("a", "Ascon", 120, "e"), ("l", "L_Ascon2", 120, "e"), ("r", "L_Ascon2 so với Ascon", 150, "e"))
        self.bench_tree = self._tao_bang(perf, cols, 8)

        self_f = ttk.LabelFrame(self, text="Tự kiểm tra trên thiết bị", padding=8)
        self_f.pack(fill="x", pady=(0, 6))
        srow = ttk.Frame(self_f)
        srow.pack(fill="x")
        self.self_btn = ttk.Button(srow, text="\u25b6  Chạy", command=self.chay_tu_kiem_tra, state="disabled")
        self.self_btn.pack(side="left")
        self.self_sum = ttk.Label(srow, text="Chạy bộ test ngay trên board, cùng mã lõi C với máy tính.", foreground=MUTED)
        self.self_sum.pack(side="left", padx=8)
        cols = (("kb", "Mã", 60, "w"), ("name", "Kiểm tra", 290, "w"), ("layer", "Tầng", 90, "w"), ("n", "Số đạt", 100, "e"), ("st", "Kết quả", 90, "center"))
        self.self_tree = self._tao_bang(self_f, cols, 6)

    def _tao_bang(self, parent, cols, height):
        t = ttk.Treeview(parent, columns=[c[0] for c in cols], show="headings", height=height)
        for cid, title, w, anchor in cols:
            t.heading(cid, text=title, anchor=anchor)
            t.column(cid, width=w, anchor=anchor, stretch=cid in ("op", "name"))
        t.tag_configure("ok", foreground=GREEN)
        t.tag_configure("fail", foreground=RED)
        t.tag_configure("sub", foreground=MUTED)
        t.pack(fill="x", pady=(6, 0))
        return t

    @property
    def da_ket_noi(self):
        return self.link is not None

    def dang_ky_theo_doi(self, fn):
        self._listeners.append(fn)

    def _bao_doi_ket_noi(self):
        for fn in self._listeners:
            fn(self.da_ket_noi)

    def lam_moi_cong(self):
        try:
            ports = liet_ke_cong()
        except Exception as e:  # noqa: BLE001
            ports = []
            self._dat_trang_thai_ket_noi("Không liệt kê được cổng Serial: %s" % e, RED)
        self._ports = [p for p, _ in ports]
        self.port.configure(values=["%s \u2014 %s" % (p, d) if d else p for p, d in ports])
        if ports:
            self.port.current(0)
        else:
            self.port.set("Không thấy cổng Serial nào")

    def bat_tat_ket_noi(self):
        if self.da_ket_noi:
            self.ngat_ket_noi()
            return
        i = self.port.current()
        if i < 0 or i >= len(self._ports):
            self._dat_trang_thai_ket_noi("Chưa chọn cổng Serial.", RED)
            return
        port = self._ports[i]
        self.con_btn.configure(state="disabled")
        self._dat_trang_thai_ket_noi("Đang kết nối %s\u2026" % port, MUTED)
        result = {}

        def viec(gui_tin):
            result["link"] = ket_noi_esp32(port)

        def khi_co_tin(msg):
            if msg[0] == "error":
                self._dat_trang_thai_ket_noi("Không kết nối được: %s" % msg[1].split(": ", 1)[-1], RED)

        def xong():
            self.con_btn.configure(state="normal")
            if "link" in result:
                self.gan_ket_noi(result["link"])

        self.job = ViecNen(self, viec, khi_co_tin, xong)

    def gan_ket_noi(self, link):
        self.link = link
        self.con_btn.configure(text="Ngắt kết nối")
        self.bench_btn.configure(state="normal")
        self.self_btn.configure(state="normal")
        self._dat_trang_thai_ket_noi("Đã kết nối %s \u2014 có thể chọn \"ESP32\" ở thẻ bên trái." % link.port, GREEN)
        self._bao_doi_ket_noi()

    def ngat_ket_noi(self, reason=None):
        if self.link is not None:
            self.link.dong()
        self.link = None
        self.con_btn.configure(text="Kết nối", state="normal")
        self.bench_btn.configure(state="disabled")
        self.self_btn.configure(state="disabled")
        self._dat_trang_thai_ket_noi((reason + " \u2014 " if reason else "Đã ngắt kết nối \u2014 ") + "mã hoá / giải mã chạy trên máy tính.", RED if reason else MUTED)
        self._bao_doi_ket_noi()

    def _dat_trang_thai_ket_noi(self, text, color):
        self.state_label.configure(text=text, foreground=color if color != MUTED else INK)
        self.dot.configure(fg=color)

    def chay_tren_thiet_bi(self, fn, xong):
        if not self.da_ket_noi:
            xong(None, "chưa kết nối ESP32")
            return
        if self.job and not self.job.xong:
            xong(None, "thiết bị đang bận với lệnh trước")
            return
        link, box = self.link, {}

        def viec(gui_tin):
            box["r"] = fn(link)

        def khi_co_tin(msg):
            if msg[0] == "error":
                box["e"] = msg[1].split(": ", 1)[-1] if msg[1].startswith("LoiEsp32") else msg[1]

        def xu_ly_ket_qua():
            err = box.get("e")
            if err and ("mất kết nối" in err or "không trả lời" in err):
                self.ngat_ket_noi("Mất kết nối ESP32 (%s)" % err)
            xong(box.get("r"), err)

        self.job = ViecNen(self, viec, khi_co_tin, xu_ly_ket_qua)

    # đo hiệu năng
    def chay_do_hieu_nang(self):
        self.bench_btn.configure(state="disabled")
        self.bench_note.configure(text="Đang đo trên thiết bị\u2026", foreground=MUTED)
        self.chay_tren_thiet_bi(lambda link: link.do_hieu_nang(), self._xong_do_hieu_nang)

    def _xong_do_hieu_nang(self, result, err):
        self.bench_btn.configure(state="normal" if self.da_ket_noi else "disabled")
        if err:
            self.bench_note.configure(text="Lỗi: %s" % err, foreground=RED)
            return
        table, runs, mhz = result
        self.hien_hieu_nang(table, runs, mhz)

    def hien_hieu_nang(self, table, runs, mhz):
        t = self.bench_tree
        t.delete(*t.get_children())

        def so(v, per):
            return dinh_dang_so(round(v)) if per == 1 else _dau_phay("%.2f" % v)

        def them_hang(name, op, unit, per=1):
            va, vb = table[("ascon", op)] / per, table[("L_Ascon2", op)] / per
            t.insert("", "end", values=(name, "%s %s" % (so(va, per), unit), "%s %s" % (so(vb, per), unit), _phan_tram_tang(va, vb)))

        for r in (12, 8):
            them_hang("Ascon-p[%d] (một lần gọi)" % r, "p%d" % r, "chu kỳ")
        for n in AEAD_LENGTHS:
            them_hang("Mã hoá %d byte (chu kỳ / byte)" % n, "aead%d" % n, "c/B", per=n)
        a, b = table[("ascon", "aead1024")], table[("L_Ascon2", "aead1024")]
        t.insert("", "end", values=("Thời gian mã hoá 1 KiB", _dau_phay("%.2f µs" % (a / mhz)), _dau_phay("%.2f µs" % (b / mhz)), ""), tags=("sub",))
        self.bench_note.configure(text="Trung vị %s lần đo, CPU %d MHz; đơn vị: chu kỳ CPU." % (dinh_dang_so(runs), mhz), foreground=MUTED)

    def chay_tu_kiem_tra(self):
        self.self_btn.configure(state="disabled")
        self.self_sum.configure(text="Đang chạy trên thiết bị\u2026", foreground=MUTED)
        self.chay_tren_thiet_bi(lambda link: link.tu_kiem_tra(), self._xong_tu_kiem_tra)

    def _xong_tu_kiem_tra(self, result, err):
        self.self_btn.configure(state="normal" if self.da_ket_noi else "disabled")
        if err:
            self.self_sum.configure(text="Lỗi: %s" % err, foreground=RED)
            return
        results, ok = result
        t = self.self_tree
        t.delete(*t.get_children())
        for f in results:                       # RESULT,KB1,ascon,PASS,1089/1089,...
            kb, layer, st, n = f[1], f[2], f[3], f[4]
            t.insert("", "end", values=(kb, SELFTEST_NAMES.get(kb, kb), LAYERS[layer].title if layer in LAYERS else layer, n, "ĐẠT" if st == "PASS" else "KHÔNG ĐẠT"), tags=("ok" if st == "PASS" else "fail",))
        self.self_sum.configure(text=("TẤT CẢ ĐẠT" if ok else "CÓ KIỂM TRA KHÔNG ĐẠT") + " (%d kiểm tra)" % len(results), foreground=GREEN if ok else RED)
