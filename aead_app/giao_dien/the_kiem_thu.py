from tkinter import ttk
from .bang_kat import BangKat
from .bang_kich_ban import BangKichBan

class TheKiemThu(ttk.Frame):
    def __init__(self, master, out, crypto_tab, notebook):
        super().__init__(master, padding=6)
        paned = ttk.PanedWindow(self, orient="vertical")
        paned.pack(fill="both", expand=True)
        self.kat = BangKat(paned, out, crypto_tab, notebook)
        self.scenarios = BangKichBan(paned, out, self.kat)
        paned.add(self.kat, weight=3)
        paned.add(self.scenarios, weight=2)
