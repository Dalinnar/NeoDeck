"""The registry of NeoDeck's own buttons."""
from app.buttons.registry import Registry

# live: the built-in states are cheap to read, so the deck keeps showing them
core = Registry("core", live=True)
