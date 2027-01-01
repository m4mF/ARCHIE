"""Removes A.R.C.H.I.E. again: only files that belong to him, never a whole folder somebody else may use."""

import contextlib
import hashlib
import json
import os
from pathlib import Path
import shutil

import find_game
import install_steps as steps
from lang import t
import mods

# Settings of the user, and what he remembers of the playthrough (logs with the diary, copies of saves)
PERSONAL = (*steps.OWN, "config.json.bak", "logs", "save-copies")
OURS_ALWAYS = (".venv", "__pycache__", steps.FILES)
# In the shared cache of Hugging Face: his voice and the speech recognition, nothing of other programs
MODELS = ("models--kyutai--pocket-tts*", "models--istupakov--parakeet-tdt-0.6b-v3-onnx")
EVENTS = find_game.ARCHIE_MOD


def model_cache():
    home = os.environ.get("HF_HOME")
    return Path(os.environ.get("HF_HUB_CACHE") or (Path(home) if home else Path.home() / ".cache" / "huggingface") / "hub")


def models():
    return [folder for pattern in MODELS for folder in model_cache().glob(pattern) if folder.is_dir()]


def program_files(folder):
    """What the setup copied. Without its list (installed before there was one): what is in this package."""
    try:
        names = json.loads((folder / steps.FILES).read_text(encoding="utf-8"))["files"]
        return [n for n in names if isinstance(n, str) and not Path(n).is_absolute() and ".." not in Path(n).parts]
    except (OSError, ValueError, KeyError, TypeError):
        return [f.relative_to(steps.HERE).as_posix() for f in steps.HERE.rglob("*") if f.is_file()
                and f.relative_to(steps.HERE).parts[0] not in (*steps.NOT_OURS, "logs", "__pycache__")]


def games_with_mods(folder):
    """[(game folder, {mod: entry})] from the setup's own list."""
    try:
        games = json.loads((folder / mods.RECORD).read_text(encoding="utf-8"))["games"]
        return [(Path(game), entries) for game, entries in games.items() if isinstance(entries, dict)]
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return []


def others(folder):
    """Names of the other mods this setup brought into the game, not those that were there before."""
    return sorted({mods.BY_ID[name].name for _, entries in games_with_mods(folder)
                   for name, entry in entries.items() if name in mods.BY_ID and not entry.get("before")})


class Removal:
    """Deletes and remembers what could not be deleted."""

    def __init__(self, log):
        self.log, self.left = log, []

    def file(self, path):
        if not path.is_file() and not path.is_symlink():
            return
        try:
            steps.make_writable(path)
            path.unlink()
            self.log(f"removed {path}")
        except OSError as error:
            self.log(f"not removed {path}: {error}")
            self.left.append(path)

    def tree(self, folder):
        """Only for folders that are ours from top to bottom."""
        def once_more(function, path, _):
            steps.make_writable(Path(path))
            function(path)
        if not folder.is_dir():
            return
        try:
            shutil.rmtree(folder, onerror=once_more)
            self.log(f"removed {folder}")
        except OSError as error:
            self.log(f"not removed {folder}: {error}")
            self.left.append(folder)

    def empty_folders(self, files, top):
        """Takes away the folders these files were in, as long as nothing else is in them."""
        for folder in sorted({p for f in files for p in f.parents if top in p.parents}, key=lambda p: -len(p.parts)):
            with contextlib.suppress(OSError):
                folder.rmdir()


def remove_mods(folder, with_others, removal):
    """From the game folder: A.R.C.H.I.E.'s own mod, and on request the others this setup installed."""
    for game, entries in games_with_mods(folder):
        gone = []
        for name, entry in entries.items():
            if name != "archie" and (not with_others or entry.get("before")):
                continue
            for file, checksum in entry.get("files", {}).items():
                path = game / file
                if ".." in Path(file).parts or Path(file).is_absolute() or not path.is_file():
                    continue
                if name != "archie" and hashlib.sha256(path.read_bytes()).hexdigest() != checksum:
                    removal.log(f"kept, changed since: {path}")  # a newer version, or edited
                    continue
                removal.file(path)
                gone.append(path)
            if name == "archie" and (game / EVENTS).is_dir():  # what the mod wrote while playing
                removal.tree(game / EVENTS)
                gone.append(game / EVENTS / "init.lua")
        removal.empty_folders(gone, game)


def remove(folder, keep_personal, with_others, with_models, log):
    """Returns (paths that are still there because they could not be deleted, other files in his folder)."""
    folder, removal = Path(folder), Removal(log)
    if not (folder / steps.MARKER).is_file():
        raise steps.SetupError(t("In diesem Ordner ist kein A.R.C.H.I.E.", "There is no A.R.C.H.I.E. in this folder."))
    os.chdir(folder.anchor or "/")  # Windows does not delete the folder a program is working in
    remove_mods(folder, with_others, removal)
    names = [n for n in program_files(folder) if n.split("/")[0] not in PERSONAL]
    # The mark goes last: if something fails, he can still be found and removed later.
    for name in sorted(names, key=lambda n: n == steps.MARKER):
        if name != steps.MARKER or not removal.left:
            removal.file(folder / name)
    for name in OURS_ALWAYS:
        path = folder / name
        removal.tree(path) if path.is_dir() else removal.file(path)
    removal.tree(folder / "backup")
    if not removal.left:
        removal.file(folder / mods.RECORD)
    if not keep_personal:
        for name in PERSONAL:
            path = folder / name
            removal.tree(path) if path.is_dir() else removal.file(path)
    removal.empty_folders([folder / name for name in names], folder)
    data = steps.data_folder()
    try:
        here = Path((data / "core-path.txt").read_text(encoding="utf-8-sig").strip()) == folder
    except OSError:
        here = False
    if here:
        for name in ("core-path.txt", "launcher.log"):
            removal.file(data / name)
    if with_models:
        for model in models():
            removal.tree(model)
    with contextlib.suppress(OSError):
        folder.rmdir()  # only if it is empty
    kept = sorted(p.name for p in folder.iterdir()) if folder.is_dir() else []
    return removal.left, kept
