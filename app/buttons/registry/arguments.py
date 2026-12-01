"""
Turns the text after a command into keyword arguments.

Commands are saved as text ("/copy copy_text_to_clipboard hello world"), with
one value per input in order. Values are separated by single spaces, so only
the last one may contain them; free text there is passed on exactly, leading
spaces included. A field left empty in the dialog leaves nothing between two
spaces, and counts as not given.

A button may instead declare its own format, such as "[{path}] {repeat}"; the
punctuation then separates the values, which may all contain spaces.
"""
import re

_PLACEHOLDER = re.compile(r"\{([A-Za-z0-9_-]+)\}")


def parse_arguments(inputs, text: str) -> dict:
    rest = text
    values = {}

    for index, field in enumerate(inputs):
        if not rest.strip():
            break
        if index == len(inputs) - 1:
            token, remaining = rest if field.free_text else rest.strip(), ""
        else:
            token, _, remaining = rest.partition(" ")

        if getattr(field, "omittable", False) and token not in field.options:
            continue  # left out: the same text goes to the next input
        rest = remaining
        _add(values, field, token)

    return _complete(inputs, values)


def parse_format(inputs, template: str, text: str) -> dict:
    """The same for text written as `template`. Spaces in the template are
    optional in the text."""
    parts = _PLACEHOLDER.split(template)
    pattern = "".join(
        "(.*?)" if index % 2 else r"\s*".join(re.escape(word) for word in re.split(r"\s+", part))
        for index, part in enumerate(parts))

    match = re.fullmatch(rf"\s*{pattern}\s*", text, re.DOTALL)
    if not match:
        raise ValueError(f"Expected '{template}', not '{text}'")

    fields = {field.name: field for field in inputs}
    values = {}
    for name, token in zip(parts[1::2], match.groups()):
        _add(values, fields[name], token)

    return _complete(inputs, values)


def _add(values, field, token):
    # Empty, or the placeholder a hidden input leaves in the command.
    if token.strip() not in ("", f"{{{field.name}}}"):
        values[field.param] = field.convert(token)


def _complete(inputs, values):
    missing = [f.name for f in inputs if f.required and f.param not in values]
    if missing:
        raise ValueError(f"Missing value for: {', '.join(missing)}")

    return values
