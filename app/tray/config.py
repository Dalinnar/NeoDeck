"""
Server/app lifecycle actions reachable from the tray menu: reading the
current port/language/browser-mode config, toggling the console window,
restarting the app, opening the settings UI, and opening the plugins
folder. Deliberately doesn't know anything about pystray menus or the
Tk root — see menu.py and tk_root.py for those.
"""
import os
import subprocess
import sys
import webbrowser

import win32con
import win32gui
import webview

from app.utils.exit import clean_up
from app.utils.logger import log
from app.utils.serialization import objetify
from settings import BASE_DIR, get_port, get_settings, save_settings


def reload_config():
    cfg = objetify(get_settings()["neodeck"])
    return cfg.port, cfg.language, cfg.open_settings_in_integrated_browser


def toggle_console():
    """Toggles console visibility and restarts the entire application."""
    try:
        show_console = not get_settings("neodeck", "show_console")
        save_settings({"neodeck": {"show_console": show_console}})
        restart_program()
    except Exception as e:
        log.exception(e, "Error while toggling console")


def _restart_command(skip_update):
    """(command, creation flags) that starts NeoDeck again."""
    show_console = get_settings("neodeck", "show_console")
    launcher_name = "NeodeckLauncherConsole.exe" if show_console else "NeodeckLauncher.exe"
    launcher = os.path.join(BASE_DIR, launcher_name)

    if os.path.exists(launcher):
        args = ["--skip_update"] if skip_update else []
        return [launcher, *args], subprocess.DETACHED_PROCESS

    # run from the source code: there is no launcher
    command = [sys.executable, os.path.join(BASE_DIR, "run.py"), *sys.argv[1:]]
    return command, subprocess.CREATE_NEW_CONSOLE if show_console else subprocess.CREATE_NO_WINDOW


def restart_program(skip_update=False):
    command, flags = _restart_command(skip_update)
    log.info("Restarting Neodeck")
    clean_up()  # before the new one starts using the same folders
    subprocess.Popen(command, cwd=BASE_DIR, close_fds=True, creationflags=flags)
    os._exit(0)


def open_config():
    _, _, open_browser = reload_config()
    url = f"http://127.0.0.1:{get_port()}/settings"

    if open_browser:
        webview.create_window("Neodeck Config", url=url, background_color="#141414")
        webview.start()

        hwnd = win32gui.GetForegroundWindow()
        if "neodeck" in win32gui.GetWindowText(hwnd).lower():
            win32gui.ShowWindow(hwnd, win32con.SW_MAXIMIZE)
    else:
        webbrowser.open(url)


def open_plugins_folder():
    plugins_path = os.path.join(BASE_DIR, "plugins")
    subprocess.Popen(f'explorer "{plugins_path}"')
