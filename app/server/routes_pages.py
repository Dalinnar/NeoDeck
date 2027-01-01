"""Routes for pages/folders: the deck's page/folder CRUD plus the home
view that renders the first page."""
import json
import os

from flask import Blueprint, current_app, jsonify, render_template, request

from app.buttons.catalogue import core
from app.utils.deck_data import get_temp_scripts
from app.utils.deck_style import STARTED, current_appearance
from app.utils.images import get_image_list
from app.utils.languages import text
from app.utils.logger import log
from app.utils.sanitize import replace_double_quotes

pages_bp = Blueprint("pages", __name__)

DEFAULT_PAGES = {
    "first page": {
        "background": "#3f3f3f",
        "columns": 8,
        "rows": 3,
        "buttons": [],
    }
}


def _pages_path():
    return os.path.join(current_app.BASE_DIR, ".config", "pages.json")


@pages_bp.route("/")
def home():
    context = {
        "image_list": get_image_list(),
        "temp_scripts": get_temp_scripts(),
        "appearance": current_appearance(),
        "started": STARTED,
    }

    pages_path = _pages_path()
    os.makedirs(os.path.dirname(pages_path), exist_ok=True)

    try:
        with open(pages_path, "r") as f:
            pages = json.load(f)

        if not isinstance(pages, dict) or len(pages) == 0:
            pages = DEFAULT_PAGES
            with open(pages_path, "w") as f:
                json.dump(pages, f, indent=4)

    except (FileNotFoundError, json.JSONDecodeError, ValueError):
        pages = DEFAULT_PAGES
        with open(pages_path, "w") as f:
            json.dump(pages, f, indent=4)

    first_key = next(iter(pages))

    context["pages"] = list(pages.keys())
    context["deck_folder"] = pages[first_key]
    context["folder_name"] = str(first_key)
    # texts from the button definitions, overridden by the .lang files
    plugin_texts = getattr(current_app, "button_texts", {})
    context["text"] = {**core.translations(), **plugin_texts, **text()}
    context["commands"] = current_app.commands

    return render_template("index_new.jinja", context=context)


@pages_bp.route("/folder_data/<folder>")
def get_folder_data(folder):
    with open(_pages_path(), "r+") as f:
        pages = json.load(f)
        return jsonify({"success": True, "folder": pages[folder]})


@pages_bp.route("/get_page/<folder_name>", methods=["GET"])
def get_page(folder_name):
    with open(_pages_path(), "r+") as f:
        pages = json.load(f)
        return jsonify(pages[folder_name])


@pages_bp.route("/update_folder_data/<folder_name>", methods=["POST"])
def update_folder_data(folder_name):
    data = request.get_json()
    data = replace_double_quotes(data)

    if data.get("background_img") == "remove_image":
        data["background_img"] = ""

    with open(_pages_path(), "r+") as f:
        pages = json.load(f)
        pages[folder_name] = data

        f.seek(0)
        json.dump(pages, f, indent=4)
        f.truncate()

    return jsonify({
        "success": True,
        "message": "Folder data updated successfully",
        "folder": pages[folder_name],
    })


@pages_bp.route("/create_folder", methods=["POST"])
def create_folder():
    data = request.get_json()
    folder_name = next(iter(data))

    folder_data = data[folder_name]
    folder_data["columns"] = int(folder_data["columns"])
    folder_data["rows"] = int(folder_data["rows"])

    with open(_pages_path(), "r+") as f:
        pages = json.load(f)

    if folder_name in pages:
        log.warning(f"Folder '{folder_name}' already exists")
        return jsonify({"success": False, "message": "Folder already exists"})

    pages[folder_name] = data[folder_name]

    with open(_pages_path(), "w") as f:
        json.dump(pages, f, indent=4)

    return jsonify({"success": True, "message": "Folder created successfully"})


@pages_bp.route("/delete_folder/<folder_name>", methods=["DELETE"])
def delete_folder(folder_name):
    with open(_pages_path(), "r+") as f:
        pages = json.load(f)

        if len(pages) == 1:
            return jsonify({"success": False, "message": "You cannot delete the last folder"})

        if folder_name in pages:
            del pages[folder_name]
            with open(_pages_path(), "w") as f:
                json.dump(pages, f, indent=4)
            return jsonify({"success": True, "message": "Folder deleted successfully"})

        return jsonify({"success": False, "message": "Folder not found"})
