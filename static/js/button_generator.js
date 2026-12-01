// button_generator.js

// Opens the dialog for a button dropped from the menu onto an empty cell.
const generate_button = (button_data, folder_name, folder_data, column, row, constructor_id = null) => {
    openButtonDialog({
        template: button_data,
        folderName: folder_name,
        folderData: folder_data,
        column,
        row,
        constructorId: constructor_id,
    });
};
