"""Live information the open deck polls: button states and the page that
matches the focused application."""
import json
import os

from flask import Blueprint, current_app, jsonify, request

from app.buttons.states import read_states
from app.utils.deck_style import STARTED, current_appearance
from app.utils.focused_app import get_focused_app, list_open_apps

deck_bp = Blueprint("deck", __name__)


def _find_app_page():
    """Name of the first page assigned to the focused app, or None."""
    try:
        with open(os.path.join(current_app.BASE_DIR, ".config", "pages.json"), "r") as f:
            pages = json.load(f)
    except (OSError, ValueError):
        return None

    assigned = {
        name: [app.lower() for app in page.get("apps", [])]
        for name, page in pages.items()
        if page.get("apps")
    }
    if not assigned:
        return None

    focused = get_focused_app()
    return next((name for name, apps in assigned.items() if focused in apps), None)


@deck_bp.route("/deck/state", methods=["POST"])
def deck_state():
    data = request.get_json(silent=True) or {}
    commands = [c for c in data.get("commands", []) if isinstance(c, str)]
    return jsonify({
        "states": read_states(commands),
        "app_page": _find_app_page(),
        "appearance": current_appearance(),
        "started": STARTED,
    })


@deck_bp.route("/deck/apps", methods=["GET"])
def deck_apps():
    return jsonify(list_open_apps())
