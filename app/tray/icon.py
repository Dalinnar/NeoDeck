"""
Owns the pystray Icon instance and the server-status/language refresh
cycle. This is the only module that touches `pystray.Icon` directly —
everything else (menu content, config actions, QR, startup) is injected
as plain functions/callbacks, so none of it needs to know an icon
exists.
"""
import pystray
from PIL import Image

from app.utils.exit import on_exit

from .menu import build_menu, update_language

_icon = None
_server_state = 0  # 0=loading, 1=online, 2=offline


def _refresh_menu():
    if _icon:
        _icon.menu = build_menu(_server_state, _on_language_change, _refresh_menu)
        _icon.update_menu()


def _on_language_change(new_lang):
    update_language(new_lang, on_change=_refresh_menu)


def change_server_state(new_state):
    global _server_state
    _server_state = new_state
    _refresh_menu()


def _remove_icon():
    """Otherwise Windows keeps showing it after the process has ended."""
    if _icon:
        _icon.visible = False


on_exit(_remove_icon)


def generate_tray_icon():
    global _icon
    if _icon is None:
        _icon = pystray.Icon(
            "Neodeck",
            Image.open("static/icons/icon.ico"),
            "Neodeck",
            build_menu(_server_state, _on_language_change, _refresh_menu),
        )
        _icon.run()
