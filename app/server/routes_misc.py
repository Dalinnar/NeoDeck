"""Miscellaneous API endpoints that don't fit any other blueprint:
monitor usage, the generic /api/<value> endpoint, and the free-form
/data/<action> command bridge used by buttons."""
import psutil
from flask import Blueprint, jsonify, request
from flask.wrappers import Response

from app.buttons.commands import get_monitors, process_command
from app.buttons.registry import find_options
from app.utils.deck_data import load_deck_folders
from app.utils.gpu_stats import list_gpus
from app.utils.logger import log

misc_bp = Blueprint("misc", __name__)


@misc_bp.route("/monitors", methods=["POST"])
def usage():
    return get_monitors(request.get_json()["track"])


@misc_bp.route("/api/options")
def input_options():
    """Options of a dynamic select declared with the button registry."""
    options = find_options(request.args.get("command", ""), request.args.get("input", ""))
    if options is None:
        return jsonify({"success": False, "message": "Unknown input"}), 404
    return jsonify(options)


@misc_bp.route("/api/<value>")
def api(value):
    value_map = {
        "disks": lambda: [p.device[0] for p in psutil.disk_partitions()],
        "deck_folders": load_deck_folders,
        "gpus": list_gpus,
    }
    return jsonify(value_map[value]())


@misc_bp.route("/api/list_mic_src", methods=["GET"])
def list_mic_src():
    from app.buttons.audio.volume import list_microphones

    mics = list_microphones()
    options = {
        m["id"]: f'{m["name"]}{" (Default)" if m["is_default"] else ""}'
        for m in mics
        if m.get("id")
    }
    return jsonify(options)


@misc_bp.route("/retrive_audio_sessions", methods=["GET"])
def retrive_audio_sessions():
    from app.buttons.audio.volume import generate_audio_mixer_folder, get_audio_sessions

    sessions = get_audio_sessions()
    folder = generate_audio_mixer_folder(sessions)
    return jsonify(folder)


@misc_bp.route("/data/<action>", methods=["POST", "GET"])
def data_route(action):
    try:
        if request.method == "POST":
            message = request.get_json().get("message", "")
        else:
            message = request.headers.get("X-Message", "")

        if action == "send":
            result = process_command(message, command_type="command")
        elif action == "get":
            result = process_command(message, command_type="get")
        else:
            return jsonify({"success": False, "message": f"Unknown action: {action}"}), 400

    except Exception as e:
        log.exception(e, "An error occurred while handling a data request")
        return jsonify({"success": False, "message": str(e)})

    if result is False:
        return jsonify({"success": False})
    if isinstance(result, Response):
        log.info("sending response from route")
        return result
    if isinstance(result, dict):
        log.info("sending response from route")
        return jsonify(result)

    return jsonify({"success": True, "data": result})
