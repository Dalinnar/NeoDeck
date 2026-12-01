"""
NeoDeck's built-in buttons, one module per theme. Importing this package
declares them all on `core`; commands.py installs them.

Buttons not yet moved here are still declared in commands.py and
neodeck/commands.json. In the JSON, `null` marks the menu position of a button
declared here.
"""
from . import clipboard  # noqa: F401 - importing declares the buttons
from .core import core

__all__ = ["core"]
