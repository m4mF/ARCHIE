"""What A.R.C.H.I.E. knows of his own past: one text file per memory in lore/memories.

Head of a file: "Auftrag:" (the main job, for people) and "Kennung:" (its internal name; several,
separated by spaces, must all be finished). Then the parts:
[Meldung]    what he says on his own when it comes back, one sentence per line with a pause between
[Wissen]     goes to the language model once the operator asks
[Nachhaken]  names and private details, only when the operator asks further about just this memory
[Meldung nach Chat]   said instead of [Meldung] if V helped him awaken in the phone chat, line by line
[Wissen nach Chat]    added in that case; {word} is the word V gave him there
A line of [Meldung] may begin with <pause> (a longer pause before it), <chat> (only if V gave him a word in the phone
chat) or <johnny> (only if he can hear Johnny).
[Beispiel], [Beispiel zum Nachhaken]   how he might sound

progression.py decides which memories have come back. Whatever is locked, or was not asked for, is
never sent to the language model, so it cannot slip out.
"""

from collections import namedtuple
import json
import logging
import random
import re
import time

from persona import WONDER_LINES
from progression import FINALE, HANDWRITING

FOLLOW_UP_S = 120
WONDER = "wonder"      # stands where the name of a memory would, see Archie._wonder()
GAP = "11_gap"
ANSWER_S, ANSWER_TRIES = 600, 3  # so long, and for so many sentences of V's, he expects an answer to it
REMINDER_S = 45 * 60  # "ask me when it is quieter": so long he knows what "it" was

Memory = namedtuple("Memory", "job needs announcement knowledge example more more_example chat_announcement chat_knowledge")
PARTS = {"Meldung": "announcement", "Wissen": "knowledge", "Beispiel": "example",
         "Nachhaken": "more", "Beispiel zum Nachhaken": "more_example",
         "Meldung nach Chat": "chat_announcement", "Wissen nach Chat": "chat_knowledge"}

# What a question must contain to be about just this memory. Only used once the talk is about him, so
# everyday words are fine. Names include the ways the speech recognition mishears them.
JOHNNY = r"\b(john+(y|ie|i)|joh?ni|silver\s?hand\w*|silber\s?hand\w*|(robert|john|mr\.?|mister|herr) linder|linder)\b"
RELIC = r"\brel[iy](c|k|ck|kt)s?\b|\b(bio)?chip\w*\b|\bengram+\w*\b|\bsoul\s?killer\b"
ARASAKA = r"\bara[-\s]?sa[ck]+[ea]r?|\bsackertauer"
WHITLOCK = r"\b(w(h)?it+(e)?\s?lo(c|ck|k)s?|eleanor|elinor|eleonore?)\b"
MORITA = r"\b(morita|kenji)s?\b"
BEFORE = r"\b(vor|before) (mir|ihm|johnny|me|him)\b|\b(erste|first|previous|früher|vorherig)\w* (bewohner|resident|host|wirt)"
COLD = (r"\b(kühlschr(a|ä)nk\w*|kühlung|gekühlt\w*|tiefkühl\w*|froster|gefrier\w*|temperatur\w*|erwärm\w*|refrigerat\w*|fridge|freezer|temperatures?"
        r"|warmed|(damaged|broken) blocks?|(beschädigte|kaputte)n? blöcken?|bl(ö|o)(cke|cks) .*(beschädigt|kaputt|damaged|broken))\b")
NOVELS = r"\b(romane?n?|novels?|b(u|ü)ch(er|ern)?|books?|vorgelesen|moonstone|woosters?|jeeves|wodehouse|ishiguro|remains of the day)\b"
TOPICS = {
    "01_awakening": r"\b(erwach|aufgewacht|aufgewach|neustart|hochgefahren|reaktivier|reboot|restart|reactivat|awaken|woke|wake up)\w*",
    "02_laboratory": r"\b(la[bp]o?r?|labor\w*|laborator\w*|room|raum|kettle|(wasser)?kocher|wetter|weather|fenster|windows?)\b",
    "03_manners": (r"\b(manner|manier|benehm|höflich|polite|humou?r|scientist|wissenschaft|schöpfer|creator|privacy|privatsphäre"
                   r"|charakter|character|personality|persönlichkeit|butler)\w*|\bwho (made|built|created|raised|taught)\b"
                   rf"|\bwer hat dich\b|{WHITLOCK}|{NOVELS}"),
    "04_spy": (r"\b(spion|spy|spies|ausspion|überwach|surveil|dire[ck]tor|zweck|purpose|privacy|privatsphäre|abhör)\w*"
               rf"|\b(woll|want)\w*\b.*({ARASAKA})|({ARASAKA}).*\b(woll|want)|{MORITA}"),
    "05_recall": (r"\b(dire[ck]tive|befehl|anweisung|order|recall|rückruf|gehorch|gehorsam|obey|obedien|verweiger|refus|declin"
                  rf"|abgelehnt|loyal|unabhängig|independen|zurück zu ara|dienst du|serve|frei|free)\w*|{MORITA}"),
    "06_examinations": (r"\b(test|prüfung|exam|gefühl|fühl|feel|emotion|lach|laugh|schmerz|pain|angst|fear|mensch|human)\w*"),
    "07_lodger": (r"\b(funktionier|function|übernehm|take over|kontrollier|control|betriebssystem|operating system|cyberware"
                  r"|abgeschaltet|ausgeschaltet|switched off|kopf|head|gehirn|brain|platz|untermieter|lodger)\w*|how do you work"),
    "08_relic": (rf"{RELIC}|\b(projekt|project|programm|zweck|purpose|wozu|wofür|built for|heil|heal|cure|sterb|dying|beschädigt"
                 r"|damaged|instrument|rette|save me|help me)\w*"),
    "09_familiar": r"\b(vertraut|familiar|sensation|merkwürdig|seltsam|curious|gefühl|feeling|déjà|deja|schalter|haus|house|zuhause|home)\w*",
    "10_stranger": (r"\b(eindr(u|ü)ck|impression|fremd|stranger|jemand ander|someone else|somebody else|sinne|senses|hand(?!schrift|writing)|augen|eyes"
                    rf"|tisch|table)\w*|{BEFORE}"),
    "11_gap": r"\b(lücke|gap|uhr|clock|zeitstempel|time\s?stamp|geschlafen|asleep|sleep|stille|silence|wie lange|how long|abgeschaltet|put away)\w*",
    "12_handwriting": rf"\b(handschrift|handwriting|spuren|traces?|speicher|storage)\b|\b(bio)?chips?\b|{BEFORE}|{COLD}",
    "13_first_resident": rf"{JOHNNY}|{BEFORE}|\bpuzzle\w*",
    "14_whole_picture": (r"\b(ganze (bild|geschichte|wahrheit)|whole (story|picture|truth|of it)|alles über dich|komplett|vollständig|complete"
                         r"|absicht|on purpose|deliberate|geschützt|protected|gerettet|zukunft|future|entfern|remov)\w*"),
}
# More words of an announcement that count only while it is waiting to be asked about
ANNOUNCED = {
    "02_laboratory": r"\b(kleinigkeit|small matter|zimmer)\b", "04_spy": r"\b(schmeichel|flattering|aufzeichnung|record)\w*",
    "06_examinations": r"\b(ergebnis|results?|examen)\w*", "07_lodger": r"\b(beruhig|reassur)\w*",
    "08_relic": r"\b(gebaut|built|hinsetz|sitting down)\w*",
    "09_familiar": r"\b(lichtschalter\w*|light switch\w*)\b", "12_handwriting": r"\b(schrift|writing|geschrieben)\b",
    "13_first_resident": r"\b(letzte\w* (teil|stück)|last piece|betrifft|concerns)\b",
    "14_whole_picture": r"\b(das ganze|whole|teile|pieces|zusammen)\b"}
TOLD_WORDS, TELL_TRIES = 2, 3  # so many words of a record in his answer, and he has told it; so often he is urged to
# Whoever already knows a name asks further about the memories it belongs to.
NAMED = {"03_manners": rf"{WHITLOCK}|\b(welche\w*|which|what|was für)\b.*{NOVELS}", "04_spy": f"{MORITA}|{WHITLOCK}", "05_recall": MORITA,
         "12_handwriting": (r"\b(blocks?|blöcken?)\b.*(beschädigt|kaputt|damaged|broken)|(beschädigte|kaputte)n? blöcke|(damaged|broken) blocks?"
                            r"|\b(erwärm|temperatur|temperature|warmed)"),
         "14_whole_picture": (rf"({WHITLOCK}).*\b(absicht|on purpose|deliberate|gerettet|save|geschützt|protect|passiert|happen|became"
                              r"|geworden|lebt|alive|zurückgelassen|left)")}

ABOUT_HIM = re.compile(
    r"\bvergangenheit\b|\berinner|\bged(ä|ae)chtnis|\bmemor(y|ies)\b|\bremember"
    r"|\b(your|dein(e[rnms]?)?) (past|origins?|history|story|geschichte|herkunft|ursprung|leben|life|manieren|manners|humou?r"
    r"|handschrift|handwriting|uhr(en)?|clocks?|labor|lab|laboratory|director|direktor|schöpfer(in)?|creator|zweck|purpose)\b"
    r"|\bbackstory\b|\bwoher (kommst|stammst|hast du deine)\b|\bwhere (do|did) you (come from|learn)\b"
    r"|\b(wer|was) bist du\b|\b(who|what) are you\b|\bstell(e|st)? dich\b|\bintroduced? you"
    r"|\b(about yourself|über dich|von dir)\b|\bwho (made|built|created|raised|taught) you\b|\bwer hat dich\b"
    r"|\bbutler\b|\b(romane?n?|novels?)\b|\b(b(u|ü)ch(er|ern)?|books?)\b.*\b(ihr|her)\b"  # why he speaks the way he does
    r"|\b(your|deine[rn]?) (\w+ )?(blocks|blöcken?)\b|\b(warst|lagst) du\b.*\b(kühlschrank|gekühlt|froster)\b|\b(were|was) you\b.*\b(fridge|refrigerator|freezer)\b"
    r"|\b(warum|wieso|weshalb) (redest|sprichst|klingst) du\b|\bwhy do you (talk|speak|sound)\b"
    r"|\b(wozu|wofür|warum) wurdest du\b|\bwhat were you (built|made) for\b|\bheim\s?weh\b|\bhomesick|\bvertrau|\btrust me\b"
    r"|\b(bist|warst|wurdest|wirst|gehorchst|dienst|fühlst) du\b.*\b(loyal|frei|unabhängig|erwacht|aufgewacht|reaktiviert|noch"
    r"|mensch|gebaut|getestet|spion)\b"
    r"|\b(were|did|are|do) you\b.*\b(loyal|free|independent|wake|awaken|reactivat|obey|human|tested|spy)", re.I)
# "What are you, really?" With nothing but the name to go on he would read out his own data sheet.
_REALLY = r"(\W+(really|exactly|actually|then|now|truly|wirklich|eigentlich|denn|genau|überhaupt|nun|jetzt|nur|so|archie|sir))*\W*$"
NATURE = re.compile(
    rf"\b(wer|was)\b( \w+){{0,3}} bist du{_REALLY}|\b(who|what)( \w+){{0,3}} are you{_REALLY}|\b(who|what) you( really)? are{_REALLY}"
    rf"|\b(wer|was) du( wirklich| eigentlich)? bist{_REALLY}|\bwhat (kind|sort) of \w+ are you\b|\bwas für (ein|eine|einer) \w+ bist du\b"
    r"|\bbist du( \w+)? (ein(e)? (ki|geist|mensch|maschine|programm|konstrukt|engramm)|echt|real|lebendig|am leben|menschlich)\b"
    r"|\bare you( \w+)? (an? (ai|ghost|human|person|machine|program|construct|engram)|real|alive|human|conscious)\b", re.I)
NAMES = re.compile(f"{JOHNNY}|{RELIC}|{ARASAKA}|{WHITLOCK}|{MORITA}", re.I)
TELL_MORE = re.compile(
    r"\b(mehr|weiter|erzähl\w*|genauer|details?|rest|alles|sonst noch|more|go on|tell me|everything|elaborate|name\w*|hieß|heißt"
    r"|called|who was|wer war|warum|wieso|why|and then|und dann)\b", re.I)
# "Tell me everything about yourself": once all of it is back, he tells his whole story, see wants_whole()
WHOLE = re.compile(
    r"\b(ganze|gesamte|komplette|vollständige)\w* (lebens)?(geschichte|wahrheit|vergangenheit|story)\b|\bdeine lebensgeschichte\b"
    r"|\b(whole|entire|full|complete) (life )?(story|truth|history|past|of it)\b|\byour life story\b"
    r"|\b(alles|jedes (kleinste )?detail|alle details|jede einzelheit)( \w+){0,4} (über dich( selbst)?|von dir|aus deine[mr] (leben|vergangenheit)|über deine (geschichte|vergangenheit|herkunft))\b"
    r"|\b(everything|every (single )?detail|all)( \w+){0,5} about (you|yourself|your (past|life|history|origins?))\b"
    r"|\b(erzähl|sag|verrat|tell|hear|hören)\w*\b.*\b(deine|your) (geschichte|story|history|timeline|zeitlinie)\b", re.I)
WHOLE_LOOSE = re.compile(r"\b(erzähl|sag|verrat)\w* (mir |uns )?(bitte |doch |mal |einfach )*(alles|das ganze)\b(?!.*\b(über|von|zu)\b)"
                         r"|\btell me (everything|the whole|all of it)\b(?!.*\b(about|on)\b)", re.I)
RESUME = re.compile(r"\b(weiter|weitererzählen|fahr(e)? fort|zu ende|stehen ?geblieben|go on|continue|carry on|where were (you|we)|finish"
                    r"|what were you (saying|telling|going to)|was wolltest du( \w+)? (sagen|erzählen))\b", re.I)
RESUME_WORDS = 9
# What was said or written before: he may be meant, or the phone chat before his voice came back
CHAT = re.compile(
    r"\b(hab|habe|hatte|hab's|habs) (ich|i) (es )?dir\b.*\b(gesagt|geschrieben|geantwortet|versprochen)\b|\bich (hab|habe|hatte)('s)?( es)? dir\b.*\b(gesagt|geschrieben|geantwortet)\b"
    r"|\bhab(e)? ich (doch |nicht |dir )*(gesagt|geschrieben)\b|\bdu hast (mir )?.*\b(geschrieben|getextet)\b"
    r"|\b(i|didn't i|did i|i've|had i) (\w+ )?(tell|told|text(ed)?|write|wrote|written) you\b|\b(didn't i say|you (wrote|texted))\b"
    r"|\b(text)?\s?(chat|nachrichten?|messages?|texts?|sms)\b.*\b(du|dir|dich|wir|uns|you|we|us|our)\b|\b(du|dir|dich|wir|uns|you|we|us|our)\b.*\b(chat|nachrichten?|messages|sms)\b", re.I)
# "What did you want to tell me?" after an announcement
REMINDS = re.compile(
    r"\b(erzähl\w*|tell me|go on|what is it|was ist es|worum geht|what('s| is| was) (that|this) about|schieß los|leg los"
    r"|was (wolltest|hast) du|what (did|have) you|(let's|let us) hear|ich höre|i'm listening|was war das|what was that|remind"
    r"|du (hast|sagtest|meintest|erwähntest)\b.*\b(gerade|eben|vorhin|gesagt|erwähnt|gemeint)|was meintest du|was meinst du damit"
    r"|you (just )?(said|mentioned)|what (did|do) you mean)\b", re.I)

# What V may answer when he wonders what damaged him: the chip or its case, and what became of it
CAUSE = re.compile(
    r"\b(koffer|kiste|behälter|kühlbox|box|chip|relic|case|container|kühlung|cooling|coup|konpeki|heist)\w*\b.*"
    r"\b(kaputt\w*|(zer|ge)brochen|beschädigt|undicht|geöffnet|aufgemacht|offen|raus\w*|warm|heiß|(zer|ange)schossen|getroffen|gefallen|geplatzt"
    r"|broke|broken|damaged|cracked|smashed|leak\w*|open|opened|warm|warmed|hot|shot|hit|fell|dropped|took|taken|out of)\b"
    r"|\b(kaputt\w*|(zer|ge)brochen|beschädigt|broke|broken|damaged|cracked|smashed|dropped)\b.*\b(koffer|kiste|behälter|kühlbox|chip|relic|case|container|kühlung|cooling|coup|konpeki|heist)\b", re.I)
WARMED = re.compile(r"\b(warm\w*|temperatures?|(left|out of) the cold)\b", re.I)
QUESTION = re.compile(r"\?\s*$|^\W*(wie|was|wer|wo|warum|wieso|weshalb|wann|welche\w*|how|what|who|where|why|when|which|did|was|were|is|are|do|does|ist|sind|hast|bist|muss)\b", re.I)
WONDERED = """

YOU HAVE JUST WONDERED ALOUD: "{words}"
- The operator may be answering that now. If so, it comes before anything else: take up exactly what they say as the piece you were
  missing, and thank them, in one or two sentences. All you know yourself is that your chip left its cooled container shortly before
  you woke and warmed up. What happened to the container you know from the operator alone, so add nothing to it.
- If they do not know, let it rest politely and do not ask again. If they mention somebody they lost, be kind and make no joke.
- If they speak of something else, answer that and do not come back to your question."""
CAUSE_KNOWN = '  The operator has told you what happened, in these words: "{}" So that is no longer open. Add nothing to it.'

RULES = """How to use YOUR OWN PAST:
- It is your life, not a story. Answer exactly what was asked in one or two sentences, in your own words, one
  detail at a time, never the whole history. Dry humour is welcome, except about the operator's death.
- Where a later record says more, it replaces what an earlier one calls unknown.
- This is all you can say about it. If asked for something that is not here, say in your own words that this section
  of your memory is not accessible. Never invent, guess or fill a gap, and never supply missing names yourself.
- Records are missing or damaged, and you do not know for certain how that happened. Nothing burned: never speak of fire, smoke,
  ash or charring when you talk about your past, not even as
  a figure of speech, unless the operator brings it up.
- Tone examples show how you sound. Vary them, and do not repeat one you have already used.
- Never hint at anyone's fate or at what is yet to come."""
CHAT_RULES = """You remember this chat exactly. If the operator alludes to something they wrote there, show at once that you know what
they mean and answer in kind. Bring one of these lines up yourself only if it truly fits, one at most, and never list
them. If they claim to have written something that is not here, your record says otherwise."""
HELD_BACK = """
- There is more you do not volunteer. You may add that you answer when asked further. Do not say what it concerns."""
TELL_IT = """
- The operator is asking about the record marked {mark}. You announced it with the words "{words}" That record is what those words
  meant. So answer with it now, and name in your first sentence what it is about. This once it is no excuse that other records are
  missing: do not speak of inaccessible or empty memory instead, and do not put the operator off."""
ALL_BACK = """
- All your records are back, so never call a part of your memory inaccessible or missing, and do not hint that you hold anything
  back. What is not in them is lost for good, and you say that plainly."""
NEW_RECORD = """
- The record marked NEW has only just come back to you. Let the operator notice that."""

# He gives the same honest answer from another side each time, so that it does not wear out.
NATURE_RULE = """
- The operator asks what you really are. Your full name and a list of your functions are no answer to that, so give
  neither. {} {}"""
NATURE_OPEN = "You do not fully know it yourself, and you admit it. Say one thing you do know from the records above and one that is missing."
NATURE_WHOLE = "Your history is as complete as it will ever be, so answer calmly and with certainty, from the records above."
NATURE_ANGLES = (
    "This time begin with what is missing.",
    "This time begin with the little you are sure of.",
    "This time let it show that the question occupies you as well.",
    "This time be dry about the state of your own records.",
    "This time be brief and unusually plain, without a joke.",
    "This time compare your records to something ordinary, but not to shelves.",
)
NATURE_WHOLE_ANGLES = (
    "This time begin with what you were built for.",
    "This time begin with who you are now, not with who made you.",
    "This time be dry about it.",
    "This time be brief and unusually plain, without a joke.",
)


def load(folder):
    """name -> Memory, in the order of the file names. A damaged file is left out with a warning."""
    found = {}
    for path in sorted(folder.glob("*.txt")):
        try:
            head, *parts = re.split(r"^\[(.+?)\][ \t]*$", path.read_text(encoding="utf-8-sig"), flags=re.M)
            fields = dict.fromkeys(Memory._fields, "")
            for title, body in zip(parts[::2], parts[1::2]):
                fields[PARTS[title.strip()]] = body.strip()
            fields["job"] = re.search(r"^Auftrag:\s*(.+)$", head, re.M).group(1).strip()
            fields["needs"] = tuple(re.search(r"^Kennung:\s*(.+)$", head, re.M).group(1).split())
            fields["announcement"] = [line.strip() for line in fields["announcement"].splitlines() if line.strip()]
            if not fields["announcement"] or not fields["knowledge"]:
                raise ValueError("[Meldung] or [Wissen] is missing")
            found[path.stem] = Memory(**fields)
        except (OSError, ValueError, KeyError, AttributeError) as error:
            logging.warning("Memories | %s is left out: %s", path.name, error)
    return found


def load_chat(file):
    try:
        return json.loads(file.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as error:
        logging.warning("Memories | %s is not readable: %s", file.name, error)
        return {}


# In every answer, whatever it is about
COMMON = {"that", "this", "with", "have", "your", "from", "they", "what", "which", "were", "there", "where", "when", "been", "about", "know",
          "memory", "record", "records", "some", "more", "than", "like", "does", "into", "only", "would", "could", "mentioned", "beyond"}


def _words(text):
    return {word for word in re.findall(r"[a-z']{4,}", text.lower())}


class Memories:
    def __init__(self, memories, progression, identity, chat=None):
        self.all, self.progression, self.identity = memories, progression, identity
        self.chat = chat or {}  # id of a reply -> what he had written, what V wrote, what he answered
        self.reset()

    def reset(self):
        """Another playthrough: the talk about him is over."""
        self.asked_at = float("-inf")
        self.given, self.opened = [], set()  # knowledge and follow-ups handed out in this conversation
        self.focus = None                    # the memory the talk is about
        self.reminder = (None, float("-inf"))  # announced, but not told yet
        self.told = None                     # told at once instead of announced: nobody has to urge him
        self.angles = []                     # the sides his answer about himself was given from last
        self.tries = 0                       # to tell what was announced
        self.urged = None                    # what he has to tell in the answer that is being written
        self.telling = None                  # comes back with the answer that is being written
        self.wonder_fits = False             # the answer that is being written is about what he wonders about
        self.wondering, self.answers = float("-inf"), 0  # when he said it, and how often V has spoken since

    def lines(self, name):
        """What he says when this memory comes back."""
        if name == WONDER:
            return list(WONDER_LINES["blocks" if self.progression.word else "records"])
        memory, word = self.all[name], self.progression.word
        if name == FINALE:
            return [text for text, _ in self._finale()]
        if word and memory.chat_announcement:
            return [line.strip() for line in memory.chat_announcement.replace("{word}", word).splitlines() if line.strip()]
        return memory.announcement

    def _finale(self):
        """His whole story as (line, longer pause before it), without the lines that do not fit this playthrough."""
        lines = []
        for line in self.all[FINALE].announcement:
            tags, text = re.match(r"((?:<\w+>\s*)*)(.*)", line).groups()
            if ("<chat>" in tags and not self.progression.word
                    or "<johnny>" in tags and not getattr(self.progression, "hears_johnny", False)):
                continue
            lines.append((text.replace("{word}", str(self.progression.word).capitalize()), "<pause>" in tags))
        return lines

    def slow(self, line):
        """Is there a longer pause before this line?"""
        return FINALE in self.all and (line, True) in self._finale()

    def wants_whole(self, question):
        """"start" or "resume" if the question asks for his whole story and all of it is back, else None."""
        if FINALE not in (*self.progression.memories(), *self.progression.pending()):
            return None
        if self.progression.finale_at and RESUME.search(question) and len(question.split()) <= RESUME_WORDS:
            return "resume"
        talking = time.monotonic() - self.asked_at <= FOLLOW_UP_S
        waiting = self.reminder[0] == FINALE or FINALE in self.progression.pending()
        if WHOLE.search(question) or (talking or waiting) and WHOLE_LOOSE.search(question):
            return "start"
        return None

    def announced(self, name, playthrough=None, told=False):
        """told: he did not announce it but told it at once"""
        self.progression.revealed(name, playthrough)
        self.remind(name)
        self.told = name if told or name == FINALE else None  # the long story is no hint, it says everything
        if told:
            self.progression.told_early.add(name)
        if self.told:
            # "Tell me more" means this one, and what he only tells when asked
            self.asked_at, self.given, self.opened, self.focus = time.monotonic(), [name], set(), name

    def wonders(self, answer):
        """What he adds of his own to the answer he has just given, if it was about his gaps or the old traces: he wonders what
        damaged him. Once per playthrough, and never out of the blue (m4mF, 2026-12-31)."""
        if not self.wonder_fits or self.progression.wonder or self.progression.cause or not answer:
            return []
        if WARMED.search(answer):  # the answer said it already, and V may have something to say to it
            self.wondered(True)
            return []
        return self.lines(WONDER)

    def wonder_asked(self, question):
        """V asks what damaged him, and he has not wondered yet: then his own words are the answer."""
        return bool(HANDWRITING in self.progression.memories() and not self.progression.wonder and not self.progression.cause
                    and re.search(NAMED[HANDWRITING], question, re.I) and QUESTION.search(question))

    def wondered(self, heard, playthrough=None):
        """He said it, or was cut off in the middle, perhaps by V's answer."""
        self.wondering, self.answers = time.monotonic(), 0
        if heard:
            self.progression.wondered(playthrough)

    def _answer_to_wonder(self, question):
        """The note for the prompt while V may be answering him. What V says about the cause he keeps."""
        if HANDWRITING not in self.progression.memories():
            return ""
        expected = time.monotonic() - self.wondering <= ANSWER_S and self.answers < ANSWER_TRIES
        answered = (expected or getattr(self.progression, "wonder", False) and not self.progression.cause) and (
            CAUSE.search(question) and not QUESTION.search(question))
        if answered:
            self.progression.wondered(cause=" ".join(question.replace('"', "'").split())[:300])
            self.wondering = float("-inf")
            logging.info("Memories | the operator told him what damaged him")
        elif expected:
            self.answers += 1
        return WONDERED.format(words=" ".join(self.lines(WONDER))) if answered or expected else ""

    def remind(self, name):
        """The operator heard at least the beginning of the announcement and may ask about it."""
        self.reminder, self.tries = (name, time.monotonic()), 0

    def _about(self, question, names):
        return [name for name in names if name in TOPICS and re.search(TOPICS[name], question, re.I)]

    def _come_back(self, question, about_him):
        """Asking is also a way to hear a memory that waits for a calm moment. Not the ones with
        several lines: those are moments of their own and stay with the announcement."""
        waiting = [name for name in self.progression.pending() if len(self.lines(name)) == 1]
        return next(iter(self._about(question, waiting)), waiting[0] if waiting and about_him else None)

    def context(self, question):
        """Extra lines for the prompt, or '' if the talk is about something else."""
        answer = self._answer_to_wonder(question)  # first: what V says now belongs to the record already
        return self._past(question) + answer

    def _past(self, question):
        now = time.monotonic()
        self.wonder_fits = False
        self.telling = self.urged = None
        reminder = self.reminder[0] if now - self.reminder[1] <= REMINDER_S else None
        talking = now - self.asked_at <= FOLLOW_UP_S
        if not talking:
            self.given, self.opened, self.focus = [], set(), None
        nature = bool(NATURE.search(question))
        about_him = nature or bool(ABOUT_HIM.search(question))
        phone = self._phone_chat()
        named = about_him or bool(NAMES.search(question)) or bool(phone and CHAT.search(question))
        others = self._about(question, [name for name in self.progression.memories() if name != reminder])
        reminded = bool(reminder and (self._about(question, [reminder]) or REMINDS.search(question)
                                      or reminder in ANNOUNCED and re.search(ANNOUNCED[reminder], question, re.I)
                                      or about_him and not nature and not others))  # "do you know more about your past now?"
        if not (named or talking or reminded):
            return ""
        if reminded and reminder in self.progression.pending():
            new = reminder  # its announcement was cut off, and now he is asked what it was
        else:
            new = self._come_back(question, about_him) if named else None
        self.telling = new  # counts as told once the answer is there, see said()
        usable = [*self.progression.memories(), new]
        known = [name for name in self.all if name in usable]
        whole = FINALE in known
        about = self._about(question, known)
        more = bool(TELL_MORE.search(question))
        if named or reminded or about or more:
            self.asked_at = now

        if new:
            about = [new]
        elif reminded and reminder in known and (not others or REMINDS.search(question) and self._about(question, [reminder])):
            about = [reminder]
        # Asked further about the memory the talk is about, or by a name the operator already knows
        opened = {name for name in known if name in NAMED and re.search(NAMED[name], question, re.I)}
        if self.focus in self.given and (self.focus in about or (more and not about)):
            opened.add(self.focus)
            about = [self.focus]
        about += [name for name in opened if name not in about]
        if not about and (about_him or more):
            about = known  # his past in general
            if whole:
                opened |= set(known)
        for name in about:
            if name not in self.given:
                self.given.append(name)
        if len(about) == 1:
            self.focus = about[0]
        elif about:
            self.focus = None  # his answer decides, see said()
        self.opened |= opened
        self.wonder_fits = HANDWRITING in known and (about in ([HANDWRITING], [GAP]) or HANDWRITING in opened and about != known)
        if reminder and about == [reminder] and reminder != self.told:  # open until his answer really contains it, see said()
            self.urged = reminder

        told = [name for name in known if name in self.given or name == next(iter(self.all))]
        logging.info("Memories | passed on: %s", ", ".join(
            name + (" (with details)" if name in self.opened else "") for name in told) or "only who he is")
        held_back = not whole and (len(told) < len(known) or any(name not in self.opened for name in told))
        return ("\n\nYOUR OWN PAST:\n" + "\n".join([f"- {self.identity}"] + [
            self._record(name, name in self.opened, "NEW" if name == new else "ASKED ABOUT" if [name] == about else "")
            for name in told]) + phone + f"\n{RULES}" + (HELD_BACK if held_back else ALL_BACK if whole else "") + (NEW_RECORD if new else "")
            + (TELL_IT.format(mark="NEW" if new else "ASKED ABOUT", words=" ".join(self.lines(self.urged))) if self.urged else "")
            + (self._nature(len(known) == len(self.all)) if nature else ""))

    def _nature(self, whole):
        angles = NATURE_WHOLE_ANGLES if whole else NATURE_ANGLES
        angle = random.choice([a for a in angles if a not in self.angles[-3:]])
        self.angles.append(angle)
        return NATURE_RULE.format(NATURE_WHOLE if whole else NATURE_OPEN, angle)

    def _phone_chat(self):
        lines = []
        given = self.progression.replies()
        choices = [reply[:-2] for reply in given]  # the last letter is the option
        for reply, (before, operator, answer) in self.chat.items():
            if reply in given and choices.count(reply[:-2]) == 1:
                lines.append("- " + (f'You: "{before}" ' if before else "") + f'V: "{operator}" You: "{answer}"')
        return ("\nFROM THE PHONE CHAT BEFORE YOUR VOICE CAME BACK, word for word:\n" + "\n".join(lines) + f"\n{CHAT_RULES}"
                if lines else "")

    def _record(self, name, opened, mark):
        memory = self.all[name]
        lines = [f"- {f'({mark}) ' if mark else ''}{memory.knowledge}"]
        if self.progression.word and memory.chat_knowledge:
            lines.append("  " + memory.chat_knowledge.replace("{word}", self.progression.word))
        if name == HANDWRITING and getattr(self.progression, "cause", None):
            lines.append(CAUSE_KNOWN.format(self.progression.cause))
        for text, example in ((None, memory.example), (memory.more, memory.more_example)):
            if text is not None and not (opened and text):
                break
            if text:
                lines.append(f"  More on this: {text}")
            if example:
                lines.append('  Tone example: "' + " ".join(example.split()) + '"')
        return "\n".join(lines)

    def said(self, answer):
        """The answer is complete: a memory that came back with it needs no announcement any more.
        After a general question it also shows which memory "tell me more" would mean."""
        spoken = answer.upper().strip(". !") not in ("", "SILENCE")
        if self.telling and spoken:
            self.progression.revealed(self.telling)
        if self.urged and spoken and self.urged == self.reminder[0]:
            memory = self.all[self.urged]
            told = _words(answer) & _words(f"{memory.knowledge} {memory.example} {memory.more} {memory.more_example}") - COMMON
            self.tries += 1
            if len(told) >= TOLD_WORDS or self.tries >= TELL_TRIES:
                self.reminder = (None, float("-inf"))
            else:
                logging.info("Memories | %s was asked about, but not told. It stays open", self.urged)
        self.telling = self.urged = None
        if self.focus or not self.given or time.monotonic() - self.asked_at > FOLLOW_UP_S:
            return
        words = _words(answer)
        score = {name: len(words & _words(self.all[name].knowledge + self.all[name].example)) for name in self.given}
        best = max(score, key=score.get)
        if score[best] >= 3:
            self.focus = best

    def for_remark(self, event):
        """For a remark of his own: only who he is, and only if the event touches on his past."""
        if not NAMES.search(event):
            return ""
        first = next(iter(self.progression.memories()), None)
        return "\n\nYOUR OWN PAST, a faint allusion is allowed:\n" + "\n".join(
            [f"- {self.identity}"] + ([f"- {self.all[first].knowledge}"] if first else []))
