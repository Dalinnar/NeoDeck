"""
One class per kind of button. A definition holds everything about a button:
what the frontend shows and which functions run on this PC.
"""
import inspect
import re

from .arguments import parse_arguments
from .inputs import Number

_INPUT_NAME = re.compile(r"[A-Za-z0-9_-]+")


class DefinitionError(ValueError):
    """A button is declared wrongly; raised at startup, not when pressed."""


class Definition:
    prefix = "/"  # how the command must start
    image_base = "/static/img/"

    def __init__(self, command, *, category, name, inputs=(), group=None,
                 image=None, image_size=None):
        self.command = command
        self.category = category
        self.name = name        # its key in the menu and its English label
        self.group = group      # optional subcategory
        self.inputs = tuple(inputs)
        self.image = image
        self.image_size = image_size

    # ---- checks

    def validate(self):
        if not self.command.startswith(self.prefix) or " " in self.command:
            self._fail(f"the command must start with '{self.prefix}' and have no spaces")

        names = [field.name for field in self.inputs]
        for name in names:
            if not _INPUT_NAME.fullmatch(name):
                self._fail(f"invalid input name '{name}'")
        params = [field.param for field in self.inputs]
        if len(set(params)) != len(params):
            self._fail("two inputs share a name")

        for field in self.inputs[:-1]:
            if field.free_text:
                self._fail(f"'{field.name}' may contain spaces, so it must be the last input")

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

    @staticmethod
    def _handler(function, inputs):
        # The dispatcher passes the whole message to handlers that have a
        # parameter called "message".
        def handler(message):
            return function(**parse_arguments(inputs, message.partition(" ")[2]))

        return handler

    def commands(self) -> dict:
        raise NotImplementedError

    def getters(self) -> dict:
        return {}

    # ---- description for the frontend

    def serialize(self) -> dict:
        style = {}
        if self.image:
            style["image"] = self.image
        if self.image_size:
            style["image_size"] = self.image_size

        placeholders = [f"{{{field.name}}}" for field in self.inputs]
        return {
            "command": " ".join([self.command, *placeholders]),
            "inputs": [field.serialize(self.command) for field in self.inputs],
            "style": style,
        }


class Action(Definition):
    """Runs once per press."""

    def __init__(self, command, **kwargs):
        super().__init__(command, **kwargs)
        self.function = None

    def run(self, function):
        self.function = function
        return function

    def validate(self):
        super().validate()
        self._check_function(self.function, self.inputs, "run")

    def commands(self):
        return {self.command: self._handler(self.function, self.inputs)}


class Toggle(Action):
    """An action with an on/off state that the deck keeps showing."""

    _LOOK = ("text", "background_color", "text_color", "image")

    def __init__(self, command, *, on_appearance=None, **kwargs):
        """`on_appearance` is the look suggested for new buttons while on, with
        any of: text, background_color, text_color, image."""
        super().__init__(command, **kwargs)
        self.on_appearance = dict(on_appearance or {})
        self.state_function = None

    def state(self, function):
        self.state_function = function
        return function

    def validate(self):
        super().validate()
        self._check_function(self.state_function, self.inputs, "state")
        unknown = set(self.on_appearance) - set(self._LOOK)
        if unknown:
            self._fail(f"unknown on_appearance keys: {', '.join(sorted(unknown))}")

    def getters(self):
        return {self.command: self._handler(self.state_function, self.inputs)}

    def serialize(self):
        data = {**super().serialize(), "toggleable": True}
        if self.on_appearance:
            look = dict(self.on_appearance)
            # like style.image, a bare file name means one of NeoDeck's images
            if look.get("image") and "/" not in look["image"]:
                look["image"] = f"{self.image_base}{look['image']}"
            data["on_appearance"] = look
        return data


class Slider(Definition):
    """A value that is read and written. The deck appends the new value after
    the inputs when writing."""

    prefix = "!"

    def __init__(self, command, *, min=0, max=100, **kwargs):
        super().__init__(command, **kwargs)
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
        self._check_function(self.set_function, (*self.inputs, self._VALUE), "set")
        self._check_function(self.get_function, self.inputs, "get")

    def commands(self):
        # The value is always last, so it is read from the end and the input
        # before it may contain spaces.
        def handler(message):
            head, _, value = message.partition(" ")[2].rpartition(" ")
            arguments = parse_arguments(self.inputs, head)
            arguments.update(parse_arguments((self._VALUE,), value))
            return self.set_function(**arguments)

        return {self.command: handler}

    def getters(self):
        return {self.command: self._handler(self.get_function, self.inputs)}

    def serialize(self):
        return {**super().serialize(), "min": str(self.min), "max": str(self.max)}
