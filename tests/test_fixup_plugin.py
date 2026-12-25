import os

import pytest

import eyed3.utils.prompt
from eyed3 import main
from eyed3.id3 import Tag
from eyed3.id3.frames import ImageFrame


@pytest.mark.parametrize("options, expected", [
    (["--dry-run"], ["a.mp3"]),
    ([], ["artist - 01 - title.mp3", "cover.jpg"]),
])
def test_fixup_cover_file_from_tag(tmp_path, monkeypatch, options, expected):
    music_dir = tmp_path / "artist - 2000 - album"
    music_dir.mkdir()
    audio_file = music_dir / "a.mp3"
    audio_file.write_bytes((b"\xff\xfb\x90\x00" + b"\x00" * 413) * 20)
    tag = Tag()
    tag.artist, tag.album, tag.title = "artist", "album", "title"
    tag.track_num = (1, 1)
    tag.recording_date = "2000"
    tag.images.set(ImageFrame.FRONT_COVER, b"\xff\xd8\xff\xe0", "image/jpeg")
    tag.save(str(audio_file))

    # The plugin sets this global; restore it after the test.
    monkeypatch.setattr(eyed3.utils.prompt, "DISABLE_PROMPT", None)
    # Accept the default of every prompt.
    monkeypatch.setattr("builtins.input", lambda *_: "")
    args, _, config = main.parseCommandLine(
        ["-P", "fixup", "--type", "lp", *options, str(music_dir)])
    assert main.main(args, config) == 0

    # The directory itself may be renamed by a real run.
    (result_dir,) = tmp_path.iterdir()
    assert sorted(os.listdir(result_dir)) == expected
