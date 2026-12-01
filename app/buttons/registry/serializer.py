"""
Produces what the frontend reads, {category: {button: description}} in the
shape of a plugin's buttons.json, plus English fallback texts. Only
descriptions leave the server, never functions.
"""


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
