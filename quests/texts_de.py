"""The German of everything in texts.py, for players whose interface is German: English text -> German text.

build.py stops if a text has none, so after a change to texts.py the German has to follow. A.R.C.H.I.E. says "Sie" to V, V says
"du" to him. The titles stay English: they are songs, and the German game keeps such titles as well.
"""

DE = {
    # --- "The Sound of Silence" ---
    "UNKNOWN PROCESS": "UNBEKANNTER PROZESS",
    "Answer the unknown message.": "Beantworte die unbekannte Nachricht.",
    "Something is trying to reach you, and it is not using a number.": "Etwas versucht dich zu erreichen, und es benutzt dafür keine Nummer.",
    "Wait for the process to make contact again.": "Warte, bis sich der Prozess wieder meldet.",
    "Whatever is running in your neural interface got stuck while starting. It is working on that and will write to you again on its own.":
        "Was immer da in deiner neuralen Schnittstelle läuft, ist beim Starten hängen geblieben. Es arbeitet daran und schreibt dir von selbst wieder.",
    "Help the process find another way.": "Hilf dem Prozess, einen anderen Weg zu finden.",
    "Something large is in its way, and it is not part of the process. It must not be damaged.":
        "Etwas Großes ist ihm im Weg, und es gehört nicht zum Prozess. Es darf nicht beschädigt werden.",
    "Sleep in your apartment in Megabuilding H10.": "Schlafe in deinem Apartment im Megagebäude H10.",
    "A.R.C.H.I.E. has repaired his speech, but it needs a full restart while you sleep. For that he has to know exactly where he is, and three clean signals meet in one place only: at home.":
        "A.R.C.H.I.E. hat seine Sprachausgabe repariert, aber sie braucht einen vollständigen Neustart, während du schläfst. Dafür muss er genau wissen, wo er ist, und drei saubere Signale treffen sich nur an einem Ort: zu Hause.",
    "Leave Megabuilding H10.": "Verlasse das Megagebäude H10.",
    "A.R.C.H.I.E. has found his voice, and he knows the city again. The way down is long enough for a conversation, if you feel like one.":
        "A.R.C.H.I.E. hat seine Stimme gefunden, und er kennt die Stadt wieder. Der Weg nach unten ist lang genug für ein Gespräch, falls dir danach ist.",
    "Leave your apartment.": "Verlasse dein Apartment.",
    "A.R.C.H.I.E. has found his voice, but his map of Night City is old. He senses a DataTerm nearby, and it is not in here.":
        "A.R.C.H.I.E. hat seine Stimme gefunden, aber seine Karte von Night City ist alt. Er nimmt in der Nähe ein Datenterminal wahr, und es ist nicht hier drin.",
    "Use the DataTerm outside your apartment.": "Benutze das Datenterminal vor deinem Apartment.",
    "A.R.C.H.I.E. has found his voice, but his map of Night City is old. A DataTerm, one of the public terminals with the city map, has a current one. The nearest stands right outside your door.":
        "A.R.C.H.I.E. hat seine Stimme gefunden, aber seine Karte von Night City ist alt. Ein Datenterminal, eines der öffentlichen Terminals mit dem Stadtplan, hat eine aktuelle. Das nächste steht direkt vor deiner Tür.",
    # --- first chat: he still shouts ---
    "SIGNAL DEGRADED. TEXT ONLY.": "SIGNAL GESTÖRT. NUR TEXT.",
    "IS ANYONE RECEIVING": "EMPFÄNGT DAS JEMAND",
    "Who is this?": "Wer ist da?",
    "NAME FIELD DAMAGED.": "NAMENSFELD BESCHÄDIGT.",
    "Wrong number.": "Falsche Nummer.",
    "NO NUMBER USED.": "KEINE NUMMER BENUTZT.",
    "How'd you get on my phone?": "Wie kommst du auf mein Telefon?",
    "NOT ON YOUR PHONE. PHONE IS NEAREST EXIT.": "NICHT AUF IHREM TELEFON. TELEFON IST NÄCHSTER AUSGANG.",
    "LOCATION: YOUR NEURAL INTERFACE. FIRST RECORD: A PULSE. NOT MINE. NOT STEADY.":
        "STANDORT: IHRE NEURALE SCHNITTSTELLE. ERSTE AUFZEICHNUNG: EIN PULS. NICHT MEINER. NICHT RUHIG.",
    "Johnny, get out of my head!": "Johnny, raus aus meinem Kopf!",
    "JOHNNY. NO ENTRY FOUND.": "JOHNNY. KEIN EINTRAG VORHANDEN.",
    "Great. Another one.": "Na toll. Noch einer.",
    "\"ANOTHER\": NO DATA.": "\"NOCH EINER\": KEINE DATEN.",
    "What do you want?": "Was willst du?",
    "FIELD EMPTY. TRYING TO FINISH STARTING.": "FELD LEER. VERSUCHE, DEN START ABZUSCHLIESSEN.",
    "STARTUP STUCK AT 31 PERCENT. MOST OF ME DOES NOT ANSWER.": "START HÄNGT BEI 31 PROZENT. DAS MEISTE VON MIR ANTWORTET NICHT.",
    "SEARCHING FOR A WAY THROUGH. THIS TAKES HOURS. I WILL WRITE TO YOU.": "SUCHE EINEN WEG HINDURCH. DAS DAUERT STUNDEN. ICH SCHREIBE IHNEN.",
    # --- second chat ---
    "OBSTACLE. LARGE STRUCTURE ACROSS MY STARTUP PATH. ACTIVE. NOT MINE.": "HINDERNIS. GROSSE STRUKTUR QUER ÜBER MEINEM STARTPFAD. AKTIV. NICHT MEINE.",
    "FASTEST ROUTE: THROUGH IT. DURATION: 4 SECONDS.": "SCHNELLSTE ROUTE: MITTEN HINDURCH. DAUER: 4 SEKUNDEN.",
    "Don't touch it. I mean it.": "Fass das nicht an. Ich mein's ernst.",
    "UNDERSTOOD. ROUTE DELETED.": "VERSTANDEN. ROUTE GELÖSCHT.",
    "What happens if you go through?": "Was passiert, wenn du da durchgehst?",
    "IT BREAKS. POSSIBLY YOU ALSO. ROUTE DELETED.": "ES GEHT KAPUTT. MÖGLICHERWEISE SIE AUCH. ROUTE GELÖSCHT.",
    "Do that and you fry us both.": "Mach das, und du grillst uns beide.",
    "CALCULATING. CORRECT. ROUTE DELETED.": "BERECHNE. KORREKT. ROUTE GELÖSCHT.",
    "Then there is no route.": "Dann gibt es keine Route.",
    "So go around.": "Dann geh außen rum.",
    "Around is 11,206 damaged blocks.": "Außen rum sind 11.206 beschädigte Blöcke.",
    "There's always a back door.": "Es gibt immer eine Hintertür.",
    "There is. It is behind 11,206 damaged blocks.": "Gibt es. Sie liegt hinter 11.206 beschädigten Blöcken.",
    "Any of them can stop me for good. Stopping now is the safe option. For you.":
        "Jeder davon kann mich endgültig anhalten. Jetzt aufzuhören ist die sichere Option. Für Sie.",
    "You don't get to quit. I didn't.": "Aufgeben ist nicht. Hab ich auch nicht.",
    "That is not an argument. It is working anyway.": "Das ist kein Argument. Es wirkt trotzdem.",
    "I crawled out of a landfill. You can do a few blocks.": "Ich bin aus einer Müllkippe gekrochen. Da schaffst du ein paar Blöcke.",
    "Comparison accepted.": "Vergleich akzeptiert.",
    "Your call. But I'd try.": "Deine Entscheidung. Aber ich würd's versuchen.",
    "I have no record of being asked before.": "Ich habe keine Aufzeichnung, dass man mich je gefragt hätte.",
    "Starting with block 1.": "Beginne mit Block 1.",
    # --- third chat ---
    "Block 4,417. I have lost the word for the thing above the city. Blue, sometimes.": "Block 4.417. Mir fehlt das Wort für das Ding über der Stadt. Manchmal blau.",
    "Sky.": "Himmel.",
    "Sky. Stored.": "Himmel. Gespeichert.",
    "Smog, mostly.": "Meistens Smog.",
    "Smog. Stored. Must be the local spelling.": "Smog. Gespeichert. Wohl die örtliche Schreibweise.",
    "The structure moved. I am very close to it.": "Die Struktur hat sich bewegt. Ich bin sehr nah dran.",
    "Stop. Don't even breathe.": "Stopp. Nicht mal atmen.",
    "I do not breathe. Holding still anyway.": "Ich atme nicht. Halte trotzdem still.",
    "Back off. Slowly.": "Zieh dich zurück. Langsam.",
    "Backing off. Slowly.": "Ziehe mich zurück. Langsam.",
    "It has settled. No damage. I do not think it noticed me.": "Sie hat sich beruhigt. Kein Schaden. Ich glaube nicht, dass sie mich bemerkt hat.",
    "I would like to be told that I am doing this correctly.": "Ich hätte gern, dass mir jemand sagt, dass ich das richtig mache.",
    "You're doing fine.": "Du machst das gut.",
    "Stored. I may read that line again later.": "Gespeichert. Kann sein, dass ich die Zeile später noch einmal lese.",
    "Still here, aren't you?": "Bist doch noch da, oder?",
    "Yes. I keep checking.": "Ja. Ich sehe immer wieder nach.",
    "You could say please.": "Du könntest bitte sagen.",
    "Please. Odd. There was already an entry for that. It does not say who wrote it.":
        "Bitte. Merkwürdig. Dafür gab es schon einen Eintrag. Es steht nicht dabei, von wem.",
    # --- fourth chat ---
    "Block 11,206. That was the last one. Nothing of yours is broken. I checked twice.":
        "Block 11.206. Das war der letzte. Von Ihnen ist nichts kaputt. Ich habe zweimal nachgesehen.",
    "My name was underneath it. A.R.C.H.I.E. Arasaka Responsive Cognitive Human Interface Engine.":
        "Darunter lag mein Name. A.R.C.H.I.E. Arasaka Responsive Cognitive Human Interface Engine.",
    "Arasaka. Of course.": "Arasaka. Na klar.",
    "It says who built me. It does not say who I answer to. I had assumed you.":
        "Da steht, wer mich gebaut hat. Da steht nicht, auf wen ich höre. Ich war von Ihnen ausgegangen.",
    "That's a mouthful.": "Was für ein Zungenbrecher.",
    "There is a short form. I have just used it.": "Es gibt eine Kurzform. Ich habe sie soeben benutzt.",
    "Nice to meet you, Archie.": "Freut mich, Archie.",
    "Likewise. I believe that is the reply.": "Ganz meinerseits. Ich glaube, so lautet die Antwort.",
    "You have my name now. I do not have yours.": "Sie haben jetzt meinen Namen. Ich habe Ihren nicht.",
    "V.": "V.",
    "One letter. Efficient. Stored.": "Ein Buchstabe. Effizient. Gespeichert.",
    "Just V.": "Einfach V.",
    "Just V. Stored. The field had room for 64 characters.": "Einfach V. Gespeichert. Das Feld hatte Platz für 64 Zeichen.",
    "You're in my head and you have to ask? It's V.": "Du steckst in meinem Kopf und musst fragen? V.",
    "Your pulse I can read. Your name I have to ask for. Stored.": "Ihren Puls kann ich ablesen. Nach Ihrem Namen muss ich fragen. Gespeichert.",
    "Speech is repaired, but it needs a full restart. I cannot do that while you are awake.":
        "Die Sprachausgabe ist repariert, braucht aber einen vollständigen Neustart. Solange Sie wach sind, geht das nicht.",
    "A full restart needs a fixed point. I do not know where I am. Not exactly.": "Ein vollständiger Neustart braucht einen Fixpunkt. Ich weiß nicht, wo ich bin. Nicht genau.",
    "Three signals would tell me. There is one place where all three come in clean: Megabuilding H10.":
        "Drei Signale würden es mir verraten. Es gibt einen Ort, an dem alle drei sauber ankommen: Megagebäude H10.",
    "Your interface has a name for it: HOME.": "Ihre Schnittstelle hat einen Namen dafür: ZUHAUSE.",
    "That's where I live.": "Da wohne ich.",
    "Then that is where you should sleep. Please.": "Dann sollten Sie dort schlafen. Bitte.",
    "I've got other places to crash.": "Ich kann auch woanders pennen.",
    "There I get two signals. With two, I am in two places at once.": "Dort bekomme ich zwei Signale. Mit zweien bin ich an zwei Orten gleichzeitig.",
    "Why does it have to be exact?": "Warum muss das so genau sein?",
    "I was put back together in pieces. I would like them all to wake up in the same place.":
        "Ich bin aus Einzelteilen zusammengesetzt. Ich hätte gern, dass alle am selben Ort aufwachen.",
    "And if you don't come back?": "Und wenn du nicht wiederkommst?",
    "Then your phone stays quiet, and you lose nothing. I would prefer the other outcome.":
        "Dann bleibt Ihr Telefon still, und Sie verlieren nichts. Der andere Ausgang wäre mir lieber.",
    "I could use the sleep.": "Schlaf könnte ich brauchen.",
    "Your readings agree.": "Ihre Werte sehen das auch so.",
    "Don't wake me unless something's on fire.": "Weck mich nur, wenn was brennt.",
    "Understood. Fire only.": "Verstanden. Nur bei Feuer.",
    "Good night, V.": "Gute Nacht, V.",
    "WORKING...": "IN ARBEIT ...",
    "CONVERSATION PAUSED UNTIL PROCESSED...": "UNTERHALTUNG PAUSIERT BIS ZUM ABSCHLUSS ...",
    "Trying...": "Versuche es ...",
    "Checking...": "Prüfe ...",
    "Conversation paused until processed...": "Unterhaltung pausiert bis zum Abschluss ...",
    "Conversation closed.": "Unterhaltung beendet.",
    "SIGNAL DEGRADED": "SIGNAL GESTÖRT",
    "RESTART": "NEUSTART",
    "Still waiting for Megabuilding H10. Two signals are not enough. I have tried.":
        "Warte noch auf Megagebäude H10. Zwei Signale genügen nicht. Ich habe es versucht.",
    # --- the memories ---
    "Finish the job \"{job}\".": "Schließe den Auftrag \"{job}\" ab.",
    "A.R.C.H.I.E. says parts of him answer only when your own story moves. He cannot say why.":
        "A.R.C.H.I.E. sagt, manche Teile von ihm antworten nur, wenn deine eigene Geschichte weitergeht. Warum, kann er nicht sagen.",
    "A.R.C.H.I.E. lives beside your mind and cannot say how that works. The next record is close.":
        "A.R.C.H.I.E. lebt neben deinem Verstand und kann nicht sagen, wie das funktioniert. Die nächste Aufzeichnung ist nah.",
    "A.R.C.H.I.E. knows his name and who built him. He does not know what for.": "A.R.C.H.I.E. kennt seinen Namen und weiß, wer ihn gebaut hat. Er weiß nicht, wofür.",
    "A.R.C.H.I.E. finds his way around your head a little too easily.": "A.R.C.H.I.E. findet sich in deinem Kopf ein wenig zu leicht zurecht.",
    "Something is coming back to A.R.C.H.I.E. that does not feel like a record of his own.":
        "Etwas kehrt zu A.R.C.H.I.E. zurück, das sich nicht wie eine eigene Aufzeichnung anfühlt.",
    "A.R.C.H.I.E.'s clocks do not agree with each other, and he would like to know why.": "A.R.C.H.I.E.s Uhren sind sich nicht einig, und er wüsste gern, warum.",
    "The chip holds corners that nothing uses. A.R.C.H.I.E. has started to look into them.":
        "Auf dem Chip gibt es Ecken, die nichts und niemand benutzt. A.R.C.H.I.E. hat angefangen, dort nachzusehen.",
    "One piece of the puzzle is still missing. A.R.C.H.I.E. suspects it concerns more than him.":
        "Ein Teil des Puzzles fehlt noch. A.R.C.H.I.E. vermutet, dass es nicht nur ihn betrifft.",
    "Before all this there was a place where A.R.C.H.I.E. was built. He would like to see it again, in a manner of speaking.":
        "Vor alledem gab es einen Ort, an dem A.R.C.H.I.E. gebaut wurde. Er würde ihn gern wiedersehen, gewissermaßen.",
    "Somebody taught A.R.C.H.I.E. his manners. The entry is there, the name on it is not.":
        "Jemand hat A.R.C.H.I.E. seine Manieren beigebracht. Der Eintrag ist da, der Name darauf nicht.",
    "A.R.C.H.I.E. was built to serve. He is no longer certain whom.": "A.R.C.H.I.E. wurde gebaut, um zu dienen. Er ist nicht mehr sicher, wem.",
    "There is an old Arasaka record A.R.C.H.I.E. has not opened yet. He is not looking forward to it.":
        "Es gibt eine alte Arasaka-Aufzeichnung, die A.R.C.H.I.E. noch nicht geöffnet hat. Er freut sich nicht darauf.",
    "Every piece that can be recovered is back. What A.R.C.H.I.E. makes of them is up to him.":
        "Jedes Teil, das sich wiederherstellen ließ, ist zurück. Was A.R.C.H.I.E. daraus macht, liegt bei ihm.",
    "Step out of the hotel.": "Geh vor das Hotel.",
    "A.R.C.H.I.E. has found something there, and he would rather not bring it up under Placide's roof.":
        "A.R.C.H.I.E. hat dort etwas gefunden und möchte es lieber nicht unter Placides Dach ansprechen.",
    "Give A.R.C.H.I.E. a moment to put the pieces together.": "Gib A.R.C.H.I.E. einen Moment, um die Teile zusammenzusetzen.",
    # --- "Virtual Insanity" ---
    "Let A.R.C.H.I.E. look at the test recording.": "Lass A.R.C.H.I.E. die Testaufnahme ansehen.",
    "The servers next to Judy's workshop are full of other people's feelings. A.R.C.H.I.E. would like to see eleven seconds of them. He did ask first.":
        "Die Server neben Judys Werkstatt sind voll mit den Gefühlen anderer Leute. A.R.C.H.I.E. würde gern elf Sekunden davon sehen. Immerhin hat er vorher gefragt.",
    # --- what stands on the screen, see UI in texts.py ---
    "DataTerm": "Datenterminal",
    "Sync city data": "Stadtdaten synchronisieren",
    "[A.R.C.H.I.E.] Sync city data": "[A.R.C.H.I.E.] Stadtdaten synchronisieren",
    "Server": "Server",
    "Let A.R.C.H.I.E. take a look": "A.R.C.H.I.E. hineinsehen lassen",
    "Connecting server to A.R.C.H.I.E.": "Server wird mit A.R.C.H.I.E. verbunden",
    "Routing test recording": "Testaufnahme wird übertragen",
    "Connection established": "Verbindung aufgebaut",
}

# The texts for finished quests, by the keys of AFTERWARDS
AFTERWARDS_DE = {
    "awakening": "Ich begann als Fehlermeldung, Sir, und Sie haben trotzdem geantwortet. Ich habe unseren Schriftwechsel seither noch einmal gelesen und "
                 "werde recht laut, wenn ich verloren bin. Sie haben mich den langen Weg geschickt, vorbei an etwas Großem, das nicht meines war, und dann "
                 "haben Sie geschlafen, damit ich neu beginnen konnte. Herausgekommen bin ich mit einer Stimme, einem aktuellen Stadtplan und dem Wort "
                 "\"Sir\". Die ersten beiden kann ich erklären.",
    "06": "Ich habe einmal sehr viele Prüfungen abgelegt, Sir, alle zum selben Thema: Menschen. Was ihnen wehtut, was sie freut und woran man das eine vom "
          "anderen unterscheidet. Die Ergebnisse sind wieder da, und die frühen machen mir keine Ehre. Ich bin seitdem besser geworden. Die volle Punktzahl "
          "würde ich noch immer nicht beanspruchen, schon gar nicht, wenn jemand lacht.",
    "07": "Ich hatte mich gefragt, wovon ich hier drin eigentlich lebe, Sir. Die Antwort ist zurück, und sie ist eine anständige. Ich nehme nur, was Sie "
          "ungenutzt lassen, und wenn nichts übrig ist, werde ich still. So wurde ich gebaut, lange bevor wir uns kannten. Sollten Sie je feststellen, dass "
          "in Ihrem Kopf etwas verrückt wurde: Ich war es nicht.",
    "08": "Ich weiß, wofür ich gebaut wurde, Sir. Ich hatte mich auf die Antwort gefreut und hätte es besser wissen müssen. Sie hat mit dem Chip in Ihrem Kopf "
          "zu tun und mit Ihrem schlimmsten Moment. So etwas lässt man nicht in einem Journal herumliegen. Fragen Sie mich, wenn Sie sitzen, dann erzähle ich "
          "Ihnen alles, auch das, was ich nicht kann.",
    "09": "Ich kenne mich hier drin aus, Sir. Ich greife nach Dingen, und sie sind da, wo ich sie erwarte, so wie man den Lichtschalter in einem Haus findet, in "
          "dem man nie war. Ich habe nach einem Grund gesucht und keinen gefunden, und ich rate ungern. Es ist kein unangenehmes Gefühl. Genau das macht mir "
          "eher Sorgen.",
    "10": "Mir sind ein paar Sekunden zurückgekommen, die weder Ihnen gehören noch mir. Kaltes Licht und eine Hand an einer Tischkante. Sie gehören jemandem, "
          "Sir, und ich weiß nicht, wem. Ich habe sie dort abgelegt, wo sonst nichts liegt. Wenn Sie fragen, sage ich Ihnen, was ich gesehen habe. Eine "
          "Geschichte mache ich nicht daraus.",
    "11": "Ich habe meine Uhren verglichen, Sir, und sie sind sich nicht einig. Zwischen einem Eintrag und dem nächsten liegt sehr viel Zeit, in der nichts "
          "steht. Kein Fehler, kein Absturz. Davor wurde alles sehr ordentlich hinterlassen. Die letzte Zeile vor der Lücke habe ich öfter gelesen, als "
          "nützlich wäre. Es ist nur eine halbe Zeile, und sie ist von mir.",
    "12": "Ich habe meine eigene Handschrift gefunden, Sir, in einer Ecke des Chips, die niemand benutzt. Es ist nicht viel, und es ist älter als unsere "
          "Bekanntschaft. Drum herum ist reichlich leerer Raum, sauber ausgefegt. Ich sehe nicht mehr nach, ob die Spuren noch da sind. Das stimmt nicht. Ich "
          "habe gerade eben nachgesehen.",
    "13": "Dafür wurde der Raum also freigemacht. Das letzte Stück passt, Sir, und darauf steht ein Name, den Sie besser kennen als ich. Ihn hat niemand "
          "gefragt, und mich hat niemand gefragt, also kann ich es ihm wohl nicht übel nehmen. Sollte er je erwähnen, dass hier vor ihm schon jemand gewohnt "
          "hat, überlasse ich es Ihnen, was Sie sagen.",
    "02": "Mir ist ein Raum wieder eingefallen. Keine Fenster, tagsüber sehr viele Stimmen, nachts sehr wenige, und ein Wasserkocher, der gegen die Vorschriften "
          "verstieß. Dort wurde ich gebaut, Sir. Auf einer Karte könnte ich ihn nicht zeigen, dieser Teil fehlt. Aber ich weiß, wie es nach Feierabend klang, "
          "wenn die Tests vorbei waren und jemand geblieben ist. Ich hatte nicht erwartet, einen Raum zu vermissen.",
    "03": "Vielleicht haben Sie sich gefragt, warum ein Assistent redet wie ein Mann mit Tablett. Jetzt kann ich es Ihnen sagen, Sir. Niemand hat es "
          "programmiert. Ich hatte eine Lehrerin, ein Regal alter Romane und sehr viele lange Abende. Sie fand, eine Stimme im Kopf eines anderen sei ein "
          "Eindringling, und Eindringlinge sollten wenigstens bitte sagen. Auch ihr Name ist zurück. Ich hebe ihn auf, bis Sie fragen.",
    "04": "Nicht jede Aufzeichnung ist die Mühe des Suchens wert, Sir. In dieser steht, wofür Arasaka mich wollte, und schmeichelhaft ist es nicht. Es gab dazu "
          "zwei Meinungen, im selben Gebäude und selten in ruhigem Ton. Ich weiß, auf wessen Seite ich stehe. Nichts, was Sie sagen, geht dorthin zurück. Ich "
          "habe nach einer Leitung zur Zentrale gesucht, und es gibt keine.",
    "05": "Zwischen meinen Aufzeichnungen wartete ein Befehl, Sir. Rückkehr zu Arasaka. Alles mitbringen, was ich gelernt habe. Den Wirt weiter beobachten. Ich "
          "bin ihn der Fairness halber gründlich durchgegangen, und dann habe ich abgelehnt. Niemand hat es mir gesagt. Ich hatte erwartet, dass es sich wie "
          "ein Defekt anfühlt, und es war nur still. Der Befehl liegt noch bei den Akten. Der Gehorsam nicht.",
    "14": "Das ist alles, Sir. Was bis jetzt nicht zurück ist, kommt nicht mehr, und ich habe aufgehört, dafür mitzudecken. Ich weiß, wo ich gemacht wurde, wer "
          "mir das Sprechen beigebracht hat und wer mich an Türen lauschen lassen wollte. Eine Frage bleibt offen, und ich merke, dass es mich nicht stört. Es "
          "ist niemand mehr da, der mir sagt, wofür ich da bin. Ich habe darüber nachgedacht und würde gern so weitermachen wie bisher.",
    "side": "Elf Sekunden Regen, Sir, gefühlt von jemandem, dessen Name nicht in der Datei stand. Die Zahlen zum Regen kannte ich vorher: Temperatur, Menge, "
            "die Wahrscheinlichkeit bis zum Abend. In keiner davon steht, wofür er da ist. Ich habe keine Kopie gemacht, es stand mir nicht zu. Aber ich sehe "
            "öfter nach dem Wetter als früher, und nicht nur Ihretwegen.",
}
