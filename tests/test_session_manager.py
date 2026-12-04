"""Tab/session bookkeeping without any GUI dependency."""

from core.image.image_format import ImageFormat
from controllers.session_manager import SessionManager


def _document(name_layer=True):
    document = ImageFormat(10, 10)
    if name_layer:
        document.add_layer("Layer 1")
    return document


class TestSessionManager:
    def test_empty_state_has_no_document(self):
        sessions = SessionManager()

        assert not sessions.has_sessions()
        assert not sessions.state.has_format()
        assert sessions.history is None
        assert sessions.active_session() is None

    def test_add_session_activates_it(self):
        sessions = SessionManager()
        document = _document()

        sessions.add_session(document, "First", "/tmp/first.png")

        assert sessions.has_sessions()
        assert sessions.active_index == 0
        assert sessions.state.has_format()
        assert sessions.state.selected_layer_index == 1

    def test_second_session_becomes_active(self):
        sessions = SessionManager()
        sessions.add_session(_document(), "First", None)

        sessions.add_session(_document(), "Second", None)

        assert sessions.active_index == 1
        assert len(sessions.get_sessions()) == 2

    def test_activate_validates_index(self):
        sessions = SessionManager()
        sessions.add_session(_document(), "First", None)

        assert sessions.activate(0) is True
        assert sessions.activate(5) is False
        assert sessions.activate(-1) is False

    def test_close_active_selects_previous_tab(self):
        sessions = SessionManager()
        sessions.add_session(_document(), "First", None)
        sessions.add_session(_document(), "Second", None)

        assert sessions.close(1) is True
        assert sessions.active_index == 0

    def test_close_tab_before_active_decrements_index(self):
        sessions = SessionManager()
        sessions.add_session(_document(), "First", None)
        sessions.add_session(_document(), "Second", None)
        sessions.activate(1)

        assert sessions.close(0) is True
        assert sessions.active_index == 0

    def test_invalid_close(self):
        sessions = SessionManager()
        sessions.add_session(_document(), "First", None)

        assert sessions.close(3) is False

    def test_clear_resets_everything(self):
        sessions = SessionManager()
        sessions.add_session(_document(), "First", None)

        sessions.clear()

        assert not sessions.has_sessions()
        assert sessions.active_index == 0
        assert not sessions.state.has_format()

    def test_viewport_is_stored_on_active_session(self):
        sessions = SessionManager()
        sessions.add_session(_document(), "First", None)

        sessions.update_viewport(2.0, 10.0, -5.0)

        session = sessions.active_session()
        assert session.zoom_factor == 2.0
        assert session.offset_x == 10.0
        assert session.offset_y == -5.0
