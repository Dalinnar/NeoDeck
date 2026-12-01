# Buttons

A button is declared **once, in Python, next to the function it runs**. From that
declaration NeoDeck builds the menu entry, the saved command, the dialog that
asks for its values, and registers the function.

!!! note
    Plugins that use this need a NeoDeck version with the button registry; older
    versions do not load them. The [`buttons.json` format](buttons-json.md)
    keeps working.

---

## Setup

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

`__init__.py`:

```python
from .catalogue import buttons

plugin.buttons = buttons
```

That is all: no `buttons.json` and no `command_map` entry.

!!! warning "Use one import style"
    Import `catalogue` the same way `__init__.py` imports your other modules
    (`from .catalogue` with `from .functions`, or `from my_plugin.catalogue`
    with `from my_plugin.functions`). Mixing them loads a module twice, and each
    copy has its own variables.

---

## Common arguments

| Argument | Meaning |
|---|---|
| `category` | Menu section, normally your plugin's name |
| `name` | The button's name in the menu |
| `group` | Optional sub-section inside the category |
| `inputs` | What the dialog asks for; see [Inputs](inputs.md) |
| `image` | A file in `assets/`, or a path starting with `/` |
| `image_size` | Icon size, such as `"60%"` |
| `format` | How values are written in the command; see [Commands](commands.md#how-values-are-written) |

!!! warning "Do not rename placed buttons"
    `category`, `group` and `name` identify a button the user has already placed,
    and the command is saved with it. Renaming them stops existing buttons from
    being edited; changing the command stops them from working.

---

## Kinds of button

| Method | What it is | Functions you give it |
|---|---|---|
| `action` | Runs once per press | the decorated one |
| `toggle` | Shows an on/off state read from your program | `.run`, `.state` |
| `slider` | A knob or slider that reads and writes a number | `.set`, `.get` |
| `gestures` | A different command per click, double click and hold | `.choice(...)` |
| `frontend` | Runs in the browser | none |
| `monitor` | Shows a figure that updates | the read function |

### Action

```python
from app.buttons.registry import Number, Registry

buttons = Registry("my_plugin")


@buttons.action("/my_plugin_wait", category="my_plugin", name="Wait",
                inputs=[Number("seconds")], image="clock.png", image_size="60%")
def wait(seconds=1):
    ...
```

The parameters are the input names, with `-` written as `_`. An input that is not
`required` needs a default.

For something that switches on and off but **can't report its state**, add
`toggleable=True`. The button changes its look on every press.

```python
@buttons.action("/my_plugin_record", category="my_plugin", name="Record",
                toggleable=True)
def record():
    ...
```

### Toggle

```python
mute = buttons.toggle(
    "/my_plugin_mute", category="my_plugin", name="Mute", image="mic.svg",
    on_appearance={"image": "mic_off.svg", "background_color": "#da373c"})


@mute.run
def toggle_mute():
    ...


@mute.state
def is_muted():
    return False
```

`.state` returns `True` or `False`. `on_appearance` is the look suggested while
on, with any of `text`, `background_color`, `text_color` and `image`. The user
can change it.

### Slider

The command starts with `!`.

```python
volume = buttons.slider("!my_plugin_volume", category="my_plugin",
                        name="Volume", min=0, max=200)


@volume.set
def set_volume(value):
    ...


@volume.get
def get_volume():
    return 50
```

`.set` receives the inputs plus `value`; `.get` receives the inputs only. For a
number that can't be read back, pass `write_only=True` and leave out `.get`.

### Gestures

One button on the deck, where the user picks a command for each gesture.

```python
from app.buttons.registry import SystemFile

counter = buttons.gestures(
    category="my_plugin", name="Counter",
    gestures=["single_click", "double_click", "hold"],
    inputs=[Number("amount"), SystemFile("path", shared=True)])


@counter.choice("add", "/my_plugin_add", format="[{path}] {amount}")
def add(path=None, amount=1):
    ...


@counter.choice("reset", "/my_plugin_reset", format="[{path}]")
def reset(path=None):
    ...
```

- Each choice uses the inputs named in its `format`; without a `format` it has
  none.
- A `shared=True` input is asked once for the whole button; the others are asked
  for each gesture.
- The text of each choice comes from the translation `option_verbose_<label>`.

### Frontend

The browser handles these, so there is no Python function. The command starts
with `$` (JavaScript), or `#` (a built-in widget).

```python
from app.buttons.registry import Select

buttons.frontend("$open_my_folder('{kind}')", category="my_plugin",
                 name="Open folder",
                 inputs=[Select("kind", options=["scenes", "sources"])])
```

Put the JavaScript function in a `.js` file in `scripts/` or `assets/`. Values
are placed in the code as written, so quote them. See
[Dynamic Folders](dynamic-folders.md).

### Monitor

```python
def read_stats():
    return {"viewers": 10, "followers": 200}


stats = buttons.monitor("my_plugin_stats", read_stats, category="my_plugin")
stats.value("viewers")
stats.value("followers", name="Followers")
```

`read_stats()` takes no arguments and is called every 5 seconds while one of
these buttons is on screen. `value("viewers")` shows `read_stats()["viewers"]`;
`value(name="All")` shows the whole result. `path="{disk}"` with a matching
input reads `read_stats()[disk][field]`; such a `Select` needs fixed `options`
or a `url`.

---

## Live state

The deck asks **live** toggles and sliders for their state **every second**, so
they follow changes made outside NeoDeck.

```python
buttons = Registry("my_plugin", live=True)            # all of them
buttons.toggle("/x", category="c", name="n", live=True)  # or one
```

Plugins are **not live by default**. Only make a button live when reading is
cheap, such as over a connection you keep open. Opening a connection or calling a
web service on each read is too much. A read that fails or is slow is retried
after 10 seconds.

---

## Reporting results

- **Raise an exception** to report that a press failed; the button flashes.
- Return `False` for a failure without details.
- Otherwise return nothing, plain data or a Flask response. Don't return other
  objects, such as a process handle: they can't be sent to the deck.

Functions run inside a request, so `current_app` works.

---

## Names and translations

Add these to `languages/*.lang`:

| Key | For |
|---|---|
| `MY_PLUGIN_CATEGORY_NAME` | The category title. Without it the key itself is shown |
| `MY_PLUGIN_group__category_name` | A group title |
| `MY_PLUGIN_name__btn_name` | A button; `name` is shown without it |
| `MY_PLUGIN_group_name__btn_name` | A button inside a group |

The category is in capitals; group and name are lowercase with spaces as `_`. See
[Languages](languages.md) for input labels.

---

## What startup checks

A mistake is reported in the log when the plugin loads, and **none** of that
plugin's buttons are added:

- a command with spaces or the wrong first character;
- a command that already exists, or two buttons with the same name;
- a missing function, or parameters that don't match the inputs;
- an optional input without a default;
- a free-text input that isn't last, without a `format`.

---

## Commands without a button

Commands that only your [dynamic folders](dynamic-folders.md) create have no menu
entry. Register those in [`plugin.command_map`](commands.md#commands-without-a-button).
