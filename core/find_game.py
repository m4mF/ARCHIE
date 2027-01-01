"""Finds Cyberpunk 2077 and Mod Organizer 2, so that nobody has to type folders."""

from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import string

GAME_EXE = Path("bin/x64/Cyberpunk2077.exe")
CET_MODS = Path("bin/x64/plugins/cyber_engine_tweaks/mods")
ARCHIE_MOD = CET_MODS / "ArchieShardPopup"
EVENTS = "shard-events.jsonl"


@dataclass(frozen=True)
class Install:
    """game: the game folder. mods, overwrite: only with Mod Organizer."""
    game: Path | None
    mods: Path | None = None
    overwrite: Path | None = None
    profile: Path | None = None  # the folder of the chosen Mod Organizer profile

    def __str__(self):
        return f"Mod Organizer: {self.mods.parent}" if self.mods else str(self.game)

    @property
    def roots(self):
        return [folder for folder in (self.mods, self.game) if folder]

    def layers(self):
        """Every folder that is laid over the game folder, and the game folder itself."""
        found = [self.overwrite] if self.overwrite else []
        found += _folders(self.mods) if self.mods else []
        return found + ([self.game] if self.game else [])

    def active(self):
        """Like layers(), but only what the game gets to see: without the mods that are switched off in
        the profile of Mod Organizer. The first one wins."""
        if not self.mods or not self.profile:
            return self.layers()
        lines = _read(self.profile / "modlist.txt").splitlines()
        if not lines:
            return self.layers()
        found = [self.overwrite] if self.overwrite else []
        found += [self.mods / line[1:].strip() for line in lines if line.startswith("+")]
        return found + ([self.game] if self.game else [])

    def find(self, file):
        """The copy of this file the game uses, or None. "Root" is the folder of the Root Builder plugin."""
        for layer in self.active():
            for prefix in ("", "Root"):
                if (layer / prefix / file).is_file():
                    return layer / prefix / file
        return None

    def has(self, *files):
        """True if one of these files is installed."""
        return any(self.find(file) for file in files)

    @property
    def vortex(self):
        """True if Vortex has put mods into this game folder."""
        try:
            return bool(not self.mods and self.game and any(self.game.glob("vortex.deployment*.json")))
        except OSError:
            return False

    def event_files(self):
        """Where the mod writes its events. Mod Organizer sends new files to overwrite."""
        folders = [layer / ARCHIE_MOD for layer in self.layers()]
        fixed = [root / ARCHIE_MOD for root in (self.overwrite, self.game) if root]
        return [str(folder / EVENTS) for folder in dict.fromkeys(
            fixed + [folder for folder in folders if folder.is_dir()])]


def _folders(parent):
    try:
        return sorted(p for p in Path(parent).iterdir() if p.is_dir())
    except OSError:
        return []


def _read(path):
    try:
        return Path(path).read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return ""


def _registry(root, key, value=None):
    try:
        import winreg
        with winreg.OpenKey(getattr(winreg, root), key) as handle:
            return winreg.QueryValueEx(handle, value)[0]
    except (ImportError, OSError):
        return None


# --- the game itself ----------------------------------------------------
def steam_games(steam):
    libraries = [Path(steam)]
    text = _read(Path(steam) / "steamapps" / "libraryfolders.vdf")
    libraries += [Path(p.replace("\\\\", "\\")) for p in re.findall(r'"path"\s+"([^"]+)"', text)]
    return [library / "steamapps" / "common" / "Cyberpunk 2077" for library in libraries]


def epic_games(manifests):
    found = []
    try:
        files = list(Path(manifests).glob("*.item"))
    except OSError:
        return found
    for file in files:
        try:
            item = json.loads(_read(file))
            if "cyberpunk 2077" in str(item.get("DisplayName", "")).casefold():
                found.append(Path(item["InstallLocation"]))
        except (ValueError, KeyError, TypeError, AttributeError):
            continue
    return found


def installed_games():
    found = []
    steam = _registry("HKEY_CURRENT_USER", r"Software\Valve\Steam", "SteamPath")
    if steam:
        found += steam_games(steam)
    gog = _registry("HKEY_LOCAL_MACHINE", r"SOFTWARE\WOW6432Node\GOG.com\Games\1423049311", "path")
    if gog:
        found.append(Path(gog))
    if os.environ.get("PROGRAMDATA"):
        found += epic_games(Path(os.environ["PROGRAMDATA"]) / "Epic/EpicGamesLauncher/Data/Manifests")
    return [game for game in found if (game / GAME_EXE).is_file()]


# --- Mod Organizer 2 ----------------------------------------------------
def _ini_value(text, name):
    match = re.search(rf"^{name}=(.*)$", text, re.M | re.I)
    if not match:
        return ""
    value = match.group(1).strip().strip('"')
    wrapped = re.fullmatch(r"@ByteArray\((.*)\)", value)
    value = wrapped.group(1) if wrapped else value
    # Qt writes a backslash twice, and bytes that are not ASCII as \xNN
    plain = re.sub(rb"\\(\\|x[0-9a-fA-F]{2})",
                   lambda m: b"\\" if m.group(1) == b"\\" else bytes([int(m.group(1)[1:], 16)]),
                   value.encode("utf-8"))
    return plain.decode("utf-8", "replace")


def organizer_instance(folder):
    """The Install that belongs to a folder with a ModOrganizer.ini, or None."""
    text = _read(Path(folder) / "ModOrganizer.ini")
    game = _ini_value(text, "gamePath")
    if "cyberpunk" not in (_ini_value(text, "gameName") + game).casefold():
        return None
    base = _ini_value(text, "base_directory") or str(folder)

    def place(name, default):
        return Path((_ini_value(text, name) or f"%BASE_DIR%/{default}").replace("%BASE_DIR%", base))

    mods = place("mod_directory", "mods")
    if not mods.is_dir():
        return None
    game = Path(game) if game and (Path(game) / GAME_EXE).is_file() else None
    profile = _ini_value(text, "selected_profile")
    return Install(game, mods, place("overwrite_directory", "overwrite"),
                   place("profiles_directory", "profiles") / profile if profile else None)


def _drives():
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
    except AttributeError:
        return []
    bits, fixed = kernel32.GetLogicalDrives(), 3
    return [Path(f"{letter}:\\") for number, letter in enumerate(string.ascii_uppercase)
            if bits >> number & 1 and kernel32.GetDriveTypeW(f"{letter}:\\") == fixed]


def organizer_folders():
    """Global instances, the instance that opens Nexus links, and portable ones (Wabbajack)
    up to two folders deep on each hard drive."""
    folders = []
    if os.environ.get("LOCALAPPDATA"):
        folders += _folders(Path(os.environ["LOCALAPPDATA"]) / "ModOrganizer")
    handler = _registry("HKEY_CURRENT_USER", r"Software\Classes\nxm\shell\open\command")
    match = re.match(r'\s*"([^"]+)"', handler or "")
    if match:
        folders.append(Path(match.group(1)).parent)
    for drive in _drives():
        for first in _folders(drive):
            if first.name.casefold() in ("windows", "$recycle.bin", "system volume information", "programdata"):
                continue
            folders += [first, *_folders(first)]
    return folders


def _same(path):
    return os.path.normcase(os.path.normpath(path))


def find_installs():
    """Mod Organizer instances first, then the plain game folders. Nothing twice."""
    found = {}
    for folder in organizer_folders():
        try:
            install = organizer_instance(folder) if (folder / "ModOrganizer.ini").is_file() else None
        except OSError:
            continue
        if install:
            found.setdefault(_same(install.mods), install)
    for game in installed_games():
        found.setdefault(_same(game), Install(game))
    return list(found.values())


def from_folder(text):
    """What the user typed or dragged into the window: a game or Mod Organizer folder, or None."""
    folder = Path(text.strip().strip('"'))
    if folder.is_file():
        folder = folder.parent
    for candidate in (folder, *folder.parents):
        if (candidate / GAME_EXE).is_file():
            return Install(candidate)
        if (candidate / "ModOrganizer.ini").is_file():
            return organizer_instance(candidate)
    return None
