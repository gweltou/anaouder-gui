"""
Anaouder - Automatic transcription and subtitling for the Breton language
Copyright (C) 2025-2026 Gweltaz Duval-Guennoc (gwel@ik.me)

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU General Public License for more details.

You should have received a copy of the GNU General Public License
along with this program.  If not, see <https://www.gnu.org/licenses/>.

----

This is where most of the application shortcuts are defined
"""

import platform

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtGui import QAction, QActionGroup, QKeySequence

from anaouder.settings import is_darwin, shortcuts
from anaouder.strings import app_strings
from anaouder.ui.icons import icons


def getActionTooltip(action: QAction) -> str:
    text = action.text().split('\t')[0] # remove shortcut suffix inserted by ActionWithShortcutHint
    text = text.replace("&", "").removesuffix("...")
    return f"{text} <{action.shortcut().toString(QKeySequence.SequenceFormat.NativeText)}>"



class ActionWithShortcutHint(QAction):
    """Use this class to display shortcuts hints in menus."""

    def __init__(self, label: str, parent):
        super().__init__(label, parent)

    def setShortcut(self, shortcut: QKeySequence) -> None:
        """This method conflicts with the function `getActionTooltip`
        by rewriting the action's text content."""
        super().setShortcut(shortcut)

        if is_darwin:
            # Shortcuts are not displayed on macOS
            text = self.text()
            shortcut_str = self.shortcut().toString(QKeySequence.SequenceFormat.NativeText)
            self.setText(f"{text}\t{shortcut_str}")



class ActionManager(QObject):
    open_requested = Signal()
    save_requested = Signal()
    save_as_requested = Signal()
    close_file_requested = Signal()
    close_application_requested = Signal()

    import_media_requested = Signal()
    import_subtitles_requested = Signal()
    import_rtf_movie_script_requested = Signal()

    export_srt_requested = Signal()
    export_txt_requested = Signal()
    export_eaf_requested = Signal()
    export_audio_segments_resquested = Signal()

    show_parameters_requested = Signal()

    display_alignment_requested = Signal()
    display_density_requested = Signal()
    display_video_requested = Signal(bool)
    display_misspelling_requested = Signal(bool)
    display_margin_requested = Signal(bool)
    display_scenes_requested = Signal(bool)

    undo_requested = Signal()
    redo_requested = Signal()

    play_pause_requested = Signal()
    play_segment_requested = Signal()
    play_first_requested = Signal()
    play_previous_requested = Signal()
    play_next_requested = Signal()
    loop_requested = Signal(bool)

    follow_playhead_requested = Signal(bool)

    transcribe_requested = Signal(bool)
    transcribe_hidden_requested = Signal(bool)
    request_auto_align = Signal()
    auto_segment_requested = Signal()
    adapt_to_subtitles_requested = Signal()
    render_frames_requested = Signal()

    show_about_requested = Signal()
    delete_segment_requested = Signal()
    delete_utterance_requested = Signal()

    # Text actions signals
    bold_requested = Signal()
    italic_requested = Signal()
    insert_newline_requested = Signal()
    insert_em_dash_requested = Signal()

    # Segment actions signals
    split_at_playhead_requested = Signal()
    move_segment_head_requested = Signal()
    move_segment_tail_requested = Signal()
    toggle_selection_requested = Signal(bool)
    segment_from_selection_requested = Signal()


    def __init__(self, parent=None):
        super().__init__(parent)
        self._create_actions()


    def _create_actions(self):
        # File menu actions
        self.open_file = QAction(self.tr("&Open") + "...", self)
        self.open_file.setShortcut(QKeySequence.StandardKey.Open)
        self.open_file.setIcon(icons["folder"])
        self.open_file.setToolTip(getActionTooltip(self.open_file))
        self.open_file.triggered.connect(self.open_requested.emit)

        self.save = QAction(self.tr("&Save"), self)
        self.save.setShortcut(QKeySequence.StandardKey.Save)
        self.save.setIcon(icons["save"])
        self.save.setToolTip(getActionTooltip(self.save))
        self.save.triggered.connect(self.save_requested.emit)

        self.save_as = QAction(self.tr("Save as") + "...", self)
        self.save_as.setShortcut(QKeySequence.StandardKey.SaveAs)
        self.save_as.triggered.connect(self.save_as_requested.emit)

        self.close_file = QAction(self.tr("Close file"))
        self.close_file.setShortcut(QKeySequence.StandardKey.Close)
        self.close_file.triggered.connect(self.close_file_requested)

        # Standard practice for macOS
        exit_text = (
            self.tr("Quit") if platform.system() == "Darwin" else self.tr("E&xit")
        )
        self.close_app = QAction(exit_text, self)
        self.close_app.setShortcut(QKeySequence.StandardKey.Quit)
        self.close_app.triggered.connect(self.close_application_requested.emit)

        ## Import actions
        self.import_media = QAction(app_strings.TR_IMPORT_MEDIA + "...", self)
        self.import_media.setStatusTip(self.tr("Import a media file (audio or video)"))
        self.import_media.triggered.connect(self.import_media_requested.emit)

        self.import_subtitles = QAction(app_strings.TR_IMPORT_SUBTITLES + "...", self)
        self.import_subtitles.setStatusTip(
            self.tr("Import a subtitles file, keep current media")
        )
        self.import_subtitles.triggered.connect(self.import_subtitles_requested.emit)

        self.import_rtf = QAction(self.tr("Import a RTF file") + "...", self)
        self.import_rtf.setStatusTip(self.tr("Import a RTF movie script file (DIZALE)"))
        self.import_rtf.triggered.connect(self.import_rtf_movie_script_requested.emit)

        ## Export actions
        self.export_srt = QAction(self.tr("&SubRip (.srt)"), self)
        self.export_srt.setStatusTip(self.tr("Export as SubRip subtitle file"))
        self.export_srt.triggered.connect(self.export_srt_requested.emit)

        self.export_txt = QAction(self.tr("Raw &text (.txt)"), self)
        self.export_txt.setStatusTip(self.tr("Export as simple text document"))
        self.export_txt.triggered.connect(self.export_txt_requested.emit)

        self.export_eaf = QAction("&Elan (.eaf)", self)
        self.export_eaf.setStatusTip(self.tr("Export as ELAN annotation file"))
        self.export_eaf.triggered.connect(self.export_eaf_requested.emit)

        self.export_audio_segments = QAction(self.tr("&Audio segments"), self)
        self.export_audio_segments.setStatusTip(
            self.tr("Export audio segments as individual audio or video files")
        )
        self.export_audio_segments.triggered.connect(
            self.export_audio_segments_resquested.emit
        )

        ## Parameters Dialog
        self.open_parameters = ActionWithShortcutHint(self.tr("&Parameters") + "...", self)
        if platform.system() == "Linux":
            self.open_parameters.setShortcut(shortcuts["preferences"])
        else:
            # This Qt standard shortcut is broken on Linux
            # and the key sequences is not displayed
            self.open_parameters.setShortcut(QKeySequence.StandardKey.Preferences)
        self.open_parameters.triggered.connect(self.show_parameters_requested.emit)

        # Display menu actions
        self.display_alignment = QAction(self.tr("Unaligned sentences"), self)
        self.display_alignment.setCheckable(True)
        self.display_alignment.setChecked(True)
        self.display_alignment.triggered.connect(self.display_alignment_requested.emit)

        self.display_density = QAction(self.tr("Speech density"), self)
        self.display_density.setCheckable(True)
        self.display_density.triggered.connect(self.display_density_requested.emit)

        coloring_action_group = QActionGroup(self)
        coloring_action_group.setExclusive(True)
        coloring_action_group.addAction(self.display_alignment)
        coloring_action_group.addAction(self.display_density)

        self.display_video = QAction(self.tr("&Video"), self)
        self.display_video.setCheckable(True)
        self.display_video.setChecked(False)
        self.display_video.toggled.connect(self.display_video_requested.emit)

        self.display_misspelling = QAction(self.tr("&Misspelling"), self)
        self.display_misspelling.setCheckable(True)
        self.display_misspelling.toggled.connect(self.display_misspelling_requested.emit)

        self.display_margin = QAction(self.tr("Subtitle margin"), self)
        self.display_margin.setCheckable(True)
        self.display_margin.toggled.connect(self.display_margin_requested.emit)

        self.display_scenes = QAction(self.tr("Scenes transitions"), self)
        self.display_scenes.setCheckable(True)
        self.display_scenes.toggled.connect(self.display_scenes_requested.emit)

        # About menu actions
        self.show_about = QAction(self.tr("&About"), self)
        self.show_about.triggered.connect(self.show_about_requested.emit)

        ## Undo/Redo
        self.undo = QAction(self.tr("Undo"), self)
        self.undo.setShortcut(QKeySequence.StandardKey.Undo)
        self.undo.setShortcutContext(Qt.ShortcutContext.ApplicationShortcut)
        self.undo.setIcon(icons["undo"])
        self.undo.setToolTip(getActionTooltip(self.undo))
        self.undo.triggered.connect(self.undo_requested.emit)

        self.redo = QAction(self.tr("Redo"), self)
        self.redo.setShortcut(QKeySequence.StandardKey.Redo)
        self.redo.setShortcutContext(Qt.ShortcutContext.ApplicationShortcut)
        self.redo.setIcon(icons["redo"])
        self.redo.setToolTip(getActionTooltip(self.redo))
        self.redo.triggered.connect(self.redo_requested.emit)

        ## Play actions
        self.play_pause = QAction(self.tr("Play/Pause"))
        self.play_pause.setShortcut(shortcuts["play_pause"])
        self.play_pause.setIcon(icons["play"])
        self.play_pause.setToolTip(getActionTooltip(self.play_pause))
        self.play_pause.triggered.connect(self.play_pause_requested.emit)

        self.play_segment = QAction(self.tr("Replay segment"))
        self.play_segment.setShortcut(shortcuts["play_segment"])
        self.play_segment.triggered.connect(self.play_segment_requested.emit)

        self.play_first = QAction(self.tr("Go to first utterance"), self)
        self.play_first.setIcon(icons["back"])
        self.play_first.setToolTip(self.play_first.text())
        self.play_first.triggered.connect(self.play_first_requested.emit)

        self.play_previous = QAction(self.tr("Previous utterance"), self)
        self.play_previous.setShortcut(shortcuts["play_prev"])
        self.play_previous.setIcon(icons["previous"])
        shortcut_str = shortcuts["play_prev"].toString().replace("Up", "⬆️")
        self.play_previous.setToolTip(f"{self.play_previous.text()} &lt;{shortcut_str}&gt;")
        self.play_previous.triggered.connect(self.play_previous_requested.emit)

        self.play_next = QAction(self.tr("Next utterance"), self)
        self.play_next.setShortcut(shortcuts["play_next"])
        self.play_next.setIcon(icons["next"])
        shortcut_str = shortcuts["play_next"].toString().replace("Down", "⬇️")
        self.play_next.setToolTip(f"{self.play_next.text()} &lt;{shortcut_str}&gt;")
        self.play_next.triggered.connect(self.play_next_requested.emit)

        self.loop = QAction(self.tr("Loop"), self)
        self.loop.setShortcut(shortcuts["loop"])
        self.loop.setIcon(icons["loop"])
        self.loop.setToolTip(
            f"{self.loop.text()} &lt;{shortcuts['loop'].toString()}&gt;"
        )
        self.loop.setCheckable(True)
        self.loop.toggled.connect(self.loop_requested.emit)

        ## Follow playhead
        self.follow_playhead = QAction(self.tr("Follow playhead"), self)
        self.follow_playhead.setShortcut(shortcuts["follow_playhead"])
        self.follow_playhead.setIcon(icons["follow_playhead"])
        self.follow_playhead.setToolTip(getActionTooltip(self.follow_playhead))
        self.follow_playhead.setCheckable(True)
        # self.follow_playhead.setChecked(self.waveform.follow_playhead)
        self.follow_playhead.toggled.connect(self.follow_playhead_requested.emit)

        ## Transcribe actions
        self.transcribe = ActionWithShortcutHint(self.tr("Transcribe"), self)
        self.transcribe.setShortcut(shortcuts["transcribe"])
        self.transcribe.setIcon(icons["sparkles"])
        self.transcribe.setToolTip(getActionTooltip(self.transcribe))
        self.transcribe.setCheckable(True)
        self.transcribe.setChecked(False)
        self.transcribe.setEnabled(False)
        self.transcribe.toggled.connect(self.transcribe_requested.emit)

        self.hidden_transcription = QAction(self.tr("&Hidden transcription"), self)
        self.hidden_transcription.setStatusTip(
            self.tr("Allow for smart splitting and auto-alignment operations")
        )
        self.hidden_transcription.setCheckable(True)
        self.hidden_transcription.setChecked(False)
        self.hidden_transcription.toggled.connect(self.transcribe_hidden_requested.emit)

        self.auto_align = QAction(self.tr("&Auto align"), self)
        self.auto_align.triggered.connect(self.request_auto_align.emit)

        # Operations
        self.auto_segment = QAction(self.tr("Auto &Segment"), self)
        self.auto_segment.setStatusTip(self.tr("Find segments based on sound activity"))
        self.auto_segment.triggered.connect(self.auto_segment_requested.emit)

        self.adapt_to_subtitles = QAction(self.tr("Adapt to &subtitles"), self)
        self.adapt_to_subtitles.setStatusTip(
            self.tr("Apply subtitles rules to the segments")
        )
        self.adapt_to_subtitles.triggered.connect(self.adapt_to_subtitles_requested.emit)

        self.render_frames = QAction(self.tr("&Render frames"), self)
        self.render_frames.triggered.connect(self.render_frames_requested.emit)

        # Segments actions
        self.delete_segment = QAction(f"{self.tr('Delete audio segment')}", self)
        self.delete_segment.triggered.connect(self.delete_segment_requested.emit)

        self.delete_utterance = QAction(self.tr("Delete utterance"), self)
        self.delete_utterance.setIcon(icons["trash"])
        self.delete_utterance.setToolTip(
            self.delete_utterance.text()
            + f" &lt;{QKeySequence(Qt.Key.Key_Delete).toString()}&gt;"
            + f"/&lt;{QKeySequence(Qt.Key.Key_Backspace).toString()}&gt;"
        )
        self.delete_utterance.triggered.connect(self.delete_utterance_requested.emit)

        # Text actions
        self.bold = QAction(self.tr("Bold"))
        self.bold.setShortcut(QKeySequence.StandardKey.Bold)
        self.bold.setIcon(icons["bold"])
        self.bold.setToolTip(getActionTooltip(self.bold))
        self.bold.triggered.connect(self.bold_requested.emit)

        self.italic = QAction(self.tr("Italic"))
        self.italic.setShortcut(QKeySequence.StandardKey.Italic)
        self.italic.setIcon(icons["italic"])
        self.italic.setToolTip(getActionTooltip(self.italic))
        self.italic.triggered.connect(self.italic_requested.emit)

        self.insert_newline = QAction(self.tr("Insert new line"))
        self.insert_newline.setShortcut(shortcuts["new_line"])
        self.insert_newline.setShortcutContext(Qt.ShortcutContext.WidgetShortcut)
        self.insert_newline.setIcon(icons["new_line"])
        self.insert_newline.setToolTip(getActionTooltip(self.insert_newline))
        self.insert_newline.triggered.connect(self.insert_newline_requested.emit)

        self.insert_em_dash = QAction(self.tr("Insert em dashes"))
        self.insert_em_dash.setShortcut(shortcuts["em_dash"])
        self.insert_em_dash.setIcon(icons["em_dashes"])
        self.insert_em_dash.setToolTip(getActionTooltip(self.insert_em_dash))
        self.insert_em_dash.triggered.connect(self.insert_em_dash_requested.emit)

        # Segment actions
        self.split_at_playhead_action = QAction(self.tr("Split at playhead"))
        self.split_at_playhead_action.triggered.connect(self.split_at_playhead_requested)

        self.move_head_action = ActionWithShortcutHint(self.tr("Move segment head"), self)
        self.move_head_action.setShortcut(shortcuts["crop_head"])
        self.move_head_action.triggered.connect(self.move_segment_head_requested)

        self.move_tail_action = ActionWithShortcutHint(self.tr("Move segment tail"), self)
        self.move_tail_action.setShortcut(shortcuts["crop_tail"])
        self.move_tail_action.triggered.connect(self.move_segment_tail_requested)

        # Selection actions
        # Their single-key shortcuts are handled in `WaveformWidget.keyPressEvent`.
        # The widget context keeps them from firing while typing in the text editor.
        self.toggle_selection = QAction(self.tr("Create a selection"), self)
        self.toggle_selection.setShortcut(shortcuts["select"])
        self.toggle_selection.setShortcutContext(Qt.ShortcutContext.WidgetShortcut)
        self.toggle_selection.setIcon(icons["select"])
        self.toggle_selection.setToolTip(
            f"{self.toggle_selection.text()} &lt;{shortcuts['select'].toString()}&gt;"
        )
        self.toggle_selection.setCheckable(True)
        self.toggle_selection.toggled.connect(self.toggle_selection_requested.emit)

        self.segment_from_selection = QAction(self.tr("Create segment from selection"), self)
        self.segment_from_selection.setShortcut(shortcuts["segment_from_selection"])
        self.segment_from_selection.setShortcutContext(Qt.ShortcutContext.WidgetShortcut)
        self.segment_from_selection.setIcon(icons["add_segment"])
        self.segment_from_selection.setToolTip(
            self.segment_from_selection.text()
            + f" &lt;{shortcuts['segment_from_selection'].toString()}&gt;"
        )
        self.segment_from_selection.triggered.connect(
            self.segment_from_selection_requested.emit
        )
