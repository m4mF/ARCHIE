"""What the setup window does behind the scenes. Standard library only: it runs before anything is installed.

setup.ps1 does the same for the console version of the setup.
"""

import contextlib
import ctypes
from datetime import datetime
import filecmp
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import zipfile

import archie_version
import find_game
from lang import t
import mods

HERE = Path(__file__).resolve().parent
MARKER = "START_ARCHIE_CORE.bat"
# In the download only SETUP.bat is visible, all other files are in its subfolder "files".
DOWNLOAD = HERE
if HERE.name == "files" and (HERE.parent / "SETUP.bat").is_file() and not (HERE.parent / MARKER).is_file():
    DOWNLOAD = HERE.parent  # with the marker it was extracted into an installed A.R.C.H.I.E.
TIDIED_UP = ("downloads", "temp")  # folders whose contents get deleted sooner or later
OWN = ("config.json", "reactions.json", "progression.json")  # settings of the user, never replaced
TORCH = ["torch==2.16.0", "--index-url", "https://download.pytorch.org/whl/cpu"]  # CPU only
DROP = "Mod-Downloads"             # here the user puts the mods from their authors' pages
FILES = "installed-files.json"     # which files in his folder belong to the program, for removing him
NOT_OURS = (".venv", "backup", "save-copies", DROP, FILES, mods.RECORD)
EDITIONS = ("full", "route")
# Rough download sizes in bytes, only for the progress bar
TORCH_SIZE, OTHERS_SIZE = 130e6, 170e6


class SetupError(Exception):
    """Something the user can read and act on."""


def data_folder():
    return Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "ARCHIE"


# --- where he lives -----------------------------------------------------
def tidied_up(folder):
    return any(part.casefold() in TIDIED_UP for part in Path(folder).parts)


def known_folder():
    """Where A.R.C.H.I.E. is installed already, or None."""
    try:
        folder = Path((data_folder() / "core-path.txt").read_text(encoding="utf-8-sig").strip())
    except (OSError, ValueError):
        return None
    return folder if folder.is_absolute() and (folder / MARKER).is_file() and not tidied_up(folder) else None


def suggested_folder():
    if (HERE / ".venv").is_dir() and not tidied_up(HERE):
        return HERE  # set up here before, perhaps moved since
    return known_folder() or Path(os.environ.get("SYSTEMDRIVE", "C:") + os.sep) / "Games" / "ARCHIE"


def resolve_target(text):
    """The folder to install to. "D:\\Games" means a folder inside it, unless it is empty or new."""
    folder = Path(str(text).strip().strip('"'))
    if not folder.is_absolute():
        raise SetupError(t("Bitte einen vollständigen Ordner angeben, zum Beispiel C:\\Games\\ARCHIE.",
                           "Please choose a full folder, for example C:\\Games\\ARCHIE."))
    folder = Path(os.path.normpath(folder))
    if folder.name.casefold() != "archie" and not (folder / MARKER).is_file():
        try:
            filled = folder == folder.parent or any(f.name != DROP for f in folder.iterdir())
        except OSError:
            filled = False
        if filled:
            folder /= "ARCHIE"
    if tidied_up(folder):
        raise SetupError(t("Bitte nicht in Downloads oder einen temporären Ordner, dort wird er leicht gelöscht.",
                           "Please not in Downloads or a temporary folder, he could easily be deleted there."))
    if DOWNLOAD in folder.parents or (folder == DOWNLOAD and DOWNLOAD != HERE):
        raise SetupError(t("Bitte einen Ordner außerhalb des Downloads wählen.",
                           "Please choose a folder outside of the download."))
    return folder


def make_folder(folder):
    try:
        folder.mkdir(parents=True, exist_ok=True)
        probe = folder / "archie-test.tmp"
        probe.write_text("")
        probe.unlink()
    except OSError as error:
        raise SetupError(t(f"In diesen Ordner darf ich nicht schreiben: {folder}\nBitte einen anderen wählen.",
                           f"I am not allowed to write to this folder: {folder}\nPlease choose another one.")) from error


def make_writable(file):
    """Clears "read-only" and "hidden": Windows refuses to overwrite files marked as either."""
    try:
        ctypes.windll.kernel32.SetFileAttributesW(ctypes.c_wchar_p(str(file)), 0x80)  # FILE_ATTRIBUTE_NORMAL
    except AttributeError:  # not Windows
        os.chmod(file, 0o644)


def replace_file(file, to):
    """Puts a copy of file in the place of to."""
    _replace(to, lambda part: shutil.copy2(file, part))


def put_bytes(content, to):
    _replace(to, lambda part: part.write_bytes(content))


def _replace(to, write):
    """The new file is written beside the old one and then takes its place, so that the right to change
    the old file is not needed, only the right to change the folder."""
    part = to.with_name(to.name + ".new")
    try:
        if part.exists():
            make_writable(part)
        write(part)
        make_writable(part)
        if to.exists():
            make_writable(to)
        os.replace(part, to)
    except OSError:
        with contextlib.suppress(OSError):
            part.unlink()
        raise


def copy_problem(error, file):
    """What the user can do about it. No answer is "run it as administrator"."""
    if getattr(error, "winerror", None) in (32, 33):  # in use
        return t(f"Diese Datei wird gerade von einem anderen Programm benutzt:\n{file}\n"
                 "Bitte das Programm schließen und nochmal versuchen.",
                 f"Another program is using this file:\n{file}\nPlease close that program and try again.")
    if isinstance(error, PermissionError):
        return t(f"Windows lässt diese Datei nicht ersetzen:\n{file}\n"
                 "Bitte lösche nur diese eine Datei im Explorer und klicke auf „Nochmal versuchen“.",
                 f"Windows does not allow this file to be replaced:\n{file}\n"
                 "Please delete only this one file in the Explorer, then click \"Try again\".")
    return t(f"Kopieren fehlgeschlagen: {error}", f"Copying failed: {error}")


def copy_program(target):
    """Settings, logs and the diary in the target stay. Other files that differ are kept in backup."""
    if target == HERE:
        return
    backup = target / "backup" / f"setup-{datetime.now():%Y%m%d-%H%M%S}"
    to, ours = target, []
    try:
        for file in sorted(HERE.rglob("*")):
            name = file.relative_to(HERE)
            if not file.is_file() or name.parts[0] in NOT_OURS or "__pycache__" in name.parts:
                continue
            to = target / name
            if name.parts[0] != "logs":
                ours.append(name.as_posix())
            if to.is_file():
                if str(name) in OWN or name.parts[0] == "logs" or filecmp.cmp(file, to, shallow=False):
                    continue
                (backup / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(to, backup / name)
            to.parent.mkdir(parents=True, exist_ok=True)
            replace_file(file, to)
        to = target / FILES
        put_bytes(json.dumps({"files": ours}, indent=1).encode("utf-8"), to)
    except OSError as error:
        raise SetupError(copy_problem(error, to)) from error


# --- mods in the game folder ----------------------------------------------
def archie_zip(edition, folder=HERE):
    """A.R.C.H.I.E.'s own mod for this edition, the newest one, or None."""
    found = [p for p in Path(folder).iterdir() if archie_version.of_file(p.name, edition) is not None]
    return max(found, key=lambda p: (archie_version.of_file(p.name, edition), p.name == archie_version.file_name(edition)), default=None)


def install_mods(target, game, downloads, edition, log):
    """Unpacks these downloads and A.R.C.H.I.E.'s own mod into the game folder. Only without a mod manager."""
    backup = target / "backup" / f"game-{datetime.now():%Y%m%d-%H%M%S}"
    current = Path(game)

    def put(content, to):
        nonlocal current
        current = to
        put_bytes(content, to)

    own = archie_zip(edition)
    if not own:
        raise SetupError(t("Im Download fehlt die Mod von A.R.C.H.I.E. Bitte nochmal vollständig entpacken.",
                           "A.R.C.H.I.E.'s own mod is missing in the download. Please extract all of it again."))
    jobs = [(d.mod.id, d.mod.name, d.version, d.path, d.prefix) for d in downloads]
    jobs.append(("archie", "A.R.C.H.I.E.", (archie_version.of_file(own.name, edition),), own, ""))
    for name, label, version, path, prefix in jobs:
        try:
            files, before = mods.put_in(path, prefix, game, backup, put)
            if name == "archie":
                for file in archie_mod_files() - set(files):  # from the other edition or an older version
                    current = Path(game) / file
                    if current.is_file():
                        make_writable(current)
                        current.unlink()
                before = False
            mods.remember(target, game, name, version, files, before)
        except mods.UnsafeZip as error:
            raise SetupError(t(f"{path.name} enthält ungültige Pfade und wurde nicht installiert.",
                               f"{path.name} contains invalid paths and was not installed.")) from error
        except (zipfile.BadZipFile, NotImplementedError, RuntimeError, ValueError) as error:
            raise SetupError(t(f"{path.name} ist beschädigt. Bitte nochmal herunterladen.",
                               f"{path.name} is damaged. Please download it again.")) from error
        except OSError as error:
            raise SetupError(copy_problem(error, current)) from error
        number = archie_version.shown(*version) if name == "archie" else mods.dotted(version or ()) or "?"
        log(f"{label} {number} -> {game} ({len(files)} files)")


def keep_checklist_choice(game):
    """Up to 0.68a "Checklist" in Mod Settings could be "also when the game starts". That choice is gone, "with the key" takes its place."""
    file = Path(game) / "red4ext" / "plugins" / "mod_settings" / "user.ini"
    with contextlib.suppress(OSError):  # no such mod, or it is not readable: the core takes care of it, see menu_settings.py
        old = file.read_bytes()
        new = re.sub(rb"(?im)^(\s*archie_checklist\s*=\s*)(?:Start|2)(?=\s*$)", rb"\g<1>Key", old)
        if new != old:
            put_bytes(new, file)


def archie_mod_files():
    """Every file that belongs to A.R.C.H.I.E.'s own mod, whatever the edition."""
    found = set()
    for edition in EDITIONS:
        path = archie_zip(edition)
        if path:
            with zipfile.ZipFile(path) as package:
                found |= {name for name in package.namelist() if not name.endswith("/")}
    return found


def shared_with_organizer(install, installs):
    """The Mod Organizer that uses the same game folder, or None: mods put there would turn up in it as well."""
    if install.mods or not install.game:
        return None
    return next((i for i in installs if i.mods and i.game and find_game._same(i.game) == find_game._same(install.game)), None)


def remember(target):
    """Lets the mod find him, so that he starts together with the game."""
    data_folder().mkdir(parents=True, exist_ok=True)
    (data_folder() / "core-path.txt").write_text(f"{target}\n", encoding="utf-8")


def archie_is_running():
    """True while he runs: then Windows does not let anybody replace his files."""
    try:
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    except AttributeError:
        return False
    kernel32.OpenMutexW.restype = ctypes.c_void_p
    handle = kernel32.OpenMutexW(0x00100000, 0, "Local\\ARCHIE_CORE")  # the name in autostart.py
    if handle:
        kernel32.CloseHandle(ctypes.c_void_p(handle))
    return bool(handle)


# --- settings -----------------------------------------------------------
def read_config(folder):
    try:
        config = json.loads((Path(folder) / "config.json").read_text(encoding="utf-8-sig"))
        return config if isinstance(config, dict) else {}
    except (OSError, ValueError):
        return {}


def save_config(folder, changes):
    path = Path(folder) / "config.json"
    if path.is_file() and not read_config(folder):
        shutil.copy2(path, path.with_name("config.json.bak"))  # not readable: do not lose it
    config = read_config(folder) or json.loads((Path(folder) / "config.example.json").read_text(encoding="utf-8-sig"))
    config.update(changes)
    part = path.with_suffix(".tmp")
    part.write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    part.replace(path)


def microphones():
    """Names as the core sees them (Windows' classic sound system cuts them after 31 characters)."""
    class Caps(ctypes.Structure):
        _fields_ = [("mid", ctypes.c_ushort), ("pid", ctypes.c_ushort), ("version", ctypes.c_uint),
                    ("name", ctypes.c_wchar * 32), ("formats", ctypes.c_uint), ("channels", ctypes.c_ushort),
                    ("reserved", ctypes.c_ushort)]
    try:
        winmm = ctypes.WinDLL("winmm")
    except AttributeError:
        return []
    names, caps = [], Caps()
    for number in range(winmm.waveInGetNumDevs()):
        if winmm.waveInGetDevCapsW(ctypes.c_size_t(number), ctypes.byref(caps), ctypes.sizeof(caps)) == 0:
            names.append(caps.name)
    return list(dict.fromkeys(names))


# --- programs -----------------------------------------------------------
class Runner:
    """Runs programs without a window. Everything they print goes to the log and to on_line."""

    def __init__(self, log):
        self.log, self.process, self.stopped = log, None, False

    def run(self, command, cwd, on_line=lambda line: None):
        self.log(f"> {' '.join(map(str, command))}")
        if self.stopped:
            raise SetupError(t("Abgebrochen.", "Cancelled."))
        env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1", HF_HUB_DISABLE_SYMLINKS_WARNING="1",
                   HF_HUB_DISABLE_PROGRESS_BARS="1")
        self.process = subprocess.Popen(
            list(map(str, command)), cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, encoding="utf-8", errors="replace",
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        for line in self.process.stdout:
            line = line.rstrip()
            if line and not line.startswith("Progress "):
                self.log(line)
            on_line(line)
        code = self.process.wait()
        if self.stopped:
            raise SetupError(t("Abgebrochen.", "Cancelled."))
        return code

    def stop(self):
        self.stopped = True
        if self.process and self.process.poll() is None:
            self.process.kill()


def venv_python(target):
    return Path(target) / ".venv" / "Scripts" / "python.exe"


def make_environment(target, run):
    python = venv_python(target)
    check = "import sys; sys.exit(not ((3, 12) <= sys.version_info[:2] <= (3, 14)))"
    try:
        if python.is_file() and run([python, "-I", "-c", check], target) == 0:
            return
    except OSError:
        pass  # the Python it was made with is gone
    base = Path(sys.executable).with_name(Path(sys.executable).name.replace("pythonw", "python"))
    if run([base, "-m", "venv", "--clear", Path(target) / ".venv"], target) or not python.is_file():
        raise SetupError(t("Die Python-Umgebung ließ sich nicht anlegen.", "The Python environment could not be created."))


def install_packages(target, what, size, run, progress):
    """progress(0..1) while pip downloads."""
    done, current = 0, 0

    def on_line(line):
        nonlocal done, current
        match = re.fullmatch(r"Progress (\d+) of (\d+)", line)
        if match:
            now = int(match.group(1))
            if now < current:  # the next file has begun
                done += current
            current = now
            progress(min(0.9, 0.9 * (done + current) / size))
        elif line.startswith("Installing collected packages"):
            progress(0.93)

    pip = [venv_python(target), "-m", "pip"]
    version = []
    run([*pip, "--version"], target, version.append)
    found = re.match(r"pip (\d+)\.(\d+)", version[0] if version else "")
    raw = found and tuple(map(int, found.groups())) >= (24, 1)  # older ones cannot report their progress
    command = [*pip, "install", "--disable-pip-version-check", "--no-cache-dir",
               "--progress-bar", "raw" if raw else "off", *what]
    if run(command, target, on_line):
        raise SetupError(t("Ein Programmteil ließ sich nicht herunterladen oder installieren.\n"
                           "Bitte Internet und freien Speicherplatz prüfen und nochmal versuchen.",
                           "A component could not be downloaded or installed.\n"
                           "Please check your connection and free disk space, then try again."))
    progress(1)
