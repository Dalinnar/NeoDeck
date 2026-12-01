"""
Trackpad-over-WebSocket feature: converts scrollpad gestures received via
SocketIO into real mouse events (move, drag, scroll, tap, right-click).

This used to live inline inside server.py, mixed in with unrelated HTTP
routes for pages/plugins/settings. It's fully self-contained now: no
other route module needs anything from here, and this module doesn't
touch pages, plugins, or settings at all.
"""
import time

import pyautogui
from flask import current_app, request
from pynput.mouse import Button, Controller

from . import security

mouse = Controller()

# Timing protection constants
CLICK_COOLDOWN = 0.1       # avoids double-click spam
DRAG_END_COOLDOWN = 0.15   # prevents click right after drag
MOVE_THRESHOLD = 2         # movement below this = still a tap
STOP_DEBOUNCE = 0.05       # protects against SocketIO async duplicate events
SENSITIVITY = 3.0

SCREEN_W, SCREEN_H = pyautogui.size()

_scrollpad_state = {}


def _get_state(scrollpad_id):
    if scrollpad_id not in _scrollpad_state:
        _scrollpad_state[scrollpad_id] = {
            "moved": False,
            "last_click": 0,
            "drag_ended": 0,
            "last_stop": 0,
            "last_hold": 0,
        }
    return _scrollpad_state[scrollpad_id]


def register_scrollpad_sockets(socketio):
    """Attach the scrollpad + connect/disconnect handlers to `socketio`.
    Called once from create_app()."""

    def allowed():
        # sockets don't go through Flask's request hooks, so check here
        local_ip = current_app.config["LOCAL_IP"]
        return security.refusal(local_ip, True) is None and security.is_authorized()

    @socketio.on("connect")
    def handle_connect():
        if not allowed():
            return False
        print(f"Client connected! SID: {request.sid}")

    @socketio.on("disconnect")
    def handle_disconnect():
        print(f"Client disconnected! SID: {request.sid}")

    @socketio.on("scrollpad_move")
    def handle_scrollpad_move(data):
        if not security.is_authorized():  # the device may have been removed
            return
        try:
            scrollpad_id = data.get("id", "unknown")
            payload = data.get("payload", {})
            mode = payload.get("mode")

            st = _get_state(scrollpad_id)
            now = time.time()

            # ─────────────────────────────────
            # RELATIVE MODE
            # ─────────────────────────────────
            if mode == "relative":
                dx = payload.get("dx", 0) * SENSITIVITY
                dy = payload.get("dy", 0) * SENSITIVITY

                print(f"[{now:.4f}] REL {scrollpad_id} dx={dx:.1f} dy={dy:.1f}")

                if abs(dx) > MOVE_THRESHOLD or abs(dy) > MOVE_THRESHOLD:
                    st["moved"] = True

                mouse.move(dx, dy)

            # ─────────────────────────────────
            # ABSOLUTE MODE
            # ─────────────────────────────────
            elif mode == "absolute":
                abs_x = int(SCREEN_W * payload.get("x", 0))
                abs_y = int(SCREEN_H * payload.get("y", 0))

                print(f"[{now:.4f}] ABS {scrollpad_id} -> ({abs_x}, {abs_y})")

                st["moved"] = True
                mouse.position = (abs_x, abs_y)

            # ─────────────────────────────────
            # TWO-FINGER WHEEL MODE
            # ─────────────────────────────────
            elif mode == "wheel":
                dy = payload.get("dy", 0)

                print(f"[{now:.4f}] WHEEL {scrollpad_id} dy={dy:.2f}")

                # pynput scroll: positive = up, negative = down
                # dy from client is already sign-corrected (finger-down -> positive dy = scroll down)
                mouse.scroll(0, -dy)

            # ─────────────────────────────────
            # DRAG START -> press and hold left button
            # ─────────────────────────────────
            elif mode == "drag_start":
                print(f"[{now:.4f}] DRAG START {scrollpad_id}")
                mouse.press(Button.left)
                st["moved"] = True  # prevent stop from firing a click on release

            # ─────────────────────────────────
            # DRAG END -> release left button
            # ─────────────────────────────────
            elif mode == "drag_end":
                print(f"[{now:.4f}] DRAG END {scrollpad_id}")
                mouse.release(Button.left)
                st["drag_ended"] = now
                st["moved"] = True

            # ─────────────────────────────────
            # HOLD MODE -> right-click
            # ─────────────────────────────────
            elif mode == "hold":
                print(f"[{now:.4f}] HOLD {scrollpad_id} -> RIGHT CLICK")

                # Debounce to avoid firing twice on shaky release
                if now - st["last_hold"] >= CLICK_COOLDOWN:
                    mouse.click(Button.right, 1)
                    st["last_hold"] = now
                    # Mark as moved so the subsequent "stop" event won't fire a left-click
                    st["moved"] = True

            # ─────────────────────────────────
            # STOP MODE -> left-click (tap) or end drag
            # ─────────────────────────────────
            elif mode == "stop":
                print(f"[{now:.4f}] STOP {scrollpad_id} moved={st['moved']}")

                if now - st["last_stop"] < STOP_DEBOUNCE:
                    print("   - ignored: STOP debounce")
                    return
                st["last_stop"] = now

                if now - st["drag_ended"] < DRAG_END_COOLDOWN:
                    st["moved"] = False
                    return

                if not st["moved"]:
                    if now - st["last_click"] >= CLICK_COOLDOWN:
                        print("   - TAP -> LEFT CLICK")
                        mouse.click(Button.left, 1)
                        st["last_click"] = now
                else:
                    st["drag_ended"] = now

                st["moved"] = False

        except Exception as e:
            print(f"[ScrollPad Error] {e}")
