"""List files in a folder with basic metadata."""
from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

import mutagen

from core.music import is_music


def check_corrupt(path: str) -> bool:
    """True if a music file cannot be read by mutagen (broken header or tags).

    Header/tag check only: it does not detect damage in the middle of the audio data.
    Non-music files are never reported as corrupt.
    """
    if not is_music(path):
        return False
    try:
        return mutagen.File(path) is None
    except Exception:
        return True


def list_files(folder: str, recursive: bool = False) -> list[dict]:
    root = Path(folder).expanduser()
    if not root.is_dir():
        raise NotADirectoryError(f"Not a folder: {folder}")

    paths = root.rglob("*") if recursive else root.iterdir()
    items = []
    for p in sorted(paths, key=lambda p: (p.name.lower(), str(p))):
        if p.is_dir() or p.name.startswith("."):
            continue
        st = p.stat()
        items.append({
            "name": p.name,
            "path": str(p),
            "size": st.st_size,
            "modified": datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds"),
            "extension": p.suffix.lower().lstrip("."),
        })
    return items
