"""
Lists user-facing images available to the deck (uploads, temp renders,
bundled static images). Kept separate from deck_data.py because it walks
a different set of folders for a different purpose (populating the image
picker), even though both used to live in the same app/functions.py file.
"""
import os

IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp", ".svg")


def get_image_list():
    folders = [".config/user_uploads", ".temp", "static/img"]
    image_list = []
    for folder in folders:
        for root, dirs, files in os.walk(folder):
            for file in files:
                if file.lower().endswith(IMAGE_EXTENSIONS):
                    normalized_path = os.path.join(root, file).replace("\\", "/")
                    image_list.append(normalized_path)
    return image_list
