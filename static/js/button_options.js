// button_options.js
// Behaviour options in the create/edit dialog, plus helpers to show a saved
// command in the dialog's inputs without losing it.

// None of these controls has a `name`: the builders treat named controls as
// command placeholders.
function createButtonOptions(template, savedButton) {
    // A new button starts with the look its catalogue entry suggests.
    const saved = savedButton ?? { on_appearance: template.on_appearance };
    const command = template.command || "";
    const isMultiaction = command === "__multiaction__";

    const element = document.createElement("div");
    element.classList.add("button_options");

    const addCheckbox = (parent, option, labelKey, checked) => {
        const label = document.createElement("label");
        label.classList.add("option_row");
        const input = document.createElement("input");
        input.type = "checkbox";
        input.dataset.option = option;
        input.checked = Boolean(checked);
        const text = document.createElement("span");
        text.textContent = getTranslation(labelKey);
        label.append(input, text);
        parent.appendChild(label);
        return input;
    };

    if (command.startsWith("$")) {
        addCheckbox(element, "auto_exit", "OPT_AUTO_EXIT", saved.auto_exit);
    }
    if (command.startsWith("/") || isMultiaction) {
        addCheckbox(element, "hold_to_confirm", "OPT_HOLD_CONFIRM", saved.hold_to_confirm);
    }

    // For multi-actions this applies while the second sequence is next.
    if (template.toggleable || isMultiaction) {
        const on = saved.on_appearance;
        const enabled = addCheckbox(element, "on_appearance",
            isMultiaction ? "OPT_ON_APPEARANCE_MULTI" : "OPT_ON_APPEARANCE", on);

        const fields = document.createElement("div");
        fields.classList.add("on_appearance_fields");

        const addField = (option, labelKey, control) => {
            const label = document.createElement("label");
            label.textContent = getTranslation(labelKey);
            control.dataset.option = option;
            fields.append(label, control);
        };

        const text = document.createElement("input");
        text.type = "text";
        text.value = on?.text || "";
        addField("on_text", "OPT_ON_TEXT", text);

        const background = document.createElement("input");
        background.type = "color";
        background.value = on?.background_color || "#1a6b2e";
        addField("on_background", "OPT_ON_BACKGROUND", background);

        const textColor = document.createElement("input");
        textColor.type = "color";
        textColor.value = on?.text_color || saved.text_color || "#ffffff";
        addField("on_text_color", "OPT_ON_TEXT_COLOR", textColor);

        const image = document.createElement("img");
        image.classList.add("on_image_preview");
        image.src = on?.image || "/static/img/empty_img.png";
        image.addEventListener("click", () => open_image_gallery(image));
        addField("on_image", "OPT_ON_IMAGE", image);

        const sync = () => fields.classList.toggle("hidden", !enabled.checked);
        enabled.addEventListener("change", sync);
        sync();
        element.appendChild(fields);
    }

    return element;
}

function applyButtonOptions(obj) {
    const options = document.querySelector("#button_creator_dialog .button_options");
    if (!options) return obj;
    const get = (option) => options.querySelector(`[data-option="${option}"]`);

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
