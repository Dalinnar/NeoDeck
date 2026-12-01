// button_ui.js

const createButtonTemplate = (button_data) => {
    const button_template = document.createElement("div");
    button_template.classList.add("button_template");
    button_template.style.backgroundColor = "#393939";

    const text_div = document.createElement("div");
    text_div.classList.add("button_text_div");

    const button_text = document.createElement("h3");
    button_text.textContent = "";
    button_text.name = "button_text";
    button_text.id = "button_text";
    text_div.appendChild(button_text);
    button_template.appendChild(text_div);

    if (button_data.command === "#monitor") {
        Initialize_monitors();
        const h2 = document.createElement("h2");
        const { collect_data_from } = button_data;

        if (!collect_data_from.includes("{") && !collect_data_from.includes("}")) {
            h2.setAttribute("data_from", collect_data_from ?? "");
        } else {
            const variables = collect_data_from.match(/\{(.*?)\}/g)?.map(v => v.replace(/[{}]/g, "")) || [];
            const updateDataFrom = () => {
                let updatedDataFrom = collect_data_from;
                variables.forEach(variable => {
                    const input = document.querySelector(`[name="${variable}"]`);
                    if (input) {
                        let inputValue = input.value || (input.tagName === "SELECT" && input.options[0]?.value) || "";
                        updatedDataFrom = updatedDataFrom.replace(new RegExp(`{${variable}}`, "g"), inputValue);
                    }
                });
                h2.setAttribute("data_from", updatedDataFrom);
            };
            updateDataFrom();
            variables.forEach(variable => {
                const input = document.querySelector(`[name="${variable}"]`);
                if (input) {
                    input.addEventListener("input", updateDataFrom);
                    if (input.tagName === "SELECT") input.addEventListener("click", updateDataFrom);
                }
            });
        }
        text_div.appendChild(h2);
    }

    if (button_data.command?.startsWith("!")) {
        // Create knob preview instead of slider
        const knobContainer = document.createElement("div");
        knobContainer.style.cssText = `
            position: absolute;
            width: 100%;
            height: 100%;
            display: flex;
            align-items: center;
            justify-content: center;
            pointer-events: none;
        `;
        
        const knob = document.createElement("div");
        knob.classList.add("knob");
        
        const knobInner = document.createElement("div");
        knobInner.classList.add("knob-inner");
        
        const knobDot = document.createElement("div");
        knobDot.classList.add("knob-dot");
        
        const knobLabel = document.createElement("div");
        knobLabel.classList.add("knob-label");
        const minVal = parseFloat(button_data.min) || 0;
        const maxVal = parseFloat(button_data.max) || 100;
        const midValue = Math.round((minVal + maxVal) / 2);
        knobLabel.textContent = midValue.toString();
        
        knobInner.appendChild(knobDot);
        knob.appendChild(knobInner);
        knobContainer.appendChild(knob);
        knobContainer.appendChild(knobLabel);
        
        text_div.style.zIndex = "3";
        button_template.appendChild(knobContainer);
    }

    const img = document.createElement("img");
    let imageSource = button_data.style?.image ?? "empty_img.png";
    imageSource = imageSource || "empty_img.png";
    img.src = imageSource.includes("/") ? imageSource : `/static/img/${imageSource}`;
    img.classList.add("button_image");
    img.style.width = "80%";
    img.style.height = "auto";
    button_template.appendChild(img);

    button_template.addEventListener("click", () => open_image_gallery(img));

    return button_template;
};

const BACKGROUND_PRESETS = [
    "#1e1e1e", "#4e5058", "#5865f2", "#002396", "#1a6b2e", "#7a5c14", "#8b1a1a", "#6a1b9a",
];

// The "Appearance" fields. Their names are what the builders read.
const createCustomizationControls = (button_template, values) => {
    const element = createElement("div", "appearance_fields");

    const input = (type, name, value) => {
        const control = createElement("input");
        control.type = type;
        control.name = name;
        control.value = value;
        return control;
    };

    const label = input("text", "button_text", values.label);
    label.placeholder = getTranslation("LABEL_PLACEHOLDER");

    const background = input("color", "background_color", values.background);
    background.id = "button_color_input";
    const textColor = input("color", "text_color", values.text);
    textColor.id = "text_color_input";

    const presets = createElement("div", "color_presets");
    BACKGROUND_PRESETS.forEach(color => {
        const swatch = createActionButton("color_preset", "", () => {
            background.value = color;
            background.dispatchEvent(new Event("input", { bubbles: true }));
        });
        swatch.style.backgroundColor = color;
        swatch.title = color;
        presets.appendChild(swatch);
    });

    const colors = createElement("div", "color_pair");
    colors.append(createField("COLOR_BACKGROUND", background), createField("COLOR_TEXT", textColor));

    // The builders read the chosen image from the preview itself.
    const image = button_template.querySelector(".button_image");
    const imageButtons = createElement("div", "image_picker");
    imageButtons.append(
        createActionButton("secondary_button", getTranslation("IMAGE_CHANGE"),
            () => open_image_gallery(image)),
        createActionButton("secondary_button", getTranslation("IMAGE_REMOVE"),
            () => image.src = "/static/img/empty_img.png"));

    const size = input("range", "img_size", values.size);
    size.min = "0";
    size.max = "100";
    size.value = values.size;
    const sizeValue = createElement("output", "", `${size.value}%`);
    size.addEventListener("input", () => sizeValue.textContent = `${size.value}%`);
    const sizeRow = createElement("div", "range_row");
    sizeRow.append(size, sizeValue);

    element.append(
        createField("LABEL_TEXT", label),
        colors,
        presets,
        createField("IMAGE", imageButtons),
        createField("IMAGE_SIZE", sizeRow));
    return element;
};

// Keeps the preview showing what the fields describe, in its off or on state.
function bindPreview(dialog, tile) {
    let showOn = false;
    const image = tile.querySelector(".button_image");
    const label = tile.querySelector("#button_text");
    const textDiv = tile.querySelector(".button_text_div");
    const onImage = createElement("img", "preview_on_image");
    tile.appendChild(onImage);

    const named = (name) => dialog.querySelector(`[name="${name}"]`);
    const option = (name) => dialog.querySelector(`[data-option="${name}"]`);

    const render = () => {
        if (!named("background_color")) return;
        const on = showOn && Boolean(option("on_appearance")?.checked);

        tile.style.backgroundColor = on ? option("on_background").value : named("background_color").value;
        textDiv.style.color = on ? option("on_text_color").value : named("text_color").value;
        label.textContent = (on && option("on_text").value) || named("button_text").value;

        const onSource = on ? option("on_image").getAttribute("src") : null;
        const replaced = Boolean(onSource && !onSource.includes("empty_img"));
        if (replaced) onImage.src = onSource;
        onImage.hidden = !replaced;
        image.style.visibility = replaced || image.src.includes("empty_img") ? "hidden" : "";
        image.style.width = onImage.style.width = `${named("img_size").value}%`;
    };

    dialog.addEventListener("input", render);
    dialog.addEventListener("change", render);
    const observer = new MutationObserver(render);
    [image, option("on_image")].filter(Boolean).forEach(
        target => observer.observe(target, { attributes: true, attributeFilter: ["src"] }));
    render();

    return {
        setState(on) {
            showOn = on;
            render();
        },
    };
}

// Global setup_actions - used by generate_button and editors
function setup_actions(button_data) {
    const createElement = (type, className = '', text = '') => {
        const elem = document.createElement(type);
        if (className) elem.classList.add(className);
        if (text) elem.textContent = text;
        return elem;
    };

    const actions = createElement("div");
    const global_inputs_container = createElement("div", "global-inputs-container");

    const select_options = document.createDocumentFragment();
    const noneOption = createElement("option", "", getTranslation("NONE"));
    noneOption.value = "None";
    noneOption.selected = true;
    select_options.appendChild(noneOption);

    if (button_data.commands) {
        Object.entries(button_data.commands).forEach(([key, value]) => {
            const option = createElement("option", "", key);
            option.value = value;
            option.textContent = getTranslation("option_verbose_" + key);
            select_options.appendChild(option);
        });
    }

    if (button_data.inputs && button_data.inputs.length > 0) {
        button_data.inputs
            .filter(input => input.shared === true)
            .forEach(input => {
                const globalInput = { ...input, name: "global_" + input.name };
                const inputContainer = createInputField(globalInput);
                global_inputs_container.appendChild(inputContainer);
            });
    }

    const actions_fragment = document.createDocumentFragment();

    if (button_data.actions && button_data.actions.length > 0) {
        button_data.actions.forEach(action => {
            const action_container = createElement("div", "action-container");
            const label = createElement("label", "command-label", getTranslation("ACTION_NAME_" + action));
            const action_select = createElement("select", "command-select");
            action_select.name = action;
            action_select.appendChild(select_options.cloneNode(true));
            action_select.id = "command-select-" + action;
            action_select.addEventListener("change", function () { update_inputs(this); });

            const inputs_container = createElement("div", "inputs_container");

            if (button_data.inputs && button_data.inputs.length > 0) {
                button_data.inputs
                    .filter(input => input.shared !== true)
                    .forEach(input => {
                        const actionInput = {
                            ...input,
                            name: input.name,
                            label: getTranslation("ACTION_" + input.name),
                            id: action + "_" + input.name
                        };
                        const inputContainer = createInputField(actionInput);
                        inputContainer.style.display = "none";
                        inputContainer.querySelectorAll('input, select, textarea').forEach(elem => {
                            elem.disabled = true;
                            elem.id = action + "_" + input.name;
                            elem.style.display = "block";
                        });
                        inputs_container.appendChild(inputContainer);
                    });
            }

            action_container.append(label, action_select, inputs_container);
            actions_fragment.appendChild(action_container);
        });
    }

    actions.appendChild(actions_fragment);
    actions.appendChild(global_inputs_container);
    return actions;
}