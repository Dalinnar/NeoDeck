"""Small tools."""
from app.buttons import actions

from .core import core


@core.action("/colorpicker", category="Utilities", name="Color picker",
             image="eyedropper.svg", image_size="50%")
def pick_color():
    return actions.get_color_under_cursor()
