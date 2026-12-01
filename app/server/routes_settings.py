"""Routes for reading/saving app settings and restarting the app."""
from flask import Blueprint, jsonify, render_template, request

from app.tray import restart_program
from app.utils.dict_merge import deep_merge
from app.utils.languages import text
from settings import get_default_settings, get_schema, get_settings, save_settings

from .security import is_this_pc

settings_bp = Blueprint("settings_bp", __name__)

# settings that decide who may do what: only the PC can change them
PC_ONLY = (
    "require_pairing", "allowed_networks", "netmask", "ip", "server",
    "plugins_repo", "allow_other_plugin_sources", "update_repo", "use_root_plugins",
    "app_admin", "flask_debug", "flask_reloader", "flask_secret_key",
)


@settings_bp.route("/settings", methods=["GET", "POST"])
def settings_page():
    context = {
        "text": text(),
        "schema": get_schema(),
        "settings": get_settings(),
    }
    return render_template("settings.jinja", context=context)


@settings_bp.route("/save_settings", methods=["POST"])
def save_settings_view():
    data = request.get_json()
    if not data:
        return jsonify({"success": False, "message": "No data provided"}), 400

    if not is_this_pc():
        wanted, current = data.get("neodeck") or {}, get_settings("neodeck")
        refused = [key for key in PC_ONLY if key in wanted and wanted[key] != current.get(key)]
        if refused:
            labels = ", ".join(text(f"label__{key}") for key in refused)
            message = f"{text('SETTINGS_PC_ONLY')} {labels}"
            return jsonify({"success": False, "message": message}), 403

    new_merge = deep_merge(deep_merge(get_default_settings(), get_settings()), data)
    save_settings(new_merge)
    return jsonify({"success": True})


@settings_bp.route("/restart_app", methods=["POST"])
def restart_app():
    restart_program(True)
    return None
