"""Linux distribution detection from /etc/os-release."""
from ytdnld.platform_info import linux_family, parse_os_release

SAMPLES = {
    'NAME="Arch Linux"\nID=arch\n': "arch",
    'ID=omarchy\nID_LIKE=arch\n': "arch",
    'ID=ubuntu\nID_LIKE=debian\nPRETTY_NAME="Ubuntu 24.04 LTS"\n': "debian",
    'ID=linuxmint\nID_LIKE="ubuntu debian"\n': "debian",
    'ID=debian\n': "debian",
    'ID=fedora\n': "fedora",
    'ID="rocky"\nID_LIKE="rhel centos fedora"\n': "fedora",
    'ID="opensuse-tumbleweed"\nID_LIKE="opensuse suse"\n': "suse",
    'ID=nixos\n': "other",
}


def test_families():
    for text, fam in SAMPLES.items():
        assert linux_family(parse_os_release(text)) == fam, text


def test_pretty_name_quotes():
    assert parse_os_release('PRETTY_NAME="Ubuntu 24.04 LTS"\n')["PRETTY_NAME"] == "Ubuntu 24.04 LTS"


def test_restore_child_env_drops_bundled_library_path(monkeypatch):
    import ytdnld.__main__ as m
    monkeypatch.setattr(m.sys, "platform", "linux")
    monkeypatch.setattr(m.sys, "frozen", True, raising=False)
    monkeypatch.setenv("LD_LIBRARY_PATH", "/tmp/.mount_x/usr/lib/yt-dnld/_internal")
    monkeypatch.setenv("LD_LIBRARY_PATH_ORIG", "/opt/lib")
    m._restore_child_env()
    assert m.os.environ["LD_LIBRARY_PATH"] == "/opt/lib"
    assert "LD_LIBRARY_PATH_ORIG" not in m.os.environ

    monkeypatch.setenv("LD_LIBRARY_PATH", "/tmp/.mount_x/usr/lib/yt-dnld/_internal")
    m._restore_child_env()  # no _ORIG: the variable was not set before the bootloader
    assert "LD_LIBRARY_PATH" not in m.os.environ


def test_refresh_path_restores_lost_folders(tmp_path, monkeypatch):
    import os
    from ytdnld import platform_info, ytdlp
    tools = tmp_path / "tools"
    tools.mkdir()
    exe = tools / ("yt-dlp.exe" if os.name == "nt" else "yt-dlp")
    exe.write_text("")
    exe.chmod(0o755)
    first = str(tmp_path)
    monkeypatch.setenv("PATH", first)
    monkeypatch.setattr(platform_info, "tool_dirs", lambda: [str(tools), str(tools) + os.sep, str(tmp_path / "gone"), ""])
    found = ytdlp.find_tool("yt-dlp")
    assert found and os.path.samefile(found, exe)
    assert os.environ["PATH"].split(os.pathsep) == [first, str(tools)]  # appended once, order kept
