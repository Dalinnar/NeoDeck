"""
Produces what the frontend reads: the same shape as neodeck/commands.json,
{category: {button: description}}, plus English fallback texts. Only
descriptions leave the server, never functions.
"""
import copy

from app.utils.logger import log


def _clean(text: str) -> str:
    """Mirror of clean() in index_new.jinja, which builds translation keys."""
    text = text.replace(" ", "_").replace("'", "", 1)
    return text.replace("{", "").replace("}", "").lower()


def serialize(definitions) -> dict:
    catalogue = {}
    for definition in definitions:
        category = catalogue.setdefault(definition.category, {})
        if definition.group:
            group = category.setdefault(definition.group, {"TYPE": "multiple", "commands": {}})
            group["commands"][definition.name] = definition.serialize()
        else:
            category[definition.name] = definition.serialize()
    return catalogue


def translations(definitions) -> dict:
    """English texts taken from the definitions. The .lang files override
    them."""
    result = {}
    for definition in definitions:
        key = [_clean(definition.category).upper()]
        if definition.group:
            key.append(_clean(definition.group))
        key.append(_clean(definition.name))
        result["_".join(key) + "__btn_name"] = definition.name

        for field in definition.inputs:
            result.update(field.translations())
    return result


def merge_catalogue(base: dict, generated: dict) -> dict:
    """Combine a hand-written catalogue with a generated one.

    While buttons are being moved to Python, a `null` entry in the JSON keeps
    the menu position of a button that is now generated. Buttons without such
    a marker are added at the end of their category.
    """
    result = copy.deepcopy(base)

    for category, buttons in generated.items():
        target = result.setdefault(category, {})
        for name, button in buttons.items():
            existing = target.get(name)
            if existing is None:
                target[name] = copy.deepcopy(button)
            elif existing.get("TYPE") == button.get("TYPE") == "multiple":
                merged = merge_catalogue({name: existing["commands"]}, {name: button["commands"]})
                existing["commands"] = merged[name]
            else:
                raise ValueError(f"'{category} / {name}' is defined twice")

    for category, buttons in result.items():
        for name in [n for n, button in buttons.items() if button is None]:
            log.warning(f"'{category} / {name}' is marked as generated but has no definition")
            del buttons[name]

    return result
