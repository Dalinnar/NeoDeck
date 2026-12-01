"""Clipboard buttons of the "Text" category."""
import subprocess

import pyautogui
import pyperclip

from app.buttons.registry import Select, Text
from app.utils.logger import log

from .core import core


def _clipboard(mode, text, shortcut, paste):
    # Without a mode, a command with text behaves like "... to clipboard".
    simple = mode in ("simple_copy", "simple_paste") or (mode is None and not text)
    if simple:
        pyautogui.hotkey("ctrl", shortcut)
        return

    if not text:
        log.warning(f"No text given to {'paste' if paste else 'copy'}")
        return

    pyperclip.copy(text)
    # Pressing Ctrl+C here would overwrite the text with the current selection.
    if paste:
        pyautogui.hotkey("ctrl", "v")


@core.action(
    "/copy", category="Text", name="Copy", image="copy.png", image_size="100%",
    inputs=[
        Select("copy_type", options=["simple_copy", "copy_text_to_clipboard"], omittable=True),
        Text("text", show_when="copy_text_to_clipboard"),
    ],
)
def copy(copy_type=None, text=None):
    _clipboard(copy_type, text, "c", paste=False)


@core.action(
    "/paste", category="Text", name="Paste", image="paste.png", image_size="75%",
    inputs=[
        Select("paste_type", options=["simple_paste", "paste_text_to_clipboard"], omittable=True),
        Text("text", show_when="paste_text_to_clipboard"),
    ],
)
def paste(paste_type=None, text=None):
    _clipboard(paste_type, text, "v", paste=True)


@core.action("/cut", category="Text", name="Cut", image="cut.png", image_size="70%")
def cut():
    pyautogui.hotkey("ctrl", "x")


@core.action("/clipboard", category="Text", name="Open clipboard",
             image="clipboard.png", image_size="75%")
def open_clipboard():
    pyautogui.hotkey("win", "v")


@core.action("/clearclipboard", category="Text", name="Clear clipboard",
             image="clipboard-clear.png", image_size="75%")
def clear_clipboard():
    subprocess.Popen('cmd /c "echo off | clip"', shell=True)
