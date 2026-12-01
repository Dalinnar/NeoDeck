"""Sound, files, power, processes and running code."""
import os
import subprocess
import webbrowser

import pyautogui

from app.buttons import actions, exec as code_runner, window
from app.buttons.audio.volume import (get_mute, get_toggle_mic, get_volume,
                                      set_volume, toggle_mic)
from app.buttons.registry import (Select, SystemFile, SystemFolder, Text, TextArea,
                                  UploadFile, Url)

from .core import core


def _shell(command):
    # Returns nothing: a Popen object can't be sent back to the deck.
    subprocess.Popen(command, shell=True)


# ---- volume

volume = core.slider("!volume", category="System", group="Volume", name="volume_default")


@volume.set
def set_system_volume(value):
    return set_volume(value)


@volume.get
def read_system_volume():
    return get_volume()


core.frontend("$vol_mixer()", category="System", group="Volume", name="volume_mixer",
              image="vol_mixer.png", image_size="75%")

mute = core.toggle("/soundcontrol_mute", category="System", group="Volume",
                   name="mute_toggle", image="volume-mute.svg", image_size="75%")


@mute.run
def press_mute():
    pyautogui.press("volumemute")


@mute.state
def is_muted():
    return get_mute()


# ---- media

@core.action("/mediacontrol_previous", category="System", group="Media control", name="previous")
def previous_track():
    pyautogui.press("prevtrack")


@core.action("/mediacontrol_playpause", category="System", group="Media control", name="playpause")
def play_pause():
    pyautogui.press("playpause")


@core.action("/mediacontrol_next", category="System", group="Media control", name="next")
def next_track():
    pyautogui.press("nexttrack")


# ---- microphone

microphone = core.toggle("/toggle_mic", category="System", name="toglle_mic",
                         inputs=[Select("mic_src", url="/api/list_mic_src")])


@microphone.run
def switch_microphone(mic_src=""):
    return toggle_mic(mic_src)


@microphone.state
def is_microphone_muted(mic_src=""):
    return get_toggle_mic(mic_src)


# ---- files and websites

@core.action("/start", category="System", name="Open", inputs=[SystemFile("file_path")])
def open_path(file_path=""):
    actions.open_file(file_path)


@core.action("/open_folder", category="System", name="opendir",
             inputs=[SystemFolder("folder_path", placeholder="path/to/your/folder")])
def open_directory(folder_path=""):
    os.startfile(folder_path.strip())


@core.action("/browse", category="System", name="Open a website",
             inputs=[Url("url", placeholder="https://example.com")])
def open_website(url=""):
    return webbrowser.open(url.strip())


# ---- power and session

@core.action("/locksession", category="System", name="Lock session",
             image="lock-session.png", image_size="70%")
def lock_session():
    _shell("Rundll32.exe user32.dll,LockWorkStation")


@core.action("/PCshutdown", category="System", name="Shutdown PC", image="", image_size="70%")
def shutdown():
    _shell("shutdown /s /f /t 0")


@core.action("/PCrestart", category="System", name="Restart PC", image="", image_size="70%")
def restart():
    _shell("shutdown /r /f /t 0")


@core.action("/PCsleep", category="System", name="Sleep PC", image="", image_size="70%")
def sleep():
    _shell("rundll32.exe powrprof.dll,SetSuspendState 0,1,0")


@core.action("/PChibernate", category="System", name="Hibernate PC", image="", image_size="70%")
def hibernate():
    _shell("shutdown /h /t 0")


# ---- processes

@core.action("/restartexplorer", category="System", name="Restart explorer",
             image="restart_explorer.png", image_size="80%")
def restart_explorer():
    actions.restart_explorer()


@core.action("/superAltF4", category="System", name="SuperAltF4",
             image="altf4.png", image_size="75%")
def force_close_focused_window():
    if not window.get_focused():
        return
    window.close(window.get_focused())
    _shell(f"taskkill /f /im {window.get_focused()}")
    _shell(f"taskkill /f /im {window.get_focused()}.exe")


@core.action("/forceclose", category="System", name="Kill a task",
             inputs=[SystemFile("file_path", file_type=".exe")])
def kill_task(file_path=""):
    actions.killtask(f"/forceclose {file_path}")


@core.action("/restart", category="System", name="Restart a task",
             inputs=[SystemFile("file_path", file_type=".exe")])
def restart_task(file_path=""):
    actions.restarttask(f"/restart {file_path}".rstrip())


# ---- code

@core.action(
    "/exec", category="System", name="Execute python code",
    image="execpython.png", image_size="70%",
    inputs=[
        Select("code_type", options=["uploaded_file", "file_path", "single_line"],
               omittable=True),
        UploadFile("selected_option", file_type=".py", show_when="uploaded_file"),
        Text("selected_option", show_when="file_path"),
        Text("selected_option", show_when="single_line"),
    ],
)
def execute_python(code_type=None, selected_option=""):
    # Without a code type it may be a command written as "type:<kind> ...".
    kind = f"type:{code_type} " if code_type else ""
    code_runner.python(f"/exec {kind}{selected_option}")


@core.action("/batch", category="System", name="Execute batch code",
             inputs=[TextArea("batch_code")])
def execute_batch(batch_code=""):
    code_runner.batch(f"/batch {batch_code}")
