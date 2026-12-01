"""Buttons of the deck itself and the remote input widgets. Most of them are
handled by the browser (static/js/default_functions.js)."""
from app.buttons.registry import Select

from .core import core

core.frontend("$fullscreen()", category="Neodeck", name="Fullscreen",
              image="fullscreen2.png", image_size="50%")
core.frontend("__multiaction__", category="Neodeck", name="multi action button",
              image="multiaction.png", image_size="50%")
core.frontend("$reload()", category="Neodeck", name="Reload page",
              image="reload.png", image_size="50%")
core.frontend("$folder('{folder_path}')", category="Neodeck", name="Open a folder",
              inputs=[Select("folder_path", url="/api/deck_folders")],
              image="folder.png", image_size="70%")


@core.action("/open-config", category="Neodeck", name="Config",
             image="settings2.png", image_size="70%")
def open_config():
    # send_command() in the browser goes to this page
    return {"success": True, "redirect": "/settings"}


core.frontend("#scrollpad", category="remote_inputs", name="trackpad",
              blank_img=True, image="", image_size="")
core.frontend("$vt_keyboard()", category="remote_inputs", name="virtual_keyboard",
              image="keyboard.svg", image_size="75%")
