"""
Unit tests for RecentManager (core/files layer).

The storage path is injected per test (Dependency Inversion), so no
real application data is ever touched.
"""
import json

from core.files.recent_manager import DEFAULT_FILE_PATH, RecentManager


class TestRecentManagerPersistence:
    """Creation, reading and writing of the JSON store."""

    def test_creates_file_on_init(self, tmp_path):
        store = tmp_path / "recent.json"
        RecentManager(file_path=store)

        assert store.exists()
        assert json.loads(store.read_text(encoding="utf-8")) == []

    def test_creates_missing_parent_folder(self, tmp_path):
        store = tmp_path / "nested" / "dir" / "recent.json"
        RecentManager(file_path=store)

        assert store.exists()

    def test_default_path_points_to_project_data_folder(self):
        # Independent of the current working directory (cwd bug fix).
        assert DEFAULT_FILE_PATH.name == "recent_projects.json"
        assert DEFAULT_FILE_PATH.is_absolute()
        assert DEFAULT_FILE_PATH.parent.name == "data"


class TestRecentManagerList:
    """Ordering, deduplication and trimming of the recent list."""

    def test_add_recent_puts_newest_first(self, tmp_path):
        manager = RecentManager(file_path=tmp_path / "recent.json")

        manager.add_recent("a.png")
        manager.add_recent("b.png")

        assert manager.get_recent() == ["b.png", "a.png"]

    def test_add_recent_moves_existing_path_to_top(self, tmp_path):
        manager = RecentManager(file_path=tmp_path / "recent.json")

        manager.add_recent("a.png")
        manager.add_recent("b.png")
        manager.add_recent("a.png")

        assert manager.get_recent() == ["a.png", "b.png"]

    def test_list_is_trimmed_to_max_items(self, tmp_path):
        manager = RecentManager(max_items=3, file_path=tmp_path / "recent.json")

        for i in range(5):
            manager.add_recent(f"file{i}.png")

        assert manager.get_recent() == ["file4.png", "file3.png", "file2.png"]

    def test_remove_recent_drops_path(self, tmp_path):
        manager = RecentManager(file_path=tmp_path / "recent.json")
        manager.add_recent("a.png")
        manager.add_recent("b.png")

        manager.remove_recent("a.png")

        assert manager.get_recent() == ["b.png"]

    def test_remove_recent_ignores_unknown_path(self, tmp_path):
        manager = RecentManager(file_path=tmp_path / "recent.json")
        manager.add_recent("a.png")

        manager.remove_recent("missing.png")

        assert manager.get_recent() == ["a.png"]

    def test_clear_empties_list(self, tmp_path):
        manager = RecentManager(file_path=tmp_path / "recent.json")
        manager.add_recent("a.png")

        manager.clear()

        assert manager.get_recent() == []

    def test_accepts_path_objects(self, tmp_path):
        manager = RecentManager(file_path=tmp_path / "recent.json")

        manager.add_recent(tmp_path / "project.png")

        assert manager.get_recent()[0] == str(tmp_path / "project.png")


class TestRecentManagerRobustness:
    """Corrupted or externally modified files must not crash the app."""

    def test_corrupt_json_returns_empty_list(self, tmp_path):
        store = tmp_path / "recent.json"
        store.write_text("{ not valid json", encoding="utf-8")

        manager = RecentManager(file_path=store)

        assert manager.get_recent() == []

    def test_non_list_json_returns_empty_list(self, tmp_path):
        store = tmp_path / "recent.json"
        store.write_text('{"unexpected": true}', encoding="utf-8")

        manager = RecentManager(file_path=store)

        assert manager.get_recent() == []
