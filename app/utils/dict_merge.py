"""
Deep-merge helpers used to combine default settings with saved overrides
(and to strip internal '#'/'_' prefixed keys before merging).
"""


def clean_key(key, prefixes):
    if isinstance(key, str):
        for prefix in prefixes:
            if key.startswith(prefix):
                return None if prefix == "#" else key[len(prefix):]
    return key


def clean_dict(d, prefixes):
    result = {}
    for key, value in d.items():
        new_key = clean_key(key, prefixes)
        if new_key is None:
            continue
        if isinstance(value, dict):
            value = clean_dict(value, prefixes)
            if not value:
                continue
        result[new_key] = value
    return result


def deep_merge(defaults, saved, prefixes=("#", "_")):
    defaults = clean_dict(defaults, prefixes)
    saved = clean_dict(saved, prefixes)

    merged = {}
    for key in set(defaults) | set(saved):
        if isinstance(defaults.get(key), dict) and isinstance(saved.get(key), dict):
            merged[key] = deep_merge(defaults[key], saved[key], prefixes)
        else:
            merged[key] = saved.get(key, defaults.get(key))
    return merged
