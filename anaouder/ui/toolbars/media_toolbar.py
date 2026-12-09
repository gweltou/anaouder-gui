from PySide6.QtCore import QSignalBlocker, QSize, Qt, Signal
from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDial,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QWidget,
)

from anaouder.actions import ActionManager
from anaouder.services.logger import logger
from anaouder.settings import (
    BUTTON_LABEL_SIZE,
    BUTTON_MARGIN,
    BUTTON_MEDIA_ICON_SIZE,
    BUTTON_MEDIA_SIZE,
    BUTTON_SPACING,
    DIAL_SIZE,
    shortcuts,
)
from anaouder.strings import app_strings
from anaouder.ui.icons import IconWidget, icons
from anaouder.ui.timecode_display import TimecodeWidget
from anaouder.ui.toolbars.button import ToolbarButton


class MediaToolbar(QWidget):
    waveform_zoom_out_requested = Signal()
    waveform_zoom_in_requested = Signal()
    toggle_selecting_requested = Signal(bool)
    utterance_from_selection_requested = Signal()
    delete_utterance_requested = Signal()
    snapping_toggled = Signal(bool)
    looping_toggled = Signal(bool)
    play_first_requested = Signal()
    play_previous_requested = Signal()
    play_next_requested = Signal()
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

        self.selection_button = ToolbarButton(size=BUTTON_MEDIA_SIZE, icon_size=BUTTON_MEDIA_ICON_SIZE)
        self.selection_button.setIcon(icons["select"])
        self.selection_button.setToolTip(
            self.tr("Create a selection") + f" &lt;{shortcuts['select'].toString()}&gt;"
        )
        self.selection_button.setCheckable(True)
        self.selection_button.toggled.connect(self.toggle_selecting_requested)
        segment_buttons_layout.addWidget(self.selection_button)

        self.add_segment_button = ToolbarButton(size=BUTTON_MEDIA_SIZE, icon_size=BUTTON_MEDIA_ICON_SIZE)
        self.add_segment_button.setIcon(icons["add_segment"])
        self.add_segment_button.setToolTip(
            self.tr("Create segment from selection") + " &lt;A&gt;"
        )
        self.add_segment_button.clicked.connect(self.utterance_from_selection_requested)
        segment_buttons_layout.addWidget(self.add_segment_button)

        self.del_segment_button = ToolbarButton(size=BUTTON_MEDIA_SIZE, icon_size=BUTTON_MEDIA_ICON_SIZE)
        self.del_segment_button.setIcon(icons["trash"])
        self.del_segment_button.setToolTip(
            self.tr("Delete segment")
            + f" &lt;{QKeySequence(Qt.Key.Key_Delete).toString()}&gt;/&lt;{QKeySequence(Qt.Key.Key_Backspace).toString()}&gt;"
        )
        self.del_segment_button.clicked.connect(self.delete_utterance_requested)
        segment_buttons_layout.addWidget(self.del_segment_button)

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

        back_button = ToolbarButton(size=BUTTON_MEDIA_SIZE, icon_size=BUTTON_MEDIA_ICON_SIZE)
        back_button.setIcon(icons["back"])
        back_button.setToolTip(self.tr("Go to first utterance"))
        back_button.clicked.connect(self.play_first_requested)
        play_buttons_layout.addWidget(back_button)

        # buttonsLayout.addSpacerItem(QSpacerItem())
        prev_button = ToolbarButton(size=BUTTON_MEDIA_SIZE, icon_size=BUTTON_MEDIA_ICON_SIZE)
        prev_button.setIcon(icons["previous"])
        shortcut_tooltip_str = shortcuts["play_prev"].toString().replace("Up", "⬆️")
        prev_button.setToolTip(
            self.tr("Previous utterance") + f" &lt;{shortcut_tooltip_str}&gt;"
        )
        prev_button.setShortcut(shortcuts["play_prev"])
        prev_button.clicked.connect(self.play_previous_requested)
        play_buttons_layout.addWidget(prev_button)

        self.play_button = ToolbarButton(size=BUTTON_MEDIA_SIZE, icon_size=BUTTON_MEDIA_ICON_SIZE)
        self.play_button.setDefaultAction(self.action.play_pause)
        play_buttons_layout.addWidget(self.play_button)

        next_button = ToolbarButton(size=BUTTON_MEDIA_SIZE, icon_size=BUTTON_MEDIA_ICON_SIZE)
        next_button.setIcon(icons["next"])
        shortcut_tooltip_str = shortcuts["play_next"].toString().replace("Down", "⬇️")
        next_button.setToolTip(
            self.tr("Next utterance") + f" &lt;{shortcut_tooltip_str}&gt;"
        )
        next_button.setShortcut(shortcuts["play_next"])
        next_button.clicked.connect(self.play_next_requested)
        play_buttons_layout.addWidget(next_button)

        self.looping_button = ToolbarButton(size=BUTTON_MEDIA_SIZE, icon_size=BUTTON_MEDIA_ICON_SIZE)
        self.looping_button.setCheckable(True)
        self.looping_button.setIcon(icons["loop"])
        self.looping_button.setToolTip(
            self.tr("Loop") + f" &lt;{shortcuts['loop'].toString()}&gt;"
        )
        self.looping_button.setShortcut(shortcuts["loop"])
        self.looping_button.toggled.connect(self.looping_toggled)
        play_buttons_layout.addWidget(self.looping_button)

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
        self.follow_playhead_button = ToolbarButton()
        self.follow_playhead_button.setDefaultAction(self.action.follow_playhead)
        view_buttons_layout.addWidget(self.follow_playhead_button)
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
