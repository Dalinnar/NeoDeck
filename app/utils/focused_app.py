"""
Which application has the focus on this PC, used to switch deck pages
automatically. Apps are identified by lowercase executable name, such as
"obs64.exe". Microsoft Store apps all report "applicationframehost.exe".
"""
import psutil
import win32gui
import win32process


def _process_name(hwnd):
    try:
        _, pid = win32process.GetWindowThreadProcessId(hwnd)
        return psutil.Process(pid).name().lower() if pid > 0 else None
    except (psutil.Error, OSError, ValueError, win32gui.error):
        return None


def get_focused_app() -> str | None:
    hwnd = win32gui.GetForegroundWindow()
    return _process_name(hwnd) if hwnd else None


def list_open_apps() -> list[str]:
    """Executables that currently own a visible, titled window."""
    apps = set()

    def collect(hwnd, _):
        if win32gui.IsWindowVisible(hwnd) and win32gui.GetWindowText(hwnd):
            name = _process_name(hwnd)
            if name:
                apps.add(name)
        return True

    win32gui.EnumWindows(collect, None)
    return sorted(apps)
