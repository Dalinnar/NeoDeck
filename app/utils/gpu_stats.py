"""
GPU usage and memory, read from what Windows already provides, so no
vendor or GPU library is needed:

    - Performance counters "GPU Engine" and "GPU Adapter Memory" (the ones
      Task Manager uses), queried through pywin32's win32pdh.
    - Adapter names and dedicated memory size from the DirectX registry key.

Both identify an adapter by its LUID. Windows assigns new LUIDs on every
boot, so adapters are exposed as "gpu0", "gpu1", ... ordered by dedicated
memory (largest first). Those ids are what saved monitor buttons store.
"""
import re
import threading
import time
import winreg

import win32pdh

from app.utils.logger import log

_DIRECTX_KEY = r"SOFTWARE\Microsoft\DirectX"
_SOFTWARE_ADAPTER = (0x1414, 0x008C)  # Microsoft Basic Render Driver
_INSTANCE = re.compile(r"luid_0x([0-9A-Fa-f]+)_0x([0-9A-Fa-f]+)_phys_\d+(?:_eng_(\d+))?")

_COUNTERS = {
    "usage": (r"\GPU Engine(*)\Utilization Percentage", win32pdh.PDH_FMT_DOUBLE),
    "memory": (r"\GPU Adapter Memory(*)\Dedicated Usage", win32pdh.PDH_FMT_LARGE),
}

_FIRST_SAMPLE_DELAY = 0.5  # utilization is a rate: it needs two samples
_CACHE_SECONDS = 1.0       # several clients polling must not shrink the interval

_lock = threading.Lock()
_query = None
_handles = {}
_cache = {}
_cache_time = 0.0


def _read_adapters() -> dict:
    """Return {luid: {"name", "total_mb"}} for the hardware adapters."""
    adapters = {}
    access = winreg.KEY_READ | winreg.KEY_WOW64_64KEY

    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, _DIRECTX_KEY, 0, access) as root:
        for index in range(winreg.QueryInfoKey(root)[0]):
            try:
                with winreg.OpenKey(root, winreg.EnumKey(root, index), 0, access) as key:
                    values = {
                        name: winreg.QueryValueEx(key, name)[0]
                        for name in ("AdapterLuid", "Description", "DedicatedVideoMemory",
                                     "VendorId", "DeviceId")
                    }
            except OSError:
                continue  # not an adapter subkey

            if (values["VendorId"], values["DeviceId"]) == _SOFTWARE_ADAPTER:
                continue

            adapters[values["AdapterLuid"]] = {
                "name": values["Description"],
                "total_mb": round(values["DedicatedVideoMemory"] / 1024**2),
            }

    return adapters


def _parse_instance(instance: str):
    """Return (luid, engine_index or None), or None if unrecognized."""
    match = _INSTANCE.search(instance)
    if not match:
        return None
    high, low, engine = match.groups()
    return (int(high, 16) << 32) | int(low, 16), engine


def _read_counters() -> dict:
    """Return {"usage": {instance: value}, "memory": {instance: value}}."""
    global _query

    if _query is None:
        query = win32pdh.OpenQuery()
        for name, (path, _) in _COUNTERS.items():
            # English names work regardless of the Windows display language.
            _handles[name] = win32pdh.AddEnglishCounter(query, path)
        win32pdh.CollectQueryData(query)
        time.sleep(_FIRST_SAMPLE_DELAY)
        _query = query

    win32pdh.CollectQueryData(_query)

    return {
        name: win32pdh.GetFormattedCounterArray(_handles[name], fmt)
        for name, (_, fmt) in _COUNTERS.items()
    }


def _build_info(adapters: dict, counters: dict) -> dict:
    memory = {}
    for instance, value in counters["memory"].items():
        parsed = _parse_instance(instance)
        if parsed:
            memory[parsed[0]] = memory.get(parsed[0], 0) + value

    # One instance per process per engine: add the processes together, then
    # report the busiest engine, which is what Task Manager shows.
    engines = {}
    for instance, value in counters["usage"].items():
        parsed = _parse_instance(instance)
        if parsed:
            engines[parsed] = engines.get(parsed, 0.0) + value

    # The registry can keep stale adapters; only report the ones with counters.
    active = sorted(
        (luid for luid in adapters if luid in memory),
        key=lambda luid: (-adapters[luid]["total_mb"], adapters[luid]["name"], luid),
    )

    result = {}
    for index, luid in enumerate(active):
        busiest = max((v for (l, _), v in engines.items() if l == luid), default=0.0)
        result[f"gpu{index}"] = {
            "name": adapters[luid]["name"],
            "usage_percent": round(min(busiest, 100.0), 1),
            "used_mb": round(memory[luid] / 1024**2),
            "total_mb": adapters[luid]["total_mb"],
        }

    return result


def get_gpus_info() -> dict:
    """Return {"gpu0": {name, usage_percent, used_mb, total_mb}, ...}, or {}
    if Windows exposes no GPU counters."""
    global _query, _cache, _cache_time

    with _lock:
        if _cache_time and time.monotonic() - _cache_time < _CACHE_SECONDS:
            return _cache

        try:
            _cache = _build_info(_read_adapters(), _read_counters())
        except Exception as e:
            log.warning(f"Could not read GPU stats: {e}")
            _cache = {}
            _query = None  # reopen the query next time

        _cache_time = time.monotonic()
        return _cache


def list_gpus() -> dict:
    """Return {"gpu0": adapter name, ...} for the button editor's select."""
    return {gpu_id: info["name"] for gpu_id, info in get_gpus_info().items()}
