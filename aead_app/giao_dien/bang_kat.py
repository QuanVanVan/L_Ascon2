import os
import tkinter as tk
from tkinter import filedialog, ttk

from ascon.ma_hoa import TAG_BYTES
from ascon.tep_kat import L_ASCON2_KAT, OFFICIAL_KAT, LoiDinhDangKat, doan_tang, doc_tep_kat
from ascon.hoan_vi import LAYERS

from . import in_ket_qua

class BangKat(ttk.LabelFrame):
    COLS = (("count", "STT", 60), ("pt", "PT (byte)", 120), ("ad", "AD (byte)", 120))

    def __init__(self, master, out, crypto_tab, notebook):
        super().__init__(master, text="Bộ test", padding=6)
        self.out, self.crypto_tab, self.notebook = out, crypto_tab, notebook
        self.vectors, self.path = [], None
        self._tao_giao_dien()
        if os.path.exists(OFFICIAL_KAT):             
            self.nap_tep(OFFICIAL_KAT)

    def _tao_giao_dien(self):
        src = ttk.Frame(self)
        src.pack(fill="x")
        ttk.Button(src, text="Bộ test Ascon gốc", command=lambda: self.nap_tep(OFFICIAL_KAT)).pack(side="left")
        ttk.Button(src, text="Bộ test L_Ascon2", command=lambda: self.nap_tep(L_ASCON2_KAT)).pack(side="left", padx=6)
        ttk.Button(src, text="Chọn tệp khác\u2026", command=self.chon_tep).pack(side="left")

        row = ttk.Frame(self)
        row.pack(anchor="w", pady=(10, 6))
        ttk.Label(row, text="Kiểm tra với tầng p_L:").pack(side="left")
        self.layer = tk.StringVar(value="ascon")
        for key in LAYERS:
            ttk.Radiobutton(row, text=LAYERS[key].title, value=key, variable=self.layer).pack(side="left", padx=4)

        act = ttk.Frame(self)
        act.pack(fill="x")
        ttk.Button(act, text="Chọn tất cả", command=self.chon_tat_ca).pack(side="left")
        ttk.Button(act, text="Xem chi tiết vector đã chọn", command=self.xem_chi_tiet).pack(side="left", padx=6)
        ttk.Button(act, text="Nạp vào thẻ Mã hoá", command=self.nap_vao_the_ma_hoa).pack(side="left")

        tf = ttk.Frame(self)
        tf.pack(fill="both", expand=True, pady=(6, 0))
        self.tree = ttk.Treeview(tf, columns=[c[0] for c in self.COLS], show="headings", height=9)
        for cid, title, w in self.COLS:
            self.tree.heading(cid, text=title)
            self.tree.column(cid, width=w, anchor="center")
        ys = ttk.Scrollbar(tf, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=ys.set)
        self.tree.pack(side="left", fill="both", expand=True)
        ys.pack(side="right", fill="y")
        self.tree.bind("<Double-1>", lambda e: self.xem_chi_tiet())

    def chon_tep(self):
        path = filedialog.askopenfilename(title="Chọn tệp bộ test", initialdir=os.path.dirname(OFFICIAL_KAT), filetypes=[("Tệp bộ test", "*.txt"), ("Tất cả", "*.*")])
        if path:
            self.nap_tep(path)

    def nap_tep(self, path):
        try:
            vectors = doc_tep_kat(path)
        except (OSError, LoiDinhDangKat, UnicodeDecodeError) as e:
            self.out.in_dong("Không đọc được tệp bộ test %s: %s" % (path, e), "error")
            return
        self.vectors, self.path = vectors, path
        self.layer.set(doan_tang(path))
        self.tree.delete(*self.tree.get_children())
        for v in vectors:
            self.tree.insert("", "end", iid=str(v.count), values=(v.count, len(v.pt), len(v.ad)))
        if vectors:                                   
            first = str(vectors[0].count)
            self.tree.selection_set(first)
            self.tree.focus(first)
            self.tree.see(first)

    def chon_tat_ca(self):
        self.tree.selection_set(self.tree.get_children())

    def cac_vector_dang_chon(self):
        ids = set(self.tree.selection())
        return [v for v in self.vectors if str(v.count) in ids]

    def _vector_dau_tien_dang_chon(self):
        vectors = self.cac_vector_dang_chon()
        if not vectors:
            self.out.in_dong("Hãy chọn một vector trong bảng trước.", "error")
            return None
        return vectors[0]

    def xem_chi_tiet(self):
        v = self._vector_dau_tien_dang_chon()
        if v is not None:
            in_ket_qua.in_vector_kat(self.out, v)

    def nap_vao_the_ma_hoa(self):
        v = self._vector_dau_tien_dang_chon()
        if v is None:
            return
        self.crypto_tab.nap_du_lieu(v.key, v.nonce, v.ad, v.pt, v.ct[:-TAG_BYTES], v.ct[-TAG_BYTES:], self.layer.get(), "vector số %d của bộ test" % v.count)
        self.notebook.select(self.crypto_tab)
        self.out.in_dong("Đã nạp vector số %d vào thẻ Mã hoá / Giải mã." % v.count, "dim")
