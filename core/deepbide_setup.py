"""--setup-deepbide: checks the two DeepBide mods and switches Telemetry on.

Telemetry ships disabled and without a config.json. This writes one next to the
template. An existing config.json is backed up and only switched on.
"""

import json
from pathlib import Path
import shutil
import uuid

from lang import t
import mods

CET_MODS = Path("bin/x64/plugins/cyber_engine_tweaks/mods")
BASE = {
    "schema_version": "0.03", "host": "127.0.0.1", "port": 20770,
    "game_id": "cyberpunk-2077", "game_version": "2.5",
    "native_candidate_profile": "baseline", "poll_interval_seconds": 0.5,
}
# Which versions belong together, by the version of the game
PAIRS = {"2.5": ("0.5.2", "1.2.0"), "2.51": ("0.5.3", "2.0.0")}
# Optional extras A.R.C.H.I.E. does not need. Off keeps the load on the game low.
EXTRAS = ("context_renewal_0_1", "native_budget_fence_0_1", "world_time_0_1",
          "source_utc_fractional_0_1", "journal_verification_0_1", "target_live_contract_0_1")


def find_mod(roots, folder):
    """All installed copies. A root is a game folder, or a Mod Organizer mods folder."""
    found = []
    for root in map(Path, roots):
        candidates = [root]
        try:
            candidates += [p for p in root.iterdir() if p.is_dir()]
        except OSError:
            continue
        found += [c / CET_MODS / folder for c in candidates if (c / CET_MODS / folder / "init.lua").is_file()]
    return found


def version_of_game(roots):
    """'2.5' or '2.51'. If the game cannot be read, the one the installed Telemetry is made for."""
    for root in map(Path, roots):
        version = mods.game_version(root)
        if version:
            return mods.rules_for(version)
    telemetry = find_mod(roots, "DeepBideTelemetry")
    return "2.51" if telemetry and state_of("telemetry", telemetry[0], "2.51") == mods.OK else "2.5"


def state_of(name, folder, game):
    """Whether this copy is the right one for this version of the game, see mods.py."""
    mod = mods.BY_ID[name]
    root = folder.parents[len(CET_MODS.parts)]
    for file in mod.files:
        try:
            return mod.judge(mod.version((root / file).read_bytes()), game)
        except OSError:
            continue
    return mods.UNKNOWN


def is_uuid(value):
    try:
        return isinstance(value, str) and str(uuid.UUID(value)) == value
    except ValueError:
        return False


def write_config(folder, port, game):
    target, template = folder / "config.json", folder / "config.example.json"
    source = target if target.is_file() else template
    config, loaded = dict(BASE), None
    if source.is_file():
        loaded = json.loads(source.read_text(encoding="utf-8-sig"))
        if isinstance(loaded, dict):
            config.update(loaded)
    for key in ("user_id", "run_id"):
        if not is_uuid(config.get(key)):
            config[key] = str(uuid.uuid4())
    config.update(native_candidate_25=True, native_candidate_profile="baseline", game_version=game,
                  host="127.0.0.1", port=int(port))
    for key in EXTRAS:
        if key in config:
            config[key] = False
    if target.is_file() and config == loaded:
        return target, False
    if target.is_file():
        shutil.copy2(target, folder / "config.json.bak")
    target.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    return target, True


def setup(roots, port):
    ok = True
    game = version_of_game(roots)
    socket_version, telemetry_version = PAIRS[game]
    sockets, telemetry = find_mod(roots, "RedSocket"), find_mod(roots, "DeepBideTelemetry")
    for name, copies, version in (("DeepBide-RedSocket", sockets, socket_version),
                                  ("DeepBide-Telemetry", telemetry, telemetry_version)):
        if not copies:
            print(t(f"  [FEHLT] {name} {version} ist nicht installiert.", f"  [MISSING] {name} {version} is not installed."))
            ok = False
        elif len(copies) > 1:
            print(t(f"  [ACHTUNG] {name} ist mehrfach installiert, bitte nur eine Kopie behalten:",
                    f"  [WARNING] {name} is installed more than once, please keep only one copy:"))
            for copy in copies:
                print(f"          {copy}")
            ok = False
    # Both mods name the exact transport version, so they must agree.
    for name, label, copies, version in (("redsocket", "RedSocket", sockets, socket_version),
                                         ("telemetry", "Telemetry", telemetry, telemetry_version)):
        if len(copies) == 1 and state_of(name, copies[0], game) == mods.WRONG:
            print(t(f"  [ACHTUNG] {label} passt nicht. Fuer Spielversion {game} bitte {version} installieren.",
                    f"  [WARNING] {label} does not match. For game version {game} please install {version}."))
            ok = False
    if not ok:
        return 1
    target, changed = write_config(telemetry[0], port, game)
    print(f"  [OK] RedSocket: {sockets[0]}")
    print(t("  [OK] Telemetry eingeschaltet: ", "  [OK] Telemetry switched on: ") if changed
          else t("  [OK] Telemetry war schon eingeschaltet: ", "  [OK] Telemetry was already on: "), target, sep="")
    return 0
