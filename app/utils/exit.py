"""Closing NeoDeck: this process, and on request other running copies."""
import glob
import os
import shutil

import psutil

from settings import BASE_DIR

from .logger import log

_cleanups = []


def on_exit(cleanup):
    """Call `cleanup()` before NeoDeck closes or restarts."""
    _cleanups.append(cleanup)


def _stop_nircmd():
    for process in psutil.process_iter(["name"]):
        if (process.info["name"] or "").lower() == "nircmd.exe":
            process.kill()


def _clear_temp():
    for path in glob.glob(os.path.join(str(BASE_DIR), ".temp", "*")):
        if os.path.isdir(path):
            shutil.rmtree(path, ignore_errors=True)
        else:
            os.remove(path)


def clean_up():
    for step in (*_cleanups, _stop_nircmd, _clear_temp):
        try:
            step()
        except Exception as e:
            log.exception(e, f"Error while closing ({step.__name__})")


def exit_program(code=0):
    """Clean up and end this process, from any thread."""
    log.info("Exiting Neodeck...")
    clean_up()
    os._exit(code)  # the server and tray threads don't end on their own


def stop_other_instances() -> int:
    """End other NeoDecks started from this folder; returns how many."""
    run_script = os.path.normcase(os.path.join(str(BASE_DIR), "run.py"))
    # a virtual environment's python.exe is the parent of the real one
    mine = {os.getpid()} | {parent.pid for parent in psutil.Process().parents()}
    stopped = 0

    for process in psutil.process_iter(["cmdline"]):
        if process.pid in mine:
            continue
        script = next((part for part in (process.info["cmdline"] or [])[1:]
                       if os.path.basename(part).lower() == "run.py"), None)
        if script is None:
            continue
        try:
            path = os.path.abspath(os.path.join(process.cwd(), script))
            if os.path.normcase(path) == run_script:
                process.kill()
                stopped += 1
        except psutil.NoSuchProcess:
            pass
        except psutil.Error as e:
            log.error(f"Could not close NeoDeck (process {process.pid}): {e}")

    return stopped
