# Inputs

Inputs are the fields the button dialog asks the user to fill. Their values reach
your function as arguments.

```python
from app.buttons.registry import Checkbox, Number, Registry, Select, Text

buttons = Registry("my_plugin")


@buttons.action(
    "/my_plugin_say", category="my_plugin", name="Say",
    inputs=[
        Select("voice", options=["low", "high"]),
        Number("times", required=True),
        Checkbox("loud"),
        Text("sentence", label="Sentence", placeholder="Hello"),
    ])
def say(times, voice="low", loud=False, sentence=""):
    ...
```

---

## Types

| Input | Dialog field | Your function receives | May contain spaces |
|---|---|---|---|
| `Text` | one line | text | yes |
| `TextArea` | several lines | text | yes |
| `Url` | web address | text | yes |
| `Word` | one line | text without spaces, such as an id | no |
| `Number` | number | `int` or `float` | no |
| `Checkbox` | checkbox | `True` or `False` | no |
| `Select` | dropdown | the chosen value | only loaded options |
| `UploadFile` | file from the device | its path on the PC | yes |
| `SystemFile` | file picker on the PC | path | yes |
| `SystemFolder` | folder picker on the PC | path | yes |
| `Macro` | keyboard recorder | the recording, as text | yes |

Values that may contain spaces have to come [last in the command](commands.md#how-values-are-written),
unless the button has a `format`.

---

## Options every input takes

The first argument is the name, used in the command and as the parameter name
(`-` becomes `_`).

| Argument | Meaning |
|---|---|
| `label` | Text above the field |
| `required` | The dialog and the command need a value |
| `placeholder` | Hint inside an empty field |
| `show_when` | Show only for a dropdown value, or while a checkbox is ticked |
| `shared` | In [gestures buttons](buttons.md#gestures), ask once for the whole button |

`UploadFile` and `SystemFile` also take `file_type`, such as `".py"`.

---

## Dropdowns

```python
Select("quality", options=["low", "high"])                  # values
Select("mute", options={"true": "Mute", "false": "Unmute"}) # value: text
Select("device", options=list_devices)   # a function, called when the dialog opens
Select("scene", url="/my_plugin/scenes") # a route of yours
```

A function or route returns a list, or a `{value: text}` dictionary. A command
with a value that isn't in a fixed list is refused; loaded options aren't checked.

`labels={"low": "Low quality"}` gives English texts for a list's values.

---

## Fields that depend on another

```python
inputs=[
    Select("source", options=["upload", "path"]),
    UploadFile("file", show_when="upload", file_type=".wav"),
    SystemFile("file", show_when="path"),
]
```

Several inputs may share a name when each has a different `show_when`: only one is
visible, and the function gets a single `file` argument.

`show_when` also accepts the name of a checkbox.

---

## Labels

The first of these that exists is shown:

1. the translation `input_label__<name>`;
2. the input's `label` (also translated through `input_label__<label>`, with
   spaces as `_`);
3. the name, made readable.

A translation `input_help__<name>` adds an explanation under the field. Dropdown
values of fixed lists use `select_verbose_<value>`.

Translation keys are shared by all plugins, so prefer specific input names.

---

## JSON types

This is how inputs look in [`buttons.json`](buttons-json.md):

| Python | `TYPE` |
|---|---|
| `Text`, `Word` | `input text` |
| `TextArea` | `textarea` |
| `Url` | `input url` |
| `Number` | `input number` |
| `Checkbox` | `input checkbox` |
| `Select` | `select`, with `options` or `options_url` |
| `UploadFile` | `input file` |
| `SystemFile` | `sys file` |
| `SystemFolder` | `sys folder` |
| `Macro` | `macro_rec` |

```json
{ "TYPE": "input text", "name": "who", "label": "Who", "required": true,
  "placeholder": "Name", "dependant_on": "someone",
  "attributes": { "maxlength": "32" } }
```

`dependant_on` is `show_when`. Settings screens use a
[different set of types](settings.md).
