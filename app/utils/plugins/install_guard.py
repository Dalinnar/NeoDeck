"""
Who may install a plugin. A plugin is code with full access to this PC, so it
must come from an allowed place and be confirmed by a person sitting at it.
"""
import ctypes
import threading
from urllib.parse import urlsplit

from app.utils.languages import text
from settings import get_settings

_asking = threading.Lock()


def source_allowed(url: str) -> bool:
    """By default only releases of the plugin repository set in the settings."""
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return False
    if get_settings("neodeck", "allow_other_plugin_sources"):
        return True

    repository = get_settings("neodeck", "plugins_repo").strip("/")
    return (parts.scheme == "https"
            and parts.netloc.lower() == "github.com"  # no "user@" or port tricks
            and parts.path.lower().startswith(f"/{repository.lower()}/releases/download/")
            and ".." not in parts.path and "\\" not in url
            and not parts.query and not parts.fragment)


def ask_on_pc(url: str, requested_by: str) -> bool | None:
    """Ask on this PC whether to install. True or False is the answer; None
    means a question is already open."""
    if not _asking.acquire(blocking=False):
        return None
    try:
        message = "\n\n".join((
            text("INSTALL_QUESTION"),
            url.rsplit("/", 1)[-1],
            url,
            f"{text('INSTALL_REQUESTED_BY')} {requested_by}",
            text("INSTALL_WARNING"),
        ))
        return _message_box(text("INSTALL_TITLE"), message)
    finally:
        _asking.release()


def _message_box(title: str, message: str) -> bool:
    yes_no, warning, second_is_default = 0x4, 0x30, 0x100
    foreground, topmost = 0x10000, 0x40000
    answer = ctypes.windll.user32.MessageBoxW(
        None, message, title, yes_no | warning | second_is_default | foreground | topmost)
    return answer == 6  # IDYES
