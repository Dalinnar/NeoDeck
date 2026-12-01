"""
Reads the current state of toggle buttons and sliders for the deck's live
polling.

Only getters listed in `live_getters` are polled: the built-in ones, plus
any a plugin opts into with `plugin.live_getters`. Polling a getter that
opens a new connection on every call would pile up connections, so plugins
have to say theirs is cheap.
"""
import time

import comtypes
from flask.wrappers import Response

from app.buttons.commands import call_handler, clean_message, getter_map, live_getters
from app.utils.logger import log

MAX_COMMANDS = 64
_SLOW_SECONDS = 0.3
_RETRY_SECONDS = 10

_skip_until = {}  # message -> time before which a slow or failing getter rests


def _unwrap(result):
    """Getters return either a plain value or a JSON response with "data"."""
    if isinstance(result, Response):
        result = result.get_json(silent=True)
    if isinstance(result, dict):
        return None if result.get("success") is False else result.get("data")
    return None if result == "" else result


def read_states(commands: list) -> dict:
    """Return {command: value} for the commands whose state could be read."""
    states = {}

    # Held for the whole batch so COM objects created by the getters are
    # released while COM is still initialized on this thread.
    comtypes.CoInitialize()
    try:
        for command in commands[:MAX_COMMANDS]:
            message = clean_message(command)
            name = message.partition(" ")[0]
            if name not in live_getters or name not in getter_map:
                continue

            started = time.monotonic()
            if started < _skip_until.get(message, 0):
                continue

            try:
                value = _unwrap(call_handler(getter_map[name], message))
            except Exception as e:
                log.debug(f"Could not read the state of '{message}': {e}")
                value = None

            if value is None or time.monotonic() - started > _SLOW_SECONDS:
                _skip_until[message] = time.monotonic() + _RETRY_SECONDS
            if value is not None:
                states[command] = value
    finally:
        comtypes.CoUninitialize()

    return states
