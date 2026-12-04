"""Tkinter file-dialog gateway.

Keeps the UI toolkit dependency out of the services layer: services only
receive paths, while this module owns the interactive dialogs.
"""

from tkinter import filedialog

IMAGE_FILE_TYPES = [
    ("Image Files", "*.png *.jpg *.jpeg *.bmp"),
    ("PNG", "*.png"),
    ("JPEG", "*.jpg *.jpeg"),
    ("Bitmap", "*.bmp"),
    ("All Files", "*.*"),
]

PROJECT_FILE_TYPES = [
    ("KreoPix Project", "*.kpix"),
    ("All Files", "*.*"),
]

EXPORT_FILE_TYPES = [
    ("PNG", "*.png"),
    ("JPEG", "*.jpg"),
    ("All Files", "*.*"),
]


def ask_open_path() -> str:
    """Ask the user for an image or project path."""

    return filedialog.askopenfilename(
        title="Open",
        filetypes=PROJECT_FILE_TYPES + IMAGE_FILE_TYPES,
    )


def ask_save_project_path() -> str:
    """Ask the user where to store an editable project."""

    return filedialog.asksaveasfilename(
        title="Save Project",
        defaultextension=".kpix",
        filetypes=PROJECT_FILE_TYPES,
    )


def ask_export_image_path() -> str:
    """Ask the user where to export a flattened image."""

    return filedialog.asksaveasfilename(
        title="Export Image",
        defaultextension=".png",
        filetypes=EXPORT_FILE_TYPES,
    )
