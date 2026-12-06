"""Tiny translation layer. Source strings are English; other languages map English -> translation.

    tr("New videos: {n}", n=3)

Add a language by creating a module ``ytdnld/lang_<code>.py`` with a ``STRINGS`` dict and listing it
in ``LANGUAGES``. ``tests/test_i18n.py`` fails if any ``tr()`` literal lacks a translation.
"""
from __future__ import annotations

import importlib

LANGUAGES = {"en": "English", "ru": "Русский"}

_lang = "en"
_table: dict[str, str] = {}


def set_language(code: str) -> None:
    global _lang, _table
    _lang = code if code in LANGUAGES else "en"
    _table = {}
    if _lang != "en":
        _table = importlib.import_module(f"ytdnld.lang_{_lang}").STRINGS


def language() -> str:
    return _lang


def tr(text: str, **kw) -> str:
    s = _table.get(text, text)
    return s.format(**kw) if kw else s
