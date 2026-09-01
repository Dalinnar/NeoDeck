"""
Owns the single hidden Tk root window that the tray UI (QR popup, port
prompt) and the server's file/folder pickers need in order to spawn
Toplevel windows.

The old app/tray.py started this thread as a *side effect of being
imported* (`threading.Thread(target=start_tk, daemon=True).start()` sat
at module scope), and other modules imported the `tk_root` variable
directly — e.g. `from app.tray import tk_root` in the old server.py.
That binds the name to whatever value it had at import time, which is
almost always `None`, since the Tk thread hasn't finished starting yet —
and it never sees the later update, because a variable import is a
one-time value copy, not a live reference. In practice this meant the
"select file/folder" dialogs in server.py were working against a
permanently-`None` tk_root.

get_tk_root() fixes both problems: it's a function (always current, no
stale copies) and it waits briefly for the root window to actually be
ready before handing it back.
"""
import threading
import tkinter as tk

from app.utils.logger import log

_tk_root = None
_ready = threading.Event()
_started = False
_lock = threading.Lock()


def _run_tk():
    global _tk_root
    _tk_root = tk.Tk()
    _tk_root.withdraw()
    _ready.set()
    _tk_root.mainloop()


def start_tk_thread():
    """Start the hidden Tk root thread. Safe to call more than once —
    only the first call actually starts anything. Call this explicitly
    from application startup (see run.py) instead of relying on import
    side effects."""
    global _started
    with _lock:
        if _started:
            return
        _started = True
        threading.Thread(target=_run_tk, daemon=True).start()


def get_tk_root(timeout=5):
    """Return the shared Tk root, starting the thread on first use and
    waiting for it to become ready. Returns None (instead of a stale
    reference) if it never became ready in time."""
    start_tk_thread()
    if not _ready.wait(timeout=timeout):
        log.debug("Tk root was not ready in time; dialogs relying on it may not work")
        return None
    return _tk_root
