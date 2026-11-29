"""Record applied batches so the last batch can be undone."""
from __future__ import annotations

import json
from pathlib import Path

JOURNAL_PATH = Path.home() / ".mac_file_manager_journal.json"


def load(path: Path = JOURNAL_PATH) -> list[list[list[str]]]:
    if not path.exists():
        return []
    return json.loads(path.read_text())


def save(batches: list, path: Path = JOURNAL_PATH) -> None:
    path.write_text(json.dumps(batches, indent=2))


def record(plan: list[tuple[str, str]], path: Path = JOURNAL_PATH) -> None:
    batches = load(path)
    batches.append([list(pair) for pair in plan])
    save(batches, path)
