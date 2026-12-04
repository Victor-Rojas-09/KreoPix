"""Application controller façade.

The public API used by the UI is kept stable while responsibilities are
delegated to cohesive components: sessions, files, layers, tools,
transforms and adjustments.
"""

import os

from ui.dialogs.confirm_exit import ConfirmExitDialog
from ui.dialogs.new_project import NewProjectDialog
from services.images.image_service import ImageService
from services.brushes.color_picker_service import ColorPickerService
from services.brushes.fill_service import FillService
from services.selection import SelectionService
from core.library.blending import BlendService
from services.color import (
    HistogramCurveService,
    ColorAdjustmentService,
    ThresholdStackService,
)
from services.transform.transform_services import TransformToolService

from controllers.session_manager import SessionManager
from controllers.editor_context import EditorContext
from controllers.file_controller import FileController
from controllers.layer_controller import LayerController
from controllers.tool_controller import ToolController
from controllers.transform_controller import TransformController
from controllers.adjustment_controller import AdjustmentController
from controllers.shortcut_manager import ShortcutManager


class AppController:
    """Main application controller façade.

    Responsibilities:
    - Navigate screens and keep the session manager in sync
    - Expose the active state/history to the view
    - Delegate document work to the controller components
    """

    def __init__(self, root, layout, file_service, recent_manager):
        self.root = root
        self.layout = layout
        self.file_service = file_service
        self.recent_manager = recent_manager

        self.image_service = ImageService()
        self.sessions = SessionManager()

        self._context = EditorContext(
            sessions=self.sessions,
            refresh_canvas=self.refresh_canvas,
            refresh_layers=self.refresh_layers,
            notify_tabs=self._notify_editor_tabs,
            sync_tools=self.sync_tools_highlight,
            is_editor_screen=self._is_editor_screen,
            current_screen=lambda: self.layout.current_screen,
        )

        self.transform = TransformController(
            self._context, TransformToolService()
        )
        self.tools = ToolController(
            self._context,
            SelectionService(),
            FillService(),
            ColorPickerService(),
            transform_controller=self.transform,
        )
        self.layers = LayerController(self._context, BlendService())
        self.adjustments = AdjustmentController(
            self._context,
            HistogramCurveService(),
            ColorAdjustmentService(),
            ThresholdStackService(),
        )
        self.files = FileController(
            file_service,
            recent_manager,
            self.sessions,
            self._go_to_editor,
        )

        self.shortcuts = ShortcutManager(
            root,
            is_editor_active=self._is_editor_screen,
            has_document=lambda: self.state.has_format(),
            undo=self.request_undo,
            redo=self.request_redo,
            merge=self.request_merge_two_layers,
            activate_tool=self.activate_tool,
        )
        self.shortcuts.bind()

    # ==========================================================
    # Active session / state
    # ==========================================================

    @property
    def state(self):
        """Active tab state, or an empty state when no editor tab exists."""

        return self.sessions.state

    def _get_history(self):
        """Command history of the active session, if any."""

        return self.sessions.history

    def _active_session(self):
        """Active editor session, or None if no editor session exists."""

        return self.sessions.active_session()

    def get_sessions(self):
        """Return all editor sessions (tabs)."""

        return self.sessions.get_sessions()

    def get_active_session_index(self):
        """Return the active editor session index."""

        return self.sessions.active_index

    def activate_session(self, index: int):
        """Switch the active tab and sync the view."""

        if not self.sessions.activate(index):
            return

        self._rebind_editor_listeners()
        self.state.notify()
        self.refresh_layers()
        self.refresh_canvas()
        self.sync_tools_highlight()
        self._notify_editor_tabs()

    def sync_tools_highlight(self):
        """Keep the tools panel highlight in sync after a tab switch."""

        if not self._is_editor_screen():
            return

        screen = self.layout.current_screen
        if hasattr(screen, "tools_panel") and hasattr(screen.tools_panel, "_highlight"):
            tool = self.state.get_tool()
            if tool:
                screen.tools_panel._highlight(tool)

    def _notify_editor_tabs(self):
        """Refresh the editor tab bar when the editor is active."""

        if self._is_editor_screen():
            screen = self.layout.current_screen
            if hasattr(screen, "refresh_tabs"):
                screen.refresh_tabs()

    # ==========================================================
    # Undo / redo
    # ==========================================================

    def can_undo(self) -> bool:
        """Return True when an undo command is available."""

        history = self._get_history()
        return bool(history and history.can_undo())

    def can_redo(self) -> bool:
        """Return True when a redo command is available."""

        history = self._get_history()
        return bool(history and history.can_redo())

    def request_undo(self):
        """Undo the last document change."""

        if not self.state.has_format():
            return

        history = self._get_history()
        if history and history.undo():
            self.state.notify()
            self.refresh_layers()
            self.refresh_canvas()

    def request_redo(self):
        """Redo the last undone change."""

        if not self.state.has_format():
            return

        history = self._get_history()
        if history and history.redo():
            self.state.notify()
            self.refresh_layers()
            self.refresh_canvas()

    def _is_editor_screen(self) -> bool:
        """Return True when the editor screen is active."""

        from ui.screens.editor_screen import EditorScreen

        return isinstance(self.layout.current_screen, EditorScreen)

    # ==========================================================
    # Home / navigation
    # ==========================================================

    def load_home(self):
        """Load the Home screen and show recent projects."""

        recent_paths = self.recent_manager.get_recent()

        recent_projects = [
            {"path": path, "name": os.path.basename(path)}
            for path in recent_paths
        ]

        self.layout.show("home")
        home_screen = self.layout.current_screen
        home_screen.set_recent(recent_projects)

    def request_new_project(self):
        """Open the dialog to create a new blank project."""

        NewProjectDialog(self.root, self._create_project)

    def request_exit(self):
        """Handle an exit request."""

        if self.state.has_format():
            ConfirmExitDialog(self.root, self.root.destroy)
        else:
            self.root.destroy()

    def request_back_home(self):
        """Return to the home screen and drop every session."""

        self.sessions.clear()
        self.load_home()

    def _add_session(self, document, display_title: str, source_path: str | None):
        """Append a new tab with a fresh AppState and history."""

        self.sessions.add_session(document, display_title, source_path)

    def _create_project(self, width, height, project_name: str = "Untitled"):
        """Create a blank document and open the editor."""

        document = self.image_service.create_blank_format(width, height)
        document.add_layer(name="Layer 1")

        title = (project_name or "").strip() or "Untitled"
        self._add_session(document, title, None)
        self._go_to_editor()

    def request_close_tab(self, index: int):
        """Close a tab by index; closing the last tab prompts app exit."""

        if index < 0 or index >= len(self.get_sessions()):
            return

        if len(self.get_sessions()) == 1:
            ConfirmExitDialog(self.root, self.root.destroy)
            return

        self.sessions.close(index)

        self._rebind_editor_listeners()
        self.state.notify()
        self.refresh_layers()
        self.refresh_canvas()
        self.sync_tools_highlight()
        self._notify_editor_tabs()

    def _sync_viewport_from_session(self):
        """Apply the stored zoom/pan to the canvas panel."""

        session = self._active_session()
        if not session or not self._is_editor_screen():
            return

        screen = self.layout.current_screen

        if hasattr(screen, "canvas_panel") and hasattr(
            screen.canvas_panel, "set_viewport_from_session"
        ):
            screen.canvas_panel.set_viewport_from_session(session)

    def _rebind_editor_listeners(self):
        """Rebind UI listeners when the active tab changes."""

        if not self._is_editor_screen():
            return

        screen = self.layout.current_screen

        if hasattr(screen, "rebind_state_listeners"):
            screen.rebind_state_listeners()

        self._sync_viewport_from_session()

    def _go_to_editor(self):
        """Navigate to the editor and refresh the UI."""

        self.layout.show("editor")
        self.layout.load_project_into_editor(None)
        self._rebind_editor_listeners()
        self.refresh_layers()
        self.refresh_canvas()
        self.sync_tools_highlight()
        self._notify_editor_tabs()

    # ==========================================================
    # UI refresh
    # ==========================================================

    def refresh_canvas(self):
        """Refresh the canvas if the current screen supports it."""

        screen = self.layout.current_screen

        if screen and hasattr(screen, "refresh"):
            screen.refresh()

    def refresh_layers(self):
        """Refresh the layer panel if the current screen supports it."""

        screen = self.layout.current_screen

        if screen and hasattr(screen, "refresh_layers"):
            screen.refresh_layers()

    # ==========================================================
    # Document helpers
    # ==========================================================

    def get_document(self):
        """Return the current document."""

        return self.state.get_format()

    def get_layers(self):
        """Return the document layers."""

        document = self.get_document()

        if not document:
            return []

        return document.get_layers()

    def normalize_value(self, value, max_value=255):
        """Convert a UI percentage value (0-100) into an internal range."""

        return self.adjustments.normalize_value(value, max_value)

    def update_active_session_viewport(self, zoom_factor: float, offset_x: float, offset_y: float):
        """Persist viewport values on the active tab."""

        self.sessions.update_viewport(zoom_factor, offset_x, offset_y)

    # ==========================================================
    # File delegation
    # ==========================================================

    def request_open(self):
        self.files.request_open()

    def request_open_recent(self, path):
        self.files.request_open_recent(path)

    def request_save(self):
        self.files.request_save()

    def request_export(self):
        self.files.request_export()

    # ==========================================================
    # Layer delegation
    # ==========================================================

    def add_new_layer(self, name=None):
        self.layers.add_new_layer(name)

    def select_layer(self, index):
        self.layers.select_layer(index)

    def request_update_layer_opacity(self, layer, opacity: int):
        self.layers.request_update_layer_opacity(layer, opacity)

    def remove_selected_layer(self):
        self.layers.remove_selected_layer()

    def request_merge_two_layers(self, use_average: bool = False):
        self.layers.request_merge_two_layers(use_average=use_average)

    # ==========================================================
    # Tool delegation
    # ==========================================================

    def handle_paint_stroke(self, points):
        self.tools.handle_paint_stroke(points)

    def request_update_brush_size(self, size: int):
        self.tools.request_update_brush_size(size)

    def request_update_brush_opacity(self, opacity: int):
        self.tools.request_update_brush_opacity(opacity)

    def request_update_brush_color(self, color_tuple: tuple):
        self.tools.request_update_brush_color(color_tuple)

    def request_set_tool(self, tool_name: str):
        self.tools.request_set_tool(tool_name)

    def request_set_brush_by_preset(self, preset_factory, color=None):
        self.tools.request_set_brush_by_preset(preset_factory, color)

    def activate_tool(self, tool_name: str) -> bool:
        return self.tools.activate_tool(tool_name)

    def handle_eyedropper(self, x, y):
        return self.tools.handle_eyedropper(x, y)

    def handle_fill(self, x, y):
        self.tools.handle_fill(x, y)

    def handle_rect_selection(self, x0, y0, x1, y1):
        self.tools.handle_rect_selection(x0, y0, x1, y1)

    def handle_magic_wand(self, x, y, tolerance=40):
        self.tools.handle_magic_wand(x, y, tolerance=tolerance)

    def handle_deselect(self):
        self.tools.handle_deselect()

    def handle_zoom_to_rect(self, x0, y0, x1, y1):
        self.tools.handle_zoom_to_rect(x0, y0, x1, y1)

    # ==========================================================
    # Transform delegation
    # ==========================================================

    def start_transform_from_selection(self):
        self.transform.start_transform_from_selection()

    def get_transform_preview(self):
        return self.transform.get_transform_preview()

    def update_transform(self, dx: float = 0, dy: float = 0, scale=None, rotation=None):
        self.transform.update_transform(dx, dy, scale, rotation)

    def apply_transform(self):
        self.transform.apply_transform()

    def cancel_transform(self):
        self.transform.cancel_transform()

    # ==========================================================
    # Adjustment delegation
    # ==========================================================

    def request_set_filter(self, filter_id: str):
        self.adjustments.request_set_filter(filter_id)

    def request_update_filter_param(self, param_name: str, value):
        self.adjustments.request_update_filter_param(param_name, value)

    def get_histogram_for_image(self, image):
        return self.adjustments.get_histogram_for_image(image)

    def open_histogram_curves_dialog(self, parent):
        self.adjustments.open_histogram_curves_dialog(parent)

    def request_histogram_curve_preview(self, snapshot, points: list):
        self.adjustments.request_histogram_curve_preview(snapshot, points)

    def request_histogram_curve_commit(self, snapshot, final_image):
        self.adjustments.request_histogram_curve_commit(snapshot, final_image)

    def request_histogram_curve_cancel(self, snapshot):
        self.adjustments.request_histogram_curve_cancel(snapshot)

    def request_preview_color_adjustments(self, snapshot, brightness_slider, red_slider, green_slider, blue_slider):
        self.adjustments.request_preview_color_adjustments(
            snapshot, brightness_slider, red_slider, green_slider, blue_slider
        )

    def request_apply_color_adjustments(self):
        self.adjustments.request_apply_color_adjustments()

    def request_reset_color_adjustments(self):
        self.adjustments.request_reset_color_adjustments()

    def open_threshold_settings_dialog(self, parent):
        self.adjustments.open_threshold_settings_dialog(parent)

    def request_threshold_stack_preview(self, snapshot, active_ids, params_by_id):
        self.adjustments.request_threshold_stack_preview(snapshot, active_ids, params_by_id)

    def request_threshold_stack_commit(self, snapshot, final_image):
        self.adjustments.request_threshold_stack_commit(snapshot, final_image)

    def request_threshold_stack_cancel(self, snapshot):
        self.adjustments.request_threshold_stack_cancel(snapshot)
