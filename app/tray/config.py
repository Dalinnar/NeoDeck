"""
Server/app lifecycle actions reachable from the tray menu: reading the
current port/language/browser-mode config, toggling the console window,
restarting the app, opening the settings UI, and opening the plugins
folder. Deliberately doesn't know anything about pystray menus or the
Tk root — see menu.py and tk_root.py for those.
"""
import os
import subprocess
import webbrowser

import win32con
import win32gui
import webview

from app.utils.exit import exit_program
from app.utils.get_local_ip import get_local_ip
from app.utils.logger import log
from app.utils.serialization import objetify
from settings import BASE_DIR, get_port, get_settings, loaded_settings, save_settings

local_ip = get_local_ip()


def reload_config():
    cfg = objetify(get_settings()["neodeck"])
    return cfg.port, cfg.language, cfg.open_settings_in_integrated_browser


def toggle_console():
    """Toggles console visibility and restarts the entire application."""
    try:
        loaded_settings["neodeck"]["show_console"] = not loaded_settings["neodeck"]["show_console"]
        save_settings(loaded_settings)

        show_console = loaded_settings["neodeck"]["show_console"]
        launcher_name = "NeodeckLauncherConsole.exe" if show_console else "NeodeckLauncher.exe"
        launcher_path = os.path.join(BASE_DIR, launcher_name)

        subprocess.Popen(launcher_path)
        exit_program()

    except Exception as e:
        log.exception(e, "Error while toggling console")


def restart_program(skip_update=False):
    show_console = loaded_settings["neodeck"]["show_console"]
    launcher_name = "NeodeckLauncherConsole.exe" if show_console else "NeodeckLauncher.exe"
    launcher_path = os.path.join(BASE_DIR, launcher_name)

    args = ["--skip_update"] if skip_update else []

    subprocess.Popen(
        [launcher_path, *args],
        close_fds=True,
        creationflags=subprocess.DETACHED_PROCESS,
    )

    os._exit(0)


def open_config():
    _, _, open_browser = reload_config()
    url = f"http://{local_ip}:{get_port()}/settings"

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
