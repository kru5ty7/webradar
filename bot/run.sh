#!/usr/bin/env bash
# Starts the bot service (route planner). Needs the radar helper running.
# Uses the helper's virtualenv when there is one.
cd "$(dirname "$0")/.." || exit 1
PY=helper/linux/.venv/bin/python
[ -x "$PY" ] || PY=python3
exec "$PY" bot/src/main.py "$@"
