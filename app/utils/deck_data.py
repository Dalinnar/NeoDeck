"""
Reads deck/page metadata from disk: folder (page) names and leftover
temp scripts. Split out of the old app/functions.py grab-bag so a change
here can't accidentally affect image listing, serialization, or dict
merging, which used to live in the same file.
"""
import os
import json

from app.utils.working_dir import get_base_dir


def load_deck_folders():
    """Return the list of folder (page) names defined in pages.json."""
    with open(os.path.join(get_base_dir(), ".config", "pages.json"), "r") as f:
        data = json.load(f)
        return list(data.keys())


def get_temp_scripts():
    """Return the .js filenames currently sitting in the .temp folder."""
    scripts = []
    for root, dirs, files in os.walk(os.path.join(get_base_dir(), ".temp")):
        for file in files:
            if file.endswith(".js"):
                scripts.append(file)
    return scripts
