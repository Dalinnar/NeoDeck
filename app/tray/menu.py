"""
Builds the pystray context menu and handles the two menu actions that
don't belong to any other tray module: switching language and editing
the port. Depends on config.py, startup.py, qr.py and tk_root.py, but
none of those depend back on this file or on icon.py — the dependency
graph is a one-way tree, not the tangle it used to be.
"""
import random
import tkinter as tk
import webbrowser

import pystray

from app.utils.exit import exit_program
from app.utils.firewall import fix_firewall_permission
from app.utils.languages import get_language, get_languages_info, set_default_language, text
from app.utils.logger import log
from settings import get_port, loaded_settings, save_settings

from .config import open_config, open_plugins_folder, reload_config, restart_program, toggle_console
from .qr import show_qrcode
from .startup import is_startup_enabled, toggle_startup
from .tk_root import get_tk_root

_, _startup_language, _ = reload_config()


def create_language_items(on_language_change):
    langs = get_languages_info()
    normal = [l for l in langs if not l.get("misc")]
    misc = [l for l in langs if l.get("misc")]

    def mk_item(lang):
        label = (
            f"{lang['native_name']} ({lang['code']})"
            if lang["native_name"] != lang["code"]
            else lang["code"]
        )
        return pystray.MenuItem(
            label,
            lambda: on_language_change(lang["code"]),
            radio=True,
            checked=lambda item: lang["code"] == get_language(_startup_language),
        )

    items = [mk_item(l) for l in normal]

    if misc:
        items.append(pystray.Menu.SEPARATOR)
        items.extend(mk_item(l) for l in misc)

    return items


def update_language(new_lang, on_change=None):
    set_default_language(new_lang)
    loaded_settings["neodeck"]["language"] = new_lang
    save_settings(loaded_settings)
    if on_change:
        on_change()


def change_port_prompt():
    def _show():
        tk_root = get_tk_root()
        prompt = tk.Toplevel(tk_root)

        prompt.title(text("change_server_port"))
        prompt.geometry("300x160")
        prompt.resizable(False, False)
        prompt.iconbitmap("static/icons/icon_black.ico")

        frame = tk.Frame(prompt, padx=10, pady=10)
        frame.pack(expand=True)

        tk.Label(frame, text=text("enter_new_port")).grid(row=0, column=0, pady=5, sticky="w")

        port_entry = tk.Entry(frame)
        port_entry.insert(0, get_port())
        port_entry.grid(row=1, column=0, pady=5, sticky="ew")

        def save_port():
            val = port_entry.get()
            if val.isdigit() and 1 <= int(val) <= 65535 and val != str(get_port()):
                loaded_settings["neodeck"]["port"] = int(val)
                save_settings(loaded_settings)
                prompt.destroy()
                restart_program()

        def randomize_port():
            port_entry.delete(0, tk.END)
            port_entry.insert(0, str(random.randint(1024, 65535)))

        tk.Button(frame, text=text("randomize"), command=randomize_port).grid(
            row=2, column=0, pady=5, sticky="ew"
        )
        tk.Button(frame, text=text("save"), command=save_port).grid(
            row=3, column=0, pady=5, sticky="ew"
        )

        prompt.bind("<Return>", lambda e: save_port())
        prompt.bind("<Escape>", lambda e: prompt.destroy())

        port_entry.focus()

    tk_root = get_tk_root()
    if tk_root:
        tk_root.after(0, _show)


def build_menu(server_status, on_language_change, on_menu_refresh):
    log.info(f"Server status updated: {server_status}")

    status_text = {
        0: text("server_loading"),
        1: text("server_online"),
        2: text("server_offline"),
    }
    console_enabled = loaded_settings["neodeck"]["show_console"]

    return pystray.Menu(
        pystray.MenuItem(text("qr_code"), show_qrcode, default=True),
        pystray.MenuItem(
            text("options"),
            pystray.Menu(
                pystray.MenuItem(text("open_config"), open_config),
                pystray.MenuItem(text("open_plugins_folder"), open_plugins_folder),
                pystray.MenuItem(text("language"), pystray.Menu(*create_language_items(on_language_change))),
                pystray.MenuItem(text("restart_application"), restart_program),
                pystray.MenuItem(text("edit_port"), lambda: change_port_prompt()),
                pystray.MenuItem(text("fix_firewall"), fix_firewall_permission),
                pystray.MenuItem(
                    text("startup_enabled" if is_startup_enabled() else "startup_disabled"),
                    lambda: toggle_startup(on_menu_refresh),
                ),
            ),
        ),
        pystray.MenuItem(f"{text('server_status')} {status_text.get(server_status)}", open_config),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem(
            text("report_issue"),
            lambda: webbrowser.open("https://github.com/Dalinnar/Neodeck/issues"),
        ),
        pystray.MenuItem(
            text("TOGGLE_CONSOLE_1" if console_enabled else "TOGGLE_CONSOLE_0"),
            toggle_console,
        ),
        pystray.MenuItem(text("exit"), exit_program),
    )
