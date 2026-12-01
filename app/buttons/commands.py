
import json
import subprocess
import sys
import pyautogui
from flask import jsonify



from app.buttons.catalogue import core
from app.buttons.audio.volume import set_mixer_volume, get_app_volume
from app.utils.firewall import fix_firewall_permission
from app.utils.kill_nircmd import kill_nircmd
from app.utils.logger import log

from . import actions, audio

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


def run_shell(command: str):
    # Returns nothing: a Popen object can't be sent back to the deck.
    subprocess.Popen(command, shell=True)


def screensaver(message: str):
    """'/screensaver [start|on]', '... hard' (monitor off) or '... off'."""
    if message.endswith(("on", "/screensaver", "start")):
        run_shell(r"%windir%\system32\scrnsave.scr /s")
    elif message.endswith(("hard", "full", "black")):
        run_shell('"lib/nircmd.exe" monitor off')
        kill_nircmd()
    elif message.endswith(("off", "false")):
        pyautogui.press("CTRL")


# What "#monitor" buttons can show, by track. Filled by the registry and plugins.
monitors_map = {}

#it gets the current value of an command on initialization
getter_map = {
    "!app_volume":              lambda message: get_app_volume(message),
}

# Getters the deck polls for live state. Plugins add theirs through
# `plugin.live_getters`; see app/buttons/states.py.
live_getters = set(getter_map)

# Commands that have no button of their own. The buttons and their commands are
# declared in app/buttons/catalogue.
command_map ={
        "/debug-send":              lambda: log.info("Debug message sent"),
        "/bypass-windows-firewall": lambda: fix_firewall_permission(),
        "/exit" :                   lambda: sys.exit("/exit received"),
        #"/stop_sound":              lambda: soundboard.stopsound(),
        "/screensaversettings":     lambda: run_shell("rundll32.exe desk.cpl,InstallScreenSaver toasters.scr"),

        "/delete_folder":           lambda message: actions.delete_folder(message.replace("/delete_folder ", "")),
        "/setmicrophone":           lambda message: audio.set_microphone_by_name(message.replace("/setmicrophone", "").strip()),
        "/setoutputdevice":         lambda message: audio.set_speakers_by_name(message.replace("/setoutputdevice", "").strip()),
        "!app_volume":              lambda message: set_mixer_volume(message),
        "/firstplan":               lambda message: actions.bring_window_to_foreground(message),

        #("/playsound", "/playlocalsound"):                      lambda message : soundboard.playsound(*soundboard.get_params(message)),
        "/kill":                    lambda message: actions.killtask(message),
        "/taskill":                 lambda message: actions.killtask(message),
        "/taskkill":                lambda message: actions.killtask(message),
        "/appvolume":               lambda message: actions.adjust_app_volume(message),

        "/screensaver":             lambda message: screensaver(message),
    }

core.install(command_map, getter_map, live_getters, monitors_map)
