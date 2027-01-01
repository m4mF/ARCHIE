"""The setup as a window. Started by SETUP.bat (setup.ps1 -Window) with the Python that is already there."""

import contextlib
from datetime import datetime
import io
import os
from pathlib import Path
import queue
import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import traceback
import webbrowser

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from archie_version import VERSION, of_file, shown  # noqa: E402
import find_game  # noqa: E402
import install_steps as steps  # noqa: E402
from lang import t  # noqa: E402
import mods  # noqa: E402
from setup_wizard import KEY_PAGE, key_state  # noqa: E402
import uninstall  # noqa: E402

BACK, PANEL, TEXT, DIM = "#14161c", "#1e212a", "#e8eaf0", "#9aa1b2"
YELLOW, GREEN, RED, CYAN = "#fcee0a", "#5fd38d", "#ff6b6b", "#5ad1e6"
MODEL = "gemini-3.5-flash-lite"
PORT = 20770
VISUAL_CPP = "https://aka.ms/vs/17/release/vc_redist.x64.exe"  # Microsoft's own address, opened in the browser
LOOK_EVERY, LOOK_EVERY_MANAGER = 2, 15  # seconds; with a manager there are thousands of folders to look through
PAGES = ("start", "mods", "voice", "work", "remove")


class Window:
    def __init__(self, root):
        self.root, self.events = root, queue.Queue()
        self.runner, self.busy, self.finished = None, False, False
        self.installs, self.install, self.checked = [], None, ("", "")
        self.page, self.looking, self.look_at, self.seen_zips = "start", False, 0.0, {}
        self.ready, self.missing = [], []  # downloads to install, names of required mods that are not there
        self.scale = root.winfo_fpixels("1i") / 96
        self.log_path = steps.data_folder() / "setup.log"
        root.title(f"A.R.C.H.I.E. {VERSION} Setup")
        root.configure(bg=BACK)
        root.resizable(False, False)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.style()
        self.build()
        self.load(steps.suggested_folder())
        self.show("start")
        threading.Thread(target=self.search, daemon=True).start()
        self.poll()

    def px(self, value):
        return round(value * self.scale)

    # --- looks ----------------------------------------------------------
    def style(self):
        style = ttk.Style(self.root)
        style.theme_use("clam")
        font = ("Segoe UI", 10)
        for option, value in (("background", PANEL), ("foreground", TEXT), ("selectBackground", CYAN),
                              ("selectForeground", BACK), ("font", font)):
            self.root.option_add(f"*TCombobox*Listbox.{option}", value)
        style.configure(".", background=BACK, foreground=TEXT, font=font, bordercolor="#3a3f4d",
                        lightcolor=PANEL, darkcolor=PANEL, focuscolor=CYAN)
        style.configure("Dim.TLabel", foreground=DIM)
        style.configure("Head.TLabel", foreground=YELLOW, font=("Segoe UI", 20, "bold"))
        style.configure("Part.TLabel", font=("Segoe UI", 11, "bold"))
        for name in ("TEntry", "TCombobox"):
            style.configure(name, fieldbackground=PANEL, foreground=TEXT, insertcolor=TEXT, arrowcolor=TEXT,
                            background=PANEL, padding=self.px(5))
            style.map(name, fieldbackground=[("disabled", BACK), ("readonly", PANEL)],
                      foreground=[("disabled", DIM), ("readonly", TEXT)],
                      selectbackground=[("readonly", PANEL)], selectforeground=[("readonly", TEXT)])
        style.configure("TButton", background="#2b303c", padding=(self.px(12), self.px(5)))
        style.map("TButton", background=[("disabled", BACK), ("active", "#3a4151")], foreground=[("disabled", DIM)])
        style.configure("Go.TButton", background=YELLOW, foreground=BACK, font=("Segoe UI", 11, "bold"),
                        padding=(self.px(22), self.px(8)))
        style.map("Go.TButton", background=[("disabled", "#4a4a30"), ("active", "#fff76b")],
                  foreground=[("disabled", DIM)])
        style.configure("Mod.TButton", padding=(self.px(8), self.px(2)))
        for name in ("TRadiobutton", "TCheckbutton"):
            style.configure(name, font=("Segoe UI", 11, "bold"), indicatorbackground=PANEL, indicatorforeground=YELLOW)
            style.map(name, background=[("active", BACK)], indicatorbackground=[("selected", YELLOW)],
                      indicatorforeground=[("selected", BACK)], foreground=[("disabled", DIM)])
        style.configure("Small.TCheckbutton", font=font)
        style.configure("TProgressbar", background=YELLOW, troughcolor=PANEL, thickness=self.px(8))

    def build(self):
        self.width = self.px(620)
        frame = ttk.Frame(self.root, padding=self.px(24))
        frame.grid()
        frame.columnconfigure(0, weight=1, minsize=self.width)
        ttk.Label(frame, text="A.R.C.H.I.E.", style="Head.TLabel").grid(sticky="w")
        self.intro = ttk.Label(frame, style="Dim.TLabel", wraplength=self.width)
        self.intro.grid(sticky="w", pady=(0, self.px(4)))
        place = ttk.Frame(frame)
        place.grid(sticky="nsew")
        place.columnconfigure(0, weight=1)
        self.pages = {name: ttk.Frame(place) for name in PAGES}
        for page in self.pages.values():
            page.grid(row=0, column=0, sticky="nsew")
            page.columnconfigure(0, weight=1)
        self.build_start(self.pages["start"])
        self.build_mods(self.pages["mods"])
        self.build_voice(self.pages["voice"])
        self.build_work(self.pages["work"])
        self.build_remove(self.pages["remove"])
        place.rowconfigure(0, minsize=self.px(470))  # so that the window does not jump from page to page

        buttons = ttk.Frame(frame)
        buttons.grid(sticky="ew", pady=(self.px(14), 0))
        buttons.columnconfigure(2, weight=1)
        self.manual_button = ttk.Button(buttons, text=t("Anleitung", "Manual"), command=self.open_manual)
        self.manual_button.grid(row=0, column=0)
        self.log_button = ttk.Button(buttons, text=t("Protokoll öffnen", "Open log"), command=self.open_log)
        self.remove_button = ttk.Button(buttons, text=t("Deinstallieren …", "Uninstall …"),
                                        command=lambda: self.show("remove"))
        self.back = ttk.Button(buttons, text=t("Zurück", "Back"), command=self.go_back)
        self.back.grid(row=0, column=3, padx=(self.px(8), 0))
        self.go = ttk.Button(buttons, style="Go.TButton", command=self.go_on)
        self.go.grid(row=0, column=4, padx=(self.px(8), 0))

    def part(self, page, title, button=None, command=None, widget=ttk.Entry, **options):
        """A title, a field with a button beside it, and a line of help below."""
        ttk.Label(page, text=title, style="Part.TLabel").grid(sticky="w", pady=(self.px(12), self.px(3)))
        row = ttk.Frame(page)
        row.grid(sticky="ew")
        row.columnconfigure(0, weight=1)
        field = widget(row, **options)
        field.grid(row=0, column=0, sticky="ew")
        if button:
            ttk.Button(row, text=button, command=command).grid(row=0, column=1, padx=(self.px(8), 0))
        hint = ttk.Label(page, style="Dim.TLabel", wraplength=self.width)
        hint.grid(sticky="w", pady=(self.px(3), 0))
        return field, hint

    def build_start(self, page):
        self.edition = tk.StringVar(value="full")
        for value, title, text in (
                ("full", t("A.R.C.H.I.E. komplett", "All of A.R.C.H.I.E."),
                 t("Dein KI-Begleiter: spricht mit dir, kommentiert und hat eigene Aufträge. Braucht einen kostenlosen "
                   "Schlüssel von Google.",
                   "Your AI companion: talks with you, comments and has quests of his own. Needs a free key from Google.")),
                ("route", t("Nur für Completionists", "Only for completionists"),
                 t("Eine Taste nennt dir den nächsten Schritt, damit du nichts verpasst. Ohne Schlüssel und ohne KI-Dienst. "
                   "Enthält Spoiler.",
                   "One key tells you the next step, so that you miss nothing. No key, no AI service. Contains spoilers."))):
            ttk.Radiobutton(page, text=title, value=value, variable=self.edition,
                            command=self.edition_changed).grid(sticky="w", pady=(self.px(10), 0))
            ttk.Label(page, text=text, style="Dim.TLabel", wraplength=self.width - self.px(24)).grid(
                sticky="w", padx=(self.px(24), 0))
        self.game_box, self.game_hint = self.part(page, t("Spiel", "Game"), t("Ändern …", "Change …"), self.browse_game,
                                                  ttk.Combobox, state="readonly")
        self.game_box.bind("<<ComboboxSelected>>", lambda _: self.pick_game(self.game_box.current()))
        self.manager_box, self.manager_hint = self.part(page, t("Mods installieren", "Installing mods"),
                                                        widget=ttk.Combobox, state="readonly")
        self.manager_box.bind("<<ComboboxSelected>>", lambda _: self.pick_manager(self.manager_box.current()))
        self.folder = tk.StringVar()
        _, self.folder_hint = self.part(page, t("Ordner für A.R.C.H.I.E.", "Folder for A.R.C.H.I.E."),
                                        t("Ändern …", "Change …"), self.browse_folder, textvariable=self.folder, state="readonly")
        self.manager = None

    def build_mods(self, page):
        self.mods_text = ttk.Label(page, wraplength=self.width, justify="left")
        self.mods_text.grid(sticky="w", pady=(self.px(8), self.px(8)))
        table = ttk.Frame(page)
        table.grid(sticky="ew")
        table.columnconfigure(1, weight=1)
        self.rows = {}
        rows = [("cpp", "Visual C++", VISUAL_CPP), *((m.id, m.name, m.page) for m in mods.MODS),
                ("redmod", "REDmod", None), ("archie", "A.R.C.H.I.E.", None)]
        for number, (name, title, page_) in enumerate(rows):
            line = 2 * number
            mark = ttk.Label(table, width=2, font=("Segoe UI", 12, "bold"))
            mark.grid(row=line, column=0, rowspan=2, sticky="n", pady=(self.px(5), 0))
            head = ttk.Frame(table)
            head.grid(row=line, column=1, sticky="w", pady=(self.px(5), 0))
            ttk.Label(head, text=title, style="Part.TLabel").grid(row=0, column=0)
            if name in mods.BY_ID:
                ttk.Label(head, text=t(*mods.BY_ID[name].why), style="Dim.TLabel").grid(row=0, column=1, padx=(self.px(8), 0))
            text = ttk.Label(table, style="Dim.TLabel", wraplength=self.px(440))
            text.grid(row=line + 1, column=1, sticky="w")
            button = ttk.Button(table, style="Mod.TButton",
                                text=t("Seite öffnen", "Open page") if page_ else t("Datei zeigen", "Show file"),
                                command=(lambda address=page_: webbrowser.open(address)) if page_ else self.show_mod)
            button.grid(row=line, column=2, rowspan=2, sticky="e", pady=(self.px(5), 0))
            self.rows[name] = mark, head, text, button
        self.drop_row = ttk.Frame(page)
        self.drop_row.grid(sticky="w", pady=(self.px(12), 0))
        ttk.Button(self.drop_row, text=t("Ordner „Mod-Downloads“ öffnen", "Open the folder \"Mod-Downloads\""),
                   command=self.open_drop).grid(row=0, column=0)
        ttk.Button(self.drop_row, text=t("Aus „Downloads“ übernehmen", "Take over from \"Downloads\""),
                   command=self.fetch).grid(row=0, column=1, padx=(self.px(8), 0))
        self.mods_hint = ttk.Label(page, style="Dim.TLabel", wraplength=self.width, justify="left")
        self.mods_hint.grid(sticky="w", pady=(self.px(8), 0))

    def build_voice(self, page):
        self.key = tk.StringVar()
        self.key_part = ttk.Frame(page)
        self.key_part.grid(sticky="ew")
        self.key_part.columnconfigure(0, weight=1)
        key_field, self.key_hint = self.part(
            self.key_part, t("Gemini-Schlüssel (kostenlos)", "Gemini key (free)"), t("Schlüssel holen", "Get a key"),
            lambda: webbrowser.open(KEY_PAGE), textvariable=self.key, show="•")
        menu = tk.Menu(self.root, tearoff=False, bg=PANEL, fg=TEXT, activebackground=CYAN, activeforeground=BACK)
        menu.add_command(label=t("Einfügen", "Paste"), command=self.paste_key)
        key_field.bind("<Button-3>", lambda event: menu.tk_popup(event.x_root, event.y_root))
        self.key.trace_add("write", lambda *_: self.key_changed())
        self.ask_by_voice = tk.BooleanVar(value=False)
        self.voice_switch = ttk.Checkbutton(
            page, variable=self.ask_by_voice, command=self.edition_changed, style="Small.TCheckbutton",
            text=t("Auch per Sprache fragen („Completionist“ sagen). Lädt rund 670 MB zusätzlich.",
                   "Ask by voice as well (say \"Completionist\"). Downloads about 670 MB more."))
        self.voice_switch.grid(sticky="w", pady=(self.px(12), 0))
        self.mic_part = ttk.Frame(page)
        self.mic_part.grid(sticky="ew")
        self.mic_part.columnconfigure(0, weight=1)
        self.mic_box, self.mic_hint = self.part(self.mic_part, t("Mikrofon", "Microphone"), widget=ttk.Combobox,
                                                state="readonly")
        self.voice_status = ttk.Label(page, wraplength=self.width)
        self.voice_status.grid(sticky="w", pady=(self.px(12), 0))

    def build_work(self, page):
        self.bar = ttk.Progressbar(page, maximum=1)
        self.bar.grid(sticky="ew", pady=(self.px(24), self.px(10)))
        self.status = ttk.Label(page, wraplength=self.width, justify="left")
        self.status.grid(sticky="w")

    def build_remove(self, page):
        self.remove_text = ttk.Label(page, wraplength=self.width, justify="left")
        self.remove_text.grid(sticky="w", pady=(self.px(8), self.px(4)))
        self.keep_personal = tk.BooleanVar(value=True)
        self.with_models = tk.BooleanVar(value=True)
        self.with_others = tk.BooleanVar(value=False)
        self.remove_hints = {}
        for name, variable, text in (
                ("personal", self.keep_personal, t("Einstellungen und Tagebuch behalten", "Keep the settings and the diary")),
                ("models", self.with_models, t("Heruntergeladene Stimme und Spracherkennung löschen",
                                               "Delete the downloaded voice and speech recognition")),
                ("others", self.with_others, t("Auch die anderen Mods entfernen, die dieses Setup installiert hat",
                                               "Also remove the other mods this setup has installed"))):
            box = ttk.Checkbutton(page, text=text, variable=variable)
            box.grid(sticky="w", pady=(self.px(12), 0))
            hint = ttk.Label(page, style="Dim.TLabel", wraplength=self.width - self.px(24))
            hint.grid(sticky="w", padx=(self.px(24), 0))
            self.remove_hints[name] = box, hint
        ttk.Label(page, wraplength=self.width, foreground=YELLOW, text=t(
            "Behalte einen Spielstand aus der Zeit vor A.R.C.H.I.E. Ob Spielstände mit seinen Aufträgen ohne ihn sauber "
            "laden, ist noch nicht getestet.",
            "Keep a save from before A.R.C.H.I.E. It is not tested yet whether saves with his quests load properly "
            "without him.")).grid(sticky="w", pady=(self.px(16), 0))

    def hint(self, label, text, color=DIM):
        label.configure(text=text, foreground=color)

    # --- from page to page --------------------------------------------------
    def show(self, page):
        self.page = page
        self.pages[page].tkraise()
        for name, frame in self.pages.items():  # what is not visible must not be reached with the Tab key either
            frame.grid() if name == page else frame.grid_remove()
        update = self.is_update()
        self.intro.configure(text={
            "start": t("A.R.C.H.I.E. ist schon installiert. Einstellungen und Tagebuch bleiben erhalten.",
                       "A.R.C.H.I.E. is already installed. His settings and diary stay.") if update else t(
                "Schritt 1 von 3: Was möchtest du, und wo ist dein Spiel?",
                "Step 1 of 3: what would you like, and where is your game?"),
            "mods": t("Schritt 2 von 3: Mods, die A.R.C.H.I.E. braucht", "Step 2 of 3: mods A.R.C.H.I.E. needs"),
            "voice": t("Schritt 3 von 3: Stimme", "Step 3 of 3: voice"),
            "work": "", "remove": t("A.R.C.H.I.E. entfernen", "Remove A.R.C.H.I.E.")}[page])
        self.go.configure(state="normal", text={
            "voice": t("Aktualisieren", "Update") if update else t("Installieren", "Install"),
            "remove": t("Jetzt entfernen", "Remove now")}.get(page, t("Weiter", "Next")))
        self.back.grid() if page in ("mods", "voice", "remove") else self.back.grid_remove()
        if page == "start" and update:
            self.remove_button.grid(row=0, column=1, padx=(self.px(8), 0))
        else:
            self.remove_button.grid_forget()
        if page != "work":
            self.log_button.grid_forget()
        if page == "mods":
            self.begin_mods()
        elif page == "voice":
            self.hint(self.voice_status, "")
            self.edition_changed()
        elif page == "remove":
            self.begin_remove()

    def go_back(self):
        self.show({"voice": "mods" if self.install else "start"}.get(self.page, "start"))

    def go_on(self):
        if self.finished:
            self.root.destroy()
        elif self.page == "start":
            self.leave_start()
        elif self.page == "mods":
            self.leave_mods()
        elif self.page == "voice":
            self.start()
        elif self.page == "remove":
            self.start_removal()
        else:  # something went wrong: once more
            self.again()

    def is_update(self):
        return (Path(self.folder.get()) / steps.MARKER).is_file() and bool(self.config)

    # --- 1: what, where -------------------------------------------------------
    def load(self, folder):
        """Shows the settings of an A.R.C.H.I.E. in this folder, if there is one."""
        self.folder.set(str(folder))
        self.config = steps.read_config(folder)
        self.edition.set("route" if self.config.get("edition") == "route" else "full")
        self.ask_by_voice.set(self.edition.get() == "route" and bool(self.config.get("use_mic")))
        self.hint(self.folder_hint, t("Er bleibt dauerhaft in diesem Ordner. Platzbedarf insgesamt: etwa 3 GB",
                                      "He stays in this folder for good. Space needed in total: about 3 GB"))
        self.key.set(self.config.get("gemini_api_key") or "")
        self.key_changed()
        names = steps.microphones()
        wanted = self.config.get("mic_device")
        self.mics = [None, *names]
        found = next((i for i, n in enumerate(names, 1) if wanted and n.casefold().startswith(str(wanted).casefold())), 0)
        if wanted and not found:  # unplugged, or a number: keep it
            self.mics.append(wanted)
            found = len(self.mics) - 1
        elif found:
            self.mics[found] = wanted
        self.mic_box.configure(values=[t("Windows-Standard", "Windows default"), *map(str, names),
                                       *([str(wanted)] if len(self.mics) > len(names) + 1 else [])])
        self.mic_box.current(found)
        self.hint(self.mic_hint, t("Zum Sprechen mit A.R.C.H.I.E.", "For talking to A.R.C.H.I.E.") if names else t(
            "Zurzeit ist keines angeschlossen. Du kannst es später anstecken.",
            "None is connected right now. You can plug it in later."), DIM if names else YELLOW)

    def edition_changed(self):
        """Shows only what this edition needs."""
        route = self.edition.get() == "route"
        self.key_part.grid_remove() if route else self.key_part.grid()
        self.voice_switch.grid() if route else self.voice_switch.grid_remove()
        self.mic_part.grid() if not route or self.ask_by_voice.get() else self.mic_part.grid_remove()

    def search(self):
        try:
            found = find_game.find_installs()
        except Exception:  # noqa: BLE001 - then the user picks the folder
            self.log(traceback.format_exc())
            found = []
        self.events.put(lambda: self.show_games(found))

    def show_games(self, found):
        roots = {os.path.normcase(str(r)) for r in self.config.get("deepbide_search") or []}
        with_archie = [i for i in found if i.has(find_game.ARCHIE_MOD / "init.lua")]
        before = [i for i in found if roots and os.path.normcase(str(i.roots[0])) in roots]
        self.installs = found
        self.list_games()
        if found:
            self.pick_game(found.index((before or with_archie or found)[0]))
        else:
            self.hint(self.game_hint, t("Nicht gefunden. Bitte den Ordner von Cyberpunk 2077 oder Mod Organizer wählen.",
                                        "Not found. Please choose the folder of Cyberpunk 2077 or Mod Organizer."), YELLOW)

    def list_games(self):
        def label(install):
            version = mods.game_version(install.game) if install.game else None
            return f"{version} · {install}" if version else str(install)
        self.game_box.configure(values=[label(i) for i in self.installs])

    def pick_game(self, number):
        self.install = self.installs[number]
        self.game_box.current(number)
        self.game_box.selection_clear()
        self.version = mods.game_version(self.install.game) if self.install.game else None
        if not self.version:
            self.hint(self.game_hint, t("Die Spielversion ist nicht lesbar. Geprüft wird für 2.51.",
                                        "The game version cannot be read. Checking for 2.51."), YELLOW)
        elif mods.number(self.version) < mods.number(mods.GAMES[0]):
            self.hint(self.game_hint, t(f"Version {self.version} ist zu alt. Bitte das Spiel zuerst aktualisieren.",
                                        f"Version {self.version} is too old. Please update the game first."), RED)
        elif self.version not in mods.GAMES:
            self.hint(self.game_hint, t(f"Version {self.version} ist neuer als dieses Setup. Es prüft wie für 2.51.",
                                        f"Version {self.version} is newer than this setup. It checks as for 2.51."), YELLOW)
        else:
            self.hint(self.game_hint, t(f"Spielversion {self.version} erkannt.", f"Found game version {self.version}."), GREEN)
        if self.install.mods:
            self.managers = [("mo2", "Mod Organizer 2")]
        else:
            self.managers = [("none", t("Ohne Mod-Manager (einfach, das Setup erledigt es)",
                                        "Without a mod manager (easy, the setup does it)")), ("vortex", "Vortex")]
        self.manager_box.configure(values=[text for _, text in self.managers])
        self.pick_manager(1 if self.install.vortex else 0)

    def pick_manager(self, number):
        self.manager = self.managers[number][0]
        self.manager_box.current(number)
        self.manager_box.selection_clear()
        self.hint(self.manager_hint, {
            "none": t("Die Mods lädst du selbst bei ihren Autoren, das Setup zeigt dir wo und legt sie ins Spiel.",
                      "You download the mods from their authors yourself. The setup shows you where and puts them into the game."),
            "vortex": t("Die Mods installierst du mit Vortex, das Setup prüft sie nur.",
                        "You install the mods with Vortex, the setup only checks them."),
            "mo2": t("Die Mods installierst du mit Mod Organizer. Das Setup prüft das gewählte Profil.",
                     "You install the mods with Mod Organizer. The setup checks the chosen profile.")}[self.manager])

    def browse_folder(self):
        chosen = filedialog.askdirectory(parent=self.root, mustexist=False, title=t(
            "Wohin soll A.R.C.H.I.E.?", "Where should A.R.C.H.I.E. go?"))
        if not chosen:
            return
        try:
            self.load(steps.resolve_target(chosen))
            self.show("start")
        except steps.SetupError as error:
            self.hint(self.folder_hint, str(error), RED)

    def browse_game(self):
        chosen = filedialog.askdirectory(parent=self.root, title=t(
            "Ordner von Cyberpunk 2077 oder Mod Organizer", "Folder of Cyberpunk 2077 or Mod Organizer"))
        if not chosen:
            return
        install = find_game.from_folder(os.path.normpath(chosen))
        if not install:
            self.hint(self.game_hint, t("In diesem Ordner sind weder Cyberpunk 2077 noch Mod Organizer.",
                                        "This folder contains neither Cyberpunk 2077 nor Mod Organizer."), RED)
            return
        if install not in self.installs:
            self.installs = [*self.installs, install]
        self.list_games()
        self.pick_game(self.installs.index(install))

    def leave_start(self):
        try:
            self.target = steps.resolve_target(self.folder.get())
            if inside_game(self.target, self.install):
                raise steps.SetupError(t("Bitte nicht in den Ordner des Spiels.", "Please not in the folder of the game."))
            self.folder.set(str(self.target))
            if self.install and self.manager == "none":
                steps.make_folder(self.target / steps.DROP)
        except steps.SetupError as error:
            self.hint(self.folder_hint, str(error), RED)
            return
        if not self.install:
            if messagebox.askyesno("A.R.C.H.I.E.", t(
                    "Ohne das Spiel kann das Setup die Mods nicht prüfen. Trotzdem weiter?",
                    "Without the game the setup cannot check the mods. Continue anyway?"), parent=self.root):
                self.ready, self.missing = [], []
                self.show("voice")
            return
        other = steps.shared_with_organizer(self.install, self.installs) if self.manager == "none" else None
        if other and not messagebox.askyesno("A.R.C.H.I.E.", t(
                f"Denselben Spielordner benutzt auch dein Mod Organizer:\n{other.mods.parent}\n\nMods, die das Setup hier "
                "ablegt, wirken auch dort und können deine Modliste stören. Auch wenn du das Spiel dort aktualisierst, passt die "
                "Modliste vielleicht nicht mehr. Trotzdem hier installieren?",
                f"Your Mod Organizer uses the same game folder:\n{other.mods.parent}\n\nMods the setup puts here "
                "show up there as well and can break your mod list. Updating the game there can break it too. "
                "Install here anyway?"),
                default="no", icon="warning", parent=self.root):
            return
        self.show("mods")

    # --- 2: the mods ------------------------------------------------------------
    def begin_mods(self):
        if self.manager == "none":
            self.mods_text.configure(text=t(
                "So geht es bei jeder Mod: „Seite öffnen“, dort bei der genannten Version auf „Manual download“ klicken, "
                "die ZIP-Datei in den Ordner „Mod-Downloads“ legen. Nicht entpacken. Die Liste hier aktualisiert sich von "
                "selbst. Für die Seiten brauchst du ein kostenloses Konto bei Nexus Mods.",
                "The same for each mod: \"Open page\", click \"Manual download\" at the version named here, put the ZIP file "
                "into the folder \"Mod-Downloads\". Do not extract it. This list updates by itself. "
                "The pages need a free account at Nexus Mods.") + (t(
                    " Ältere Versionen stehen dort unter „Old files“.", " Older versions are listed there under \"Old files\".")
                    if self.version == "2.5" else ""))
            self.drop_row.grid()
        else:
            name = dict(self.managers)[self.manager]
            self.mods_text.configure(text=t(
                f"Installiere und aktiviere mit {name}, was hier noch fehlt. Bei A.R.C.H.I.E. zeigt „Datei zeigen“ die "
                "Datei, die du dort hineinziehst. Die Liste aktualisiert sich von selbst.",
                f"Install and enable with {name} what is still missing here. For A.R.C.H.I.E., \"Show file\" marks the "
                "file to drag into it. This list updates by itself."))
            self.drop_row.grid_remove()
        for mark, head, text, button in self.rows.values():
            self.hint(mark, "…")
            self.hint(text, t("Wird geprüft …", "Checking …"))
            for widget in (mark, head, text, button):
                widget.grid()
        self.rows["redmod"][3].grid_remove()  # there is no page or file to show
        self.note = ""
        self.hint(self.mods_hint, "")
        self.go.configure(state="disabled")
        self.look_at = 0.0

    def look(self):
        """Checks beside the window what is there. Called often, does something only now and then."""
        if self.page != "mods" or self.looking or time.monotonic() < self.look_at:
            return
        self.looking = True
        seen = self.install, self.manager, self.edition.get(), self.target
        threading.Thread(target=self.look_now, args=seen, daemon=True).start()

    def look_now(self, install, manager, edition, target):
        try:
            result = self.examine(install, manager, edition, target)
        except Exception:  # noqa: BLE001 - the next look may work again
            self.log(traceback.format_exc())
            result = None

        def show():
            self.looking = False
            self.look_at = time.monotonic() + (LOOK_EVERY if manager == "none" else LOOK_EVERY_MANAGER)
            if result and self.page == "mods" and (install, manager, edition, target) == (
                    self.install, self.manager, self.edition.get(), self.target):
                self.show_mods(*result)
        self.events.put(show)

    def examine(self, install, manager, edition, target):
        """(rows {name: (mark, text, color, wants the button)}, downloads to install, missing names, other files)."""
        game = mods.game_version(install.game) if install.game else None
        record = mods.recorded(target, install.game) if install.game else {}
        downloads, others = mods.look_through(target / steps.DROP, self.seen_zips) if manager == "none" else ([], [])
        rows, ready, missing = {}, [], []
        runtime = mods.visual_cpp()
        if runtime is False:
            rows["cpp"] = ("!", t("Fehlt auf diesem PC. Der Knopf lädt es bei Microsoft. Beim Öffnen fragt Windows nach "
                                  "deiner Erlaubnis, das ist hier normal.",
                                  "Missing on this PC. The button downloads it from Microsoft. When you open it, Windows asks "
                                  "for your permission, which is normal here."), YELLOW, True)
            missing.append("Visual C++")
        for mod, required in mods.wanted(edition):
            state, version = mods.installed(mod, install, record)
            offered, download = mods.best(downloads, mod, game)
            need = t("Nötig: ", "Required: ") if required else t("Empfohlen: ", "Recommended: ")
            if state == mods.OK or (state == mods.UNKNOWN and offered != mods.OK):
                rows[mod.id] = ("✓", mods.describe(state, mod, version, game), GREEN, state != mods.OK)
            elif offered in (mods.OK, mods.UNKNOWN):
                rows[mod.id] = ("✓", t("liegt bereit und wird installiert", "is ready and will be installed")
                                + mods.shown(mod, download.version), CYAN, False)
                ready.append(download)
            else:
                text = mods.describe(state, mod, version, game)
                if offered == mods.WRONG:
                    text = t(f"in „Mod-Downloads“ liegt die falsche Version, gebraucht wird {mod.get[mods.rules_for(game)]}",
                             f"\"Mod-Downloads\" has the wrong version, needed is {mod.get[mods.rules_for(game)]}")
                rows[mod.id] = ("!" if required else "–", need + text, YELLOW if required else DIM, True)
                if required:
                    missing.append(mod.name)
        redmod = mods.redmod(install)
        if redmod is not None:
            rows["redmod"] = ("–", t("Installiert. A.R.C.H.I.E. braucht es nicht, du kannst es so lassen.",
                                     "Installed. A.R.C.H.I.E. does not need it, you can leave it as it is."), DIM, False
                              ) if redmod else ("✓", "", GREEN, False)
        own = steps.archie_zip(edition)
        newest = of_file(own.name, edition) if own else 0
        if manager == "none":
            rows["archie"] = ("✓", t("wird mit installiert", "will be installed too"), CYAN, False)
        elif mods.archie_mod(install) == (newest, edition):
            rows["archie"] = ("✓", t(f"installiert ({shown(newest)})", f"installed ({shown(newest)})"), GREEN, False)
        else:
            there = mods.archie_mod(install)
            rows["archie"] = ("!", (t("Eine andere Ausgabe ist installiert, bitte ersetzen: ",
                                      "Another edition is installed, please replace it: ") if there and there[1] != edition else
                                    t(f"Installiert ist {shown(there[0])}, bitte ersetzen: ",
                                      f"{shown(there[0])} is installed, please replace it: ") if there and there[0] else
                                    t("Bitte installieren: ", "Please install: ")) + (own.name if own else "?"), YELLOW, True)
            missing.append("A.R.C.H.I.E.")
        return rows, ready, missing, others

    def show_mods(self, rows, ready, missing, others):
        self.ready, self.missing = ready, missing
        for name, (mark, head, text, button) in self.rows.items():
            if name not in rows:
                for widget in (mark, head, text, button):
                    widget.grid_remove()
                continue
            sign, words, color, wanted = rows[name]
            self.hint(mark, sign, color)
            self.hint(text, words, color if color in (YELLOW, CYAN) else DIM)
            for widget in (mark, head, text):
                widget.grid()
            if name == "redmod":
                head.winfo_children()[0].configure(text="REDmod" if words else t("REDmod aus", "REDmod off"))
            if not words:
                text.grid_remove()
            button.grid() if wanted else button.grid_remove()
        lines = [self.note] if self.note else []
        if others:
            lines.append(t("Nicht erkannt: ", "Not recognised: ") + ", ".join(p.name for p in others[:3]) + t(
                ". Nimm auf der Mod-Seite die Hauptdatei als ZIP, nicht den Quellcode.",
                ". Take the main file as a ZIP from the mod's page, not the source code."))
        if self.manager == "none" and not missing:
            lines.append(t("Alles Nötige ist da. Danke an die Autoren: Auf ihren Seiten kannst du sie unterstützen.",
                           "Everything required is there. Thanks to the authors: you can support them on their pages."))
        self.hint(self.mods_hint, "\n".join(lines))
        self.go.configure(state="normal")

    def open_drop(self):
        with contextlib.suppress(OSError, AttributeError):
            (self.target / steps.DROP).mkdir(parents=True, exist_ok=True)
            os.startfile(self.target / steps.DROP)

    def fetch(self):
        """On request only: copies what fits from the browser's folder."""
        game = mods.game_version(self.install.game) if self.install.game else None
        wanted = [mod for mod, _ in mods.wanted(self.edition.get())]
        target = self.target / steps.DROP
        self.note = t("Suche in „Downloads“ …", "Looking in \"Downloads\" …")
        self.hint(self.mods_hint, self.note)

        def work():
            try:
                names = mods.fetch(downloads_folder(), target, wanted, game)
                note = (t("Übernommen: ", "Taken over: ") + ", ".join(names) if names else
                        t("In „Downloads“ liegt noch keine passende Datei.", "There is no matching file in \"Downloads\" yet."))
            except OSError as error:
                note = str(error)

            def show():
                self.note, self.look_at = note, 0.0
                self.hint(self.mods_hint, note)
            self.events.put(show)
        threading.Thread(target=work, daemon=True).start()

    def leave_mods(self):
        if self.missing and not messagebox.askyesno("A.R.C.H.I.E.", t(
                "Das fehlt noch:\n", "Still missing:\n") + "\n".join(self.missing) + t(
                "\n\nOhne das funktioniert A.R.C.H.I.E. im Spiel nicht richtig. Du kannst SETUP.bat danach nochmal starten. "
                "Trotzdem weiter?",
                "\n\nWithout this A.R.C.H.I.E. does not work properly in the game. You can run SETUP.bat again later. "
                "Continue anyway?"), default="no", parent=self.root):
            return
        self.show("voice")

    # --- 3: the voice -------------------------------------------------------------
    def paste_key(self):
        with contextlib.suppress(tk.TclError):  # nothing copied, or no text
            self.key.set(self.root.clipboard_get().strip())

    def key_changed(self):
        key = "".join(self.key.get().split())
        if key == self.checked[0] and key:
            return
        self.checked = (key, "")
        if key:
            self.hint(self.key_hint, t("Wird geprüft …", "Checking …"))
            self.root.after(500, lambda: key == self.checked[0] and threading.Thread(
                target=self.check_key, args=(key,), daemon=True).start())
        elif os.environ.get("GEMINI_API_KEY", "").strip():
            self.hint(self.key_hint, t("Schon in Windows hinterlegt, du brauchst hier nichts einzutragen.",
                                       "Already stored in Windows, you do not need to enter anything here."), GREEN)
        else:
            self.hint(self.key_hint, t(
                "„Schlüssel holen“ öffnet die Seite von Google: anmelden, Schlüssel erstellen, kopieren, hier einfügen. "
                "Deine Fragen und der Spielstand dazu gehen an Google, deine Stimme nicht.",
                "\"Get a key\" opens Google's page: sign in, create a key, copy it, paste it here. "
                "Your questions and the game state go to Google, your voice does not."))

    def check_key(self, key):
        state = key_state(key, self.config.get("gemini_model") or MODEL)

        def show():
            if key != self.checked[0]:
                return
            self.checked = (key, state)
            self.hint(self.key_hint, *{
                "ok": (t("Der Schlüssel funktioniert.", "The key works."), GREEN),
                "wrong": (t("Google nimmt diesen Schlüssel nicht an. Bitte nochmal kopieren.",
                            "Google does not accept this key. Please copy it again."), RED),
                "unknown": (t("Google antwortet gerade nicht. Der Schlüssel wird ungeprüft gespeichert.",
                              "Google does not answer right now. The key will be saved unchecked."), YELLOW)}[state])
        self.events.put(show)

    # --- installing -------------------------------------------------------
    def start(self):
        route = self.edition.get() == "route"
        key = "".join(self.key.get().split())
        if not route and self.checked == (key, "wrong"):
            self.hint(self.voice_status, t("Bitte zuerst den Gemini-Schlüssel korrigieren.",
                                           "Please correct the Gemini key first."), RED)
            return
        if not route and not key and not os.environ.get("GEMINI_API_KEY", "").strip() and not messagebox.askyesno(
                "A.R.C.H.I.E.", t("Ohne Gemini-Schlüssel kann A.R.C.H.I.E. nicht mit dir sprechen.\nTrotzdem schon installieren "
                                  "und den Schlüssel später eintragen?",
                                  "Without a Gemini key A.R.C.H.I.E. cannot talk to you.\nInstall anyway and add the key later?"),
                parent=self.root):
            return
        if steps.archie_is_running():
            self.hint(self.voice_status, t("A.R.C.H.I.E. läuft gerade. Bitte zuerst das Spiel und sein Fenster schließen.",
                                           "A.R.C.H.I.E. is running. Please close the game and his window first."), RED)
            return
        changes = {"edition": self.edition.get(), "use_mic": not route or self.ask_by_voice.get(),
                   "mic_device": self.mics[self.mic_box.current()]}
        if route:
            changes["completionist"] = "only"
        elif self.config.get("edition") == "route":
            changes["completionist"] = "off"
        if key or self.config.get("gemini_api_key"):
            changes["gemini_api_key"] = key
        if self.install:
            changes.update(event_files=self.install.event_files(),
                           deepbide_search=[str(r) for r in self.install.roots])
        game = self.install.game if self.install and self.manager == "none" else None
        self.again = lambda: self.begin(lambda runner: self.work(self.target, changes, runner, game, list(self.ready)))
        self.again()

    def begin(self, work):
        self.busy = True
        self.show("work")
        self.go.configure(state="disabled", text=t("Bitte warten …", "Please wait …"))
        self.log_button.grid_forget()
        self.runner = steps.Runner(self.log)
        threading.Thread(target=self.guarded, args=(work, self.runner), daemon=True).start()

    def guarded(self, work, runner):
        """Runs beside the window. Everything visible goes through self.events."""
        try:
            self.log_path.parent.mkdir(parents=True, exist_ok=True)
            self.log_path.write_text(f"A.R.C.H.I.E. {VERSION} Setup {datetime.now():%Y-%m-%d %H:%M}\n{self.target}\n", encoding="utf-8")
            work(runner)
        except steps.SetupError as error:
            message = str(error)
            self.log(message)
            if error.__cause__:
                self.log("".join(traceback.format_exception(error.__cause__)))
            self.events.put(lambda: self.failed(message))
        except Exception as error:  # noqa: BLE001
            message = t("Unerwarteter Fehler: ", "Unexpected error: ") + str(error)
            self.log(traceback.format_exc())
            self.events.put(lambda: self.failed(message))

    def work(self, target, changes, runner, game, downloads):
        def step(text, start, share):
            self.events.put(lambda: self.progress(text, start))
            return lambda part: self.events.put(lambda: self.progress(text, start + share * part))

        step(t("Dateien werden kopiert …", "Copying files …"), 0, 0)
        steps.make_folder(target)
        steps.copy_program(target)
        steps.save_config(target, changes)
        if game:
            step(t("Mods werden ins Spiel gelegt …", "Putting the mods into the game …"), 0.02, 0)
            steps.install_mods(target, game, downloads, changes["edition"], self.log)
            steps.keep_checklist_choice(game)
        step(t("Umgebung wird vorbereitet …", "Preparing the environment …"), 0.04, 0)
        steps.make_environment(target, runner.run)
        text = t("Programmteile werden heruntergeladen …", "Downloading components …")
        steps.install_packages(target, steps.TORCH, steps.TORCH_SIZE, runner.run, step(text, 0.08, 0.32))
        steps.install_packages(target, ["-r", "requirements.txt"], steps.OTHERS_SIZE, runner.run, step(text, 0.40, 0.40))
        steps.remember(target)
        deepbide = self.switch_on_deepbide(changes)
        text = t("Stimme und Spracherkennung werden geladen, beim ersten Mal rund 900 MB. Danach begrüßt dich A.R.C.H.I.E. …",
                 "Loading voice and speech recognition, about 900 MB the first time. Then A.R.C.H.I.E. greets you …") \
            if changes["use_mic"] else t("Stimme wird geladen. Danach begrüßt sie dich …", "Loading the voice. Then it greets you …")
        self.events.put(lambda: self.progress(text, 0.8, moving=True))
        spoke = runner.run([steps.venv_python(target), "setup_wizard.py", "--first-words"], target) == 0
        rows = self.examine(self.install, self.manager, changes["edition"], target) if self.install else ({}, [], [], [])
        self.events.put(lambda: self.done(target, spoke, deepbide, rows[2]))

    def switch_on_deepbide(self, changes):
        from deepbide_setup import setup
        output = io.StringIO()
        try:
            with contextlib.redirect_stdout(output):
                ready = setup(changes.get("deepbide_search") or self.config.get("deepbide_search") or [],
                              self.config.get("telemetry_port") or PORT) == 0
        except (OSError, ValueError) as error:
            output.write(str(error))
            ready = False
        self.log(output.getvalue())
        return ready

    def progress(self, text, value, moving=False):
        self.say(text)
        self.bar.stop()
        self.bar.configure(mode="indeterminate" if moving else "determinate", value=0 if moving else value)
        if moving:
            self.bar.start(15)

    def unlock(self):
        self.busy = False
        self.bar.stop()
        self.bar.configure(mode="determinate")
        self.go.configure(state="normal")

    def failed(self, message):
        self.unlock()
        self.bar.configure(value=0)
        self.offer_log()
        self.back.grid()
        self.go.configure(text=t("Nochmal versuchen", "Try again"))
        self.say(message, RED)

    def done(self, target, spoke, deepbide, missing):
        from hotkeys import label
        self.unlock()
        self.finished = True
        self.bar.configure(value=1)
        self.go.configure(text=t("Schließen", "Close"))
        config = steps.read_config(target)
        talk, following = label(config.get("key_talk") or "NUMPAD0"), label(config.get("key_next") or "NUMPADPLUS")
        route = config.get("edition") == "route"
        if route:
            lines = [t(f"Fertig! Starte einfach das Spiel, die Route startet mit. {following} nennt dir den nächsten Schritt.",
                       f"Done! Just start the game, the route starts with it. {following} tells you the next step.")]
        else:
            lines = [t(f"Fertig! Starte einfach das Spiel, A.R.C.H.I.E. startet mit. Er erwacht nach dem Auftrag "
                       f"„Playing for Time“. Zum Sprechen {talk} halten.",
                       f"Done! Just start the game, A.R.C.H.I.E. starts with it. He wakes up after the job "
                       f"\"Playing for Time\". Hold {talk} to talk.")]
        trouble = []
        if not route and not config.get("gemini_api_key") and not os.environ.get("GEMINI_API_KEY", "").strip():
            trouble.append(t("Es fehlt noch der Gemini-Schlüssel.", "The Gemini key is still missing."))
        if missing:
            trouble.append(t("Das fehlt noch: ", "Still missing: ") + ", ".join(missing) + ".")
        elif not deepbide and not route:
            trouble.append(t("DeepBide ließ sich nicht einschalten, der Grund steht im Protokoll.",
                             "DeepBide could not be switched on, the reason is in the log."))
        if not spoke:
            trouble.append(t("Die Stimme hat nicht geklappt, der Grund steht im Protokoll.",
                             "The voice did not work, the reason is in the log."))
        if trouble:
            lines = [t("Fast fertig.", "Almost done."), *trouble,
                     t("Danach SETUP.bat nochmal starten.", "Then run SETUP.bat again.")]
            self.offer_log()
        elif target != steps.HERE and target not in steps.HERE.parents:
            lines.append(t(f"Den heruntergeladenen Ordner kannst du jetzt löschen. Zum Ändern oder Entfernen: SETUP.bat in {target}",
                           f"You can delete the downloaded folder now. To change or remove him: SETUP.bat in {target}"))
        self.say("\n".join(lines), YELLOW if trouble else GREEN)

    # --- removing -----------------------------------------------------------
    def begin_remove(self):
        self.target = Path(self.folder.get())
        text = t(f"Entfernt wird A.R.C.H.I.E. aus diesem Ordner:\n{self.target}",
                 f"A.R.C.H.I.E. will be removed from this folder:\n{self.target}")
        games = [str(game) for game, entries in uninstall.games_with_mods(self.target) if "archie" in entries]
        text += t("\nSeine Mod wird aus dem Spiel entfernt.", "\nHis mod will be removed from the game.") if games else t(
            "\nSeine Mod hat das Setup nicht selbst ins Spiel gelegt. Entferne sie bitte in deinem Mod-Manager.",
            "\nThe setup did not put his mod into the game itself. Please remove it in your mod manager.")
        self.remove_text.configure(text=text + t("\nPython und Visual C++ bleiben, andere Programme können sie brauchen.",
                                                 "\nPython and Visual C++ stay, other programs may need them."))
        others = uninstall.others(self.target)
        for name, words in (
                ("personal", t("Auch dein Gemini-Schlüssel bleibt dann in config.json gespeichert.",
                               "Your Gemini key then stays stored in config.json as well.")),
                ("models", t("Macht rund 1 GB frei.", "Frees about 1 GB.")),
                ("others", t("Nur ankreuzen, wenn du keine anderen Mods benutzt: ",
                             "Tick this only if you do not use any other mods: ") + ", ".join(others))):
            self.hint(self.remove_hints[name][1], words)
        for widget in self.remove_hints["others"]:
            widget.grid() if others else widget.grid_remove()
        if not others:
            self.with_others.set(False)

    def start_removal(self):
        if steps.archie_is_running():
            messagebox.showinfo("A.R.C.H.I.E.", t("A.R.C.H.I.E. läuft gerade. Bitte zuerst das Spiel und sein Fenster schließen.",
                                                 "A.R.C.H.I.E. is running. Please close the game and his window first."),
                                parent=self.root)
            return
        wanted = self.keep_personal.get(), self.with_others.get(), self.with_models.get()
        if not messagebox.askyesno("A.R.C.H.I.E.", t("A.R.C.H.I.E. jetzt entfernen?", "Remove A.R.C.H.I.E. now?") + (
                "" if wanted[0] else t("\nTagebuch und Einstellungen gehen dabei verloren.",
                                       "\nHis diary and your settings will be lost.")), default="no", parent=self.root):
            return
        self.again = lambda: self.begin(lambda runner: self.removal(*wanted))
        self.again()

    def removal(self, keep_personal, with_others, with_models):
        self.events.put(lambda: self.progress(t("A.R.C.H.I.E. wird entfernt …", "Removing A.R.C.H.I.E. …"), 0, moving=True))
        left, kept = uninstall.remove(self.target, keep_personal, with_others, with_models, self.log)
        if left:
            raise steps.SetupError(t("Diese Dateien ließen sich nicht löschen, vielleicht läuft das Spiel noch:\n",
                                     "These files could not be deleted, perhaps the game is still running:\n")
                                   + "\n".join(map(str, left[:4])))
        self.events.put(lambda: self.removed(kept))

    def removed(self, kept):
        self.unlock()
        self.finished = True
        self.bar.configure(value=1)
        self.go.configure(text=t("Schließen", "Close"))
        lines = [t("A.R.C.H.I.E. ist entfernt.", "A.R.C.H.I.E. is removed.")]
        if kept:
            lines.append(t(f"Geblieben sind in {self.target}: ", f"Still in {self.target}: ") + ", ".join(kept[:6]))
        self.say("\n".join(lines), GREEN)

    # --- the rest ---------------------------------------------------------
    def say(self, text, color=TEXT):
        self.status.configure(text=text, foreground=color)

    def log(self, text):
        with contextlib.suppress(OSError), open(self.log_path, "a", encoding="utf-8") as file:
            file.write(f"{text}\n")

    def open_log(self):
        with contextlib.suppress(OSError, AttributeError):
            os.startfile(self.log_path)

    def offer_log(self):
        self.log_button.grid(row=0, column=1, padx=(self.px(8), 0))

    def show_mod(self):
        """The file for the mod manager, selected in the Explorer."""
        own = steps.archie_zip(self.edition.get())
        if own:
            with contextlib.suppress(OSError):
                subprocess.Popen(f'explorer /select,"{own}"')

    def open_manual(self):
        with contextlib.suppress(OSError):
            subprocess.Popen(["notepad.exe", str(steps.HERE / t("ANLEITUNG.md", "README.md"))])

    def poll(self):
        while True:
            try:
                self.events.get_nowait()()
            except queue.Empty:
                break
        self.look()
        self.root.after(50, self.poll)

    def close(self):
        if self.busy:
            if not messagebox.askyesno("A.R.C.H.I.E.", t("Das Setup arbeitet noch. Wirklich abbrechen?",
                                                         "The setup is still working. Really cancel?"),
                                       parent=self.root):
                return
            self.runner.stop()
        self.root.destroy()


def downloads_folder():
    """Where the browser saves, also if the user has moved that folder."""
    moved = find_game._registry("HKEY_CURRENT_USER", r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders",
                                "{374DE290-123F-4565-9164-39C4925E467B}")
    return Path(os.path.expandvars(moved)) if moved else Path.home() / "Downloads"


def inside_game(folder, install):
    return bool(install and install.game and (folder == install.game or install.game in folder.parents))


def main():
    with contextlib.suppress(AttributeError, OSError):
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)  # sharp text on scaled displays
    root = tk.Tk()
    Window(root)
    root.update()
    if len(sys.argv) > 1:  # tells setup.ps1 that the window is there
        Path(sys.argv[1]).write_text("ok")
    root.lift()
    root.focus_force()
    root.mainloop()


if __name__ == "__main__":
    main()
