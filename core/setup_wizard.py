"""The questions of SETUP_CONSOLE.bat: game folder, DeepBide, Gemini key, microphone, keys, first words.

Can be run again at any time. What is set and works is kept without asking.
"""

import http.client
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import webbrowser

from lang import t

HERE = Path(__file__).resolve().parent
KEY_PAGE = "https://aistudio.google.com/apikey"
HELLO = "Good evening, Sir. All systems are in place. Do try to keep yours intact."
HELLO_ROUTE = "Good evening. The route through Night City is ready."


def title(text):
    print(f"\n--- {text}")


def ask(question):
    try:
        return input(f"{question} ").strip()
    except EOFError:
        return ""


def choose(options, question):
    """Number of the chosen option, from 0. Enter takes the first."""
    for number, option in enumerate(options, start=1):
        print(f"  {number}  {option}")
    while True:
        answer = ask(f"{question} [1-{len(options)}, Enter = 1]") or "1"
        if answer.isdigit() and 1 <= int(answer) <= len(options):
            return int(answer) - 1


# --- game folder --------------------------------------------------------
def pick_install():
    import find_game
    print(t("Suche Spiel und Mod Organizer ...", "Looking for the game and Mod Organizer ..."))
    found = find_game.find_installs()
    with_archie = [i for i in found if i.has(find_game.ARCHIE_MOD / "init.lua")]
    if len(with_archie) == 1 or len(found) == 1:
        return (with_archie or found)[0]
    found = with_archie or found
    if found:
        return found[choose(found, t("Womit spielst du?", "Which one do you play with?"))]
    while True:
        typed = ask(t("Nicht gefunden. Zieh den Ordner von Cyberpunk 2077 oder Mod Organizer in dieses Fenster "
                      "und druecke Enter (leer = ueberspringen):",
                      "Not found. Drag the folder of Cyberpunk 2077 or Mod Organizer into this window "
                      "and press Enter (empty = skip):"))
        if not typed:
            return None
        install = find_game.from_folder(typed)
        if install:
            return install


def show_mods(install):
    """What is installed. Only a hint, nothing here stops the setup."""
    from find_game import ARCHIE_MOD
    import mods
    game = mods.game_version(install.game) if install.game else None
    print(t("Spielversion: ", "Game version: ") + (game or "?"))
    for mod, required in mods.wanted("full"):
        state, version = mods.installed(mod, install)
        print(f"  {mod.name}: {mods.describe(state, mod, version, game)}"
              + ("" if required else t(" (empfohlen)", " (recommended)")))
    redmod = mods.redmod(install)
    if redmod is not None:
        print("  REDmod: " + (t("installiert, wird nicht gebraucht, kann so bleiben", "installed, not needed, can stay as it is")
                              if redmod else t("aus, OK", "off, OK")))
    print(f"  A.R.C.H.I.E.: {'OK' if install.has(ARCHIE_MOD / 'init.lua') else t('fehlt', 'missing')}")


def game_step(config, own):
    title(t("Spiel", "Game"))
    known = [Path(p) for p in config["event_files"]]
    roots = [r for r in config["deepbide_search"] if Path(r).is_dir()]
    if roots and ("deepbide_search" in own or any(p.parent.is_dir() for p in known)):
        print(t("Schon eingestellt: ", "Already set: ") + roots[0])
        return {}
    install = pick_install()
    if not install:
        print(t("Uebersprungen. Ohne Spielordner kennt A.R.C.H.I.E. das Spielgeschehen nicht.",
                "Skipped. Without the game folder A.R.C.H.I.E. does not know what happens in the game."))
        return {}
    print(t("Gefunden: ", "Found: ") + str(install))
    show_mods(install)
    return {"event_files": install.event_files(), "deepbide_search": [str(r) for r in install.roots]}


def deepbide_step(config):
    from deepbide_setup import setup
    title(t("DeepBide (Gesundheit, Kampf, Stadtteil)", "DeepBide (health, combat, district)"))
    try:
        ready = setup(config["deepbide_search"], config["telemetry_port"] or 20770) == 0
    except (OSError, ValueError) as error:
        print(error)
        ready = False
    if not ready:
        print(t("A.R.C.H.I.E. laeuft auch ohne, reagiert dann aber nicht auf Kaempfe. Nach dem Installieren einfach "
                "SETUP.bat nochmal starten.",
                "A.R.C.H.I.E. works without it, but does not react to fights. After installing it, just run "
                "SETUP.bat again."))


# --- Gemini key ---------------------------------------------------------
def key_state(key, model, host="generativelanguage.googleapis.com", connect=http.client.HTTPSConnection):
    """'ok', 'wrong', or 'unknown' if Google cannot be asked right now."""
    try:
        connection = connect(host, timeout=15)
        connection.request("GET", f"/v1beta/models/{model}", headers={"x-goog-api-key": key})
        status = connection.getresponse().status
        connection.close()
    except (OSError, http.client.HTTPException):
        return "unknown"
    except (ValueError, UnicodeError):  # characters that no key contains
        return "wrong"
    return "ok" if status == 200 else "wrong" if status in (400, 401, 403) else "unknown"


def key_step(config):
    title(t("Gemini-Schluessel (kostenlos)", "Gemini key (free)"))
    key = config["gemini_api_key"]
    if key and key_state(key, config["gemini_model"]) != "wrong":
        print(t("Schon vorhanden.", "Already there."))
        return {}
    if key:
        print(t("Google lehnt den bisherigen Schluessel ab.", "Google rejects the current key."))
    print(t("A.R.C.H.I.E. denkt mit Google Gemini. Deine Fragen und der Spielstand dazu gehen an Google, deine Stimme nicht.\n"
            "Gleich oeffnet sich die Seite von Google: anmelden, Schluessel erstellen, kopieren. Eine Zahlungsart brauchst du nicht.",
            "A.R.C.H.I.E. thinks with Google Gemini. Your questions and the game state go to Google, your voice does not.\n"
            "Google's page opens next: sign in, create a key, copy it. You do not need a payment method."))
    ask(t("Enter oeffnet die Seite.", "Press Enter to open the page."))
    webbrowser.open(KEY_PAGE)
    print(KEY_PAGE)
    while True:
        key = "".join(ask(t("Schluessel hier einfuegen (Rechtsklick), dann Enter (leer = spaeter):",
                            "Paste the key here (right-click), then press Enter (empty = later):")).split())
        if not key:
            print(t("Ohne Schluessel kann A.R.C.H.I.E. nicht mit dir sprechen, nur die Route fuer Completionists geht. SETUP.bat fragt beim naechsten Mal wieder.",
                    "Without a key A.R.C.H.I.E. cannot talk to you, only the route for completionists works. SETUP.bat asks again next time."))
            return {}
        state = key_state(key, config["gemini_model"])
        if state == "wrong":
            print(t("Google nimmt diesen Schluessel nicht an. Bitte nochmal kopieren.",
                    "Google does not accept this key. Please copy it again."))
            continue
        print(t("Schluessel funktioniert.", "The key works.") if state == "ok" else
              t("Gespeichert, konnte aber gerade nicht geprueft werden.", "Saved, but it could not be checked right now."))
        if os.environ.get("GEMINI_API_KEY", "").strip():
            print(t("Achtung: Die Umgebungsvariable GEMINI_API_KEY hat Vorrang. Bitte dort aendern oder loeschen.",
                    "Note: the environment variable GEMINI_API_KEY takes priority. Please change or delete it there."))
        return {"gemini_api_key": key}


# --- microphone ---------------------------------------------------------
def microphones(sd):
    """Input devices of Windows' standard sound system, without its placeholder. The first is the default."""
    default = sd.query_devices(kind="input")
    names = [d["name"] for d in sd.query_devices()
             if d["max_input_channels"] > 0 and d["hostapi"] == default["hostapi"]]
    return default["name"], [n for n in dict.fromkeys(names) if "Sound Mapper" not in n and "Soundmapper" not in n]


def microphone_step(config, own):
    title(t("Mikrofon", "Microphone"))
    try:
        import sounddevice as sd
        default, names = microphones(sd)
    except Exception as error:  # noqa: BLE001 - PortAudio reports "no device" in several ways
        print(t("Kein Mikrofon gefunden. Zum Sprechen eins anschliessen und SETUP.bat nochmal starten.",
                "No microphone found. To talk to A.R.C.H.I.E., connect one and run SETUP.bat again."), f"({error})")
        return {}
    wanted = config["mic_device"]
    if "mic_device" in own and (wanted is None or str(wanted).isdigit()
                                or any(n.casefold().startswith(wanted.casefold()) for n in names)):
        print(t("Schon eingestellt: ", "Already set: ") + str(wanted or default))
        return {}
    if len(names) < 2:
        print(default)
        return {"mic_device": None}
    options = [t(f"Windows-Standard (zurzeit {default})", f"Windows default (currently {default})"), *names]
    number = choose(options, t("Welches Mikrofon?", "Which microphone?"))
    return {"mic_device": names[number - 1] if number else None}


# --- first words --------------------------------------------------------
def first_words(config):
    hello = HELLO_ROUTE if config.get("edition") == "route" else HELLO
    if not config["use_mic"]:
        title(t("Stimme laden", "Loading the voice"))
        return subprocess.call([sys.executable, str(HERE / "archie_core.py"), "--say", hello]) == 0
    title(t("Stimme und Spracherkennung laden", "Loading voice and speech recognition"))
    print(t("Beim ersten Mal wird beides heruntergeladen, rund 900 MB. Danach begruesst dich A.R.C.H.I.E.",
            "Both are downloaded the first time, about 900 MB. Then A.R.C.H.I.E. greets you."))
    try:
        from speech import load_recognizer
        load_recognizer(config)
    except Exception as error:  # noqa: BLE001
        print(t("Die Spracherkennung liess sich nicht laden: ", "Speech recognition could not be loaded: ") + str(error))
        return False
    return subprocess.call([sys.executable, str(HERE / "archie_core.py"), "--say", hello]) == 0


def main():
    from archie_core import load_config, save_settings
    os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
    path = HERE / "config.json"
    # A new installation starts from the example; "own" is what the user has really set.
    own = {}
    if path.is_file():
        own = json.loads(path.read_text(encoding="utf-8-sig"))
    else:
        shutil.copyfile(HERE / "config.example.json", path)

    for step in (lambda: game_step(load_config(), own), lambda: key_step(load_config()),
                 lambda: microphone_step(load_config(), own)):
        changes = step()
        if changes:
            save_settings(**changes)  # at once, so that closing the window loses nothing
    config = load_config()
    deepbide_step(config)
    spoke = first_words(config)

    print()
    if not config["gemini_api_key"]:
        print(t("Fast fertig: Es fehlt noch der Gemini-Schluessel. Dafuer SETUP.bat nochmal starten.",
                "Almost done: the Gemini key is still missing. Run SETUP.bat again to add it."))
        return 1
    if not spoke:
        print(t("Fast fertig: Die Stimme hat nicht geklappt, der Grund steht oben. SETUP.bat kannst du jederzeit nochmal starten.",
                "Almost done: the voice did not work, see the reason above. You can run SETUP.bat again at any time."))
        return 1
    from hotkeys import label
    talk = label(config["key_talk"])
    print(t("Fertig! Starte einfach das Spiel, A.R.C.H.I.E. startet mit. Er erwacht nach dem Auftrag Playing for Time.\n"
            f"Zum Sprechen {talk} halten. Andere Tasten waehlst du im Spiel unter Mod Settings > A.R.C.H.I.E. (Mod Mod Settings) oder mit KEYS.bat.",
            "Done! Just start the game, A.R.C.H.I.E. starts with it. He wakes up after the job Playing for Time.\n"
            f"Hold {talk} to talk. Choose other keys in the game under Mod Settings > A.R.C.H.I.E. (needs the mod Mod Settings) or with KEYS.bat."))
    return 0


if __name__ == "__main__":
    try:
        if "--first-words" in sys.argv:  # the last step of the setup window
            from archie_core import load_config
            raise SystemExit(0 if first_words(load_config()) else 1)
        raise SystemExit(main())
    except KeyboardInterrupt:
        print(t("\nAbgebrochen. SETUP.bat kannst du jederzeit nochmal starten.",
                "\nCancelled. You can run SETUP.bat again at any time."))
        raise SystemExit(1) from None
