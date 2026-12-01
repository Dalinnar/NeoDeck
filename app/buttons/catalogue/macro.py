"""Recorded key sequences."""
from app.buttons import actions
from app.buttons.registry import Macro

from .core import core


@core.action("/macro", category="Text", name="macro", inputs=[Macro("macro")],
             image="key.png", image_size="75%")
def run_macro(macro=""):
    actions.parse_macro_and_execute(macro)
