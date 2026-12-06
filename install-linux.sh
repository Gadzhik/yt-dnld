#!/usr/bin/env bash
# Install on Omarchy/Arch: dependencies from pacman + an app launcher entry (Walker etc.).
set -e
DIR="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
if command -v pacman >/dev/null; then
    sudo pacman -S --needed --noconfirm yt-dlp ffmpeg python pyside6
fi
chmod +x "$DIR/yt-dnld.sh"
mkdir -p "$HOME/.local/share/applications"
cat > "$HOME/.local/share/applications/yt-dnld.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=yt-dnld
Comment=Download channels and playlists and keep them up to date
Exec=$DIR/yt-dnld.sh
Icon=$DIR/ytdnld/resources/icon.png
Terminal=false
Categories=AudioVideo;Network;
EOF
echo "Done. Run $DIR/yt-dnld.sh or pick yt-dnld in the app launcher."
