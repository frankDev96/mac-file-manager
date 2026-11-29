"""Start the local server and open the UI in the browser."""
from __future__ import annotations

import json
import os
import subprocess
import threading
import webbrowser
from pathlib import Path

from flask import Flask, Response, jsonify, request, send_from_directory

from core import history, journal, music
from core.renamer import build_prefix_plan, resolve_conflicts
from core.scanner import check_corrupt, list_files

WEB_DIR = Path(__file__).parent / "web"
HOST = "127.0.0.1"
PORT = 5000

app = Flask(__name__)


@app.get("/")
def index():
    return send_from_directory(WEB_DIR, "index.html")


@app.get("/<path:filename>")
def static_files(filename: str):
    return send_from_directory(WEB_DIR, filename)


@app.get("/api/scan")
def api_scan():
    """Stream scan progress as Server-Sent Events.

    Each file is checked for corruption in turn: {"done": n, "total": N}.
    The last event is {"files": [...]}, with corrupt files first, then the rest in name order.
    """
    folder = request.args.get("folder", "")
    recursive = request.args.get("recursive") == "1"

    def fail(message: str):
        yield f"data: {json.dumps({'error': message})}\n\n"

    try:
        items = list_files(folder, recursive)
    except (NotADirectoryError, PermissionError) as exc:
        return Response(fail(str(exc)), mimetype="text/event-stream", headers={"Cache-Control": "no-cache"})

    def generate():
        total = len(items)
        for done, f in enumerate(items, start=1):
            f["corrupt"] = check_corrupt(f["path"])
            yield f"data: {json.dumps({'done': done, 'total': total})}\n\n"
        items.sort(key=lambda f: not f["corrupt"])  # stable: keeps name order inside each group
        yield f"data: {json.dumps({'files': items})}\n\n"

    return Response(generate(), mimetype="text/event-stream", headers={"Cache-Control": "no-cache"})


@app.get("/api/files")
def api_files():
    folder = request.args.get("folder", "")
    recursive = request.args.get("recursive") == "1"
    try:
        return jsonify(list_files(folder, recursive))
    except (NotADirectoryError, PermissionError) as exc:
        return jsonify({"error": str(exc)}), 400


@app.post("/api/choose-folder")
def api_choose_folder():
    """Show the native macOS folder picker (Finder). Returns {"folder": path} or {"cancelled": true}."""
    script = 'POSIX path of (choose folder with prompt "Choose a folder")'
    result = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, check=False)
    if result.returncode != 0:
        return jsonify({"cancelled": True})
    return jsonify({"folder": result.stdout.strip().rstrip("/") or "/"})


@app.post("/api/open-finder")
def api_open_finder():
    folder = Path((request.get_json(silent=True) or {}).get("folder", "")).expanduser()
    if not folder.is_dir():
        return jsonify({"error": f"Not a folder: {folder}"}), 400
    subprocess.run(["open", str(folder)], check=False)
    return jsonify({"ok": True})


def _paths_from(data: dict) -> list[str]:
    paths = data.get("paths") or []
    return [str(Path(p).expanduser()) for p in paths]


@app.post("/api/preview")
def api_preview():
    """Describe what an action will do, for the confirm dialog. Changes nothing."""
    data = request.get_json(silent=True) or {}
    action = data.get("action")
    paths = _paths_from(data)
    skipped: list[str] = []
    unchanged: list[str] = []
    if action == "prefix":
        plan, skip_paths, unchanged_paths = build_prefix_plan(paths)
        plan = resolve_conflicts(plan)  # same rule the real rename uses
        skipped = [Path(s).name for s in skip_paths]
        unchanged = [Path(s).name for s in unchanged_paths]
        items = [{"old": Path(o).name, "new": Path(n).name} for o, n in plan]
    elif action == "thumbnail":
        targets = music.plan_remove_thumbnail(paths)
        items = [{"old": i["name"], "new": "(cover art will be removed)"} for i in targets]
        unsupported = [Path(p).name for p in paths if not music.is_thumbnail_supported(p)]
        skipped = unsupported  # shown in the popup note; OGG is not supported
    elif action == "lyrics" and len(paths) == 1:
        i = music.plan_embed_lyrics(paths[0], data.get("text", ""))
        items = [{"old": i["name"], "new": f"(lyrics embedded, {i['lyrics_chars']} chars)"}]
    else:
        return jsonify({"error": "Unknown action or selection"}), 400
    return jsonify({
        "count": len(items),
        "items": items,
        "example": items[0] if items else None,
        "skipped": skipped,
        "unchanged": unchanged,
        "selected": len(paths),
    })


@app.post("/api/prefix")
def api_prefix():
    data = request.get_json(silent=True) or {}
    paths = _paths_from(data)
    if not paths:
        folder = data.get("folder", "")
        try:
            paths = [f["path"] for f in list_files(folder, bool(data.get("recursive")))]
        except (NotADirectoryError, PermissionError) as exc:
            return jsonify({"error": str(exc)}), 400

    plan, skip_paths, _unchanged = build_prefix_plan(paths)
    plan = resolve_conflicts(plan)
    skipped = [Path(s).name for s in skip_paths]
    done = []
    error = None
    try:
        for old, new in plan:
            os.rename(old, new)
            done.append((old, new))
    except OSError as exc:
        error = f"Stopped after {len(done)} files: {exc}"

    warning = None
    if done:
        try:
            journal.record(done)
        except OSError as exc:
            warning = f"Renamed, but could not write journal: {exc}"
        history.record("Rename with prefix", [{"kind": "rename", "old": o, "new": n} for o, n in done])

    if error:
        return jsonify({"error": error, "renamed": len(done), "warning": warning}), 500
    return jsonify({"renamed": len(done), "warning": warning, "skipped": skipped})


@app.post("/api/music/remove-thumbnail")
def api_remove_thumbnail():
    paths = _paths_from(request.get_json(silent=True) or {})
    targets = music.plan_remove_thumbnail(paths)
    op_id = history.new_op_id()
    changes: list[dict] = []
    failed: list[dict] = []
    # Each file is handled on its own, so one bad file does not stop the rest.
    for item in targets:
        try:
            backup = history.backup_file(item["path"], op_id)
        except OSError as exc:
            failed.append({"name": item["name"], "error": f"backup failed: {exc}"})
            continue
        try:
            music.remove_thumbnail(item["path"])
        except (OSError, ValueError) as exc:
            failed.append({"name": item["name"], "error": str(exc)})
            continue
        changes.append(backup)
    if changes:
        history.record(f"Remove thumbnail ({len(changes)} files)", changes, op_id=op_id)
    if failed:
        return jsonify({"error": f"{len(failed)} file(s) could not be changed", "removed": len(changes), "failed": failed}), 500
    return jsonify({"removed": len(changes), "failed": []})


@app.post("/api/music/lyrics")
def api_lyrics():
    data = request.get_json(silent=True) or {}
    paths = _paths_from(data)
    if len(paths) != 1:
        return jsonify({"error": "Select exactly one music file"}), 400
    text = data.get("text", "")
    path = paths[0]
    op_id = history.new_op_id()
    try:
        change = history.backup_file(path, op_id)
        music.embed_lyrics(path, text)
    except (OSError, ValueError) as exc:
        return jsonify({"error": str(exc)}), 500
    history.record(f"Embed lyrics in {Path(path).name}", [change], op_id=op_id)
    return jsonify({"ok": True})


@app.get("/api/history")
def api_history():
    return jsonify(history.list_ops())


@app.get("/api/history/<op_id>/changes")
def api_history_changes(op_id: str):
    try:
        return jsonify(history.get_changes(op_id))
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 404


@app.post("/api/history/<op_id>/revert")
def api_revert(op_id: str):
    try:
        history.revert(op_id)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except OSError as exc:
        return jsonify({"error": f"Revert failed: {exc}"}), 500
    return jsonify({"ok": True})


def main() -> None:
    url = f"http://{HOST}:{PORT}/"
    threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    app.run(host=HOST, port=PORT, debug=False)


if __name__ == "__main__":
    main()
