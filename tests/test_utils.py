from pathlib import Path

import pytest

from anaouder.utils import extract_metadata, get_media_info, parse_ffmpeg_info


def test_extract_metadata():
    cases = [
        ("", ("", {})),
        ("{?}", ("{?}", {})),
        ("Salud deoc'h", ("Salud deoc'h", {})),
        (" gant esaouennoù  ", ("gant esaouennoù", {})),
        (
            "{GDG}Komzoù liammet d'un anv",
            ("Komzoù liammet d'un anv", {"speaker": "GDG"}),
        ),
        ("{key:val }", ("", {"key": "val"})),
        (
            "Kevarc'h ! {spk: Malo; gender: m}",
            ("Kevarc'h !", {"spk": "Malo", "gender": "m"}),
        ),
        ("a {?} b {key: val} c", ("a {?} b  c", {"key": "val"})),
    ]

    for query, result in cases:
        assert extract_metadata(query) == result


VIDEO_OUTPUT = """Input #0, mov,mp4,m4a,3gp,3g2,mj2, from 'video.mp4':
  Metadata:
    major_brand     : isom
    encoder         : Lavf62.6.100
  Duration: 00:28:14.80, start: 0.000000, bitrate: 5248 kb/s
  Stream group #0:0[0x3]: Track Reference:
    Stream #0:0[0x1](und): Video: h264 (High) (avc1 / 0x31637661), yuv420p(tv, bt709, progressive), 1920x1080 [SAR 1:1 DAR 16:9], 4982 kb/s, 25 fps, 25 tbr, 12800 tbn (default)
      Metadata:
        handler_name    : VideoHandler
        timecode        : 14:21:43:21
  Stream #0:1[0x2](und): Audio: aac (LC) (mp4a / 0x6134706D), 48000 Hz, stereo, fltp, 260 kb/s (default)
At least one output file must be specified
"""

NTSC_OUTPUT = """Input #0, mov,mp4,m4a,3gp,3g2,mj2, from 'ntsc.mov':
  Duration: 00:01:00.06, start: 0.000000, bitrate: 1000 kb/s
  Stream #0:0[0x1](und): Video: prores (HQ) (apch / 0x68637061), yuv422p10le(tv, progressive), 720x480, 900 kb/s, 29.97 fps, 29.97 tbr, 30k tbn (default)
      Metadata:
        timecode        : 01:00:00;00
"""

AUDIO_WITH_COVER_OUTPUT = """Input #0, mp3, from 'song.mp3':
  Duration: 00:03:21.50, start: 0.025057, bitrate: 320 kb/s
  Stream #0:0: Audio: mp3 (mp3float), 44100 Hz, stereo, fltp, 320 kb/s
  Stream #0:1: Video: mjpeg (Baseline), yuvj420p(pc, bt470bg/unknown/unknown), 500x500 [SAR 1:1 DAR 1:1], 90k tbr, 90k tbn (attached pic)
"""


def test_parse_ffmpeg_info_video():
    info = parse_ffmpeg_info(VIDEO_OUTPUT)
    assert info.duration == pytest.approx(1694.8)
    assert info.fps == 25.0
    assert (info.width, info.height) == (1920, 1080)
    assert info.timecode == "14:21:43:21"


def test_parse_ffmpeg_info_ntsc_framerate():
    info = parse_ffmpeg_info(NTSC_OUTPUT)
    assert info.fps == pytest.approx(30000 / 1001)
    assert (info.width, info.height) == (720, 480)
    assert info.timecode == "01:00:00;00"


def test_parse_ffmpeg_info_ignores_cover_picture():
    info = parse_ffmpeg_info(AUDIO_WITH_COVER_OUTPUT)
    assert info.duration == pytest.approx(201.5)
    assert info.fps is None
    assert info.width is None
    assert info.timecode is None


def test_get_media_info_audio_file():
    info = get_media_info(str(Path(__file__).parent / "test_file.wav"))
    assert info.duration == pytest.approx(41.66)
    assert info.fps is None


def test_get_media_info_unreadable_file(tmp_path):
    bad_file = tmp_path / "not_media.wav"
    bad_file.write_text("not a media file")
    with pytest.raises(RuntimeError):
        get_media_info(str(bad_file))
