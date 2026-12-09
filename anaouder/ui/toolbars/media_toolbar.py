from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import (
    QCheckBox,
    QDial,
    QHBoxLayout,
    QSizePolicy,
    QWidget,
)

from anaouder.actions import ActionManager
from anaouder.settings import (
    BUTTON_LABEL_SIZE,
    BUTTON_MARGIN,
    BUTTON_MEDIA_ICON_SIZE,
    BUTTON_MEDIA_SIZE,
    BUTTON_SPACING,
    DIAL_SIZE,
)
from anaouder.strings import app_strings
from anaouder.ui.icons import IconWidget, icons
from anaouder.ui.timecode_display import TimecodeWidget
from anaouder.ui.toolbars.button import ToolbarButton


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
