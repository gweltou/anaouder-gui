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
"""

from collections.abc import Iterator
from copy import deepcopy
from pathlib import Path

from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QTextBlock, QTextCursor, QUndoStack

from anaouder.cache_system import cache
from anaouder.commands import (
    AddSegmentCommand,
    DeleteSegmentsCommand,
    DeleteUtterancesCommand,
    InsertBlockCommand,
    JoinUtterancesCommand,
    MoveTextCursor,
    ResizeSegmentCommand,
)
from anaouder.interfaces import (
    BlockType,
    MyTextBlockUserData,
    Segment,
    SegmentId,
    TextEditorInterface,
)
from anaouder.services.aligner import (
    SmartSplitError,
    smart_split_text,
    smart_split_time,
)
from anaouder.services.logger import logger
from anaouder.strings import app_strings
from anaouder.ui.waveform.data import Handle
from anaouder.ui.waveform.waveform_widget import WaveformWidget
from anaouder.utils import LINE_BREAK, extract_metadata, extract_sentence_regions


class DocumentController(QObject):
    refresh_segment_info = Signal(int)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)

        self.media_path: Path | None = None  # Path to media
        self.document_path: Path | None = None  # Path to text document file
        self.segments: dict[SegmentId, Segment] = {}
        self._sorted_segments = []

        self.selected_segments: list = []
        self.active_segment_id: SegmentId | None = None

        self.text_widget: TextEditorInterface | None = None
        self.waveform_widget: WaveformWidget | None = None

        self.must_sort = False
        self.id_counter = 0
        self.undo_stack = QUndoStack(parent)

        self.memoized_segment = None  # Memoized transcription for one segment
        self.memoized_transcription_tokens = []


    def clear(self) -> None:
        """Clears the document"""
        # self.media_path = None
        # self.document_path = None
        self.segments.clear()
        self.id_counter = 0
        self.must_sort = True

        self.selected_segments = []
        self.active_segment_id = None

        if self.waveform_widget:
            self.waveform_widget.must_redraw = True

        # Clear text document
        if self.text_widget is not None:
            self.text_widget.document().clear()
            self.text_widget.updateLineNumberBarWidth()
            self.text_widget.updateLineNumberBar()

        self.undo_stack.clear()


    def setTextWidget(self, text_widget: TextEditorInterface) -> None:
        self.text_widget = text_widget
        self.text_widget.join_utterances.connect(self.joinUtterances)
        self.text_widget.delete_utterances.connect(self.deleteUtterances)
        self.text_widget.split_utterance.connect(self.splitUtteranceAtCharPos)
        self.text_widget.cursor_changed_signal.connect(self.on_text_cursor_changed)
        # self.text_widget.request_auto_align.connect(self.autoAlignSelectedBlocks)


    def setWaveformWidget(self, waveform_widget: WaveformWidget) -> None:
        self.waveform_widget = waveform_widget
        self.waveform_widget.select_segments.connect(self.select_from_waveform)
        self.waveform_widget.join_utterances.connect(self.joinUtterances)
        self.waveform_widget.delete_utterances.connect(self.deleteUtterances)
        self.waveform_widget.delete_segments.connect(self.deleteSegments)


    def setMediaPath(self, media_path: Path | None) -> None:
        self.media_path = media_path

    def get_media_path(self) -> Path | None:
        return self.media_path


    def setDocumentPath(self, file_path: Path | None) -> None:
        self.document_path = file_path


    def iterBlocks(self) -> Iterator[QTextBlock]:
        """Yields every valid block in the document, in order."""
        assert self.text_widget is not None

        block = self.text_widget.document().firstBlock()
        while block.isValid():
            yield block
            block = block.next()


    def loadData(self, data: list[tuple[str, Segment | None]]) -> None:
        """Load a document into the text widget and waveform widget.

        Args:
            data (list):
                List of document blocks (text, Segment)
        """
        # TODO: This function seems quite slow

        if self.text_widget is None:
            return

        self.clear()

        was_blocked = self.text_widget.document().blockSignals(True)
        for text, segment in data:
            segment_id = self.addSegment(segment) if segment else None
            self.text_widget.appendSentence(text, segment_id)
        self.text_widget.document().blockSignals(was_blocked)

        self.text_widget.updateLineNumberBarWidth()
        self.text_widget.updateLineNumberBar()


    def getData(self) -> list[tuple[str, Segment | None]]:
        assert self.text_widget is not None

        data = []

        for block in self.iterBlocks():
            text = self.getBlockHtml(block)
            utt_id = self.getBlockId(block)

            segment = None
            if utt_id != -1:
                segment = self.getSegment(utt_id)

            data.append((text, segment))

        return data


    def getDocumentState(self) -> dict:
        state = {}
        cursor = self.text_widget.textCursor()
        state["cursor_position"] = cursor.position()
        state["cursor_anchor"] = cursor.anchor()
        # state["n_blocks"] = main_window.text_edit.document().blockCount()
        state["blocks"] = []

        for block in self.iterBlocks():
            text = block.text()[:]
            data = deepcopy(block.userData().data) if block.userData() else {}
            data.pop("density", None)
            state["blocks"].append((text, data))

        state["segments"] = deepcopy(self.segments)
        return state


    def getBlockByNumber(self, block_number: int) -> QTextBlock | None:
        if self.text_widget is None:
            return None

        block = self.text_widget.document().findBlockByNumber(block_number)
        return block


    def setBlockId(self, block: QTextBlock, segment_id: SegmentId | None) -> None:
        """
        Set the segment id of a given block

        Args:
            block (QTextBlock)
            segment_id: SegmentId or None
        """
        logger.debug(f"setBlockId({block=}, {segment_id=})")
        if segment_id is None:
            block.setUserData(None)
        elif not block.userData():
            block.setUserData(MyTextBlockUserData({"seg_id": segment_id}))
        else:
            user_data = block.userData().data
            user_data["seg_id"] = segment_id

        self.text_widget.highlighter.rehighlightBlock(block)


    def getBlockId(self, block: QTextBlock) -> SegmentId:
        """Return utterance id associated to block or -1"""
        data = block.userData()
        if not data:
            return -1

        user_data = data.data
        if "seg_id" in user_data:
            return user_data["seg_id"]

        return -1


    def getBlockById(self, segment_id: SegmentId) -> QTextBlock | None:
        """Iterates over all blocks to find the first one
        that has the given segment_id.
        """
        for block in self.iterBlocks():
            data = block.userData()
            if data and data.data["seg_id"] == segment_id:
                return block
        return None


    def getBlockType(self, block: QTextBlock) -> BlockType:
        text = block.text()

        # Find and crop comments
        i = text.find("#")
        if i >= 0:
            text = text[:i]
        text = text.strip()

        if not text:
            return BlockType.EMPTY_OR_COMMENT

        text, metadata = extract_metadata(text)
        if metadata and not text:
            return BlockType.METADATA_ONLY

        # This block is a sentence, check if it is aligned or not
        if not block.userData():
            return BlockType.NOT_ALIGNED

        user_data = block.userData().data
        if "seg_id" in user_data:
            segment_id: SegmentId = user_data["seg_id"]
            if segment_id in self.segments:
                return BlockType.ALIGNED

        return BlockType.NOT_ALIGNED


    def getBlockHtml(self, block: QTextBlock | None) -> str | None:
        if self.text_widget is None:
            return None
        if block is None:
            return None

        return self.text_widget.getBlockHtmlAndMask(block)[0]


    def getBlockMetadata(self, block: QTextBlock) -> dict:
        metadata: MyTextBlockUserData = block.userData()
        if metadata:
            return metadata.data
        return {}


    def setBlockMetadata(self, block: QTextBlock, metadata: dict | None) -> None:
        if metadata:
            block.setUserData(MyTextBlockUserData(metadata))
        else:
            block.setUserData(None)
        self.text_widget.highlighter.rehighlightBlock(block)


    def updateBlockMetadata(self, block: QTextBlock, metadata: dict) -> None:
        block_metadata = self.getBlockMetadata(block)
        block_metadata.update(metadata)
        block.setUserData(MyTextBlockUserData(block_metadata))
        self.text_widget.highlighter.rehighlightBlock(block)


    def getNewSegmentId(self) -> SegmentId:
        """Returns the next available segment ID"""
        seg_id = self.id_counter
        self.id_counter += 1
        return seg_id


    def addSegment(
        self, segment: Segment, segment_id: SegmentId | None = None
    ) -> SegmentId:
        logger.debug(f"addSegment({segment=}, {segment_id=})")
        if segment_id is None:
            segment_id = self.getNewSegmentId()
        self.segments[segment_id] = segment

        self.must_sort = True
        self.waveform_widget.must_redraw = True
        return segment_id


    def getSegment(self, segment_id: SegmentId) -> Segment | None:
        if segment_id in self.segments:
            return self.segments[segment_id]
        return None


    def updateSegment(self, segment_id: SegmentId, segment: Segment) -> None:
        """Updates a segment already present in document"""
        assert segment_id in self.segments
        self.segments[segment_id] = segment
        self.updateUtteranceDensity(segment_id)

        self.must_sort = True
        self.waveform_widget.must_redraw = True
        self.refresh_segment_info.emit(segment_id)


    def removeSegment(self, segment_id: SegmentId) -> None:
        assert segment_id in self.segments
        del self.segments[segment_id]
        self.must_sort = True
        self.waveform_widget.must_redraw = True


    def getSortedSegments(self) -> list[tuple[SegmentId, Segment]]:
        """Return the list of (SegmentId, Segment), sorted by start time"""
        if self.must_sort:
            self._sorted_segments = sorted(self.segments.items(), key=lambda x: x[1])
            self.must_sort = False
        return self._sorted_segments


    def getPrevSegmentId(self, segment_id: SegmentId) -> SegmentId:
        """
        Returns the ID of the segment before the currently selected one, or -1.
        If no segment are selected, return the previous one relative to the playhead.

        Returns:
            A segment ID or -1
        """
        sorted_segments = self.getSortedSegments()

        if segment_id is None:
            segment_id = self.active_segment_id

        if segment_id == -1:
            # Check relative to playhead position
            for i, (seg_id, (start, _)) in enumerate(sorted_segments):
                if start > self.waveform_widget.playhead:
                    if i > 0:
                        return sorted_segments[i - 1][0]
                    return -1
        else:
            for i, (seg_id, _) in enumerate(sorted_segments):
                if seg_id == segment_id:
                    if i > 0:
                        return sorted_segments[i - 1][0]
                    return -1
        return -1


    def getNextSegmentId(self, segment_id: SegmentId | None = None) -> SegmentId:
        """
        Returns the ID of the segment after the currently selected one, or -1.
        If no segment are selected, return the next one relative to the playhead.

        Returns:
            A segment ID or -1
        """
        if segment_id is None:
            segment_id = self.waveform_widget.active_segment_id

        sorted_segments = self.getSortedSegments()

        if segment_id == -1:
            # Check relative to playhead position
            for i, (segment_id, (_, end)) in enumerate(sorted_segments):
                if end > self.waveform_widget.playhead:
                    if i < len(sorted_segments) - 1:
                        return sorted_segments[i][0]
                    return -1
        else:
            for i, (seg_id, _) in enumerate(sorted_segments):
                if seg_id == segment_id:
                    if i < len(sorted_segments) - 1:
                        return sorted_segments[i + 1][0]
                    return -1
        return -1


    def getNextAlignedBlock(self, block: QTextBlock) -> QTextBlock | None:
        while True:
            block = block.next()

            if not block.isValid():
                return None

            if self.getBlockType(block) == BlockType.ALIGNED:
                return block


    def getPrevAlignedBlock(self, block: QTextBlock) -> QTextBlock | None:
        while True:
            block = block.previous()

            if not block.isValid():
                return None

            if self.getBlockType(block) == BlockType.ALIGNED:
                return block


    def getSegmentsAtTime(
        self, position_sec: float, onset=0.0, offset=0.0
    ) -> list[SegmentId]:
        """Return the list of IDs of all segment at a given positiont"""
        segment_ids = []
        for segment_id, (start, end) in self.getSortedSegments():
            # Give precedence to the segment that starts at this timecode
            # rather than the one that ends at this timecode
            if start - 0.001 - onset <= position_sec < end + offset:
                segment_ids.append(segment_id)
            elif start - onset > position_sec:
                return segment_ids
        return segment_ids


    def getSegmentsAtTimeOffsets(
        self, position_sec: float, offsets: dict[SegmentId, tuple]
    ) -> list[SegmentId]:
        """Return the list of IDs of all segment at a given position"""
        logger.debug(f"getSegmentAtTimeOffsets({position_sec=})")
        segment_ids = []
        for segment_id, (start, end) in self.getSortedSegments():
            # Give precedence to the segment that starts at this timecode
            # rather than the one that ends at this timecode
            onset, offset = offsets.get(segment_id, (0.0, 0.0))
            if start - onset <= position_sec < end + offset:
                segment_ids.append(segment_id)
            elif start - onset > position_sec:
                return segment_ids
        return segment_ids


    def getUtterancesForExport(self) -> list[tuple[str, Segment]]:
        """Return all sentences and segments for export"""
        assert self.text_widget is not None

        utterances = []
        for block in self.iterBlocks():
            if self.getBlockType(block) in (
                BlockType.ALIGNED,
                BlockType.METADATA_ONLY,
            ):
                text = self.text_widget.getBlockHtmlAndMask(block)[0]

                # Remove extra spaces
                lines = [" ".join(line.split()) for line in text.split(LINE_BREAK)]
                text = LINE_BREAK.join(lines)

                block_id = self.getBlockId(block)
                segment = self.getSegment(block_id)
                utterances.append((text, segment))
        return utterances


    def getTextById(self, segment_id: SegmentId) -> str | None:
        block = self.getBlockById(segment_id)
        if block is None:
            return None
        return block.text()


    def getUtteranceDensity(self, segment_id: SegmentId) -> float:
        """Get the density (chars/s) field of an utterance"""
        logger.debug(f"getUtteranceDensity({segment_id=})")

        if self.waveform_widget is None:
            return 0.0

        # If resizing, return the uncommited resizing density
        if (
            self.waveform_widget.resizing_state.handle
            and self.waveform_widget.active_segment_id == segment_id
        ):
            return self.waveform_widget.resizing_state.density

        block = self.getBlockById(segment_id)
        if not block:
            logger.warning("No block found for id: {seg_id}")
            return 0.0

        block_metadata = block.userData().data
        if "density" not in block_metadata:
            self.updateUtteranceDensity(segment_id)

        return block_metadata.get("density", 0.0)


    def updateUtteranceDensity(self, segment_id: SegmentId) -> None:
        """Update the density (chars/s) field of an utterance"""
        logger.debug(f"updateUtteranceDensity({segment_id=})")
        assert self.text_widget is not None

        block = self.getBlockById(segment_id)
        if block is None:
            return

        # Count the number of characters in sentence
        num_chars = self.getSentenceLength(block)

        segment = self.getSegment(segment_id)
        if not segment:
            return

        start, end = segment
        dur = end - start
        if dur > 0.0:
            new_density = num_chars / dur
            # current_density = block.userData().data.get("density", -1.0)
            block.userData().data["density"] = new_density


    def getSentenceLength(self, block: QTextBlock) -> int:
        """Returns length of sentence, stripped of metadata and comments"""
        if not block:
            return 0.0
        sentence_splits = extract_sentence_regions(block.text())
        return sum([e - s for s, e in sentence_splits], 0)


    def getSubtitleAtPosition(self, position_sec: float) -> tuple[SegmentId, str]:
        """
        Return (seg_id, sentence, tokens) or None
        if there is any utterance at that time position

        Args:
            position_sec (float): Time position

        Return:
            A tuple of:
                * SegmentID
                * HTML formatted sentence
                * List of transcription tokens
        """
        if self.text_widget is None:
            return (-1, "")

        seg_ids = self.getSegmentsAtTime(position_sec)
        if not seg_ids:
            return (-1, "")
        seg_id = seg_ids[0]

        # Remove metadata from subtitle text
        block = self.getBlockById(seg_id)
        if block is None:
            return (-1, "")

        html, _ = self.text_widget.getBlockHtmlAndMask(block)
        return (seg_id, html)


    def getTranscriptionFor(self, segment_id: SegmentId) -> list:
        """Return a list of transcription tokens"""

        segment = self.getSegment(segment_id)
        if segment is None:
            return []

        if segment_id == self.memoized_segment:
            return self.memoized_transcription_tokens

        tokens = self.getTranscriptionForSegment(segment[0], segment[1])
        self.memoized_segment = segment_id
        self.memoized_transcription_tokens = tokens
        return tokens


    def getTranscriptionForSegment(
        self, segment_start: float, segment_end: float
    ) -> list:
        """Return a list of transcription tokens"""

        assert segment_start < segment_end

        cached_transcription = (
            cache.get_media_transcription(self.media_path) if self.media_path else None
        )
        if cached_transcription:
            # if segment_end <= cached_transcription[-1][1]:
            tr_len = len(cached_transcription)
            # Get tokens range corresponding to current segment
            i = 0
            while i < tr_len and cached_transcription[i][1] < segment_start:
                i += 1
            j = i
            while j < tr_len and cached_transcription[j][0] < segment_end:
                j += 1
            tokens_range = cached_transcription[i:j]
            return tokens_range
        return []


    def splitUtteranceAtCharPos(self, segment_id: SegmentId, position: int) -> None:
        """
        Split audio segment, given a char relative position in sentence
        Called from the textEdit widget.
        """
        logger.debug(f"splitFromText({segment_id=}, {position=})")

        block = self.getBlockById(segment_id)
        segment = self.getSegment(segment_id)

        if block is None or segment is None:
            return

        seg_start, seg_end = segment
        text = block.text()

        left_text = text[:position].rstrip()
        right_text = text[position:].lstrip()
        left_seg = None
        right_seg = None

        # Check if we can "smart split"
        cached_transcription = (
            cache.get_media_transcription(self.media_path) if self.media_path else None
        )
        if cached_transcription:
            if seg_end <= cached_transcription[-1][1]:
                tr_len = len(cached_transcription)
                # Get tokens range corresponding to current segment
                i = 0
                while i < tr_len and cached_transcription[i][1] < seg_start:
                    i += 1
                j = i
                while j < tr_len and cached_transcription[j][0] < seg_end:
                    j += 1
                tokens_range = cached_transcription[i:j]

                try:
                    logger.debug('"Smart" splitting')
                    left_seg, right_seg = smart_split_text(text, position, tokens_range)
                    left_seg[0] = seg_start
                    right_seg[1] = seg_end
                except SmartSplitError as e:
                    logger.warning(
                        app_strings.TR_CANT_SMART_SPLIT + f": {e}", show_status=True
                    )
                except Exception as e:
                    logger.error(app_strings.TR_CANT_SMART_SPLIT + f": {e}")

        if not left_seg or not right_seg:
            # Revert to naive splitting method
            dur = seg_end - seg_start
            pc = position / len(text)
            left_seg = [seg_start, seg_start + dur * pc - 0.05]
            right_seg = [seg_start + dur * pc + 0.05, seg_end]
            logger.debug("Ratio splitting")

        self._split_utterance(segment_id, left_text, right_text, left_seg, right_seg)


    def splitUtteranceAtTimePos(self, segment_id: SegmentId, timepos: float) -> None:
        logger.debug(f"splitFromWaveform({segment_id=}, {timepos=})")

        if segment_id < 0:
            return

        block = self.getBlockById(segment_id)
        if block is None:
            return

        segment = self.getSegment(segment_id)
        if not segment:
            return

        seg_start, seg_end = segment
        if not (seg_start < timepos < seg_end):
            return

        text = block.text()

        left_seg = [seg_start, timepos]
        right_seg = [timepos, seg_end]
        left_text = None
        right_text = None

        # Check if we can "smart split"
        cached_transcription = (
            cache.get_media_transcription(self.media_path) if self.media_path else None
        )
        if cached_transcription:
            if seg_end <= cached_transcription[-1][1]:
                tr_len = len(cached_transcription)
                # Get tokens range corresponding to current segment
                i = 0
                while i < tr_len and cached_transcription[i][1] < seg_start:
                    i += 1
                j = i
                while j < tr_len and cached_transcription[j][0] < seg_end:
                    j += 1
                tokens_range = cached_transcription[i:j]

                try:
                    logger.debug("Smart splitting")
                    left_text, right_text = smart_split_time(
                        text, timepos, tokens_range
                    )
                except Exception as e:
                    logger.error(app_strings.TR_CANT_SMART_SPLIT + f": {e}")

        if left_text is None or right_text is None:
            # Add en empty sentence after
            left_text = text[:]
            right_text = ""

        self._split_utterance(segment_id, left_text, right_text, left_seg, right_seg)


    def splitUtteranceAtPlayhead(self) -> None:
        active_segment_id = self.waveform_widget.active_segment_id
        playhead_pos = self.waveform_widget.playhead
        self.splitUtteranceAtTimePos(active_segment_id, playhead_pos)


    def _split_utterance(
        self,
        seg_id: SegmentId,
        left_text: str,
        right_text: str,
        left_seg: list,
        right_seg: list,
    ) -> None:

        if self.text_widget is None or self.waveform_widget is None:
            return

        left_id = self.getNewSegmentId()
        right_id = self.getNewSegmentId()

        self.undo_stack.beginMacro("split utterance")
        self.undo_stack.push(
            DeleteUtterancesCommand(
                self, self.text_widget, self.waveform_widget, [seg_id]
            )
        )
        self.undo_stack.push(
            AddSegmentCommand(self, self.waveform_widget, left_seg, left_id)
        )
        print(f"{self.text_widget.textCursor().position()=}")
        self.undo_stack.push(
            InsertBlockCommand(
                self,
                self.text_widget,
                self.text_widget.textCursor().position(),
                seg_id=left_id,
                text=left_text,
                after=True,
            )
        )
        self.undo_stack.push(
            AddSegmentCommand(self, self.waveform_widget, right_seg, right_id)
        )
        self.undo_stack.push(
            InsertBlockCommand(
                self,
                self.text_widget,
                self.text_widget.textCursor().position(),
                seg_id=right_id,
                text=right_text,
                after=True,
            )
        )
        # Set cursor at the beggining of the right utterance
        cursor = self.text_widget.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.StartOfBlock)
        self.undo_stack.push(MoveTextCursor(self.text_widget, cursor.position()))
        self.undo_stack.endMacro()

        # self.text_edit.setTextCursor(cursor)
        self.text_widget.highlightUtterances([right_id])
        self.waveform_widget.must_redraw = True


    def joinUtterances(self, segment_ids) -> None:
        """
        Join many segments in one.
        Keep the segment ID of the first selected utterance in the document;
        the blocks between the selected utterances are joined as well.
        """
        if self.text_widget is None or self.waveform_widget is None:
            return

        self.undo_stack.push(
            JoinUtterancesCommand(
                self, self.text_widget, self.waveform_widget, segment_ids
            )
        )


    def select_utterances(
        self,
        seg_ids: list[SegmentId],
        active_block_id: SegmentId | None = None,
        with_cursor = False
    ) -> None:
        """Highlight the given utterances on the waveform
        and in the text editor. Optionally move the cursor as well.

        Args:
            seg_ids (list of SegmentId):
                IDs of utterances to highlight

            with_cursor (bool):
                Move the cursor if True
        """
        logger.debug(f"DocumentController.select_utterances({seg_ids=}, {active_block_id=}, {with_cursor=})")

        if self.waveform_widget is None or self.text_widget is None:
            return

        self.selected_segments = seg_ids
        self.active_segment_id = active_block_id

        # Highlight the selected ids on the waveform
        self.waveform_widget.setActive(seg_ids or None)

        self.text_widget.highlightUtterances(seg_ids or None)

        # Sets the text cursor position to the first block in list
        if with_cursor:
            assert active_block_id is not None

            active_block = self.getBlockById(active_block_id)
            if active_block is not None:
                cursor = self.text_widget.textCursor()
                cursor.setPosition(active_block.position())
                self.text_widget.setTextCursor(cursor)
                self.text_widget.cursorPositionChanged.emit()  # We need to force it if the block is already selected


    def get_active_utterance_id(self) -> SegmentId | None:
        return self.active_segment_id


    def moveHead(self) -> None:
        logger.debug("moveHead")
        if self.waveform_widget is None:
            return

        active_segment_id = self.waveform_widget.active_segment_id
        playhead = self.waveform_widget.playhead

        if segment := self.getSegment(active_segment_id):
            if playhead < segment[1]:
                # Stop at the previous segment
                prev_segment_id = self.getPrevSegmentId(active_segment_id)
                if prev_segment := self.getSegment(prev_segment_id):
                    playhead = max(playhead, prev_segment[1])

                self.undo_stack.push(
                    ResizeSegmentCommand(self, active_segment_id, playhead, segment[1])
                )
        elif self.waveform_widget.selection_is_active:
            self.waveform_widget.resizeSelection(playhead, Handle.LEFT)

    def moveTail(self) -> None:
        logger.debug("moveTail")
        if self.waveform_widget is None:
            return

        active_segment_id = self.waveform_widget.active_segment_id
        playhead = self.waveform_widget.playhead

        if segment := self.getSegment(active_segment_id):
            if playhead > segment[0]:
                # Stop at the next segment
                next_segment_id = self.getNextSegmentId(active_segment_id)
                if next_segment := self.getSegment(next_segment_id):
                    playhead = min(playhead, next_segment[0])

                self.undo_stack.push(
                    ResizeSegmentCommand(self, active_segment_id, segment[0], playhead)
                )
        elif self.waveform_widget.selection_is_active:
            self.waveform_widget.resizeSelection(playhead, Handle.RIGHT)


    def get_selected_blocks_and_time_range(self) -> tuple[list[QTextBlock], list] | None:
        """Returns the selected text blocks and the corresponding time range."""
        logger.debug("autoAlignSelectedBlocks()")

        if self.text_widget is None or self.waveform_widget is None:
            return

        start_range = 0.0
        end_range = self.waveform_widget.audio_len

        cursor = self.text_widget.textCursor()

        # Find the range of non-aligned blocks to align
        # Stop at first aligned block, if there is any in the cursor selection
        to_align: list[QTextBlock] = []

        if cursor.hasSelection():
            block = self.text_widget.findBlock(cursor.selectionStart())
            end_block = self.text_widget.findBlock(cursor.selectionEnd())
            assert (block is not None) and (end_block is not None)
            assert block.blockNumber() <= end_block.blockNumber()

            while block.isValid() and block is not end_block:
                block_type = self.getBlockType(block)
                if block_type is BlockType.NOT_ALIGNED:
                    to_align.append(block)
                elif block_type == BlockType.ALIGNED:
                    break
                block = block.next()
        else:
            block = cursor.block()
            block_type = self.getBlockType(block)
            if block_type is BlockType.NOT_ALIGNED:
                to_align.append(block)

        if not to_align:
            return

        # Find previous aligned block to get the audio range start time
        block = to_align[0].previous()
        while block.isValid():
            block_type = self.getBlockType(block)
            if block_type is BlockType.ALIGNED:
                block_id = self.getBlockId(block)
                block_segment = self.getSegment(block_id)
                if block_segment is not None:
                    start_range = block_segment[1]
                    break
            block = block.previous()

        # Find next aligned block to get the audio range end time
        block = to_align[-1].next()
        while block.isValid():
            block_type = self.getBlockType(block)
            if block_type is BlockType.ALIGNED:
                block_id = self.getBlockId(block)
                block_segment = self.getSegment(block_id)
                if block_segment is not None:
                    end_range = block_segment[0]
                    break
            block = block.next()

        time_range = [start_range, end_range]

        return (to_align, time_range)


    def deleteUtterances(self, segment_ids: list[SegmentId]) -> None:
        """Delete both segments and sentences"""
        if (self.text_widget is None) or (self.waveform_widget is None):
            return

        if segment_ids:
            if self.waveform_widget.active_segment_id in segment_ids:
                self.refresh_segment_info.emit(-1)
            self.undo_stack.push(
                DeleteUtterancesCommand(
                    self, self.text_widget, self.waveform_widget, segment_ids
                )
            )
        else:
            logger.message(self.tr("Select one or more utterances first"))


    def deleteSegments(self, segments_id: list[SegmentId]) -> None:
        """Delete segments but keep sentences"""
        self.undo_stack.push(
            DeleteSegmentsCommand(
                self, self.text_widget, self.waveform_widget, segments_id
            )
        )


    def selectAll(self) -> None:
        self.selected_segments = [id for id, _ in self.getSortedSegments()]
        self.waveform_widget.active_segments = self.selected_segments
        self.waveform_widget.active_segment_id = self.active_segment_id
        self.waveform_widget.must_redraw = True


    def on_text_cursor_changed(
        self,
        seg_ids: list[SegmentId],
        active_utterance: int
    ) -> None:
        logger.debug(f"DocumentController.on_text_cursor_changed({seg_ids=}, {active_utterance=})")
        self.select_utterances(
            seg_ids,
            active_utterance if active_utterance >= 0 else None
        )


    def select_from_waveform(
        self,
        seg_ids: list[SegmentId],
        active_segment_id: SegmentId
    ) -> None:
        """Called when the user clicks on the waveform area.
        Scroll the text widget to display the sentence.

        Args:
            seg_ids (list): ID of selected segments or None
        """
        logger.debug(f"DocumentController.select_from_waveform({seg_ids=}, {active_segment_id=})")

        active_block_id = active_segment_id if active_segment_id >= 0 else None

        self.select_utterances(
            seg_ids,
            active_block_id,
            with_cursor = not active_block_id is None
        )
