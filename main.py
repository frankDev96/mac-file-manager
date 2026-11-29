"""Start the local server and open the UI in the browser."""
from __future__ import annotations

import threading
import webbrowser
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory

from core.scanner import list_files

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


@app.get("/api/files")
def api_files():
    folder = request.args.get("folder", "")
    recursive = request.args.get("recursive") == "1"
    try:
        return jsonify(list_files(folder, recursive))
    except (NotADirectoryError, PermissionError) as exc:
        return jsonify({"error": str(exc)}), 400


def main() -> None:
    url = f"http://{HOST}:{PORT}/"
    threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    app.run(host=HOST, port=PORT, debug=False)


if __name__ == "__main__":
    main()
