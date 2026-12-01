# buttons.json (older format)

!!! note
    New plugins should [declare buttons in Python](buttons.md). `buttons.json`
    keeps working, and describes the same data the deck receives.

With this format you write the menu entry in JSON and register the function
yourself in [`plugin.command_map`](commands.md#commands-without-a-button),
keeping both in step.

---

## Structure

`{category: {button name: description}}`

```json
{
  "my_plugin": {
    "Greet": {
      "command": "/my_plugin_greet {who}",
      "inputs": [{ "TYPE": "input text", "name": "who", "required": true }],
      "style": { "image": "wave.png", "image_size": "60%" }
    }
  }
}
```

```python
plugin.command_map = {
    # the function receives the whole command text
    "/my_plugin_greet": lambda message: greet(message.partition(" ")[2]),
}
```

---

## Properties

| Property | Meaning |
|---|---|
| `command` | What a press sends, with a `{placeholder}` per input |
| `inputs` | The dialog's fields; see [the JSON types](inputs.md#json-types) |
| `style` | `image` (a file in `assets/`) and `image_size` |
| `toggleable` | The button switches its look on every press |
| `on_appearance` | Suggested look while on: `text`, `background_color`, `text_color`, `image` |
| `min`, `max` | Range of a slider (command starting with `!`), as text |
| `blank_img` | No picture, for widgets and monitors |
| `track`, `collect_data_from` | For `#monitor` buttons |

Current state for toggles and sliders comes from `plugin.getters`; list the cheap
ones in `plugin.live_getters` to have the deck ask every second.

---

## One command per gesture

```json
{
  "commands": { "add": "/add {number}", "reset": "/reset" },
  "actions": ["single_click", "double_click", "hold"],
  "inputs": [{ "TYPE": "input number", "name": "number", "shared": false }]
}
```

---

## Monitors

```json
{
  "command": "#monitor",
  "inputs": [],
  "track": "my_stats",
  "collect_data_from": "usage_dict.my_stats.viewers"
}
```

```python
plugin.monitors = { "my_stats": read_stats }
```

---

## Groups

A sub-section of a category:

```json
{
  "TYPE": "multiple",
  "commands": {
    "play": { "command": "/play" },
    "pause": { "command": "/pause" }
  }
}
```
