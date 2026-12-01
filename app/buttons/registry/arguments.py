"""
Turns the text after a command into keyword arguments.

Commands are saved as text ("/copy copy_text_to_clipboard hello world"), with
one value per input in order. Values are separated by single spaces, so only
the last one may contain them; free text there is passed on exactly, leading
spaces included. A field left empty in the dialog leaves nothing between two
spaces, and counts as not given.
"""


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

        # Empty, or the placeholder a hidden input leaves in the command.
        if token.strip() in ("", f"{{{field.name}}}"):
            continue
        values[field.param] = field.convert(token)

    missing = [f.name for f in inputs if f.required and f.param not in values]
    if missing:
        raise ValueError(f"Missing value for: {', '.join(missing)}")

    return values
