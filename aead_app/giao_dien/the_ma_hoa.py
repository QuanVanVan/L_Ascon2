import os
import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

from ascon.ma_hoa import KEY_BYTES, NONCE_BYTES, TAG_BYTES, giai_ma, ma_hoa, tinh_lai_tag
from ascon.ly_do_tu_choi import BanGhiMaHoa, tim_ly_do_tu_choi
from ascon.esp32 import MAX_AD, MAX_MSG
from ascon.hoan_vi import LAYERS

from .thanh_phan import (GREEN, LAYER_CHOICES, MONO, RED, UI, UI_BOLD, OHex, LoiNhapLieu, OVanBanByte, dinh_dang_so, doc_hex)

DEFAULT_KEY = "000102030405060708090A0B0C0D0E0F"     
EXAMPLE_AD = "DATN | ASCON"
EXAMPLE_PT = "Xin chào! Đây là bản rõ thử nghiệm cho Ascon-AEAD128."

LABELS = ("Key", "Nonce", "AD", "PT", "CT", "Tag")
STEP_LABELS = ("1.  Tính lại Tag từ Key, Nonce, AD, CT", "2.  So với Tag nhận được")

def _nhom_hex(h):
    return " ".join(h[i:i + 8] for i in range(0, len(h), 8))

def _sang_hex(b):
    return b.hex().upper()

def dinh_dang_chu_ky(cycles, mhz, nbytes):
    s = "%s chu kỳ" % dinh_dang_so(cycles)
    if mhz:
        s += (" = %.1f µs" % (cycles / mhz)).replace(".", ",")
    if nbytes:
        s += (" (%.1f c/B)" % (cycles / nbytes)).replace(".", ",")
    return s

class TheMaHoa(ttk.Frame):
    def __init__(self, master, device=None):
        super().__init__(master, padding=8)
        self.device = device        
        self.flip_counter = 0
        self.record = None          
        self.used_nonces = {}       
        self._tao_giao_dien()
        if device is not None:
            device.dang_ky_theo_doi(self._khi_doi_ket_noi)

    def _tao_giao_dien(self):
        cfg = ttk.LabelFrame(self, text="Cấu hình", padding=6)
        cfg.grid(row=0, column=0, sticky="ew")
        ttk.Label(cfg, text="Tầng tuyến tính p_L:").grid(row=0, column=0, sticky="w")
        self.layer = tk.StringVar(value="ascon")
        for i, (label, key) in enumerate(LAYER_CHOICES):
            ttk.Radiobutton(cfg, text=label, value=key, variable=self.layer).grid(row=0, column=1 + i, sticky="w", padx=6)
        ttk.Label(cfg, text="Thực hiện trên:").grid(row=1, column=0, sticky="w", pady=(4, 0))
        self.target = tk.StringVar(value="pc")
        ttk.Radiobutton(cfg, text="Máy tính", value="pc", variable=self.target).grid(row=1, column=1, sticky="w", padx=6, pady=(4, 0))
        self.esp_radio = ttk.Radiobutton(cfg, text="ESP32", value="esp32", variable=self.target, state="disabled")
        self.esp_radio.grid(row=1, column=2, sticky="w", padx=6, pady=(4, 0))

        inp = ttk.LabelFrame(self, text="Key, Nonce, AD, PT", padding=6)
        inp.grid(row=1, column=0, sticky="nsew", pady=6)
        inp.columnconfigure(1, weight=1)
        label_w = max(tkfont.Font(font=UI).measure(t) for t in LABELS) + 12
        inp.columnconfigure(0, minsize=label_w)
        self.key = self._them_dong_hex(inp, 0, "Key", KEY_BYTES, DEFAULT_KEY)
        self.nonce = self._them_dong_hex(inp, 1, "Nonce", NONCE_BYTES, None)

        ttk.Label(inp, text="AD").grid(row=2, column=0, sticky="w", pady=2)
        self.ad_entry = ttk.Entry(inp, font=MONO)
        self.ad_entry.grid(row=2, column=1, columnspan=2, sticky="ew")
        self.ad = OVanBanByte(self.ad_entry.get, lambda s: self._dat_o(self.ad_entry, s))

        ttk.Label(inp, text="PT").grid(row=3, column=0, sticky="nw", pady=2)
        self.pt_text = tk.Text(inp, height=4, width=40, font=MONO, wrap="char", relief="flat", borderwidth=0, highlightthickness=1, highlightbackground="#a0a0a0", highlightcolor="#0078d7")
        self.pt_text.grid(row=3, column=1, columnspan=2, sticky="ew")
        self.pt = OVanBanByte(lambda: self.pt_text.get("1.0", "end-1c"), self._dat_pt)

        b1 = ttk.Frame(inp)
        b1.grid(row=4, column=0, columnspan=3, sticky="w", pady=(6, 0))
        self.enc_btn = ttk.Button(b1, text="\u25b6  MÃ HOÁ", command=self.bam_ma_hoa)
        self.enc_btn.pack(side="left")
        ttk.Button(b1, text="Đặt lại ví dụ", command=self.dat_lai_vi_du).pack(side="left", padx=6)

        dec = ttk.LabelFrame(self, text="CT, Tag", padding=6)
        dec.grid(row=2, column=0, sticky="ew")
        dec.columnconfigure(1, weight=1)
        dec.columnconfigure(0, minsize=label_w)
        ttk.Label(dec, text="CT").grid(row=0, column=0, sticky="nw", pady=2)
        self.ct = OHex(dec, height=3)           # bản mã dài: hiện đủ, tự xuống dòng
        self.ct.grid(row=0, column=1, sticky="ew", pady=2)
        ttk.Label(dec, text="Tag").grid(row=1, column=0, sticky="w")
        self.tag = ttk.Entry(dec, font=MONO)
        self.tag.grid(row=1, column=1, sticky="ew", pady=2)
        b2 = ttk.Frame(dec)
        b2.grid(row=2, column=0, columnspan=2, sticky="w", pady=(6, 0))
        self.dec_btn = ttk.Button(b2, text="\u25b6  GIẢI MÃ & XÁC THỰC", command=self.bam_giai_ma)
        self.dec_btn.pack(side="left")
        ttk.Button(b2, text="Lật 1 bit CT", command=lambda: self.lat_mot_bit("ct")).pack(side="left", padx=6)
        ttk.Button(b2, text="Lật 1 bit Tag", command=lambda: self.lat_mot_bit("tag")).pack(side="left")
        self.status = ttk.Label(self, text="", font=UI_BOLD, wraplength=600)
        self.status.grid(row=3, column=0, sticky="w", pady=(10, 2))
        self._tao_khung_cac_buoc()
        self.columnconfigure(0, weight=1)
        self.dat_lai_vi_du()

    def _tao_khung_cac_buoc(self):
        self.steps_box = ttk.LabelFrame(self, text="Các bước xác thực", padding=(8, 4))
        bg = ttk.Style().lookup("TLabelframe", "background") or self.winfo_toplevel().cget("background")
        ui = tkfont.Font(font=UI)
        tab = max(ui.measure(t) for t in STEP_LABELS) + 24
        self.steps = tk.Text(self.steps_box, height=3, font=UI, wrap="word", relief="flat", borderwidth=0, highlightthickness=0, background=bg, cursor="arrow", tabs=(tab,), takefocus=0)
        self.steps.pack(fill="x")
        self.steps.tag_configure("hex", font=MONO)
        self.steps.tag_configure("diff", font=MONO + ("bold",))    # chữ số khác Tag': chỉ in đậm, không tô màu
        self.steps.tag_configure("strong", font=UI_BOLD)
        self.steps.configure(state="disabled")

    def _hien_cac_buoc(self, expected, tag, pt, device_note=None, device_ok=True):
        t = self.steps
        t.configure(state="normal")
        t.delete("1.0", "end")
        exp, got = _nhom_hex(_sang_hex(expected)), _nhom_hex(_sang_hex(tag))
        t.insert("end", STEP_LABELS[0] + "\t", (), "Tag\u2032 = " + exp, "hex")
        t.insert("end", "\n" + STEP_LABELS[1] + "\t", (), "Tag  = ", "hex")
        for a, b in zip(exp, got):
            t.insert("end", b, "hex" if a == b else "diff")
        if pt is not None:
            t.insert("end", "\n3.  Tag\u2032 = Tag  \u2192  chấp nhận, trả PT (%d byte)" % len(pt))
        else:
            t.insert("end", "\n3.  Tag\u2032 \u2260 Tag  \u2192  từ chối, không trả PT")
        if device_note:
            t.insert("end", "\n" + device_note, () if device_ok else "strong")
        t.configure(height=4 if device_note else 3, state="disabled")
        self.steps_box.grid(row=4, column=0, sticky="ew", pady=(2, 0))

    def _them_dong_hex(self, parent, row, label, nbytes, default):
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", pady=2)
        e = ttk.Entry(parent, font=MONO)
        e.grid(row=row, column=1, sticky="ew")
        f = ttk.Frame(parent)
        f.grid(row=row, column=2, sticky="w", padx=4)
        ttk.Button(f, text="Ngẫu nhiên", width=10, command=lambda: self._dat_o(e, _sang_hex(os.urandom(nbytes)))).pack(side="left")
        if default is not None:
            ttk.Button(f, text="Mặc định", width=8, command=lambda: self._dat_o(e, default)).pack(side="left", padx=2)
        return e

    def _dat_o(self, e, value):
        e.delete(0, "end")
        e.insert(0, value)

    def _dat_pt(self, s):
        self.pt_text.delete("1.0", "end")
        self.pt_text.insert("1.0", s)

    def _dat_trang_thai(self, text, ok):
        self.status.configure(text=text, foreground="" if ok is None else GREEN if ok else RED)
        self.steps_box.grid_remove()                 

    def _bao_loi_nhap(self, e):
        self._dat_trang_thai("Lỗi nhập liệu: %s" % e, False)

    def _khi_doi_ket_noi(self, da_ket_noi):
        self.esp_radio.configure(state="normal" if da_ket_noi else "disabled")
        if not da_ket_noi:
            self.target.set("pc")                       

    def _chay_tren_esp32(self):
        return self.target.get() == "esp32" and self.device is not None and self.device.da_ket_noi

    def _dat_ban(self, on):
        for b in (self.enc_btn, self.dec_btn):
            b.configure(state="disabled" if on else "normal")

    def _tan_so_cpu(self):
        link = self.device.link if self.device is not None else None
        return getattr(link, "cpu_mhz", None)

    def dat_lai_vi_du(self):
        self._dat_o(self.key, DEFAULT_KEY)
        self._dat_o(self.nonce, _sang_hex(os.urandom(NONCE_BYTES)))
        self._dat_o(self.ad_entry, EXAMPLE_AD)
        self._dat_pt(EXAMPLE_PT)
        for e in (self.ct, self.tag):
            self._dat_o(e, "")
        self.record = None

    def nap_du_lieu(self, key, nonce, ad, pt, ct, tag, layer, source):
        self._dat_o(self.key, _sang_hex(key))
        self._dat_o(self.nonce, _sang_hex(nonce))
        self.ad.dat_byte(ad)
        self.pt.dat_byte(pt)
        self._dat_o(self.ct, _sang_hex(ct))
        self._dat_o(self.tag, _sang_hex(tag))
        self.layer.set(layer)
        self.record = BanGhiMaHoa(layer, key, nonce, ad, ct, tag)
        self.used_nonces[(layer, key, nonce)] = (ad, pt)
        self._dat_trang_thai("Đã nạp %s." % source, True)

    def _doc_key_nonce(self):
        key = doc_hex(self.key.get(), "Key", KEY_BYTES)
        if not "".join(self.nonce.get().split()):
            raise LoiNhapLieu("Thiếu Nonce \u2014 bấm 'Ngẫu nhiên' để tạo Nonce mới (Nonce chỉ dùng một lần)")
        nonce = doc_hex(self.nonce.get(), "Nonce", NONCE_BYTES)
        return key, nonce

    def bam_ma_hoa(self):
        layer = self.layer.get()
        try:
            key, nonce = self._doc_key_nonce()
        except LoiNhapLieu as e:
            self._bao_loi_nhap(e)
            return
        ad, pt = self.ad.lay_byte(), self.pt.lay_byte()
        prev = self.used_nonces.get((layer, key, nonce))
        if prev is not None and prev != (ad, pt):
            self._dat_trang_thai("Từ chối mã hoá: Nonce này đã dùng với Key này cho một thông điệp khác \u2014 bấm 'Ngẫu nhiên' để tạo Nonce mới.", False)
            return
        title = LAYERS[layer].title
        if not self._chay_tren_esp32():
            c, t = ma_hoa(key, nonce, ad, pt, layer)
            self._sau_ma_hoa(layer, key, nonce, ad, pt, c, t)
            self._dat_trang_thai("Đã mã hoá trên máy tính (%s): |CT| = %d byte, |Tag| = %d byte." % (title, len(c), TAG_BYTES), True)
            return
        if len(pt) > MAX_MSG or len(ad) > MAX_AD:
            self._dat_trang_thai("ESP32 chỉ nhận PT \u2264 %d byte và AD \u2264 %d byte (đang %d và %d byte)." % (MAX_MSG, MAX_AD, len(pt), len(ad)), False)
            return
        self._dat_ban(True)
        self._dat_trang_thai("Đang mã hoá trên ESP32\u2026", True)

        def xong(result, err):
            self._dat_ban(False)
            if err:
                self._dat_trang_thai("ESP32 không mã hoá được: %s" % err, False)
                return
            ct_tag, cyc = result
            c, t = ct_tag[:-TAG_BYTES], ct_tag[-TAG_BYTES:]
            same = (c, t) == ma_hoa(key, nonce, ad, pt, layer)      # máy tính tính lại để đối chiếu
            self._sau_ma_hoa(layer, key, nonce, ad, pt, c, t)
            self._dat_trang_thai("Đã mã hoá trên ESP32 (%s): |CT| = %d byte \u00b7 %s \u00b7 %s" % (title, len(c), dinh_dang_chu_ky(cyc, self._tan_so_cpu(), len(pt)), "CT, Tag khớp máy tính" if same else "CT, Tag KHÔNG khớp máy tính"), same)

        self.device.chay_tren_thiet_bi(lambda link: link.ma_hoa(layer, key, nonce, ad, pt), xong)

    def _sau_ma_hoa(self, layer, key, nonce, ad, pt, c, t):
        self.used_nonces[(layer, key, nonce)] = (ad, pt)
        self.record = BanGhiMaHoa(layer, key, nonce, ad, c, t)
        self._dat_o(self.ct, _sang_hex(c))
        self._dat_o(self.tag, _sang_hex(t))

    def bam_giai_ma(self):
        layer = self.layer.get()
        try:
            key, nonce = self._doc_key_nonce()
            ct = doc_hex(self.ct.get(), "CT")
            tag = doc_hex(self.tag.get(), "Tag", TAG_BYTES)
        except LoiNhapLieu as e:
            self._bao_loi_nhap(e)
            return
        ad = self.ad.lay_byte()
        title = LAYERS[layer].title
        pc_pt = giai_ma(key, nonce, ad, ct, tag, layer)
        expected = tinh_lai_tag(key, nonce, ad, ct, layer)       
        if not self._chay_tren_esp32():
            self._sau_giai_ma(layer, key, nonce, ad, ct, tag, pc_pt, expected, "", "")
            return
        if len(ct) > MAX_MSG or len(ad) > MAX_AD:
            self._dat_trang_thai("ESP32 chỉ nhận CT \u2264 %d byte và AD \u2264 %d byte." % (MAX_MSG, MAX_AD), False)
            return
        self._dat_ban(True)
        self._dat_trang_thai("Đang giải mã trên ESP32\u2026", True)

        def xong(result, err):
            self._dat_ban(False)
            if err:
                self._dat_trang_thai("ESP32 không giải mã được: %s" % err, False)
                return
            pt, cyc = result
            same = pt == pc_pt
            note = "Chạy trên ESP32 (%s): %s \u00b7 %s" % (title, dinh_dang_chu_ky(cyc, self._tan_so_cpu(), len(ct)), "kết quả khớp máy tính" if same else "kết quả KHÔNG khớp máy tính")
            self._sau_giai_ma(layer, key, nonce, ad, ct, tag, pt, expected, " trên ESP32", note, mismatch=not same)

        self.device.chay_tren_thiet_bi(lambda link: link.giai_ma(layer, key, nonce, ad, ct + tag), xong)

    def _sau_giai_ma(self, layer, key, nonce, ad, ct, tag, pt, expected, where, note, mismatch=False):
        if pt is not None:
            self.pt.dat_byte(pt)
            self._dat_trang_thai("Xác thực thành công%s, khôi phục được PT." % where, not mismatch)
        else:
            reasons = tim_ly_do_tu_choi(self.record, layer, key, nonce, ad, ct, tag)
            self.pt.dat_byte(b"")
            if reasons:
                cause = "; ".join(reasons)
            elif self.record is None:
                cause = "không có bản ghi mã hoá để so; một trong Key, Nonce, AD, CT, Tag hoặc tầng khác với lúc mã hoá"
            else:
                cause = "không xác định"
            self._dat_trang_thai("Xác thực thất bại%s: %s." % (where, cause), False)
        self._hien_cac_buoc(expected, tag, pt, note, not mismatch)

    def lat_mot_bit(self, which):
        entry = self.ct if which == "ct" else self.tag
        name = "CT" if which == "ct" else "Tag"
        try:
            b = bytearray(doc_hex(entry.get(), name))
        except LoiNhapLieu as e:
            self._bao_loi_nhap(e)
            return
        if not b:
            self._dat_trang_thai("CT rỗng (PT 0 byte) \u2014 hãy lật bit của Tag.", False)
            return
        bit = (self.flip_counter * 37 + 5) % (8 * len(b))
        self.flip_counter += 1
        b[bit // 8] ^= 1 << (bit % 8)
        self._dat_o(entry, _sang_hex(b))
        self._dat_trang_thai("Đã lật bit %d (byte %d) của %s." % (bit, bit // 8, name), None)
