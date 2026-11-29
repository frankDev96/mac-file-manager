import pytest
import mutagen
from mutagen.id3 import ID3, APIC, USLT

from core import music

# Ten minimal MPEG-1 Layer III frames (silence) so mutagen can parse the file.
FRAME = b"\xff\xfb\x90\x00" + b"\x00" * 413


def make_mp3(path):
    path.write_bytes(FRAME * 10)
    tags = ID3()
    tags.add(APIC(encoding=3, mime="image/jpeg", type=3, desc="cover", data=b"\xff\xd8fake"))
    tags.save(path)
    return path


def test_is_music():
    assert music.is_music("/x/a.MP3")
    assert not music.is_music("/x/a.txt")


def test_remove_thumbnail(tmp_path):
    f = make_mp3(tmp_path / "a.mp3")
    assert music.has_thumbnail(str(f))
    assert music.plan_remove_thumbnail([str(f), str(tmp_path / "missing.mp3")]) == [
        {"path": str(f), "name": "a.mp3"}
    ]

    music.remove_thumbnail(str(f))

    assert not music.has_thumbnail(str(f))


def test_ogg_is_not_supported_for_thumbnail_removal(tmp_path):
    f = tmp_path / "a.ogg"
    f.write_bytes(b"not really ogg")
    assert not music.is_thumbnail_supported(str(f))
    assert music.plan_remove_thumbnail([str(f)]) == []
    with pytest.raises(ValueError):
        music.remove_thumbnail(str(f))


def test_remove_thumbnail_raises_for_unreadable_file(tmp_path):
    f = tmp_path / "bad.mp3"
    f.write_bytes(b"garbage, not audio")
    with pytest.raises(ValueError):
        music.remove_thumbnail(str(f))


def test_embed_lyrics(tmp_path):
    f = make_mp3(tmp_path / "b.mp3")
    music.embed_lyrics(str(f), "la la la")
    tags = ID3(str(f))
    uslt = tags.getall("USLT")
    assert len(uslt) == 1
    assert uslt[0].text == "la la la"


def test_preview_lyrics(tmp_path):
    p = music.plan_embed_lyrics(str(tmp_path / "c.mp3"), "abc")
    assert p["name"] == "c.mp3" and p["lyrics_chars"] == 3
