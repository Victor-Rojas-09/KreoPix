"""Global keyboard shortcuts for undo/redo, merge and tools."""

TOOL_SHORTCUTS = (
    ("<b>", "brush"),
    ("<B>", "brush"),
    ("<e>", "eraser"),
    ("<E>", "eraser"),
    ("<i>", "eyedropper"),
    ("<I>", "eyedropper"),
    ("<s>", "select"),
    ("<S>", "select"),
    ("<f>", "paint_bucket"),
    ("<F>", "paint_bucket"),
    ("<w>", "magic_wand"),
    ("<W>", "magic_wand"),
    ("<t>", "transform"),
    ("<T>", "transform"),
    ("<z>", "zoom_area"),
    ("<Z>", "zoom_area"),
)


class ShortcutManager:
    """Binds global shortcuts while only acting on the editor screen."""

    def __init__(
        self,
        root,
        is_editor_active,
        has_document,
        undo,
        redo,
        merge,
        activate_tool,
    ):
        self._root = root
        self._is_editor_active = is_editor_active
        self._has_document = has_document
        self._undo = undo
        self._redo = redo
        self._merge = merge
        self._activate_tool = activate_tool

    def bind(self):
        """Register every global shortcut."""

        self._root.bind_all("<Control-z>", self._shortcut_undo)
        self._root.bind_all("<Control-y>", self._shortcut_redo)
        self._root.bind_all("<Control-Shift-Z>", self._shortcut_redo)
        self._root.bind_all("<Control-e>", self._shortcut_merge)
        self._root.bind_all("<Control-E>", self._shortcut_merge)
        self._root.bind_all("<Control-Shift-e>", self._shortcut_merge_avg)
        self._root.bind_all("<Control-Shift-E>", self._shortcut_merge_avg)

        for sequence, tool in TOOL_SHORTCUTS:
            self._root.bind_all(sequence, self._make_tool_handler(tool))

    def _editor_ready(self) -> bool:
        return self._is_editor_active() and self._has_document()

    def _shortcut_undo(self, event=None):
        if self._editor_ready():
            self._undo()
            return "break"

    def _shortcut_redo(self, event=None):
        if self._editor_ready():
            self._redo()
            return "break"

    def _shortcut_merge(self, event=None):
        if self._editor_ready():
            self._merge(use_average=False)
            return "break"

    def _shortcut_merge_avg(self, event=None):
        if self._editor_ready():
            self._merge(use_average=True)
            return "break"

    def _make_tool_handler(self, tool_name: str):
        def handler(event=None):
            if not self._editor_ready():
                return

            self._activate_tool(tool_name)
            return "break"

        return handler
