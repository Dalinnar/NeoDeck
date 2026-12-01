// button_editor.js

// Editing a button keeps the size it was resized to.
function savedSize(button, column, row) {
    return { endcolumn: button?.endcolumn ?? column + 1, endrow: button?.endrow ?? row + 1 };
}

function setup_regular_edit(button_data, folder_name, folder_data, column, row, savedButton, buttonIndex) {
    const dialog_content = document.querySelector(".dialog_content");
    dialog_content.innerHTML = "";

    const text_generic = document.createElement("input");
    text_generic.name = "button_text";
    text_generic.setAttribute("type", "text");
    text_generic.setAttribute("placeholder", "Button Text");
    text_generic.value = savedButton.btn_text || "";
    text_generic.addEventListener("input", () => {
        const button_text = document.getElementById("button_text");
        button_text.textContent = text_generic.value;
    });
    dialog_content.appendChild(text_generic);

    const command_inputs = document.createElement("div");
    command_inputs.classList.add("command_inputs");
    dialog_content.appendChild(command_inputs);
    const inputsChanged = trackUserChanges(command_inputs);

    if (button_data.commands && typeof button_data.commands === "object" && !button_data.command && button_data.actions) {
        const actionsElement = setup_actions(button_data);
        command_inputs.appendChild(actionsElement);

        setTimeout(() => {
            button_data.actions.forEach(action => {
                if (savedButton[action]) {
                    const select = document.querySelector(`select[name="${action}"]`);
                    if (select) {
                        select.value = savedButton[action];
                        select.dispatchEvent(new Event('change'));
                    }
                }
            });
        }, 100);
    } else {
        button_data.inputs?.forEach(input => command_inputs.appendChild(createInputField(input)));
        const match = button_data.command && savedButton.command &&
            matchCommand(button_data.command, savedButton.command);
        if (match) prefillInputs(command_inputs, match.values);
    }

    const button_template = createButtonTemplate(button_data);
    dialog_content.appendChild(button_template);

    setTimeout(() => {
        const button_text = document.getElementById("button_text");
        button_text.textContent = savedButton.btn_text || "";

        if (savedButton.image && savedButton.image !== "/static/img/empty_img.png") {
            const img = document.querySelector(".button_image");
            img.src = savedButton.image;
        }

        button_template.style.backgroundColor = savedButton.background_color || "#1e1e1e";
        const text_div = document.querySelector(".button_text_div");
        text_div.style.color = savedButton.text_color || "#ffffff";
    }, 50);

    const personalization_div = document.createElement("div");
    personalization_div.classList.add("personalization_settings");
    const { colorLabel, colorInput, text_color_input, sizeSlider } = createCustomizationControls(button_template);

    colorInput.value = savedButton.background_color || "#1e1e1e";
    text_color_input.value = savedButton.text_color || "#ffffff";
    sizeSlider.value = savedButton.image_size || "80";

    personalization_div.append(colorLabel, colorInput, text_color_input);
    dialog_content.appendChild(personalization_div);
    dialog_content.appendChild(sizeSlider);
    dialog_content.appendChild(createButtonOptions(button_data, savedButton));

    const submit_button = document.createElement("button");
    submit_button.textContent = "Update";
    submit_button.classList.add("submit_button");
    submit_button.addEventListener("click", function () {
        // Untouched inputs keep the saved command exactly as it was.
        const keep = inputsChanged() ? null : savedButton;
        if (button_data.commands && typeof button_data.commands === "object" && !button_data.command && button_data.actions) {
            updateActionsButton(button_data, folder_name, folder_data, column, row, savedButton.constructor, buttonIndex, keep);
        } else {
            updateButton(button_data, folder_name, folder_data, column, row, savedButton.constructor, buttonIndex, keep);
        }
        document.getElementById("button_creator_dialog").close();
        window.dialogopen = false;
    });
    dialog_content.appendChild(submit_button);
}

async function updateButton(button_data, folder_name, folder_data, column, row, constructor_id, buttonIndex, keep = null) {
    const dialog = document.getElementById("button_creator_dialog");
    const inputs = Object.fromEntries([...dialog.querySelectorAll("[name]:not([disabled])")].map(input => [input.name, input]));

    const requiredInputs = Object.entries(inputs).filter(([name, input]) => input.required && !input.value);
    if (requiredInputs.length > 0) {
        const missingInputs = requiredInputs.map(([name, input]) => input.placeholder || name).join(", ");
        alert(`Please fill in the following required inputs: ${missingInputs}`);
        return;
    }

    const replacePlaceholders = createReplacer(inputs, false);
    const col = Number(column);
    const r = Number(row);

    const obj = {
        command: replacePlaceholders(button_data.command),
        column: col,
        row: r,
        ...savedSize(folder_data.buttons[buttonIndex], col, r),
        background_color: inputs.background_color?.value || "#1e1e1e",
        text_color: inputs.text_color?.value || "#ffffff",
        btn_text: inputs.button_text?.value,
        toggleable: button_data.toggleable ?? false,
        constructor: constructor_id,
    };

    if (inputs.img_size || !document.querySelector(".button_image").src.includes("/static/img/empty_img.png")) {
        const src = document.querySelector(".button_image").src;
        obj.image = src.startsWith(window.location.origin) ? src.replace(window.location.origin, "") : src;
        obj.image_size = inputs.img_size?.value || "80";
    }

    if (button_data.command === "#monitor") {
        obj.track = button_data.track;
        obj.collect_data_from = replacePlaceholders(button_data.collect_data_from);
    }

    if (button_data.command.startsWith("!")) {
        obj.min = button_data.min;
        obj.max = button_data.max;
    }

    if (keep) {
        obj.command = keep.command;
        if (keep.collect_data_from) obj.collect_data_from = keep.collect_data_from;
    }
    applyButtonOptions(obj);

    await Promise.all(Object.values(inputs).map(async (input) => {
        if (input.type === "file" && input.files.length > 0) {
            const fileData = await handleFileUpload(input.files[0]);
            obj.command = obj.command.replace(new RegExp(`{${input.name}}`, 'g'), fileData?.file_path || "");
        }
    }));

    folder_data.buttons[buttonIndex] = obj;

    try {
        const result = await uploadFolderData(folder_name, folder_data);
        deckNav.showPage(folder_name, result.folder);
    } catch (error) {
        console.error("Error updating button:", error);
    }
}

async function updateActionsButton(button_data, folder_name, folder_data, column, row, constructor_id, buttonIndex, keep = null) {
    const dialog = document.getElementById("button_creator_dialog");
    const inputs = Object.fromEntries([...dialog.querySelectorAll("[name]:not([disabled])")].map(input => [input.name, input]));

    const requiredInputs = Object.entries(inputs).filter(([name, input]) => input.required && !input.value);
    if (requiredInputs.length > 0) {
        const missingInputs = requiredInputs.map(([name, input]) => input.placeholder || name).join(", ");
        alert(`Please fill in the following required inputs: ${missingInputs}`);
        return;
    }

    const replacePlaceholders = createReplacer(inputs, true);
    const col = Number(column);
    const r = Number(row);

    const obj = {
        column: col,
        row: r,
        ...savedSize(folder_data.buttons[buttonIndex], col, r),
        background_color: inputs.background_color?.value || "#1e1e1e",
        text_color: inputs.text_color?.value || "#ffffff",
        btn_text: inputs.button_text?.value,
        constructor: constructor_id,
    };

    if (inputs.img_size || !document.querySelector(".button_image").src.includes("/static/img/empty_img.png")) {
        const src = document.querySelector(".button_image").src;
        obj.image = src.startsWith(window.location.origin) ? src.replace(window.location.origin, "") : src;
        obj.image_size = inputs.img_size?.value || "80";
    }

    applyButtonOptions(obj);

    let hasConfiguredAction = false;

    button_data.actions.forEach(action => {
        if (keep) {
            if (keep[action]) {
                obj[action] = keep[action];
                hasConfiguredAction = true;
            }
            return;
        }
        if (!inputs[action] || inputs[action].value === "None") return;

        hasConfiguredAction = true;
        let command = replacePlaceholders(inputs[action].value);
        let variables = command.match(/\{(.*?)\}/g)?.map(v => v.replace(/[{}]/g, "")) || [];

        let parent = inputs[action].closest('.action-container');
        let inputs_container = parent.querySelector(".inputs_container");

        variables.forEach(variable => {
            let input = inputs_container.querySelector(`[name="${variable}"]`);
            if (!input) input = inputs_container.querySelector(`#${action}_${variable}`);
            if (!input && inputs[`global_${variable}`]) input = inputs[`global_${variable}`];
            if (input) command = command.replace(new RegExp(`{${variable}}`, 'g'), input.value);
        });

        obj[action] = command;
    });

    if (!hasConfiguredAction) {
        alert("Cannot save an empty button. Please configure at least one action.");
        return;
    }

    await Promise.all(Object.values(inputs).map(async (input) => {
        if (input.type === "file" && input.files.length > 0) {
            try {
                const fileData = await handleFileUpload(input.files[0]);
                if (fileData && fileData.file_path) {
                    Object.keys(obj).forEach(key => {
                        if (typeof obj[key] === 'string') {
                            obj[key] = obj[key].replace(new RegExp(`{${input.name.replace('global_', '')}}`, 'g'), fileData.file_path);
                        }
                    });
                }
            } catch (error) {
                console.error(`Error uploading file for ${input.name}:`, error);
            }
        }
    }));

    button_data.actions.forEach(action => {
        if (obj[action] && obj[action].startsWith("!")) {
            obj.min = button_data.min;
            obj.max = button_data.max;
        }
        if (obj[action] && obj[action] === "#monitor") {
            obj.track = button_data.track;
            if (button_data.collect_data_from) {
                obj.collect_data_from = replacePlaceholders(button_data.collect_data_from);
            }
        }
    });

    folder_data.buttons[buttonIndex] = obj;

    try {
        const result = await uploadFolderData(folder_name, folder_data);
        deckNav.showPage(folder_name, result.folder);
    } catch (error) {
        console.error("Error updating actions button:", error);
    }
}

const setup_multiaction_edit = (button_data, folder_name, folder_data, column, row, savedButton, buttonIndex, constructor_id) => {
    const dialog = document.getElementById("button_creator_dialog");
    const dialog_content = document.querySelector(".dialog_content");
    dialog_content.innerHTML = "";

    const localButtonData = structuredClone(window.buttonData || {});

    dialog_content.appendChild(createMultiactionEditor(localButtonData, savedButton));

    const button_template = createButtonTemplate(button_data);
    dialog_content.appendChild(button_template);

    setTimeout(() => {
        const button_text = document.getElementById("button_text");
        if (button_text) button_text.textContent = savedButton.btn_text || "";

        if (savedButton.image && savedButton.image !== "/static/img/empty_img.png") {
            const img = document.querySelector(".button_image");
            if (img) img.src = savedButton.image;
        }

        button_template.style.backgroundColor = savedButton.background_color || "#1e1e1e";
        const text_div = document.querySelector(".button_text_div");
        if (text_div) text_div.style.color = savedButton.text_color || "#ffffff";
    }, 50);

    const createElement = (tag, classes = [], attributes = {}) => {
        const el = document.createElement(tag);
        if (classes.length) el.classList.add(...classes);
        if (attributes.text) el.textContent = attributes.text;
        return el;
    };

    const personalization_div = createElement("div", ["personalization_settings"]);
    const { colorLabel, colorInput, text_color_input, sizeSlider } = createCustomizationControls(button_template);

    colorInput.value = savedButton.background_color || "#1e1e1e";
    text_color_input.value = savedButton.text_color || "#ffffff";
    sizeSlider.value = savedButton.image_size || "80";

    personalization_div.append(colorLabel, colorInput, text_color_input);
    dialog_content.appendChild(personalization_div);
    dialog_content.appendChild(sizeSlider);
    dialog_content.appendChild(createButtonOptions(button_data, savedButton));

    const submit_button = createElement("button", ["submit_button"], { text: "Update" });
    submit_button.addEventListener("click", () => {
        if (!updateMultiactionButton()) return;
        dialog.close();
        window.dialogopen = false;
    });
    dialog_content.appendChild(submit_button);

    // Returns false, leaving the dialog open, when a sequence is empty.
    function updateMultiactionButton() {
        const inputs = Object.fromEntries(
            [...dialog.querySelectorAll("[name]:not([disabled])")].map(input => [input.name, input])
        );

        const sequences = dialog.querySelector(".multiaction_editor").collect();
        if (!sequences) {
            alert(getTranslation("MULTI_EMPTY"));
            return false;
        }
        const obj = {
            command: "__multiaction__",
            column,
            row,
            ...savedSize(savedButton, column, row),
            btn_text: inputs.button_text?.value ?? savedButton.btn_text,
            background_color: inputs.background_color?.value || "#1e1e1e",
            text_color: inputs.text_color?.value || "#ffffff",
            constructor: constructor_id ?? savedButton.constructor,
            ...sequences
        };

        if (inputs.img_size || !document.querySelector(".button_image").src.includes("empty_img")) {
            const src = document.querySelector(".button_image").src;
            obj.image = src.startsWith(window.location.origin) ? src.replace(window.location.origin, "") : src;
            obj.image_size = inputs.img_size?.value || "80";
        }

        applyButtonOptions(obj);
        folder_data.buttons[buttonIndex] = obj;

        uploadFolderData(folder_name, folder_data)
            .then(result => deckNav.showPage(folder_name, result.folder))
            .catch(error => console.error("Error saving multi-action:", error));
        return true;
    }
};
