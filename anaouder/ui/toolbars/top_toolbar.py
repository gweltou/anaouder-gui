from PySide6.QtCore import QSignalBlocker, Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QWidget,
)

from anaouder import lang
from anaouder.actions import ActionManager
from anaouder.services.logger import logger
from anaouder.settings import FUTURE
from anaouder.strings import app_strings
from anaouder.ui.icons import IconWidget, icons
from anaouder.ui.toolbars.button import ToolbarButton

# UI settings
# Sizes are in pixels
BUTTON_SPACING = 2
BUTTON_MARGIN = 8
BUTTON_LABEL_SIZE = 18


class TopToolbar(QWidget):
    language_changed = Signal(str)
    model_changed = Signal(str)
    text_zoom_out_requested = Signal()
    text_zoom_in_requested = Signal()

    def __init__(
        self,
        actions: ActionManager,
        languages: list[str],
        parent: QWidget | None = None
    ):
        super().__init__(parent)

        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)

        self.action = actions
        self.languages = languages

        self._build_layout()


    def _build_layout(self):
        self.main_layout = QHBoxLayout(self)
        self.main_layout.setContentsMargins(0, 2, 0, 2)
        self.main_layout.setSpacing(BUTTON_SPACING)
        self.main_layout.setAlignment(Qt.AlignmentFlag.AlignLeft)

        # Open/Save file buttons
        file_buttons_layout = QHBoxLayout()
        file_buttons_layout.setContentsMargins(BUTTON_MARGIN, 0, BUTTON_MARGIN, 0)
        file_buttons_layout.setSpacing(BUTTON_SPACING)
        file_buttons_layout.setAlignment(Qt.AlignmentFlag.AlignLeft)

        open_file_button = ToolbarButton()
        open_file_button.setDefaultAction(self.action.open_file)
        file_buttons_layout.addWidget(open_file_button)

        save_file_button = ToolbarButton()
        save_file_button.setDefaultAction(self.action.save)
        file_buttons_layout.addWidget(save_file_button)

        self.main_layout.addLayout(file_buttons_layout)

        # Undo/Redo actions and buttons
        undo_redo_layout = QHBoxLayout()
        undo_redo_layout.setContentsMargins(BUTTON_MARGIN, 0, BUTTON_MARGIN, 0)
        undo_redo_layout.setSpacing(BUTTON_SPACING)
        undo_redo_layout.setAlignment(Qt.AlignmentFlag.AlignLeft)

        undo_button = ToolbarButton()
        undo_button.setDefaultAction(self.action.undo)
        self.action.undo.setEnabled(False)
        undo_redo_layout.addWidget(undo_button)

        redo_button = ToolbarButton()
        redo_button.setDefaultAction(self.action.redo)
        self.action.redo.setEnabled(False)
        undo_redo_layout.addWidget(redo_button)

        self.main_layout.addLayout(undo_redo_layout)
        # top_bar_layout.addStretch(1)

        # Transcription buttons
        transcription_buttons_layout = QHBoxLayout()
        transcription_buttons_layout.setContentsMargins(
            BUTTON_MARGIN, 0, BUTTON_MARGIN, 0
        )
        transcription_buttons_layout.setSpacing(BUTTON_SPACING)
        transcription_buttons_layout.setAlignment(Qt.AlignmentFlag.AlignLeft)

        self.transcribe_button = ToolbarButton()
        self.transcribe_button.setDefaultAction(self.action.transcribe)

        transcription_buttons_layout.addSpacing(4)
        transcription_buttons_layout.addWidget(self.transcribe_button)

        self.language_selection = QComboBox()
        self.language_selection.addItems(self.languages)
        self.language_selection.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToContents
        )
        self.language_selection.currentTextChanged.connect(self.language_changed)

        if FUTURE:
            transcription_buttons_layout.addWidget(QLabel("Lang"))
            transcription_buttons_layout.addWidget(self.language_selection)

        transcription_buttons_layout.addSpacing(4)
        transcription_buttons_layout.addWidget(
            IconWidget(icons["head"], BUTTON_LABEL_SIZE)
        )

        self.model_selection = QComboBox()
        self.model_selection.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToContents
        )
        self.model_selection.setToolTip(self.tr("Speech-to-text model", "tooltip"))
        self.model_selection.currentTextChanged.connect(self.model_changed)
        transcription_buttons_layout.addWidget(self.model_selection)

        transcription_buttons_layout.addWidget(
            IconWidget(icons["numbers"], BUTTON_LABEL_SIZE)
        )
        self.normalization_checkbox = QCheckBox()
        self.normalization_checkbox.setChecked(True)
        self.normalization_checkbox.setToolTip(self.tr("Normalize numbers", "tooltip"))
        transcription_buttons_layout.addWidget(self.normalization_checkbox)
        transcription_buttons_layout.addSpacing(4)

        self.main_layout.addLayout(transcription_buttons_layout)
        # top_bar_layout.addStretch(1)

        # Text format buttons
        format_buttons_layout = QHBoxLayout()
        format_buttons_layout.setContentsMargins(BUTTON_MARGIN, 0, BUTTON_MARGIN, 0)
        format_buttons_layout.setSpacing(BUTTON_SPACING)
        format_buttons_layout.setAlignment(Qt.AlignmentFlag.AlignLeft)

        italic_button = ToolbarButton()
        italic_button.setDefaultAction(self.action.italic)
        format_buttons_layout.addWidget(italic_button)

        bold_button = ToolbarButton()
        bold_button.setDefaultAction(self.action.bold)
        format_buttons_layout.addWidget(bold_button)

        newline_button = ToolbarButton()
        newline_button.setDefaultAction(self.action.insert_newline)
        format_buttons_layout.addWidget(newline_button)

        dash_button = ToolbarButton()
        dash_button.setDefaultAction(self.action.insert_em_dash)
        format_buttons_layout.addWidget(dash_button)

        self.main_layout.addLayout(format_buttons_layout)
        self.main_layout.addStretch(1)

        # Text zoom buttons
        view_buttons_layout = QHBoxLayout()
        view_buttons_layout.setContentsMargins(BUTTON_MARGIN, 0, BUTTON_MARGIN, 0)
        view_buttons_layout.setSpacing(BUTTON_SPACING)
        view_buttons_layout.setAlignment(Qt.AlignmentFlag.AlignLeft)

        view_buttons_layout.addWidget(IconWidget(icons["font"], BUTTON_LABEL_SIZE))
        text_zoom_out_button = ToolbarButton()
        text_zoom_out_button.setIcon(icons["zoom_out"])
        text_zoom_out_button.setToolTip(app_strings.TR_ZOOM_OUT)
        text_zoom_out_button.clicked.connect(self.text_zoom_out_requested)
        view_buttons_layout.addWidget(text_zoom_out_button)

        text_zoom_in_button = ToolbarButton()
        text_zoom_in_button.setIcon(icons["zoom_in"])
        text_zoom_in_button.setToolTip(app_strings.TR_ZOOM_IN)
        text_zoom_in_button.clicked.connect(self.text_zoom_in_requested)
        view_buttons_layout.addWidget(text_zoom_in_button)

        self.main_layout.addLayout(view_buttons_layout)


    def setLanguage(self, language: str):
        assert language in self.languages

        with QSignalBlocker(self.language_selection):
            self.language_selection.setCurrentText(language)

        available_models = lang.getCachedModelList()

        self.model_selection.clear()
        self.model_selection.addItems(available_models)
