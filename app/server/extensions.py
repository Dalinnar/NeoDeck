"""
Shared Flask extension instances.

Kept in its own tiny module (instead of being created inline in
create_app()) so route/socket modules can do `from .extensions import
socketio` at import time without needing the app to exist yet, and
without risking circular imports. `socketio.init_app(app, ...)` is what
actually wires it to a real Flask app, inside create_app().
"""
from flask_socketio import SocketIO

socketio = SocketIO()
