"""The keys for talking, stopping, pausing and so on: their names, reading them, and choosing new ones.

Run by KEYS.bat and used by the core. A running A.R.C.H.I.E. notices a
change of config.json by himself.
"""

import ctypes
import json
import logging
import os
import sys
import time

from lang import t

VK = {f"F{i}": 0x6F + i for i in range(1, 25)}
VK.update({chr(c): c for c in range(ord("A"), ord("Z") + 1)})
VK.update({str(d): 0x30 + d for d in range(10)})
VK.update({f"NUMPAD{d}": 0x60 + d for d in range(10)})
VK.update({
    "MOUSE3": 0x04, "MMB": 0x04, "MOUSE4": 0x05, "XBUTTON1": 0x05, "MOUSE5": 0x06, "XBUTTON2": 0x06,
    "SHIFT": 0x10, "CTRL": 0x11, "ALT": 0x12, "LSHIFT": 0xA0, "RSHIFT": 0xA1,
    "LCTRL": 0xA2, "RCTRL": 0xA3, "LALT": 0xA4, "RALT": 0xA5, "CAPSLOCK": 0x14, "NUMLOCK": 0x90,
    "PAUSE": 0x13, "SCROLLLOCK": 0x91, "INSERT": 0x2D, "DELETE": 0x2E, "HOME": 0x24, "END": 0x23,
    "PAGEUP": 0x21, "PAGEDOWN": 0x22, "LEFT": 0x25, "UP": 0x26, "RIGHT": 0x27, "DOWN": 0x28,
    "SPACE": 0x20, "TAB": 0x09, "BACKSPACE": 0x08, "PRINTSCREEN": 0x2C,
    "NUMPADPLUS": 0x6B, "NUMPADMINUS": 0x6D, "NUMPADSTAR": 0x6A, "NUMPADSLASH": 0x6F, "NUMPADDOT": 0x6E,
})
# With NumLock off, Windows reports these numpad keys under their navigation codes.
NUMLOCK_OFF = {0x60: 0x2D, 0x6E: 0x2E}  # NUMPAD0 -> INSERT, NUMPADDOT -> DELETE

DEFAULTS = {"key_talk": "NUMPAD0", "key_stop": "NUMPADDOT", "key_pause": "PAUSE", "key_next": "NUMPADPLUS", "key_shard": "NUMPADMINUS",
            "key_checklist": "NUMPADSTAR", "key_control": None}
FUNCTIONS = ("key_talk", "key_stop", "key_pause", "key_next", "key_shard", "key_checklist")
NEWER = ("key_next", "key_shard", "key_checklist")  # came later and give way to the keys already chosen
MODIFIERS = {0xA0, 0xA1, 0xA2, 0xA3, 0xA4, 0xA5}
# Mouse left/right, Enter, Esc and the Windows keys have other jobs. 0x10 to 0x12 come together with
# their left or right key. Codes from 0xE3 on are no keys (input methods, placeholders).
NOT_USABLE = {0x01, 0x02, 0x0D, 0x10, 0x11, 0x12, 0x5B, 0x5C}
KEYS_TO_READ = [vk for vk in range(1, 0xE3) if vk not in NOT_USABLE]
ESC = 0x1B


def key_code(name):
    name = name.strip().upper()
    if name in VK:
        return VK[name]
    if name.startswith("VK_"):  # keys whose name depends on the keyboard layout
        code = int(name[3:], 16)
        if 0 < code < 0xFF:
            return code
    raise ValueError(name)


def parse_hotkey(name):
    """'NUMPAD0', 'RALT+P' -> tuple of (code, alternative codes...) per key, or None. ValueError if unknown."""
    if not name:
        return None
    codes = [key_code(part) for part in str(name).split("+")]
    return tuple((code, NUMLOCK_OFF[code]) if code in NUMLOCK_OFF else (code,) for code in codes)


def key_name(vk):
    return next((name for name, code in VK.items() if code == vk), f"VK_{vk:02X}")


def label(name):
    """A key as people call it: 'NUMPAD0' -> 'Num 0'."""
    if not name:
        return t("keine", "none")
    words = {"NUMPADDOT": t("Num-Komma", "Num ."), "NUMPADPLUS": "Num +", "NUMPADMINUS": "Num -",
             "NUMPADSTAR": "Num *", "NUMPADSLASH": "Num /", "PAUSE": t("Pause-Taste", "Pause key"),
             "SPACE": t("Leertaste", "Space"), "CAPSLOCK": t("Feststelltaste", "Caps Lock"),
             "RALT": t("Alt Gr", "right Alt"), "LALT": t("Alt links", "left Alt"),
             "LCTRL": t("Strg links", "left Ctrl"), "RCTRL": t("Strg rechts", "right Ctrl"),
             "LSHIFT": t("Umschalt links", "left Shift"), "RSHIFT": t("Umschalt rechts", "right Shift"),
             "MOUSE3": t("Mausrad-Klick", "mouse wheel click"),
             "MOUSE4": t("Maus-Daumentaste 1", "mouse thumb button 1"),
             "MOUSE5": t("Maus-Daumentaste 2", "mouse thumb button 2")}

    def one(part):
        part = part.strip().upper()
        if part in words:
            return words[part]
        if part.startswith("NUMPAD"):
            return f"Num {part[6:]}"
        if part.startswith("VK_"):
            try:  # the character on this keyboard, e.g. Ö
                char = ctypes.windll.user32.MapVirtualKeyW(key_code(part), 2) & 0xFFFF
                return chr(char).upper() if char > 32 else part
            except (AttributeError, ValueError):
                return part
        return part
    return " + ".join(one(part) for part in str(name).split("+"))


def key_down(vk):
    return bool(ctypes.windll.user32.GetAsyncKeyState(vk) & 0x8000)


def combo_down(combo):
    return bool(combo) and all(any(key_down(vk) for vk in codes) for codes in combo)


def load(config):
    """{'key_talk': (name, codes), ...}. A name nobody knows is reported and replaced by the default."""
    keys = {}
    for function, default in DEFAULTS.items():
        name = config.get(function, default)
        try:
            keys[function] = (name, parse_hotkey(name))
        except ValueError:
            logging.warning("Unknown key in config.json: %s = %r. Using %s. To choose again: KEYS.bat",
                            function, name, default or "none")
            keys[function] = (default, parse_hotkey(default))
    for newer in reversed(NEWER):
        if newer not in config and clash(keys[newer][0], [name for function, (name, _) in keys.items() if function != newer]):
            keys[newer] = (None, None)
    return keys


def clash(name, others):
    """The one of the other hotkeys that this one would set off as well, or that would set off this one."""
    mine = {codes[0] for codes in parse_hotkey(name)}
    for other in others:
        try:
            theirs = {codes[0] for codes in parse_hotkey(other) or ()}
        except ValueError:
            continue
        if theirs and (mine <= theirs or theirs <= mine):
            return other
    return None


# --- choosing by pressing -----------------------------------------------
def held_keys():
    return {vk for vk in KEYS_TO_READ if key_down(vk)}


def capture(held=held_keys, sleep=time.sleep):
    """Waits for a key or a combination and returns its name, None for Esc."""
    while held():  # what is still held from before does not count
        sleep(0.02)
    pressed = []
    while True:
        now = held()
        if ESC in now:
            while held():
                sleep(0.02)
            return None
        pressed += [vk for vk in sorted(now) if vk not in pressed]
        if pressed and not now:
            break
        sleep(0.01)
    if 0xA5 in pressed and 0xA2 in pressed:
        pressed.remove(0xA2)  # Windows adds the left Ctrl to Alt Gr
    pressed.sort(key=lambda vk: vk not in MODIFIERS)  # stable: modifiers first
    return "+".join(key_name(vk) for vk in pressed)


def forget_typed():
    """What was pressed must not turn up as the answer to the next question."""
    try:
        import msvcrt
    except ImportError:
        return
    while msvcrt.kbhit():
        msvcrt.getwch()


def game_uses(name):
    """A hint if the game reacts to this key as well."""
    if name in ("F5", "F9"):
        return t("Achtung: F5 und F9 sind im Spiel Schnellspeichern und Schnellladen.",
                 "Careful: F5 and F9 are quicksave and quickload in the game.")
    parts = name.split("+")
    if any(len(part) == 1 or part in ("SPACE", "TAB", "CAPSLOCK", "LSHIFT", "LCTRL", "LALT", "MOUSE3", "UP", "DOWN",
                                      "LEFT", "RIGHT") for part in parts):
        return t("Hinweis: Diese Taste kann auch im Spiel belegt sein, dann passiert beides.",
                 "Note: the game may use this key too, then both happen.")
    return None


def numlock_off():
    try:
        return not ctypes.windll.user32.GetKeyState(0x90) & 1
    except AttributeError:
        return False


def choose_keys(config, read=capture):
    """Asks for all keys. Returns what has changed, e.g. {'key_stop': 'F8'}."""
    questions = {
        "key_talk": t("SPRECHEN (gedrueckt halten, solange du redest)", "TALK (hold it while you speak)"),
        "key_stop": t("ANTWORT ABBRECHEN", "STOP THE ANSWER"),
        "key_pause": t("PAUSE / WEITER", "PAUSE / CONTINUE"),
        "key_next": t("COMPLETIONIST: NAECHSTER SCHRITT (nur wenn im Spiel eingeschaltet)",
                      "COMPLETIONIST: NEXT STEP (only if switched on in the game)"),
        "key_shard": t("LETZTER SPLITTER (Zusammenfassung, noch einmal = vorlesen)", "LAST SHARD (summary, again = read aloud)"),
        "key_checklist": t("CHECKLISTE IM BROWSER (nur wenn im Spiel eingeschaltet)", "CHECKLIST IN THE BROWSER (only if switched on in the game)"),
    }
    chosen = {function: name for function, (name, _) in load(config).items()}
    before = dict(chosen)
    print(t("Druecke einfach die Taste, die du haben willst. Auch Maustasten und Kombinationen gehen.\n"
            "Esc laesst eine Taste, wie sie ist.",
            "Just press the key you want. Mouse buttons and combinations work too.\nEsc keeps a key as it is."))
    if numlock_off():
        print(t("Num ist gerade aus. Fuer Tasten auf dem Nummernblock bitte erst einschalten.",
                "Num Lock is off. Please switch it on first if you want a key on the number pad."))
    for function in FUNCTIONS:
        print(f"\n{questions[function]}   {t('jetzt', 'now')}: {label(chosen[function])}")
        while True:
            print(t("  Taste druecken ...", "  Press a key ..."), end=" ", flush=True)
            name = read()
            forget_typed()
            if name is None:
                print(t("bleibt", "unchanged"))
                break
            print(label(name))
            if name.count("+") > 2:
                print(t("  Bitte hoechstens drei Tasten.", "  Three keys at most, please."))
                continue
            # Keys that are asked for later may still move out of the way.
            taken = [chosen[f] for f in FUNCTIONS[:FUNCTIONS.index(function)]] + [chosen["key_control"]]
            other = clash(name, taken)
            if other:
                print(t(f"  Das ueberschneidet sich mit {label(other)}. Bitte eine andere.",
                        f"  That overlaps with {label(other)}. Please choose another one."))
                continue
            hint = game_uses(name)
            if hint:
                print("  " + hint)
            chosen[function] = name
            break
    # Esc on a later key can leave it on one that was just given away.
    for number, function in enumerate(FUNCTIONS):
        earlier = [chosen[f] for f in FUNCTIONS[:number]]
        if chosen[function] and clash(chosen[function], earlier):
            chosen[function] = next(name for name in (before["key_talk"], *DEFAULTS.values(), "F8", "F10", "F11", "F12")
                                    if name and not clash(name, [chosen[f] for f in chosen if f != function]))
            print(t(f"\n{questions[function]} war doppelt belegt und liegt jetzt auf: ",
                    f"\n{questions[function]} was used twice and is now on: ") + label(chosen[function]))
    return {function: chosen[function] for function in FUNCTIONS if chosen[function] != before[function]}


# --- the game's Mod Settings menu ---------------------------------------
MENU_FUNCTIONS = {"talk": "key_talk", "stop": "key_stop", "pause": "key_pause", "next": "key_next", "shard": "key_shard",
                  "checklist": "key_checklist"}
MENU_NAMES = {
    "IK_MiddleMouse": "MOUSE3", "IK_Mouse4": "MOUSE4", "IK_Mouse5": "MOUSE5", "IK_NumStar": "NUMPADSTAR",
    "IK_NumPlus": "NUMPADPLUS", "IK_NumMinus": "NUMPADMINUS", "IK_NumPeriod": "NUMPADDOT",
    "IK_NumSlash": "NUMPADSLASH", "IK_LControl": "LCTRL", "IK_RControl": "RCTRL", "IK_PrintScrn": "PRINTSCREEN",
    "IK_Semicolon": "VK_BA", "IK_Equals": "VK_BB", "IK_Comma": "VK_BC", "IK_Minus": "VK_BD", "IK_Period": "VK_BE",
    "IK_Slash": "VK_BF", "IK_Tilde": "VK_C0", "IK_LeftBracket": "VK_DB", "IK_Backslash": "VK_DC",
    "IK_RightBracket": "VK_DD", "IK_SingleQuote": "VK_DE", "IK_IntlBackslash": "VK_E2",
}


def from_menu(name):
    """The game's name of a key ('IK_NumPad0') as ours, None if we cannot read that key (gamepad)."""
    if name in MENU_NAMES:
        return MENU_NAMES[name]
    plain = name.removeprefix("IK_").upper()
    return plain if name.startswith("IK_") and plain in VK else None


class MenuKeys:
    """Takes over what is changed in the game's menu.

    The menu always reports all of its keys. Only a key that differs from the last report was changed
    there, so that the menu does not undo what was chosen with KEYS.bat.
    """

    def __init__(self, path, save):
        self.path, self.save = path, save
        self.refused = None
        self.seen = dict.fromkeys(MENU_FUNCTIONS)
        try:
            self.seen.update(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, ValueError, TypeError):
            pass

    def observe(self, event, config):
        report = {key: event[key] for key in MENU_FUNCTIONS if isinstance(event.get(key), str)}
        new = {key: name for key, name in report.items() if name != self.seen.get(key)}
        if not new or report == self.refused:
            return
        changes = {}
        for key, name in new.items():
            function, ours = MENU_FUNCTIONS[key], from_menu(name)
            if ours is None:
                logging.warning("Keys | %s from the game menu does not work, please use a keyboard key or mouse button.", name)
            elif self.seen.get(key) is not None or ours != DEFAULTS[function]:  # the first report: only real choices
                changes[function] = ours
        keys = {function: name for function, (name, _) in load({**config, **changes}).items()}
        for function in changes:
            other = clash(keys[function], [keys[f] for f in keys if f != function])
            if other:
                self.refused = report
                logging.warning("Keys | %s from the game menu overlaps with %s, nothing was changed.",
                                keys[function], other)
                return
        self.refused = None
        if changes:
            self.save(**changes)
        self.seen.update(new)
        try:
            self.path.parent.mkdir(exist_ok=True)
            self.path.write_text(json.dumps(self.seen), encoding="utf-8")
        except OSError as error:
            logging.warning("Keys | %s not written: %s", self.path.name, error)


def main():
    from archie_core import load_config, save_settings
    if os.name != "nt":
        print("Windows only.")
        return 1
    print(t("Tasten fuer A.R.C.H.I.E.\n", "Keys for A.R.C.H.I.E.\n"))
    try:
        changes = choose_keys(load_config())
        if changes:
            save_settings(**changes)
    except (OSError, ValueError) as error:
        print(t("config.json ist nicht lesbar oder nicht beschreibbar: ", "config.json cannot be read or written: ")
              + str(error))
        return 1
    print("\n" + (t("Gespeichert. Gilt sofort, auch wenn A.R.C.H.I.E. gerade laeuft.",
                    "Saved. It works at once, even if A.R.C.H.I.E. is running right now.") if changes else
                  t("Es bleibt alles, wie es war.", "Nothing was changed.")))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print(t("\nAbgebrochen, es bleibt alles, wie es war.", "\nCancelled, nothing was changed."))
        raise SystemExit(1) from None
