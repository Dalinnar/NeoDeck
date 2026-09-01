"""Windows "run at startup" shortcut management."""
import os

import winshell
from win32com.client import Dispatch

from app.utils.logger import log
from settings import BASE_DIR, loaded_settings


def get_startup_shortcut_path():
    return os.path.join(winshell.startup(), "Neodeck.lnk")


def is_startup_enabled():
    return os.path.exists(get_startup_shortcut_path())


def toggle_startup(on_change=None):
    """Enable/disable launching NeoDeck at Windows startup.

    `on_change`, if given, is called after the shortcut is toggled. The
    old version reached out to a module-level `icon` variable directly
    to refresh the tray menu; this version has no idea a tray icon even
    exists — the caller (menu.py) decides what "on change" means.
    """
    try:
        shortcut_path = get_startup_shortcut_path()

        if os.path.exists(shortcut_path):
            os.remove(shortcut_path)
            log.info("Startup disabled")
        else:
            target = os.path.join(
                BASE_DIR,
                "NeodeckLauncherConsole.exe" if loaded_settings["neodeck"]["show_console"] else "NeodeckLauncher.exe",
            )

            shell = Dispatch("WScript.Shell")
            shortcut = shell.CreateShortCut(shortcut_path)

            shortcut.Targetpath = target
            shortcut.WorkingDirectory = BASE_DIR
            shortcut.IconLocation = target

            shortcut.save()
            log.info("Startup enabled")

        if on_change:
            on_change()

    except Exception as e:
        log.exception(e, "Failed toggling startup")
