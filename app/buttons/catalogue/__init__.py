"""
NeoDeck's built-in buttons, one module per theme. Importing this package
declares them all on `core`; commands.py installs them. Within a category,
the menu keeps the order of declaration.
"""
# isort: off - the import order is the menu order
from . import neodeck  # noqa: F401 - importing declares the buttons
from . import display  # noqa: F401
from . import system  # noqa: F401
from . import text  # noqa: F401
from . import clipboard  # noqa: F401
from . import macro  # noqa: F401
from . import utilities  # noqa: F401
from . import touch  # noqa: F401
from .core import core

__all__ = ["core"]
