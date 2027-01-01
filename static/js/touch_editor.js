// touch_editor.js
// The Action tab of swipe buttons, and how touch buttons are
// saved. Fields here have no `name`: the dialog's builders read named controls.

const SWIPE_SLOTS = ["tap", "up", "down", "left", "right"];

function createIconSelect(value) {
    const select = createElement("select", "icon_select");
    Object.keys(TOUCH_ICONS).forEach(name => {
        const option = createElement("option", "", name.replace("_", " "));
        option.value = name;
        select.appendChild(option);
    });
    select.value = value in TOUCH_ICONS ? value : "star";
    return select;
}

// A collapsible gesture or option: its icon and the steps it runs.
function createTouchSlot(title, slot, buttons) {
    const element = createElement("details", "touch_slot");
    const summary = createElement("summary");
    const name = createElement("span", "", title);
    summary.appendChild(name);

    const icon = createIconSelect(slot.icon);
    const sequence = createSequenceEditor(buttons, slot.actions || []);
    element.append(summary, createField("TOUCH_ICON", icon), sequence);

    element.collect = () => {
        const actions = collectSequence(sequence, buttons);
        return actions.some(step => step.command) ? { icon: icon.value, actions } : null;
    };
    element.setTitle = (text) => name.textContent = text;
    return element;
}

function createSwipeEditor(gestures, buttons) {
    const element = createElement("div", "touch_editor");
    const slots = SWIPE_SLOTS.map(way => {
        const slot = createTouchSlot(getTranslation(`SWIPE_${way.toUpperCase()}`), gestures[way] || {}, buttons);
        element.appendChild(slot);
        return [way, slot];
    });

    element.collect = () => {
        const result = {};
        slots.forEach(([way, slot]) => {
            const collected = slot.collect();
            if (collected) result[way] = collected;
        });
        return Object.keys(result).length ? { gestures: result } : null;
    };
    return element;
}

// The editor for a new or saved touch button, or null if it has nothing to set.
function createTouchEditor(template, saved, buttons) {
    const data = saved || template;
    if (template.command === "#swipe") return createSwipeEditor(data.gestures || {}, buttons);
    return null;
}

// Creates a touch button, or replaces `saved` at `index`.
async function saveTouchButton(template, folderName, folderData, column, row, constructorId, saved, index) {
    const dialog = document.getElementById("button_creator_dialog");
    const field = (name) => dialog.querySelector(`.appearance_fields [name="${name}"]`)?.value;
    const image = dialog.querySelector(".button_image").src.replace(window.location.origin, "");

    const obj = {
        command: template.command,
        column,
        row,
        ...(saved ? savedSize(saved, column, row) : { endcolumn: column + 1, endrow: row + 1 }),
        background_color: field("background_color") || "#1e1e1e",
        text_color: field("text_color") || "#ffffff",
        btn_text: field("button_text"),
        image,
        image_size: field("img_size") || "60",
        constructor: constructorId,
        ...(dialog.querySelector(".tab_panel[data-panel=action] > .touch_editor")?.collect() || {}),
    };
    applyButtonOptions(obj);

    if (saved) folderData.buttons[index] = obj;
    else folderData.buttons.push(obj);

    try {
        const result = await uploadFolderData(folderName, folderData);
        deckNav.showPage(folderName, result.folder);
    } catch (error) {
        console.error("Error saving the button:", error);
    }
}
