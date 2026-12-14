import os
import queue
import threading
import tkinter as tk
from tkinter import filedialog, ttk
from tkinter import font as tkfont

MONO = ("Consolas", 10)
UI = ("Segoe UI", 10)
UI_BOLD = ("Segoe UI", 10, "bold")
GREEN, RED = "#15803d", "#b91c1c"    

LAYER_CHOICES = [("Ascon", "ascon"), ("L_Ascon2", "L_Ascon2")]

def dinh_dang_so(n):
    return "{:,}".format(n).replace(",", " ")

class LoiNhapLieu(ValueError):
    """Lỗi dữ liệu người dùng nhập (hiển thị ra khung kết quả, không phải lỗi chương trình)."""

def doc_hex(text: str, name: str, length=None) -> bytes:
    t = "".join(text.split())
    if t.lower().startswith("0x"):
        t = t[2:]
    if not t and length:
        raise LoiNhapLieu("Thiếu %s" % name)
    if len(t) % 2:
        raise LoiNhapLieu("%s: số chữ số hex phải chẵn (đang có %d)" % (name, len(t)))
    try:
        b = bytes.fromhex(t)
    except ValueError:
        raise LoiNhapLieu("%s: chứa ký tự không phải hex (0-9, A-F)" % name)
    if length is not None and len(b) != length:
        raise LoiNhapLieu("%s phải dài đúng %d byte = %d chữ số hex (đang là %d byte)" % (name, length, 2 * length, len(b)))
    return b

def byte_sang_van_ban(b: bytes) -> str:
    try:
        s = b.decode("utf-8")
        if all(ch.isprintable() or ch in "\r\n\t" for ch in s):
            return s
    except UnicodeDecodeError:
        pass
    return "".join(chr(x) if 0x20 <= x < 0x7F else "\\x%02x" % x for x in b)

class OVanBanByte:
    def __init__(self, get_text, set_text):
        self._get, self._set = get_text, set_text
        self._exact = None

    def dat_byte(self, b: bytes):
        shown = byte_sang_van_ban(b)
        self._exact = (shown, bytes(b))
        self._set(shown)

    def lay_byte(self) -> bytes:
        t = self._get()
        if self._exact is not None and t == self._exact[0]:
            return self._exact[1]
        return t.encode("utf-8")

class OHex(tk.Text):
    def __init__(self, master, height=3):
        super().__init__(master, height=height, width=40, font=MONO, wrap="char", undo=True, relief="flat", borderwidth=0, highlightthickness=1, highlightbackground="#a0a0a0", highlightcolor="#0078d7")
        self.bind("<Return>", lambda e: "break")       # hex không có dòng mới

    @staticmethod
    def _chi_so(i):
        return "1.0" if i == 0 else i

    def get(self, *args):
        return super().get(*args) if args else super().get("1.0", "end-1c")

    def delete(self, first, last=None):
        super().delete(self._chi_so(first), last)

    def insert(self, index, chars, *args):
        super().insert(self._chi_so(index), chars, *args)

class KhungKetQua(ttk.Frame):
    FONT = UI                               
    BOLD = UI_BOLD                          
    MONO = MONO                             
    TABLE = MONO                            
    TITLE = ("Segoe UI", 11, "bold")
    RULE = "-" * 80                         
    LONG_LABELS = ("Count:", "Nonce:")      

    def __init__(self, master):
        super().__init__(master)
        bar = ttk.Frame(self)
        bar.pack(fill="x")
        ttk.Label(bar, text="Kết quả", font=UI_BOLD).pack(side="left", padx=4)
        ttk.Button(bar, text="Lưu ra tệp\u2026", command=self.luu).pack(side="right", padx=2)
        ttk.Button(bar, text="Xoá", command=self.xoa).pack(side="right", padx=2)
        body = ttk.Frame(self)
        body.pack(fill="both", expand=True, pady=(4, 0))
        self.text = tk.Text(body, wrap="word", font=self.FONT, bg="#ffffff", fg="#1f2937", relief="flat", borderwidth=0, highlightthickness=1, highlightbackground="#d1d5db", padx=18, pady=12, spacing1=3, spacing3=3, undo=False)
        ys = ttk.Scrollbar(body, orient="vertical", command=self.text.yview)
        xs = ttk.Scrollbar(body, orient="horizontal", command=self.text.xview)
        self.text.configure(yscrollcommand=ys.set, xscrollcommand=xs.set)
        self.text.grid(row=0, column=0, sticky="nsew")
        ys.grid(row=0, column=1, sticky="ns")
        xs.grid(row=1, column=0, sticky="ew")
        body.rowconfigure(0, weight=1)
        body.columnconfigure(0, weight=1)
        indent = max(tkfont.Font(font=self.BOLD).measure(t) for t in self.LONG_LABELS) + 24
        tags = {
            "title": {"font": self.TITLE, "foreground": "#111827", "spacing1": 8, "spacing3": 6},
            "field": {"tabs": (indent,), "lmargin2": indent},   
            "label": {"font": self.BOLD},
            "mono": {"font": self.MONO},
            "strong": {"font": self.BOLD},
            "rule": {"font": self.TABLE, "wrap": "none", "foreground": "#6b7280", "spacing1": 6, "spacing3": 6},
            "table": {"wrap": "none", "font": self.TABLE},      
            "thead": {"font": self.TABLE + ("bold",)},          
            "data": {},                                        
            "fail": {"foreground": RED},
            "error": {"foreground": RED},
            "dim": {},                                         
        }
        for tag, cfg in tags.items():
            self.text.tag_configure(tag, **cfg)
        self.text.configure(state="disabled")

    def in_dong(self, line: str = "", tag=None):
        tags = tag if isinstance(tag, tuple) else ((tag,) if tag else ())
        self.text.configure(state="normal")
        self.text.insert("end", line + "\n", tags)
        self.text.configure(state="disabled")
        self.text.see("end")

    def in_truong(self, label: str, parts):
        self.text.configure(state="normal")
        self.text.insert("end", (label + ":" if label else "") + "\t", ("field", "label"))
        for s, tag in parts:
            tags = tag if isinstance(tag, tuple) else ((tag,) if tag else ())
            self.text.insert("end", s, ("field",) + tags)
        self.text.insert("end", "\n", ("field",))
        self.text.configure(state="disabled")
        self.text.see("end")

    def in_tieu_de(self, text: str):
        self.in_dong(text, "title")

    def in_ke_ngang(self):
        self.in_dong(self.RULE, "rule")

    def xoa(self):
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.text.configure(state="disabled")

    def luu(self):
        path = filedialog.asksaveasfilename(title="Lưu nội dung khung kết quả", defaultextension=".txt", initialdir=os.getcwd(), filetypes=[("Văn bản", "*.txt"), ("Tất cả", "*.*")])
        if path:
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(self.text.get("1.0", "end"))
            self.in_dong("Đã lưu khung kết quả vào %s" % path, "dim")

class ViecNen:
    def __init__(self, widget, viec, khi_co_tin, khi_xong):
        self.widget, self.khi_co_tin, self.khi_xong = widget, khi_co_tin, khi_xong
        self.q = queue.Queue()
        self.xong = False
        threading.Thread(target=self._chay, args=(viec,), daemon=True).start()
        self._kiem_tra_hang_doi()

    def _chay(self, viec):
        try:
            viec(self.q.put)
        except Exception as e:  # noqa: BLE001 - báo lỗi ra giao diện thay vì mất im lặng
            self.q.put(("error", "%s: %s" % (type(e).__name__, e)))
        self.q.put(("__done__",))

    def _kiem_tra_hang_doi(self):
        try:
            while True:
                msg = self.q.get_nowait()
                if msg[0] == "__done__":
                    self.xong = True
                    self.khi_xong()
                    return
                self.khi_co_tin(msg)
        except queue.Empty:
            pass
        self.widget.after(50, self._kiem_tra_hang_doi)
