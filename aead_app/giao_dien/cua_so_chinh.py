import tkinter as tk
from tkinter import ttk

from .thanh_phan import UI, KhungKetQua
from .khung_esp32 import KhungEsp32
from .the_ma_hoa import TheMaHoa
from .the_kiem_thu import TheKiemThu

TITLE = "L_Ascon2"

def chay_ung_dung():
    root = tk.Tk()
    root.title(TITLE)
    root.geometry("1400x820")
    root.minsize(1100, 650)
    try:
        root.state("zoomed")         
    except tk.TclError:
        pass
    style = ttk.Style(root)
    if "vista" in style.theme_names():
        style.theme_use("vista")
    style.configure(".", font=UI)

    paned = ttk.PanedWindow(root, orient="horizontal")
    paned.pack(fill="both", expand=True, padx=6, pady=6)
    holder = ttk.Frame(paned, width=int(root.winfo_screenwidth() * 0.45))
    holder.pack_propagate(False)
    left = ttk.Notebook(holder)
    left.pack(fill="both", expand=True)
    right = ttk.Frame(paned)
    device = KhungEsp32(right)
    out = KhungKetQua(right)
    paned.add(holder, weight=0)
    paned.add(right, weight=1)

    crypto = TheMaHoa(left, device)
    tests = TheKiemThu(left, out, crypto, left)
    left.add(crypto, text="  Mã hoá / Giải mã  ")
    left.add(tests, text="  Kiểm thử (bộ test + kịch bản)  ")

    def khi_doi_the(_event=None):
        on_crypto = left.select() == str(crypto)
        (out if on_crypto else device).pack_forget()
        (device if on_crypto else out).pack(fill="both", expand=True)

    left.bind("<<NotebookTabChanged>>", khi_doi_the)
    khi_doi_the()

    def khi_dong_cua_so():
        if device.da_ket_noi:
            device.ngat_ket_noi()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", khi_dong_cua_so)

    root.mainloop()
