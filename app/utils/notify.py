"""Telling the person at the PC that something went wrong."""
import ctypes

_ERROR_ICON = 0x10
_FOREGROUND = 0x10000
_TOPMOST = 0x40000


def error_box(message: str, title: str = "NeoDeck"):
    ctypes.windll.user32.MessageBoxW(None, message, title, _ERROR_ICON | _FOREGROUND | _TOPMOST)
