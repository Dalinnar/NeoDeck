"""The look of the deck chosen in Settings > Appearance, as the deck page and
its state poll need it."""
import time

from settings import get_settings

# changes with every start, so an open deck knows its code may be old
STARTED = str(time.time_ns())

# each one has its rules in static/css/deck_styles.css
DECK_STYLES = ("graphite", "hardware", "glass", "blocks")
SLIDER_STYLES = ("auto", "track", "fill")


def current_appearance() -> dict:
    """{"style": ..., "sliders": "track" | "fill", "portrait": "flip" | "keep"}"""
    style = get_settings("appearance", "deck_style")
    if style not in DECK_STYLES:
        style = DECK_STYLES[0]

    sliders = get_settings("appearance", "slider_style")
    if sliders not in ("track", "fill"):
        sliders = "fill" if style == "blocks" else "track"

    portrait = get_settings("appearance", "portrait_mode")
    if portrait != "keep":
        portrait = "flip"

    return {"style": style, "sliders": sliders, "portrait": portrait}
