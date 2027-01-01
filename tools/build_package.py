"""Builds ARCHIE-Setup.zip from the master in ../archie-core-cpu. Run: python3 -B build_package.py

The user sees only SETUP.bat after extracting, everything else is in the subfolder "files".
"""

import io
from pathlib import Path
import re
import sys
import time
import zipfile

HERE = Path(__file__).resolve().parent
MASTER = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "archie-core-cpu"
SKIP_FOLDERS = {"__pycache__", ".venv", "backup", "logs", "save-copies", "voices-test", "effects-test", "Mod-Downloads"}
VOICE = "archie-release2"  # archie-ref.* must never be published


sys.path.insert(0, str(MASTER))
import archie_version  # noqa: E402 - the version is raised there

version = archie_version.of_file


# --- the edition for completionists -------------------------------------
# What the route does not need: his quests, the servers, the DataTerms and their texts.
ONLY_FULL = {"archive/pc/mod/ARCHIE.archive", "archive/pc/mod/ARCHIE.archive.xl", "r6/scripts/ArchieServer.reds",
             "r6/scripts/ArchieDataTerm.reds", "r6/scripts/ArchieTexts.reds", "r6/scripts/ArchieWindow.reds"}
MENU = {"archie_volume", "archieNext", "archieTalk", "archieChecklist", "archie_checklist"}  # what is left in Mod Settings


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise SystemExit(f"route edition: {old!r} is there {text.count(old)} times, please check the mod")
    return text.replace(old, new)


def shorten_menu(text):
    """Without @runtimeProperty a value is no longer in the menu and keeps its default."""
    out, block = [], []
    for line in text.splitlines(keepends=True):
        if line.lstrip().startswith("@runtimeProperty("):
            block.append(line)
            continue
        field = re.match(r"\s*public let (\w+):", line)
        if not field or field.group(1) in MENU:
            out += block
        block = []
        out.append(line)
    return "// ARCHIE edition: route\n" + "".join(out)


def route_edition(full):
    """The same mod with nothing but the route for completionists, made from the full one."""
    result = io.BytesIO()
    with zipfile.ZipFile(full) as source, zipfile.ZipFile(result, "w", zipfile.ZIP_DEFLATED) as target:
        if missing := ONLY_FULL - set(source.namelist()):
            raise SystemExit(f"route edition: not in the mod any more: {missing}")
        for info in source.infolist():
            if info.filename in ONLY_FULL or info.is_dir():
                continue
            data = source.read(info)
            if info.filename.endswith(("ArchieSettings.reds", "ArchieKeys.reds")):
                text = shorten_menu(data.decode("utf-8"))
                if info.filename.endswith("ArchieKeys.reds"):  # the text without "only if the route is on"
                    text = replace_once(text, '"Archie-Menu-Next-Info"', '"Archie-Menu-Next-Info-Route"')
                data = text.encode("utf-8")
            elif info.filename.endswith("ArchieShardPopup/init.lua"):
                text = data.decode("utf-8")
                text = replace_once(text, "local completionist = 0\n", "local completionist = ONLY\n")
                text = replace_once(text, "completionist = tonumber(event.completionist) or 0", "completionist = ONLY")
                data = ("-- ARCHIE edition: route\n" + text).encode("utf-8")
            target.writestr(info, data, zipfile.ZIP_DEFLATED)
    return result.getvalue()


def main():
    files = [f for f in sorted(MASTER.rglob("*")) if f.is_file()]
    own = archie_version.file_name()
    newest = max(version(f.name) or 0 for f in files)
    with zipfile.ZipFile(MASTER / own) as mod:
        init = next(mod.read(name).decode("utf-8") for name in mod.namelist() if name.endswith("ArchieShardPopup/init.lua"))
    if version(own) != newest or f"[ARCHIE] v{archie_version.VERSION}: " not in init:
        raise SystemExit(f"{own} is not the newest mod, or its init.lua names another version")
    target = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "ARCHIE-Setup.zip"
    part = Path("/tmp/ARCHIE-Setup.zip")
    names = []
    with zipfile.ZipFile(part, "w", zipfile.ZIP_DEFLATED) as package:
        package.write(MASTER / "SETUP.bat", "SETUP.bat")
        for file in files:
            name = file.relative_to(MASTER)
            if (SKIP_FOLDERS & set(name.parts) or name.name in ("config.json", "config.json.bak", "installed-files.json", "installed-mods.json")
                    or version(name.name) is not None and name.name != own
                    or (name.parts[0] == "voices" and file.stem != VOICE)):
                continue
            entry = zipfile.ZipInfo.from_file(file, f"files/{name.as_posix()}")
            entry.compress_type = zipfile.ZIP_DEFLATED
            if file.suffix == ".safetensors":  # must not look older than the .wav it was made from
                entry.date_time = time.localtime()[:6]
            package.writestr(entry, file.read_bytes())
            names.append(name.as_posix())
            if name.name == own:
                package.writestr(f"files/{archie_version.file_name('route')}", route_edition(file))
                names.append("route")
    target.write_bytes(part.read_bytes())
    print(f"{target}: {len(names)} files, version {archie_version.VERSION}")


if __name__ == "__main__":
    main()
