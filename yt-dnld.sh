#!/usr/bin/env bash
# Start yt-dnld on Linux. The first run creates .venv (run install-linux.sh first for system packages).
set -e
cd "$(dirname "$(readlink -f "$0")")"
# yt-dlp installed by install-linux.sh lives here; desktop sessions don't always have it on PATH.
export PATH="$HOME/.local/bin:$PATH"

if [ ! -x .venv/bin/python ]; then
    PY=""
    for c in python3.14 python3.13 python3.12 python3.11 python3; do
        if command -v "$c" >/dev/null && "$c" -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; then
            PY="$c"; break
        fi
    done
    if [ -z "$PY" ]; then
        echo "Python 3.11 or newer is required. Run ./install-linux.sh" >&2; exit 1
    fi
    echo "First run: creating the Python environment..."
    # --system-site-packages: reuse pyside6 from the distribution if installed
    "$PY" -m venv --system-site-packages .venv
    .venv/bin/python -m pip install -q -r requirements.txt
fi
command -v yt-dlp >/dev/null || echo "yt-dlp not found: run ./install-linux.sh" >&2
command -v ffmpeg >/dev/null || echo "ffmpeg not found: run ./install-linux.sh" >&2
exec .venv/bin/python -m ytdnld "$@"
