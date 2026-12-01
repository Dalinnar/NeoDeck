// deck_nav.js
// Which grid is on screen, and how to get back.
//
// A "page" view is a saved page from pages.json. A "dynamic" view is a
// temporary grid that a plugin (or the volume mixer) passes to updateGrid().
// window.folder_name / window.folder_data always refer to the saved page
// last shown, so editing is disabled while a dynamic view is open.

const deckNav = {
    view: { type: "page", name: null, openerAutoExit: false },
    history: [],
    opener: null, // data of the last pressed navigation button

    init(name, data) {
        this.view = { type: "page", name, openerAutoExit: false };
        this._render(data);
    },

    isDynamic() {
        return this.view.type === "dynamic";
    },

    notePress(buttonData) {
        this.opener = buttonData;
    },

    _takeOpener() {
        const opener = this.opener;
        this.opener = null;
        return opener;
    },

    _remember() {
        this.history.push(this.view);
        if (this.history.length > 30) this.history.shift();
    },

    _render(data) {
        gridManager.updateGrid(data);
    },

    async _fetchPage(name) {
        try {
            const response = await fetch(`/get_page/${encodeURIComponent(name)}`);
            const data = await response.json();
            return response.ok && Array.isArray(data.buttons) ? data : null;
        } catch (error) {
            console.error("Error loading page:", error);
            return null;
        }
    },

    _showView(view, data) {
        this.view = view;
        window.folder_name = view.name;
        window.folder_data = data;
        this._render(data);
    },

    async openPage(name) {
        const opener = this._takeOpener();
        const data = await this._fetchPage(name);
        if (!data) return false;

        const samePage = this.view.type === "page" && this.view.name === name;
        if (!samePage) this._remember();

        const openerAutoExit = samePage ? this.view.openerAutoExit : Boolean(opener?.auto_exit);
        this._showView({ type: "page", name, openerAutoExit }, data);
        return true;
    },

    // A temporary grid. Without a navigation press, it refreshes the one
    // already open instead of stacking a copy.
    openDynamic(data) {
        const opener = this._takeOpener();
        if (!data || !Array.isArray(data.buttons)) return;

        if (this.isDynamic() && !opener) {
            this.view = { ...this.view, data };
        } else {
            this._remember();
            this.view = { type: "dynamic", data, openerAutoExit: Boolean(opener?.auto_exit) };
        }
        this._render(data);
    },

    // A newer version of the open dynamic folder (see its "refresh_url").
    // The view object is kept, so auto-exit still recognizes it.
    refreshDynamic(view, data) {
        if (view !== this.view || !Array.isArray(data?.buttons)) return;
        if (JSON.stringify(data) === JSON.stringify(view.data)) return;
        view.data = data;
        this._render(data);
    },

    // Re-render a saved page after it was edited, if it is the one on screen.
    showPage(name, data) {
        if (name !== window.folder_name) return;
        window.folder_data = data;
        if (!this.isDynamic()) this._render(data);
    },

    async back() {
        this._takeOpener();

        while (this.history.length) {
            const view = this.history.pop();
            if (view.type === "dynamic") {
                this.view = view;
                this._render(view.data);
                return true;
            }
            const data = await this._fetchPage(view.name);
            if (data) { // skip pages deleted in the meantime
                this._showView(view, data);
                return true;
            }
        }

        // Nothing to go back to: reload the current saved page.
        const name = window.folder_name;
        const data = await this._fetchPage(name);
        if (!data) return false;
        this._showView({ type: "page", name, openerAutoExit: false }, data);
        return true;
    },

    // Called after a button action succeeds. `pressedView` is the view the
    // button belonged to, so a slow command cannot close a different folder.
    autoExit(pressedView) {
        if (pressedView !== this.view) return;
        const data = this.isDynamic() ? this.view.data : window.folder_data;
        if (this.view.openerAutoExit || data?.auto_exit) this.back();
    },
};
