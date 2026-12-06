"""Which OS / Linux distribution we run on, and the matching install and update commands for yt-dlp."""
from __future__ import annotations

import sys
from pathlib import Path

FAMILIES = {
    "arch": {"arch", "archarm", "manjaro", "endeavouros", "garuda", "cachyos", "omarchy"},
    "debian": {"debian", "ubuntu", "linuxmint", "pop", "elementary", "zorin", "kali", "raspbian", "neon", "deepin"},
    "fedora": {"fedora", "rhel", "centos", "rocky", "almalinux", "nobara", "ultramarine"},
    "suse": {"opensuse", "opensuse-tumbleweed", "opensuse-leap", "suse", "sles"},
}


def parse_os_release(text: str) -> dict[str, str]:
    out = {}
    for line in text.splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def linux_family(os_release: dict[str, str]) -> str:
    """arch | debian | fedora | suse | other, from ID and ID_LIKE of /etc/os-release."""
    ids = [os_release.get("ID", "").lower()] + os_release.get("ID_LIKE", "").lower().split()
    for i in ids:
        for fam, members in FAMILIES.items():
            if i in members or (fam == "suse" and i.startswith("opensuse")):
                return fam
    return "other"


def distro() -> tuple[str, str]:
    """(family, pretty name). On Windows/macOS: ("windows"/"macos", name)."""
    if sys.platform.startswith("win"):
        return "windows", "Windows"
    if sys.platform == "darwin":
        return "macos", "macOS"
    for p in ("/etc/os-release", "/usr/lib/os-release"):
        try:
            info = parse_os_release(Path(p).read_text(encoding="utf-8", errors="replace"))
        except OSError:
            continue
        return linux_family(info), info.get("PRETTY_NAME") or info.get("ID", "Linux")
    return "other", "Linux"


def install_command(family: str) -> str:
    return {
        "windows": "winget install yt-dlp.yt-dlp yt-dlp.FFmpeg",
        "arch": "sudo pacman -S yt-dlp ffmpeg",
        "debian": "./install-linux.sh",
        "fedora": "sudo dnf install yt-dlp ffmpeg-free",
        "suse": "sudo zypper install yt-dlp ffmpeg",
    }.get(family, "./install-linux.sh")


def system_update_command(family: str) -> str:
    """Command that updates yt-dlp installed as a distribution package."""
    return {
        "arch": "sudo pacman -Syu yt-dlp",
        "fedora": "sudo dnf upgrade yt-dlp",
        "suse": "sudo zypper update yt-dlp",
        # The Debian/Ubuntu package is usually far behind YouTube: replace it with the official release.
        "debian": "sudo apt remove yt-dlp && ./install-linux.sh",
    }.get(family, "./install-linux.sh")
