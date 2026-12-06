"""Every tr() string has a Russian translation with the same {placeholders}."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from list_strings import tr_strings  # noqa: E402

from ytdnld import i18n  # noqa: E402
from ytdnld.lang_ru import STRINGS  # noqa: E402

PH = re.compile(r"\{(\w+)\}")


def test_all_strings_translated():
    missing = [s for s in tr_strings() if s not in STRINGS]
    assert not missing, "missing Russian translations:\n" + "\n".join(missing)


def test_placeholders_match():
    bad = [k for k, v in STRINGS.items() if set(PH.findall(k)) != set(PH.findall(v))]
    assert not bad, bad


def test_switch_language():
    i18n.set_language("ru")
    assert i18n.tr("new: {n}", n=3) == "новых: 3"
    i18n.set_language("en")
    assert i18n.tr("new: {n}", n=3) == "new: 3"
