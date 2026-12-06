#!/usr/bin/env bash
# Check install-linux.sh on several distributions in Docker.
#
#   tools/test_linux_docker.sh                    # all images
#   tools/test_linux_docker.sh ubuntu:24.04       # one image
#
# In each container: copy the repo, run install-linux.sh, start yt-dnld for a few seconds on a virtual X
# server (Xvfb, real xcb platform plugin), run the test suite.
set -u
cd "$(dirname "$(readlink -f "$0")")/.."
IMAGES=("$@")
[ ${#IMAGES[@]} -eq 0 ] && IMAGES=(archlinux:latest ubuntu:24.04 debian:12 fedora:latest opensuse/tumbleweed ubuntu:22.04)

inner='
set -e
pm_install() {
  if command -v pacman >/dev/null; then pacman -Sy --noconfirm --needed "$@" >/dev/null
  elif command -v apt-get >/dev/null; then apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq "$@" >/dev/null
  elif command -v dnf >/dev/null; then dnf install -y -q "$@" >/dev/null
  elif command -v zypper >/dev/null; then zypper --non-interactive install --no-recommends "$@" >/dev/null; fi
}
# test-only tools: Xvfb and xauth (xvfb-run)
if command -v pacman >/dev/null; then pacman -Syu --noconfirm >/dev/null; pm_install xorg-server-xvfb xorg-xauth which
elif command -v apt-get >/dev/null; then pm_install xvfb xauth
elif command -v dnf >/dev/null; then pm_install xorg-x11-server-Xvfb xorg-x11-xauth which
elif command -v zypper >/dev/null; then pm_install xvfb-run xauth which; fi
mkdir /app && tar -C /src --exclude=.venv --exclude=__pycache__ --exclude=.pytest_cache --exclude=.git -cf - . | tar -C /app -xf - && cd /app
./install-linux.sh
echo "--- distro seen by the app:"
.venv/bin/python -c "from ytdnld.platform_info import distro; print(distro())"
echo "--- GUI start (xcb on Xvfb, 8 s):"
set +e
HOME=/root QT_QPA_PLATFORM=xcb timeout 8 xvfb-run -a ./yt-dnld.sh > /tmp/gui.log 2>&1
code=$?
set -e
cat /tmp/gui.log | grep -v "^$" | tail -5
if [ $code -ne 124 ]; then echo "GUI exited early with code $code"; exit 1; fi
echo "GUI ran until timeout: OK"
.venv/bin/python -m pip install -q pytest
QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest -q 2>&1 | tail -1
'

# Git Bash on Windows: give docker a Windows path and stop MSYS from rewriting "/src".
SRC="$PWD"
if pwd -W >/dev/null 2>&1; then SRC="$(pwd -W)"; export MSYS_NO_PATHCONV=1; fi

for img in "${IMAGES[@]}"; do
  name="ytdnld-test-$(echo "$img" | tr ':/' '--')"
  echo "===== $img"
  docker run --rm --name "$name" -v "$SRC:/src:ro" -v ytdnld-pip-cache:/root/.cache/pip "$img" bash -c "$inner" \
    > "${TMPDIR:-/tmp}/$name.log" 2>&1
  code=$?
  tail -12 "${TMPDIR:-/tmp}/$name.log"
  echo "===== $img: $([ $code -eq 0 ] && echo PASS || echo "FAIL ($code)")  (full log ${TMPDIR:-/tmp}/$name.log)"
done
