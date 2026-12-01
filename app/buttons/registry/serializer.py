"""
Produces what the frontend reads, {category: {button: description}} in the
shape of a plugin's buttons.json, plus English fallback texts. Only
descriptions leave the server, never functions.
"""


def _clean(text: str) -> str:
    """Mirror of clean() in index_new.jinja, which builds translation keys."""
    text = text.replace(" ", "_").replace("'", "", 1)
    return text.replace("{", "").replace("}", "").lower()


def serialize(definitions, asset_url=None) -> dict:
    catalogue = {}
    for definition in definitions:
        button = definition.serialize()
        _resolve_images(button, asset_url)
        category = catalogue.setdefault(definition.category, {})
        if definition.group:
            group = category.setdefault(definition.group, {"TYPE": "multiple", "commands": {}})
            group["commands"][definition.name] = button
        else:
            category[definition.name] = button
    return catalogue


def _resolve_images(button, asset_url):
    """Replace bare image names; paths starting with "/" are left alone."""
    style, on = button["style"], button.get("on_appearance", {})
    if asset_url:
        for look in (style, on):
            if look.get("image") and not look["image"].startswith("/"):
                look["image"] = asset_url(look["image"])
    # style.image of NeoDeck's own buttons is completed by the browser
    elif on.get("image") and "/" not in on["image"]:
        on["image"] = f"/static/img/{on['image']}"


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
