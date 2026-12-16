from PySide6.QtCore import QSignalBlocker, QSize, Qt, Signal
from PySide6.QtGui import QAction, QIcon, QKeySequence
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDial,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QToolButton,
    QWidget,
)

from anaouder import lang
from anaouder.actions import ActionManager
from anaouder.settings import (
    BUTTON_ICON_SIZE,
    BUTTON_LABEL_SIZE,
    BUTTON_MARGIN,
    BUTTON_MEDIA_ICON_SIZE,
    BUTTON_MEDIA_SIZE,
    BUTTON_SIZE,
    BUTTON_SPACING,
    DIAL_SIZE,
    FUTURE,
)
from anaouder.strings import app_strings
from anaouder.ui.icons import IconWidget, icons
from anaouder.ui.timecode_display import TimecodeWidget

_TOOLBAR_BUTTON_STYLE = """
QToolButton {
    border: none;
    border-radius: 6px;
    background: transparent;
    padding: 0px;
}
QToolButton:hover {
    background: rgba(128, 128, 128, 45);
}
QToolButton:pressed {
    background: rgba(128, 128, 128, 85);
}
QToolButton:checked {
    background: rgba(110, 180, 240, 90);
}
QToolButton:checked:hover {
    background: rgba(110, 180, 240, 130);
}
QToolButton:disabled {
    background: transparent;
}
"""


class ToolbarButton(QToolButton):
    """Flat, square toolbar button that highlights on mouse hover"""

    def __init__(
            self,
            action: QAction | None = None,
            icon: QIcon | None = None,
            tooltip: str | None = None,
            size: int = BUTTON_SIZE,
            icon_size: int = BUTTON_ICON_SIZE,
            parent: QWidget | None = None
        ):
        super().__init__(parent)

        self.setAutoRaise(True)
        self.setStyleSheet(_TOOLBAR_BUTTON_STYLE)
        self.setFixedSize(size, size)
        self.setIconSize(QSize(icon_size, icon_size))

        if action is not None:
            self.setDefaultAction(action)
        if icon is not None:
            self.setIcon(icon)
        if tooltip is not None:
            self.setToolTip(tooltip)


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


    def _build_layout(self) -> None:
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(0, 2, 0, 2)
        main_layout.setSpacing(BUTTON_SPACING)
        main_layout.setAlignment(Qt.AlignmentFlag.AlignLeft)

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

        main_layout.addLayout(file_buttons_layout)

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

        main_layout.addLayout(undo_redo_layout)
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

        main_layout.addLayout(transcription_buttons_layout)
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

        main_layout.addLayout(format_buttons_layout)
        main_layout.addStretch(1)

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

        main_layout.addLayout(view_buttons_layout)


    def setLanguage(self, language: str):
        assert language in self.languages

        with QSignalBlocker(self.language_selection):
            self.language_selection.setCurrentText(language)

        available_models = lang.getCachedModelList()

        self.model_selection.clear()
        self.model_selection.addItems(available_models)


class MediaToolbar(QWidget):
    waveform_zoom_out_requested = Signal()
    waveform_zoom_in_requested = Signal()
    snapping_toggled = Signal(bool)
    audio_volume_changed = Signal(int)
    audio_rate_changed = Signal(int)

    def __init__(
        self,
        action: ActionManager,
        parent: QWidget | None = None
    ):
        super().__init__(parent)

        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)

        self.action = action

        self._build_layout()


    def _build_layout(self) -> None:
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(0, 2, 0, 0)
        main_layout.setSpacing(BUTTON_SPACING * 8)
        main_layout.addStretch(1)

        # Segment action buttons
        segment_buttons_layout = QHBoxLayout()
        # segment_buttons_layout.setContentsMargins(BUTTON_MARGIN, 0, BUTTON_MARGIN, 0)
        segment_buttons_layout.setSpacing(BUTTON_SPACING)

        for action in (
            self.action.toggle_selection,
            self.action.segment_from_selection,
            self.action.delete_utterance,
        ):
            segment_buttons_layout.addWidget(self._media_button(action))

        # Snapping checkbox
        segment_buttons_layout.addWidget(IconWidget(icons["magnet"], BUTTON_LABEL_SIZE))
        self.snapping_checkbox = QCheckBox()
        self.snapping_checkbox.setChecked(True)
        self.snapping_checkbox.setToolTip(self.tr("Snap to video frames"))
        self.snapping_checkbox.toggled.connect(self.snapping_toggled)
        segment_buttons_layout.addWidget(self.snapping_checkbox)

        main_layout.addLayout(segment_buttons_layout)

        # Play buttons
        play_buttons_layout = QHBoxLayout()
        # play_buttons_layout.setContentsMargins(BUTTON_MARGIN, 0, BUTTON_MARGIN, 0)
        play_buttons_layout.setSpacing(BUTTON_SPACING)
        play_buttons_layout.setAlignment(Qt.AlignmentFlag.AlignLeft)

        for action in (
            self.action.play_first,
            self.action.play_previous,
            self.action.play_pause,
            self.action.play_next,
            self.action.loop,
        ):
            play_buttons_layout.addWidget(self._media_button(action))

        main_layout.addLayout(play_buttons_layout)

        # Timecode Display
        self.timecode_widget = TimecodeWidget(self)
        main_layout.addWidget(self.timecode_widget)

        # Volume and Speed dials
        dial_layout = QHBoxLayout()
        dial_layout.setSpacing(BUTTON_SPACING)

        volume_dial = QDial()
        volume_dial.setMaximumSize(QSize(DIAL_SIZE, DIAL_SIZE))
        volume_dial.setNotchesVisible(True)
        volume_dial.setNotchTarget(5)
        volume_dial.setToolTip(self.tr("Audio volume"))
        volume_dial.setValue(100)
        volume_dial.valueChanged.connect(self.audio_volume_changed)
        dial_layout.addWidget(IconWidget(icons["volume"], BUTTON_LABEL_SIZE))
        dial_layout.addWidget(volume_dial)
        main_layout.addLayout(dial_layout)

        dial_layout = QHBoxLayout()
        dial_layout.setSpacing(BUTTON_SPACING)

        speed_dial = QDial()
        speed_dial.setMaximumSize(QSize(DIAL_SIZE, DIAL_SIZE))
        speed_dial.setRange(0, 20)
        speed_dial.setValue(10)
        speed_dial.setNotchesVisible(True)
        speed_dial.setNotchTarget(4)
        speed_dial.setToolTip(self.tr("Audio speed"))
        speed_dial.valueChanged.connect(self.audio_rate_changed)
        dial_layout.addWidget(IconWidget(icons["rabbit"], BUTTON_LABEL_SIZE))
        dial_layout.addWidget(speed_dial)
        main_layout.addLayout(dial_layout)

        # View buttons
        view_buttons_layout = QHBoxLayout()
        view_buttons_layout.setContentsMargins(0, 0, BUTTON_MARGIN, 0)
        view_buttons_layout.setSpacing(BUTTON_SPACING)
        view_buttons_layout.setAlignment(Qt.AlignmentFlag.AlignLeft)

        ## Follow playhead button
        self.addAction(self.action.follow_playhead)
        view_buttons_layout.addWidget(ToolbarButton(self.action.follow_playhead))
        view_buttons_layout.addSpacing(BUTTON_SPACING)

        ## Zoom out
        view_buttons_layout.addWidget(IconWidget(icons["waveform"], BUTTON_LABEL_SIZE))
        wave_zoom_out_button = ToolbarButton()
        wave_zoom_out_button.setIcon(icons["zoom_out"])
        wave_zoom_out_button.setToolTip(
            app_strings.TR_ZOOM_OUT
            + f" &lt;{QKeySequence(QKeySequence.StandardKey.ZoomOut).toString()}&gt;"
        )
        wave_zoom_out_button.clicked.connect(self.waveform_zoom_out_requested)
        view_buttons_layout.addWidget(wave_zoom_out_button)

        ## Zoom in
        wave_zoom_in_button = ToolbarButton()
        wave_zoom_in_button.setIcon(icons["zoom_in"])
        wave_zoom_in_button.setToolTip(
            app_strings.TR_ZOOM_IN
            + f" &lt;{QKeySequence(QKeySequence.StandardKey.ZoomIn).toString()}&gt;"
        )
        wave_zoom_in_button.clicked.connect(self.waveform_zoom_in_requested)
        view_buttons_layout.addWidget(wave_zoom_in_button)

        main_layout.addStretch(1)
        main_layout.addLayout(view_buttons_layout)


    def _media_button(self, action: QAction) -> ToolbarButton:
        return ToolbarButton(
            action, size=BUTTON_MEDIA_SIZE, icon_size=BUTTON_MEDIA_ICON_SIZE
        )
