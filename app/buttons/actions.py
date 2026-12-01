import subprocess
import ast

from pynput.keyboard import Key, Controller
import ctypes
import os
import time
import psutil
from PIL import ImageGrab
import pyperclip
import win32api

import comtypes
import keyboard
import pyautogui
import pyperclip
import win32gui
from pycaw.pycaw import (AudioUtilities, IAudioEndpointVolume,
                         ISimpleAudioVolume)


from app.utils.logger import log

from . import window
from settings import loaded_settings


def restart_explorer():
    subprocess.Popen("taskkill /f /im explorer.exe", shell=True)
    time.sleep(0.5)
    subprocess.Popen("explorer.exe", shell=True)
    hwnd = window.get_by_name("explorer.exe")
    if hwnd:
        window.close(hwnd)




def killtask(message):
    """'/forceclose <process name or full path to the .exe>'"""
    parts = message.split(maxsplit=1)
    target = parts[1].strip().strip('"') if len(parts) > 1 else ""
    image_name = os.path.basename(target)  # taskkill /im rejects full paths
    if not image_name:
        log.warning(f"No process given to kill: '{message}'")
        return

    if "." not in image_name:
        image_name += ".exe"
    subprocess.Popen(
        ["taskkill", "/f", "/im", image_name],
        creationflags=subprocess.CREATE_NO_WINDOW,
    )

def restarttask(path):
    """Close a program and start it again. `path` is its .exe, or just the
    process name."""
    target = path.strip().strip('"')
    if not target:
        raise ValueError("No program given to restart")
    image_name = os.path.basename(target)
    if "." not in image_name:
        image_name += ".exe"

    if os.path.dirname(target):
        # checked first: closing a program that can't be started again is worse
        if not os.path.isfile(target):
            raise FileNotFoundError(f"Path does not exist: {target}")
    else:
        target = _running_path(image_name) or image_name

    # waits, so that the new instance can't be closed as well
    result = subprocess.run(
        ["taskkill", "/f", "/im", image_name],
        capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW,
    )
    if result.returncode not in (0, 128):  # 128: it was not running
        raise RuntimeError(f"Could not close {image_name}")

    os.startfile(target, cwd=os.path.dirname(target) or None)


def _running_path(image_name):
    for process in psutil.process_iter(["name", "exe"]):
        name, exe = process.info["name"], process.info["exe"]
        if exe and name and name.lower() == image_name.lower():
            return exe
    return None


def adjust_app_volume(message):
    """'/appvolume set 50 app.exe', '/appvolume +10 app.exe' or '-10'."""
    parts = message.replace("/appvolume ", "").replace("set ", "set").split(maxsplit=1)
    if len(parts) != 2:
        log.warning(f"Invalid /appvolume command: '{message}'")
        return

    comtypes.CoInitialize()
    try:
        _change_app_volume(parts[0], parts[1].strip())
    finally:
        comtypes.CoUninitialize()


def _change_app_volume(change, app_name):
    for session in AudioUtilities.GetAllSessions():
        if not session.Process or session.Process.name().lower() != app_name.lower():
            continue

        volume = session._ctl.QueryInterface(ISimpleAudioVolume)
        old_percent = round(volume.GetMasterVolume() * 100)

        if change.startswith("set"):
            target = int(change[len("set"):])
        elif change.startswith(("+", "-")):
            step = int(change[1:] or 1)
            target = old_percent + (step if change[0] == "+" else -step)
        else:
            log.warning(f"Invalid /appvolume change: '{change}'")
            return

        target = max(0, min(100, target))
        volume.SetMasterVolume(target / 100.0, None)
        log.debug(f"Volume of {app_name}: {old_percent} -> {target}")


def bring_window_to_foreground(message):
    window_name = message.replace("/firstplan", "").strip()

    hwnd = window.get_by_name(window_name)
    if hwnd:
        win32gui.SetForegroundWindow(hwnd)
        keyboard.press("ENTER")
        log.success(f"Window '{window_name}' has been brought to the foreground")
    else:
        log.error(f"Window '{window_name}' not found")
        raise RuntimeError(f"Window '{window_name}' not found")


# Definir funciones específicas para cada monitor
def get_cpu_usage():
    return {"usage_percent": psutil.cpu_percent(interval=1)}

def get_memory_usage():
    memory = psutil.virtual_memory()
    return {
        "total_gb": round(memory.total / 1024**3, 2),
        "used_gb": round((memory.total - memory.available) / 1024**3, 2),
        "available_gb": round(memory.available / 1024**3, 2),
        "usage_percent": memory.percent
    }

def get_disks_usage():
    disks_info = {}
    for disk in psutil.disk_partitions():
        try:
            usage = psutil.disk_usage(disk.device)
            disk_name = disk.device.replace("\\", "").replace(":", "")
            disks_info[disk_name] = {
                "total_gb": round(usage.total / 1024**3, 2),
                "used_gb": round(usage.used / 1024**3, 2),
                "free_gb": round(usage.free / 1024**3, 2),
                "usage_percent": usage.percent
            }
        except Exception:
            pass
    return disks_info

def get_network_usage():
    network = psutil.net_io_counters()
    return {"bytes_sent": network.bytes_sent, "bytes_recv": network.bytes_recv}


def get_color_under_cursor():
    x, y = win32api.GetCursorPos()  # Obtiene posición del mouse sin pyautogui
    image = ImageGrab.grab()
    color = image.getpixel((x, y))
    hex_color = f"#{color[0]:02x}{color[1]:02x}{color[2]:02x}".upper()
    pyperclip.copy(hex_color)
    return {
        "rgb": f"{color[0]}, {color[1]}, {color[2]}",
        "hex": hex_color
    }



def open_file(path):
    try:
        direction = path.strip().strip('"')  # remove quotes

        if not os.path.exists(direction):
            raise FileNotFoundError(f"Path does not exist: {direction}")

        # Use ShellExecuteEx with 'runas' to ensure admin prompt if required
        if direction.lower().endswith(".exe"):
            # ShellExecuteW params: hwnd, operation, file, parameters, directory, show_cmd
            ctypes.windll.shell32.ShellExecuteW(
                None, "runas", direction, None, os.path.dirname(direction), 1
            )
        else:
            os.startfile(direction)

    except Exception as e:
        log.error(f"Error al abrir el archivo: {e}")





keyboard = Controller()

# Mapa de teclas especiales
KEY_NAME_MAP = {
    "ctrl":      Key.ctrl,
    "shift":     Key.shift,
    "alt":       Key.alt,
    "meta":      Key.cmd,
    "enter":     Key.enter,
    "space":     Key.space,
    "tab":       Key.tab,
    "esc":       Key.esc,
    "escape":    Key.esc,
    "backspace": Key.backspace,
    "delete":    Key.delete,
    "up":        Key.up,
    "down":      Key.down,
    "left":      Key.left,
    "right":     Key.right,
}

# F1–F12
for i in range(1, 13):
    KEY_NAME_MAP[f"f{i}"] = getattr(Key, f"f{i}")


def resolve_key(part: str):
    """
    Convierte un string como 'Ctrl', 'a', 'F1', 'Space' en el objeto key de pynput.
    """
    lower = part.lower().strip()
    if lower in KEY_NAME_MAP:
        return KEY_NAME_MAP[lower]
    # Caracter normal (letra, número, símbolo)
    if len(part) == 1:
        return part
    print(f"[macro] Unknown key part: '{part}'")
    return None


def execute_combo(combo: str):
    """
    Ejecuta una combo tipo 'Ctrl+Alt+a+d':
    presiona todas las teclas en orden y las suelta en orden inverso.
    """
    parts = combo.split("+")
    keys = [resolve_key(p) for p in parts]
    keys = [k for k in keys if k is not None]

    for k in keys:
        keyboard.press(k)
    for k in reversed(keys):
        keyboard.release(k)

def parse_macro_and_execute(macro_text: str):
    macro_text = macro_text.strip()

    try:
        combos = ast.literal_eval(macro_text)
    except (ValueError, SyntaxError):
        print(f"[macro] Invalid macro format: {macro_text}")
        return

    for combo in combos:
        combo = combo.strip()
        if not combo:
            continue

        if combo.startswith("@wait_") and combo.endswith("ms"):
            try:
                ms = int(combo[6:-2])
                if ms > 0:
                    time.sleep(ms / 1000)
            except ValueError:
                print(f"[macro] Invalid wait format: '{combo}'")
            continue

        print(f"[macro] Executing combo: {combo}")
        execute_combo(combo)