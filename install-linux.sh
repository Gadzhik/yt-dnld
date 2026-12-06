#!/usr/bin/env bash
# Install yt-dnld on Linux. Detects the distribution from /etc/os-release and installs the dependencies with
# its package manager (pacman, apt, dnf, zypper), creates the Python environment and an app launcher entry.
#
#   ./install-linux.sh            install
#   ./install-linux.sh --no-deps    skip system packages (only Python environment + launcher)
#   ./install-linux.sh --deps-only  only system packages: yt-dlp, ffmpeg, Qt libraries (for the AppImage)
set -euo pipefail

DIR="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
BIN="$HOME/.local/bin"
NO_DEPS=0
DEPS_ONLY=0
[ "${1:-}" = "--no-deps" ] && NO_DEPS=1
[ "${1:-}" = "--deps-only" ] && DEPS_ONLY=1

say()  { printf '\033[1;36m==>\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m!!\033[0m %s\n' "$*" >&2; }
die()  { printf '\033[1;31mxx\033[0m %s\n' "$*" >&2; exit 1; }

SUDO=""
if [ "$(id -u)" -ne 0 ]; then
    command -v sudo >/dev/null && SUDO="sudo" || SUDO=""
fi

# ---------------------------------------------------------------- distribution
DISTRO_ID="unknown"; DISTRO_LIKE=""; DISTRO_NAME="unknown Linux"
if [ -r /etc/os-release ]; then
    # shellcheck disable=SC1091
    . /etc/os-release
    DISTRO_ID="${ID:-unknown}"; DISTRO_LIKE="${ID_LIKE:-}"; DISTRO_NAME="${PRETTY_NAME:-$DISTRO_ID}"
fi

family() {
    for id in $DISTRO_ID $DISTRO_LIKE; do
        case "$id" in
            arch|archarm|manjaro|endeavouros|garuda|cachyos|omarchy) echo arch; return ;;
            debian|ubuntu|linuxmint|pop|elementary|zorin|kali|raspbian|neon|deepin) echo debian; return ;;
            fedora|rhel|centos|rocky|almalinux|nobara|ultramarine) echo fedora; return ;;
            opensuse*|suse|sles) echo suse; return ;;
        esac
    done
    command -v pacman >/dev/null && { echo arch; return; }
    command -v apt-get >/dev/null && { echo debian; return; }
    command -v dnf >/dev/null && { echo fedora; return; }
    command -v zypper >/dev/null && { echo suse; return; }
    echo other
}
FAMILY="$(family)"
say "Detected: $DISTRO_NAME (family: $FAMILY)"

# Official yt-dlp release in ~/.local/bin: always current and self-updating (yt-dlp -U).
# The standalone build needs no Python (system python3 may be too old); other CPUs get the Python zipapp.
install_ytdlp_release() {
    mkdir -p "$BIN"
    local asset="yt-dlp"
    case "$(uname -m)" in
        x86_64|amd64) asset="yt-dlp_linux" ;;
        aarch64|arm64) asset="yt-dlp_linux_aarch64" ;;
    esac
    say "Installing the latest yt-dlp release ($asset) to $BIN/yt-dlp"
    local url="https://github.com/yt-dlp/yt-dlp/releases/latest/download/$asset"
    if command -v curl >/dev/null; then curl -fsSL "$url" -o "$BIN/yt-dlp"
    else wget -qO "$BIN/yt-dlp" "$url"; fi
    chmod +x "$BIN/yt-dlp"
}

have_python311() {
    local c
    for c in python3.14 python3.13 python3.12 python3.11 python3; do
        command -v "$c" >/dev/null && "$c" -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null && return 0
    done
    return 1
}

# ---------------------------------------------------------------- system packages
if [ "$NO_DEPS" -eq 0 ]; then
    case "$FAMILY" in
        arch)
            say "Installing packages with pacman"
            $SUDO pacman -S --needed --noconfirm python yt-dlp ffmpeg pyside6
            ;;
        debian)
            say "Installing packages with apt"
            $SUDO apt-get update -qq
            # Qt runtime libraries needed by the PySide6 wheel (X11 and Wayland).
            $SUDO env DEBIAN_FRONTEND=noninteractive apt-get install -y -qq \
                python3 python3-venv python3-pip ffmpeg curl ca-certificates \
                libgl1 libegl1 libxkbcommon0 libxkbcommon-x11-0 libxcb-cursor0 libxcb-icccm4 libxcb-keysyms1 \
                libxcb-shape0 libxcb-xinerama0 libxcb-randr0 libxcb-render-util0 libxcb-image0 \
                libfontconfig1 libdbus-1-3 libglib2.0-0 libwayland-client0 libwayland-cursor0 libwayland-egl1
            # Older releases (Ubuntu 22.04, Debian 11) ship Python 3.10 or older: add python3.11 if available.
            if ! have_python311; then
                say "System Python is older than 3.11 — installing python3.11"
                $SUDO env DEBIAN_FRONTEND=noninteractive apt-get install -y -qq python3.11 python3.11-venv                     || warn "python3.11 is not available in your repositories."
            fi
            # The apt yt-dlp is usually too old for YouTube: use the official release instead.
            install_ytdlp_release
            ;;
        fedora)
            say "Installing packages with dnf"
            $SUDO dnf install -y -q python3 python3-pip yt-dlp curl \
                mesa-libGL mesa-libEGL libxkbcommon-x11 xcb-util-cursor xcb-util-wm xcb-util-keysyms \
                xcb-util-renderutil xcb-util-image fontconfig dbus-libs
            # Full ffmpeg comes from RPM Fusion; ffmpeg-free (Fedora) is enough for merging and embedding.
            command -v ffmpeg >/dev/null || $SUDO dnf install -y -q ffmpeg 2>/dev/null \
                || $SUDO dnf install -y -q ffmpeg-free
            ;;
        suse)
            say "Installing packages with zypper"
            $SUDO zypper --non-interactive install --no-recommends python3 python3-pip ffmpeg curl \
                Mesa-libGL1 Mesa-libEGL1 libxkbcommon-x11-0 libxcb-cursor0 libxcb-icccm4 libxcb-keysyms1 \
                libxcb-render-util0 libxcb-image0 libgthread-2_0-0 libglib-2_0-0 fontconfig libdbus-1-3 \
                || warn "Some packages could not be installed — see the messages above."
            # openSUSE Leap ships Python 3.6 as python3: add python311.
            if ! have_python311; then
                say "System Python is older than 3.11 — installing python311"
                $SUDO zypper --non-interactive install python311 \
                    || warn "python311 is not available in your repositories."
            fi
            command -v yt-dlp >/dev/null || $SUDO zypper --non-interactive install yt-dlp 2>/dev/null \
                || install_ytdlp_release
            ;;
        *)
            warn "Unknown distribution: install Python 3.11+, ffmpeg and yt-dlp with your package manager."
            command -v yt-dlp >/dev/null || install_ytdlp_release
            ;;
    esac
fi

if [ "$DEPS_ONLY" -eq 1 ]; then
    export PATH="$BIN:$PATH"
    say "yt-dlp: $(command -v yt-dlp >/dev/null && yt-dlp --version || echo 'NOT FOUND')"
    say "ffmpeg: $(command -v ffmpeg >/dev/null && echo found || echo 'NOT FOUND')"
    say "Dependencies installed."
    exit 0
fi

# ---------------------------------------------------------------- Python environment
PY=""
for c in python3.14 python3.13 python3.12 python3.11 python3 python; do
    if command -v "$c" >/dev/null && "$c" -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; then
        PY="$(command -v "$c")"; break
    fi
done
[ -n "$PY" ] || die "Python 3.11 or newer is required (found: $(python3 --version 2>&1 || echo none)).
On Ubuntu 22.04 / Debian 11 / openSUSE Leap install a newer Python (e.g. python3.11) and run this script again."
say "Python: $PY ($("$PY" --version 2>&1))"

cd "$DIR"
if [ -x .venv/bin/python ] && ! .venv/bin/python -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; then
    rm -rf .venv
fi
if [ ! -x .venv/bin/python ]; then
    say "Creating the Python environment (.venv)"
    # --system-site-packages: reuse pyside6 from the distribution where it is installed (Arch).
    "$PY" -m venv --system-site-packages .venv || die "Could not create the environment. Debian/Ubuntu: sudo apt install python3-venv"
fi
.venv/bin/python -m pip install -q --upgrade pip 2>/dev/null || true
say "Installing Python packages (PySide6, yt-dlp module)"
.venv/bin/python -m pip install -q -r requirements.txt
.venv/bin/python -c "import PySide6.QtWidgets" || die "PySide6 does not load — see the error above."

# ---------------------------------------------------------------- launcher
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
StartupWMClass=yt-dnld
EOF
command -v update-desktop-database >/dev/null && update-desktop-database -q "$HOME/.local/share/applications" || true

# ---------------------------------------------------------------- summary
export PATH="$BIN:$PATH"
echo
say "yt-dlp: $(command -v yt-dlp >/dev/null && yt-dlp --version || echo 'NOT FOUND')"
say "ffmpeg: $(command -v ffmpeg >/dev/null && echo found || echo 'NOT FOUND')"
say "Done. Start yt-dnld from the app launcher or run: $DIR/yt-dnld.sh"
