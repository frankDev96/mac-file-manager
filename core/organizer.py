"""Build reorganize (move) plans by extension. Pure: nothing is moved here."""
from __future__ import annotations

from pathlib import Path


def build_extension_plan(paths: list[str], base_folder: str) -> list[tuple[str, str]]:
    """Move each file into base_folder/<extension>/ . Files without extension go to 'no_extension'."""
    base = Path(base_folder).expanduser()
    plan = []
    for old in paths:
        p = Path(old)
        ext = p.suffix.lower().lstrip(".") or "no_extension"
        plan.append((str(p), str(base / ext / p.name)))
    return plan
