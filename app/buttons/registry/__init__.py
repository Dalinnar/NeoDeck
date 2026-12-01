"""
Declare a button once, next to its function, instead of in command_map,
getter_map, commands.json and the translation files:

    buttons = Registry("example")

    @buttons.action("/greet", category="Text", name="Greet",
                    inputs=[Text("who", required=True)])
    def greet(who):
        ...

    mute = buttons.toggle("/mute", category="System", name="Mute")

    @mute.run
    def toggle_mute(): ...

    @mute.state
    def is_muted(): ...

    volume = buttons.slider("!volume_x", category="System", name="Volume")

    @volume.set
    def set_volume(value): ...

    @volume.get
    def get_volume(): ...

Buttons that run nothing on this PC when pressed:

    buttons.frontend("$reload()", category="Deck", name="Reload page")

    memory = buttons.monitor("memory", read_memory, category="Display",
                             group="Memory")
    memory.value("used_gb")   # one button per figure read_memory() returns

A toggle may also suggest how new buttons look while on, for example
on_appearance={"image": "mic-mute.svg", "background_color": "#da373c"}.

`install()` checks every definition and adds its functions to the dispatch
tables; `serialize()` describes the buttons to the frontend.
"""
from . import serializer
from .definitions import (Action, DefinitionError, Frontend, Monitor,
                          MonitorSource, Slider, Toggle)
from .inputs import (Checkbox, Input, Macro, Number, Select, SystemFile,
                     SystemFolder, Text, TextArea, UploadFile, Url)

__all__ = [
    "Registry", "DefinitionError", "find_options",
    "Input", "Text", "TextArea", "Url", "Number", "Checkbox", "UploadFile",
    "SystemFile", "SystemFolder", "Select", "Macro",
]

_installed = {}  # command -> definition, across all installed registries


class Registry:
    def __init__(self, name: str):
        self.name = name
        self.definitions = []

    def _add(self, definition):
        self.definitions.append(definition)
        return definition

    def action(self, command, **kwargs):
        """Decorator for a button that runs the function once per press."""
        definition = self._add(Action(command, **kwargs))
        return definition.run

    def toggle(self, command, **kwargs) -> Toggle:
        """Returns a definition that needs `.run` and `.state` functions."""
        return self._add(Toggle(command, **kwargs))

    def slider(self, command, **kwargs) -> Slider:
        """Returns a definition that needs `.set` and `.get` functions."""
        return self._add(Slider(command, **kwargs))

    def frontend(self, command, **kwargs) -> Frontend:
        """A button handled by the browser; no function needed."""
        return self._add(Frontend(command, **kwargs))

    def monitor(self, track, read, **shared) -> MonitorSource:
        """Returns a source; call `.value(field)` for each button showing a
        figure of `read()`. `shared` arguments apply to all of them."""
        return MonitorSource(self._add, track, read, shared)

    def validate(self):
        commands, places, readers = set(), set(), {}
        for definition in self.definitions:
            definition.validate()
            place = (definition.category, definition.group, definition.name)
            if isinstance(definition, Monitor):
                if readers.setdefault(definition.track, definition.read) is not definition.read:
                    raise DefinitionError(f"the monitor '{definition.track}' is read in two ways")
            elif definition.command in commands:
                raise DefinitionError(f"{definition.command}: declared twice")
            if place in places:
                raise DefinitionError(f"{definition.command}: another button is called {place}")
            commands.add(definition.command)
            places.add(place)

    def install(self, command_map: dict, getter_map: dict, live_getters: set,
                monitors_map: dict | None = None):
        """Check all definitions, then register them. Nothing is registered if
        any is wrong."""
        self.validate()
        for definition in self.definitions:
            if isinstance(definition, Monitor):
                if monitors_map is None or definition.track in monitors_map:
                    raise DefinitionError(f"the monitor '{definition.track}' can't be registered")
                continue
            taken = definition.command in _installed or (
                definition.runs_on_pc
                and (definition.command in command_map or definition.command in getter_map))
            if taken:
                raise DefinitionError(f"{definition.command}: the command already exists")

        for definition in self.definitions:
            if isinstance(definition, Monitor):
                monitors_map[definition.track] = definition.read
                continue
            _installed[definition.command] = definition
            if not definition.runs_on_pc:
                continue
            command_map.update(definition.commands())
            getters = definition.getters()
            getter_map.update(getters)
            live_getters.update(getters)

    def serialize(self) -> dict:
        return serializer.serialize(self.definitions)

    def translations(self) -> dict:
        return serializer.translations(self.definitions)


def find_options(command: str, input_name: str):
    """The current options of a dynamic select, or None if there is no such
    input."""
    definition = _installed.get(command)
    for field in definition.inputs if definition else ():
        if field.name == input_name and isinstance(field, Select) and field.dynamic:
            return field.options()
    return None
