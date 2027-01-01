"""The look of the deck chosen in Settings > Appearance, as the deck page and
its state poll need it."""
from settings import get_settings

# each one has its rules in static/css/deck_styles.css
DECK_STYLES = ("graphite", "hardware", "glass", "blocks")
SLIDER_STYLES = ("auto", "track", "fill")


def current_appearance() -> dict:
    """{"style": ..., "sliders": "track" | "fill"}"""
    style = get_settings("appearance", "deck_style")
    if style not in DECK_STYLES:
        style = DECK_STYLES[0]

    sliders = get_settings("appearance", "slider_style")
    if sliders not in ("track", "fill"):
        sliders = "fill" if style == "blocks" else "track"

    return {"style": style, "sliders": sliders}
