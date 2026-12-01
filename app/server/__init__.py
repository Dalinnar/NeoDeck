"""
NeoDeck Flask application factory.

This package replaces the old 730-line app/server.py, which created the
Flask app, loaded plugins, opened firewall ports, and defined ~25 routes
covering pages, files, plugins, settings, and a whole mouse/scrollpad
socket feature — all at module scope, as a side effect of `import
app.server`.

Importing this package now does nothing but define functions and small
Blueprint objects. The actual work (on_start(), building the Flask app,
loading plugins, opening the firewall) only happens inside create_app(),
which only runs when something calls it — i.e. when run_server() is
called from run.py's main(), *after* the single-instance check, the
admin-relaunch check, etc. have already passed. Previously all of that
setup ran unconditionally at import time, before those checks — so e.g.
detecting a second instance and exiting still paid the full cost of
loading every plugin first.
"""
import logging
import os
import sys

from flask import Flask

from app.on_start import on_start
from app.tray import change_server_state
from app.utils.args import get_arg
from app.utils.firewall import check_firewall_permission, fix_firewall_permission
from app.utils.logger import log
from app.utils.working_dir import get_base_dir
from settings import get_port, get_settings, save_settings

from .extensions import socketio
from .routes_deck import deck_bp
from .routes_files import files_bp
from .routes_misc import misc_bp
from .routes_pairing import pairing_bp
from .routes_pages import pages_bp
from .routes_plugins import plugins_bp
from .routes_settings import settings_bp
from .security import register_security_hooks
from .sockets_scrollpad import register_scrollpad_sockets


class CustomFlask(Flask):
    def run(self, *args, **kwargs):
        # Activate the app context before initializing blueprints
        with self.app_context():
            for name, bp in self.blueprints.items():
                if hasattr(bp, "init") and callable(bp.init):
                    bp.init()

        super().run(*args, **kwargs)


def create_app():
    """Build and return a fully configured Flask + SocketIO app. Safe to
    call more than once (each call builds a fresh app); NeoDeck itself
    only ever calls it once, from run_server()."""
    change_server_state(0)

    local_ip = on_start()
    base_dir = get_base_dir()
    template_folder = os.path.join(base_dir, "templates")
    static_folder = os.path.join(base_dir, "static")

    app = CustomFlask(__name__, template_folder=template_folder, static_folder=static_folder)

    # app custom attributes — kept as before, since routes/plugins read
    # these off `current_app` / the app instance.
    app.get_settings = get_settings
    app.save_settings = save_settings
    app.BASE_DIR = base_dir
    app.local_ip = local_ip
    app.url_path = f"{get_arg('host') or local_ip}:{get_port()}"
    app.config["SECRET_KEY"] = get_settings("neodeck").get("secret_key", "secret_key")

    logging.getLogger("werkzeug").disabled = True

    # Plugins register their own routes/blueprints directly on `app` and
    # set app.plugins / app.commands as a side effect. That contract is
    # unchanged — it's a separate concern from the isolation work here.
    from app.utils.plugins.load_plugins import load_plugins
    app.commands = load_plugins(app)

    from app.utils.settings.audio_devices import get_audio_devices
    app.jinja_env.globals.update(get_audio_devices=get_audio_devices, mdebug=log.debug)

    # no cors_allowed_origins: sockets only from NeoDeck's own pages
    socketio.init_app(app, async_mode="threading")

    register_security_hooks(app, local_ip)
    register_scrollpad_sockets(socketio)

    app.register_blueprint(pages_bp)
    app.register_blueprint(files_bp)
    app.register_blueprint(plugins_bp)
    app.register_blueprint(settings_bp)
    app.register_blueprint(misc_bp)
    app.register_blueprint(deck_bp)
    app.register_blueprint(pairing_bp)

    neodeck_settings = get_settings("neodeck")
    if neodeck_settings.get("automatic_firewall_bypass") and not check_firewall_permission():
        fix_firewall_permission()

    log.info(f"Local IP address detected: {local_ip}")

    return app


def run_server():
    """Entry point used by run.py: builds the app and serves it."""
    app = create_app()
    change_server_state(1)

    is_exe = getattr(sys, "frozen", False)
    neodeck = get_settings("neodeck")

    use_werkzeug = neodeck.get("server") == "werkzeug"
    debug_enabled = neodeck.get("flask_debug")
    reloader_enabled = neodeck.get("flask_reloader", False)
    port = int(get_port())

    # -------------------------------------------------
    # DEVELOPMENT MODE
    # -------------------------------------------------
    if use_werkzeug and not is_exe:
        log.info(f"Running server (Werkzeug) on http://{app.local_ip}:{port}")
        socketio.run(
            app,
            host=app.local_ip,
            port=port,
            debug=debug_enabled,
            use_reloader=reloader_enabled,
        )
        return

    # -------------------------------------------------
    # PRODUCTION MODE (EXE)
    # -------------------------------------------------
    log.info(f"Running production server on http://{app.local_ip}:{port}")
    socketio.run(
        app,
        host="0.0.0.0",
        port=port,
        debug=debug_enabled,
        use_reloader=False,
    )


if __name__ == "__main__":
    run_server()
