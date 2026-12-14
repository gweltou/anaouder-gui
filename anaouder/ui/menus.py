from pathlib import Path

from PySide6.QtCore import Signal
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QMenu, QMenuBar, QWidget

from anaouder.actions import ActionManager
from anaouder.settings import FUTURE


class MainMenuBar(QMenuBar):
    """
    The main window's menu bar.

    Commands are `ActionManager` actions; the menu bar only lays them out.
    It owns the "Open recent" submenu, filled with `setRecentFiles`.
    """

    open_recent_requested = Signal(Path)
    clear_recent_requested = Signal()
    status_tip_changed = Signal(str)  # Empty string to clear the status bar

    def __init__(self, actions: ActionManager, parent: QWidget | None = None):
        super().__init__(parent)

        self.action = actions

        self._create_file_menu()
        self._create_operations_menu()
        self._create_display_menu()
        self._create_help_menu()

        for menu in self.findChildren(QMenu):
            menu.hovered.connect(self._onMenuHovered)


    def setRecentFiles(self, paths: list[Path]) -> None:
        """Rebuild the "Open recent" submenu, skipping files that no longer exist."""
        self.recent_menu.clear()

        if not paths:
            no_files_action = QAction(self.tr("No recent files"), self.recent_menu)
            no_files_action.setEnabled(False)
            self.recent_menu.addAction(no_files_action)
            return

        for path in paths:
            if not path.exists():
                continue
            action = QAction(path.name, self.recent_menu)
            action.setStatusTip(str(path))  # Show full path in status bar
            action.triggered.connect(
                lambda _checked, p=path: self.open_recent_requested.emit(p)
            )
            self.recent_menu.addAction(action)

        self.recent_menu.addSeparator()
        clear_action = QAction(self.tr("Clear Recent Files"), self.recent_menu)
        clear_action.triggered.connect(self.clear_recent_requested.emit)
        self.recent_menu.addAction(clear_action)


    def _onMenuHovered(self, action: QAction) -> None:
        # Status tips are not forwarded to the status bar on macOS
        self.status_tip_changed.emit(action.statusTip() if action else "")


    def _create_file_menu(self) -> None:
        file_menu = self.addMenu(self.tr("&File"))

        ## Open
        file_menu.addAction(self.action.open_file)
        ## Recent files
        self.recent_menu = file_menu.addMenu(self.tr("Open &recent"))
        ## Close file
        file_menu.addAction(self.action.close_file)
        file_menu.addSeparator()
        # -------------------------
        ## Save / Save As
        file_menu.addAction(self.action.save)
        file_menu.addAction(self.action.save_as)
        file_menu.addSeparator()
        # -------------------------
        ## Import / Export
        import_submenu = file_menu.addMenu(self.tr("&Import"))
        import_submenu.addAction(self.action.import_media)
        import_submenu.addAction(self.action.import_subtitles)
        import_submenu.addAction(self.action.import_rtf)

        export_submenu = file_menu.addMenu(self.tr("&Export as"))
        export_submenu.addAction(self.action.export_srt)
        export_submenu.addAction(self.action.export_eaf)
        export_submenu.addAction(self.action.export_txt)
        if FUTURE:
            export_submenu.addAction(self.action.export_audio_segments)
        file_menu.addSeparator()
        # -------------------------
        ## Parameters
        file_menu.addAction(self.action.open_parameters)
        file_menu.addSeparator()
        # -------------------------
        ## Exit
        file_menu.addAction(self.action.close_app)


    def _create_operations_menu(self) -> None:
        operation_menu = self.addMenu(self.tr("&Operations"))

        operation_menu.addAction(self.action.undo)
        operation_menu.addAction(self.action.redo)
        operation_menu.addSeparator()
        # -------------------------
        operation_menu.addAction(self.action.hidden_transcription)
        operation_menu.addAction(self.action.auto_segment)
        operation_menu.addAction(self.action.auto_align)
        operation_menu.addAction(self.action.adapt_to_subtitles)
        if FUTURE:
            operation_menu.addAction(self.action.render_frames)


    def _create_display_menu(self) -> None:
        display_menu = self.addMenu(self.tr("&Display"))

        display_menu.addAction(self.action.display_video)
        display_menu.addAction(self.action.display_misspelling)
        display_menu.addAction(self.action.display_margin)
        display_menu.addAction(self.action.display_scenes)

        coloring_submenu = display_menu.addMenu(self.tr("Coloring"))
        coloring_submenu.addAction(self.action.display_alignment)
        coloring_submenu.addAction(self.action.display_density)


    def _create_help_menu(self) -> None:
        help_menu = self.addMenu(self.tr("&Help"))
        help_menu.addAction(self.action.show_about)
