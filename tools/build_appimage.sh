#!/usr/bin/env bash
# Build dist/yt-dnld-<version>-x86_64.AppImage.
#   tools/build_appimage.sh           in Docker (Ubuntu 22.04 base: glibc 2.35, so the AppImage runs on
#                                     Ubuntu 22.04+, Debian 12+, Fedora, Arch, openSUSE Tumbleweed, ...)
#   tools/build_appimage.sh --local   on this machine, with its python3 (3.11+) and no Docker. The AppImage
#                                     then needs a glibc at least as new as this machine's: fine for
#                                     yourself, use the Docker build for releases.
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")/.."
SRC="$PWD"
mkdir -p dist

# Builds from $SRC into $DIST, with scratch space in $W. Shared by both modes.
build() {
  local py="$1"
  rm -rf "$W/venv" "$W/out" "$W/work" "$W/AppDir"
  "$py" -m venv "$W/venv"
  "$W/venv/bin/pip" install -q -r "$SRC/requirements.txt" pyinstaller
  local version
  version=$(cd "$SRC" && "$W/venv/bin/python" -c "import ytdnld; print(ytdnld.__version__)")
  (cd "$SRC" && "$W/venv/bin/python" -m PyInstaller --noconfirm --log-level WARN \
     --distpath "$W/out" --workpath "$W/work" packaging/yt-dnld.spec)

  local appdir="$W/AppDir"
  mkdir -p "$appdir/usr/lib"
  cp -a "$W/out/yt-dnld" "$appdir/usr/lib/yt-dnld"
  cp "$SRC/ytdnld/resources/icon.png" "$appdir/yt-dnld.png"
  cp "$SRC/ytdnld/resources/icon.png" "$appdir/.DirIcon"
  cat > "$appdir/yt-dnld.desktop" <<EOF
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
  cat > "$appdir/AppRun" <<"EOF"
#!/bin/sh
HERE="$(dirname "$(readlink -f "$0")")"
# yt-dlp installed by install-linux.sh lives in ~/.local/bin
export PATH="$HOME/.local/bin:$PATH"
exec "$HERE/usr/lib/yt-dnld/yt-dnld" "$@"
EOF
  chmod +x "$appdir/AppRun"
  if [ ! -x "$W/appimagetool" ]; then
    curl -fsSL -o "$W/appimagetool" \
      https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage
    chmod +x "$W/appimagetool"
  fi
  local target="$DIST/yt-dnld-$version-x86_64.AppImage"
  ARCH=x86_64 "$W/appimagetool" --appimage-extract-and-run --no-appstream "$appdir" "$target" >/dev/null
  chmod 755 "$target"
  ls -la "$target"
}

if [ "${1:-}" = "--local" ]; then
  W="$SRC/build/appimage"  # build/ is ignored by git; the venv and appimagetool are reused next time
  DIST="$SRC/dist"
  mkdir -p "$W"
  build "${PYTHON:-python3}"
  exit 0
fi

if pwd -W >/dev/null 2>&1; then SRC="$(pwd -W)"; export MSYS_NO_PATHCONV=1; fi  # Git Bash on Windows
inner="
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
SRC=/build W=/w DIST=/dist
mkdir -p /w
$(declare -f build)
build python3.12
chmod 644 /dist/*.AppImage
"
docker run --rm -v "$SRC:/src:ro" -v "$SRC/dist:/dist" ubuntu:22.04 bash -c "$inner"
