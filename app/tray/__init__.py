"""
Public entry point for the tray subsystem.

The old app/tray.py was a single 587-line file that started a Tk thread
as an import side effect and mixed: pystray icon/menu, tkinter QR popup,
port-edit dialog, startup-shortcut management, and app-restart/console
logic. It's now split into one file per concern:

    tk_root.py   shared hidden Tk root (started explicitly, not on import)
    config.py    reload_config, toggle_console, restart_program, open_config
    qr.py        QR generation + popup window
    startup.py   Windows "run at startup" shortcut
    menu.py      pystray menu construction + language/port actions
    icon.py      the pystray Icon instance itself

This file re-exports the small set of names other packages actually
import (`app.server`, `run.py`), so `from app.tray import generate_tray_icon`
keeps working exactly as before.
"""
from .config import open_config, open_plugins_folder, restart_program, toggle_console
from .icon import change_server_state, generate_tray_icon
from .tk_root import get_tk_root, start_tk_thread

__all__ = [
    "generate_tray_icon",
    "change_server_state",
    "restart_program",
    "toggle_console",
    "open_config",
    "open_plugins_folder",
    "get_tk_root",
    "start_tk_thread",
]
