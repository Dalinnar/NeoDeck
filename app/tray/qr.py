"""QR-code generation and the popup window that displays it. Isolated
from menu.py because it's a self-contained feature with its own small
piece of window state (the currently-open QR popup, if any)."""
from io import BytesIO
import tkinter as tk

import qrcode
from PIL import Image, ImageTk

from app.utils.get_local_ip import get_local_ip
from app.utils.languages import text
from settings import get_port

from .tk_root import get_tk_root

_window = None


def generate_qr_code(dark_theme=False):
    url = f"http://{get_local_ip()}:{get_port()}/"

    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    qr.add_data(url)
    qr.make(fit=True)

    img = qr.make_image(
        fill_color="white" if dark_theme else "black",
        back_color="black" if dark_theme else "white",
    )

    stream = BytesIO()
    img.save(stream, format="PNG")
    stream.seek(0)

    return Image.open(stream)


def show_qrcode():
    global _window

    def _show():
        global _window

        if _window is not None:
            try:
                _window.lift()
                _window.focus_force()
                return
            except Exception:
                _window = None

        tk_root = get_tk_root()
        window = tk.Toplevel(tk_root)
        _window = window

        window.title(text("qr_code"))
        window.iconbitmap("static/icons/icon.ico")

        url = f"http://{get_local_ip()}:{get_port()}/"
        img = ImageTk.PhotoImage(generate_qr_code())

        qr_label = tk.Label(window, image=img)
        qr_label.image = img
        qr_label.pack(pady=5)

        url_var = tk.StringVar(value=url)

        entry = tk.Entry(
            window,
            textvariable=url_var,
            font=("Helvetica", 13),
            justify="center",
            width=len(url) + 2,
            state="readonly",
            readonlybackground=window.cget("bg"),
            relief="flat",
            cursor="hand2",
        )
        entry.pack(pady=5)

        def copy_url(event=None):
            window.clipboard_clear()
            window.clipboard_append(url)

        entry.bind("<Button-1>", copy_url)

        def close(event=None):
            global _window
            try:
                _window = None
                window.destroy()
            except Exception:
                pass

        for key in ("<Escape>", "<Return>", "<space>"):
            window.bind(key, close)

        window.protocol("WM_DELETE_WINDOW", close)
        window.resizable(False, False)

    tk_root = get_tk_root()
    if tk_root:
        tk_root.after(0, _show)
