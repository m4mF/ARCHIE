# A.R.C.H.I.E. 0.81a (nur CPU)

**[WIP] Frühe Alpha für Tester. Diese Anleitung enthält Spoiler zu seiner Geschichte und zum Spiel.**

- **Gehirn:** Gemini Flash-Lite in der Cloud, Antwort kommt gestreamt.
- **Stimme:** Pocket TTS auf 2 CPU-Kernen, Satz für Satz, mit Funk-/Metall-Effekt.
- **Ohr:** Parakeet v3 auf der CPU, Push-to-Talk. Versteht auch Akzent und Dialekt. Ersatz, falls es nicht lädt: faster-whisper (base).
- **Grafikkarte:** wird nicht benutzt. Der Prozess läuft mit niedriger Priorität.
- **Sprache:** Du darfst Deutsch oder Englisch reden, A.R.C.H.I.E. antwortet immer Englisch.

## 1. Einrichten

**Speicherplatz:** 3 GB frei halten. Etwa 1,2 GB belegt A.R.C.H.I.E.s Ordner, dazu kommt rund 1 GB für Stimme und Spracherkennung unter `.cache\huggingface` in deinem Benutzerordner.

Du brauchst keine Erfahrung mit Mods und keine Administratorrechte. Nur wenn Visual C++ von Microsoft fehlt, fragt Windows bei dessen Installation nach deiner Erlaubnis.

1. Den Download irgendwo entpacken und `SETUP.bat` doppelklicken. Fehlt Python, bietet es die Installation an. Dann öffnet sich ein Fenster.
2. **Schritt 1:** A.R.C.H.I.E. komplett oder nur die Route für Completionists wählen. Das Spiel findet das Setup selbst und erkennt, ob es Version 2.5 oder 2.51 ist. Als festen Ordner schlägt es `C:\Games\ARCHIE` vor.
3. **Schritt 2:** Eine Checkliste zeigt, welche Mods fehlen. Für jede: „Seite öffnen“, dort „Manual download“, dann die ZIP-Datei in den Ordner „Mod-Downloads“ legen (dafür gibt es einen Knopf). Nicht entpacken. Die Liste aktualisiert sich von selbst, und was du schon hast, ist abgehakt. Für die Seiten brauchst du ein kostenloses Konto bei Nexus Mods.
4. **Schritt 3:** „Schlüssel holen“ anklicken und den kostenlosen Gemini-Schlüssel einfügen (für die Route nicht nötig), Mikrofon wählen, dann „Installieren“. Das Setup legt die Mods ins Spiel und lädt die Stimme. Wenn A.R.C.H.I.E. dich begrüßt, kannst du den Download löschen.
5. Spiel starten. A.R.C.H.I.E. startet mit.

| Mod | Spiel 2.51 | Spiel 2.5 | |
|---|---|---|---|
| RED4ext | 1.32.3 | 1.31.1 | nötig |
| redscript | 0.5.32 | 0.5.32 | nötig |
| Cyber Engine Tweaks | 1.40.0 (mindestens 1.39.2) | 1.38.1 | nötig |
| DeepBide-RedSocket | 0.5.3 | 0.5.2 | nötig |
| DeepBide-Telemetry | 2.0.0 | 1.2.0 | nötig |
| ArchiveXL | 1.29.5 | 1.28.13 | empfohlen, für seine Quests und Handy-Nachrichten |
| Mod Settings | 0.2.39 | 0.2.38 | empfohlen, für die Einstellungen im Spiel |

**Mit Vortex oder Mod Organizer 2** prüft das Setup nur und installiert keine Mods. Es schaltet lediglich DeepBide-Telemetry ein, das ab Werk aus ist. Was fehlt, installierst du im Mod-Manager, auch seine eigene Mod `Archie_v0.81a.zip` („Datei zeigen“ markiert sie). Steht noch eine ältere im Mod-Manager, zum Beispiel `ARCHIE_CYBERVISION_MO2`, dort entfernen. Bei Mod Organizer zählt, was im gewählten Profil eingeschaltet ist.

**REDmod**, der kostenlose DLC, wird nicht gebraucht. Ist er aus, lass ihn aus. Ist er an, kann er an bleiben: Laut der Mod-Seite von redscript vertragen sich beide, sobald RED4ext installiert ist. A.R.C.H.I.E. zusammen mit REDmod ist noch nicht getestet.

**CyberVision** bleibt auf Spielversion 2.5. Die Versionen für 2.51 dürfen dort nicht hinein. Benutzt CyberVision deinen normalen Spielordner aus Steam, dann aktualisiere das Spiel dort nicht, sonst passt die Modliste nicht mehr. Das Setup warnt, wenn ein Mod Organizer denselben Spielordner benutzt.

**Nur für Completionists:** ohne Gemini-Schlüssel und ohne KI-Dienst. Im Spielmenü stehen dann nur Tasten, Lautstärke und Checkliste. Zum Wechseln `SETUP.bat` nochmal starten. Bei einem Spielstand, in dem seine Quests schon laufen, besser die komplette Ausgabe behalten und im Spielmenü „Only the route“ wählen.

**Den Ordner, in den du installiert hast, behalten.** A.R.C.H.I.E. läuft daraus. Wer ihn löscht, löscht auch ihn, sein Tagebuch und die Einstellungen.

`SETUP.bat` erledigt den Rest:

- **Python:** Fehlt es, fragt das Setup nach und installiert Python 3.13 von python.org, nur für dich und neben anderen Versionen.
- **Spielordner:** Steam, GOG, Epic und Mod Organizer findet es selbst. Findet es nichts oder das Falsche, wählst du den Ordner über „Ändern“.
- **Gemini-Schlüssel:** „Schlüssel holen“ öffnet die Seite von Google, du fügst den Schlüssel ein, es prüft ihn. Er steht danach nur auf deinem PC in `config.json`. Diese Datei nie weitergeben, keine Abrechnung aktivieren. Wer lieber die Umgebungsvariable `GEMINI_API_KEY` nutzt, kann das weiter tun, sie hat Vorrang.
- **Mikrofon:** aus einer Liste wählen, voreingestellt ist das von Windows.
- **DeepBide:** wird eingeschaltet, falls installiert.
- **Stimme:** wird geladen, am Ende begrüßt er dich. Ein Hugging-Face-Konto brauchst du nicht.

Du kannst `SETUP.bat` jederzeit nochmal starten, zum Beispiel wenn du DeepBide später installierst. Was schon eingestellt ist und funktioniert, bleibt, wie es ist. Schlüssel, Mikrofon und Spielordner kannst du dabei auch ändern.

**Deinstallieren:** `SETUP.bat` in A.R.C.H.I.E.s Ordner starten und auf „Deinstallieren“ klicken. Du wählst, ob Tagebuch und Einstellungen bleiben. Die anderen Mods bleiben, wenn du sie nicht ankreuzt. Mit Mod-Manager entfernst du seine Mod dort. Ob ein Spielstand mit seinen Quests ohne ihn sauber lädt, ist noch nicht getestet, also einen Spielstand von vorher behalten.

Öffnet sich das Fenster nicht, nimm `SETUP_CONSOLE.bat` im Ordner `files`. Das fragt dasselbe als Text. Das Protokoll des Fensters liegt in `%LOCALAPPDATA%\ARCHIE\setup.log`.

**Aktualisieren:** `SETUP.bat` aus dem neuen Download starten und auf „Aktualisieren“ klicken. Einstellungen und Tagebuch bleiben. Selbst geänderte Dateien, zum Beispiel Erinnerungen, sichert es vorher im Ordner `backup`.

**Ordner später verschoben?** `SETUP.bat` am neuen Platz einmal starten. Die Einstellungen bleiben, und das Spiel findet ihn wieder.

Er antwortet im Spiel erst nach dem Relic-Neustart (Auftrag „Playing for Time“).

## 2. Testen

```powershell
.\START_ARCHIE_CORE.bat --say "Good evening, Sir. Systems are nominal."
.\START_ARCHIE_CORE.bat --list-devices
.\START_ARCHIE_CORE.bat
```

Im laufenden Betrieb:

| Taste | Funktion |
|---|---|
| Num 0 (NUMPAD0) halten | Sprechen (loslassen = Frage abschicken, unterbricht laufende Antwort) |
| Num-Komma (NUMPADDOT) | Antwort abbrechen |
| Pause-Taste (Pause/Untbr) | Pause / weiter |
| Num * (NUMPADSTAR) | Checkliste im Browser (nur wenn eingeschaltet, siehe unten) |
| Num - (NUMPADMINUS) | Letzter Splitter: Zusammenfassung, noch einmal drücken = ganz vorlesen (aufhören: Num-Komma) |

**Voicemeeter:** Wenn dein Mikro über einen Voicemeeter-Macro-Button nur beim Drücken auf B2 geht (z. B. „Talk to B2“ auf Numpad 0), muss `key_talk` dieselbe Taste sein. Sonst nimmt der Core Stille auf. Im Macro-Button **„Exclusive Key“ ausschalten**, sonst schluckt Voicemeeter die Taste und der Core sieht sie nie.

### Tasten ändern

Das Setup fragt nicht nach Tasten, es gelten die aus der Tabelle oben.

**Im Spiel** geht es mit der Mod Mod Settings (freiwillig, braucht ArchiveXL): Mod Settings > A.R.C.H.I.E. > Tasten, Taste wählen, übernehmen. Braucht die A.R.C.H.I.E.-Mod ab v9.

**Ohne diese Mod** oder für Kombinationen: `KEYS.bat` doppelklicken und die gewünschte Taste drücken. Es fragt nacheinander nach Sprechen, Abbrechen, Pause, dem nächsten Schritt für Completionists, dem letzten Splitter und der Checkliste. Maustasten und Kombinationen (z. B. Alt Gr + P) gehen auch, Esc lässt eine Taste, wie sie ist. Die Änderung gilt sofort, auch bei laufendem Spiel. Doppelte Belegungen lehnt es ab, bei F5/F9 (Schnellspeichern/-laden) und typischen Spieltasten weist es darauf hin.

- Im Spielmenü geht nur eine einzelne Taste je Funktion, keine Kombination und keine Gamepad-Taste.
- Es gilt, was du zuletzt geändert hast. Das Spielmenü zeigt aber nicht an, was du mit `KEYS.bat` gewählt hast.
- Nach einer Änderung der Sprechtaste auch den Voicemeeter-Macro-Button umstellen, falls du einen benutzt.

In `config.json` stehen die Tasten unter `key_talk`, `key_stop`, `key_pause`, `key_next`, `key_shard` und `key_checklist`. Num 0 und Num-Komma funktionieren auch bei ausgeschaltetem NumLock.

`--no-mic` startet ohne Mikrofon, nur für Tests.

## Automatisch mit dem Spiel starten

Ab Mod 0.07a startet A.R.C.H.I.E. von selbst, sobald Cyberpunk mit aktiver Mod startet, und beendet sich mit dem Spiel.

1. `SETUP.bat` merkt sich diesen Ordner in `%LOCALAPPDATA%\ARCHIE\core-path.txt`. Nach einem Umzug des Ordners `SETUP.bat` dort nochmal starten.
2. `Archie_v0.81a.zip` in Mod Organizer installieren und das Spiel wie immer starten. RED4ext muss aktiv sein.

- Das Fenster öffnet sich minimiert in der Taskleiste. Läuft A.R.C.H.I.E. schon, startet kein zweiter. Von Hand gestartet bleibt er nach dem Spiel offen.
- Fehlt A.R.C.H.I.E. oder scheitert sein Start, läuft das Spiel normal weiter. Der Grund steht in `%LOCALAPPDATA%\ARCHIE\launcher.log`.
- Abschalten: in `config.json` `"start_with_game": false` eintragen und ihn einmal von Hand starten, oder die Mod deaktivieren. In den Windows-Autostart wird nichts eingetragen.
- Technik: ein kleines RED4ext-Plugin (`ArchieLauncher.dll`, Quelltext in `launcher-quelltext`), das nur diese eine `.bat` startet.

## Von sich aus reagieren (DeepBide)

A.R.C.H.I.E. meldet sich selbst: bei weniger als 50 % Gesundheit im Kampf (sofort, mit Vorrang), nach einem Kampf mit sechs oder mehr Gegnern mit einer kurzen Bilanz (Dauer, tiefste Gesundheit, aktueller Stand), beim ersten Betreten eines großen Stadtteils und bei der ersten Fahrt mit einem eigenen Fahrzeug. Ausserdem kennt er im Gespräch Gesundheit, Ort und aktuellen Auftrag.

1. In Mod Organizer installieren und aktivieren (Spielversion 2.5): **DeepBide-RedSocket 0.5.2** und **DeepBide-Telemetry 1.2.0**. Die Versionen 0.5.3 und 2.0.0 sind für Patch 2.51. Ein altes, originales RedSocket darf nicht gleichzeitig aktiv sein.
2. Bei geschlossenem Spiel `SETUP.bat` starten (oder nur diesen Schritt: `.\START_ARCHIE_CORE.bat --setup-deepbide`). Das prüft beide Mods und schaltet Telemetry ein (ab Werk ist es aus). Die Daten bleiben auf dem PC, nur Kontext für Antworten geht an Gemini.
3. A.R.C.H.I.E. starten, dann das Spiel. Im Log erscheint „DeepBide | game connected“.

Ohne Spiel testen: A.R.C.H.I.E. starten, in einem zweiten PowerShell-Fenster `.\START_ARCHIE_CORE.bat --simulate-game`.

### Untertitel

Ab Mod 0.27a steht das, was er sagt, in den normalen Untertiteln des Spiels, sobald der Ton dazu läuft. Es gilt die Einstellung des Spiels für Dialog-Untertitel samt Textgröße und Hintergrund, einen eigenen Schalter gibt es nicht. Lange Sätze erscheinen in Teilen. Bricht er ab, verschwindet auch der Text.

**Deutsche Untertitel (ab Mod 0.49a):** Stell im Spiel unter Einstellungen > Sprache die Untertitel auf Deutsch. Er spricht weiter Englisch, seine Untertitel sind deutsch. Seine Quests, Nachrichten und Journaltexte richten sich nach der Sprache der Benutzeroberfläche. Bei jeder anderen Sprache bleibt alles englisch. Seine freien Antworten übersetzt Gemini in derselben Anfrage mit, das kostet keine zusätzliche Anfrage. Auch seine Seite in den Mod Settings folgt der Sprache der Benutzeroberfläche (ab Mod 0.56a). Nicht übersetzt werden Splitter, die er vorliest.

### Route für Completionists (ab Mod 0.50a)

Ab Werk aus, weil es Spoiler enthält. Mod Settings > A.R.C.H.I.E. > Completionist > „Route für Completionists“: aus, zusammen mit A.R.C.H.I.E. oder nur die Route. Bei „Nur die Route“ gibt es sonst nichts von ihm: keine Kommentare, Quests, Erinnerungen oder Antworten und keine Anfragen an Gemini.

- Geht ab der ersten Minute eines neuen Spiels, auch solange A.R.C.H.I.E. selbst noch schläft (ab 0.54a).
- Eine Taste (ab Werk Num +) oder Sprechtaste und das Wort „Completionist“. In der Stadt sagt er den nächsten Schritt, im Gespräch, welche Antwort passt.
- Innerhalb von 20 Sekunden noch einmal gedrückt: ein anderer Vorschlag.
- Die Antworten kennt er für die Gespräche aus gut 30 Aufträgen, in denen eine Antwort einen späteren Auftrag oder eine Belohnung kosten kann, und nur mit deutschen (ab 0.71a) oder englischen Spieltexten. Sonst sagt er, dass er es nicht weiß.
- Im Kampf und in Johnnys Erinnerungen bleibt es still.
- Route und Antworten stehen in `completionist.json`.

### Checkliste im Browser (NCC, ab Mod 0.59a)

Eine Seite mit allen Aufträgen, Gigs, Cyberpsychos und Fahrzeugen, erledigt und offen, dazu ein kleiner Zähler für die NCPD-Scanner. Ab Werk aus, weil sie Spoiler enthält. Mod Settings > A.R.C.H.I.E. > Completionist > „Checkliste“: aus oder mit der Taste (ab Werk Num *). Ohne Mod Settings: `"checklist"` in `config.json` auf `"key"`.

- Gelesen wird der neueste Spielstand (Spielversion 2.5 und 2.51), nach jedem Speichern erneuert sich die Seite nach wenigen Sekunden von selbst. An den Spielständen wird nichts geändert.
- Unabhängig von der Route, ohne Gemini-Schlüssel, ohne Internet, ab der ersten Minute. Die Seite ist nur auf diesem PC erreichbar: `http://127.0.0.1:8765/`, bei belegtem Port der nächste freie (steht im Kern-Protokoll).
- Hinweise stehen nur bei Aufträgen, die gerade aktiv sind.
- Deutsch, wenn die Untertitel im Spiel deutsch sind. Die Namen der Aufträge bleiben englisch.
- **Warnung (ab 0.64a):** Jeder neue Spielstand wird geprüft. Rot „Endgültig verloren“: fehlgeschlagen oder durch einen anderen Auftrag versperrt, A.R.C.H.I.E. sagt es zusätzlich einmal in einem ruhigen Moment. „Jetzt erledigen“ (ab 0.80a): Der laufende Auftrag führt ohne Pause in einen, der einen anderen versperrt (Disasterpiece, I've Seen That Face Before, With a Little Help from My Friends), noch kannst du umkehren. Bei Love Rollercoaster ist die Tür zu Judys Wohnung am Ende von Disasterpiece die letzte Gelegenheit (ab 0.81a). Solange du davorstehst, bleibt es bei „Jetzt erledigen“, und A.R.C.H.I.E. sagt es dort noch einmal. Erst wenn Double Life vorbei ist, gilt der Auftrag als verloren. Gelb „Bitte prüfen“: Ein Folgeauftrag bleibt seit Stunden aus, oder die Guides widersprechen sich. Dazu steht jeweils der letzte Spielstand davor.
- Weil das Spiel seine Autosaves überschreibt, liegen Kopien der wichtigen Spielstände in `save-copies` (je etwa 2 MB, nicht mehr gebrauchte werden gelöscht). Zurückholen: den ganzen Ordner, etwa `ManualSave-900`, nach `Gespeicherte Spiele\CD Projekt Red\Cyberpunk 2077` kopieren und im Spiel laden.
- Regeln und Quellen: `ncc/data/lock_rules.json`. Sie stammen aus Guides, sind nicht im Spiel nachgeprüft und decken nicht jede Entscheidung ab.
- Im exklusiven Vollbild kann das Spiel beim Öffnen des Browsers minimiert werden, im randlosen Fenster nicht.
- Technik: Ordner `ncc`. Daten in `ncc/data`: Aufträge, Fixer, Hinweise (deutsch und englisch).

### Lautstärke und Kommentare im Spiel einstellen

Mit der Mod Mod Settings (freiwillig, braucht ArchiveXL) und der A.R.C.H.I.E.-Mod ab 0.10a: Mod Settings > A.R.C.H.I.E.

- **Stimme:** Lautstärke von 0 bis 150 %.
- **Kommentare:** alle Kommentare an/aus, Pause zwischen zwei Kommentaren, Stadtteile an/aus, Fahrzeuge an/aus (beide ab Mod 0.81a), Rat für Gespräche und Gedanken zu Johnny an/aus. Wie oft er sich meldet, stellst du mit vier Stufen ein (ab Mod 0.56a):

| Zeile | Selten, höchstens alle | Normal, höchstens alle | Immer | ab Werk |
|---|---|---|---|---|
| Warnung bei wenig Gesundheit | 2 Minuten | 30 Sekunden | jedes Mal | Normal |
| Kämpfe: Bericht ab sechs Gegnern, auch nach lautlosen Ausschaltungen | 5 Minuten | jedes Mal | jedes Mal | Normal |
| Aufträge: geschafft, gescheitert, NCPD (jedes für sich) | 10 Minuten | 2 Minuten | jedes Mal | Immer |
| Besondere Funde | 10 Minuten | 2 Minuten | jedes Mal | Immer |

- „Aus“ schaltet die ganze Zeile ab. Feinere Werte für jede einzelne Art stehen in `reactions.json`, siehe unten.
- **Update von einer älteren Version:** Tasten, Lautstärke, Schalter und Route bleiben. Was du früher bei den Abständen gewählt hast, gilt weiter, bis du die neue Zeile änderst. Sie zeigt zuerst ihren Wert ab Werk. Hattest du „Stadt und Fahrzeuge“ auf „Aus“, bleiben beide aus, bis du die neuen Zeilen umschaltest.
- „Read shards aloud at once“ gibt es im Menü nicht mehr. War es dort an, schaltet das Update es aus. Wer es will, setzt `shard_auto_read` in `reactions.json`.
- Nach dem Übernehmen gilt es nach wenigen Sekunden, ohne Neustart.
- Das Menü zeigt am Anfang die Standardwerte, nicht das, was in `config.json` und `reactions.json` steht. Deine Werte dort bleiben, bis du die jeweilige Zeile im Menü änderst. Willst du genau den angezeigten Wert, stell kurz einen anderen ein, übernimm ihn, warte ein paar Sekunden und stell dann zurück.

### Kommentare einzeln regeln: `reactions.json`

Eine Zahl ist der Mindestabstand in Sekunden für diese Art, `0` heißt jedes Mal, `false` schaltet sie aus. Speichern genügt, A.R.C.H.I.E. übernimmt die Werte ohne Neustart.

| Eintrag | Wann er spricht |
| --- | --- |
| `low_health` | unter 50 % Gesundheit im Kampf |
| `low_health_cooldown_s` | Sekunden bis zur nächsten Gesundheitswarnung, ohne Eintrag 30 |
| `combat_end` | Bilanz nach einem Kampf, ab `report_min_down` Gegnern. Zum Beginn eines Kampfes sagt er nichts mehr |
| `report_min_down` | so viele Gegner müssen es für eine Bilanz sein, zerstörte Fahrzeuge zählen mit. Ohne Eintrag 6. Gilt auch für `stealth_end`, nicht für Rennen. Alle Kämpfe stehen weiter in seinem Tagebuch |
| | Im Rennen gibt es nur eine Bilanz über alle Zusammenstöße, sobald es vorbei ist. Ab Mod 0.06a mit der Zahl der Autos, die du zerstört hast |
| `stealth_end` | Bilanz nach lautlosen Ausschaltungen, sobald 25 Sekunden keine neue dazukommt |
| `job_done`, `job_failed` | Auftrag geschafft, gescheitert. Neue Aufträge und Ziele sagt er nicht von selbst an, nur auf Nachfrage |
| `ncpd_done` | NCPD-Einsatz erledigt |
| `iconic` | du kommst am Ziel eines Auftrags an, und dort gibt es ein Iconic (ab Mod 0.24a). Er sagt nur, dass etwas Besonderes in der Nähe ist, nicht was oder wo. Einmal pro Fundort, bis er neu startet |
| `district`, `vehicle` | `true` oder `false`. Jeder große Stadtteil (Watson, Heywood und so weiter, nicht ihre Viertel) und jedes eigene Fahrzeug einmal pro Durchgang, beim ersten Mal und dafür ausführlicher. Gemerkt in `logs/first-times.json`, also auch nach einem Neustart. Gestohlene Wagen und Mitfahren zählen nicht. Alles andere auf Nachfrage, siehe „Orte und Fahrzeuge“ |
| `welcome_back` | Begrüßung nach dem Laden, siehe unten |
| `shard_auto_read` | `true` liest jeden geöffneten Splitter sofort vor |
| `mind_words` | Rat, auf die eigenen Antworten zu achten: einmal pro Auftrag, in dem ein Gespräch etwas verbauen kann, und erst, wenn das Ziel ein Gespräch ist („Talk to ...“). Er verrät nicht, worum es geht. `false` = aus, auch bei der Frage nach dem nächsten Auftrag (im Menü: „Rat für Gespräche“) |
| `ncpd_shard_wait_s` | nach einem NCPD-Einsatz so viele Sekunden (20) auf den Splitter warten: erst kommentiert er den Inhalt, dann meldet er den Abschluss. 0 = nicht warten |
| `min_gap_s` | Mindestabstand zwischen zwei beliebigen Kommentaren |
| `quiet_story_jobs` | `true` (auch ohne Eintrag): Solange du einen Auftrag mit Story verfolgst (Haupt- und Nebenaufträge), sagt er von selbst nur das Nötigste. Es entfallen Bemerkungen zum Ende des Auftrags sowie die Bilanz nach Kämpfen. Es bleiben: Gesundheitswarnung, Rat zu den Antworten, Iconics, Gigs geschafft/gescheitert, neuer Stadtteil, Fahrzeuge, die Bilanz eines Rennens, NCPD-Einsätze und seine Erinnerungen. Gigs, Cyberpsychos und Scanner-Aufträge gelten nicht als Story. `false` = aus |
| `quiet_scenes` | Ruhe in bestimmten Story-Szenen: von selbst sagt er nichts vom Ende von „The Beast in Me: The Big Race“ bis „The Beast in Me“ abgeschlossen ist. Fragen beantwortet er, und im Kampf warnt er bei wenig Gesundheit. Verfolgst du 5 Minuten einen anderen Auftrag oder dauert es über eine Stunde Spielzeit, redet er wieder. Erkannt an den Auftragsnamen im englischen und deutschen Spiel. `false` = aus |
| | In Johnnys Erinnerungen („Never Fade Away“) gibt es A.R.C.H.I.E. nicht: kein Kommentar, keine Gesundheitswarnung, keine Antwort. Danach holt er nichts nach. Nicht abschaltbar. Sicher erkannt ab Mod 0.45a, mit älteren am Namen des verfolgten Auftrags |
| `enabled` | `false` schaltet alle Kommentare aus |

Aufträge, NCPD, besiegte Gegner und die Ruhe in Story-Szenen und Telefonaten brauchen die A.R.C.H.I.E.-Mod ab 0.03a (aktuell: `Archie_v0.81a.zip`).

### Begrüßung nach dem Laden

Hast du einen Spielstand geladen, begrüßt er dich, zum Beispiel mit „Welcome back, Sir.“ Daran hörst du auch, dass er läuft. Nach Tagen oder Wochen Pause klingt er anders als nach einem Neustart.

- Sie kommt bei jedem Start von A.R.C.H.I.E., auch nach einem Absturz, aber nur einmal, solange sein Fenster offen ist. Ein weiteres Laden löst nichts aus.
- Nur in Spielständen, in denen er schon wach ist, also nach „The Sound of Silence“ (ohne ArchiveXL nach „Playing for Time“) oder mit „Story-Fortschritt“. Lädst du vorher einen früheren, bleibt er still und holt die Begrüßung beim passenden Spielstand nach.
- Sie kommt etwa 15 bis 20 Sekunden nach dem Laden, denn erst dann steht fest, welcher Durchgang geladen ist. Menüs wartet er ab. Führt der Spielstand direkt in eine Szene, ein Gespräch, ein Telefonat oder einen Kampf, entfällt sie ganz und wird nicht nachgeholt.
- Sprichst du ihn zuerst an, entfällt sie. Beim allerersten Erwachen auch, da meldet er sich mit seiner ersten Erinnerung.
- Sie braucht kein Gemini und hängt nicht an den Pausen und dem Hauptschalter der Kommentare. Abschalten: `"welcome_back": false` in `reactions.json`.

### Herkunft, Stufen und Erinnerungen

A.R.C.H.I.E. steckt als Rest einer Arasaka-Forschungs-KI auf dem Relic. Zwei Dinge aus dem Spiel bestimmen, wie weit er wiederhergestellt ist. An Werten und Spielmechanik ändert sich nichts.

**Technische Funktionen** hängen an der Stufe des Betriebssystems (Cyberdeck, Sandevistan oder Berserk). Mit einem schwächeren fallen sie wieder weg.

| Stufe | Funktionen |
|---|---|
| 1 | Gespräch, Splitter vorlesen, Gesundheit, Gesundheitswarnung |
| 2 | Stadtteil (Ansage erst, wenn seine Stadtdaten an einem DataTerm aktualisiert sind, ohne die Quest ab Erinnerung 7), Fahrzeug, Garage, Aufträge, Splitter zusammenfassen |
| 3 | Kampf- und Stealth-Bilanz, Quickhack-RAM |
| 4 | Gemeinsame Erlebnisse seit dem Start |
| 5 | Tagebuch über alle Sitzungen |

**Seine Quests** (Mod 0.12a und ArchiveXL): 14 Stück, eine pro Erinnerung.

- **The Sound of Silence:** Am Landfill erscheint ein Fehler auf dem Bildschirm. Nach Takemuras Anruf schreibt ein unbekannter Prozess auf Vs Handy, es folgen vier Chats mit einigen Spielstunden Abstand. Der zweite kommt erst nach „Playing for Time“. Nach dem letzten muss V schlafen, dann spricht A.R.C.H.I.E. zum ersten Mal. Bis dahin bleibt er ganz still.
- **Die übrigen 13** laufen nacheinander, es ist immer nur eine offen: 06 bis 13, dann 02 bis 05, zuletzt 14. Diese Reihenfolge folgt der Hauptstory. Eine Quest ist fertig, sobald ihr Hauptauftrag beendet ist. Kommt eine spätere Erinnerung früher zurück, ist ihre Quest sofort fertig und wird übersprungen, wenn sie an der Reihe wäre.
- **Daneben** hat er einen kleinen eigenen Wunsch (Mod 0.31a). Er meldet sich irgendwo in Night City, schaltet nichts frei und bleibt offen, bis du ihn erfüllst (seit 0.42a).
- **Im Fahrzeug** nimmt das Spiel Musik und Motor zurück, solange er spricht, wie bei einem Gespräch mit einem Beifahrer (Mod 0.46a). Deine Lautstärke-Einstellungen bleiben unverändert.
- **The Memory Remains** endet erst vor dem Hotel, in dem V Placide trifft (Mod 0.44a). Dort spricht er, auch wenn Placides Anruf offen bleibt.
- **Im Journal** steht neben jeder abgeschlossenen Quest ein Text in seiner Stimme (Mod 0.43a), auch bei früher abgeschlossenen.
- **Spielstände nach „Playing for Time“:** Er ist wach wie bisher, die erste Quest entfällt. Vorhandene Erinnerungen werden still abgehakt.
- **Ohne ArchiveXL** gibt es keine Quests, er erwacht nach „Playing for Time“.
- **Nicht getestet:** was mit einem Spielstand passiert, wenn die Mod mitten in einer Quest entfernt wird. Vorher einen eigenen Spielstand anlegen.

**Erinnerungen** hängen an den beendeten Hauptaufträgen (braucht Mod 0.08a).

| Datei in `lore/memories` | kommt zurück nach |
|---|---|
| `01_awakening` | Playing for Time |
| `02_laboratory` | Down on the Street |
| `03_manners` | Gimme Danger |
| `04_spy` | Play It Safe |
| `05_recall` | Search and Destroy |
| `06_examinations` | Ghost Town |
| `07_lodger` | Lightning Breaks |
| `08_relic` | Life During Wartime |
| `09_familiar` | Automatic Love |
| `10_stranger` | Disasterpiece |
| `11_gap` | Double Life |
| `12_handwriting` | M'ap Tann Pèlen |
| `13_first_resident` | Transmission |
| `14_whole_picture` | alle drei Stränge beendet |

- **Mitten im Durchgang installiert:** Was zu bereits beendeten Hauptaufträgen gehört, ist sofort da, ohne Ansage.
- **Danach:** Jeder weitere Hauptauftrag bringt seine Erinnerung zurück. Er sagt sie pro Spielstand einmal an und wartet dafür auf einen ruhigen Moment, unabhängig von den Pausen und Schaltern der normalen Kommentare. Wird er dabei unterbrochen, zum Beispiel durch eine Gesundheitswarnung, die Sprechtaste oder das Spielende, holt er die Ansage später nach. Als gehört gilt sie ab der Mitte des letzten Satzes oder wenn du ihn mit der Stopp-Taste abbrichst. Den Inhalt nennt er erst auf Nachfrage, Namen und Privates erst, wenn du weiter nachhakst. Ausnahme ist `05_recall`, die spricht er von sich aus aus.
- **Texte ändern:** Jede Erinnerung ist eine Textdatei mit den Teilen `[Meldung]`, `[Wissen]`, `[Beispiel]`, `[Nachhaken]` und `[Beispiel zum Nachhaken]`. Datei ändern, speichern, A.R.C.H.I.E. neu starten. `[Meldung nach Chat]` und `[Wissen nach Chat]` kommen dazu, wenn V ihm im Chat geholfen hat. In `[Meldung]` ist jede Zeile ein Satz, dazwischen macht er eine Pause. `Kennung:` ist der interne Name des Auftrags und bleibt, wie sie ist.

**Von Anfang an alles freischalten** (Mod 0.11a und Mod Settings): Mod Settings > A.R.C.H.I.E. > Von Anfang an freischalten. Alle drei Schalter sind ab Werk aus, dann läuft der Fortschritt normal. Sie gelten für jeden Spielstand, den du lädst.

| Schalter | An bedeutet | in `progression.json` |
|---|---|---|
| Story-Fortschritt | wach von Spielbeginn an, auch vor „Playing for Time“ | `activation`: `manual` |
| Technik-Fortschritt | alle Funktionen wie auf Stufe 5 | `tier_source`: `fixed`, `fixed_tier`: 5 |
| Erinnerungen | alle 14 Erinnerungen sofort, ohne Ansagen (Spoiler) | `memory_source`: `all` |

Vor „Playing for Time“ wirken Tech Progress und Memories nur zusammen mit Story Progress. Ausschalten stellt den normalen Fortschritt wieder her. Erinnerungen, die während „Memories: an“ durch Hauptaufträge dazugekommen wären, sagt er danach noch an.

Eingestellt wird in `progression.json`, Speichern genügt:

| Eintrag | Bedeutung |
|---|---|
| `tier_source` | `game` = Stufe aus dem Spiel, `fixed` = Stufe aus `fixed_tier` |
| `memory_source` | `story` = nach Hauptaufträgen, `all` = alle Erinnerungen sofort, zum Testen |
| `activation` | `game` = wach erst nach dem Relic-Neustart (Auftrag „Playing for Time“) und, mit ArchiveXL, nach „The Sound of Silence“, `manual` = sofort |
| `several_os` | bei mehreren Betriebssystemen: `highest`, `lowest` oder `first` |
| `os_overrides` | Stufe für einzelne Mod-Items, z. B. `{"Items.MeinDeck": 4}`, 0 = nicht zählen. Die Namen stehen im Log |
| `save_name` | eigener Name für einen Durchgang, siehe unten |
| `announcements`, `announce_gap_s` | Ansagen an/aus, Mindestabstand in Sekunden |
| `functions` | ab welcher Stufe eine Funktion läuft |

- Meldet das Spiel nichts, gilt der letzte bestätigte Stand.
- Der Stand liegt in `logs/progression-state.json`. Durchgänge trennt er automatisch nach Lebensweg, Körper, Relic-Neustart und Spielzeit. Ein Spielstand von vor dem Neustart beginnt immer bei null, mit eigenem Tagebuch (im Log z. B. „playthrough: StreetKid-Male #2“).
- **Grenze:** Eine echte Kennung liefert das Spiel nicht. Ordnet er einen Spielstand falsch zu, trag in `save_name` einen eigenen Namen ein, solange du diesen Durchgang spielst.

**Prüfen:** Etwa 20 Sekunden nach dem Laden stehen im Log „Progress | the game reports operating system … (tier …) … finished main jobs …“ und „memories … of 14, missing: …“.

Außerdem führt er in `logs/diary.json` ein kleines Tagebuch über abgeschlossene Aufträge und knappe Kämpfe. Frag zum Beispiel „Weißt du noch, was wir zuletzt gemacht haben?“. Löschen der Datei löscht das Tagebuch.

### Fahrzeug vorschlagen lassen

Nach deinen Fahrzeugen kannst du ab der A.R.C.H.I.E.-Mod 0.04a fragen, zum Beispiel „Welches Auto soll ich als Nächstes nehmen?“. Die Mod liest dafür nur die Liste aus dem Fahrzeugmenü des Spiels.

### Orte und Fahrzeuge

Ab 0.81a beantwortet er ausführlich, was er über einen Ort oder ein Fahrzeug weiß, egal wo du gerade bist: „Was kannst du mir über Kabuki sagen?“, „Was weißt du über dieses Viertel?“, „Was weißt du über meinen Quadra?“. Seine Fakten stehen in `lore/places.json` und lassen sich dort ergänzen.

### Gedanken zu Johnny

Ab 0.81a kündigt er nach einem wichtigen Gespräch zwischen V und Johnny nur an, dass er sich Gedanken gemacht hat. Hören kannst du sie mit „Erzähl“ oder „Was denkst du darüber?“, oder zehn Minuten lang mit **Num -**. Hast du danach einen Splitter geöffnet, gehört die Taste wieder dem Splitter. Nach bloßem Geplänkel sagt er nichts. Das erste belauschte Gespräch und die beiden im Motel bleiben, wie sie waren.

### Letzter Splitter: Zusammenfassung oder ganzer Text

Von selbst sagt er zu Splittern nichts, außer zum Beweis-Splitter eines gerade erledigten NCPD-Einsatzes. **Num -** (ab Mod 0.51a auch im Spielmenü änderbar) fasst den zuletzt geöffneten Splitter in seinen eigenen Worten zusammen, je länger der Text, desto ausführlicher, auch wenn sein Fenster längst zu ist. Noch einmal drücken: Er liest den ganz vor, über den er gerade spricht oder zuletzt gesprochen hat, und macht danach mit den wartenden weiter. Während er vorliest, tut die Taste nichts. Ein neuer Splitter beginnt wieder mit der Zusammenfassung. Öffnest du einen, während er noch über den vorigen spricht, hängt er ihn von selbst hinten an („And the next shard reads: ...“). Die Stopp-Taste bricht alles ab. Per Stimme: „Fass mir den letzten Shard zusammen“ oder „Lies mir das vor“.

Eine Zusammenfassung kostet eine Gemini-Anfrage je Splitter, Vorlesen keine. Sehr kurze Splitter (bis 25 Wörter) liest er gleich vor, ohne Gemini-Schlüssel jeden.

### Splitter vorlesen

Splitter öffnen oder im Journal auswählen, Sprechtaste halten und „Lies mir das vor“ sagen. Der Text kommt wörtlich und nur über die lokale Stimme, ohne Gemini-Anfrage. Die Stopp-Taste bricht ab, die Pause-Taste hält an. In Chats macht er nach jedem Namen und zwischen den Zeilen eine Pause, Emojis nennt er beim Namen („:D“ wird zu „Big grin“). Verschlüsselte Splitter erst knacken. Braucht die A.R.C.H.I.E.-Mod ab v3.

Höchstens 300 Gemini-Anfragen am Tag gehen an eigene Kommentare (`spontaneous_daily_max` in `config.json`), der Rest bleibt für Fragen. Danach kommen nur noch Warnung, Bilanz und feste Sätze zu Aufträgen.

## Spieldaten

Der Core liest `shard-events.jsonl` deines bestehenden CET-Mods (RAM, Shard-Titel). Die Pfade stehen in `config.json` unter `event_files`. Ist der RAM-Wert frisch, beantwortet A.R.C.H.I.E. die RAM-Frage sofort ohne Cloud.

## Einstellungen (`config.json`)

- `mic_device`: Teil des Gerätenamens, z. B. `Voicemeeter Out B2`.
- `output_device`: `null` = Windows-Standard.
- `tts_threads`: CPU-Kerne für die Stimme (2 ist ein guter Start).
- `effect_preset`: Klang der KI, Standard `swarm`. Dauerhaft umschalten: `.\START_ARCHIE_CORE.bat --set-effect NAME`. `uplink` (sauber, leicht metallisch), `neural` (metallischer Nachklang, Maschinen-Doppelung), `holo` (schmaler, digital wie ein Holo-Anruf), `core` (dunkler, größerer Raum). Vergleichen mit `.\START_ARCHIE_CORE.bat --try-effects` (legt WAVs in `effects-test\` ab, auch mit eigenem Satz: `--try-effects "Text"`).
- Vier künstlichere Effekte für die tiefere Release-Stimme, Betonung und Sprachmelodie bleiben erhalten: `swarm` (dicht, sieben sehr kurze Echos innerhalb von 20 ms), `glass` (hell, gläserner Schimmer), `alloy` (dunkel, metallisch), `overmind` (alles zusammen, am dichtesten).
- `effect_intonation`: wie ausgeprägt die Betonung ist. 1 = wie gesprochen, 1.4 = Anhebungen 40 % höher, höchstens 2, Standard 1.8. Einstellen: `.\START_ARCHIE_CORE.bat --set-effect swarm --intonation 1.8`.
- `effect_echo`, `effect_echo_length` und `effect_synthetic`: drei Regler für alle Effekte, Stärke der Echos, Länge der Echos und Stärke des künstlichen Schimmers. 0 = aus, 1 = normal, 2 = doppelt. Zum Anhören ohne Umstellen: `--try-effects --echo 1.0 --echo-length 0.5 --synthetic 1.0`. Ab etwa 1,5 beim Echo leidet die Verständlichkeit.
- `effect_tweaks`: einzelne Werte über dem Preset ändern, z. B. `{"comb_mix": 0.3}`. Alle Namen stehen oben in `effects.py`. `{"enabled": false}` schaltet den Effekt ganz ab.
- `gemini_fallback_model`: Zweites Gemini-Modell. Es springt ein, wenn das erste überlastet ist oder einen Fehler meldet, und ist danach eine Minute lang zuerst dran ("" = aus).
- `gemini_fallback_after_s`: Schweigt das erste Modell so viele Sekunden, wird das zweite parallel gefragt, und die schnellere Antwort gewinnt (0 = aus). Kostet dann eine Anfrage mehr. Ersetzt `gemini_hedge_after_s`, der alte Eintrag wird ignoriert.
- `remark_max_age_s`: Eigene Kommentare, die länger als 6 Sekunden brauchen, werden verworfen.
- `evidence_max_age_s`: Für den Splitter eines NCPD-Einsatzes darf er bis zu 12 Sekunden brauchen.
- `stt_engine`: Spracherkennung, Standard `parakeet` (braucht etwa 1,1 GB Arbeitsspeicher). `whisper` = die alte, kleinere, die bei Akzent deutlich mehr Fehler macht.
- `stt_model`, `stt_language`, `stt_fallback_language`, `stt_min_language_prob`: gelten nur für `whisper`. Ist es bei der Sprache unsicher (unter 0.7), zählt nur noch Englisch oder Deutsch, je nachdem, was wahrscheinlicher ist.
- `filler_after_s`: Nach so vielen Sekunden ohne Antwort kommt ein kurzer Füllsatz ("One moment, Sir.").

## Eigene Stimme

Standard ist `voices/archie-release2.wav`, die in VoiceStudio entworfene A.R.C.H.I.E.-Stimme (16 s aus `ARCHIE_Release2.wav`), mit dem Effekt `swarm` und Betonung 1.8. Sie liegt fertig berechnet daneben (`archie-release2.safetensors`), deshalb braucht niemand ein Hugging-Face-Konto. Diese Datei gehört zu genau der Pocket-TTS-Version in `requirements.txt`. Nur für eine andere, eigene Stimme ist der Login nötig: Konto anlegen, auf huggingface.co/kyutai/pocket-tts die Bedingungen annehmen, dann `.\.venv\Scripts\hf.exe auth login`. Klappt eine Stimme nicht, spricht `stuart_bell`, das Log sagt warum.

Der Ordner `backup\` ist nur für diesen PC und gehört nie in ein öffentliches Paket.

- Stimme und Effekt dauerhaft einstellen: `.\START_ARCHIE_CORE.bat --set-voice voices/archie-release2.wav --set-effect swarm --intonation 1.8`
- Zwei Aufnahmen als Klon vergleichen: `.\START_ARCHIE_CORE.bat --try-voice voices/eine.wav voices/andere.wav` (WAVs in `voices-test\`)
- Anhören, ohne etwas umzustellen: `.\START_ARCHIE_CORE.bat --try-effects --voice voices/archie-release2.wav` (WAVs in `effects-test\`)

Logs: `logs\core-*.log`. Das Fenster von A.R.C.H.I.E. und die Logs sind immer auf Englisch.

## Mitwirkung

Story und Technik wurden mit Unterstützung von KI-Werkzeugen entwickelt. A.R.C.H.I.E.s Stimme und seine Antworten im Spiel sind KI-generiert. Stimme: Pocket TTS von Kyutai (CC BY 4.0). Spracherkennung: Parakeet TDT 0.6B v3 von NVIDIA (CC BY 4.0), ONNX-Fassung von istupakov, als Ersatz faster-whisper.
