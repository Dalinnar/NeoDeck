"""
Device pairing: which phones and tablets may use this NeoDeck.

The PC shows a PIN (tray "QR code", or the settings page opened on the PC). A
device that sends it back receives a secret token, kept in a cookie; only a
hash of it is stored here. The PC itself never needs pairing (see security.py).

Pairing is open only after the PC asks for a PIN: it closes when the PIN is
used, after a few minutes, or after too many wrong tries, so PINs can't be
guessed.
"""
import hashlib
import json
import os
import secrets
import threading
import time

from app.utils.logger import log
from settings import CONFIG_DIR

DEVICES_PATH = os.path.join(CONFIG_DIR, "devices.json")
PIN_SECONDS = 300
MAX_ATTEMPTS = 5
_SEEN_EVERY = 3600  # how often "last seen" is written to disk

_lock = threading.RLock()
_pin = None        # {"code", "expires", "attempts"} while pairing is open
_devices = None    # {token hash: device}, loaded on first use


def open_pairing() -> tuple[str, int]:
    """The PIN to show on the PC and the seconds it stays valid. Keeps the
    current one if pairing is already open."""
    global _pin
    with _lock:
        if _pin is None or time.time() >= _pin["expires"]:
            _pin = {"code": f"{secrets.randbelow(10 ** 6):06d}",
                    "expires": time.time() + PIN_SECONDS, "attempts": 0}
        return _pin["code"], int(_pin["expires"] - time.time())


def redeem(code: str, name: str) -> str | None:
    """Pair a device that knows the PIN. Returns its token, or None."""
    global _pin
    with _lock:
        if _pin is None or time.time() >= _pin["expires"]:
            _pin = None
            return None

        if not secrets.compare_digest(str(code).strip().encode(), _pin["code"].encode()):
            _pin["attempts"] += 1
            if _pin["attempts"] >= MAX_ATTEMPTS:
                log.warning("Pairing closed: too many wrong PINs")
                _pin = None
            return None

        _pin = None  # a PIN pairs one device
        token = secrets.token_urlsafe(32)
        now = int(time.time())
        _load()[_hash(token)] = {"id": secrets.token_hex(8), "name": name,
                                 "paired": now, "seen": now}
        _save()
        log.info(f"Paired a new device: {name}")
        return token


def is_paired(token: str | None) -> bool:
    if not token:
        return False
    with _lock:
        device = _load().get(_hash(token))
        if device is None:
            return False
        if time.time() - device["seen"] > _SEEN_EVERY:
            device["seen"] = int(time.time())
            _save()
        return True


def list_devices() -> list[dict]:
    with _lock:
        return sorted((dict(d) for d in _load().values()), key=lambda d: d["paired"])


def remove_device(device_id: str) -> bool:
    with _lock:
        devices = _load()
        for key, device in list(devices.items()):
            if device["id"] == device_id:
                del devices[key]
                _save()
                log.info(f"Removed the paired device: {device['name']}")
                return True
        return False


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _load() -> dict:
    global _devices
    if _devices is None:
        try:
            with open(DEVICES_PATH, "r", encoding="utf-8") as f:
                _devices = json.load(f)
        except FileNotFoundError:
            _devices = {}
        except (OSError, ValueError) as e:
            log.error(f"Could not read the paired devices, pair them again: {e}")
            _devices = {}
    return _devices


def _save():
    os.makedirs(os.path.dirname(DEVICES_PATH), exist_ok=True)
    temporary = f"{DEVICES_PATH}.tmp"
    with open(temporary, "w", encoding="utf-8") as f:
        json.dump(_devices, f, indent=4)
    os.replace(temporary, DEVICES_PATH)  # never leaves a half-written file
