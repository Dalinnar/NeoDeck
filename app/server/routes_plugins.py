"""Routes for browsing, installing, updating and uninstalling plugins."""
from urllib import parse

from flask import Blueprint, current_app, jsonify, render_template, request

from app.utils.logger import log
from app.utils.plugins.load_plugins import uninstall_plugin, update_plugin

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


@plugins_bp.route("/download_mod", methods=["GET", "POST"])
def download_mod():
    """Download and install/update a plugin from a .deck file URL."""
    link = request.args.get("link")

    if not link:
        return jsonify({"error": "No link provided"}), 400

    try:
        decoded_link = _fully_decode_url(link)
    except Exception as e:
        return jsonify({"error": f"Invalid link format: {str(e)}"}), 400

    log.info(f"Received download request for: {decoded_link}")

    if not isinstance(decoded_link, str) or not decoded_link.startswith(("http://", "https://")):
        return jsonify({"error": "Invalid URL format"}), 400

    if not decoded_link.endswith(".deck"):
        return jsonify({"error": "URL must point to a .deck file"}), 400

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
