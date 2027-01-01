"""German for a German Windows, English for everyone else."""

import ctypes
import os


def _german():
    chosen = os.environ.get("ARCHIE_LANG")
    if chosen:
        return chosen.lower().startswith("de")
    try:
        return ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF == 0x07
    except AttributeError:  # not Windows
        return False


GERMAN = _german()


def t(german, english):
    return german if GERMAN else english
