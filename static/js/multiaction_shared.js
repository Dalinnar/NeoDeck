// multiaction_shared.js
// The multi-action editor shown in the Action tab of the button dialog.

function createDragHandlers(dropzone) {
    let draggedContainer = null;

    function handleButtonDragStart(e) {
        draggedContainer = e.currentTarget;
        e.dataTransfer.effectAllowed = "move";
        e.dataTransfer.setData("application/x-reorder", "true");
        draggedContainer.style.opacity = "0.5";
    }

    function handleButtonDragEnd(e) {
        draggedContainer.style.opacity = "1";
        draggedContainer = null;
    }

    function handleButtonDragOver(e) {
        e.preventDefault();
        e.dataTransfer.dropEffect = "move";
        const isReorder = e.dataTransfer.types.includes("application/x-reorder");
        if (!isReorder || !draggedContainer) return;
        const afterElement = getDragAfterElement(dropzone, e.clientY);
        if (afterElement == null) dropzone.appendChild(draggedContainer);
        else dropzone.insertBefore(draggedContainer, afterElement);
    }

    function getDragAfterElement(container, y) {
        const draggableElements = [...container.querySelectorAll(".multiaction_button_container:not(.dragging)")];
        return draggableElements.reduce((closest, child) => {
            const box = child.getBoundingClientRect();
            const offset = y - box.top - box.height / 2;
            if (offset < 0 && offset > closest.offset) return { offset, element: child };
            return closest;
        }, { offset: Number.NEGATIVE_INFINITY }).element;
    }

    return { handleButtonDragStart, handleButtonDragEnd, handleButtonDragOver };
}

// Builds a single draggable button container for the dropzone.
// Used when a button is dropped in (create) or pre-populated (edit).
function buildMultiactionButtonContainer(id, buttonData, localButtonData, dragHandlers) {
    const { handleButtonDragStart, handleButtonDragEnd, handleButtonDragOver } = dragHandlers;

    const createElement = (tag, classes = [], attributes = {}) => {
        const el = document.createElement(tag);
        if (classes.length) el.classList.add(...classes);
        if (attributes.text) el.textContent = attributes.text;
        if (attributes.src) el.src = attributes.src;
        return el;
    };

    const buttonContainer = createElement("div", ["multiaction_button_container"]);
    buttonContainer.draggable = true;
    buttonContainer.addEventListener("dragstart", handleButtonDragStart);
    buttonContainer.addEventListener("dragend", handleButtonDragEnd);
    buttonContainer.addEventListener("dragover", handleButtonDragOver);
    buttonContainer.dataset.buttonId = id;

    const header = createElement("div", ["button_header"]);
    const leftContainer = createElement("div", ["buttondata_container"]);

    const img = createElement("img", [], {
        src: buttonData.style?.image ? `/static/img/${buttonData.style.image}` : "/static/img/key.png"
    });
    img.src = buttonData.style?.image ? `/static/img/${buttonData.style.image}` : "/static/img/key.png";

    const title = createElement("span", ["button_title"], { text: buttonData.ButtonTitle || "Button" });
    leftContainer.appendChild(img);
    leftContainer.appendChild(title);

    const inputsContainer = createElement("div", ["inputs_container"]);

    // Handle slider commands
    if (buttonData.command?.startsWith("!")) {
        buttonData.inputs ??= [];
        let slide_input = buttonData.inputs.find(i => i.name === "_slider_out");
        if (!slide_input) {
            slide_input = {
                TYPE: "input number",
                name: "_slider_out",
                attributes: { min: buttonData.min ?? 0, max: buttonData.max ?? 0 }
            };
            buttonData.inputs.push(slide_input);
        }
        const placeholder = `{${slide_input.name}}`;
        if (!buttonData.command.includes(placeholder)) {
            buttonData.command = buttonData.command.trim() + ` ${placeholder}`;
        }
    }

    // Handle action-based or input-based buttons
    if (buttonData.commands && typeof buttonData.commands === "object" && !buttonData.command && buttonData.actions) {
        buttonData.actions = ["trigger"];
        inputsContainer.appendChild(setup_actions(buttonData));

        const chevron = createElement("span", ["button_chevron"], { text: "▼" });
        chevron.addEventListener("click", () => {
            const isHidden = inputsContainer.classList.contains("hidden");
            inputsContainer.classList.toggle("hidden");
            chevron.textContent = isHidden ? "▼" : "▲";
        });
        leftContainer.appendChild(chevron);
    } else if (buttonData.inputs?.length) {
        buttonData.inputs.forEach(input => inputsContainer.appendChild(createInputField(input)));

        const chevron = createElement("span", ["button_chevron"], { text: "▼" });
        chevron.addEventListener("click", () => {
            const isHidden = inputsContainer.classList.contains("hidden");
            inputsContainer.classList.toggle("hidden");
            chevron.textContent = isHidden ? "▼" : "▲";
        });
        leftContainer.appendChild(chevron);
    }

    const removeBtn = createElement("span", ["buttondata_cancel"], { text: "✖" });
    removeBtn.addEventListener("click", () => buttonContainer.remove());

    header.appendChild(leftContainer);
    header.appendChild(removeBtn);
    buttonContainer.appendChild(header);
    buttonContainer.appendChild(inputsContainer);

    return buttonContainer;
}

const MAX_DELAY_MS = 60000;

// A "wait" step between two commands.
function buildDelayContainer(delayMs, dragHandlers) {
    const container = document.createElement("div");
    container.classList.add("multiaction_button_container", "multiaction_delay");
    container.draggable = true;
    container.addEventListener("dragstart", dragHandlers.handleButtonDragStart);
    container.addEventListener("dragend", dragHandlers.handleButtonDragEnd);
    container.addEventListener("dragover", dragHandlers.handleButtonDragOver);
    container.dataset.delay = "true";

    const title = document.createElement("span");
    title.classList.add("button_title");
    title.textContent = getTranslation("MULTI_DELAY");

    const input = document.createElement("input");
    input.type = "number";
    input.classList.add("delay_ms");
    input.min = 0;
    input.max = MAX_DELAY_MS;
    input.step = 100;
    input.value = delayMs;

    const remove = document.createElement("span");
    remove.classList.add("buttondata_cancel");
    remove.textContent = "✖";
    remove.addEventListener("click", () => container.remove());

    container.append(title, input, remove);
    return container;
}

// A saved command that matches no button in the catalogue.
function buildRawContainer(command, dragHandlers) {
    const container = document.createElement("div");
    container.classList.add("multiaction_button_container");
    container.draggable = true;
    container.addEventListener("dragstart", dragHandlers.handleButtonDragStart);
    container.addEventListener("dragend", dragHandlers.handleButtonDragEnd);
    container.addEventListener("dragover", dragHandlers.handleButtonDragOver);
    container.dataset.command = command;

    const header = document.createElement("div");
    header.classList.add("button_header");
    const title = document.createElement("span");
    title.classList.add("button_title");
    title.textContent = command;
    const remove = document.createElement("span");
    remove.classList.add("buttondata_cancel");
    remove.textContent = "✖";
    remove.addEventListener("click", () => container.remove());

    header.append(title, remove);
    container.appendChild(header);
    return container;
}

// The row for a saved command. It keeps the exact command until the user
// changes one of its inputs.
function buildSavedContainer(command, localButtonData, dragHandlers) {
    let best = null;
    Object.entries(localButtonData).forEach(([id, data]) => {
        if (!data.command || data.command === "__multiaction__") return;
        let template = data.command;
        if (template.startsWith("!") && !template.includes("{_slider_out}")) {
            template = `${template.trim()} {_slider_out}`;
        }
        const match = matchCommand(template, command);
        if (match && (!best || match.score > best.score)) best = { id, data, ...match };
    });

    if (!best) return buildRawContainer(command, dragHandlers);

    const container = buildMultiactionButtonContainer(best.id, best.data, localButtonData, dragHandlers);
    container.dataset.command = command;
    trackUserChanges(container.querySelector(".inputs_container"),
        () => delete container.dataset.command);
    prefillInputs(container, best.values);
    return container;
}

// One ordered list of steps with its dropzone and "add delay" button.
function createSequenceEditor(localButtonData, savedActions = []) {
    const element = document.createElement("div");
    element.classList.add("multiaction_sequence");

    const dropzone = document.createElement("div");
    dropzone.classList.add("multiaction_dropzone");
    dropzone.addEventListener("dragover", (e) => e.preventDefault());

    const dragHandlers = createDragHandlers(dropzone);

    const label = document.createElement("h2");
    label.textContent = getTranslation("MULTI_DROP_HERE");
    label.classList.add("multiaction_dropzone__label");
    dropzone.appendChild(label);

    dropzone.addEventListener("drop", (e) => {
        e.preventDefault();
        if (e.dataTransfer.types.includes("application/x-reorder")) return;
        const id = e.dataTransfer.getData("text/plain");
        const buttonData = localButtonData?.[id];
        if (!buttonData || buttonData.command === "__multiaction__" || buttonData.command?.startsWith("#")) return;
        dropzone.appendChild(buildMultiactionButtonContainer(id, buttonData, localButtonData, dragHandlers));
    });

    savedActions.forEach((action) => {
        if (action.delay_ms !== undefined) {
            dropzone.appendChild(buildDelayContainer(action.delay_ms, dragHandlers));
        } else if (action.command) {
            dropzone.appendChild(buildSavedContainer(action.command, localButtonData, dragHandlers));
        }
    });

    const addDelay = document.createElement("button");
    addDelay.type = "button";
    addDelay.classList.add("add_delay_button");
    addDelay.textContent = getTranslation("MULTI_ADD_DELAY");
    addDelay.addEventListener("click", () =>
        dropzone.appendChild(buildDelayContainer(500, dragHandlers)));

    element.append(dropzone, addDelay);
    return element;
}

function collectSequence(sequence, localButtonData) {
    const actions = [];
    sequence.querySelectorAll(".multiaction_dropzone > .multiaction_button_container").forEach(container => {
        if (container.dataset.delay) {
            const value = parseInt(container.querySelector(".delay_ms").value, 10) || 0;
            actions.push({ delay_ms: Math.min(MAX_DELAY_MS, Math.max(0, value)) });
            return;
        }
        if (container.dataset.command) {
            actions.push({ command: container.dataset.command });
            return;
        }
        const buttonData = localButtonData?.[container.dataset.buttonId];
        if (!buttonData) return;

        const inputs = Object.fromEntries(
            [...container.querySelectorAll("[name]:not([disabled])")].map(i => [i.name, i])
        );
        const replacer = createReplacer(inputs, true);

        if (buttonData.command) {
            actions.push({ command: replacer(buttonData.command) });
        } else if (buttonData.actions && buttonData.commands) {
            actions.push({ command: replacer(inputs.trigger?.value || "") });
        }
    });
    return actions;
}

// The whole multi-action editor: a first sequence and, optionally, a second
// one that runs on every other press.
function createMultiactionEditor(localButtonData, saved = {}) {
    const element = document.createElement("div");
    element.classList.add("multiaction_editor");

    const first = createSequenceEditor(localButtonData, saved.actions || []);

    const toggleLabel = document.createElement("label");
    toggleLabel.classList.add("option_row");
    const toggle = document.createElement("input");
    toggle.type = "checkbox";
    toggle.checked = Boolean(saved.alt_actions?.length);
    const toggleText = document.createElement("span");
    toggleText.textContent = getTranslation("MULTI_ALTERNATE");
    toggleLabel.append(toggle, toggleText);

    const second = createSequenceEditor(localButtonData, saved.alt_actions || []);
    const sync = () => second.classList.toggle("hidden", !toggle.checked);
    toggle.addEventListener("change", sync);
    sync();

    element.append(first, toggleLabel, second);

    // Returns {actions, alt_actions?}, or null if a sequence has no command.
    element.collect = () => {
        const hasCommand = (steps) => steps.some(step => step.command);
        const result = { actions: collectSequence(first, localButtonData) };
        if (!hasCommand(result.actions)) return null;
        if (toggle.checked) {
            result.alt_actions = collectSequence(second, localButtonData);
            if (!hasCommand(result.alt_actions)) return null;
        }
        return result;
    };

    return element;
}
