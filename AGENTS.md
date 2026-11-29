# AGENTS.md

Guidance for AI agents working in this repo.

## Overview

Mac File Manager is a local Flask web UI for group renaming and reorganizing files on macOS.
Entry point is `main.py`, which serves the UI at `http://127.0.0.1:5000` and opens it in the browser.

## Layout

- `core/`: pure file logic. `scanner.py` (list files), `renamer.py` (rename plans), `organizer.py` (move plans), `journal.py` (undo log). No Flask imports. Plan builders return `[(old, new)]` and do not touch disk.
- `main.py`: Flask routes (`/api/files`, `/api/prefix`). This is the only place that performs renames.
- `web/`: vanilla HTML/CSS/JS (`index.html`, `app.js`, `style.css`). No build step.
- `tests/`: pytest tests for `core/`.

## Commands

- Setup: `python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`
- Run: `python main.py`
- Test: `pytest`

## Rules

- Keep `core/` free of Flask and web code.
- Put new file operations in pure plan builders in `core/` first, and add a pytest test for them.
- Any operation that renames or moves files must call `journal.record(...)` and must not overwrite existing files (use `resolve_conflicts`).
- Run `pytest` before reporting a change as done.
- Do not commit `.venv/`, `.pytest_cache/`, or `__pycache__/` (already in `.gitignore`).
- Feature work goes on `ui-development` (or a new branch off `development`), not directly on `development`.

## Known gotchas

- The journal lives at `~/.mac_file_manager_journal.json`.
- Re-running "Rename all" on an already-prefixed folder adds a second prefix (e.g. `001_001_name`).
