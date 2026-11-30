# CHANGELOG

## [] Unreleased

## [1.2.2] 2026-11-30

* Fixed a crash when playing a video with the Linux AppImage
* Fixed media files not being read with the Linux AppImage when ffmpeg is installed on the system
* Lighter packages: ffprobe isn't bundled anymore

## [1.2.1] 2026-11-30

* Updated missing translations
* Can now open more common audio and video files
* Fixed and normalized CI workflow files in a single file
* Added Linux AppImage published with each release
* Updated `ostilhou` module to prevent model list errors when offline

## [1.2] 2026-11-21

* "Open file" and "Save file" buttons in the top toolbar
* "Close file" command in the file menu
* Trackpad drag and zoom on waveform
* Better waveform (looks and optimization)
* Progress bar in block number's column (left of text)
* Length of longest line in segment displayed in status bar
* Set "preferences" shortcut to standard "ctrl+,"
* Sets 'media-path' metadata automatically
* Progress dialog with sequential tasks (as in transcribe -+> auto align)
* Fixed and optimized auto-segment algorithm
* Fixed auto-align command on Windows
* Fixed shortcut hints in menus on macOS
* Fixed text formatting at wrong character offset
* File manager refactoring
* Global terminal logger
* Document auto-rescue after a crash
* Autosaves newer than the last manual save are removed when closing a document
* Flat design toolbar buttons
* Light icons in dark mode, switched live with the system theme

## [1.1] 2026-05-01

* Auto-align sentence function
* Asynchronous Hunspell dictionary loading
* "Hidden transcription" opereration in menu
* More flexible crop head and crop tail operations
* Better "Adapt to subtitles" dialog
* Line number area
* Timecode display with direct input
* Improved visibility of the splitters handles
* Media total duration in status bar
* "new line" and "em dashes" buttons
* Changed icon for del segment
* Fixed missing translations
* Better document state save & restore
* Better drag & drop support
* Better save error handling
* Support for embedded timecodes in video files
* Changed downloaded models checksum to SHA256

## [1.0] 2025-11-20
