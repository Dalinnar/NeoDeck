// live_state.js
// Polls the server to keep toggles and sliders in sync with the PC, to redraw
// dynamic folders that ask for it, and to switch pages when the focused
// application changes.

const liveState = {
    interval: 1000,
    lastAppPage: null,

    // Never switch pages under the user while they are editing or interacting.
    isBusy() {
        return window.menu_open || Boolean(document.querySelector(
            "dialog[open], .folder-config, #vt-keyboard-dialog, .holding, .radial-menu, .pressing"
        ));
    },

    // Redrawing would interrupt a drag, a hold or a running multi-action.
    isInteracting() {
        return this.isBusy() || gridManager.buttons.some(
            button => button.dragging || button.running || Date.now() < button.lockedUntil);
    },

    // A dynamic folder with a "refresh_url" is fetched again while it is open.
    async refreshFolder() {
        const view = deckNav.view;
        const url = deckNav.isDynamic() ? view.data.refresh_url : null;
        if (!url?.startsWith("/") || this.isInteracting()) return;

        const response = await fetch(url);
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        const body = await response.json();
        if (!this.isInteracting()) deckNav.refreshDynamic(view, body.data ?? body);
    },

    async poll() {
        try {
            if (!document.hidden) {
                // a failing folder must not stop the state updates
                await this.refreshFolder().catch(
                    error => console.warn("Folder refresh failed:", error));
                await this.refresh();
            }
        } catch (error) {
            console.warn("Live state unavailable:", error);
        } finally {
            setTimeout(() => this.poll(), this.interval);
        }
    },

    async refresh() {
        const commands = gridManager.buttons.map(b => b.getStateCommand()).filter(Boolean);
        const response = await fetch("/deck/state", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ commands: [...new Set(commands)] }),
        });
        // this device was removed from the paired ones
        if (response.status === 401) return window.location.assign("/pair");
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        const { states, app_page, appearance, started } = await response.json();

        // NeoDeck restarted (maybe updated): get the new page, once idle
        if (started !== document.body.dataset.started && !this.isInteracting()) {
            return window.location.reload();
        }

        // a style chosen in the settings shows up on every open deck
        Object.assign(document.body.dataset, appearance);
        gridManager.reflow();

        gridManager.buttons.forEach(button => {
            const command = button.getStateCommand();
            if (command && command in states) button.applyState(states[command]);
        });

        // Act only when the match changes, so manual navigation is respected.
        // While busy the change stays pending.
        if (app_page === this.lastAppPage || this.isBusy()) return;
        this.lastAppPage = app_page;
        if (app_page && (deckNav.isDynamic() || app_page !== window.folder_name)) {
            await deckNav.openPage(app_page);
        }
    },
};

document.addEventListener("DOMContentLoaded", () => liveState.poll());
