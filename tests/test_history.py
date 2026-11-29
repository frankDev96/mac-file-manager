from pathlib import Path

import pytest

from core import history


def test_rename_is_reverted(tmp_path):
    hpath = tmp_path / "h.json"
    old = tmp_path / "a.txt"
    new = tmp_path / "001_a.txt"
    old.write_text("x")
    old.rename(new)
    op = history.record("Rename", [{"kind": "rename", "old": str(old), "new": str(new)}], path=hpath)

    history.revert(op, path=hpath)

    assert old.exists() and not new.exists()
    assert history.list_ops(hpath)[0]["reverted"] is True


def test_backup_is_restored(tmp_path):
    hpath = tmp_path / "h.json"
    backups = tmp_path / "bk"
    f = tmp_path / "song.mp3"
    f.write_bytes(b"original")
    change = history.backup_file(str(f), "op1", backup_root=backups)
    f.write_bytes(b"changed")
    op = history.record("Edit", [change], op_id="op1", path=hpath)

    history.revert(op, path=hpath)

    assert f.read_bytes() == b"original"


def test_revert_refuses_to_overwrite(tmp_path):
    hpath = tmp_path / "h.json"
    old = tmp_path / "a.txt"
    new = tmp_path / "b.txt"
    new.write_text("new")
    old.write_text("taken")
    op = history.record("Rename", [{"kind": "rename", "old": str(old), "new": str(new)}], path=hpath)

    with pytest.raises(ValueError):
        history.revert(op, path=hpath)
    assert new.exists()


def test_revert_twice_fails(tmp_path):
    hpath = tmp_path / "h.json"
    f = tmp_path / "a.txt"
    f.write_text("x")
    change = history.backup_file(str(f), "op2", backup_root=tmp_path / "bk")
    op = history.record("Edit", [change], op_id="op2", path=hpath)
    history.revert(op, path=hpath)
    with pytest.raises(ValueError):
        history.revert(op, path=hpath)


def test_empty_changes_not_recorded(tmp_path):
    hpath = tmp_path / "h.json"
    history.record("Nothing", [], path=hpath)
    assert history.list_ops(hpath) == []


def test_get_changes_lists_renames_and_backups(tmp_path):
    hpath = tmp_path / "h.json"
    changes = [
        {"kind": "rename", "old": "/x/En Maname 92.mp3", "new": "/x/092_En Maname.mp3"},
        {"kind": "backup", "path": "/x/song.mp3", "backup": "/b/0_song.mp3"},
    ]
    op_id = history.record("Rename", changes, path=hpath)

    rows = history.get_changes(op_id, path=hpath)

    assert rows == [
        {"old": "En Maname 92.mp3", "new": "092_En Maname.mp3"},
        {"old": "song.mp3", "new": "(restore from backup)"},
    ]


def test_get_changes_unknown_id_raises(tmp_path):
    with pytest.raises(ValueError):
        history.get_changes("nope", path=tmp_path / "h.json")
