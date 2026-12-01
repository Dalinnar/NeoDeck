# Buttons in Python

Declare each button once, next to the function it runs. NeoDeck builds the menu
entry, the command and the dialog from that declaration, so there is no
`buttons.json` and no `command_map` entry to keep in step.

!!! note
    Needs a NeoDeck version with the button registry. Older versions do not load
    a plugin that uses it. `buttons.json` and `command_map` keep working.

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

Import `catalogue` the same way `__init__.py` imports your other modules
(`from .catalogue` with `from .functions`, or `from my_plugin.catalogue` with
`from my_plugin.functions`), so that they share one copy of each module.

---

## Kinds of button

| Method | Button | Functions |
|---|---|---|
| `action` | runs once per press | the decorated one |
| `toggle` | shows an on/off state read from your program | `.run`, `.state` |
| `slider` | reads and writes a number; command starts with `!` | `.set`, `.get` |
| `gestures` | one command per gesture (click, double click, hold) | `.choice(...)` |
| `frontend` | runs JavaScript from `scripts/` or `assets/` | none |
| `monitor` | shows a figure, updated while visible | the read function |

```python
buttons.frontend("$open_my_folder()", category="my_plugin", name="Open folder")

# Switches its look on every press; for a state that can't be read
@buttons.action("/my_plugin_record", category="my_plugin", name="Record",
                toggleable=True)
def record(): ...

mute = buttons.toggle("/my_plugin_mute", category="my_plugin", name="Mute",
                      image="mic.svg", on_appearance={"image": "mic_off.svg"})

@mute.run
def toggle_mute(): ...

@mute.state
def is_muted(): ...        # True or False

volume = buttons.slider("!my_plugin_volume", category="my_plugin",
                        name="Volume", max=200)

@volume.set
def set_volume(value): ...

@volume.get
def get_volume(): ...      # or pass write_only=True and leave this out

counter = buttons.gestures(
    category="my_plugin", name="Counter",
    gestures=["single_click", "double_click", "hold"],
    inputs=[Number("value"), SystemFile("path", shared=True)])

@counter.choice("add", "/my_plugin_add", format="[{path}] {value}")
def add(path=None, value=1): ...

stats = buttons.monitor("my_plugin_stats", read_stats, category="my_plugin")
stats.value("viewers")     # shows read_stats()["viewers"]
```

Common arguments: `category`, `name`, and optionally `group`, `inputs`, `image`
(a file in `assets/`, or a path starting with `/`) and `image_size`.

!!! warning
    `category`, `group` and `name` identify a button that a user has placed.
    Renaming them stops existing buttons from being edited.

---

## Inputs

`Text`, `TextArea`, `Url`, `Number`, `Word` (text without spaces), `Checkbox`,
`Select`, `UploadFile`, `SystemFile`, `SystemFolder`, `Macro`.

- Each takes a name, and optionally `label`, `required`, `placeholder`,
  `show_when` (a select value or checkbox name) and `shared`.
- `Select` takes `options` (a list, a `{value: label}` dict, or a function) or
  `url`, an endpoint of yours returning either.
- The function's parameters must be the input names (`-` becomes `_`).
  Optional inputs need a default. Values arrive converted (`Number` as a
  number, `Checkbox` as a bool).

Raise an exception to report that a press failed. Return nothing, plain data or
a Flask response.

---

## How values are written in a command

By default `/command value value`, one space apart, so only the **last** input
may contain spaces (`Word`, `Number`, `Checkbox` and a fixed `Select` may come
before it). A slider's value is read from the end.

When several values may contain spaces, give a `format`:

```python
@buttons.action("/my_plugin_play", category="my_plugin", name="Play",
                inputs=[SystemFile("path"), Checkbox("repeat")],
                format="[{path}] {repeat}")
def play(path=None, repeat=False): ...
```

Every input appears once, with punctuation between two values.

---

## Live state

NeoDeck asks live toggles and sliders for their state **every second**. Use
`Registry("my_plugin", live=True)` (or `live=True` on one button) only when
reading is cheap, such as over a connection you keep open.

---

## Translations

Names come from `languages/*.lang`, keyed
`CATEGORY_name__btn_name` (or `CATEGORY_group_name__btn_name`), with spaces as
`_`. The `name` is shown when there is no translation.

---

## Commands without a button

Commands your dynamic folders create, with no menu entry, stay in
`plugin.command_map` (and `plugin.getters`).
