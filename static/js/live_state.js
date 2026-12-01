// live_state.js
// Polls the server to keep toggles and sliders in sync with the PC, and to
// switch pages when the focused application changes.

const liveState = {
    interval: 1000,
    lastAppPage: null,

    // Never switch pages under the user while they are editing or interacting.
    isBusy() {
        return window.menu_open || Boolean(document.querySelector(
            "dialog[open], .folder-config, #vt-keyboard-dialog, .holding"
        ));
    },

    async poll() {
        try {
            if (!document.hidden) await this.refresh();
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
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        const { states, app_page } = await response.json();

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
