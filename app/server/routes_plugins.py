"""Routes for browsing, installing, updating and uninstalling plugins."""
from urllib import parse

from flask import Blueprint, current_app, jsonify, render_template, request

from app.utils.languages import text
from app.utils.logger import log
from app.utils.plugins.install_guard import ask_on_pc, source_allowed
from app.utils.plugins.load_plugins import uninstall_plugin, update_plugin

from .security import is_this_pc

plugins_bp = Blueprint("plugins", __name__)


def _fully_decode_url(url):
    prev = None
    while prev != url:
        prev = url
        url = parse.unquote(url)
    return url


@plugins_bp.route("/plugins")
def plugins_page():
    return render_template("plugins.jinja", context={})


@plugins_bp.route("/plugin/<plugin_name>")
def plugin_solo(plugin_name):
    context = {
        "plugin_name": plugin_name,
        "plugin_version": current_app.plugins["installed"].get(plugin_name, "unknown"),
    }
    return render_template("plugin_solo.jinja", context=context)


@plugins_bp.route("/download_mod", methods=["POST"])
def download_mod():
    """Download and install/update a plugin from a .deck file URL, after it is
    confirmed on this PC."""
    link = (request.get_json(silent=True) or {}).get("link")

    if not link or not isinstance(link, str):
        return jsonify({"status": "error", "message": "No link provided"}), 400

    decoded_link = _fully_decode_url(link)
    log.info(f"Received download request for: {decoded_link}")

    if not decoded_link.endswith(".deck"):
        return jsonify({"status": "error", "message": "URL must point to a .deck file"}), 400

    if not source_allowed(decoded_link):
        log.warning(f"Refused a plugin from a source that isn't allowed: {decoded_link}")
        return jsonify({"status": "error", "message": text("INSTALL_BAD_SOURCE")}), 403

    requested_by = text("INSTALL_THIS_PC") if is_this_pc() else request.remote_addr
    answer = ask_on_pc(decoded_link, requested_by)
    if answer is None:
        return jsonify({"status": "error", "message": text("INSTALL_BUSY")}), 409
    if not answer:
        log.info("The installation was declined on the PC")
        return jsonify({"status": "error", "message": text("INSTALL_DECLINED")}), 403

    result = update_plugin(decoded_link)
    log.info(f"update_plugin result: {result}")

    if result["success"]:
        return jsonify({
            "status": "success",
            "message": result["message"],
            "plugin_name": result["plugin_name"],
            "version": result["version"],
            "old_version": result.get("old_version"),
        }), 200

    return jsonify({
        "status": "error",
        "message": result["message"],
        "plugin_name": result.get("plugin_name", "unknown"),
    }), 400


@plugins_bp.route("/plugin/<plugin_name>/uninstall", methods=["POST"])
def uninstall_plugin_route(plugin_name):
    try:
        result = uninstall_plugin(plugin_name)

        if result["success"]:
            return jsonify({
                "status": "success",
                "message": result["message"],
                "plugin_name": result["plugin_name"],
            }), 200

        return jsonify({
            "status": "error",
            "message": result["message"],
            "plugin_name": result.get("plugin_name", plugin_name),
        }), 400

    except Exception as e:
        log.exception(f"Failed uninstalling plugin {plugin_name}")
        return jsonify({
            "status": "error",
            "message": str(e),
            "plugin_name": plugin_name,
        }), 500
