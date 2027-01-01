// touch_editor.js
// The Action tab of swipe buttons and radial menus, and how touch buttons are
// saved. Fields here have no `name`: the dialog's builders read named controls.

const SWIPE_SLOTS = ["tap", "up", "down", "left", "right"];
const RADIAL_MAX = 8;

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

function createRadialEditor(data, buttons) {
    const element = createElement("div", "touch_editor");
    const center = createIconSelect(data.icon);
    const list = createElement("div", "touch_editor");
    const add = createActionButton("secondary_button", getTranslation("RADIAL_ADD"), () => addItem({}).open = true);
    const sync = () => add.disabled = list.childElementCount >= RADIAL_MAX;

    const addItem = (item) => {
        const slot = createTouchSlot(item.label || getTranslation("RADIAL_OPTION"), item, buttons);
        const collectSteps = slot.collect;

        const label = createElement("input");
        label.type = "text";
        label.value = item.label || "";
        label.addEventListener("input", () => slot.setTitle(label.value || getTranslation("RADIAL_OPTION")));

        const check = createElement("label", "option_row");
        const confirmation = createElement("input");
        confirmation.type = "checkbox";
        confirmation.checked = Boolean(item.confirm);
        check.append(confirmation, createElement("span", "", getTranslation("RADIAL_CONFIRM")));

        const remove = createActionButton("secondary_button", getTranslation("RADIAL_REMOVE"), () => {
            slot.remove();
            sync();
        });
        slot.querySelector("summary").after(createField("LABEL_TEXT", label));
        slot.append(check, remove);

        slot.collect = () => {
            const collected = collectSteps();
            if (!collected) return null;
            if (confirmation.checked) collected.confirm = true;
            return { label: label.value.trim(), ...collected };
        };
        list.appendChild(slot);
        sync();
        return slot;
    };

    (data.items || []).forEach(addItem);
    element.append(createField("RADIAL_CENTER", center), list, add);

    element.collect = () => {
        const items = [...list.children].map(slot => slot.collect()).filter(Boolean);
        return items.length ? { icon: center.value, items } : null;
    };
    return element;
}

// The editor for a new or saved touch button, or null if it has nothing to set.
function createTouchEditor(template, saved, buttons) {
    const data = saved || template;
    if (template.command === "#swipe") return createSwipeEditor(data.gestures || {}, buttons);
    if (template.command === "#radial") return createRadialEditor(data, buttons);
    return null;
}

// The largest size up to `wanted` that fits on the page at this cell.
function fittingSize(folderData, column, row, [width, height]) {
    const free = (w, h) => column + w - 1 <= folderData.columns && row + h - 1 <= folderData.rows
        && !folderData.buttons.some(b => {
            const endcolumn = Math.max(b.endcolumn ?? 0, b.column + 1);
            const endrow = Math.max(b.endrow ?? 0, b.row + 1);
            return column < endcolumn && column + w > b.column && row < endrow && row + h > b.row;
        });
    const sizes = [[width, height], [Math.min(width, 3), Math.min(height, 2)], [2, 2], [2, 1]];
    return sizes.find(([w, h]) => w <= width && h <= height && free(w, h)) || [1, 1];
}

// Creates a touch button, or replaces `saved` at `index`.
async function saveTouchButton(template, folderName, folderData, column, row, constructorId, saved, index) {
    const dialog = document.getElementById("button_creator_dialog");
    const field = (name) => dialog.querySelector(`.appearance_fields [name="${name}"]`)?.value;
    const image = dialog.querySelector(".button_image").src.replace(window.location.origin, "");

    const [width, height] = saved ? [1, 1] : fittingSize(folderData, column, row, template.size || [1, 1]);
    const obj = {
        command: template.command,
        column,
        row,
        ...(saved ? savedSize(saved, column, row) : { endcolumn: column + width, endrow: row + height }),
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
