import tkinter as tk
from tkinter import ttk

from ascon.tep_kat import doan_tang
from ascon.kich_ban import SCENARIOS, chay_kich_ban

from . import in_ket_qua
from .thanh_phan import ViecNen

class BangKichBan(ttk.LabelFrame):
    def __init__(self, master, out, kat):
        super().__init__(master, text="Kịch bản kiểm thử (%s\u2013%s)" % (SCENARIOS[0].sid, SCENARIOS[-1].sid), padding=6)
        self.out, self.kat, self.job = out, kat, None
        self._tao_giao_dien()

    def _du_lieu_dang_chon(self):
        return self.kat.cac_vector_dang_chon(), self.kat.path, self.kat.layer.get()

    def _tao_giao_dien(self):
        top = ttk.Frame(self)
        top.pack(fill="x")
        self.run_btn = ttk.Button(top, text="\u25b6  Chạy tất cả kịch bản", command=lambda: self.chay_cac_kich_ban(SCENARIOS))
        self.run_btn.pack(side="left")
        ttk.Button(top, text="Chạy mục đã chọn", command=self.chay_muc_da_chon).pack(side="left", padx=6)
        cols = (("sid", "Mã", 45, False), ("title", "Kịch bản", 190, False), ("expect", "Kết quả mong đợi", 180, True), ("status", "Kết quả", 75, False), ("time", "Thời gian", 65, False))
        tf = ttk.Frame(self)
        tf.pack(fill="both", expand=True, pady=(6, 0))
        self.tree = ttk.Treeview(tf, columns=[c[0] for c in cols], show="headings", height=len(SCENARIOS))
        for cid, title, w, stretch in cols:
            self.tree.heading(cid, text=title)
            self.tree.column(cid, width=w, minwidth=40, stretch=stretch, anchor="w" if cid in ("title", "expect") else "center")
        self._tip = None
        self.tree.bind("<Motion>", self._hien_chu_thich)
        self.tree.bind("<Leave>", lambda e: self._an_chu_thich())
        ys = ttk.Scrollbar(tf, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=ys.set)
        self.tree.pack(side="left", fill="both", expand=True)
        ys.pack(side="right", fill="y")
        for sc in SCENARIOS:                                    

            self.tree.insert("", "end", iid=sc.sid, values=(sc.sid, sc.title, sc.expect, "", ""))

    def _hien_chu_thich(self, event):
        sid = self.tree.identify_row(event.y)
        if not sid:
            self._an_chu_thich()
            return
        if self._tip is not None and self._tip.sid == sid:
            self._tip.geometry("+%d+%d" % (event.x_root + 16, event.y_root + 18))
            return
        self._an_chu_thich()
        sc = next(s for s in SCENARIOS if s.sid == sid)
        tip = tk.Toplevel(self)
        tip.wm_overrideredirect(True)
        tip.sid = sid
        tk.Label(tip, text="%s  %s\nMong đợi: %s" % (sc.sid, sc.title, sc.expect), justify="left", bg="#ffffff", fg="#1f2937", relief="solid", borderwidth=1, padx=8, pady=5, wraplength=520, font=("Segoe UI", 9)).pack()
        tip.geometry("+%d+%d" % (event.x_root + 16, event.y_root + 18))
        self._tip = tip

    def _an_chu_thich(self):
        if self._tip is not None:
            self._tip.destroy()
            self._tip = None

    def chay_muc_da_chon(self):
        ids = set(self.tree.selection())
        self.chay_cac_kich_ban([sc for sc in SCENARIOS if sc.sid in ids])

    def chay_cac_kich_ban(self, scenarios):
        if not scenarios:
            self.out.in_dong("Chưa chọn kịch bản nào.", "error")
            return
        if self.job and not self.job.xong:
            return
        vectors, path, layer = self._du_lieu_dang_chon()
        if not vectors:
            self.out.in_dong("Hãy chọn ít nhất một vector ở bảng bộ test phía trên.", "error")
            return
        self.run_btn.configure(state="disabled")
        for sc in scenarios:
            self.tree.set(sc.sid, "status", "\u2026")
            self.tree.set(sc.sid, "time", "")
        kind = "L_Ascon2" if doan_tang(path or "") == "L_Ascon2" else "Ascon gốc"
        in_ket_qua.in_dau_bang_kich_ban(self.out, [sc.sid for sc in scenarios], kind, [v.count for v in vectors])

        def viec(gui_tin):
            for sc in scenarios:
                gui_tin(("start", sc.sid))
                gui_tin(("result", chay_kich_ban(sc, vectors, layer)))

        def khi_co_tin(msg):
            if msg[0] == "start":
                self.tree.set(msg[1], "status", "đang chạy")
                self.tree.see(msg[1])
                return
            if msg[0] == "error":
                self.out.in_dong("Lỗi: %s" % msg[1], "error")
                return
            r = msg[1]
            self.tree.set(r.sid, "time", "%.1f s" % r.seconds)
            self.tree.set(r.sid, "status", in_ket_qua.STATUS_TEXT[r.status])
            in_ket_qua.in_dong_kich_ban(self.out, r)

        def khi_xong():
            self.run_btn.configure(state="normal")
            in_ket_qua.in_cuoi_bang_kich_ban(self.out)

        self.job = ViecNen(self, viec, khi_co_tin, khi_xong)
