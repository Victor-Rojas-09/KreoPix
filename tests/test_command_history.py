"""
Unit tests for the undo/redo command history (services/history layer).

Uses a fake command implementing the DocumentCommand interface
(Programming to an Interface) so the history is tested in isolation.
"""
from services.history import CommandHistory, DocumentCommand


class FakeCommand(DocumentCommand):
    """Records undo/redo calls to verify stack behaviour."""

    def __init__(self, label: str = "cmd"):
        self.label = label
        self.undo_calls = 0
        self.redo_calls = 0

    @property
    def description(self) -> str:
        return self.label

    def undo(self) -> None:
        self.undo_calls += 1

    def redo(self) -> None:
        self.redo_calls += 1


class TestCommandHistory:
    """Behaviour of CommandHistory stacks."""

    def test_starts_empty(self):
        history = CommandHistory()
        assert not history.can_undo()
        assert not history.can_redo()
        assert history.undo() is False
        assert history.redo() is False

    def test_push_makes_command_undoable(self):
        history = CommandHistory()
        cmd = FakeCommand()
        history.push(cmd)

        assert history.can_undo()
        assert history.undo() is True
        assert cmd.undo_calls == 1
        assert history.can_redo()

    def test_undo_redo_roundtrip(self):
        history = CommandHistory()
        cmd = FakeCommand()
        history.push(cmd)

        history.undo()
        history.redo()

        assert cmd.undo_calls == 1
        assert cmd.redo_calls == 1
        assert history.can_undo()
        assert not history.can_redo()

    def test_push_clears_redo_stack(self):
        history = CommandHistory()
        first = FakeCommand("first")
        second = FakeCommand("second")

        history.push(first)
        history.undo()
        assert history.can_redo()

        history.push(second)
        assert not history.can_redo()
        assert history.undo() is True

    def test_max_steps_limits_undo_depth(self):
        history = CommandHistory(max_steps=3)
        commands = [FakeCommand(str(i)) for i in range(5)]
        for cmd in commands:
            history.push(cmd)

        undone = 0
        while history.undo():
            undone += 1

        assert undone == 3

    def test_clear_drops_all_history(self):
        history = CommandHistory()
        history.push(FakeCommand())
        history.undo()

        history.clear()

        assert not history.can_undo()
        assert not history.can_redo()

    def test_description_defaults_to_class_name(self):
        class BareCommand(DocumentCommand):
            def undo(self) -> None:
                pass

            def redo(self) -> None:
                pass

        assert BareCommand().description == "BareCommand"
        assert FakeCommand("label").description == "label"
