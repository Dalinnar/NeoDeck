import ipaddress
import socket

import psutil


def get_local_ip():
    """This PC's address on the local network; 127.0.0.1 if it isn't on one."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        # picks the adapter that reaches the internet; nothing is sent
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except OSError:
        return _from_adapters()
    finally:
        s.close()


def _from_adapters():
    """A private address of a connected adapter, for networks without internet."""
    states = psutil.net_if_stats()
    for name, entries in psutil.net_if_addrs().items():
        if name not in states or not states[name].isup:
            continue
        for entry in entries:
            if entry.family != socket.AF_INET:
                continue
            address = ipaddress.ip_address(entry.address)
            if address.is_private and not (address.is_loopback or address.is_link_local):
                return entry.address
    return "127.0.0.1"
