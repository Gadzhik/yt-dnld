#!/usr/bin/env bash
# Start yt-dnld on Linux (Omarchy/Arch, ...). Creates .venv on the first run.
set -e
cd "$(dirname "$(readlink -f "$0")")"
if [ ! -x .venv/bin/python ]; then
    echo "First run: creating the Python environment..."
    # --system-site-packages: reuse pyside6 / yt-dlp from pacman if installed
    python3 -m venv --system-site-packages .venv
    .venv/bin/python -c "import PySide6" 2>/dev/null || .venv/bin/pip install -q -r requirements.txt
fi
command -v yt-dlp >/dev/null || echo "yt-dlp not found: sudo pacman -S yt-dlp"
command -v ffmpeg >/dev/null || echo "ffmpeg not found: sudo pacman -S ffmpeg"
exec .venv/bin/python -m ytdnld "$@"
