"""What Windows says is playing (Spotify, a browser, any media player), and its
transport controls. Used by the "now playing" tile.

The WinRT calls run on one thread of their own, apart from the request threads
that initialize COM differently for audio."""
import asyncio
import hashlib
import threading
from datetime import datetime, timezone

from app.utils.logger import log

_TIMEOUT = 3
_PLAYING = 4  # GlobalSystemMediaTransportControlsSessionPlaybackStatus

_loop = None
_lock = threading.Lock()
_art = ("", b"")  # key of the current track, its picture


def _run(coroutine):
    global _loop
    with _lock:
        if _loop is None:
            _loop = asyncio.new_event_loop()
            threading.Thread(target=_loop.run_forever, name="media-session", daemon=True).start()
    return asyncio.run_coroutine_threadsafe(coroutine, _loop).result(_TIMEOUT)


async def _session():
    from winrt.windows.media.control import \
        GlobalSystemMediaTransportControlsSessionManager as Manager

    return (await Manager.request_async()).get_current_session()


async def _read_picture(reference) -> bytes:
    from winrt.windows.storage.streams import Buffer, InputStreamOptions

    stream = await reference.open_read_async()
    buffer = Buffer(stream.size)
    await stream.read_async(buffer, stream.size, InputStreamOptions.READ_AHEAD)
    return bytes(memoryview(buffer))


async def _now() -> dict:
    global _art
    session = await _session()
    if session is None:
        return {"active": False}

    media = await session.try_get_media_properties_async()
    playing = int(session.get_playback_info().playback_status) == _PLAYING
    timeline = session.get_timeline_properties()
    duration = timeline.end_time.total_seconds()
    position = timeline.position.total_seconds()
    if playing and duration:
        # the position is only updated now and then
        position += (datetime.now(timezone.utc) - timeline.last_updated_time).total_seconds()

    key = hashlib.sha1(
        f"{session.source_app_user_model_id}|{media.artist}|{media.title}".encode()).hexdigest()[:16]
    if _art[0] != key or not _art[1]:  # the picture may arrive after the title
        picture = b""
        if media.thumbnail:
            try:
                picture = await _read_picture(media.thumbnail)
            except OSError as error:
                log.debug(f"Media picture unavailable: {error}")
        _art = (key, picture)

    return {
        "active": True,
        "title": media.title,
        "artist": media.artist,
        "playing": playing,
        "position": max(0, min(position, duration)),
        "duration": duration,
        "art": key if _art[1] else None,
    }


async def _control(action: str, position: float):
    session = await _session()
    if session is None:
        return False
    if action == "seek":
        return await session.try_change_playback_position_async(int(position * 10_000_000))
    return await {
        "playpause": session.try_toggle_play_pause_async,
        "next": session.try_skip_next_async,
        "previous": session.try_skip_previous_async,
    }[action]()


def now_playing() -> dict:
    try:
        return _run(_now())
    except Exception as error:  # the tile must keep working without media support
        log.debug(f"Media session unavailable: {error}")
        return {"active": False}


def control(action: str, position: float = 0) -> bool:
    try:
        return bool(_run(_control(action, position)))
    except Exception as error:
        log.warning(f"Media control '{action}' failed: {error}")
        return False


def picture(key: str) -> bytes | None:
    return _art[1] if key == _art[0] and _art[1] else None
