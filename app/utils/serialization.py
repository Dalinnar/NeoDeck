"""
JSON <-> object helpers used to expose settings dicts as dotted
attributes (e.g. `settings.port` instead of `settings["port"]`).
"""
import json
from types import SimpleNamespace


def objetify(json_data):
    if isinstance(json_data, dict):
        return SimpleNamespace(**json_data)
    return json.loads(json_data, object_hook=lambda d: SimpleNamespace(**d))


def to_json(obj):
    return json.dumps(obj, default=lambda o: o.__dict__)
