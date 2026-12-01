// button_options.js
// Behaviour and "when on" options of the button dialog, plus helpers to show a
// saved command in the dialog's inputs without losing it.

// A labelled row of the dialog. `data-option` marks the controls read by
// applyButtonOptions; none of them has a `name`, because the builders treat
// named controls as command placeholders.
function createField(labelKey, ...controls) {
    const field = createElement("div", "dialog_field");
    field.appendChild(createElement("label", "", getTranslation(labelKey)));
    field.append(...controls);
    return field;
}

function createSwitch(option, labelKey, checked, helpKey) {
    const row = createElement("label", "option_row");
    const input = createElement("input", "switch");
    input.type = "checkbox";
    input.dataset.option = option;
    input.checked = Boolean(checked);

    const text = createElement("span", "option_text");
    text.appendChild(createElement("span", "option_title", getTranslation(labelKey)));
    if (helpKey) text.appendChild(createElement("span", "option_help", getTranslation(helpKey)));

    row.append(input, text);
    return row;
}

// A picture with buttons to choose or remove it.
function createImagePicker(image) {
    const element = createElement("div", "image_picker");
    const choose = () => open_image_gallery(image);
    image.addEventListener("click", choose);
    element.append(
        image,
        createActionButton("secondary_button", getTranslation("IMAGE_CHANGE"), choose),
        createActionButton("secondary_button", getTranslation("IMAGE_REMOVE"),
            () => image.src = "/static/img/empty_img.png"));
    return element;
}

// Returns {behaviour, onAppearance}; either is null if it does not apply.
function createButtonOptions(template, savedButton) {
    // A new button starts with the look its catalogue entry suggests.
    const saved = savedButton ?? { on_appearance: template.on_appearance };
    const command = template.command || "";
    const isMultiaction = command === "__multiaction__";

    const behaviour = createElement("div", "button_options");
    if (command.startsWith("$")) {
        behaviour.appendChild(createSwitch("auto_exit", "OPT_AUTO_EXIT",
            saved.auto_exit, "OPT_AUTO_EXIT_HELP"));
    }
    if (command.startsWith("/") || isMultiaction) {
        behaviour.appendChild(createSwitch("hold_to_confirm", "OPT_HOLD_CONFIRM",
            saved.hold_to_confirm, "OPT_HOLD_CONFIRM_HELP"));
    }

    // For multi-actions this applies while the second sequence is next.
    let onAppearance = null;
    if (template.toggleable || isMultiaction) {
        const on = saved.on_appearance;
        onAppearance = createElement("div", "on_appearance");
        const enabled = createSwitch("on_appearance",
            isMultiaction ? "OPT_ON_APPEARANCE_MULTI" : "OPT_ON_APPEARANCE", on);

        const fields = createElement("div", "on_appearance_fields");

        const text = createElement("input");
        text.type = "text";
        text.value = on?.text || "";
        text.dataset.option = "on_text";

        const color = (option, value) => {
            const input = createElement("input");
            input.type = "color";
            input.value = value;
            input.dataset.option = option;
            return input;
        };
        const colors = createElement("div", "color_pair");
        colors.append(
            createField("OPT_ON_BACKGROUND", color("on_background", on?.background_color || "#1a6b2e")),
            createField("OPT_ON_TEXT_COLOR",
                color("on_text_color", on?.text_color || saved.text_color || "#ffffff")));

        const image = createElement("img", "on_image_preview");
        image.dataset.option = "on_image";
        image.src = on?.image || "/static/img/empty_img.png";

        fields.append(createField("OPT_ON_TEXT", text), colors,
            createField("OPT_ON_IMAGE", createImagePicker(image)));

        const toggle = enabled.querySelector("input");
        const sync = () => fields.classList.toggle("hidden", !toggle.checked);
        toggle.addEventListener("change", sync);
        sync();
        onAppearance.append(enabled, fields);
    }

    return { behaviour: behaviour.childElementCount ? behaviour : null, onAppearance };
}

function applyButtonOptions(obj) {
    const get = (option) => document.querySelector(`#button_creator_dialog [data-option="${option}"]`);

    if (get("auto_exit")?.checked) obj.auto_exit = true;
    if (get("hold_to_confirm")?.checked) obj.hold_to_confirm = true;

    if (get("on_appearance")?.checked) {
        const appearance = {
            text: get("on_text").value,
            background_color: get("on_background").value,
            text_color: get("on_text_color").value,
        };
        const source = get("on_image").getAttribute("src");
        if (source && !source.includes("empty_img")) {
            appearance.image = source.replace(window.location.origin, "");
        }
        obj.on_appearance = appearance;
    }
    return obj;
}

// Reverse of the placeholder substitution: returns {values, score} if
// `command` could have been built from `template`, otherwise null.
function matchCommand(template, command) {
    const parts = template.split(/\{([a-zA-Z0-9_-]+)\}/);
    const escape = (text) => text.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    const pattern = parts.map((part, i) => (i % 2 ? "(.*?)" : escape(part))).join("");
    const match = command.match(new RegExp(`^${pattern}$`, "s"));
    if (!match) return null;

    const values = {};
    parts.filter((_, i) => i % 2).forEach((name, i) => { values[name] = match[i + 1]; });
    const score = parts.filter((_, i) => i % 2 === 0).join("").length;
    return { values, score };
}

// Show saved values in freshly built inputs. Selects go first because they
// show, hide and clear the fields that depend on them.
function prefillInputs(container, values) {
    setTimeout(() => {
        const entries = Object.entries(values)
            .map(([name, value]) => ({ value, fields: [...container.querySelectorAll(`[name="${name}"]`)] }));
        const isSelect = (entry) => entry.fields[0]?.tagName === "SELECT";

        entries.sort((a, b) => isSelect(b) - isSelect(a)).forEach((entry) => {
            const field = entry.fields.find(f => !f.disabled) || entry.fields[0];
            if (!field || field.type === "file") return;
            if (field.type === "checkbox") field.checked = entry.value === "true";
            else if (!entry.value.startsWith("{")) field.value = entry.value;
            if (isSelect(entry)) field.dispatchEvent(new Event("change"));
        });
    }, 300); // options loaded from a URL arrive asynchronously
}

// Returns a function that tells whether the user touched anything inside
// `element`. Programmatic changes (prefill, default selection) do not count.
function trackUserChanges(element, onChange = () => { }) {
    let changed = false;
    const mark = (event) => {
        if (!event.isTrusted) return;
        // Browse buttons and the macro recorder set values from code.
        if (event.type === "click" &&
            !event.target.closest("button, .macro-recorder, .macro-tag-remove")) return;
        changed = true;
        onChange();
    };
    ["input", "change", "click"].forEach(type => element.addEventListener(type, mark, true));
    return () => changed;
}
