from core.scanner import check_corrupt, list_files

# Ten minimal MPEG-1 Layer III frames (silence), enough for mutagen to parse.
FRAME = b"\xff\xfb\x90\x00" + b"\x00" * 413


def test_truncated_or_garbage_music_file_is_corrupt(tmp_path):
    bad = tmp_path / "bad.mp3"
    bad.write_bytes(b"not audio at all")
    assert check_corrupt(str(bad)) is True


def test_valid_music_file_is_not_corrupt(tmp_path):
    good = tmp_path / "good.mp3"
    good.write_bytes(FRAME * 10)
    assert check_corrupt(str(good)) is False


def test_non_music_file_is_never_corrupt(tmp_path):
    txt = tmp_path / "notes.txt"
    txt.write_bytes(b"\x00\x01garbage")
    assert check_corrupt(str(txt)) is False


def test_list_files_still_returns_metadata(tmp_path):
    (tmp_path / "a.txt").write_text("x")
    items = list_files(str(tmp_path))
    assert [i["name"] for i in items] == ["a.txt"]
