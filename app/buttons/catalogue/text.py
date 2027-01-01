"""Typing buttons of the "Text" category."""
import keyboard
import pyautogui

from app.buttons.registry import Text, TextArea

from .core import core


@core.action("/key", category="Text", name="Press a key", inputs=[Text("key")],
             image="key.png", image_size="75%")
def press_key(key=""):
    pyautogui.press(key.strip().lower())


@core.action("/hotkey", category="Text", name="Keyboard shortcut",
             inputs=[Text("keys", placeholder="ctrl+shift+t", required=True)],
             image="key.png", image_size="75%")
def press_shortcut(keys):
    keyboard.send(keys.strip().lower())


@core.action("/write", category="Text", name="Write text",
             inputs=[TextArea("text", placeholder="Text to type...")],
             image="write.png", image_size="75%")
def write_text(text=""):
    keyboard.write(text)


@core.action("/writeandsend", category="Text", name="Write text and press Enter",
             inputs=[TextArea("text", placeholder="put your text here...")],
             image="write.png", image_size="75%")
def write_text_and_send(text=""):
    keyboard.write(text)
    keyboard.send("enter")  # presses and releases


@core.action("/speechrecognition", category="Text", name="Speech recognition",
             image="speech-recognition.png", image_size="55%")
def speech_recognition():
    pyautogui.hotkey("win", "h")
