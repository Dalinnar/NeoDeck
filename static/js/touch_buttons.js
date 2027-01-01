// touch_buttons.js
// Buttons that need a touchscreen: "#swipe" (an action per direction),
// "#radial" (hold and slide to an option) and "#nowplaying". Their ready-made
// versions are in app/buttons/catalogue/touch.py; the dialog is touch_editor.js.
//
// A gesture or option is {icon, actions: [steps], label?, confirm?}, with the
// same steps as a multi-action button.

const TOUCH_ICONS = {
    play_pause: '<path d="M4 5l9 7-9 7zM17 5v14M21 5v14"/>',
    play: '<path d="M7 4l13 8-13 8z"/>',
    pause: '<path d="M8 5v14M16 5v14"/>',
    previous: '<path d="M19 5l-10 7 10 7zM5 5v14"/>',
    next: '<path d="M5 5l10 7-10 7zM19 5v14"/>',
    volume_up: '<path d="M4 9v6h4l5 4V5L8 9zM19 9v6M16 12h6"/>',
    volume_down: '<path d="M4 9v6h4l5 4V5L8 9zM16 12h6"/>',
    mute: '<path d="M4 9v6h4l5 4V5L8 9zM17 9l5 6M22 9l-5 6"/>',
    mic: '<rect x="9" y="2" width="6" height="12" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v4"/>',
    copy: '<rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15V6a2 2 0 0 1 2-2h8"/>',
    paste: '<path d="M9 4H6a1 1 0 0 0-1 1v15a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V5a1 1 0 0 0-1-1h-3"/><rect x="9" y="2" width="6" height="4" rx="1"/>',
    cut: '<circle cx="6" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><path d="M20 4L8.5 15.5M14 14l6 6M8.5 8.5L12 12"/>',
    clipboard: '<path d="M9 4H6a1 1 0 0 0-1 1v15a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V5a1 1 0 0 0-1-1h-3"/><rect x="9" y="2" width="6" height="4" rx="1"/><path d="M9 12h6M9 16h6"/>',
    trash: '<path d="M4 7h16M9 7V4h6v3M6 7l1 14h10l1-14"/>',
    undo: '<path d="M9 5L4 10l5 5M4 10h10a6 6 0 0 1 0 12h-2"/>',
    redo: '<path d="M15 5l5 5-5 5M20 10H10a6 6 0 0 0 0 12h2"/>',
    plus: '<path d="M12 5v14M5 12h14"/>',
    close: '<path d="M6 6l12 12M18 6L6 18"/>',
    reload: '<path d="M20 12a8 8 0 1 1-2.5-5.8M20 3v5h-5"/>',
    left: '<path d="M19 12H5M11 6l-6 6 6 6"/>',
    right: '<path d="M5 12h14M13 6l6 6-6 6"/>',
    up: '<path d="M12 19V5M6 11l6-6 6 6"/>',
    down: '<path d="M12 5v14M6 13l6 6 6-6"/>',
    desktop: '<rect x="3" y="4" width="18" height="13" rx="2"/><path d="M8 21h8M12 17v4"/>',
    windows: '<rect x="3" y="3" width="8" height="8"/><rect x="13" y="3" width="8" height="8"/><rect x="3" y="13" width="8" height="8"/><rect x="13" y="13" width="8" height="8"/>',
    maximize: '<path d="M8 3H3v5M16 3h5v5M21 16v5h-5M8 21H3v-5"/>',
    minimize: '<path d="M5 19h14"/>',
    screenshot: '<path d="M4 8V5h4l2-2h4l2 2h4v3M4 8v11h16V8"/><circle cx="12" cy="13" r="3"/>',
    lock: '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
    moon: '<path d="M21 13A9 9 0 1 1 11 3a7 7 0 0 0 10 10z"/>',
    power: '<path d="M12 3v9M6.3 7a8 8 0 1 0 11.4 0"/>',
    star: '<path d="M12 3l3 6 6 1-4.5 4 1 6.5-5.5-3-5.5 3 1-6.5L3 10l6-1z"/>',
    music: '<path d="M9 18V5l11-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="17" cy="16" r="3"/>',
};

function touchIcon(name, className = "touch-icon") {
    return `<svg class="${className}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"
        stroke-linecap="round" stroke-linejoin="round">${TOUCH_ICONS[name] ?? TOUCH_ICONS.star}</svg>`;
}

// What the touch buttons share: drawing a tile and running a list of steps.
class TouchButton extends BaseButton {
    setupInteractions() { }

    addContent() {
        this.element.classList.add("is-control");
        if (this.data.btn_text) this.addText();
    }

    getStateCommand() {
        return null;
    }

    async run(slot) {
        if (!slot?.actions?.length || this.running) return;
        if (slot.confirm && !confirm(`${getTranslation("TOUCH_CONFIRM")} ${slot.label ?? ""}`)) return;

        this.running = true;
        const view = deckNav.view;
        try {
            const { ok, navigated } = await MultiActionButton.prototype.runSteps.call(this, slot.actions);
            if (!ok) this.flashError();
            else if (!navigated) deckNav.autoExit(view);
        } finally {
            this.running = false;
        }
    }

    // Reports a press and its movement until the finger is lifted.
    track(element, { start, move, end }) {
        element.addEventListener("pointerdown", (down) => {
            if (window.menu_open || down.button !== 0 || down.target.closest(".deck-action")) return;
            down.preventDefault();
            element.setPointerCapture(down.pointerId);
            start?.(down);

            const onMove = (event) => move?.(event, event.clientX - down.clientX, event.clientY - down.clientY);
            const finish = (event) => {
                element.removeEventListener("pointermove", onMove);
                element.removeEventListener("pointerup", finish);
                element.removeEventListener("pointercancel", finish);
                end?.(event, event.clientX - down.clientX, event.clientY - down.clientY);
            };
            element.addEventListener("pointermove", onMove);
            element.addEventListener("pointerup", finish);
            element.addEventListener("pointercancel", finish);
        });
        element.addEventListener("contextmenu", (event) => event.preventDefault());
        // A phone would otherwise take a held finger for itself (scrolling, text
        // selection, long-press menu) and send a late click that closes menus.
        ["touchstart", "touchmove", "touchend"].forEach(type => element.addEventListener(type, (event) => {
            if (!window.menu_open && event.cancelable) event.preventDefault();
        }, { passive: false }));
    }
}

const SWIPE_DISTANCE = 24;

class SwipeButton extends TouchButton {
    addContent() {
        super.addContent();
        this.element.classList.add("gesture-tile");
        const gestures = this.data.gestures ?? {};

        if (this.data.image && !this.data.image.includes("empty_img")) this.addImage();
        else if (gestures.tap) this.element.insertAdjacentHTML("beforeend", touchIcon(gestures.tap.icon, "swipe-center"));
        ["up", "down", "left", "right"].filter(way => gestures[way]).forEach(way =>
            this.element.insertAdjacentHTML("beforeend", touchIcon(gestures[way].icon, `swipe-hint ${way}`)));
    }

    setupInteractions() {
        const direction = (dx, dy) => {
            if (Math.max(Math.abs(dx), Math.abs(dy)) < SWIPE_DISTANCE) return "tap";
            if (Math.abs(dx) > Math.abs(dy)) return dx > 0 ? "right" : "left";
            return dy > 0 ? "down" : "up";
        };
        const highlight = (way) => this.element.querySelectorAll(".swipe-hint").forEach(
            hint => hint.classList.toggle("active", hint.classList.contains(way)));

        this.track(this.element, {
            start: () => this.element.classList.add("pressing"),
            move: (event, dx, dy) => highlight(direction(dx, dy)),
            end: (event, dx, dy) => {
                this.element.classList.remove("pressing");
                highlight(null);
                if (event.type !== "pointercancel") this.run(this.data.gestures?.[direction(dx, dy)]);
            },
        });
    }
}

const RADIAL_RADIUS = 104;
const RADIAL_ITEM = 76;

class RadialButton extends TouchButton {
    addContent() {
        super.addContent();
        this.element.classList.add("gesture-tile");
        if (this.data.image && !this.data.image.includes("empty_img")) this.addImage();
        else this.element.insertAdjacentHTML("beforeend", touchIcon(this.data.icon, "swipe-center"));
        this.element.insertAdjacentHTML("beforeend", '<span class="radial-mark"></span>');
    }

    static close() {
        document.querySelector(".radial-menu")?.remove();
    }

    open() {
        RadialButton.close();
        const items = this.data.items ?? [];
        const overlay = document.createElement("div");
        overlay.className = "radial-menu";

        // around the button, moved inward so nothing leaves the screen
        const box = this.element.getBoundingClientRect();
        const reach = RADIAL_RADIUS + RADIAL_ITEM / 2 + 6;
        const keepInside = (value, size) => size < reach * 2 ? size / 2 : Math.min(size - reach, Math.max(reach, value));
        const x = keepInside(box.left + box.width / 2, window.innerWidth);
        const y = keepInside(box.top + box.height / 2, window.innerHeight);

        items.forEach((item, index) => {
            const angle = (index / items.length) * 2 * Math.PI - Math.PI / 2;
            const option = document.createElement("button");
            option.type = "button";
            option.className = "radial-item";
            option.style.left = `${x + RADIAL_RADIUS * Math.cos(angle)}px`;
            option.style.top = `${y + RADIAL_RADIUS * Math.sin(angle)}px`;
            option.innerHTML = touchIcon(item.icon);
            const label = document.createElement("span");
            label.textContent = item.label ?? "";
            option.appendChild(label);
            option.addEventListener("click", () => {
                RadialButton.close();
                this.run(item);
            });
            overlay.appendChild(option);
        });

        overlay.addEventListener("click", (event) => {
            if (event.target === overlay) RadialButton.close();
        });
        document.body.appendChild(overlay);
        return overlay;
    }

    setupInteractions() {
        let overlay = null;
        const under = (event) => document.elementFromPoint(event.clientX, event.clientY)?.closest(".radial-item");
        const highlight = (option) => overlay.querySelectorAll(".radial-item").forEach(
            item => item.classList.toggle("active", item === option));

        this.track(this.element, {
            start: () => overlay = this.open(),
            move: (event) => highlight(under(event)),
            end: (event, dx, dy) => {
                const option = under(event);
                if (option) option.click();
                // a plain tap leaves the menu open, to tap an option
                else if (event.type === "pointercancel" || Math.hypot(dx, dy) > SWIPE_DISTANCE) RadialButton.close();
            },
        });
    }
}

// One poll shared by every now playing tile on screen.
const nowPlaying = {
    tiles: new Set(),
    state: null,
    timer: null,

    add(tile) {
        this.tiles.add(tile);
        // the tile is not on the page yet; poll once it is
        if (!this.timer) this.timer = setTimeout(() => this.poll());
    },

    async poll() {
        clearTimeout(this.timer);
        this.timer = null;
        this.tiles.forEach(tile => { if (!tile.element.isConnected) this.tiles.delete(tile); });
        if (!this.tiles.size) return;

        if (!document.hidden) {
            try {
                const response = await fetch("/media/now");
                if (response.ok) this.state = await response.json();
            } catch (error) {
                console.warn("Now playing unavailable:", error);
            }
            this.tiles.forEach(tile => tile.show(this.state));
        }
        clearTimeout(this.timer);
        this.timer = setTimeout(() => this.poll(), 1000);
    },

    async control(action, position) {
        await fetch("/media/control", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ action, position }),
        });
        setTimeout(() => this.poll(), 250);
    },
};

class NowPlayingButton extends TouchButton {
    addContent() {
        this.element.classList.add("is-control", "np-tile");
        this.element.insertAdjacentHTML("beforeend", `
            <div class="np-art"></div>
            <div class="np-text"><div class="np-title"></div><div class="np-artist"></div></div>
            <div class="np-bar"><div class="np-progress"><div class="np-fill"></div></div></div>
            <div class="np-controls">
                <button type="button" data-action="previous">${touchIcon("previous")}</button>
                <button type="button" data-action="playpause">${touchIcon("play")}</button>
                <button type="button" data-action="next">${touchIcon("next")}</button>
            </div>`);
    }

    setupInteractions() {
        const part = (name) => this.element.querySelector(name);
        this.element.querySelectorAll("[data-action]").forEach(button =>
            button.addEventListener("click", () => {
                if (!window.menu_open) nowPlaying.control(button.dataset.action);
            }));

        const ratio = (event) => {
            const box = part(".np-progress").getBoundingClientRect();
            return Math.min(1, Math.max(0, (event.clientX - box.left) / box.width));
        };
        const preview = (event) => part(".np-fill").style.width = `${ratio(event) * 100}%`;
        this.track(part(".np-bar"), {
            start: (event) => {
                this.seeking = true;
                preview(event);
            },
            move: preview,
            end: (event) => {
                this.seeking = false;
                const duration = nowPlaying.state?.duration;
                if (duration && event.type !== "pointercancel") nowPlaying.control("seek", ratio(event) * duration);
            },
        });

        nowPlaying.add(this);
    }

    show(state) {
        const part = (name) => this.element.querySelector(name);
        const active = Boolean(state?.active);
        this.element.classList.toggle("np-idle", !active);
        part(".np-title").textContent = active ? state.title : getTranslation("NOTHING_PLAYING");
        part(".np-artist").textContent = active ? state.artist : "";
        part(".np-art").style.backgroundImage = active && state.art ? `url(/media/art/${state.art})` : "";

        const toggle = part('[data-action="playpause"]');
        const icon = active && state.playing ? "pause" : "play";
        if (toggle.dataset.icon !== icon) {
            toggle.dataset.icon = icon;
            toggle.innerHTML = touchIcon(icon);
        }
        if (!this.seeking) {
            const progress = active && state.duration ? (state.position / state.duration) * 100 : 0;
            part(".np-fill").style.width = `${progress}%`;
        }
    }
}

Object.assign(ButtonFactory.widgets, {
    "#swipe": SwipeButton,
    "#radial": RadialButton,
    "#nowplaying": NowPlayingButton,
});
