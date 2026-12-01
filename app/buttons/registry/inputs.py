"""
The fields a button can ask for. Each one knows how to describe itself to the
frontend (serialize) and how to turn the text found in a command back into a
value (convert).
"""
from dataclasses import dataclass, field
from typing import Callable
from urllib.parse import urlencode


@dataclass(frozen=True)
class Input:
    """A single-line text field; the base of the other inputs.

    name        placeholder used in the command; hyphens become "_" in Python
    label       English label, used when no translation exists
    required    the command fails without a value
    show_when   only shown while a select has this value (or a checkbox of
                that name is ticked)
    shared      asked once for a whole gestures button, not once per gesture
    """
    name: str
    label: str | None = field(default=None, kw_only=True)
    required: bool = field(default=False, kw_only=True)
    show_when: str | None = field(default=None, kw_only=True)
    placeholder: str | None = field(default=None, kw_only=True)
    shared: bool = field(default=False, kw_only=True)

    TYPE = "input text"
    # Whether a value may contain spaces, which only the last input may do.
    free_text = True

    @property
    def param(self) -> str:
        return self.name.replace("-", "_")

    def serialize(self, command: str) -> dict:
        data = {"TYPE": self.TYPE, "name": self.name}
        if self.label:
            data["label"] = self.label
        if self.shared:
            data["shared"] = True
        if self.required:
            data["required"] = True
        if self.show_when:
            data["dependant_on"] = self.show_when
        if self.placeholder:
            data["placeholder"] = self.placeholder
        return data

    def convert(self, raw: str):
        return raw

    def translations(self) -> dict:
        return {f"input_label__{self.name}": self.label} if self.label else {}


class Text(Input):
    pass


class Word(Input):
    """A text field whose value has no spaces, such as an id, so that other
    inputs may follow it."""
    free_text = False


class TextArea(Input):
    TYPE = "textarea"


class Url(Input):
    TYPE = "input url"


@dataclass(frozen=True)
class Number(Input):
    TYPE = "input number"
    free_text = False

    def convert(self, raw: str):
        try:
            number = float(raw)
        except ValueError:
            raise ValueError(f"'{self.name}' must be a number, not '{raw}'")
        return int(number) if number.is_integer() else number


class Checkbox(Input):
    TYPE = "input checkbox"
    free_text = False

    def convert(self, raw: str) -> bool:
        return raw.strip().lower() in ("true", "1", "yes", "on")


@dataclass(frozen=True)
class UploadFile(Input):
    """A file sent from the browser; the value is its path on this PC."""
    file_type: str | None = field(default=None, kw_only=True)

    TYPE = "input file"

    def serialize(self, command: str) -> dict:
        data = super().serialize(command)
        if self.file_type:
            data["file_type"] = self.file_type
        return data


@dataclass(frozen=True)
class SystemFile(UploadFile):
    """A file chosen with a dialog on this PC."""
    TYPE = "sys file"


class SystemFolder(Input):
    TYPE = "sys folder"


class Macro(Input):
    TYPE = "macro_rec"


@dataclass(frozen=True)
class Select(Input):
    """A dropdown.

    options     a list of values, a {value: label} dict, or a function that
                returns either, called when the dialog opens
    labels      English text for the values of a list
    url         an endpoint that returns the options, instead of `options`
    omittable   a command may leave this value out: text that is not one of
                the options is passed on to the next input
    """
    options: list | dict | Callable = field(default_factory=list, kw_only=True)
    labels: dict = field(default_factory=dict, kw_only=True)
    url: str | None = field(default=None, kw_only=True)
    omittable: bool = field(default=False, kw_only=True)

    TYPE = "select"
    free_text = False

    @property
    def dynamic(self) -> bool:
        return callable(self.options)

    def serialize(self, command: str) -> dict:
        data = super().serialize(command)
        if self.url:
            data["options_url"] = self.url
        elif self.dynamic:
            query = urlencode({"command": command, "input": self.name})
            data["options_url"] = f"/api/options?{query}"
        else:
            data["options"] = (dict(self.options) if isinstance(self.options, dict)
                               else list(self.options))
        return data

    def convert(self, raw: str):
        # Dynamic options can change between saving and running, so only fixed
        # lists are checked.
        if not self.dynamic and not self.url and raw not in self.options:
            raise ValueError(f"'{raw}' is not an option of '{self.name}'")
        return raw

    def translations(self) -> dict:
        result = super().translations()
        result.update({f"select_verbose_{value}": text for value, text in self.labels.items()})
        return result
