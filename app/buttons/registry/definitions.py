"""
One class per kind of button. A definition holds everything about a button:
what the frontend shows and which functions run on this PC, if any.
"""
import inspect
import re

from .arguments import parse_arguments, parse_format
from .inputs import Number, Select

_INPUT_NAME = re.compile(r"[A-Za-z0-9_-]+")
_PLACEHOLDER = re.compile(r"\{([A-Za-z0-9_-]+)\}")
# two values with nothing but spaces between them can't be told apart
_UNSEPARATED = re.compile(r"\}\s*\{")


class DefinitionError(ValueError):
    """A button is declared wrongly; raised at startup, not when pressed."""


class Definition:
    prefix = "/"  # how the command must start
    runs_on_pc = True  # whether it adds functions to the dispatch tables

    def __init__(self, command, *, category, name, inputs=(), group=None,
                 image=None, image_size=None, format=None):
        self.command = command
        self.category = category
        self.name = name        # its key in the menu and its English label
        self.group = group      # optional subcategory
        self.inputs = tuple(inputs)
        self.image = image
        self.image_size = image_size
        # how the values are written after the command, if not "a b c"
        self.format = format

    @property
    def command_names(self) -> tuple:
        """The commands this button can send."""
        return (self.command,)

    # ---- checks

    def validate(self):
        if not self.command.startswith(self.prefix) or " " in self.command:
            self._fail(f"the command must start with '{self.prefix}' and have no spaces")

        self._check_inputs()
        if self.format is not None:
            self._check_format()
            return
        for field in self.parameters[:-1]:
            if field.free_text:
                self._fail(f"'{field.name}' may contain spaces, so it must be the last input")

    def _check_format(self):
        placeholders = _PLACEHOLDER.findall(self.format)
        if sorted(placeholders) != sorted(field.name for field in self.parameters):
            self._fail("the format needs each input exactly once")
        if _UNSEPARATED.search(self.format):
            self._fail("the format needs punctuation between two values")

    def _check_inputs(self):
        for field in self.inputs:
            if not _INPUT_NAME.fullmatch(field.name):
                self._fail(f"invalid input name '{field.name}'")

        # Several inputs may fill one value, each shown for another choice of a
        # select, so that only one of them is ever visible.
        for value in self.parameters:
            variants = [field for field in self.inputs if field.name == value.name]
            if len(variants) == 1:
                continue
            choices = {field.show_when for field in variants}
            if None in choices or len(choices) != len(variants):
                self._fail(f"inputs named '{value.name}' need a different 'show_when' each")
            if any(field.required for field in variants):
                self._fail(f"inputs named '{value.name}' must be optional")

        params = [field.param for field in self.parameters]
        if len(set(params)) != len(params):
            self._fail("two inputs share a name")

    @property
    def parameters(self) -> tuple:
        """The inputs as values in a command: one per name, in order."""
        first = {}
        for field in self.inputs:
            first.setdefault(field.name, field)
        return tuple(first.values())

    def _check_function(self, function, inputs, role):
        if function is None:
            self._fail(f"it has no '{role}' function")

        parameters = inspect.signature(function).parameters
        expected = {field.param for field in inputs}
        if set(parameters) != expected:
            self._fail(f"'{role}' takes ({', '.join(parameters)}) "
                       f"but the inputs are ({', '.join(sorted(expected))})")
        for field in inputs:
            if not field.required and parameters[field.param].default is inspect.Parameter.empty:
                self._fail(f"'{role}' needs a default for the optional input '{field.name}'")

    def _fail(self, reason):
        raise DefinitionError(f"{self.command}: {reason}")

    # ---- running

    def _parse(self, inputs, text) -> dict:
        if self.format is None:
            return parse_arguments(inputs, text)
        return parse_format(inputs, self.format, text)

    def _handler(self, function, inputs):
        # The dispatcher passes the whole message to handlers that have a
        # parameter called "message".
        def handler(message):
            return function(**self._parse(inputs, message.partition(" ")[2]))

        return handler

    def commands(self) -> dict:
        raise NotImplementedError

    def getters(self) -> dict:
        return {}

    # ---- description for the frontend

    def serialize(self) -> dict:
        style = {}
        if self.image is not None:
            style["image"] = self.image
        if self.image_size is not None:
            style["image_size"] = self.image_size

        if self.format is None:
            arguments = [f"{{{field.name}}}" for field in self.parameters]
        else:
            arguments = [self.format] if self.format else []
        return {
            "command": " ".join([self.command, *arguments]),
            "inputs": [field.serialize(self.command) for field in self.inputs],
            "style": style,
        }


class Action(Definition):
    """Runs once per press."""

    def __init__(self, command, *, toggleable=False, **kwargs):
        """`toggleable` makes the button switch its look on every press, for
        something whose state can't be read; otherwise use a Toggle."""
        super().__init__(command, **kwargs)
        self.toggleable = toggleable
        self.function = None

    def run(self, function):
        self.function = function
        return function

    def validate(self):
        super().validate()
        self._check_function(self.function, self.parameters, "run")

    def commands(self):
        return {self.command: self._handler(self.function, self.parameters)}

    def serialize(self):
        data = super().serialize()
        if self.toggleable:
            data["toggleable"] = True
        return data


class Toggle(Action):
    """An action with an on/off state that the deck keeps showing."""

    _LOOK = ("text", "background_color", "text_color", "image")

    def __init__(self, command, *, on_appearance=None, live=None, **kwargs):
        """`on_appearance` is the look suggested for new buttons while on, with
        any of: text, background_color, text_color, image. `live` lets the deck
        ask for the state every second; see Registry."""
        super().__init__(command, toggleable=True, **kwargs)
        self.live = live
        self.on_appearance = dict(on_appearance or {})
        self.state_function = None

    def state(self, function):
        self.state_function = function
        return function

    def validate(self):
        super().validate()
        self._check_function(self.state_function, self.parameters, "state")
        unknown = set(self.on_appearance) - set(self._LOOK)
        if unknown:
            self._fail(f"unknown on_appearance keys: {', '.join(sorted(unknown))}")

    def getters(self):
        return {self.command: self._handler(self.state_function, self.parameters)}

    def serialize(self):
        data = super().serialize()
        if self.on_appearance:
            data["on_appearance"] = dict(self.on_appearance)
        return data


class Slider(Definition):
    """A value that is read and written. The deck appends the new value after
    the inputs when writing."""

    prefix = "!"

    def __init__(self, command, *, min=0, max=100, live=None, write_only=False, **kwargs):
        """`live` lets the deck ask for the value every second; see Registry.
        `write_only` is for a value that can't be read back."""
        super().__init__(command, **kwargs)
        if self.format is not None:
            self._fail("sliders don't take a format")
        self.live = live
        self.write_only = write_only
        self.min = min
        self.max = max
        self.set_function = None
        self.get_function = None

    def set(self, function):
        self.set_function = function
        return function

    def get(self, function):
        self.get_function = function
        return function

    _VALUE = Number("value", required=True)

    def validate(self):
        super().validate()
        if any(field.param == self._VALUE.param for field in self.inputs):
            self._fail("'value' is reserved for the slider position")
        self._check_function(self.set_function, (*self.parameters, self._VALUE), "set")
        if not self.write_only:
            self._check_function(self.get_function, self.parameters, "get")

    def commands(self):
        # The value is always last, so it is read from the end and the input
        # before it may contain spaces.
        def handler(message):
            head, _, value = message.partition(" ")[2].rpartition(" ")
            arguments = parse_arguments(self.parameters, head)
            arguments.update(parse_arguments((self._VALUE,), value))
            return self.set_function(**arguments)

        return {self.command: handler}

    def getters(self):
        if self.write_only:
            return {}
        return {self.command: self._handler(self.get_function, self.parameters)}

    def serialize(self):
        return {**super().serialize(), "min": str(self.min), "max": str(self.max)}


class Frontend(Definition):
    """A button the browser handles itself: "$..." runs JavaScript, "#..." is a
    widget and "__multiaction__" runs other buttons. `command` is written out
    in full, with a {placeholder} for every input."""

    runs_on_pc = False

    def __init__(self, command, *, blank_img=False, data=None, **kwargs):
        """`data` makes it a preset of a widget: extra settings a new button
        starts with, so several buttons may share the widget's command."""
        super().__init__(command, **kwargs)
        self.blank_img = blank_img
        self.data = dict(data or {})

    @property
    def command_names(self) -> tuple:
        return () if self.data else (self.command,)

    def validate(self):
        if not self.command.startswith(("$", "#")) and self.command != "__multiaction__":
            self._fail("the browser only handles '$...', '#...' and '__multiaction__'")
        self._check_inputs()
        if set(_PLACEHOLDER.findall(self.command)) != {field.name for field in self.inputs}:
            self._fail("the placeholders in the command and the inputs differ")

    def serialize(self):
        data = {**super().serialize(), **self.data, "command": self.command}
        if self.blank_img:
            data["blank_img"] = True
        return data


class Monitor(Definition):
    """Shows one figure about this PC. All figures of a `track` come from the
    same `read` function, which the deck polls while one of them is placed."""

    runs_on_pc = False

    def __init__(self, track, *, read, field, path="", blank_img=False, **kwargs):
        super().__init__("#monitor", **kwargs)
        self.track = track
        self.read = read
        self.field = field
        self.path = path  # between the track and the field; may use inputs
        self.blank_img = blank_img

    @property
    def source(self) -> str:
        parts = ["usage_dict", self.track, self.path, self.field]
        return ".".join(part for part in parts if part)

    def validate(self):
        self._check_inputs()
        if not callable(self.read):
            self._fail(f"the monitor '{self.track}' needs a function to read it")
        if set(_PLACEHOLDER.findall(self.source)) != {field.name for field in self.inputs}:
            self._fail("the placeholders in the path and the inputs differ")
        # Monitors share their command, so options can't be looked up by it.
        if any(isinstance(field, Select) and field.dynamic for field in self.inputs):
            self._fail("a monitor's select needs fixed options or a 'url'")

    def serialize(self):
        data = {**super().serialize(), "command": self.command,
                "track": self.track, "collect_data_from": self.source}
        if self.blank_img:
            data["blank_img"] = True
        return data


class MonitorSource:
    """What `Registry.monitor` returns; each `value` call adds one button."""

    def __init__(self, add, track, read, shared):
        self._add = add
        self._track = track
        self._read = read
        self._shared = shared

    def value(self, field="", *, name=None, **kwargs):
        """A button showing `read()[field]`, or all of it without a field."""
        return self._add(Monitor(self._track, read=self._read, field=field,
                                 name=name or field or self._track, **self._shared, **kwargs))


class Gestures(Definition):
    """One button that can send a different command per gesture (such as
    "single_click" or "hold"), each chosen in the dialog from the same list.
    Add the choices with `.choice`."""

    def __init__(self, *, gestures, **kwargs):
        super().__init__("", **kwargs)
        if self.format is not None:
            self._fail("give each command its own format")
        self.gestures = list(gestures)
        self.choices = {}  # label in the list -> Action

    def choice(self, label, command, *, format=""):
        """Decorator. `format` is what follows the command, such as
        "[{route}] {value}", using names of this button's inputs."""
        def declare(function):
            names = _PLACEHOLDER.findall(format)
            used = [field for field in self.parameters if field.name in names]
            action = Action(command, category=self.category, name=label,
                            inputs=used, format=format)
            action.run(function)
            if label in self.choices:
                self._fail(f"'{label}' is offered twice")
            self.choices[label] = action
            self.command = self.command or command
            return function

        return declare

    @property
    def command_names(self):
        return tuple(action.command for action in self.choices.values())

    def _fail(self, reason):
        raise DefinitionError(f"{self.category} / {self.name}: {reason}")

    def validate(self):
        if not self.choices or not self.gestures:
            self._fail("it needs gestures and at least one command")
        self._check_inputs()
        names = {field.name for field in self.inputs}
        for action in self.choices.values():
            unknown = set(_PLACEHOLDER.findall(action.format)) - names
            if unknown:
                self._fail(f"{action.command} uses unknown inputs: {', '.join(sorted(unknown))}")
            action.validate()

    def commands(self):
        result = {}
        for action in self.choices.values():
            result.update(action.commands())
        return result

    def serialize(self):
        data = super().serialize()
        del data["command"]
        data["commands"] = {label: action.serialize()["command"]
                            for label, action in self.choices.items()}
        data["actions"] = self.gestures
        return data
