# Mac File Manager

Local web UI for group rename and reorganizing files on macOS.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
python main.py
```

Opens `http://127.0.0.1:5000` in your browser. Enter a folder path and click **Load folder**.

## Test

```bash
pytest
```

## Layout

- `core/`: pure file logic (scanner, renamer, organizer, journal). No web code.
- `web/`: single-page UI.
- `main.py`: Flask server.
- `tests/`: pytest tests.
