# Getting Started

NeoDeck turns a phone or tablet into a stream deck for your Windows PC. The deck
is a web page; the buttons run on the PC. Plugins add buttons, routes, monitors
and settings.

This guide builds a small plugin.

---

## 1. Turn on development mode

Plugins are normally `.deck` packages. While developing, let NeoDeck load plain
folders by setting this in the settings:

```json
{ "neodeck": { "use_root_plugins": true } }
```

---

## 2. Create the folder

```text
plugins/my_plugin/
├── __init__.py
├── catalogue.py      # the buttons
├── functions.py      # what they do
└── languages/
    └── en_US.lang
```

The folder name becomes the Python package name; use letters, numbers and `_`.

---

## 3. Write the logic

`functions.py`:

```python
def greet(who):
    print(f"Hello {who}")
```

---

## 4. Declare a button

`catalogue.py`:

```python
from app.buttons.registry import Registry, Text

from . import functions

buttons = Registry("my_plugin")


@buttons.action("/my_plugin_greet", category="my_plugin", name="Greet",
                inputs=[Text("who", required=True)])
def greet(who):
    functions.greet(who)
```

---

## 5. Register the plugin

`__init__.py`:

```python
from flask import Blueprint

from .catalogue import buttons

plugin_name = "my_plugin"
plugin_version = "1.0.0"   # required: without it the plugin is not loaded

plugin = Blueprint(plugin_name, __name__)

plugin.metadata = {
    "name": plugin_name,
    "version": plugin_version,
    "creators": ["Your Name"],
    "description": "My first NeoDeck plugin",
    "icon": "assets/icon.jpg",
}

plugin.buttons = buttons


def init():
    """Optional: runs once, after every plugin is loaded."""


plugin.init = init
```

---

## 6. Name the category

`languages/en_US.lang`:

```
MY_PLUGIN_CATEGORY_NAME=My Plugin
MY_PLUGIN_greet__btn_name=Greet
input_label__who=Name
```

---

## 7. Try it

Restart NeoDeck, open the edit menu on the deck, find **My Plugin**, and drag
**Greet** onto an empty cell. Enter a name, save, and press the button.

If the category is missing, check the log; see [Debugging](debugging.md).

---

## Dependencies

List extra packages in `requirements.txt`. They are installed for `.deck`
plugins, **not** in development mode: install them yourself while developing.

---

## Next

- [Buttons](buttons.md): toggles, sliders, gestures and monitors
- [Inputs](inputs.md): the fields a button can ask for
- [Dynamic Folders](dynamic-folders.md): pages built when opened
- [Settings](settings.md): configuration screens

The [`plugin_template`](https://github.com/Dalinnar/NeoDeck-plugins) plugin has a
working example of each kind of button.
