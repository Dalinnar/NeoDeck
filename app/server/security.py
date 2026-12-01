"""
Access control and request logging for the NeoDeck server: the
local-network guard, the request logger, and the global error handler.
Isolated here so create_app() doesn't need to know the details of any
single hook — it just calls register_security_hooks(app, local_ip).

Note: this reads settings fresh via get_settings() on every request
instead of a module-level `loaded_settings` snapshot (which is what the
old server.py did). That snapshot was a shared mutable global that only
routes_settings.save_settings_view() kept in sync — reading it fresh
here removes that shared state entirely and guarantees network rules
and the debug flag reflect the latest saved settings immediately.
"""
import ipaddress

from flask import jsonify, request

from app.utils.logger import log
from settings import get_settings


def register_security_hooks(app, local_ip):
    @app.before_request
    def check_local_network():
        remote_ip = ipaddress.ip_address(request.remote_addr)

        if remote_ip.is_loopback:
            return None  # OK

        neodeck_settings = get_settings("neodeck")
        netmask = neodeck_settings.get("netmask", 16)
        local_net = ipaddress.ip_network(f"{local_ip}/{netmask}", strict=False)
        if remote_ip in local_net:
            return None  # OK

        for network_str in neodeck_settings.get("allowed_networks", []):
            try:
                network = ipaddress.ip_network(network_str, strict=False)
                if remote_ip in network:
                    return None  # OK
            except ValueError:
                pass

        return jsonify({"success": False, "message": "Access denied: IP not in local network"}), 403

    @app.after_request
    def after_request(response):
        if request.path not in ("/monitors", "/deck/state"):
            log.httprequest(request, response)
        return response

    @app.errorhandler(Exception)
    def handle_exception(e):
        if request.url:
            log.warning(f"An error occurred while handling a request to {request.url}")
        log.exception(e, "An error occurred during a request")
        if not get_settings("neodeck").get("flask_debug"):
            response = jsonify({"success": False, "message": str(e)})
            response.status_code = 500
            return response
