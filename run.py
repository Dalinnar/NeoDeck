# ============================================================
# run.py
# ============================================================
import ctypes
import sys
import threading
import time

import win32con
import win32gui

from app.functions import objetify
from app.server import run_server
from app.tray import generate_tray_icon, start_tk_thread
from app.utils.args import get_arg, parse_args
from app.utils.is_opened import is_opened
from app.utils.logger import log
from app.utils.welcome_popup import show_popup
from app.utils.working_dir import chdir_base
import app.utils.languages as languages
from settings import loaded_settings

settings = None  # populated by bootstrap(), read by hide_console_window()


def hide_console_window():
    """Hide console window if not in debug mode"""
    if not settings.show_console:
        try:
            hwnd = win32gui.GetForegroundWindow()
            ctypes.windll.user32.ShowWindow(hwnd, win32con.SW_HIDE)
        except Exception as e:
            log.debug(f"Could not hide window: {e}")


def relaunch_as_admin():
    """Relaunch the application with admin privileges"""
    params = " ".join([__file__] + sys.argv[1:])
    ctypes.windll.shell32.ShellExecuteW(
        None, "runas", sys.executable, params, None, 1
    )
    sys.exit()


def bootstrap():
    """Everything that used to run as a side effect of *importing* this
    module (stderr redirect, cwd change, arg parsing, the single-instance
    check, admin relaunch, translation loading) now happens here instead
    — explicitly, once, only when the app actually starts. This also
    means importing run.py (e.g. from a test) no longer opens files,
    changes directories, or spawns processes."""
    global settings

    sys.stderr = open("err.txt", "w", encoding="utf-8")

    settings = objetify(loaded_settings["neodeck"])
    chdir_base()
    parse_args()

    # Prevent multiple instances
    if is_opened() and not get_arg("force_start"):
        log.info("Application already running")
        sys.exit()

    # Hide console window if needed
    if getattr(sys, "frozen", False) and not settings.show_console:
        hide_console_window()

    # Admin privileges
    if settings.app_admin and not get_arg("no_admin"):
        if not ctypes.windll.shell32.IsUserAnAdmin():
            relaunch_as_admin()

    log.info("Starting Neodeck")
    log.info("Loading translations")

    languages.init(
        lang_files_directory="neodeck/translations",
        misc_lang_files_directory="neodeck/translations/misc",
        default_language=settings.language,
    )

    # Start the shared Tk root explicitly now, instead of it being a side
    # effect of importing app.tray (see app/tray/tk_root.py).
    start_tk_thread()


# ============================================================
# Main Execution
# ============================================================
def main():
    bootstrap()

    log.info("Running application")

    # Flask server
    server_thread = threading.Thread(target=run_server, daemon=False)
    server_thread.start()
    log.info("Flask server started")

    # Welcome popup
    popup_thread = threading.Thread(target=show_popup, daemon=True)
    popup_thread.start()
    log.info("Popup thread started")

    # Tray icon MUST be in main thread
    if not get_arg("no_tray"):
        log.info("Starting tray icon")
        try:
            generate_tray_icon()
        except Exception as e:
            log.error(f"Error in tray icon: {e}")
    else:
        log.info("Running without tray icon")
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        log.exception(f"Fatal error: {e}")
    finally:
        log.info("Exiting Neodeck")
