"""
DEPRECATED — kept only for backward compatibility.

This module used to be an unrelated grab-bag: folder listing, image
listing, JSON <-> object conversion, dict merging, and string
sanitization all lived here together. It's now split by responsibility:

    app/utils/deck_data.py       load_deck_folders, get_temp_scripts
    app/utils/images.py          get_image_list
    app/utils/serialization.py   objetify, to_json
    app/utils/dict_merge.py      deep_merge, clean_dict, clean_key
    app/utils/sanitize.py        replace_double_quotes

Import from those modules directly in new code. This file just re-exports
the same names so anything still doing `from app.functions import *`
(including third-party plugins from the NeoDeck-plugins repo, which we
don't control) keeps working without changes.
"""
from app.utils.deck_data import load_deck_folders, get_temp_scripts
from app.utils.images import get_image_list
from app.utils.serialization import objetify, to_json
from app.utils.dict_merge import clean_key, clean_dict, deep_merge
from app.utils.sanitize import replace_double_quotes

__all__ = [
    "load_deck_folders",
    "get_temp_scripts",
    "get_image_list",
    "objetify",
    "to_json",
    "clean_key",
    "clean_dict",
    "deep_merge",
    "replace_double_quotes",
]
