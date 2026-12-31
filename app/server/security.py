"""
Access control and request logging for the NeoDeck server: who may use it, the
request logger, and the global error handler. Isolated here so create_app()
doesn't need to know the details of any single hook — it just calls
register_security_hooks(app).

A request must pass, in order:

1. the local network guard;
2. a Host that names this PC, so a website can't point its own domain here;
3. for anything that changes something, no Origin of another website;
4. pairing (see pairing.py), unless it comes from this PC.

Note: this reads settings fresh via get_settings() on every request instead of
a module-level snapshot, so changes apply immediately.
"""
import ipaddress
import socket
import time
from urllib.parse import urlsplit

import psutil
from flask import jsonify, redirect, request

from app.utils.get_local_ip import get_local_ip
from app.utils.logger import log
from settings import get_settings

from . import pairing

DEVICE_COOKIE = "neodeck_device"
# what an unpaired device may load: the pairing page and what it shows
_OPEN_PATHS = ("/pair", "/favicon.ico")
_OPEN_ENDPOINTS = ("static",)  # NeoDeck's own scripts, styles and pictures
_SAFE_METHODS = ("GET", "HEAD", "OPTIONS")
_HOME_SUFFIXES = ("local", "lan", "home", "home.arpa")  # not public domains

_own = (0.0, frozenset())  # (read at, this PC's addresses)


def _own_addresses() -> frozenset:
    global _own
    read_at, addresses = _own
    if time.monotonic() - read_at > 15:
        addresses = frozenset(
            entry.address.split("%")[0]
            for entries in psutil.net_if_addrs().values() for entry in entries
            if entry.family in (socket.AF_INET, socket.AF_INET6))
        _own = (time.monotonic(), addresses)
    return addresses


_lan = (0.0, "127.0.0.1")  # (read at, address on the local network)


def _current_local_ip() -> str:
    global _lan
    read_at, address = _lan
    if time.monotonic() - read_at > 15:
        address = get_local_ip()
        _lan = (time.monotonic(), address)
    return address


def _address(text: str):
    address = ipaddress.ip_address(text.split("%")[0])
    return getattr(address, "ipv4_mapped", None) or address


def is_this_pc() -> bool:
    """Whether the current request comes from the PC NeoDeck runs on."""
    address = _address(request.remote_addr)
    return address.is_loopback or str(address) in _own_addresses()


def _in_local_network(local_ip: str | None) -> bool:
    remote_ip = _address(request.remote_addr)
    neodeck_settings = get_settings("neodeck")
    netmask = neodeck_settings.get("netmask", 16)
    local_ip = local_ip or _current_local_ip()
    if remote_ip in ipaddress.ip_network(f"{local_ip}/{netmask}", strict=False):
        return True

    for network_str in neodeck_settings.get("allowed_networks", []):
        try:
            if remote_ip in ipaddress.ip_network(network_str, strict=False):
                return True
        except ValueError:
            pass
    return False


def _host_names_this_pc() -> bool:
    name = (urlsplit(f"//{request.host}").hostname or "").rstrip(".")
    try:
        ipaddress.ip_address(name)
        return True  # an address can't be re-pointed by a website
    except ValueError:
        pass
    computer = socket.gethostname().lower()
    return name in ("localhost", computer) or any(
        name == f"{computer}.{suffix}" for suffix in _HOME_SUFFIXES)


def _from_another_website() -> bool:
    origin = request.headers.get("Origin")
    return origin is not None and urlsplit(origin).netloc.lower() != request.host.lower()


def is_authorized() -> bool:
    """Whether the current request may use NeoDeck without pairing first."""
    return (is_this_pc()
            or not get_settings("neodeck", "require_pairing")
            or pairing.is_paired(request.cookies.get(DEVICE_COOKIE)))


def refusal(local_ip: str | None, changes_something: bool) -> str | None:
    """Why the current request may not come in at all, before pairing."""
    if not (is_this_pc() or _in_local_network(local_ip)):
        return "Access denied: IP not in local network"
    if not _host_names_this_pc():
        return "Access denied: open NeoDeck by this PC's IP address or name"
    if changes_something and _from_another_website():
        return "Access denied: request from another website"
    return None


def register_security_hooks(app, local_ip=None):
    """`local_ip` fixes the local network; by default it follows the PC."""
    app.config["LOCAL_IP"] = local_ip

    @app.before_request
    def check_access():
        reason = refusal(local_ip, request.method not in _SAFE_METHODS)
        if reason:
            log.warning(f"{reason} ({request.remote_addr} {request.method} {request.path})")
            return jsonify({"success": False, "message": reason}), 403

        if request.path in _OPEN_PATHS or request.endpoint in _OPEN_ENDPOINTS:
            return None
        if is_authorized():
            return None

        # a person opening a page is sent to pair; scripts get an error
        if request.method == "GET" and "text/html" in request.headers.get("Accept", ""):
            return redirect("/pair")
        return jsonify({"success": False, "pair": True,
                        "message": "This device is not paired"}), 401

    @app.after_request
    def after_request(response):
        if request.path not in ("/monitors", "/deck/state"):
            log.httprequest(request, response)
        return response

    @app.errorhandler(Exception)
    def handle_exception(e):
        if request.url:
            log.warning(f"An error occurred while handling a request to {request.url}")
        log.exception(e, "An error occurred during a request")
        if not get_settings("neodeck").get("flask_debug"):
            response = jsonify({"success": False, "message": str(e)})
            response.status_code = 500
            return response
