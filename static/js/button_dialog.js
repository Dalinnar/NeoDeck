// button_dialog.js
// The one dialog used to create and edit every kind of button: a preview that
// stays in view, the fields in tabs (Action, Appearance, Behaviour) and a
// fixed footer. Saving is done by button_builder.js (new buttons) and
// button_editor.js (existing ones), which read the named fields.

const DIALOG_TABS = [
    { id: "action", label: "TAB_ACTION" },
    { id: "appearance", label: "TAB_APPEARANCE" },
    { id: "behaviour", label: "TAB_BEHAVIOUR" },
];

function createElement(tag, className = "", text = "") {
    const element = document.createElement(tag);
    if (className) element.className = className;
    if (text) element.textContent = text;
    return element;
}

function createActionButton(className, text, onClick) {
    const button = createElement("button", className, text);
    button.type = "button";
    button.addEventListener("click", onClick);
    return button;
}

function getButtonDialog() {
    let dialog = document.getElementById("button_creator_dialog");
    if (dialog) return dialog;

    dialog = createElement("dialog", "button_creator_container");
    dialog.id = "button_creator_dialog";
    dialog.addEventListener("close", () => {
        if (!dialog.open) window.dialogopen = false;
    });
    // Only modal dialogs close on Escape by themselves.
    dialog.addEventListener("keydown", (event) => {
        if (event.key === "Escape" && !event.defaultPrevented) dialog.close();
    });
    document.body.appendChild(dialog);
    return dialog;
}

// The multi-action dialog is not modal, so buttons can be dragged into it from
// the menu: keep it over the deck, clear of the menu.
function placeBesideMenu(dialog) {
    const menu = document.querySelector(".menuContainer");
    const available = menu.classList.contains("hidden") ? 0 : menu.getBoundingClientRect().left;
    const fits = available >= 520;
    dialog.classList.toggle("beside_menu", fits);
    dialog.style.setProperty("--space", `${available}px`);
}

function createTabs(panels) {
    const nav = createElement("nav", "dialog_tabs");
    nav.setAttribute("role", "tablist");
    const buttons = {};

    const show = (id) => {
        Object.entries(panels).forEach(([name, panel]) => {
            panel.classList.toggle("hidden", name !== id);
            buttons[name]?.classList.toggle("active", name === id);
            buttons[name]?.setAttribute("aria-selected", name === id);
        });
    };

    const filled = DIALOG_TABS.filter(tab => panels[tab.id].childElementCount);
    filled.forEach(tab => {
        const button = createActionButton("dialog_tab", getTranslation(tab.label), () => show(tab.id));
        button.dataset.tab = tab.id;
        button.setAttribute("role", "tab");
        buttons[tab.id] = button;
        nav.appendChild(button);
    });
    show(filled[0].id);

    return { nav, show };
}

function createStateSwitch(preview) {
    const element = createElement("div", "preview_states");
    const buttons = [false, true].map(on => {
        const button = createActionButton("preview_state",
            getTranslation(on ? "PREVIEW_ON" : "PREVIEW_OFF"), () => select(on));
        button.dataset.state = on ? "on" : "off";
        element.appendChild(button);
        return button;
    });

    const select = (on) => {
        preview.setState(on);
        buttons.forEach((button, i) => button.classList.toggle("active", Boolean(i) === on));
    };
    select(false);

    return { element, select };
}

// What stops the dialog from saving, or null.
function findProblem(dialog, kind, template, keep) {
    const empty = [...dialog.querySelectorAll(".command_inputs [required]:not([disabled])")]
        .find(field => field.type === "file" ? !field.files.length : !field.value);
    if (empty && !keep) return { message: getTranslation("ERROR_REQUIRED"), field: empty };

    if (kind === "actions" && !keep) {
        const configured = template.actions.some(action => {
            const select = dialog.querySelector(`select[name="${action}"]`);
            return select && select.value !== "None";
        });
        if (!configured) return { message: getTranslation("ERROR_EMPTY_ACTIONS") };
    }

    const touch = dialog.querySelector(".tab_panel[data-panel=action] > .touch_editor");
    if (kind === "touch" && touch && !touch.collect()) return { message: getTranslation("TOUCH_EMPTY") };

    if (kind === "multiaction" && !dialog.querySelector(".multiaction_editor").collect()) {
        return { message: getTranslation("MULTI_EMPTY") };
    }
    return null;
}

// Opens the dialog to create a button, or to edit `saved` (at `index`).
function openButtonDialog({ template, folderName, folderData, column, row, constructorId,
    saved = null, index = null }) {
    const kind = template.command === "__multiaction__" ? "multiaction"
        : template.command in ButtonFactory.widgets ? "touch"
        : !template.command && template.commands && template.actions ? "actions"
            : "command";

    const dialog = getButtonDialog();
    if (dialog.open) dialog.close();
    dialog.innerHTML = "";
    // A fresh root per opening, so listeners never pile up on the dialog.
    const root = createElement("div", "dialog_frame");
    dialog.appendChild(root);

    // ---- frame
    const header = createElement("header", "dialog_header");
    const heading = createElement("h2", "dialog_title",
        getTranslation(saved ? "DIALOG_EDIT" : "DIALOG_NEW"));
    if (template.ButtonTitle) heading.append(createElement("span", "dialog_subtitle", template.ButtonTitle));
    const close = createActionButton("dialog_close", "✕", () => dialog.close());
    close.setAttribute("aria-label", getTranslation("CLOSE"));
    header.append(heading, close);

    const body = createElement("div", "dialog_body");
    const aside = createElement("aside", "dialog_preview");
    const main = createElement("div", "dialog_main");
    const content = createElement("div", "dialog_content");
    const panels = {};
    DIALOG_TABS.forEach(({ id }) => {
        panels[id] = createElement("section", "tab_panel");
        panels[id].dataset.panel = id;
        content.appendChild(panels[id]);
    });
    main.appendChild(content);
    body.append(aside, main);

    const footer = createElement("footer", "dialog_footer");
    const error = createElement("p", "dialog_error");
    error.setAttribute("role", "alert");
    footer.appendChild(error);
    root.append(header, body, footer);

    // ---- action tab
    let inputsChanged = () => false;
    if (kind === "multiaction") {
        panels.action.appendChild(
            createMultiactionEditor(structuredClone(window.buttonData || {}), saved || {}));
    } else if (kind === "touch") {
        const editor = createTouchEditor(template, saved, structuredClone(window.buttonData || {}));
        if (editor) panels.action.appendChild(editor);
    } else if (kind === "actions" || template.inputs?.length) {
        const inputs = createElement("div", "command_inputs");
        panels.action.appendChild(inputs);
        inputsChanged = trackUserChanges(inputs);

        if (kind === "actions") {
            inputs.appendChild(setup_actions(template));
        } else {
            template.inputs.forEach(input => inputs.appendChild(createInputField(input)));
        }
    }

    // ---- preview and appearance (the preview reads the action inputs)
    const tile = createButtonTemplate(template);
    aside.appendChild(tile);
    if (kind === "touch") {
        const data = saved || template;
        const icon = template.command === "#nowplaying" ? "music" : data.icon || data.gestures?.tap?.icon;
        tile.insertAdjacentHTML("beforeend", touchIcon(icon, "preview_icon"));
    }
    if (saved) tile.querySelector(".button_image").src = saved.image || "/static/img/empty_img.png";

    panels.appearance.appendChild(createCustomizationControls(tile, {
        label: saved?.btn_text || "",
        background: saved?.background_color || "#1e1e1e",
        text: saved?.text_color || "#ffffff",
        size: saved?.image_size || parseInt(template.style?.image_size, 10) || 80,
    }));

    const { behaviour, onAppearance } = createButtonOptions(template, saved ?? undefined);
    if (onAppearance) panels.appearance.appendChild(onAppearance);
    if (behaviour) panels.behaviour.appendChild(behaviour);

    const preview = bindPreview(root, tile);
    if (onAppearance) {
        const states = createStateSwitch(preview);
        aside.appendChild(states.element);
        // turning the option on shows what it does
        onAppearance.querySelector('[data-option="on_appearance"]')
            .addEventListener("change", (event) => states.select(event.target.checked));
    }

    const tabs = createTabs(panels);
    main.prepend(tabs.nav);

    // ---- saved command values
    if (saved && kind === "actions") {
        setTimeout(() => {
            template.actions.forEach(action => {
                const select = dialog.querySelector(`select[name="${action}"]`);
                if (saved[action] && select) {
                    select.value = saved[action];
                    select.dispatchEvent(new Event("change"));
                }
            });
        }, 100);
    } else if (saved?.command && kind === "command" && template.command) {
        const match = matchCommand(template.command, saved.command);
        if (match) prefillInputs(panels.action, match.values);
    }

    // ---- save
    const showProblem = (problem) => {
        error.textContent = problem.message;
        tabs.show("action");
        problem.field?.classList.add("invalid");
        problem.field?.focus();
    };

    const save = async () => {
        // Untouched inputs keep the saved command exactly as it was.
        const keep = saved && !inputsChanged() ? saved : null;
        const problem = findProblem(dialog, kind, template, keep);

        dialog.querySelectorAll(".invalid").forEach(e => e.classList.remove("invalid"));
        error.textContent = "";
        if (problem) return showProblem(problem);

        submit.disabled = true;
        const failed = await uploadChosenFiles(root);
        submit.disabled = false;
        if (!dialog.open || !root.isConnected) return; // cancelled meanwhile
        if (failed) return showProblem({ message: getTranslation("ERROR_UPLOAD"), field: failed });

        const place = [template, folderName, folderData, column, row];
        if (kind === "touch") {
            saveTouchButton(...place, saved?.constructor ?? constructorId, saved, index);
        } else if (!saved) {
            const build = { multiaction: buildMultiactionButton, actions: buildActions, command: buildButton }[kind];
            build(...place, constructorId);
        } else if (kind === "multiaction") {
            updateMultiactionButton(...place, saved, index);
        } else {
            const update = kind === "actions" ? updateActionsButton : updateButton;
            update(...place, saved.constructor, index, keep);
        }
        // The builders have read the fields by now.
        dialog.close();
    };

    const submit = createActionButton("submit_button", getTranslation("save"), save);
    footer.append(
        createActionButton("cancel_button", getTranslation("CANCEL"), () => dialog.close()),
        submit);

    window.dialogopen = true;
    // buttons are dragged from the menu into these, so they can't be modal
    if (kind === "multiaction" || root.querySelector(".tab_panel > .touch_editor")) {
        placeBesideMenu(dialog);
        dialog.show();
    } else {
        dialog.classList.remove("beside_menu");
        dialog.showModal();
    }
}
