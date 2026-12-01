"""Where files sent from the browser are kept on this PC."""
import os
import re

UPLOAD_DIR = ".config/user_uploads"


def upload_name(filename: str) -> str:
    """The name an uploaded file is saved under."""
    base, extension = os.path.splitext(filename)
    return re.sub(r"[^\w\-_\.]", "_", base).lower() + extension


def resolve_upload(value: str) -> str:
    """The path of the uploaded file a command refers to. Commands normally hold
    that path; older buttons hold only the name the browser reported, such as
    "C:\\fakepath\\My Job.py"."""
    value = value.replace("C:\\fakepath\\", "").strip()
    if not value or os.path.dirname(value):
        return value
    as_written = os.path.join(UPLOAD_DIR, value)
    if os.path.isfile(as_written):
        return as_written
    return os.path.join(UPLOAD_DIR, upload_name(value))
