# KreoPix

**KreoPix** is an open-source image editing application developed in Python.

The application is built using `tkinter` for the graphical user interface and leverages `Pillow`, `OpenCV-Python`, and `NumPy` for image processing.
It is also organized using a **layered architecture combined with the MVC architectural pattern**, ensuring that each part of the system has a clear and isolated responsibility.

Projects are saved as editable `.kpix` documents (a ZIP with a JSON manifest and one PNG per layer), so layers, opacity, visibility and filters are preserved. Flattened images can still be exported as PNG, JPEG or BMP.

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

### Saving vs. exporting

- **File → Save Project** writes an editable `.kpix` file (layers + metadata).
- **File → Export Image** writes a flattened PNG/JPEG/BMP image.
- **File → Open** accepts both images and `.kpix` projects.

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
│   ├── brushes/           #   fill and colour picker services
│   ├── color/ transform/ selection/
│   ├── images/            #   image open/create validation
│   └── files/             #   file I/O + .kpix project serializer
├── controllers/           # Controller layer — orchestrates model + services + UI
│   ├── app_root.py        #   bootstrap / dependency wiring (composition root)
│   ├── app_controller.py  #   façade used by the UI
│   ├── session_manager.py #   tabs, active state and per-tab history
│   ├── file_controller.py #   open/save/export + recent projects
│   ├── layer_controller.py#   layer stack and merge operations
│   ├── tool_controller.py #   brush, fill, eyedropper, selection, zoom
│   ├── transform_controller.py # floating transform lifecycle
│   ├── adjustment_controller.py # filters, curves, colour, thresholds
│   ├── shortcut_manager.py#   global keyboard shortcuts
│   └── editor_context.py  #   narrow interface shared by components
├── ui/                    # View layer — Tkinter only
│   ├── screens/ dialogs/ layout/ widgets/
│   └── features/          #   canvas, sidebar, toolbar sub-views
└── tests/                 # pytest suite for the headless layers
```

**Design principles applied:**

- **SOLID** — each class has a single responsibility (`Layer` models pixels, `CommandHistory` manages stacks, `FileService` handles I/O), dependencies are injected (e.g. `RecentManager(file_path=...)`), and modules depend on abstractions (`DocumentCommand` ABC).
- **MVC** — `core/` + `services/` are the model, `controllers/` coordinate, `ui/` is the view; the view never contains business logic.
- **Layered dependencies** — `core/` never imports `services/`, `ui/` or `controllers/`; `services/` never imports `tkinter` or `ui/`. This is enforced by `tests/test_architecture.py`.
- **Command pattern** — every undoable edit is a `DocumentCommand` with `undo()`/`redo()`; commands share immutable pixel snapshots to keep multi-step history memory bounded.
- **Rendering cache** — documents cache per-layer filters and the final composite, and the canvas caches its scaled bitmap, so panning and repeated refreshes do not recompose the image.

---

## Development

### Install dev dependencies

```bash
pip install -r requirements.txt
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
| `tests/test_project_format.py` | `.kpix` round-trip, manifest, export, file errors |
| `tests/test_composite_cache.py` | composite caching and invalidation |
| `tests/test_history_snapshots.py` | snapshot reuse in undo/redo, layer commands |
| `tests/test_session_manager.py` | tabs, active sessions, viewport persistence |
| `tests/test_fill_service.py` | flood fill on copies |
| `tests/test_validation.py` | dimension and image-open validation |
| `tests/test_architecture.py` | core/services dependency rules |

Tests inject their own storage path (`RecentManager(file_path=...)`) and temporary folders, so they never touch the real `data/` folder.

## 📄 License

This project is licensed under the MIT License.
