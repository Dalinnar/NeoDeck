"""
Native Windows file/folder picker dialogs used by the upload UI.

Isolated from routes_files.py because these depend on tkinter and the
shared Tk root, not on Flask — keeping them here means routes_files.py
only has to know "select_file() returns a path or None", not how tkinter
dialogs work.
"""
import sys
import tkinter as tk
from tkinter import filedialog

from app.tray import get_tk_root


def _ask_tk_dialog(dialog_fn, **kwargs):
    if sys.platform != "win32":
        return None

    top = tk.Toplevel(get_tk_root())
    top.withdraw()
    top.attributes("-topmost", True)
    path = dialog_fn(parent=top, **kwargs)
    top.destroy()
    return path or None


def select_file():
    return _ask_tk_dialog(filedialog.askopenfilename)


def select_folder():
    return _ask_tk_dialog(filedialog.askdirectory)
