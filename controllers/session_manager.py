"""Open editor sessions (tabs) and their per-document state."""

from core.state.app_state import AppState
from controllers.app_editor import EditorSession


class SessionManager:
    """Owns the list of open sessions and the active tab index.

    UI refresh and navigation are intentionally left to the controller
    façade so this class stays a pure, testable state container.
    """

    def __init__(self):
        self._empty_state = AppState()
        self._sessions: list[EditorSession] = []
        self._active_index = 0

    @property
    def state(self) -> AppState:
        """Active tab state, or an empty state when no editor tab exists."""

        if not self._sessions:
            return self._empty_state

        return self._sessions[self._active_index].state

    @property
    def history(self):
        """Command history of the active session, or None when empty."""

        if not self._sessions:
            return None

        return self._sessions[self._active_index].history

    @property
    def active_index(self) -> int:
        """Index of the active session."""

        return self._active_index

    def has_sessions(self) -> bool:
        """Return True when at least one editor tab is open."""

        return bool(self._sessions)

    def active_session(self) -> EditorSession | None:
        """Active editor session, or None if no session exists."""

        if not self._sessions:
            return None

        return self._sessions[self._active_index]

    def get_sessions(self) -> list[EditorSession]:
        """Return a shallow copy of all editor sessions."""

        return list(self._sessions)

    def add_session(self, document, display_title: str, source_path: str | None) -> EditorSession:
        """Append a new tab with a fresh AppState and history."""

        state = AppState()
        state.set_format(document)
        state.set_selected_layer(len(document.get_layers()) - 1)

        session = EditorSession(
            state=state,
            display_title=display_title,
            source_path=source_path,
        )

        self._sessions.append(session)
        self._active_index = len(self._sessions) - 1
        return session

    def activate(self, index: int) -> bool:
        """Switch the active tab. Returns False for an invalid index."""

        if index < 0 or index >= len(self._sessions):
            return False

        self._active_index = index
        return True

    def close(self, index: int) -> bool:
        """Remove a tab by index. Returns False for an invalid index."""

        if index < 0 or index >= len(self._sessions):
            return False

        previous = self._active_index
        self._sessions.pop(index)

        if previous == index:
            self._active_index = min(index, len(self._sessions) - 1)
        elif previous > index:
            self._active_index -= 1

        return True

    def clear(self) -> None:
        """Drop every session and reset the empty state."""

        self._sessions.clear()
        self._active_index = 0
        self._empty_state.clear_format()

    def update_viewport(self, zoom_factor: float, offset_x: float, offset_y: float) -> None:
        """Persist viewport values on the active tab."""

        session = self.active_session()

        if session:
            session.zoom_factor = zoom_factor
            session.offset_x = offset_x
            session.offset_y = offset_y
