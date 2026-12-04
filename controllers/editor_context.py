"""Narrow interface shared by controller components.

Components depend on this context instead of the full :class:`AppController`,
which keeps them decoupled from navigation and from each other.
"""

from __future__ import annotations

from typing import Callable

from controllers.session_manager import SessionManager


class EditorContext:
    """Services and UI callbacks needed by the controller components."""

    def __init__(
        self,
        sessions: SessionManager,
        refresh_canvas: Callable[[], None],
        refresh_layers: Callable[[], None],
        notify_tabs: Callable[[], None],
        sync_tools: Callable[[], None],
        is_editor_screen: Callable[[], bool],
        current_screen: Callable[[], object],
    ):
        self.sessions = sessions
        self.refresh_canvas = refresh_canvas
        self.refresh_layers = refresh_layers
        self.notify_tabs = notify_tabs
        self.sync_tools = sync_tools
        self.is_editor_screen = is_editor_screen
        self.current_screen = current_screen

    @property
    def state(self):
        """Active document state."""

        return self.sessions.state

    @property
    def history(self):
        """Active command history, or None with no open tab."""

        return self.sessions.history
