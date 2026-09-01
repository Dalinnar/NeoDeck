"""Routes for file I/O: uploads, deletions, static/temp file serving, and
the native file/folder picker dialogs."""
import os
import re

from flask import Blueprint, current_app, jsonify, make_response, request, send_file, send_from_directory

from app.utils.languages import text
from app.utils.logger import log

from .dialogs import select_file, select_folder

files_bp = Blueprint("files", __name__)


@files_bp.route("/upload_file", methods=["POST"])
def upload_file():
    if "file" not in request.files:
        log.error("No files were found in the request.")
        return jsonify({"success": False, "message": text("no_files_found_error")})

    uploaded_file = request.files["file"]

    file_name = re.sub(r"[^\w\-_\.]", "_", os.path.splitext(uploaded_file.filename)[0]).lower()

    save_dir = ".config/user_uploads"
    os.makedirs(save_dir, exist_ok=True)

    save_path = os.path.join(save_dir, f"{file_name}{os.path.splitext(uploaded_file.filename)[1]}")
    uploaded_file.save(save_path)

    log.success(f"File '{uploaded_file.filename}' uploaded successfully as '{file_name}'")
    return jsonify({
        "success": True,
        "message": text("downloaded_successfully"),
        "file_path": save_path,
        "file_name": file_name,
    })


@files_bp.route("/delete_file", methods=["POST"])
def delete_file():
    data = request.get_json()
    file_path = data.get("file_path")

    full_path = os.path.join(current_app.BASE_DIR, file_path)

    if not os.path.exists(full_path) or not os.path.isfile(full_path) or \
       os.path.splitext(full_path)[1].lower() not in [".png", ".webp", ".jpg", ".jpeg", ".gif", ".bmp"]:
        return jsonify({"success": False, "message": text("file_not_found_error")})

    os.remove(full_path)
    log.info(f"File '{full_path}' deleted successfully.")
    return jsonify({"success": True, "message": text("file_deleted_successfully")})


@files_bp.route("/temp/<filename>")
@files_bp.route("/.temp/<filename>")
def serve_temp_file(filename):
    temp_folder = os.path.join(current_app.BASE_DIR, ".temp")
    return send_from_directory(temp_folder, filename)


# https://stackoverflow.com/a/70555525/17100464
@files_bp.route("/.config/<string:directory>/<string:filename>", methods=["GET"])
def get_config_file(directory, filename):
    if directory not in ["user_uploads", "themes"]:
        return "Unauthorized", 401
    try:
        filename = os.path.basename(filename)  # Sanitize the filename
        file_path = os.path.join(current_app.root_path.replace("app", ""), f".config/{directory}", filename)

        if os.path.isfile(file_path):
            return send_file(file_path, as_attachment=True)
        return make_response(f"File '{filename}' not found.", 404)
    except Exception as e:
        log.exception(e, f"An error occurred while trying to get the file '{file_path}'")
        return make_response(f"Error: {str(e)}", 500)


@files_bp.route("/favicon.ico", methods=["GET"])
def favicon():
    return send_from_directory(os.path.join(current_app.BASE_DIR, "static", "icons"), "icon.ico")


@files_bp.route("/get_sysfile", methods=["GET"])
def get_sysfile():
    file_path = select_file()
    if file_path:
        return jsonify({"path": file_path})
    return jsonify({"error": "No file selected"}), 400


@files_bp.route("/get_sysfolder", methods=["GET"])
def get_sysfolder():
    folder_path = select_folder()
    if folder_path:
        return jsonify({"path": folder_path})
    return jsonify({"error": "No folder selected"}), 400
