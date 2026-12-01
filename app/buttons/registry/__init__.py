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

A toggle may also suggest how new buttons look while on, for example
on_appearance={"image": "mic-mute.svg", "background_color": "#da373c"}.

`install()` checks every definition and adds its functions to the dispatch
tables; `serialize()` describes the buttons to the frontend.
"""
from . import serializer
from .definitions import Action, DefinitionError, Slider, Toggle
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

    def validate(self):
        commands, places = set(), set()
        for definition in self.definitions:
            definition.validate()
            place = (definition.category, definition.group, definition.name)
            if definition.command in commands:
                raise DefinitionError(f"{definition.command}: declared twice")
            if place in places:
                raise DefinitionError(f"{definition.command}: another button is called {place}")
            commands.add(definition.command)
            places.add(place)

    def install(self, command_map: dict, getter_map: dict, live_getters: set):
        """Check all definitions, then register them. Nothing is registered if
        any is wrong."""
        self.validate()
        for definition in self.definitions:
            taken = (definition.command in command_map or definition.command in getter_map
                     or definition.command in _installed)
            if taken:
                raise DefinitionError(f"{definition.command}: the command already exists")

        for definition in self.definitions:
            command_map.update(definition.commands())
            getters = definition.getters()
            getter_map.update(getters)
            live_getters.update(getters)
            _installed[definition.command] = definition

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
