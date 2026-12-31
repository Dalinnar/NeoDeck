# updater.py
"""Installs the latest NeoDeck release over this folder.

Runs with the system's Python, so it only uses the standard library.

Nothing is installed until the whole release has been downloaded, checked and
unpacked. Files being replaced are moved to .update/backup, and listed in
.update/journal.json: a failed update is undone at once, and
`updater.py --rollback` brings the previous version back later.
"""
import argparse
import ctypes
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import traceback
import urllib.request
import zipfile
from datetime import datetime

DEFAULT_REPO = "Dalinnar/NeoDeck"
# the user's own data: an update never touches these
PRESERVE = {".config", ".logs", ".update", ".venv", "plugin_data", "plugins"}
# folders holding only NeoDeck's code: files a release no longer has are removed
OWNED = ("app", "templates")
REQUIRED = ("run.py", "version.txt")  # anything without these isn't NeoDeck


class UpdateError(Exception):
    """A reason to give the user."""


def log(msg, base_dir, level="INFO"):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_msg = f"[{timestamp}] [{level}] {msg}"
    print(log_msg)

    try:
        with open(os.path.join(base_dir, "updater.log"), "a", encoding="utf-8") as f:
            f.write(log_msg + "\n")
    except Exception as e:
        print(f"[ERROR] Could not write to log file: {e}")


def read_settings(base_dir) -> dict:
    """The user's changed NeoDeck settings."""
    try:
        with open(os.path.join(base_dir, ".config", "settings.json"), encoding="utf-8") as f:
            return json.load(f).get("neodeck", {})
    except Exception:
        return {}


def read_version(base_dir) -> str:
    try:
        with open(os.path.join(base_dir, "version.txt"), encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return "unknown"


# =========================
# WAITING FOR NEODECK TO CLOSE
# =========================

SYNCHRONIZE = 0x00100000


def _kernel32():
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.OpenProcess.restype = ctypes.c_void_p
    kernel32.OpenMutexW.restype = ctypes.c_void_p
    kernel32.WaitForSingleObject.argtypes = (ctypes.c_void_p, ctypes.c_uint32)
    kernel32.CloseHandle.argtypes = (ctypes.c_void_p,)
    return kernel32


def wait_for_process(pid, seconds=60):
    """Wait until the process that started the update has closed its files."""
    kernel32 = _kernel32()
    handle = kernel32.OpenProcess(SYNCHRONIZE, False, pid)
    if not handle:
        return  # already gone
    try:
        if kernel32.WaitForSingleObject(handle, seconds * 1000) != 0:
            raise UpdateError("The NeoDeck launcher did not close.")
    finally:
        kernel32.CloseHandle(handle)


def app_is_running() -> bool:
    kernel32 = _kernel32()
    handle = kernel32.OpenMutexW(SYNCHRONIZE, False, "Local\\NeoDeckApp")
    if handle:
        kernel32.CloseHandle(handle)
        return True
    return ctypes.get_last_error() == 5  # access denied: it runs as administrator


def wait_for_app(seconds=30):
    end = time.monotonic() + seconds
    while app_is_running():
        if time.monotonic() >= end:
            raise UpdateError("NeoDeck is still running. Close it and try again.")
        time.sleep(0.5)


# =========================
# DOWNLOAD
# =========================

def request(url):
    return urllib.request.Request(
        url,
        headers={
            "User-Agent": "NeoDeck-Updater",
            "Accept": "application/vnd.github+json",
        },
    )


def get_release(base_dir):
    """(version, asset) of the latest release of the configured repository."""
    repo = read_settings(base_dir).get("update_repo") or DEFAULT_REPO
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo):
        raise UpdateError(f"The update repository setting is not 'owner/name': {repo}")

    log(f"Fetching the latest release of {repo}...", base_dir)
    url = f"https://api.github.com/repos/{repo}/releases/latest"
    with urllib.request.urlopen(request(url), timeout=30) as r:
        release = json.load(r)

    version = release["tag_name"].lstrip("v")
    for asset in release["assets"]:
        if asset["name"].endswith(".zip"):
            log(f"Found release v{version} (asset: {asset['name']})", base_dir)
            return version, asset
    raise UpdateError(f"Release v{version} has no zip file.")


def download(asset, destination, base_dir):
    """Download the asset and check it arrived whole and unchanged."""
    digest = hashlib.sha256()
    size = 0
    with urllib.request.urlopen(request(asset["browser_download_url"]), timeout=60) as source, \
            open(destination, "wb") as target:
        while chunk := source.read(1024 * 1024):
            target.write(chunk)
            digest.update(chunk)
            size += len(chunk)

    if asset.get("size") not in (None, size):
        raise UpdateError(f"The download is incomplete ({size} of {asset['size']} bytes).")

    expected = asset.get("digest") or ""  # "sha256:…", published by GitHub
    if expected.startswith("sha256:"):
        if digest.hexdigest() != expected[7:].lower():
            raise UpdateError("The download does not match the checksum GitHub published.")
        log("Checksum verified", base_dir)
    else:
        log("GitHub published no checksum for this file; only its size was checked", base_dir, "WARNING")


def unpack(zip_path, staging):
    """Unpack the release into `staging`; returns its files as 'a/b' paths."""
    with zipfile.ZipFile(zip_path) as archive:
        names = [n for n in archive.namelist() if not n.endswith("/")]
        if not names:
            raise UpdateError("The release is empty.")

        # releases hold everything in one folder
        top = names[0].split("/")[0] + "/"
        root = top if all(n.startswith(top) for n in names) else ""

        files = []
        for name in names:
            relative = name[len(root):]
            parts = relative.split("/")
            if any(p in ("", ".", "..") or ":" in p or "\\" in p for p in parts):
                raise UpdateError(f"The release has an unsafe file name: {name}")
            if parts[0].lower() in PRESERVE:
                continue
            target = os.path.join(staging, *parts)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with archive.open(name) as source, open(target, "wb") as out:
                shutil.copyfileobj(source, out)  # also checks the file's CRC
            files.append(relative)

    missing = [name for name in REQUIRED if name not in files]
    if missing:
        raise UpdateError(f"This is not a NeoDeck release: {', '.join(missing)} is missing.")
    return files


# =========================
# INSTALL AND UNDO
# =========================

def _paths(base_dir):
    update = os.path.join(base_dir, ".update")
    return update, os.path.join(update, "backup"), os.path.join(update, "journal.json")


def read_journal(base_dir):
    try:
        with open(_paths(base_dir)[2], encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _save_journal(base_dir, journal):
    path = _paths(base_dir)[2]
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(journal, f)
    os.replace(path + ".tmp", path)


def _retry(action, *args, attempts=20):
    """Antivirus programs and closing processes hold files for a moment."""
    for attempt in range(attempts):
        try:
            return action(*args)
        except PermissionError:
            if attempt == attempts - 1:
                raise
            time.sleep(0.5)


def _move(source, target):
    os.makedirs(os.path.dirname(target), exist_ok=True)
    _retry(os.replace, source, target)


def _obsolete(base_dir, files):
    """Files in NeoDeck's code folders that the new release doesn't have."""
    keep = {name.lower() for name in files}
    for owned in OWNED:
        if not any(name.startswith(owned + "/") for name in keep):
            continue  # the release says nothing about this folder
        for folder, folders, names in os.walk(os.path.join(base_dir, owned)):
            folders[:] = [f for f in folders if f != "__pycache__"]
            for name in names:
                relative = os.path.relpath(os.path.join(folder, name), base_dir).replace(os.sep, "/")
                if relative.lower() not in keep:
                    yield relative


def install(base_dir, staging, files, version):
    """Replace NeoDeck's files with the staged ones, or change nothing."""
    update, backup, _ = _paths(base_dir)
    shutil.rmtree(backup, ignore_errors=True)
    os.makedirs(backup, exist_ok=True)
    journal = {"state": "installing", "from": read_version(base_dir), "to": version,
               "added": [], "replaced": [], "removed": []}

    def note(kind, relative):
        journal[kind].append(relative)
        _save_journal(base_dir, journal)  # before touching the file

    try:
        for relative in files:
            target = os.path.join(base_dir, relative)
            if os.path.exists(target):
                note("replaced", relative)
                _move(target, os.path.join(backup, relative))
            else:
                note("added", relative)
            _move(os.path.join(staging, relative), target)

        for relative in list(_obsolete(base_dir, files)):
            note("removed", relative)
            _move(os.path.join(base_dir, relative), os.path.join(backup, relative))
            log(f"[REMOVED] {relative}", base_dir)

        # the tag is what the launcher compares against
        with open(os.path.join(base_dir, "version.txt"), "w", encoding="utf-8") as f:
            f.write(version)
    except BaseException:
        log("Installing failed; putting the previous files back", base_dir, "ERROR")
        restore(base_dir, journal)
        raise

    journal["state"] = "installed"
    _save_journal(base_dir, journal)


def restore(base_dir, journal):
    """Undo what `journal` says was changed."""
    backup = _paths(base_dir)[1]
    failed = []

    for relative in journal["added"]:
        try:
            target = os.path.join(base_dir, relative)
            if os.path.exists(target):
                _retry(os.remove, target)
        except OSError as e:
            failed.append(f"{relative}: {e}")

    for relative in journal["replaced"] + journal["removed"]:
        saved = os.path.join(backup, relative)
        try:
            # no saved copy: the file was never moved, so it is still the old one
            if os.path.exists(saved):
                _move(saved, os.path.join(base_dir, relative))
        except OSError as e:
            failed.append(f"{relative}: {e}")

    if failed:
        for line in failed:
            log(f"Could not restore {line}", base_dir, "ERROR")
        raise UpdateError("Some files could not be restored; see updater.log. "
                          "Reinstall NeoDeck from the releases page.")

    journal["state"] = "restored"
    _save_journal(base_dir, journal)


def rollback(base_dir):
    journal = read_journal(base_dir)
    if not journal or journal["state"] == "restored":
        raise UpdateError("There is no previous version to go back to.")
    log(f"Going back from {journal['to']} to {journal['from']}", base_dir)
    restore(base_dir, journal)
    log(f"Version {journal['from']} is back", base_dir)


def update(base_dir):
    if os.path.exists(os.path.join(base_dir, ".git")):
        raise UpdateError("This folder is a git checkout; update it with git.")

    journal = read_journal(base_dir)
    if journal and journal["state"] == "installing":
        log("The last update was interrupted; undoing it first", base_dir, "WARNING")
        restore(base_dir, journal)

    version, asset = get_release(base_dir)

    work = _paths(base_dir)[0]
    staging = os.path.join(work, "new")
    shutil.rmtree(staging, ignore_errors=True)
    os.makedirs(staging, exist_ok=True)
    zip_path = os.path.join(work, "release.zip")

    try:
        log(f"Downloading {asset['name']}...", base_dir)
        download(asset, zip_path, base_dir)
        log("Unpacking...", base_dir)
        files = unpack(zip_path, staging)
        log(f"Installing {len(files)} files...", base_dir)
        install(base_dir, staging, files, version)
        log(f"Version updated to: {version}", base_dir)
    finally:
        shutil.rmtree(staging, ignore_errors=True)
        if os.path.exists(zip_path):
            os.remove(zip_path)


# =========================
# MAIN
# =========================

def relaunch(base_dir):
    """Start NeoDeck again, without checking for updates this time."""
    console = "Console" if read_settings(base_dir).get("show_console") else ""
    launcher_exe = os.path.join(base_dir, f"NeodeckLauncher{console}.exe")
    launcher_py = os.path.join(base_dir, "launcher.py")

    if os.path.exists(launcher_exe):
        command = [launcher_exe]
    elif os.path.exists(launcher_py):
        command = [sys.executable, launcher_py]
    else:
        log("NeodeckLauncher.exe or launcher.py not found!", base_dir, "ERROR")
        return
    subprocess.Popen([*command, "--skip_update"], cwd=base_dir)


def show_error(message):
    ctypes.windll.user32.MessageBoxW(None, message, "NeoDeck update", 0x10 | 0x40000)


def main(argv=None, base_dir=None):
    parser = argparse.ArgumentParser(description="NeoDeck updater")
    parser.add_argument("--rollback", action="store_true", help="go back to the previous version")
    parser.add_argument("--wait-pid", type=int, help="wait for this process to end first")
    args = parser.parse_args(argv)
    base_dir = base_dir or os.path.dirname(os.path.abspath(__file__))

    log("=" * 60, base_dir)
    log(f"NeoDeck Updater Started in {base_dir}", base_dir)

    try:
        if args.wait_pid:
            wait_for_process(args.wait_pid)
        wait_for_app()
        if args.rollback:
            rollback(base_dir)
        else:
            update(base_dir)
    except Exception as e:
        log(f"{type(e).__name__}: {e}", base_dir, "ERROR")
        log(traceback.format_exc(), base_dir, "ERROR")
        what = "Going back" if args.rollback else "The update"
        show_error(f"{what} failed.\n\n{e}\n\nNeoDeck version: {read_version(base_dir)}\n"
                   "Details are in updater.log.")
        relaunch(base_dir)
        return 1

    relaunch(base_dir)
    log("Done", base_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
