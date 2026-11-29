#!/usr/bin/env bash
# Activate the virtualenv and start the app. Run from anywhere: ./run.sh
cd "$(dirname "$0")" || exit 1
source .venv/bin/activate
exec python main.py
