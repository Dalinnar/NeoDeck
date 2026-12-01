"""Pairing a device (for the device), and managing paired devices (only from
this PC)."""
import base64
from functools import wraps
from io import BytesIO

from flask import Blueprint, jsonify, redirect, render_template, request

from app.tray.qr import generate_qr_code, pairing_url
from app.utils.languages import text

from . import pairing
from .security import DEVICE_COOKIE, is_authorized, is_this_pc

pairing_bp = Blueprint("pairing", __name__)

_TEN_YEARS = 10 * 365 * 24 * 3600


def _device_name() -> str:
    agent = request.headers.get("User-Agent", "")
    kind = next((name for name in ("iPhone", "iPad", "Android", "Windows", "Macintosh", "Linux")
                 if name in agent), "Device")
    return f"{kind} ({request.remote_addr})"


def this_pc_only(view):
    @wraps(view)
    def guarded(*args, **kwargs):
        if not is_this_pc():
            return jsonify({"success": False, "message": "Only possible on the PC"}), 403
        return view(*args, **kwargs)

    return guarded


@pairing_bp.route("/pair", methods=["GET"])
def pair_page():
    if is_authorized():
        return redirect("/")
    return render_template("pair.jinja", text=text())


@pairing_bp.route("/pair", methods=["POST"])
def pair():
    data = request.get_json(silent=True) or {}
    token = pairing.redeem(data.get("pin", ""), _device_name())
    if token is None:
        return jsonify({"success": False}), 401

    response = jsonify({"success": True})
    response.set_cookie(DEVICE_COOKIE, token, max_age=_TEN_YEARS, httponly=True, samesite="Lax")
    return response


@pairing_bp.route("/pairing/devices", methods=["GET"])
@this_pc_only
def devices():
    return jsonify({"success": True, "devices": pairing.list_devices()})


@pairing_bp.route("/pairing/devices/<device_id>", methods=["DELETE"])
@this_pc_only
def remove(device_id):
    return jsonify({"success": pairing.remove_device(device_id)})


@pairing_bp.route("/pairing/pin", methods=["POST"])
@this_pc_only
def new_pin():
    pin, seconds = pairing.open_pairing()
    url = pairing_url(pin)
    picture = BytesIO()
    generate_qr_code(url).save(picture, format="PNG")
    return jsonify({
        "success": True, "pin": pin, "seconds": seconds, "url": url,
        "qr": "data:image/png;base64," + base64.b64encode(picture.getvalue()).decode(),
    })
