# KreoPix

**KreoPix** is an open-source image editing application developed in Python.

The application is built using `tkinter` for the graphical user interface and leverages `Pillow`, `OpenCV-Python`, and `NumPy` for image processing.
It is also organized using a **layered architecture combined with the MVC architectural pattern**, ensuring that each part of the system has a clear and isolated responsibility.

---

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/Victor-Rojas-09/KreoPix.git
cd KreoPix
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Run the application

```bash
python .
```

---

## Project Structure

The codebase follows a **layered MVC** design. Each layer only talks to the layer below it:

```
KreoPix/
├── __main__.py            # Entry point: python .
├── core/                  # Model layer — pure domain logic, no UI dependencies
│   ├── image/             #   Layer, ImageFormat documents
│   ├── state/             #   AppState (current sessions, selection, layers)
│   ├── files/             #   RecentManager (JSON persistence)
│   ├── brush/             #   Brush core and presets
│   ├── library/           #   Reusable algorithms (NumPy/OpenCV only):
│   │   ├── color/         #     adjustments, histogram, curves, channels
│   │   ├── filters/       #     blur, erosion, border detection
│   │   ├── segmentation/  #     thresholding
│   │   └── transform/     #     rotate, resize, crop, flip
│   └── library/...        #   Headless and fully unit-testable
├── services/              # Service layer — application use-cases
│   ├── history/           #   Undo/redo command stack (Command pattern)
│   ├── brushes/           #   brush engine, fill, colour picker
│   ├── color/ merge/ transform/ filters/ selection/
│   ├── images/ files/
├── controllers/           # Controller layer — orchestrates model + services + UI
│   ├── app_root.py        #   bootstrap / dependency wiring (composition root)
│   └── app_controller.py  #   main controller
├── ui/                    # View layer — Tkinter only
│   ├── screens/ dialogs/ layout/ widgets/
│   └── features/          #   canvas, sidebar, toolbar sub-views
└── tests/                 # pytest suite for the headless layers
```

**Design principles applied:**

- **SOLID** — each class has a single responsibility (`Layer` models pixels, `CommandHistory` manages stacks, `FileService` handles I/O), dependencies are injected (e.g. `RecentManager(file_path=...)`), and modules depend on abstractions (`DocumentCommand` ABC).
- **MVC** — `core/` + `services/` are the model, `controllers/` coordinate, `ui/` is the view; the view never contains business logic.
- **Command pattern** — every undoable edit is a `DocumentCommand` with `undo()`/`redo()`.

---

## Development

### Install dev dependencies

```bash
pip install -r requirements-dev.txt
```

### Run the tests

```bash
python -m pytest
```

The test suite covers the headless layers only (no GUI needed):

| Test file | Covers |
|---|---|
| `tests/test_command_history.py` | undo/redo stacks, depth limit, clear |
| `tests/test_layer.py` | `Layer` model, opacity/alpha handling |
| `tests/test_transforms.py` | rotation geometry, up/downscaling, validation |
| `tests/test_color_adjustments.py` | brightness and per-channel adjustments, clipping |
| `tests/test_recent_manager.py` | recent-projects persistence, trimming, corruption recovery |

Tests inject their own storage path (`RecentManager(file_path=...)`), so they never touch the real `data/` folder.

---

## Recent Fixes and Improvements

- **Automated tests (pytest)** — added a 60-test suite for the model/service layers (`requirements-dev.txt`, `pytest.ini`, `tests/`).
- **`RecentManager` rewritten (SOLID/DIP)** —
  - the storage path is resolved from the **project root via `pathlib`**, no longer from the current working directory (fixes crashes when launching the app from another folder);
  - the path is **injectable** through the constructor, keeping the class testable and decoupled;
  - added the missing **`remove_recent()`** method (previously called by `AppController.request_open_recent` but never implemented → `AttributeError` when a recent file was missing);
  - added `clear()` and graceful recovery from corrupted/non-list JSON files instead of crashing.
- **`ImageRotator` bug fix** — floating-point noise (e.g. `cos(90°) ≈ 6e-17`) made `np.ceil` grow the output canvas by 1 px on exact rotations (90°/360°). An epsilon now absorbs the noise.
- **`requirements.txt` re-encoded** — converted from UTF-16 to UTF-8 (some tools could not read it) and removed the redundant `tk==0.1.0` package (Tkinter ships with Python; that PyPI package is unrelated).
- **Repository hygiene** — added `.gitignore` (venv, IDE files, `__pycache__`, `.pytest_cache`) and untracked the runtime-generated `data/recent_projects.json`.
- **README** — fixed the run command (`python -m KreoPix` only works from the parent directory; `python .` is the correct way from the repo root) and documented the architecture, tests and changes.

---

## 📄 License

This project is licensed under the MIT License.
