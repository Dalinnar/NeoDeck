# Dynamic Folders

A dynamic folder is a temporary page your plugin builds when it is opened: your
scenes, your sounds, the people in a call. It isn't saved and can't be edited.

It needs three things: a button that opens it, a route that builds it, and the
commands its buttons send.

---

## 1. The button

```python
# catalogue.py
buttons.frontend("$open_scenes()", category="my_plugin", name="Scenes")
```

```javascript
// scripts/my_plugin.js
function open_scenes() {
    fetch("/my_plugin/scenes")
        .then(response => response.json())
        .then(folder => updateGrid(folder.data));
}
```

`updateGrid(folder)` shows the folder.

---

## 2. The route

```python
from flask import jsonify

def scenes():
    names = ["Intro", "Game", "Break"]
    buttons = [
        {
            "column": index + 1, "row": 1,
            "endcolumn": index + 2, "endrow": 2,
            "command": f"/my_plugin_scene {name}",
            "btn_text": name,
            "background_color": "#002396", "text_color": "#ffffff",
            "image": "", "image_size": "0",
        }
        for index, name in enumerate(names)
    ]
    buttons.append({
        "column": 4, "row": 1, "endcolumn": 5, "endrow": 2,
        "command": "$folder()",          # back
        "image": "/static/img/back11.svg", "image_size": "95",
        "background_color": "#002396", "text_color": "#ffffff",
    })
    return jsonify({"success": True, "data": {
        "columns": 4, "rows": 1, "background": "#383838", "buttons": buttons,
    }})
```

```python
# __init__.py
plugin.add_url_rule("/my_plugin/scenes", view_func=scenes)
```

### Folder properties

| Property | Meaning |
|---|---|
| `columns`, `rows` | Grid size |
| `background` | Background color |
| `buttons` | The buttons |
| `refresh_url` | A path returning the folder again; it is read every second while open and redrawn when it changes |
| `square_cells` | Keep cells square instead of stretching them |
| `auto_exit` | Go back after a successful press |

### Button properties

| Property | Meaning |
|---|---|
| `column`, `row` | Position, starting at 1 |
| `endcolumn`, `endrow` | The grid line after the button: `column + width`, `row + height` |
| `command` | `/...` runs on the PC, `!...` is a slider, `$...` runs in the browser |
| `btn_text`, `text_color`, `background_color` | Label and colors |
| `image`, `image_size` | Picture (a path, URL or data URI) and its size |
| `toggleable`, `on_appearance` | An on/off button and its look while on |
| `min`, `max` | Range of a slider |
| `label_backdrop` | Pin the label to the bottom on a dark strip, for buttons with a picture |

`refresh_url` may return the folder itself or `{"data": folder}`.

---

## 3. The commands

The buttons above send `/my_plugin_scene <name>`. That command has no menu
button, so register it by hand:

```python
plugin.command_map = {
    "/my_plugin_scene": lambda message: change_scene(message.partition(" ")[2]),
}
```

If a folder's button sends a command that **is** declared in your
[catalogue](buttons.md), don't register it again: write the text in that button's
format.

For toggles and sliders in a folder, add a getter too, and list it in
`live_getters` if reading it is cheap:

```python
plugin.getters = {
    "!my_plugin_app_volume": lambda message: read_volume(message.split()[1]),
}
plugin.live_getters = ["!my_plugin_app_volume"]
```
