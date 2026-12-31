# ============================================================
# run.py
# ============================================================
import ctypes
import os
import socket
import subprocess
import sys
import threading
import time

import win32con
import win32gui

from app.functions import objetify
from app.server import run_server
from app.tray import change_server_state, generate_tray_icon, start_tk_thread
from app.utils.args import get_arg, parse_args
from app.utils.logger import log
from app.utils.notify import error_box
from app.utils.single_instance import claim
from app.utils.welcome_popup import show_popup
from app.utils.working_dir import chdir_base
import app.utils.languages as languages
from settings import get_port, loaded_settings, set_port_override

settings = None  # populated by bootstrap(), read by hide_console_window()


def hide_console_window():
    """Hide console window if not in debug mode"""
    if not settings.show_console:
        try:
            hwnd = win32gui.GetForegroundWindow()
            ctypes.windll.user32.ShowWindow(hwnd, win32con.SW_HIDE)
        except Exception as e:
            log.debug(f"Could not hide window: {e}")


def relaunch_as_admin() -> bool:
    """Start an elevated copy. False if that was refused or failed."""
    params = subprocess.list2cmdline([os.path.abspath(__file__), *sys.argv[1:]])
    show = 1 if settings.show_console else 0
    result = ctypes.windll.shell32.ShellExecuteW(
        None, "runas", sys.executable, params, os.getcwd(), show
    )
    return result > 32


def bootstrap():
    """Everything that used to run as a side effect of *importing* this
    module (stderr redirect, cwd change, arg parsing, the single-instance
    check, admin relaunch, translation loading) now happens here instead
    — explicitly, once, only when the app actually starts. This also
    means importing run.py (e.g. from a test) no longer opens files,
    changes directories, or spawns processes."""
    global settings

    settings = objetify(loaded_settings["neodeck"])
    chdir_base()
    parse_args()
    set_port_override(get_arg("port"))

    # Admin privileges, before claiming to be the only instance: the
    # elevated copy has to be able to.
    if settings.app_admin and not get_arg("no_admin"):
        if not ctypes.windll.shell32.IsUserAnAdmin():
            if relaunch_as_admin():
                sys.exit()
            log.warning("Administrator rights were refused; starting without them")

    # Prevent multiple instances
    if not get_arg("force_start") and not claim():
        log.info("Application already running")
        sys.exit()

    # only now: a second instance must not empty the first one's file
    sys.stderr = open("err.txt", "w", encoding="utf-8")

    # Hide console window if needed
    if getattr(sys, "frozen", False) and not settings.show_console:
        hide_console_window()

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


def port_in_use(port: int) -> bool:
    """Whether something already answers on the port. Windows would let the
    server share it, and requests would go to the other program."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.settimeout(0.5)
        return probe.connect_ex(("127.0.0.1", port)) == 0


def serve():
    """Run the server; say so if it can't run."""
    port = int(get_port())
    try:
        if port_in_use(port):
            message = languages.text("SERVER_PORT_IN_USE").replace("{port}", str(port))
        else:
            run_server()
            return
    except BaseException as e:  # werkzeug ends with SystemExit if it can't listen
        log.exception(e, "The server stopped", expected=False)
        message = f"{languages.text('SERVER_FAILED')}\n\n{type(e).__name__}: {e}"

    log.error(message)
    change_server_state(2)
    error_box(message)


# ============================================================
# Main Execution
# ============================================================
def main():
    bootstrap()

    log.info("Running application")

    # Flask server
    server_thread = threading.Thread(target=serve, daemon=False)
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
        log.exception(e, "Fatal error", expected=False)
        error_box(f"NeoDeck could not start.\n\n{type(e).__name__}: {e}")
    finally:
        log.info("Exiting Neodeck")
