"""Local history of applied operations, with revert.

Each operation stores a list of changes:
- {"kind": "rename", "old": str, "new": str}
- {"kind": "backup", "path": str, "backup": str}  (original bytes of a file, saved before a tag edit)

Revert undoes changes in reverse order. Pure file logic: no Flask imports.
"""
from __future__ import annotations

import json
import shutil
import time
import uuid
from pathlib import Path

HISTORY_PATH = Path.home() / ".mac_file_manager_history.json"
BACKUP_DIR = Path.home() / ".mac_file_manager_backups"


def load(path: Path = HISTORY_PATH) -> list[dict]:
    if not path.exists():
        return []
    return json.loads(path.read_text())


def save(ops: list[dict], path: Path = HISTORY_PATH) -> None:
    path.write_text(json.dumps(ops, indent=2))


def backup_file(src: str, op_id: str, backup_root: Path = BACKUP_DIR) -> dict:
    """Copy `src` into the backup folder for `op_id` and return a backup change record."""
    dest_dir = backup_root / op_id
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / f"{len(list(dest_dir.iterdir()))}_{Path(src).name}"
    shutil.copy2(src, dest)
    return {"kind": "backup", "path": src, "backup": str(dest)}


def new_op_id() -> str:
    return uuid.uuid4().hex[:12]


def record(label: str, changes: list[dict], op_id: str | None = None, path: Path = HISTORY_PATH) -> str:
    """Append an operation. Returns its id. Does nothing if there are no changes."""
    op_id = op_id or new_op_id()
    if not changes:
        return op_id
    ops = load(path)
    ops.append({
        "id": op_id,
        "label": label,
        "time": time.strftime("%Y-%m-%d %H:%M:%S"),
        "changes": changes,
        "reverted": False,
    })
    save(ops, path)
    return op_id


def list_ops(path: Path = HISTORY_PATH) -> list[dict]:
    """Newest first, without the bulky change lists."""
    ops = load(path)
    return [
        {"id": o["id"], "label": o["label"], "time": o["time"], "count": len(o["changes"]), "reverted": o["reverted"]}
        for o in reversed(ops)
    ]


def get_changes(op_id: str, path: Path = HISTORY_PATH) -> list[dict]:
    """Display rows for one operation, in the order they were applied.

    Renames show "old -> new" file names. Backups (tag edits) show the file name and a restore note.
    Raises ValueError if the operation is unknown.
    """
    op = next((o for o in load(path) if o["id"] == op_id), None)
    if op is None:
        raise ValueError("Unknown history entry")
    rows = []
    for change in op["changes"]:
        if change["kind"] == "rename":
            rows.append({"old": Path(change["old"]).name, "new": Path(change["new"]).name})
        elif change["kind"] == "backup":
            rows.append({"old": Path(change["path"]).name, "new": "(restore from backup)"})
    return rows


def revert(op_id: str, path: Path = HISTORY_PATH) -> None:
    """Undo one operation. Raises ValueError if it is unknown, already reverted, or a rename target is taken."""
    ops = load(path)
    op = next((o for o in ops if o["id"] == op_id), None)
    if op is None:
        raise ValueError("Unknown history entry")
    if op["reverted"]:
        raise ValueError("Already reverted")

    for change in reversed(op["changes"]):
        if change["kind"] == "rename":
            src, dst = Path(change["new"]), Path(change["old"])
            if not src.exists():
                raise ValueError(f"Cannot revert: {src.name} is missing")
            if dst.exists():
                raise ValueError(f"Cannot revert: {dst.name} already exists")
            src.rename(dst)
        elif change["kind"] == "backup":
            shutil.copy2(change["backup"], change["path"])

    op["reverted"] = True
    save(ops, path)
