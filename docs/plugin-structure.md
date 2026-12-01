# Plugin Structure

NeoDeck plugins follow a modular structure designed to keep features organized and easy to maintain.

This page explains the recommended plugin layout and what each file or folder is used for.

---

# Standard Structure

```text
my_plugin/
│
├── __init__.py
├── functions.py
├── routes.py
├── requirements.txt
├── catalogue.py
│
├── assets/
│   ├── icon.jpg
│   └── example.png
│
├── scripts/
│   └── helper.js
│
└── languages/
    ├── en_US.lang
    └── es_ES.lang
```

---

# Root Files

## `__init__.py`

Main plugin entrypoint.

NeoDeck searches for this file when loading plugins.

This file usually contains:

- Metadata
- Flask Blueprint
- Button registration (`plugin.buttons`)
- Commands without a button
- Settings
- Routes
- Initialization logic

Example:

```Python
from flask import Blueprint

plugin_name = "my_plugin"
plugin_version = "1.0.0"

plugin = Blueprint(plugin_name, __name__)
```

---

## `functions.py`

Contains reusable plugin logic.

Usually used for:

- Command functions
- Utility functions
- External API communication
- Shared logic

Example:

```Python
def say_hello():
    print("Hello from NeoDeck")
```

---

## `routes.py`

Contains Flask routes used by the plugin.

Example:

```Python
from flask import jsonify

def status():
    return jsonify({
        "status": "ok"
    })
```

Routes are registered inside `__init__.py`.

Example:

```Python
plugin.add_url_rule(
    "/plugin/status",
    view_func=status
)
```

---

## `requirements.txt`

Optional dependency list.

NeoDeck automatically installs dependencies during plugin loading.

Example:

```
requests
psutil
```

---

## `catalogue.py`

Declares the plugin's buttons, each next to the function it runs.

```Python
from app.buttons.registry import Registry

from . import functions

buttons = Registry("my_plugin")


@buttons.action("/my_plugin_hello", category="my_plugin", name="Hello")
def hello():
    functions.say_hello()
```

`__init__.py` hands it to NeoDeck:

```Python
from .catalogue import buttons

plugin.buttons = buttons
```

See [Buttons](buttons.md). Older plugins use [`buttons.json`](buttons-json.md)
instead, which still works.

---

# Assets Folder

```
assets/
```

Used for static plugin resources.

Examples:

- Icons
- Images
- Audio files
- CSS
- HTML
- Fonts

NeoDeck automatically copies assets into the temporary asset directory during plugin loading.

Example usage:

```Python
plugin.metadata = {
    "icon": "assets/icon.jpg"
}
```

---

# Scripts Folder

```
scripts/
```

Optional folder for helper scripts or frontend-related files.

NeoDeck copies this folder into the temporary plugin asset directory.

Common uses:

- JavaScript helpers
- Batch scripts
- PowerShell scripts
- Shell scripts

---

# Languages Folder

```
languages/
```

Contains translation files.

Each file uses the `.lang` format, named after a locale
(`language_COUNTRY`, e.g. `en_US`, `es_ES`, `es_AR`, `fr_FR`) — not a
bare language code.

Example:

```
hello=Hello
goodbye=Goodbye
```

Supported example:

```
languages/
├── en_US.lang
├── es_ES.lang
└── fr_FR.lang
```

NeoDeck merges all plugin language files into the global translation system.

Language handling is covered in [Languages](languages.md).

---

# Optional Files

Plugins are not required to include every file or folder.

Minimal plugin:

```
my_plugin/
└── __init__.py
```

More advanced plugins may include:

- Assets
- Settings
- Routes
- Buttons
- Localization
- External dependencies

---

# Development Recommendations

Recommended practices:

- Keep routes separated from logic
- Store reusable code inside `functions.py`
- Keep assets organized
- Use clear plugin names
- Avoid global state when possible
