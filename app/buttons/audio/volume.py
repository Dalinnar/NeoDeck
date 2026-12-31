from comtypes import CoInitializeEx, CoUninitialize, COINIT_APARTMENTTHREADED, CLSCTX_ALL
from pycaw.pycaw import AudioUtilities, ISimpleAudioVolume, IAudioEndpointVolume
from flask import jsonify
import comtypes
import traceback

# Import paths differ slightly across pycaw versions, so fall back if needed.
try:
    from pycaw.api import EDataFlow, ERole
    from pycaw.api.mmdeviceapi import CLSID_MMDeviceEnumerator, DEVICE_STATE, IMMDeviceEnumerator
except ImportError:
    from pycaw.constants import CLSID_MMDeviceEnumerator, DEVICE_STATE, EDataFlow, ERole
    from pycaw.api.mmdeviceapi import IMMDeviceEnumerator


def _resolve_com_device(speakers):
    """Unwrap whatever GetSpeakers() returns into a raw COM device."""
    # Newer pycaw: AudioDevice wrapper
    if hasattr(speakers, '_dev'):
        return speakers._dev
    # Older pycaw: raw COM device with Activate directly
    if hasattr(speakers, 'Activate'):
        return speakers
    raise RuntimeError(
        f"Unsupported GetSpeakers() type: {type(speakers).__name__}. "
        f"Attrs: {[a for a in dir(speakers) if not a.startswith('__')]}"
    )


def _in_com(work):
    """Run `work` with COM initialized on this thread.

    Every COM pointer must be a local of `work` (or of what it calls) so it is
    released on return, before CoUninitialize. A pointer released afterwards
    crashes the whole process with an access violation. `work` must return
    plain data.
    """
    CoInitializeEx(COINIT_APARTMENTTHREADED)
    try:
        return work()
    except BaseException as e:
        # The traceback keeps the frames, and so their pointers, alive.
        traceback.clear_frames(e.__traceback__)
        raise
    finally:
        CoUninitialize()


def _endpoint_volume(device):
    # QueryInterface takes its own reference. ctypes.cast() does not, so the
    # object ended up released twice.
    interface = device.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
    return interface.QueryInterface(IAudioEndpointVolume)


def _speaker_volume():
    return _endpoint_volume(_resolve_com_device(AudioUtilities.GetSpeakers()))


def get_volume():
    """Get current volume level (0-100)"""
    try:
        vol = _in_com(lambda: int(_speaker_volume().GetMasterVolumeLevelScalar() * 100))
        return jsonify({"data": vol})
    except Exception as e:
        print(f"Error en get_volume: {e}")
        return jsonify({"success": False, "message": f"Error obteniendo volumen: {e}"})


def get_mute():
    """Get current mute state"""
    try:
        muted = _in_com(lambda: bool(_speaker_volume().GetMute()))
        return jsonify({"data": muted})
    except Exception as e:
        print(f"Error en get_mute: {e}")
        return jsonify({"success": False, "message": f"Error obteniendo mute: {e}"})

def get_toggle_mic(device_id):
    """
    Get current mute state for a specific microphone by device id, such as
    '{0.0.1.00000000}.{6acab3bb-ac45-4ef0-a1ac-e79e027ccc97}'.
    """
    try:
        device_id = device_id.strip()
        if not device_id:
            return jsonify({"success": False, "message": "Format: '/toggle_mic <device_id>'"})

        muted = _in_com(lambda: bool(_get_endpoint_volume_by_id(device_id).GetMute()))
        return jsonify({"data": muted, "target": device_id})
    except Exception as e:
        print(f"Error en get_toggle_mic: {e}")
        return jsonify({"success": False, "message": f"Error obteniendo estado del mic: {e}"})


def set_volume(level):
    """Set the system volume, 0-100."""
    try:
        level = max(0, min(100, int(level)))

        def apply():
            volume = _speaker_volume()
            if volume.GetMute():
                volume.SetMute(0, None)
            volume.SetMasterVolumeLevelScalar(level / 100, None)

        _in_com(apply)
        return jsonify({"success": True, "set_to": level})
    except Exception as e:
        print(f"Error en set_volume: {e}")
        return jsonify({"success": False, "message": f"⚠ Error de audio: {e}"})


def _app_sessions():
    """Yield (process, volume control) for each app playing audio."""
    for session in AudioUtilities.GetAllSessions():
        process = session.Process
        if process is not None:  # None is System Sounds
            yield process, session._ctl.QueryInterface(ISimpleAudioVolume)


def _matches(process, target):
    return (
        str(process.pid) == str(target) or
        process.name().lower().replace(".exe", "") == str(target).lower().replace(".exe", "")
    )


def get_audio_sessions():
    """Get all active audio sessions (excludes System Sounds)"""
    try:
        return _in_com(lambda: [
            {
                "name": process.name(),
                "pid": process.pid,
                "volume": int(volume.GetMasterVolume() * 100),
                "muted": bool(volume.GetMute()),
            }
            for process, volume in _app_sessions()
        ])
    except Exception as e:
        print(f"Error en get_audio_sessions: {e}")
        raise


def set_app_volume(pid_or_name, level: int):
    """
    Set volume for a specific app by PID or name.
    Accepts: PID (int or str) or app name (with or without .exe)
    """
    def apply():
        for process, volume in _app_sessions():
            if _matches(process, pid_or_name):
                volume.SetMasterVolume(level / 100, None)
                return {"success": True, "target": pid_or_name, "set_to": level}
        return {"success": False, "message": f"No session found for '{pid_or_name}'"}

    try:
        level = max(0, min(100, level))
        return _in_com(apply)
    except Exception as e:
        return {"success": False, "message": str(e)}


def set_app_mute(pid_or_name, mute: bool):
    """Mute/unmute a specific app by PID or name."""
    def apply():
        for process, volume in _app_sessions():
            if _matches(process, pid_or_name):
                volume.SetMute(mute, None)
                return {"success": True, "target": pid_or_name, "muted": mute}
        return {"success": False, "message": f"No session found for '{pid_or_name}'"}

    try:
        return _in_com(apply)
    except Exception as e:
        return {"success": False, "message": str(e)}


def generate_audio_mixer_folder(sessions):

    def grid_dim(n):
        cols = 4
        rows = (n + cols - 1) // cols
        return cols, rows

    def clamp(x):
        return max(0, min(255, x))

    # Filtro extra por si acaso llega alguno sin PID
    sessions = [s for s in sessions if s["pid"] is not None]

    total_buttons = len(sessions) + 1
    cols, rows = grid_dim(total_buttons)

    buttons = []
    base_color = "#003d1f"

    for index, session in enumerate(sessions):
        col = (index % cols) + 1
        row = (index // cols) + 1

        name = session["name"].replace(".exe", "")
        pid = session["pid"]
        volume = session["volume"]
        muted = session["muted"]

        color_offset = min(index * 10, 80)
        r = clamp(int(base_color[1:3], 16) + color_offset)
        g = clamp(int(base_color[3:5], 16) + color_offset)
        b = clamp(int(base_color[5:7], 16) + color_offset)
        bg_color = f"#{r:02x}{g:02x}{b:02x}"

        buttons.append({
            "background_color": bg_color,
            "column": col,
            "row": row,
            "endcolumn": col,
            "endrow": row,
            "command": f"!app_volume {pid}",
            "image": "",
            "image_size": "0",
            "text_color": "#ffffff",
            "btn_text": f"{name}",
        })

    back_index = len(sessions)
    back_col = (back_index % cols) + 1
    back_row = (back_index // cols) + 1

    buttons.append({
        "background_color": base_color,
        "command": "$folder()",
        "column": back_col,
        "row": back_row,
        "endcolumn": back_col,
        "endrow": back_row,
        "image": "/static/img/back11.svg",
        "image_size": "95",
        "text_color": "#000000"
    })

    return {
        "background": "#1a1a1a",
        "buttons": buttons,
        "columns": cols,
        "rows": rows
    }


def get_mixer():
    """Return all mixer apps as JSON"""
    try:
        return jsonify({"data": get_audio_sessions()})
    except Exception as e:
        return jsonify({"success": False, "message": str(e)})


def set_mixer_volume(message):
    """
    Handles: '!app_volume <pid_or_name> <0-100>'
    Examples:
        !app_volume 1234 75
        !app_volume spotify 50
        !app_volume chrome.exe 80
    """
    try:
        parts = message.split()
        if len(parts) < 3:
            return jsonify({"success": False, "message": "Format: '!app_volume <pid_or_name> <0-100>'"})

        target = parts[1]
        level = int(parts[2])
        result = set_app_volume(target, level)
        return jsonify(result)
    except ValueError:
        return jsonify({"success": False, "message": "Invalid volume value"})
    except Exception as e:
        return jsonify({"success": False, "message": str(e)})


def get_app_volume(message):
    """
    Get volume for a specific app by PID or name.
    Format: '!app_volume <pid_or_name>'
    """
    try:
        parts = message.split()
        if len(parts) < 2:
            return jsonify({"success": False, "message": "Format: '!app_volume <pid_or_name>'"})

        target = parts[1]

        def read():
            for process, volume in _app_sessions():
                if _matches(process, target):
                    return {
                        "data": int(volume.GetMasterVolume() * 100),
                        "muted": bool(volume.GetMute()),
                        "target": target,
                    }
            return {"success": False, "message": f"No session found for '{target}'"}

        return jsonify(_in_com(read))

    except Exception as e:
        return jsonify({"success": False, "message": str(e)})


# ---------------------------------------------------------------------------
# Microphone (capture device) helpers
# ---------------------------------------------------------------------------

def _get_device_enumerator():
    return comtypes.CoCreateInstance(
        CLSID_MMDeviceEnumerator,
        IMMDeviceEnumerator,
        comtypes.CLSCTX_INPROC_SERVER,
    )


def list_microphones(active_only=True):
    """
    Return all microphone (capture) devices.
    By default only ENABLED/ACTIVE mics are returned.

    Each entry: {"id": str, "name": str, "is_default": bool}
    """
    def read():
        enumerator = _get_device_enumerator()
        if enumerator is None:
            return []

        state_mask = DEVICE_STATE.ACTIVE.value if active_only else DEVICE_STATE.MASK_ALL.value
        collection = enumerator.EnumAudioEndpoints(EDataFlow.eCapture.value, state_mask)
        count = collection.GetCount()

        # Resolve the current default mic id, if any is set.
        default_id = None
        try:
            default_raw = enumerator.GetDefaultAudioEndpoint(
                EDataFlow.eCapture.value, ERole.eMultimedia.value
            )
            default_id = default_raw.GetId()
        except Exception:
            default_id = None

        mics = []
        for i in range(count):
            raw_dev = collection.Item(i)
            if raw_dev is None:
                continue

            device = AudioUtilities.CreateDevice(raw_dev)  # wraps + reads FriendlyName/id/state
            dev_id = getattr(device, "id", None)
            name = getattr(device, "FriendlyName", None) or "Unknown microphone"

            mics.append({
                "id": dev_id,
                "name": name,
                "is_default": bool(default_id and dev_id == default_id),
            })

        return mics

    try:
        return _in_com(read)
    except Exception as e:
        print(f"Error en list_microphones: {e}")
        raise


def get_default_microphone():
    """Return only the default enabled microphone, or None if none found."""
    mics = list_microphones(active_only=True)
    for m in mics:
        if m["is_default"]:
            return m
    return mics[0] if mics else None


def get_microphones():
    """Flask-friendly wrapper: jsonify the enabled mic list."""
    try:
        mics = list_microphones()
        return jsonify({"data": mics})
    except Exception as e:
        return jsonify({"success": False, "message": str(e)})
    

def _get_endpoint_volume_by_id(device_id):
    """Activate IAudioEndpointVolume on a specific device (by endpoint id string)."""
    enumerator = _get_device_enumerator()
    if enumerator is None:
        raise RuntimeError("Could not create device enumerator")

    device = enumerator.GetDevice(device_id)
    if device is None:
        raise RuntimeError(f"No device found with id '{device_id}'")

    return _endpoint_volume(device)


def toggle_mic(device_id):
    """
    Toggle mute state for a specific microphone by device id, such as
    '{0.0.1.00000000}.{6acab3bb-ac45-4ef0-a1ac-e79e027ccc97}'.
    """
    try:
        device_id = device_id.strip()
        if not device_id:
            return jsonify({"success": False, "message": "Format: '/toggle_mic <device_id>'"})

        def flip():
            volume = _get_endpoint_volume_by_id(device_id)
            muted = bool(volume.GetMute())
            volume.SetMute(0 if muted else 1, None)
            return not muted

        return jsonify({
            "success": True,
            "target": device_id,
            "muted": _in_com(flip),
        })
    except Exception as e:
        print(f"Error en toggle_mic: {e}")
        return jsonify({"success": False, "message": f"Error toggling mic: {e}"})
