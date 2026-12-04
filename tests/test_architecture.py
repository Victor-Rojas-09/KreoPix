"""Layering rules: core stays pure and services stay UI-agnostic."""

import ast
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

OUTER_LAYERS = ("services", "ui", "controllers")


def _imported_modules(path: Path):
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))

    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            if node.module and node.level == 0:
                yield node.module
        elif isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.name


class TestLayerDependencies:
    def test_core_does_not_import_outer_layers(self):
        violations = []

        for path in (PROJECT_ROOT / "core").rglob("*.py"):
            for module in _imported_modules(path):
                if module.startswith(OUTER_LAYERS):
                    violations.append(f"{path.relative_to(PROJECT_ROOT)} -> {module}")

        assert violations == []

    def test_services_do_not_import_tkinter_or_ui(self):
        violations = []

        for path in (PROJECT_ROOT / "services").rglob("*.py"):
            for module in _imported_modules(path):
                if module == "tkinter" or module.startswith("tkinter."):
                    violations.append(f"{path.relative_to(PROJECT_ROOT)} -> {module}")
                elif module == "ui" or module.startswith("ui."):
                    violations.append(f"{path.relative_to(PROJECT_ROOT)} -> {module}")

        assert violations == []
