"""
Persistence for the list of recently opened projects.

Stores a JSON list of file paths, newest first. The storage location is
resolved from the project root (not from the current working directory)
and can be injected, which keeps this class testable and decoupled.
"""
from __future__ import annotations

import json
from pathlib import Path

# data/recent_projects.json at the project root:
# core/files/recent_manager.py -> parents[0]=core/files, parents[1]=core, parents[2]=root
DEFAULT_FILE_PATH = Path(__file__).resolve().parents[2] / "data" / "recent_projects.json"


class RecentManager:
    """Manages the list of recently opened projects.

    Single responsibility: JSON persistence of recent paths only.
    All I/O goes through a ``Path`` that defaults to the project root but
    can be overridden via the constructor (Dependency Inversion), so tests
    can point it at a temporary directory without touching real data.
    """

    def __init__(self, max_items: int = 10, file_path: str | Path | None = None):
        """
        Args:
            max_items: Maximum number of paths kept in the list.
            file_path: Optional storage location. Defaults to
                ``data/recent_projects.json`` at the project root.
        """
        self.max_items = max(1, int(max_items))
        self.file_path = Path(file_path) if file_path else DEFAULT_FILE_PATH
        self._ensure_file()

    # ==========================================================
    # Internal I/O helpers
    # ==========================================================

    def _ensure_file(self) -> None:
        """Create the JSON file (and its parent folder) if it does not exist."""

        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        if not self.file_path.exists():
            self._write([])

    def _read(self) -> list:
        """Read the stored list; returns an empty list on missing/corrupt data."""

        try:
            with open(self.file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, list) else []
        except (json.JSONDecodeError, OSError):
            return []

    def _write(self, paths: list) -> None:
        """Persist the list as UTF-8 JSON."""

        with open(self.file_path, "w", encoding="utf-8") as f:
            json.dump(paths, f, ensure_ascii=False, indent=2)

    # ==========================================================
    # Public API
    # ==========================================================

    def get_recent(self) -> list:
        """Return the list of recent project paths (newest first)."""

        return self._read()

    def add_recent(self, path: str | Path) -> None:
        """
        Add a project path to the top of the list.
        Moves it up if it already exists and trims the list to ``max_items``.
        """

        path = str(path)
        recent = self._read()

        if path in recent:
            recent.remove(path)

        recent.insert(0, path)
        self._write(recent[: self.max_items])

    def remove_recent(self, path: str | Path) -> None:
        """
        Remove a path from the list (e.g. the file no longer exists).
        Does nothing if the path is not in the list.
        """

        path = str(path)
        recent = self._read()

        if path in recent:
            recent.remove(path)
            self._write(recent)

    def clear(self) -> None:
        """Empty the recent list (e.g. when the user resets history)."""

        self._write([])
