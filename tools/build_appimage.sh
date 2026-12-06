#!/usr/bin/env bash
# Build dist/yt-dnld-<version>-x86_64.AppImage in Docker (Ubuntu 22.04 base: glibc 2.35, so the AppImage
# runs on Ubuntu 22.04+, Debian 12+, Fedora, Arch, openSUSE Tumbleweed, ...).
#   tools/build_appimage.sh
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")/.."
SRC="$PWD"
if pwd -W >/dev/null 2>&1; then SRC="$(pwd -W)"; export MSYS_NO_PATHCONV=1; fi  # Git Bash on Windows
mkdir -p dist

inner='
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq software-properties-common curl file >/dev/null
add-apt-repository -y ppa:deadsnakes/ppa >/dev/null 2>&1
apt-get update -qq
apt-get install -y -qq python3.12 python3.12-venv python3.12-dev binutils \
  libgl1 libegl1 libxkbcommon0 libxkbcommon-x11-0 libxcb-cursor0 libxcb-icccm4 libxcb-keysyms1 libxcb-shape0 \
  libxcb-xinerama0 libxcb-randr0 libxcb-render-util0 libxcb-image0 libfontconfig1 libdbus-1-3 libglib2.0-0 \
  libwayland-client0 libwayland-cursor0 libwayland-egl1 >/dev/null
mkdir /build && tar -C /src --exclude=.venv --exclude=build --exclude=dist --exclude=.git --exclude=__pycache__ -cf - . | tar -C /build -xf -
cd /build
python3.12 -m venv /venv
/venv/bin/pip install -q -r requirements.txt pyinstaller
VERSION=$(/venv/bin/python -c "import ytdnld; print(ytdnld.__version__)")
/venv/bin/python -m PyInstaller --noconfirm --log-level WARN --distpath /out --workpath /work packaging/yt-dnld.spec

APPDIR=/AppDir
mkdir -p $APPDIR/usr/lib
cp -a /out/yt-dnld $APPDIR/usr/lib/yt-dnld
cp ytdnld/resources/icon.png $APPDIR/yt-dnld.png
cp ytdnld/resources/icon.png $APPDIR/.DirIcon
cat > $APPDIR/yt-dnld.desktop <<EOF
[Desktop Entry]
Type=Application
Name=yt-dnld
Comment=Download channels and playlists and keep them up to date
Exec=yt-dnld
Icon=yt-dnld
Terminal=false
Categories=AudioVideo;Network;
StartupWMClass=yt-dnld
EOF
cat > $APPDIR/AppRun <<"EOF"
#!/bin/sh
HERE="$(dirname "$(readlink -f "$0")")"
# yt-dlp installed by install-linux.sh lives in ~/.local/bin
export PATH="$HOME/.local/bin:$PATH"
exec "$HERE/usr/lib/yt-dnld/yt-dnld" "$@"
EOF
chmod +x $APPDIR/AppRun
curl -fsSL -o /appimagetool https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage
chmod +x /appimagetool
ARCH=x86_64 /appimagetool --appimage-extract-and-run --no-appstream $APPDIR /dist/yt-dnld-$VERSION-x86_64.AppImage >/dev/null
chmod 644 /dist/*.AppImage
ls -la /dist/*.AppImage
'
docker run --rm -v "$SRC:/src:ro" -v "$SRC/dist:/dist" ubuntu:22.04 bash -c "$inner"
