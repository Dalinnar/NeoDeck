// input_factory.js

const humanize = (name) => {
    const words = String(name).replace(/[_-]+/g, " ").trim();
    return words.charAt(0).toUpperCase() + words.slice(1);
};

// The first readable label available, never a raw translation key.
function inputLabel(input) {
    const find = (value) => value && translations[`input_label__${value.replace(/\s+/g, "_")}`];
    const isKey = (value) => /^(input_label__|ACTION_)|_input\d+$/.test(value);
    const own = input.label && !isKey(input.label) ? input.label : null;
    return find(own) || own || find(input.name) || humanize(input.name);
}

// Optional explanation under a field, from "input_help__<name>".
function appendHelp(container, input) {
    const help = translations[`input_help__${input.name}`];
    if (!help) return;
    const element = document.createElement("small");
    element.classList.add("input_help");
    element.textContent = help;
    container.appendChild(element);
}

const createInputField = (input) => {
    if (input.TYPE === "sys folder" || input.TYPE === "sys file") {
        return makeDependant(createSysInputField(input), input);
    }
    if (input.TYPE == "macro_rec") {
        return makeDependant(createMacroInput(input), input);
    }

    let [element, type] = input.TYPE.split(" ");

    if (!input.name) alert("Input name is undefined");

    const label = document.createElement("label");
    label.textContent = inputLabel(input);

    const _input = document.createElement(element);
    _input.name = input.name;

    Object.entries(input.attributes ?? {}).forEach(([k, v]) => _input.setAttribute(k, v));

    if (input.required) _input.required = true;
    if (element === "input" && type) _input.setAttribute("type", type);
    if (input.id) _input.id = input.id;
    if (input.placeholder) _input.setAttribute("placeholder", input.placeholder);
    if (type === "file" && input.file_type) _input.accept = input.file_type;
    if (element === "textarea") _input.rows = 3;
    if (element === "select") setupSelectInput(_input, input);
    if (element === "input" && type === "checkbox") setupCheckboxInput(_input, input);

    const container = document.createElement("div");
    container.classList.add("input-container");

    container.appendChild(label);
    container.appendChild(_input);
    if (type === "checkbox") container.classList.add("checkbox_row");
    appendHelp(container, input);
    return makeDependant(container, input);
};

// A field with `dependant_on` starts hidden, until the select that offers that
// value (or the checkbox of that name) asks for it.
function makeDependant(container, input) {
    if (input.dependant_on) {
        container.style.display = "none";
        container.setAttribute("data-dependant", input.dependant_on);
    }
    return container;
}

const createSysInputField = (input) => {
    const container = document.createElement("div");
    container.classList.add("input-container");

    const label = document.createElement("label");
    label.textContent = inputLabel(input);

    const inputWrapper = document.createElement("div");
    inputWrapper.classList.add("sys-input-wrapper");
    inputWrapper.style.display = "flex";

    const _input = document.createElement("input");
    _input.name = input.name;
    _input.type = "text";
    _input.readOnly = true;
    _input.style.flexGrow = "1";
    if (input.id) _input.id = input.id;
    if (input.required) _input.required = true;
    _input.placeholder = input.placeholder || "";

    const browseButton = document.createElement("button");
    browseButton.textContent = getTranslation("BROWSE");
    browseButton.type = "button";
    browseButton.classList.add("browse-button");

    browseButton.addEventListener("click", async () => {
        try {
            const endpoint = input.TYPE === "sys folder" ? "/get_sysfolder" : "/get_sysfile";
            const response = await fetch(endpoint);
            if (!response.ok) throw new Error(`HTTP error! Status: ${response.status}`);
            const data = await response.json();
            if (data && data.path) {
                _input.readOnly = false;
                _input.value = data.path;
                _input.readOnly = true;
                _input.dispatchEvent(new Event("change", { bubbles: true }));
            }
        } catch (error) {
            console.error("Error fetching system path:", error);
            alert(`Failed to get ${input.TYPE === "sys folder" ? "folder" : "file"} path. Please try again.`);
        }
    });

    inputWrapper.appendChild(_input);
    inputWrapper.appendChild(browseButton);
    container.appendChild(label);
    container.appendChild(inputWrapper);
    return container;
};

const createMacroInput = (input) => {
    const container = document.createElement("div");
    container.classList.add("input-container");

    const label = document.createElement("label");
    label.textContent = inputLabel(input);

    const hiddenInput = document.createElement("textarea");
    hiddenInput.name = input.name;
    hiddenInput.classList.add("macro-hidden-input");
    if (input.id) hiddenInput.id = input.id;

    const macroDisplay = document.createElement("div");
    macroDisplay.classList.add("macro-recorder");
    macroDisplay.setAttribute("tabindex", "0");

    const placeholder = document.createElement("span");
    placeholder.textContent = getTranslation("MACRO_RECORD");
    placeholder.classList.add("macro-placeholder");
    macroDisplay.appendChild(placeholder);

    let isRecording = false;
    let recordedItems = [];
    let heldKeys = new Set();
    let currentCombo = null;

    const DEFAULT_DELAY_MS = 10;
    const MODIFIERS = ["Control", "Alt", "Shift", "Meta"];
    const MODIFIER_LABELS = { Control: "Ctrl", Alt: "Alt", Shift: "Shift", Meta: "Meta" };

    const updateHiddenInput = () => {
        const serialized = recordedItems.map(item =>
            item.type === "combo" ? item.value : `@wait_${item.ms}ms`
        );
        hiddenInput.value = JSON.stringify(serialized);
        hiddenInput.dispatchEvent(new Event("change", { bubbles: true }));
    };

    const buildComboFromHeld = () => {
        if (heldKeys.size === 0) return null;
        const modifiers = MODIFIERS.filter(m => heldKeys.has(m));
        const normal = [...heldKeys].filter(k => !MODIFIERS.includes(k)).map(k => k === " " ? "Space" : k);
        const parts = [...modifiers.map(m => MODIFIER_LABELS[m]), ...normal];
        return parts.length > 0 ? parts.join("+") : null;
    };

    const createDelayTag = (item, index) => {
        const tag = document.createElement("span");
        tag.classList.add("macro-delay-tag");

        const downBtn = document.createElement("button");
        downBtn.textContent = "▾";
        downBtn.classList.add("macro-delay-btn");
        downBtn.type = "button";

        const valueSpan = document.createElement("span");
        valueSpan.classList.add("macro-delay-value");
        valueSpan.textContent = `@${item.ms}ms`;

        const upBtn = document.createElement("button");
        upBtn.textContent = "▴";
        upBtn.classList.add("macro-delay-btn");
        upBtn.type = "button";

        const removeBtn = document.createElement("span");
        removeBtn.textContent = "×";
        removeBtn.classList.add("macro-tag-remove");

        const updateValue = (delta) => {
            item.ms = Math.max(0, item.ms + delta);
            valueSpan.textContent = `@${item.ms}ms`;
            updateHiddenInput();
        };

        downBtn.addEventListener("click", (e) => { e.stopPropagation(); updateValue(-10); });
        upBtn.addEventListener("click", (e) => { e.stopPropagation(); updateValue(+10); });

        tag.addEventListener("keydown", (e) => {
            if (e.key === "ArrowUp") { e.preventDefault(); e.stopPropagation(); updateValue(+10); }
            if (e.key === "ArrowDown") { e.preventDefault(); e.stopPropagation(); updateValue(-10); }
        });
        tag.addEventListener("wheel", (e) => {
            e.preventDefault();
            e.stopPropagation();
            updateValue(e.deltaY < 0 ? +10 : -10);
        }, { passive: false });

        removeBtn.addEventListener("click", (e) => {
            e.stopPropagation();
            recordedItems.splice(index, 1);
            renderKeys();
            updateHiddenInput();
        });

        tag.setAttribute("tabindex", "0");
        tag.appendChild(downBtn);
        tag.appendChild(valueSpan);
        tag.appendChild(upBtn);
        tag.appendChild(removeBtn);
        return tag;
    };

    const createComboTag = (item, index) => {
        const tag = document.createElement("span");
        tag.textContent = item.value;
        tag.classList.add("macro-tag");

        const removeBtn = document.createElement("span");
        removeBtn.textContent = "×";
        removeBtn.classList.add("macro-tag-remove");
        removeBtn.addEventListener("click", (e) => {
            e.stopPropagation();
            recordedItems.splice(index, 1);
            renderKeys();
            updateHiddenInput();
        });

        tag.appendChild(removeBtn);
        return tag;
    };

    const renderKeys = () => {
        macroDisplay.innerHTML = "";
        if (recordedItems.length === 0 && !currentCombo) {
            macroDisplay.appendChild(placeholder);
        } else {
            recordedItems.forEach((item, i) => {
                if (item.type === "combo") macroDisplay.appendChild(createComboTag(item, i));
                else macroDisplay.appendChild(createDelayTag(item, i));
            });
            if (currentCombo) {
                const preview = document.createElement("span");
                preview.textContent = currentCombo;
                preview.classList.add("macro-preview-tag");
                macroDisplay.appendChild(preview);
            }
        }
        if (isRecording) {
            const indicator = document.createElement("span");
            indicator.textContent = `● ${getTranslation("MACRO_RECORDING")}`;
            indicator.classList.add("macro-recording-indicator");
            macroDisplay.appendChild(indicator);
            macroDisplay.classList.add("macro-recorder--recording");
        } else {
            macroDisplay.classList.remove("macro-recorder--recording");
        }
    };

    const onKeyDown = (e) => {
        e.preventDefault();
        e.stopPropagation();
        heldKeys.add(e.key);
        currentCombo = buildComboFromHeld();
        renderKeys();
    };

    const onKeyUp = (e) => {
        e.preventDefault();
        e.stopPropagation();
        heldKeys.delete(e.key);
        if (heldKeys.size === 0 && currentCombo) {
            if (recordedItems.length > 0 && recordedItems[recordedItems.length - 1].type === "combo") {
                recordedItems.push({ type: "delay", ms: DEFAULT_DELAY_MS });
            }
            recordedItems.push({ type: "combo", value: currentCombo });
            currentCombo = null;
            renderKeys();
            updateHiddenInput();
        }
    };

    macroDisplay.addEventListener("click", () => {
        isRecording = !isRecording;
        if (isRecording) {
            macroDisplay.addEventListener("keydown", onKeyDown);
            macroDisplay.addEventListener("keyup", onKeyUp);
            macroDisplay.focus();
        } else {
            macroDisplay.removeEventListener("keydown", onKeyDown);
            macroDisplay.removeEventListener("keyup", onKeyUp);
            heldKeys.clear();
            currentCombo = null;
        }
        renderKeys();
    });

    macroDisplay.addEventListener("blur", (e) => {
        if (macroDisplay.contains(e.relatedTarget)) return;
        if (isRecording) {
            isRecording = false;
            macroDisplay.removeEventListener("keydown", onKeyDown);
            macroDisplay.removeEventListener("keyup", onKeyUp);
            heldKeys.clear();
            currentCombo = null;
            renderKeys();
        }
    });

    container.appendChild(label);
    container.appendChild(macroDisplay);
    container.appendChild(hiddenInput);
    return container;
};

const setupSelectInput = (_input, input) => {
    let options = input.options ?? [];
    if (input.options_url) {
        get_data_from_url(input.options_url).then(data => {
            if (Array.isArray(data)) options = [...options, ...data];
            else if (typeof data === 'object' && data !== null) options = { ...(options || {}), ...data };
            else options = data;
            populateSelectOptions(_input, options, false);
            // its dependant fields can only be decided once it has options
            if (!input.dependant_on) toggleDependentFields(_input);
        });
    } else {
        populateSelectOptions(_input, options, true);
    }

    if (!input.dependant_on) {
        _input.addEventListener("change", () => toggleDependentFields(_input));
        setTimeout(() => _input.dispatchEvent(new Event("change")), 0);
    }
};

const setupCheckboxInput = (_input, input) => {
    _input.addEventListener("change", () => {
        const dependantFields = document.querySelectorAll(`[data-dependant="${input.name}"]`);
        dependantFields.forEach(field => {
            field.style.display = _input.checked ? "block" : "none";
        });
    });
};

const populateSelectOptions = (_input, options, useVerbose = true) => {
    _input.innerHTML = "";
    if (Array.isArray(options)) {
        options.forEach((opt, i) => {
            const o = document.createElement("option");
            o.value = opt;
            o.textContent = useVerbose ? translations["select_verbose_" + opt] || humanize(opt) : opt;
            if (i === 0) o.selected = true;
            _input.appendChild(o);
        });
    } else if (typeof options === 'object') {
        Object.entries(options).forEach(([k, v], i) => {
            const o = document.createElement("option");
            o.value = k;
            o.textContent = useVerbose ? translations["select_verbose_" + v] || v : v;
            if (i === 0) o.selected = true;
            _input.appendChild(o);
        });
    }
};

// Shows the fields that depend on this select's value, next to it. Fields that
// depend on another select, or on a checkbox, are left alone.
const toggleDependentFields = (select) => {
    const container = select.closest(".input-container")?.parentElement;
    if (!container) return;
    const values = new Set([...select.options].map(option => option.value));

    container.querySelectorAll(":scope > .input-container[data-dependant]").forEach(field => {
        const value = field.getAttribute("data-dependant");
        if (!values.has(value)) return;

        const visible = value === select.value;
        field.style.display = visible ? "flex" : "none";
        const input = field.querySelector("input, select, textarea");
        if (!input) return;
        input.disabled = !visible;
        if (!visible && input.type !== "checkbox") input.value = "";
    });
};
