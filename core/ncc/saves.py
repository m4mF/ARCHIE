"""Finds V's newest savegame and reads its quests. Read-only: nothing is ever written to that folder."""

import ctypes
from datetime import datetime
import json
import os
from pathlib import Path
import re
import struct
import uuid

from ncc.journal import murmur3_path, probe_data

FOLDER = re.compile(r"(?:Manual|Auto|Quick|PointOfNoReturn|EndGame)Save-\d+", re.I)
SAVED_GAMES = "4C5C32FF-BB9D-43B0-B5B4-2D72E54EAAA4"  # Windows knows where it is, also after it was moved
SAVE_FILES = ("metadata.9.json", "sav.dat", "screenshot.png")
LIFE_PATHS = {"Corporate": "Corpo"}  # as in the save -> as in the journal


def default_root():
    base = Path.home() / "Saved Games"
    if os.name == "nt":
        try:
            found = ctypes.c_wchar_p()
            guid = (ctypes.c_byte * 16).from_buffer_copy(uuid.UUID(SAVED_GAMES).bytes_le)
            if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(guid), 0, None, ctypes.byref(found)) == 0:
                base = Path(found.value)
                ctypes.windll.ole32.CoTaskMemFree(found)
        except (AttributeError, OSError):
            pass
    return base / "CD Projekt Red" / "Cyberpunk 2077"


def _signature(path):
    try:
        found = path.stat()
        return found.st_size, found.st_mtime_ns
    except OSError:
        return None


def snapshot(root):
    """{folder: (signature of metadata.9.json, of sav.dat)}, cheap enough to look every few seconds."""
    try:
        folders = [f for f in root.iterdir() if FOLDER.fullmatch(f.name) and f.is_dir()]
    except OSError:
        return {}
    return {f: (_signature(f / "metadata.9.json"), _signature(f / "sav.dat")) for f in folders}


def read_metadata(folder):
    document = json.loads((folder / "metadata.9.json").read_text(encoding="utf-8-sig"))
    meta = document["Data"]["metadata"]
    if not isinstance(meta.get("finishedQuests"), str):
        raise ValueError("finishedQuests is missing")
    return meta


def saved_at(meta):
    return datetime.strptime(meta["timestampString"], "%H:%M:%S, %d.%m.%Y")


def newest(seen):
    """The folder saved last and its metadata. seen: from snapshot(). ValueError while a newer one is still being written."""
    found, broken = [], []
    for folder, signatures in seen.items():
        if None in signatures:
            broken.append(folder)
            continue
        try:
            meta = read_metadata(folder)
            found.append((saved_at(meta), signatures[1][1], folder.name, folder, meta))
        except (OSError, ValueError, TypeError, KeyError):
            broken.append(folder)
    if not found:
        raise ValueError("no readable save")
    *_, folder, meta = max(found, key=lambda entry: entry[:3])
    written = max(s[1] for s in seen[folder])
    for other in broken:
        if max((s[1] for s in seen[other] if s), default=0) > written:
            raise ValueError(f"{other.name} is newer, but not readable")
    return folder, meta


def quest_states(folder, meta, paths):
    """{path in the journal: state}, only for the paths asked for. ValueError if file and metadata do not belong together."""
    data = (folder / "sav.dat").read_bytes()
    if meta.get("fileSize") != len(data):
        raise ValueError("sav.dat has another size than its metadata says")
    if len(data) < 21:
        raise ValueError("sav.dat is too short")
    time, date = struct.unpack_from("<II", data, 13)
    saved = datetime(date >> 20, ((date >> 15) % 32) + 1, ((date >> 10) % 32) + 1, time >> 22, (time >> 16) & 63, (time >> 10) & 63)
    if saved != saved_at(meta):  # compared as a time, because the game writes "1.01.2027" on the first nine days of a month
        raise ValueError("sav.dat is from another time than its metadata")
    states = {record["hash"]: record["state"] for record in probe_data(data)["records"]}
    hashes = {}
    for path in paths:
        hashes.setdefault(murmur3_path(path), []).append(path)
    return {found[0]: states[key] for key, found in hashes.items() if len(found) == 1 and key in states}
