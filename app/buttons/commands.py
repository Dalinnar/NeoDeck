
import json
from flask import jsonify



from app.buttons.catalogue import core
from app.buttons.audio.volume import set_mixer_volume, get_app_volume
from app.utils.logger import log

def get_monitors(requested_monitors):
    global monitors_map
    result = {}
    for monitor in requested_monitors:
        if monitor in monitors_map:
            result[monitor] = monitors_map[monitor]()
    return json.dumps(result, indent=4)



def clean_message(message: str) -> str:
    return message.replace("<|§|>", " ").replace("\n", "").replace("\r", "").strip()


def call_handler(func, message: str):
    """Handlers receive the message only if they have a `message` parameter."""
    return func(message) if 'message' in func.__code__.co_varnames else func()


def process_command(message: str = None, command_type: str = "command"):
    """
    Procesa un mensaje utilizando el mapa de comandos o getters.
    
    :param message: El mensaje o comando recibido.
    :param command_type: 'command' para usar command_map, 'get' para getter_map.
    """
    global command_map, getter_map

    if not message:
        return jsonify({"success": False, "error": "No message provided"})

    message = clean_message(message)
    log.info(f"Received {command_type} command: {message}")

    cmd, _, rest = message.partition(" ")

    command_dict = command_map if command_type == "command" else getter_map

    func = command_dict.get(cmd)
    if func:
        result = call_handler(func, message)
        return result if result is not None else ""

    return jsonify({"success": True})


# The buttons and their commands are declared in app/buttons/catalogue, which
# fills these tables below. Plugins add theirs when they load. Only commands
# that no button declares are written here.

# What "#monitor" buttons can show, by track.
monitors_map = {}

#it gets the current value of an command on initialization
getter_map = {
    "!app_volume":              lambda message: get_app_volume(message),
}

# Getters the deck polls for live state. Plugins add theirs through
# `plugin.live_getters`; see app/buttons/states.py.
live_getters = set(getter_map)

command_map = {
    # the volume mixer folder creates a slider per app with this
    "!app_volume":              lambda message: set_mixer_volume(message),
}

core.install(command_map, getter_map, live_getters, monitors_map)
