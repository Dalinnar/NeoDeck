"""User-input sanitization helpers for data persisted to JSON files."""


def replace_double_quotes(obj):
    """Recursively replace double quotes and newlines in strings so they
    can be safely embedded as JSON string values downstream."""
    if isinstance(obj, dict):
        return {k: replace_double_quotes(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [replace_double_quotes(item) for item in obj]
    if isinstance(obj, str):
        return obj.replace('"', "'").replace("\n", "")
    return obj
