"""Every text on A.R.C.H.I.E.'s page in Mod Settings: key -> (English, German). The .reds name only the keys,
the game looks them up in its interface language. Built by menu.sh into ArchieMenu.archive, checked by tests/menu.py."""

PREFIX = "Archie-Menu-"  # without it a word like "Off" would be translated in other mods' menus too

TEXTS = {
    # headings
    "Keys": ("Keys", "Tasten"),
    "Voice": ("Voice", "Stimme"),
    "Comments": ("Comments", "Kommentare"),
    "Unlock": ("Unlock from the start", "Von Anfang an freischalten"),
    "Completionist": ("Completionist", "Completionist"),

    # values
    "Off": ("Off", "Aus"),
    "Rare": ("Rarely", "Selten"),
    "Normal": ("Normal", "Normal"),
    "Always": ("Always", "Immer"),
    "Together": ("Together with A.R.C.H.I.E.", "Zusammen mit A.R.C.H.I.E."),
    "Only": ("Only the route", "Nur die Route"),
    "ByKey": ("With the key", "Mit der Taste"),

    # keys
    "Talk": ("Talk (hold)", "Sprechen (halten)"),
    "Talk-Info": (
        "Hold this key while you speak to A.R.C.H.I.E. Keyboard or mouse only, no gamepad.",
        "Halte diese Taste, während du mit A.R.C.H.I.E. sprichst. Nur Tastatur oder Maus, kein Gamepad."),
    "Stop": ("Stop the answer", "Antwort abbrechen"),
    "Stop-Info": (
        "A.R.C.H.I.E. stops talking. Keyboard or mouse only, no gamepad.",
        "A.R.C.H.I.E. hört auf zu reden. Nur Tastatur oder Maus, kein Gamepad."),
    "Pause": ("Pause / continue", "Pause / weiter"),
    "Pause-Info": (
        "Pauses A.R.C.H.I.E.'s voice, press again to continue. Keyboard or mouse only, no gamepad.",
        "Hält A.R.C.H.I.E.s Stimme an, noch einmal drücken lässt ihn weiterreden. Nur Tastatur oder Maus, kein Gamepad."),
    "Next": ("Completionist: next step", "Completionist: nächster Schritt"),
    "Next-Info": (
        "Tells you the next step of the route, in a conversation which answer to choose. No microphone needed. "
        "Works only if \"Route for completionists\" is on. Keyboard or mouse only, no gamepad.",
        "Nennt dir den nächsten Schritt der Route, in einem Gespräch die passende Antwort. Ein Mikrofon ist nicht nötig. "
        "Geht nur, wenn \"Route für Completionists\" an ist. Nur Tastatur oder Maus, kein Gamepad."),
    "Next-Info-Route": (  # the edition with nothing but the route has no such switch
        "Tells you the next step of the route, in a conversation which answer to choose. No microphone needed. "
        "Keyboard or mouse only, no gamepad.",
        "Nennt dir den nächsten Schritt der Route, in einem Gespräch die passende Antwort. Ein Mikrofon ist nicht nötig. "
        "Nur Tastatur oder Maus, kein Gamepad."),
    "Shard": ("Last shard", "Letzter Splitter"),
    "Shard-Info": (
        "A.R.C.H.I.E. sums up the last shard you opened, also after you closed it. Press again and he reads all of it aloud. "
        "Shards you open while he is still talking about one are added. If he has just offered you his thoughts on Johnny, the key gets you those. "
        "\"Stop the answer\" ends it all. "
        "Keyboard or mouse only, no gamepad.",
        "A.R.C.H.I.E. fasst den zuletzt geöffneten Splitter zusammen, auch wenn du ihn schon geschlossen hast. Noch einmal "
        "drücken, und er liest ihn ganz vor. Öffnest du weitere, während er noch über einen spricht, hängt er sie an. "
        "Hat er dir gerade seine Gedanken zu Johnny angeboten, bekommst du mit der Taste diese. "
        "\"Antwort abbrechen\" beendet alles. Nur Tastatur oder Maus, kein Gamepad."),
    "OpenList": ("Checklist in the browser", "Checkliste im Browser"),
    "OpenList-Info": (
        "Opens the checklist in your browser. Works only if \"Checklist\" is on. Keyboard or mouse only, no gamepad.",
        "Öffnet die Checkliste in deinem Browser. Geht nur, wenn \"Checkliste\" an ist. Nur Tastatur oder Maus, kein Gamepad."),

    # voice
    "Volume": ("Volume (%)", "Lautstärke (%)"),
    "Volume-Info": (
        "Volume of A.R.C.H.I.E.'s voice, 100 = as recorded.",
        "Lautstärke von A.R.C.H.I.E.s Stimme, 100 = wie aufgenommen."),

    # comments
    "Enabled": ("Comments on his own", "Kommentare von sich aus"),
    "Enabled-Info": (
        "Off: no comments, no reports and no health warning.",
        "Aus: keine Kommentare, keine Berichte und keine Gesundheitswarnung."),
    "Gap": ("Pause between comments (s)", "Pause zwischen Kommentaren (s)"),
    "Gap-Info": (
        "At least this many seconds between two comments. Reports, finished jobs and the health warning do not wait.",
        "Mindestens so viele Sekunden zwischen zwei Kommentaren. Berichte, erledigte Aufträge und die Gesundheitswarnung warten nicht."),
    "Health": ("Low health warning", "Warnung bei wenig Gesundheit"),
    "Health-Info": (
        "When your health drops below 50 % in a fight. He warns again only after you have healed. "
        "Normal: at most every 30 seconds. Rarely: at most every 2 minutes.",
        "Wenn deine Gesundheit im Kampf unter 50 % fällt. Er warnt erst wieder, nachdem du dich geheilt hast. "
        "Normal: höchstens alle 30 Sekunden. Selten: höchstens alle 2 Minuten."),
    "Fights": ("Fights", "Kämpfe"),
    "Fights-Info": (
        "A report after fights and silent takedowns with 6 or more opponents. Normal and Always: every one of them. "
        "Rarely: at most every 5 minutes. A race always gets its report, unless this is off.",
        "Ein Bericht nach Kämpfen und lautlosen Ausschaltungen mit mindestens 6 Gegnern. Normal und Immer: nach jedem davon. "
        "Selten: höchstens alle 5 Minuten. Nach einem Rennen berichtet er immer, außer hier steht \"Aus\"."),
    "Jobs": ("Jobs", "Aufträge"),
    "Jobs-Info": (
        "When you finish or fail a job or finish an NCPD scanner job. "
        "Normal: each of these at most every 2 minutes. Rarely: at most every 10 minutes.",
        "Wenn du einen Auftrag abschließt, er scheitert oder du einen NCPD-Scanner-Auftrag erledigst. "
        "Normal: jedes davon höchstens alle 2 Minuten. Selten: höchstens alle 10 Minuten."),
    "Finds": ("Special finds", "Besondere Funde"),
    "Finds-Info": (
        "When something one of a kind is near the objective of your job. "
        "Normal: at most every 2 minutes. Rarely: at most every 10 minutes.",
        "Wenn in der Nähe deines Auftragsziels etwas Einzigartiges ist. "
        "Normal: höchstens alle 2 Minuten. Selten: höchstens alle 10 Minuten."),
    "Words": ("Advice for conversations", "Rat für Gespräche"),
    "Words-Info": (
        "On: he tells you, without spoilers, when you had better mind your answers in a job. Off: you play blind.",
        "An: Er sagt dir ohne Spoiler, wann du in einem Auftrag auf deine Antworten achten solltest. Aus: Du spielst blind."),
    "Johnny": ("Thoughts on Johnny", "Gedanken zu Johnny"),
    "Johnny-Info": (
        "After a real conversation between you and Johnny he lets you know that he has thoughts on it. Ask him, or press the key "
        "\"Last shard\", and he tells you. Only once he has learned to hear Johnny, in Tapeworm.",
        "Nach einem richtigen Gespräch zwischen dir und Johnny sagt er dir, dass er sich Gedanken gemacht hat. Frag ihn oder drück die "
        "Taste \"Letzter Splitter\", dann erzählt er sie dir. Erst wenn er gelernt hat, Johnny zu hören, im Auftrag \"Tapeworm\"."),
    "Districts": ("Districts", "Stadtteile"),
    "Districts-Info": (
        "On: the first time you enter one of the large districts, he tells you something about it. Once for each district. "
        "Ask him, and he tells you about any part of the city, whether this is on or off.",
        "An: Wenn du einen der großen Stadtteile zum ersten Mal betrittst, erzählt er dir etwas darüber. Einmal für jeden Stadtteil. "
        "Fragst du ihn, erzählt er dir von jedem Teil der Stadt, egal ob hier \"An\" oder \"Aus\" steht."),
    "Vehicles": ("Your vehicles", "Deine Fahrzeuge"),
    "Vehicles-Info": (
        "On: the first time you drive one of your own vehicles, he tells you something about it. Once for each vehicle. "
        "Ask him, and he tells you about it again, whether this is on or off.",
        "An: Wenn du eines deiner eigenen Fahrzeuge zum ersten Mal fährst, erzählt er dir etwas darüber. Einmal für jedes Fahrzeug. "
        "Fragst du ihn, erzählt er es dir wieder, egal ob hier \"An\" oder \"Aus\" steht."),

    # unlock from the start
    "Story": ("Story Progress", "Story-Fortschritt"),
    "Story-Info": (
        "Off: A.R.C.H.I.E. wakes up after the main job Playing for Time, at the end of his quest The Sound of Silence. "
        "On: he is awake from the very beginning.",
        "Aus: A.R.C.H.I.E. erwacht nach dem Hauptauftrag \"Playing for Time\", am Ende seiner Quest \"The Sound of Silence\". "
        "An: Er ist von Anfang an wach."),
    "Tech": ("Tech Progress", "Technik-Fortschritt"),
    "Tech-Info": (
        "Off: his functions grow with the tier of your operating system. On: all functions at once.",
        "Aus: Seine Funktionen wachsen mit der Stufe deines Betriebssystems. An: alle Funktionen sofort."),
    "Memories": ("Memories", "Erinnerungen"),
    "Memories-Info": (
        "Off: his memories come back with the main jobs. On: he remembers everything at once. Contains spoilers.",
        "Aus: Seine Erinnerungen kommen mit den Hauptaufträgen zurück. An: Er erinnert sich sofort an alles. Enthält Spoiler."),

    # completionist
    "Route": ("Route for completionists", "Route für Completionists"),
    "Route-Info": (
        "Contains spoilers. Press the key \"Completionist: next step\", or hold the talk key and say \"Completionist\". "
        "\"Only the route\" switches off everything else about A.R.C.H.I.E., then neither a Gemini key nor a microphone is needed.",
        "Enthält Spoiler. Drück die Taste \"Completionist: nächster Schritt\" oder halte die Sprechtaste und sag \"Completionist\". "
        "\"Nur die Route\" schaltet alles andere von A.R.C.H.I.E. ab, dann brauchst du weder einen Gemini-Schlüssel noch ein Mikrofon."),
    "List": ("Checklist", "Checkliste"),
    "List-Info": (
        "Contains spoilers. A page in your browser with every job, gig and scanner, read from your newest save. After each save it "
        "updates by itself. Open it with the key \"Checklist in the browser\". It needs no internet and changes nothing in your saves.",
        "Enthält Spoiler. Eine Seite in deinem Browser mit allen Aufträgen, Gigs und Scannern, gelesen aus deinem neuesten Spielstand. Nach jedem "
        "Speichern erneuert sie sich von selbst. Öffne sie mit der Taste \"Checkliste im Browser\". Sie braucht kein Internet und ändert nichts an deinen Spielständen."),
}
