"""List files in a folder with basic metadata."""
from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path


def list_files(folder: str, recursive: bool = False) -> list[dict]:
    root = Path(folder).expanduser()
    if not root.is_dir():
        raise NotADirectoryError(f"Not a folder: {folder}")

    paths = root.rglob("*") if recursive else root.iterdir()
    items = []
    for p in sorted(paths):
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
