// utils.js

// What an input puts in a command; null for a file that has not been uploaded.
function inputValue(input) {
    if (input.type === "checkbox") return input.checked;
    // the browser only reveals a made-up path, so use where it was uploaded
    if (input.type === "file") return input.dataset.path ?? null;
    return input.value ?? "";
}

// Uploads the files chosen in `container`, before a command is built from it.
// Returns the first input whose file could not be uploaded, or null.
async function uploadChosenFiles(container) {
    for (const input of container.querySelectorAll('input[type="file"][name]:not([disabled])')) {
        if (!input.files.length) continue;
        const data = await handleFileUpload(input.files[0]);
        if (!data?.file_path) return input;
        input.dataset.path = data.file_path;
    }
    return null;
}

// The command chosen in one gesture's list, filled with that gesture's own
// fields, then the shared ones. Several gestures may have a field of one name,
// so these can't be looked up by name across the dialog.
function actionCommand(select, inputs) {
    const own = select.closest(".action-container").querySelector(".inputs_container");
    return select.value.replace(/\{([a-zA-Z0-9_-]+)\}/g, (match, name) => {
        const input = own.querySelector(`[name="${name}"]:not([disabled])`) || inputs[`global_${name}`];
        return input ? inputValue(input) ?? match : match;
    });
}

function createReplacer(inputs, useGlobalFallback = false) {
    return (str) => {
        return str.replace(/\{([a-zA-Z0-9_-]+)\}/g, (match, name) => {
            let key = name;
            if (useGlobalFallback && !inputs[key]) {
                key = `global_${name}`;
            }
            const input = inputs[key];
            if (!input) return match; // no lo toques si no es un placeholder tuyo
            return inputValue(input) ?? match;
        });
    };
}

function get_data_from_url(url) {
    return fetch(url)
        .then(response => response.json())
        .then(data => data)
        .catch(error => console.error(error));
}

function update_inputs(selectElement) {
    const parent = selectElement.parentElement;
    const selected_option = selectElement.options[selectElement.selectedIndex];
    const variables = selected_option.value.match(/\{(.*?)\}/g)?.map(v => v.replace(/[{}]/g, "")) || [];

    parent.querySelectorAll(':scope > .inputs_container > div').forEach(container => {
        const inputElements = container.querySelectorAll('input, select, textarea');
        if (inputElements.length > 0) {
            const inputElement = inputElements[0];
            const inputName = inputElement.name;
            const shouldShow = variables.includes(inputName);

            container.style.display = shouldShow ? "block" : "none";
            inputElement.disabled = !shouldShow;

            if (!shouldShow) {
                if (inputElement.tagName === "INPUT" || inputElement.tagName === "TEXTAREA") {
                    inputElement.value = "";
                } else if (inputElement.tagName === "SELECT" && inputElement.options.length > 0) {
                    inputElement.selectedIndex = 0;
                }
            }
        }
    });
}