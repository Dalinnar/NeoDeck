# Commands

A command is the text a button sends to the PC:

```
/my_plugin_greet Ana
```

The first word picks the function; the rest carries the values. When you
[declare a button](buttons.md), NeoDeck registers the command and turns the text
into function arguments for you.

---

## Prefixes

| Prefix | Meaning |
|---|---|
| `/` | Runs a function on the PC |
| `!` | A slider; the new value is added at the end |
| `$` | JavaScript run in the browser |
| `#` | A built-in widget, such as `#monitor` |
| `__multiaction__` | A sequence of other buttons |

Start your commands with your plugin's name, so they don't collide with others.

---

## How values are written

By default each input follows the command, one space apart:

```
/my_plugin_move 10 20 fast mode
```

Only the **last** value may contain spaces. `Number`, `Word`, `Checkbox` and a
`Select` with fixed options never do, so put free text (`Text`, paths, loaded
options) last. A slider's value is read from the end, so the input before it may
contain spaces.

When several values may contain spaces, give a `format`:

```python
@buttons.action("/my_plugin_play", category="my_plugin", name="Play",
                inputs=[SystemFile("path"), Checkbox("repeat")],
                format="[{path}] {repeat}")
def play(path=None, repeat=False):
    ...
```

```
/my_plugin_play [C:/My Sounds/air horn.mp3] true
```

Every input appears exactly once, with punctuation between two values. Spaces in
the format are optional in the text.

A field left empty, or hidden in the dialog, is not passed, so the parameter's
default applies.

!!! note
    Saving a button removes line breaks and turns `"` into `'`.

---

## Commands without a button

Use `plugin.command_map` for commands that no menu button declares, such as those
your [dynamic folders](dynamic-folders.md) create:

```python
plugin.command_map = {
    "/my_plugin_refresh": lambda: refresh(),
    "/my_plugin_scene": lambda message: change_scene(message.partition(" ")[2]),
}
```

A function with a parameter named `message` receives the **whole command text**,
including the command; otherwise it is called without arguments.

Don't list a command both here and in your catalogue. A command that NeoDeck
already has can't be replaced.

---

## Getters

A getter returns the current value of a toggle or slider. A declared
[toggle or slider](buttons.md#toggle) registers its own. By hand:

```python
plugin.getters = {
    "!my_plugin_app_volume": lambda message: read_volume(message.split()[1]),
}
plugin.live_getters = ["!my_plugin_app_volume"]  # only if cheap
```

Return the value itself, such as `True` or `40`, or `None` when it is unknown.

---

## Return values

| A command function returns | The deck receives |
|---|---|
| nothing, text or a number | success, with the value as `data` |
| `False` | failure |
| a `dict` | that dictionary |
| a Flask response | that response |
| raises an exception | failure, with the message |

A reply with a `redirect` path, such as `{"success": True, "redirect": "/settings"}`,
sends the pressing device to that page of NeoDeck.

---

## HTTP endpoints

| Endpoint | Use |
|---|---|
| `POST /data/send` | Runs a command: `{"message": "/my_plugin_greet Ana"}` |
| `POST /data/get` | Runs a getter |
| `POST /deck/state` | The deck's once-a-second reading of live getters |
| `POST /monitors` | Monitor values: `{"track": ["cpu"]}` |

An unknown command is ignored and reported as a success.

---

## Monitors

A monitor is a function without arguments whose result buttons can show.
[Declare it with its buttons](buttons.md#monitor), or register only the data:

```python
plugin.monitors = { "my_plugin_stats": read_stats }
```

It must return something that converts to JSON. The deck asks every 5 seconds for
the monitors it is showing, so it should be quick and change nothing.
