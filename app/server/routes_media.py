"""The "now playing" tile: what is playing, its picture and its controls."""
from flask import Blueprint, Response, abort, jsonify, request

from app.utils import media_session

media_bp = Blueprint("media", __name__)


@media_bp.route("/media/now", methods=["GET"])
def media_now():
    return jsonify(media_session.now_playing())


@media_bp.route("/media/art/<key>", methods=["GET"])
def media_art(key):
    data = media_session.picture(key)
    if data is None:
        abort(404)
    kind = "image/png" if data.startswith(b"\x89PNG") else "image/jpeg"
    return Response(data, mimetype=kind, headers={"Cache-Control": "private, max-age=3600"})


@media_bp.route("/media/control", methods=["POST"])
def media_control():
    data = request.get_json(silent=True) or {}
    action, position = data.get("action"), data.get("position", 0)
    if action not in ("playpause", "next", "previous", "seek") or not isinstance(position, (int, float)):
        return jsonify({"success": False}), 400
    return jsonify({"success": media_session.control(action, position)})
