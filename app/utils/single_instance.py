"""Only one NeoDeck at a time: a named Windows mutex, held until the process ends."""
import ctypes
import time
from ctypes import wintypes

MUTEX_NAME = "Local\\NeoDeckApp"
_ERROR_ACCESS_DENIED = 5  # it exists, and belongs to an elevated NeoDeck
_ERROR_ALREADY_EXISTS = 183

_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
_kernel32.CreateMutexW.restype = wintypes.HANDLE
_kernel32.CreateMutexW.argtypes = (wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR)
_kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)

_handle = None


def claim(wait=5.0, name=MUTEX_NAME) -> bool:
    """Become the only running NeoDeck. False if another one is running.

    Waits a little first, so a restart can start while the old one closes.
    """
    global _handle
    if _handle:
        return True

    deadline = time.monotonic() + wait
    while True:
        handle = _kernel32.CreateMutexW(None, False, name)
        error = ctypes.get_last_error()
        if handle and error != _ERROR_ALREADY_EXISTS:
            _handle = handle
            return True
        if handle:
            _kernel32.CloseHandle(handle)
        elif error != _ERROR_ACCESS_DENIED:
            return True  # can't tell: don't keep NeoDeck from starting
        if time.monotonic() >= deadline:
            return False
        time.sleep(0.25)
