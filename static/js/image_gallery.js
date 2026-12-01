// image_gallery.js
// Picks an image for a button: from the ones available, an upload or a link.

function open_image_gallery(img) {
    document.getElementById("image_dialog")?.remove();

    const dialog = createImageDialog();
    const gallery = dialog.querySelector("#image_gallery");

    const use = (source) => {
        img.src = source;
        dialog.close();
    };

    // ---- header: search and close
    const header = createElement("header", "gallery_header");
    const search = createElement("input", "gallery_search");
    search.type = "search";
    search.placeholder = getTranslation("IMAGE_SEARCH");
    search.addEventListener("input", () => {
        const query = search.value.trim().toLowerCase();
        gallery.querySelectorAll(".gallery-image-container").forEach(item => {
            item.classList.toggle("hidden", !item.title.toLowerCase().includes(query));
        });
    });
    const close = createActionButton("dialog_close", "✕", () => dialog.close());
    close.setAttribute("aria-label", getTranslation("CLOSE"));
    header.append(search, close);

    // ---- link to an image elsewhere
    const linkRow = createElement("div", "gallery_link");
    const link = createElement("input");
    link.type = "url";
    link.placeholder = getTranslation("IMAGE_LINK");
    const useLink = () => { if (link.value.trim()) use(link.value.trim()); };
    link.addEventListener("keydown", (event) => { if (event.key === "Enter") useLink(); });
    linkRow.append(link, createActionButton("secondary_button", getTranslation("IMAGE_USE"), useLink));

    dialog.prepend(header, linkRow);

    const noImage = createElement("div", "no-image", getTranslation("no_image_generic"));
    noImage.addEventListener("click", () => use("/static/img/empty_img.png"));

    const upload = createUploadInput(img, dialog, gallery);
    gallery.append(noImage, upload, createUploadButton(upload));
    (window.image_list || []).forEach(source => gallery.append(createGalleryImage(source, img, dialog)));

    document.body.appendChild(dialog);
    dialog.showModal();
}

function createImageDialog() {
    const dialog = createElement("dialog", "image-dialog");
    dialog.id = "image_dialog";

    const gallery = createElement("div", "image-gallery");
    gallery.id = "image_gallery";

    dialog.appendChild(gallery);
    return dialog;
}

function createUploadInput(img, dialog, gallery) {
    const input = createElement("input");
    input.type = "file";
    input.style.display = "none";
    input.accept = "image/*";

    input.addEventListener("change", async (e) => {
        const file = e.target.files[0];
        if (!file) return;

        const data = await handleFileUpload(file);
        if (!data) return;

        const source = data.file_path.replace(/\\/g, "/");
        if (!window.image_list) window.image_list = [];
        window.image_list.push(source);
        // first among the pictures, after "no image" and the upload controls
        gallery.insertBefore(createGalleryImage(source, img, dialog), gallery.children[3] || null);
    });

    return input;
}

function createUploadButton(input) {
    const button = createElement("div", "upload-button", getTranslation("upload_image_generic"));
    button.addEventListener("click", () => input.click());
    return button;
}

async function handleFileUpload(file) {
    const formData = new FormData();
    formData.append("file", file);
    try {
        const response = await fetch("/upload_file", { method: "POST", body: formData });
        let data = await response.json();
        if (!data.success) throw new Error(data.message || "Upload failed");
        return data;
    } catch (error) {
        console.error("Upload failed:", error);
        return null;
    }
}

function createGalleryImage(imageSrc, img, dialog) {
    const item = createElement("div", "gallery-image-container");
    item.title = imageSrc.split("/").pop(); // what the search matches

    const picture = createElement("img", "gallery-image");
    picture.loading = "lazy";
    picture.src = imageSrc;

    item.addEventListener("click", () => {
        img.src = imageSrc;
        dialog.close();
    });
    item.appendChild(picture);

    if (imageSrc.includes("user_uploads")) {
        const remove = createActionButton("delete-button", "✕", (event) => {
            event.stopPropagation();
            if (!confirm(getTranslation("confirm_delete_image"))) return;
            window.image_list = (window.image_list || []).filter(image => image !== imageSrc);
            item.remove();
            fetch("/delete_file", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ file_path: imageSrc })
            }).catch(error => console.error("Could not delete the image:", error));
        });
        item.appendChild(remove);
    }

    return item;
}
