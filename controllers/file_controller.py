"""Open/save/export requests and recent-project bookkeeping."""

import os
from tkinter import messagebox

from services.files.file_service import FileServiceError
from ui.dialogs.file_dialogs import (
    ask_export_image_path,
    ask_open_path,
    ask_save_project_path,
)


class FileController:
    """Orchestrates file dialogs, file service and session creation."""

    def __init__(self, file_service, recent_manager, sessions, open_editor):
        self._file_service = file_service
        self._recent_manager = recent_manager
        self._sessions = sessions
        self._open_editor = open_editor

    def request_open(self):
        """Open an image or project using a file dialog."""

        path = ask_open_path()
        if not path:
            return

        try:
            document = self._file_service.open_from_path(path)
        except FileServiceError as exc:
            messagebox.showerror("Error", str(exc))
            return

        title = os.path.basename(path) or "Untitled"
        self._sessions.add_session(document, title, path)
        self._recent_manager.add_recent(path)
        self._open_editor()

    def request_open_recent(self, path):
        """Open a project from the recent list."""

        try:
            document = self._file_service.open_from_path(path)
        except FileServiceError as exc:
            messagebox.showerror("Error", str(exc))

            if not os.path.exists(path):
                self._recent_manager.remove_recent(path)
            return

        title = os.path.basename(path)
        self._sessions.add_session(document, title, path)
        self._recent_manager.add_recent(path)
        self._open_editor()

    def request_save(self):
        """Save the current project."""

        document = self._sessions.state.get_format()
        if not document:
            return

        path = ask_save_project_path()
        if not path:
            return

        try:
            saved = self._file_service.save_project(document, path)
        except FileServiceError as exc:
            messagebox.showerror("Error", str(exc))
            return

        if saved:
            self._recent_manager.add_recent(saved)

    def request_export(self):
        """Export the current document as a flattened image."""

        document = self._sessions.state.get_format()
        if not document:
            return

        path = ask_export_image_path()
        if not path:
            return

        try:
            self._file_service.export_image(document, path)
        except FileServiceError as exc:
            messagebox.showerror("Error", str(exc))
