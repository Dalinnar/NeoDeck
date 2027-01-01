"""Ready-made buttons that need a touchscreen: swipe buttons, radial menus and
the now playing tile (static/js/touch_buttons.js). Each one is a starting point:
its gestures and options can be changed in the button dialog."""
from .core import core


def _keys(keys):
    return f"/hotkey {keys}"


def _step(icon, command, **extra):
    return {"icon": icon, "actions": [{"command": command}], **extra}


def _preset(command, group, name, data):
    core.frontend(command, category="Touch", group=group, name=name, data=data,
                  blank_img=True, image="", image_size="")


def _swipe(name, **gestures):
    _preset("#swipe", "Swipe", name,
            {"gestures": {slot: _step(*step) for slot, step in gestures.items()}})


def _radial(name, icon, *items):
    _preset("#radial", "Radial menu", name, {"icon": icon, "items": [
        _step(item_icon, command, label=label, **(extra[0] if extra else {}))
        for item_icon, label, command, *extra in items]})


_swipe("Media",
       tap=("play_pause", "/mediacontrol_playpause"),
       left=("previous", "/mediacontrol_previous"),
       right=("next", "/mediacontrol_next"),
       up=("volume_up", _keys("volume up")),
       down=("volume_down", _keys("volume down")))
_swipe("Editing",
       tap=("paste", _keys("ctrl+v")),
       up=("copy", _keys("ctrl+c")),
       down=("cut", _keys("ctrl+x")),
       left=("undo", _keys("ctrl+z")),
       right=("redo", _keys("ctrl+y")))
_swipe("Browser tabs",
       tap=("reload", _keys("f5")),
       left=("left", _keys("ctrl+shift+tab")),
       right=("right", _keys("ctrl+tab")),
       up=("plus", _keys("ctrl+t")),
       down=("close", _keys("ctrl+w")))
_swipe("Desktops",
       tap=("desktop", _keys("windows+d")),
       left=("left", _keys("ctrl+windows+left")),
       right=("right", _keys("ctrl+windows+right")),
       up=("windows", _keys("windows+tab")),
       down=("minimize", _keys("windows+down")))

_radial("Media", "play_pause",
        ("play_pause", "Play", "/mediacontrol_playpause"),
        ("next", "Next", "/mediacontrol_next"),
        ("mute", "Mute", _keys("volume mute")),
        ("previous", "Previous", "/mediacontrol_previous"))
_radial("Clipboard", "clipboard",
        ("copy", "Copy", _keys("ctrl+c")),
        ("paste", "Paste", _keys("ctrl+v")),
        ("clipboard", "History", _keys("windows+v")),
        ("cut", "Cut", _keys("ctrl+x")),
        ("trash", "Clear", "/clearclipboard"))
_radial("Window", "windows",
        ("maximize", "Maximize", _keys("windows+up")),
        ("right", "Snap right", _keys("windows+right")),
        ("close", "Close", _keys("alt+f4")),
        ("minimize", "Minimize", _keys("windows+down")),
        ("left", "Snap left", _keys("windows+left")),
        ("screenshot", "Capture", _keys("windows+shift+s")))
_radial("Power", "power",
        ("lock", "Lock", "/locksession"),
        ("moon", "Sleep", "/PCsleep", {"confirm": True}),
        ("power", "Shut down", "/PCshutdown", {"confirm": True}),
        ("reload", "Restart", "/PCrestart", {"confirm": True}))

_preset("#nowplaying", "Now playing", "Large", {"size": [4, 2]})
_preset("#nowplaying", "Now playing", "Square", {"size": [2, 2]})
