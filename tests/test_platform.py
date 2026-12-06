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
