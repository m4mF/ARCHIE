"""The mods A.R.C.H.I.E. needs: which version fits which game, what is installed, and what lies in "Mod-Downloads".

Nothing is ever downloaded here. The user gets every mod from its author's page. Standard library only.
"""

from dataclasses import dataclass
from datetime import datetime
from functools import lru_cache
import hashlib
import json
import mmap
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import struct
import zipfile

import archie_version as versions
import find_game
from lang import t

CET = PurePosixPath("bin/x64/plugins/cyber_engine_tweaks")
PLUGINS = PurePosixPath("red4ext/plugins")
ARCHIE_INIT = CET / "mods/ArchieShardPopup/init.lua"
GAMES = ("2.5", "2.51")          # the game versions A.R.C.H.I.E. knows
TOP_FOLDERS = ("archive", "bin", "engine", "mods", "r6", "red4ext")  # nothing else is written into the game folder
RECORD = "installed-mods.json"   # in A.R.C.H.I.E.'s folder: what this setup put into the game folder

# How good a mod is. In this order, so that the best copy can be picked.
MISSING, WRONG, UNKNOWN, OK = range(4)

# DeepBide-RedSocket has no readable version (0.5.3 calls itself 0.5.2 in places), its DLL is known by its
# checksum. Both are from the authors' release-manifest.json.
REDSOCKET = {
    "40c76ec43cf56f16ca40d7441e8bdd108d1794b4d52cca00110b57328ec9a245": (0, 5, 2),
    "fe5e8a848e92fd53bd2233e87183bb87cea2021b86cdc3ee1024bfe6271a73da": (0, 5, 3),
}


# --- versions -----------------------------------------------------------
REDMOD = "tools/redmod/bin/redMod.exe"


def file_versions(data):
    """(file version, product version) from the version resource of an .exe or .dll, or None."""
    at = len(data)
    while (at := data.rfind(b"\xbd\x04\xef\xfe", 0, at)) != -1:
        if len(data) - at >= 24:
            _, layout, file_high, file_low, product_high, product_low = struct.unpack_from("<6I", data, at)
            if layout == 0x10000:
                return tuple((high >> 16, high & 0xFFFF, low >> 16, low & 0xFFFF)
                             for high, low in ((file_high, file_low), (product_high, product_low)))
    return None


def game_version(game):
    """'2.5', '2.51' and so on, or None if it cannot be read."""
    try:
        path = Path(game) / find_game.GAME_EXE
        stat = path.stat()
    except OSError:
        return None
    return _game_version(path, stat.st_size, stat.st_mtime_ns)


@lru_cache
def _game_version(path, _size, _changed):
    try:
        with open(path, "rb") as file, \
                mmap.mmap(file.fileno(), 0, access=mmap.ACCESS_READ) as data:
            found = file_versions(data)
    except (OSError, ValueError):
        return None
    if not found or not found[1][0]:
        return None
    major, minor, patch = found[1][:3]
    if minor >= 10:  # in case the game ever writes 2.51 as 2, 51
        minor, patch = divmod(minor, 10)
    return f"{major}.{minor}{patch or ''}"  # the real game writes 2.51 as 2, 5, 1 (seen in the Steam version)


def number(text):
    """'2.51' -> (2, 51), '2.5' -> (2, 50): the game counts like that."""
    major, _, minor = text.partition(".")
    return int(major), int(minor.ljust(2, "0"))


def rules_for(version):
    """The game version whose mods are needed. An unknown or newer game gets those of the newest one."""
    return version if version in GAMES else GAMES[-1]


def dotted(version):
    return ".".join(map(str, version))


def _resource(data):
    found = file_versions(data)
    return found[0][:3] if found and any(found[0]) else None


def _redsocket(data):
    return REDSOCKET.get(hashlib.sha256(data).hexdigest())


def _telemetry(data):
    """1.2.0 knows only game version 2.5, everything newer 2.51 as well."""
    return (1, 3, 0) if b'"2.51"' in data else (1, 2, 0) if b'"2.5"' in data else None


def _nothing(data):
    return None


@dataclass(frozen=True, eq=False)
class Mod:
    """files: one of them is there if the mod is. The version is read from the first one that is."""
    id: str
    name: str
    author: str
    page: str
    files: tuple
    version: object            # reads the version from the content of the file
    fits: dict                 # game version -> (lowest, first that is too new or None)
    get: dict                  # game version -> the version to download
    why: tuple                 # what it is for: German, English
    required: bool = True

    def judge(self, version, game):
        if version is None:
            return UNKNOWN
        lowest, too_new = self.fits[rules_for(game)]
        return OK if version >= lowest and (too_new is None or version < too_new) else WRONG


def nexus(number_):
    return f"https://www.nexusmods.com/cyberpunk2077/mods/{number_}?tab=files"


# Checked on the authors' pages on 2026-12-28.
MODS = (
    Mod("red4ext", "RED4ext", "WopsS", nexus(2380), (PurePosixPath("red4ext/RED4ext.dll"),), _resource,
        {"2.5": ((1, 31, 0), (1, 32, 0)), "2.51": ((1, 32, 1), None)}, {"2.5": "1.31.1", "2.51": "1.32.3"},
        ("Grundlage für die anderen Mods", "the base for the other mods")),
    Mod("redscript", "redscript", "jekky", nexus(1511),
        (PurePosixPath("engine/tools/scc_lib.dll"), PurePosixPath("engine/tools/scc.exe")), _nothing,
        {"2.5": ((0, 5, 32), None), "2.51": ((0, 5, 32), None)}, {"2.5": "0.5.32", "2.51": "0.5.32"},
        ("Grundlage für die anderen Mods", "the base for the other mods")),
    Mod("cet", "Cyber Engine Tweaks", "yamashi", nexus(107), (CET.with_suffix(".asi"),), _resource,
        {"2.5": ((1, 38, 0), (1, 39, 0)), "2.51": ((1, 39, 2), None)}, {"2.5": "1.38.1", "2.51": "1.40.0"},
        ("damit A.R.C.H.I.E. das Spiel mitbekommt", "lets A.R.C.H.I.E. follow the game")),
    Mod("redsocket", "DeepBide-RedSocket", "DeepBide", nexus(39980),
        (PLUGINS / "RedSocket/RedSocket.dll", CET / "mods/RedSocket/init.lua"), _redsocket,
        {"2.5": ((0, 5, 2), (0, 5, 3)), "2.51": ((0, 5, 3), None)}, {"2.5": "0.5.2", "2.51": "0.5.3"},
        ("für Gesundheit, Kämpfe und Stadtteile", "for health, fights and districts")),
    Mod("telemetry", "DeepBide-Telemetry", "DeepBide", nexus(39990), (CET / "mods/DeepBideTelemetry/init.lua",),
        _telemetry, {"2.5": ((1, 2, 0), (1, 3, 0)), "2.51": ((1, 3, 0), None)}, {"2.5": "1.2.0", "2.51": "2.0.0"},
        ("für Gesundheit, Kämpfe und Stadtteile", "for health, fights and districts")),
    Mod("archivexl", "ArchiveXL", "psiberx", nexus(4198), (PLUGINS / "ArchiveXL/ArchiveXL.dll",), _resource,
        {"2.5": ((1, 28, 0), (1, 29, 0)), "2.51": ((1, 29, 0), None)}, {"2.5": "1.28.13", "2.51": "1.29.5"},
        ("für A.R.C.H.I.E.s eigene Aufträge", "for A.R.C.H.I.E.'s own quests"), False),
    Mod("modsettings", "Mod Settings", "jackhumbert", nexus(4885), (PLUGINS / "mod_settings/mod_settings.dll",),
        _nothing, {"2.5": ((0, 2, 22), (0, 2, 39)), "2.51": ((0, 2, 39), None)}, {"2.5": "0.2.38", "2.51": "0.2.39"},
        ("Einstellungen im Spiel, braucht ArchiveXL", "settings in the game, needs ArchiveXL"),
        False),
)
BY_ID = {mod.id: mod for mod in MODS}


def wanted(edition):
    """[(mod, required)]. The route for completionists gets by with less: DeepBide only keeps it silent in fights."""
    if edition == "route":
        return [(mod, mod.required and mod.id not in ("redsocket", "telemetry")) for mod in MODS]
    return [(mod, mod.required) for mod in MODS]


# --- what is installed --------------------------------------------------
def recorded(folder, game):
    """{mod: entry} this setup has put into this game folder. folder: where A.R.C.H.I.E. lives."""
    try:
        record = json.loads((Path(folder) / RECORD).read_text(encoding="utf-8"))
        return record["games"].get(os.path.normcase(str(game)), {}) if isinstance(record, dict) else {}
    except (OSError, ValueError, KeyError, AttributeError):
        return {}


def installed(mod, install, record=None):
    """(state, version or None) of the copy the game uses."""
    for file in mod.files:
        path = install.find(file)
        if not path:
            continue
        try:
            stat = path.stat()
            version, checksum = _version_of(mod.id, path, stat.st_size, stat.st_mtime_ns)
        except OSError:
            return UNKNOWN, None
        entry = (record or {}).get(mod.id)
        if version is None and entry and entry["files"].get(str(file)) == checksum:
            version = tuple(entry["version"]) if entry.get("version") else None
        return mod.judge(version, game_version(install.game) if install.game else None), version
    return MISSING, None


@lru_cache(maxsize=256)
def _version_of(name, path, _size, _changed):
    data = path.read_bytes()
    return BY_ID[name].version(data), hashlib.sha256(data).hexdigest()


def archie_mod(install):
    """(version, edition) of A.R.C.H.I.E.'s own mod, or None."""
    path = install.find(ARCHIE_INIT)
    if not path:
        return None
    return archie_version(find_game._read(path))


def archie_version(text):
    match = re.search(r"\[ARCHIE\] (v\d[\w.]*)", text)  # "v54" up to 54, afterwards "v0.54a"
    return versions.number(match[1]) if match else 0, "route" if "ARCHIE edition: route" in text else "full"


def redmod(install):
    """True if CD PROJEKT's optional DLC REDmod is in the game folder, None without a game folder.
    Nothing here needs it. redscript's page says that it gets along with it as soon as RED4ext is installed."""
    if not install.game:
        return None
    return (Path(install.game) / REDMOD).is_file()


def visual_cpp():
    """True if Microsoft's runtime is there that RED4ext needs. None if that cannot be found out."""
    if os.name != "nt":
        return None
    system = Path(os.environ.get("SYSTEMROOT", r"C:\Windows")) / "System32"
    try:
        found = file_versions((system / "msvcp140.dll").read_bytes())
    except FileNotFoundError:
        return False
    except OSError:
        return None
    return bool(found) and found[0][:2] >= (14, 30) and (system / "vcruntime140_1.dll").is_file()


# --- Mod-Downloads ------------------------------------------------------
@dataclass(frozen=True)
class Download:
    path: Path
    mod: Mod
    version: tuple | None
    prefix: str = ""        # a folder around everything in the zip


def _clean(name):
    return name.replace("\\", "/")


def look_into(path):
    """The Download this zip is, or None if it is something else, damaged or not finished yet."""
    try:
        with zipfile.ZipFile(path) as package:
            names = {_clean(info.filename).casefold(): info for info in package.infolist() if not info.is_dir()}
            hits = {}
            for mod in MODS:
                for file in mod.files:
                    wanted_ = str(file).casefold()
                    name = next((n for n in names if n == wanted_ or n.endswith("/" + wanted_)), None)
                    if name:
                        hits[mod] = names[name], _clean(names[name].filename)[:-len(wanted_)]
                        break
            if len(hits) != 1:  # a collection of several mods is not installed
                return None
            (mod, (info, prefix)), = hits.items()
            version = mod.version(package.read(info))
    except (OSError, zipfile.BadZipFile, NotImplementedError, RuntimeError, ValueError):
        return None
    return Download(Path(path), mod, version or _version_in_name(path.name, mod), prefix)


def _version_in_name(name, mod):
    """Nexus writes the version into the file name: "Mod Settings-4885-0-2-39-1797250000.zip"."""
    page = re.search(r"/mods/(\d+)", mod.page).group(1)
    match = (re.search(rf"-{page}-v?(\d+)-(\d+)-(\d+)(?=[-.])", name)
             or re.search(r"(?<![\d.])v?(\d+)\.(\d+)\.(\d+)(?![\d.]*\d)", name))
    return tuple(map(int, match.groups())) if match else None


def look_through(folder, known=None):
    """([Download], [other files]). known: a dictionary to remember what has not changed since the last look."""
    found, others = [], []
    known = {} if known is None else known
    try:
        files = sorted(Path(folder).iterdir())
    except OSError:
        return found, others
    for path in files:
        try:
            if not path.is_file() or path.name.startswith("."):
                continue
            stat = path.stat()
        except OSError:
            continue
        mark = (path, stat.st_size, stat.st_mtime_ns)
        if mark not in known:
            known[mark] = look_into(path) if path.suffix.casefold() == ".zip" else None
        if known[mark]:
            found.append(known[mark])
        elif path.suffix.casefold() in (".zip", ".7z", ".rar"):
            others.append(path)
    return found, others


def best(downloads, mod, game):
    """(state, Download or None): the newest one that fits this game."""
    choices = [(mod.judge(d.version, game), d.version or (), d) for d in downloads if d.mod is mod]
    if not choices:
        return MISSING, None
    state, _, download = max(choices, key=lambda c: c[:2])
    return state, download


def fetch(source, target, wanted_mods, game):
    """Copies the mods that are needed from the user's Downloads folder to Mod-Downloads. Returns their names."""
    downloads, _ = look_through(source)
    copied = []
    for mod in wanted_mods:
        state, download = best(downloads, mod, game)
        if state in (OK, UNKNOWN):
            shutil.copy2(download.path, Path(target) / download.path.name)
            copied.append(mod.name)
    return copied


# --- into the game folder -----------------------------------------------
class UnsafeZip(ValueError):
    """The zip wants to write somewhere it must not."""


def _contents(package, prefix):
    """[(path in the game folder, entry)]. Read-me files beside the mod's folders are left out."""
    for info in package.infolist():
        name = _clean(info.filename)
        if info.is_dir() or not name.startswith(prefix):
            continue
        path = PurePosixPath(name[len(prefix):])
        if path.is_absolute() or ".." in path.parts or any(c in name for c in ':\0'):
            raise UnsafeZip(name)
        if len(path.parts) > 1 and path.parts[0].casefold() in TOP_FOLDERS:
            yield path, info


def put_in(zip_path, prefix, game, backup, put):
    """Unpacks a mod into the game folder. put(content, target) writes one file. Files that differ go to backup first.

    Returns ({file: checksum}, was there something before).
    """
    files, before = {}, False
    with zipfile.ZipFile(zip_path) as package:
        for path, info in list(_contents(package, prefix)):  # all names are checked before anything is written
            content, target = package.read(info), Path(game) / path
            files[str(path)] = hashlib.sha256(content).hexdigest()
            if target.is_file():
                before = True
                old = target.read_bytes()
                if old == content:
                    continue
                keep = backup / path
                keep.parent.mkdir(parents=True, exist_ok=True)
                keep.write_bytes(old)
            target.parent.mkdir(parents=True, exist_ok=True)
            put(content, target)
    return files, before


def remember(folder, game, name, version, files, before):
    """before: the mod was there already, so removing it later is not up to us."""
    path = Path(folder) / RECORD
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
        record["games"].items()
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        record = {"games": {}}
    mods = record["games"].setdefault(os.path.normcase(str(game)), {})
    earlier = mods.get(name)
    mods[name] = {"version": list(version) if version else None, "files": files,
                  "before": earlier["before"] if earlier else before,
                  "date": f"{datetime.now():%Y-%m-%d %H:%M}"}
    part = path.with_suffix(".tmp")
    part.write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
    part.replace(path)


def shown(mod, version):
    """" (1.32.3)", or nothing. Of Telemetry only the generation is known, not the exact version."""
    return f" ({dotted(version)})" if version and mod.id != "telemetry" else ""


def describe(state, mod, version, game):
    """One line for the checklist about an installed mod."""
    need = mod.get[rules_for(game)]
    if state == OK:
        return t("installiert", "installed") + shown(mod, version)
    if state == UNKNOWN:
        return t(f"installiert, Version nicht lesbar (gebraucht: {need})",
                 f"installed, version not readable (needed: {need})")
    if state == WRONG:
        return t(f"installiert, aber die falsche Version{shown(mod, version)}, gebraucht wird {need}",
                 f"installed, but the wrong version{shown(mod, version)}, needed is {need}")
    return t(f"fehlt, bitte Version {need} laden", f"missing, please get version {need}")
