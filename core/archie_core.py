"""A.R.C.H.I.E. Core v0.1 (CPU only): push-to-talk -> Whisper -> Gemini stream -> Pocket TTS.

The GPU stays free for the game. Run via START_ARCHIE_CORE.bat.
"""

import argparse
from collections import deque
import ctypes
from datetime import datetime
import functools
import itertools
import json
import logging
import os
from pathlib import Path
import queue
import random
import re
import sys
import threading
import time
from types import SimpleNamespace

import numpy as np

from archie_version import VERSION
from german import German
from lang import GERMAN
from ncc.server import Checklist
import hotkeys
from hotkeys import combo_down, key_down, key_name
from memories import WONDER
from progression import FINALE

HERE = Path(__file__).resolve().parent
DEFAULT_CONFIG = {
    "gemini_model": "gemini-3.5-flash-lite",
    "gemini_fallback_model": "gemini-3.1-flash-lite",  # used while the first one is overloaded, "" = off
    "gemini_thinking_level": "minimal",
    "gemini_max_output_tokens": 120,
    "tts_language": "english",
    "tts_voice": "voices/archie-release2.wav",  # A.R.C.H.I.E.'s own voice; falls back to stuart_bell
    "tts_threads": 2,
    "tts_quantize": False,
    "stt_engine": "parakeet",    # or "whisper"; the other stt_ values except stt_threads are only for Whisper
    "stt_model": "base",
    "stt_threads": 4,
    "stt_language": None,
    "stt_fallback_language": "de",
    "stt_min_language_prob": 0.7,
    "gemini_fallback_after_s": 2.0,  # silent for this long: ask the other model as well
    "mic_device": None,
    "use_mic": True,           # false: no microphone and no speech recognition, see SETUP.bat
    "output_device": None,
    "volume": 1.0,
    "key_talk": "NUMPAD0",     # hold to talk; all keys: choose them with KEYS.bat
    "key_stop": "NUMPADDOT",   # press to cut the answer off
    "key_pause": "PAUSE",      # Pause/Break key; combos like "RALT+P" work too
    "key_shard": "NUMPADMINUS",  # the last shard: a summary, pressed again the whole text
    "key_control": None,       # optional: one key, tap = pause/resume, hold = stop
    "hold_to_stop_s": 0.6,
    "completionist": "off",    # "together" or "only": the key key_next (Num +) tells the next step, see completionist.py
    "checklist": "off",        # "key": the key key_checklist (Num *) opens it in the browser; see ncc
    "filler_after_s": 1.8,
    "event_files": [
        r"C:\CyberVision\overwrite\bin\x64\plugins\cyber_engine_tweaks\mods\ArchieShardPopup\shard-events.jsonl",
        r"C:\Program Files (x86)\Steam\steamapps\common\Cyberpunk 2077\bin\x64\plugins\cyber_engine_tweaks\mods\ArchieShardPopup\shard-events.jsonl",
    ],
    "start_with_game": True,     # the mod starts the core together with the game
    "telemetry_port": 20770,     # DeepBide-Telemetry connects here, 0 = off
    "deepbide_search": [         # installed mods: --setup-deepbide and vehicle names
        r"C:\CyberVision\mods",
        r"C:\Program Files (x86)\Steam\steamapps\common\Cyberpunk 2077",
    ],
    "remark_max_age_s": 6,       # a remark that takes longer is dropped
    "evidence_max_age_s": 12,    # the same for the shard of a scanner job: the end of the job waits for it
    "closing_remark_max_age_s": 8,  # the same for the remark after a fight report
    "spontaneous_daily_max": 300,  # Gemini requests per day for remarks (free tier: about 500 in all)
    "reactions": {},             # older place for the values that are now in reactions.json
    "effect_preset": "swarm",    # options: see effects.py (compare with --try-effects)
    "effect_intonation": 1.8,    # dial for the melody of the voice, 1 = as spoken, 2 = most
    "effect_echo": 1.0,          # dial for all echoes, 0 = none, 1 = as designed, 2 = double
    "effect_echo_length": 1.0,   # dial for their length, 0.5 = half as long
    "effect_synthetic": 1.0,     # the same for the artificial shimmer; melody stays
    "effect_tweaks": {},         # single values on top of the preset, see effects.py
    "effects": {},               # v0.1 setting, only "enabled": false is still read
}
CLOSING_MAX_WORDS = 20  # the prompt asks for 14; what is far longer is dropped
MODEL_REST_S = 60  # after an error or a stall the other model goes first for this long

TRY_LINE = ("Good evening, Sir. Three hostiles on the second floor, and one of them is "
            "already regretting his career choices.")
WONDER_PAUSE_S = 1.6  # between his answer and what he adds to it, see Archie._wonder()
ANNOUNCEMENT_PAUSE_S = 1.2  # between the lines of a memory that comes back in several
AWAKENING_PAUSE_S = 0.6  # the same when he awakens, he says it in one go; the recordings have some silence of their own
AWAKENING_WAITS = ("Sir?", "How curious!")  # before these he does wait for a moment (m4mF)
FIRST_WORDS_AGAIN_S = 5  # after they were cut off
CITY_QUIET_S = 3  # so long nobody speaks before he goes on about his old map, if it did not follow his first words at once
ANNOUNCEMENT_LOST_S = 3  # silent this long without having been heard: something went wrong

# "memory" and "Speicher" alone may mean his memories, see memories.py
RAM_QUESTION = re.compile(
    r"\b(ram|quick[-\s]?hacks?)\b|\b(free|available|how much|frei\w*|verf(\u00fc|ue)gbar\w*|wie ?viel)\b.*\b(memory|speicher)\b", re.I)
RAM_LINES = (
    "You have {a} of {m} Quickhack RAM available, Sir.",
    "Quickhack RAM is at {a} out of {m}, Sir.",
    "{a} of {m} Quickhack RAM at your disposal, Sir.",
)
# "Lies mir das vor", "Kannst du den Shard vorlesen?", "Read that shard to me"
READ_REQUEST = re.compile(
    r"\bvor(zu)?lesen\b|\b(lies|lie\u00df|liest|lese|les)\b.*\bvor\b"
    r"|\bread\b.*\b(it|this|that|shard|chip|aloud|out loud)\b"
    # "Shard" as the speech recognition mishears it, plus anything like "vor" or "lesen"
    r"|\b(shards?|scha(rd|rt|d|t|tt|ble)s?|splitter|chip)\b.*\b(da)?(vor\w*|lesen)\b", re.I)
# "Fass mir den letzten Shard zusammen", "What was the last shard about?", "Last shard, please"
SUMMARY_REQUEST = re.compile(
    r"^(?=.*\b(?:shards?|splitters?|chip)\b).*(?:\bzusammen(?:fass|gefasst)\w*|\bfass\w*\b.*\bzusammen\b|\bsummar\w+|\bsum\b.*\bup\b)"
    r"|^\W*(?:archie\W+)?(?:(?:the|my|der|den|mein\w*)\s+)?(?:last|latest|letzte\w*)\s+(?:shard|splitter|chip)(?:\W+(?:please|bitte))?\W*$"
    r"|^(?!.*\b(?:think|mean|denk\w*|h\u00e4lts\w*|meins\w*)\b).*\b(?:what|worum|was)\b.*\b(?:last|latest|letzte\w*|this|the|dem|diesem|im)\s+(?:shard|splitter|chip)"
    r"(?:\s+(?:about|say|says|said|steht|stand|drin|geht|ging))*\W*$", re.I)
# The shard about the Relic that speaks of chatbots, in the English and the German game. His remark on it comes once per start
RELIC_SHARD = re.compile(r"\b(?:sophisticated chatbots|fortgeschrittenen Chatbots)\b", re.I)
CHATBOT = re.compile(r"\bchat\W?bots?\b", re.I)
SHARD_WORD = re.compile(r"\b(?:shards?|splitters?|chip)\b", re.I)
DOOR_EVERY_S, DOOR_MAX_S = 5, 600  # how often he looks whether V is at the last door, and how long it is worth saying
NEXT_SHARD_LINES = ("And the next shard reads:", "The next shard, in short:", "On to the next shard, Sir:")
NEXT_SHARD_PAUSE_S = 0.8
NEXT_SHARD = "And the next shard, please."  # in the request and in his memory of the conversation
# The same for the technical data of the Relic 2.0 prototype: its project code and the version of Soulkiller, alike in every language
PROTOTYPE_SHARD = re.compile(r"\bM-AH-76\b|\b2\.311\.8\b")
PROTOTYPE = re.compile(r"\b(?:relic|protot[iy]p\w*)\b", re.I)
CRASHED = re.compile(r"\b(?:crash\w*|cause|abst[u\u00fc]rz\w*|abgest[u\u00fc]rzt\w*|ursache|versag\w*|fail\w*|ausf[a\u00e4]ll\w*|ausgefallen)\b", re.I)
LONG_TOKENS = 1500        # for what may be longer than two sentences, English and German together
SHORT_SHARD_WORDS = 25    # read out as it is, a summary would not be shorter
SHARD_MAX_CHARS = 8000    # of a shard go into the request
NO_RAM_LINES = (
    "I have no live RAM reading at the moment, Sir.",
    "No current RAM reading reaches me, Sir.",
)



def load_config():
    config = dict(DEFAULT_CONFIG)
    path = HERE / "config.json"
    if path.is_file():
        config.update(json.loads(path.read_text(encoding="utf-8-sig")))
    key = os.environ.get("GEMINI_API_KEY", "").strip() or str(config.get("gemini_api_key") or "").strip()
    config["gemini_api_key"] = key
    return config


def save_settings(file="config.json", **changes):
    """Changes these entries in config.json (or another settings file) and nothing else."""
    path = HERE / file
    settings = json.loads(path.read_text(encoding="utf-8-sig")) if path.is_file() else {}
    settings.update(changes)
    part = path.with_suffix(".tmp")
    part.write_text(json.dumps(settings, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    part.replace(path)


def set_voice(voice):
    if voice.lower().endswith(".wav") and not (HERE / voice).is_file():
        print(f"{voice} does not exist, nothing was changed.")
        return 1
    voice = voice.replace("\\", "/")
    save_settings(tts_voice=voice)
    print(f"Voice from the next start on: {voice}")
    return 0


def set_effect(name, dials):
    from effects import PRESETS
    if name not in PRESETS:
        print(f"There is no effect {name}, nothing was changed. Available: {', '.join(PRESETS)}")
        return 1
    save_settings(effect_preset=name, **dials)
    print(f"Effect from the next start on: {name}" + "".join(f", {k} {v}" for k, v in dials.items()))
    return 0


def try_voices(config, voices):
    """The same line in each voice, with the effect from config.json, as spoken and a little livelier."""
    import numpy as np
    from scipy.io import wavfile
    from intonation import pitch, spread
    from speech import PocketVoice
    out = HERE / "voices-test"
    out.mkdir(exist_ok=True)
    for name in voices:
        if name.lower().endswith(".wav") and not (HERE / name).is_file():
            print(f"{name} does not exist.")
            return 1
        voice = PocketVoice(config["tts_language"], name, config["tts_threads"])
        takes = [voice.synthesize(TRY_LINE) for _ in range(3)]  # every take comes out a little different
        logging.info("%s | pitch varies by %.1f semitones", name,
                     np.mean([spread(pitch(take.astype(np.float64), voice.rate)) for take in takes]))
        for amount in (1.0, 1.2):
            clip = make_effects(voice.rate, dict(config, effect_intonation=amount)).process(takes[0])
            path = out / f"{Path(name).stem}-intonation-{amount}.wav"
            wavfile.write(path, voice.rate, (clip * 32767).astype(np.int16))
            logging.info("Saved: voices-test\\%s", path.name)
    return 0


def make_effects(rate, config, preset=None):
    from effects import VoiceEffects
    tweaks = {"echo": config.get("effect_echo", 1.0), "synthetic": config.get("effect_synthetic", 1.0),
              "intonation": config.get("effect_intonation", 1.0),
              "echo_length": config.get("effect_echo_length", 1.0),
              **(config.get("effect_tweaks") or {})}
    legacy = config.get("effects") or {}
    if legacy.get("enabled") is False:
        tweaks["enabled"] = False
    return VoiceEffects(rate, tweaks, preset=preset or config.get("effect_preset") or "swarm")


def lower_priority():
    if os.name == "nt":
        BELOW_NORMAL = 0x00004000
        ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), BELOW_NORMAL)


def short_error(error):
    code = getattr(error, "code", None)
    return {503: "overloaded (HTTP 503)", 429: "limit reached (HTTP 429)"}.get(
        code, f"HTTP {code}" if code else str(error) or type(error).__name__)


class Announcement:
    """A memory being announced. Heard means: up to the middle of its last line."""

    def __init__(self, name, playthrough, generation, lines, asked=False, told=False):
        self.name, self.playthrough, self.generation, self.lines = name, playthrough, generation, lines
        self.asked = asked
        self.told = told  # not announced but told, see johnny.py
        self.begun, self.heard = threading.Event(), threading.Event()
        self.silent_since = None
        self.in_call = False  # begun while a call was open, see Archie._call_silence()
        self.question = None  # V asked for it
        self.done = {}        # line -> set once it was heard, for what goes on where it was cut off
        self.goes_on = False
        self.following = None  # the announcement that is lined up right behind this one

    def marks(self, line, samples):
        done = [(int(samples * 0.8), self.done.setdefault(line, threading.Event()))] if self.name == FINALE or self.goes_on else []
        return [(1, self.begun)] + done + [(samples // 2, self.heard)] * (line == self.lines[-1])

    def heard_lines(self):
        """In order, up to the first one that was cut off."""
        return list(itertools.takewhile(lambda line: line in self.done and self.done[line].is_set(), self.lines))


def shard_key(shard):
    return (shard["title"], shard["text"]) if shard else None


class ShardPart:
    """A shard he sums up or reads aloud. ready: the words are there, begun: the first one was heard, ended: the last one."""

    def __init__(self, shard, generation, whole, following, previous):
        self.shard, self.key, self.generation = shard, shard_key(shard), generation
        self.whole, self.following, self.previous = whole, following, previous  # word for word; lined up behind another one
        self.ready, self.begun, self.ended = threading.Event(), threading.Event(), threading.Event()
        self.lines = self.rendered = 0

    def marks(self, line, samples):
        """Called once for each line, in their order."""
        self.rendered += 1
        return [(1, self.begun)] * (self.rendered == 1) + [(samples, self.ended)] * (self.rendered == self.lines)


class Archie:
    summed_up = None   # the ShardPart of the last summary: once it was heard, the key reads that shard aloud
    shard_parts = ()
    chatbot_said = prototype_said = False  # his remarks on two shards about the Relic
    knowledge = None
    door_since = None  # V may stand at the door behind which a job is lost, see _last_chance()
    door_looked, door_victim = float("-inf"), None
    LONG_HOLD_S = 180  # his thoughts on Johnny: they are worth waiting for the end of a call
    CALM_S = 3         # and nobody has spoken for so long before he goes on
    CALL_SILENCE_S = 20  # a call may stay open for a whole mission: after so long without a word a memory comes back in it
    # Placide says no more until the mall, and the mod reports this job only once V has left his hotel (v44)
    CALL_SILENCE_FOR = {"12_handwriting": 5}
    call_silent_since = None
    FINALE_QUIET_S = 25  # his whole story: nobody has said a word for so long before he begins or goes on
    LAST_QUEST, LAST_QUEST_S = "My Way", 15 * 60  # it comes after this quest, but no longer than that is waited for it
    PAUSE_S = 2.6   # between two parts of it
    BRIDGES = ("As I was saying, Sir.", "Where was I? Ah, yes.", "To continue, Sir.")
    busy_at = float("-inf")  # when somebody last said something to or through him
    HOLD_S = 30     # what he had to say is still worth saying this long after Johnny cut in
    city_rest = None  # (playthrough, line) where the words on his old map go on, see _city_lines()
    held_since = None
    warning_until = calm_at = 0.0
    scene_since = None  # see _no_time_to_greet()
    hush_lock = threading.RLock()
    german = German()  # its subtitles, off until the mod reports the language, see german.py
    aside = None  # (generation, kind) of the remark he is about to make or making on his own, see hush()

    def __init__(self, config, use_mic=True):
        from audio_io import Player, PushToTalkRecorder
        from completionist import Completionist
        from diary import Diary
        from game_state import GameState
        from garage import Garage
        from knowledge import Firsts, Knowledge
        from landfill import Landfill
        from job_advice import JobAdvice
        from johnny import JohnnyThoughts
        from persona import FILLER_LINES, LOW_HEALTH_LINES
        from gemini_budget import GeminiBudget
        from greeting import Greeting
        from memories import Memories, load as load_memories, load_chat
        from menu_settings import MenuSettings
        from progression import Progression
        from recordings import load as load_recordings
        from server_scene import ServerScene
        from book_scene import BookScene
        from reactions import Reactor, SettingsFile
        from telemetry import GameFacts, TelemetryServer
        from vehicles import VehicleNames
        from llm_gemini import GeminiLLM, NO_KEY
        from speech import PocketVoice, load_recognizer
        from subtitles import Subtitles

        self.config = config
        if not config["gemini_api_key"]:
            logging.warning("No Gemini key found (GEMINI_API_KEY or config.json). A.R.C.H.I.E. cannot answer or comment, only the "
                            "completionist works without it. To enter a key: SETUP.bat.")
        self.llm = GeminiLLM(config["gemini_api_key"] or NO_KEY, config["gemini_model"],
                             config["gemini_thinking_level"], config["gemini_max_output_tokens"])
        self.llms = [self.llm]
        if config.get("gemini_fallback_model") and config["gemini_fallback_model"] != config["gemini_model"] and config["gemini_api_key"]:
            self.llms.append(GeminiLLM(config["gemini_api_key"], config["gemini_fallback_model"],
                                       config["gemini_thinking_level"], config["gemini_max_output_tokens"]))
        self.voice = PocketVoice(config["tts_language"], config["tts_voice"],
                                 config["tts_threads"], config["tts_quantize"])
        self.effects = make_effects(self.voice.rate, config)
        logging.info("Effect | %s, intonation %s", config.get("effect_preset") or "swarm", self.effects.intonation)
        self.recordings = load_recordings(HERE / "lore" / "recordings", config, self.voice.rate)
        self.player = Player(self.voice.rate, config["output_device"], config["volume"])
        self.facts = GameFacts()
        self.facts.vehicles = VehicleNames(config["deepbide_search"])
        memories = load_memories(HERE / "lore" / "memories")
        self.progression = Progression(SettingsFile(HERE / "progression.json"),
                                       HERE / "logs" / "progression-state.json",
                                       {name: memory.needs for name, memory in memories.items()})
        self.game = GameState(config["event_files"], self.facts, self.progression.allows)
        self.german = German(HERE / "lore" / "subtitles_de.json")
        self.subtitles = Subtitles(self.game.candidates, self.player.stream.latency, self.german)
        self.landfill = Landfill(self.game.candidates, config["output_device"], lambda: self.player.volume, self._first_words)
        self.garage = Garage(self.game.candidates, self.facts.vehicles, HERE / "logs" / "recent-vehicles.json")
        self.facts.vehicles.on_drive = self.garage.drove
        self.job_advice = JobAdvice(self.game.candidates, HERE / "known_jobs.json")
        self.completionist = Completionist(self.job_advice, HERE / "completionist.json")
        self.checklist = Checklist(self._german_page, store=HERE / "save-copies")
        self.lost = None  # (generation, playthrough, jobs) while he says what V has lost
        self.stt = load_recognizer(config) if use_mic else None
        self.mic = None
        if use_mic:
            try:
                self.mic = PushToTalkRecorder(config["mic_device"])
            except Exception as error:  # noqa: BLE001 - unplugged or none at all: he still talks and reads typed text
                logging.warning("Microphone not usable (%s). Text input only. To choose again: delete \"mic_device\" "
                                "from config.json and run SETUP.bat.", error)
        self.history = deque(maxlen=12)
        self.sentences = queue.Queue()
        self.generation = 0
        self.cancel = threading.Event()
        self.listening = False   # talk key held, or speech recognition still running
        self.answering = 0       # answers and remarks being produced right now
        self.busy_lock = threading.Lock()
        self.remarks = deque(maxlen=12)
        self.fillers = [(line, self.render(line)) for line in FILLER_LINES]
        self.warnings = [(line, self.render(line)) for line in LOW_HEALTH_LINES]
        threading.Thread(target=self.tts_worker, daemon=True).start()
        for llm in self.llms if config["gemini_api_key"] else ():
            threading.Thread(target=llm.warm_up, daemon=True).start()
        self.budget = GeminiBudget(HERE / "logs" / "gemini-usage.json", config["spontaneous_daily_max"])
        logging.info("Gemini | %d requests today, %d of them for his own comments (at most %d)",
                     self.budget.total, self.budget.spontaneous, self.budget.spontaneous_max)
        self.knowledge = Knowledge(HERE / "lore" / "places.json")
        self.firsts = Firsts(HERE / "logs" / "first-times.json",
                             lambda: "route" if self.only_completionist() else self.progression.playthrough[0])
        self.reaction_settings = SettingsFile(HERE / "reactions.json", config.get("reactions"))
        self.reactor = Reactor(self.facts, self.warn_low_health, self.report_fight, self.remark,
                               self.reaction_settings.changed(), story=self.game.in_story,
                               read_shard=self.read_new_shard, allows=self.progression.allows,
                               waking=lambda: self.progression.waking or self.server_scene.busy() or self.book_scene.busy() or self.johnny.busy(),
                               recalling=lambda: bool(self.progression.pending() or self.progression.city_line()),
                               settling=lambda: self.progression.settling, sensitive=self.job_advice.sensitive,
                               talking=lambda: self.game.conversation() > 0, johnny=self.game.johnny, absorbed=lambda: self.johnny.busy(),
                               story_job=self.job_advice.story, flashback=self.game.flashback,
                               is_new=self._is_new, remember=self._remember_once,
                               fought=lambda fight: self.diary.fight(fight, self._place()))
        self.diary = Diary(HERE / "logs" / "diary.json", lambda: self.progression.playthrough)
        self.memories = Memories(memories, self.progression,
                                 (HERE / "lore" / "identity.txt").read_text(encoding="utf-8-sig").strip(),
                                 load_chat(HERE / "lore" / "chat_replies.json"))
        self.greeting = Greeting(HERE / "logs" / "last-played.json", self.progression)
        self.server_scene = ServerScene(self, HERE / "lore" / "recordings" / "rain.wav")
        self.book_scene = BookScene(self)
        self.johnny = JohnnyThoughts(self)
        self.announced_at = float("-inf")
        self.announcement = None  # the memory being announced right now
        self.announce_lock = threading.Lock()
        self.progression.on_switch = self._other_playthrough
        self.summaries = {}  # (title, text) of a shard -> what he said about it
        self.menu_keys = hotkeys.MenuKeys(HERE / "logs" / "menu-keys.json", save_settings)
        self.menu_settings = MenuSettings(HERE / "logs" / "menu-settings.json", save_settings,
                                          functools.partial(save_settings, "reactions.json"),
                                          functools.partial(save_settings, "progression.json"))
        self.game.on_event = self._game_event
        self.game.on_talk = self.hush
        self.set_completionist(config.get("completionist"))
        self.checklist.set_mode(config.get("checklist"))
        if config.get("telemetry_port"):
            try:
                TelemetryServer(self.facts, self._telemetry_event, config["telemetry_port"])
                logging.info("DeepBide | waiting for the game (port %s)", config["telemetry_port"])
                threading.Thread(target=self.reaction_loop, name="Reactions", daemon=True).start()
            except OSError as error:
                logging.warning("DeepBide | port %s is in use (%s). Is A.R.C.H.I.E. already running in "
                                "another window?", config["telemetry_port"], error)

    # --- speech output -------------------------------------------------
    flashback = False  # as of the last look, see _in_flashback
    answer_clips = {}  # finished lines of the completionist, see _prepare_answers
    completionist = SimpleNamespace(mode="off")
    landfill = None
    unheard = None  # a remark that must not get lost and has not sounded yet: text, kind, event, since

    def render(self, text):
        return self.effects.process(self.voice.synthesize(text, self.cancel))

    def say(self, text, clip, marks=()):
        """Queues a finished clip together with its subtitle."""
        self.player.enqueue(clip, [*marks, *self.subtitles.marks(text, clip)])

    def tts_worker(self):
        from effects import trim_silence
        from text_tools import ReadAloud
        while True:
            generation, text, asked_at, *announcement = self.sentences.get()
            if generation != self.generation or self.game.flashback():
                continue
            if isinstance(text, float):  # a pause, in seconds
                self.player.enqueue(np.zeros(int(text * self.voice.rate), np.float32))
                continue
            started = time.perf_counter()
            self._busy(1)
            try:
                clip = self.recordings.get(text) if announcement else None
                if clip is None:
                    clip = self.render(text)
                if isinstance(text, ReadAloud):
                    clip = trim_silence(clip, self.voice.rate)
            finally:
                self._busy(-1)
            if generation != self.generation or self.cancel.is_set() or self.game.flashback():
                continue
            if announcement:
                self.say(text, clip, announcement[0].marks(text, len(clip)))
            else:
                self.say(text, clip)
                if self.unheard and self.unheard[0] == text:
                    self.unheard = None
            logging.info("TIMING | TTS %.2f s for %.1f s of audio | %.2f s since the question",
                         time.perf_counter() - started, len(clip) / self.voice.rate,
                         time.perf_counter() - asked_at)

    def _in_the_way(self, kind):
        """Would a remark of this kind disturb a conversation? The advice to mind the answers must come before it,
        the others go on when somebody merely says something nearby."""
        return self.game.conversation() >= (1 if kind == "mind_words" else 2)

    def hush(self):
        """Somebody begins to talk while he speaks: he falls silent. Called often, also on every report of the mod."""
        with self.hush_lock:
            if self._in_flashback():
                return
            self._hush_remark()
            self._make_way()

    def _in_flashback(self):
        """In a memory of Johnny's there is no A.R.C.H.I.E.: whatever he is saying or about to say ends, for good."""
        now, before = self.game.flashback(), self.flashback
        self.flashback = now
        if now != before:
            logging.info("Flashback | %s", "V is somebody else, not a word from now on" if now else "over, he is back")
        if now:
            if not before or self.player.busy() or not self.sentences.empty():
                self.warning_until = 0
                self.interrupt(fade=True)
            if self.player.held:
                self.player.release()
            self.aside = self.held_since = None
            self.greeting.talked()  # afterwards it would come too late
        return now

    def _make_way(self):
        """Not a word while Johnny speaks, whatever it is: an answer, a memory, a report. He goes on afterwards, from
        the start of the sentence, unless it took too long. Only the health warning is heard.
        His thoughts on Johnny make way for every conversation of V's and for a call in the same manner, a memory
        that comes back during an open call for whoever speaks up in it."""
        now = time.monotonic()
        story = self._telling_story()
        thoughts = story or self.johnny.speaking()
        in_call = bool(self.announcement and self.announcement.in_call)
        if (thoughts and self.game.conversation() >= (1 if self.player.held else 2)
                or in_call and self.game.conversation() and not self.game.open_call()
                or story and self.facts.get("COMBAT_STATE").get("in_combat") is True):
            self.calm_at = now + self.CALM_S
        if not (self.game.johnny() or (thoughts or in_call) and now < self.calm_at) or now < self.warning_until:
            if self.player.held:
                self.player.release()
            self.held_since = None
            return
        waiting = self.player.busy() or not self.sentences.empty()
        if not self.player.held:
            self.player.hold()
            self.subtitles.clear()
            if waiting:
                logging.info("Held back, %s", "Johnny speaks" if self.game.johnny() else "a conversation comes first")
        if not waiting:
            self.held_since = None
        elif self.held_since is None:
            self.held_since = now
        elif now - self.held_since > (self.LONG_HOLD_S if thoughts else self.HOLD_S):
            self.held_since = None
            logging.info("Not said, it took too long")
            self.interrupt()

    def _telling_story(self):
        """He is in the middle of his whole story. It takes minutes, so whatever happens around V goes first."""
        now = self.announcement
        return bool(now and now.name == FINALE and now.generation == self.generation)

    def _hush_remark(self):
        aside = self.aside
        if not aside:
            return
        if aside[0] != self.generation or not (self.answering or self.player.busy() or not self.sentences.empty()):
            self.aside = None  # over, or something else is being said
        elif aside[1] != "johnny" and self._in_the_way(aside[1]):
            self.aside = None
            logging.info("Comment broken off (%s), a conversation has begun", aside[1])
            self.interrupt(fade=True)

    def interrupt(self, fade=False):
        self.generation += 1
        remark, self.unheard = self.unheard, None
        if remark:  # cut off before its first sound
            logging.info("Comment postponed, the conversation comes first")
            self.reactor.again(*remark[1:])
        self.cancel.set()
        (self.player.fade_out if fade else self.player.stop)()
        self.subtitles.clear()
        while not self.sentences.empty():
            try:
                self.sentences.get_nowait()
            except queue.Empty:
                break

    def stop_speaking(self):
        """The operator pressed stop: an announcement that had begun counts as heard."""
        self._settle_announcement(stopped=True)
        self.unheard = None
        self.interrupt()

    def _busy(self, change):
        with self.busy_lock:
            self.answering += change

    # --- spontaneous reactions ------------------------------------------
    def occupied(self):
        """True while the operator talks or A.R.C.H.I.E. is already answering."""
        return bool(self.listening or self.answering or self.player.paused
                    or self.player.busy() or not self.sentences.empty())

    def reaction_loop(self):
        ticks = 0
        while True:
            time.sleep(0.25)
            ticks += 1
            try:
                settings = self.reaction_settings.changed() if ticks % 8 == 0 else None
                if settings is not None:
                    self.reactor.configure(settings)
                    logging.info("Comments | new settings from reactions.json applied")
                if ticks % 8 == 0:
                    self.progression.refresh()
                self.hush()
                if not self.only_completionist():
                    self.reactor.tick()
                self._settle_announcement()
                if ticks % 4 == 0 and not self.flashback:
                    self.tell_lost()
                if self.flashback or self.only_completionist():
                    continue
                self.server_scene.tick()
                self.book_scene.tick()
                self.johnny.tick()
                if ticks % 4 == 0 and not self.server_scene.busy() and not self.book_scene.busy():
                    self.welcome_back()
                    self.announce_memory()
            except Exception:
                logging.exception("Error in the reaction logic")

    def _place(self):
        from telemetry import district_name
        return district_name(self.facts.get("CURRENT_DISTRICT"))

    def _telemetry_event(self, kind, payload):
        if kind in ("CONNECTED", "DISCONNECTED") or (kind == "MENU_STATE" and payload.get("is_loading") is True):
            if self._telling_story():
                self.interrupt()  # goes on afterwards, if it is still the same playthrough
            self.progression.loading()
            self.server_scene.reset()
            self.book_scene.reset()
            self.johnny.reset()
        self.reactor.observe(kind, payload)

    # --- the completionist, see completionist.py ------------------------
    def only_completionist(self):
        """V wants the route and nothing else: no A.R.C.H.I.E., so no remarks, no memories, no answers, no requests."""
        return self.completionist.mode == "only"

    def set_completionist(self, mode):
        from completionist import MODES
        mode = mode if mode in MODES else "off"
        before, self.completionist.mode = self.completionist.mode, mode
        self.job_advice.route = self.completionist.first if mode == "together" else None
        if mode == before:
            return
        logging.info("Completionist | %s", {"off": "off", "together": "on, together with A.R.C.H.I.E.",
                                            "only": "on, and nothing else: A.R.C.H.I.E. himself is silent"}[mode])
        if "only" in (mode, before):
            self.interrupt()  # whatever he was about to say belongs to the other mode
            self.greeting.talked()
        if mode != "off":
            threading.Thread(target=self._prepare_answers, name="Completionist", daemon=True).start()

    def _prepare_answers(self):
        """In a conversation the answer has to come at once, so its few lines are made beforehand."""
        from completionist import ANSWERS
        for line in ANSWERS:
            while self.occupied():
                time.sleep(0.2)
            if line not in self.answer_clips:
                self.answer_clips[line] = self.effects.process(self.voice.synthesize(line))

    def _german_page(self):
        """The checklist follows the game's subtitles, before the game has reported them it follows Windows."""
        return self.german.on if self.german.reported else GERMAN

    def _last_chance(self):
        """Double Life has begun, but V still stands outside Judy's door and can turn back (m4mF saw it, 2027-01-01). Known at once,
        from the open jobs: the next save may only come once V has gone in. Said once, and again if V comes back from an older save."""
        from job_advice import LAST_DOOR
        now = time.monotonic()
        if now - self.door_looked < DOOR_EVERY_S:
            return None
        self.door_looked = now
        current = self.job_advice.read() if self.checklist.mode != "off" or self.completionist.mode != "off" else None
        if not current or not current[0]:
            return None
        job, victim = LAST_DOOR
        if job not in {open_["id"] for open_ in current[0]}:
            self.door_since = None
            if job not in current[1]:
                self.firsts.forget("door", victim)
            return None
        self.door_since = self.door_since or now
        if victim in current[1] or now - self.door_since > DOOR_MAX_S or not self.firsts.new("door", victim):
            return None
        return victim

    def tell_lost(self):
        """The checklist has found a job V has lost for good, or is about to lose: he says so once, in the next quiet moment. Cut off, he says it again."""
        if self.lost:
            generation, playthrough, jobs = self.lost
            if generation == self.generation:
                if self.occupied():
                    return
                door = next((job.removeprefix("door:") for job in jobs if job.startswith("door:")), None)
                if door:
                    self.firsts.add("door", door)
                    jobs = [f"soon:{door}"]  # the same, the checklist need not say it once more
                if playthrough:
                    self.checklist.told(playthrough, jobs)
            self.lost = None
        news = self.checklist.news
        if not self.door_victim:
            self.door_victim = self._last_chance()
        if (not (news or self.door_victim) or self.player.volume <= 0 or self.occupied() or not (self.only_completionist() or self.progression.active)
                or not self.game.in_world() or not self.game.in_free_roam() or self.game.conversation() > 0
                or self.facts.get("COMBAT_STATE").get("in_combat") is True or self.facts.get("MENU_STATE").get("is_menu") is True
                or not self.only_completionist() and not self.reactor.peaceful(certain=False)):
            return
        from ncc.guard import LOST, SEVERAL, WHICH_SAVE, SHOWN
        playthrough, jobs, clean = news or (None, {}, None)
        door, self.door_victim, self.door_looked = self.door_victim, None, float("-inf")
        if door:
            from completionist import AT_THE_DOOR, DO
            lines, jobs = [DO.format(job=self.job_advice.known[door]["title"]), AT_THE_DOOR], [f"door:{door}"]
        elif isinstance(clean, str):  # not lost yet: the job that would close it
            from completionist import DO, DO_BEFORE
            lines = [DO.format(job=next(iter(jobs.values()))), DO_BEFORE.format(other=clean)]
        else:
            lines = [LOST.format(job=next(iter(jobs.values()))) if len(jobs) == 1 else SEVERAL, WHICH_SAVE if clean else SHOWN]
        logging.info("Checklist | %s", " ".join(lines))
        self.cancel.clear()
        self.reactor.spoke()
        for line in lines:
            self.sentences.put((self.generation, line, time.perf_counter()))
        self.lost = (self.generation, playthrough, list(jobs))

    def next_step(self):
        """The key, or the word "Completionist": which answer in a conversation, otherwise what comes next."""
        if self.completionist.mode == "off":
            return
        if self.game.flashback() or not self.game.in_world():
            logging.info("Completionist | asked, but %s", "this is a memory of Johnny's" if self.game.flashback() else "no save is loaded")
            return
        if self.landfill and self.landfill.clip is not None:
            return  # V is just waking up at the landfill, that moment belongs to the error
        self.greeting.talked()
        self._settle_announcement()
        if not (self.progression.waking and self.announcement):  # his very first words are not cut off
            self.interrupt()
            self.cancel.clear()
            self._settle_announcement()
        threading.Thread(target=self._say_next_step, args=(self.generation,), daemon=True).start()

    def _say_next_step(self, generation):
        from telemetry import district_path
        self._busy(1)
        try:
            here = next(iter(district_path(self.facts.get("CURRENT_DISTRICT"))), None)
            fight = self.facts.get("COMBAT_STATE").get("in_combat") is True
            lines, answer = self.completionist.speak(self.game.conversation() == 2, here)
            if fight and not answer:
                logging.info("Completionist | asked in a fight, nothing is said")
                return
            logging.info("Completionist | %s", " ".join(lines))
            if not answer:
                for line in lines:
                    self.sentences.put((generation, line, time.perf_counter()))
                return
            clip = self.answer_clips.get(lines[0])
            if clip is None:
                clip = self.effects.process(self.voice.synthesize(lines[0]))
            if generation != self.generation or self.game.flashback():
                return
            # Heard although a conversation is open, also one with Johnny: V has asked for it.
            self.warning_until = time.monotonic() + len(clip) / self.voice.rate + 0.5
            self.player.release()
            self.say(lines[0], clip)
        except Exception:
            logging.exception("Error in the completionist")
        finally:
            self._busy(-1)

    def _other_playthrough(self):
        """Nothing said or read in one playthrough is known in another."""
        self.interrupt()
        self.history.clear()
        self.remarks.clear()
        self.game.last_shard = None
        self.memories.reset()

    def _no_time_to_greet(self):
        """The save leads right into a scene, a talk, a call or a fight. A scene of a moment is only the game loading."""
        game, now = self.game, time.monotonic()
        if not game.in_world():
            self.scene_since = None
            return False
        self.scene_since = (self.scene_since or now) if game.in_story() else None
        return (self.reactor.silent() or self.johnny.busy() or game.johnny() or game.conversation() == 2 and not game.in_story()
                or self.scene_since is not None and now - self.scene_since >= 4 or game.in_call()
                or self.facts.get("COMBAT_STATE").get("in_combat") is True)

    def welcome_back(self):
        """Once per run, in the first quiet moment after loading. See greeting.py."""
        if self.progression.active and self._no_time_to_greet():
            if not self.greeting.done:
                logging.info("Greeting | left out, the story comes first")
            self.greeting.talked()  # afterwards it would come too late
        line = self.greeting.tick(
            free=(self.player.volume > 0 and not self.occupied() and self.game.in_free_roam()
                  and self.reactor.peaceful(certain=False)),
            wanted=self.reactor.s["welcome_back"] is not False)
        if not line:
            return
        self.cancel.clear()
        self.reactor.spoke()
        logging.info("A.R.C.H.I.E. (greeting) | %s", line)
        self.history.append(("user", "[The operator just returned, and you greeted them on your own.]"))
        self.history.append(("model", line))
        self.sentences.put((self.generation, line, time.perf_counter()))

    def _call_silence(self):
        """For how many seconds nobody has spoken in an open call. V is on the phone, but nobody has said a word for a while (m4mF, 2026-12-27: after "M'ap Tann Pèlen"
        Placide stays on the line all the way through the mall). Has to be asked regularly, time in a menu does not count."""
        if not (self.game.open_call() and self.reactor.peaceful(open_call=True)):
            self.call_silent_since = None
            return 0
        self.call_silent_since = self.call_silent_since or time.monotonic()
        return time.monotonic() - self.call_silent_since

    def announce_memory(self, asked=False):
        """Once per recovered memory, one after the other, and only in a calm moment. The gaps between
        comments do not apply. Only what was really heard is ticked off, see _settle_announcement.
        His first words do not wait for silence: nothing else is said before them.
        An open call is calm enough as well once it has fallen silent, but only for a memory.
        asked: V spoke to him before he had said them, so they come at once. Returns whether he speaks."""
        silence = 0 if asked else self._call_silence()
        if self.occupied():
            self.busy_at = time.monotonic()
        with self.announce_lock:
            waiting, waking = self.progression.pending(), self.progression.waking
            city = None if asked else self.progression.city_line()  # comes right after his first words
            if not (waiting or city) or self.announcement or self.player.volume <= 0:
                return False
            finale = not city and waiting[0] == FINALE
            silent_call = not (waking or city or finale) and silence >= self.CALL_SILENCE_FOR.get(waiting[0], self.CALL_SILENCE_S)
            if not asked:
                if not self.progression.ready_to_announce() or self.occupied() or self.johnny.lingers():
                    return False
                if not silent_call and (
                        not self.game.in_free_roam(at_home=waking or bool(city))  # V wakes up in the apartment
                        or not (self.reactor.peaceful() if waking or city else self.reactor.calm(20))):
                    return False
                if city and city != "updated" and time.monotonic() - self.busy_at < CITY_QUIET_S:
                    return False
                gap = (FIRST_WORDS_AGAIN_S if waking or city
                       else 0 if finale and self.progression.finale_at else float(self.progression.s["announce_gap_s"]))
                if finale and (time.monotonic() - self.busy_at < self.FINALE_QUIET_S
                               or self.reactor.own_quest_open(self.LAST_QUEST, self.LAST_QUEST_S)):
                    return False
                if time.monotonic() - self.announced_at < gap:
                    return False
            self._announce(city or waiting[0], asked, silent_call)
            return True

    def _announce(self, name, asked, silent_call=False, question=None, resume=True):
        from persona import CITY_LINES
        generation = self.generation
        lines = self._city_lines(name) if name in CITY_LINES else self.memories.lines(name)
        if name == FINALE and resume and self.progression.finale_at in lines[1:]:
            lines = [random.choice(self.BRIDGES)] + lines[lines.index(self.progression.finale_at):]
        self.cancel.clear()
        self.announced_at = time.monotonic()
        self.reactor.spoke()
        self.announcement = Announcement(name, self.progression.playthrough[0], generation, lines, asked)
        self.announcement.in_call, self.announcement.question = silent_call, question
        if silent_call:
            logging.info("Memories | the call is open, but nobody has spoken for a while")
        logging.info("A.R.C.H.I.E. (%s) | %s", f"city data, {name}" if name in CITY_LINES else f"memory {name}", " ".join(lines))
        waking = self.progression.waking
        for number, line in enumerate(lines):
            if number:
                pause = self.PAUSE_S if name == FINALE and self.memories.slow(line) else ANNOUNCEMENT_PAUSE_S
                if name in CITY_LINES or waking and not line.startswith(AWAKENING_WAITS):
                    pause = AWAKENING_PAUSE_S
                self.sentences.put((generation, pause, time.perf_counter()))
            self.sentences.put((generation, line, time.perf_counter(), self.announcement))
        self.announcement.goes_on = name in CITY_LINES
        # Right behind his first words, in one go: his map is old. Spoken to before them, V gets the answer first.
        city = self.progression.city_line(after_first_words=True) if waking and not asked else None
        if city and city != "updated":
            self._line_up(city, generation)

    def _line_up(self, city, generation):
        """The words on his old map are queued at once, so that they are rendered while he still speaks."""
        lines = self._city_lines(city)
        following = Announcement(city, self.progression.playthrough[0], generation, lines)
        following.goes_on = True
        self.announcement.following = following
        logging.info("A.R.C.H.I.E. (city data, %s, in one go) | %s", city, " ".join(lines))
        for line in lines:
            self.sentences.put((generation, AWAKENING_PAUSE_S, time.perf_counter()))
            self.sentences.put((generation, line, time.perf_counter(), following))

    def _city_lines(self, name):
        """All of them, or if he was cut off: one line before that, so that it is clear again what he means."""
        from persona import CITY_LINES
        lines = list(CITY_LINES[name])
        playthrough, line = self.city_rest or (None, None)
        if playthrough == self.progression.playthrough[0] and line in lines[2:]:
            return [random.choice(self.BRIDGES)] + lines[lines.index(line) - 1:]
        return lines

    def _city_cut_off(self, now):
        """Remembers at which line, for the rest of this session."""
        told = [line for line in now.heard_lines() if line not in self.BRIDGES]
        if told:
            rest = now.lines[now.lines.index(told[-1]) + 1:]
            self.city_rest = (now.playthrough, rest[0]) if rest else None

    def tells(self, name, generation, lines):
        """A memory he tells at once as part of something longer. The caller queues the lines with what this returns."""
        self.announced_at = time.monotonic()
        self.announcement = Announcement(name, self.progression.playthrough[0], generation, lines, asked=True, told=True)
        return self.announcement

    def _wonder(self, generation, answer):
        """After an answer about his gaps or the old traces on the chip: what damaged him? He says it once, word for word."""
        if self.announcement or not self.reactor.peaceful():
            return
        lines = self.memories.wonders(answer)
        if lines:
            self._wonders_aloud(generation, lines, WONDER_PAUSE_S)

    def _wonders_aloud(self, generation, lines, pause=0.0, question=None):
        now = self.tells(WONDER, generation, lines)
        now.question = question
        logging.info("A.R.C.H.I.E. (adds) | %s", " ".join(lines))
        for number, line in enumerate(lines):
            self.sentences.put((generation, ANNOUNCEMENT_PAUSE_S if number else pause, time.perf_counter()))
            self.sentences.put((generation, line, time.perf_counter(), now))

    def _tell_whole(self, question):
        """V asks for his whole story: he tells it word for word, as often as V likes, without the language model."""
        wanted = self.memories.wants_whole(question)
        if not wanted or self.player.volume <= 0 or self.announcement:
            return False
        with self.announce_lock:
            self._announce(FINALE, True, question=question, resume=wanted == "resume")
        return True

    def _story_cut_off(self, now):
        """Remembers where he was. It goes on by itself unless it was only told once more."""
        lines = self.memories.lines(FINALE)
        told = [line for line in now.heard_lines() if line in lines]
        if told and lines.index(told[-1]) + 1 < len(lines):
            self.progression.finale_reached(lines[lines.index(told[-1]) + 1], now.playthrough)
        elif now.question and now.begun.is_set() and now.lines[0] == lines[0]:
            self.progression.finale_reached(None, now.playthrough)  # begun anew and cut off at once
        if told:
            self.history.append(("user", now.question or "[All your records are back, and you began to tell your whole story on your own.]"))
            self.history.append(("model", " ".join(told)))
        logging.info("Memories | his whole story was cut off after %d lines", len(told))

    def _settle_announcement(self, stopped=False):
        """Ticks the memory off once its announcement was heard. If it was cut off (health warning, talk key,
        another save, end of the game), it stays open and comes again in the next calm moment."""
        from persona import CITY_LINES
        now = self.announcement
        if not now:
            return
        begun, heard = now.begun.is_set(), now.heard.is_set()
        if not heard and not (stopped and begun):
            if self.occupied():
                now.silent_since = None
            elif now.silent_since is None:
                now.silent_since = time.monotonic()
            if now.generation == self.generation:
                calm = (self.reactor.peaceful() and self.game.in_free_roam(at_home=self.progression.waking or now.name in CITY_LINES)
                        or now.in_call and self.game.open_call() and self.reactor.peaceful(open_call=True))
                if not begun and not now.asked and not calm:
                    self.interrupt()  # the calm moment passed before he said a word
                elif now.silent_since is None or time.monotonic() - now.silent_since < ANNOUNCEMENT_LOST_S:
                    return
        with self.busy_lock:  # the stop key and the reaction loop may both get here
            if self.announcement is not now:
                return
            self.announcement = None
        if now.name in CITY_LINES:
            if heard or (stopped and begun):
                self.progression.city_told(now.name, now.playthrough)
                self.history.append(("user", "[You said this about your city data on your own.]"))
                self.history.append(("model", " ".join(now.lines)))
                self.city_rest = None
            else:
                self._city_cut_off(now)
            return
        if now.name == WONDER:
            if begun and now.playthrough == self.progression.playthrough[0]:
                self.memories.wondered(heard or stopped, now.playthrough)
                self.history.append(("user", now.question or "[You added this on your own.]"))
                self.history.append(("model", " ".join(now.lines)))
            return
        if heard or (stopped and begun):
            self.memories.announced(now.name, now.playthrough, now.told)
            if now.name == FINALE:
                self.progression.finale_reached(None, now.playthrough)
            self.history.append(("user", now.question or "[A part of your memory just came back, and you said so on your own.]"))
            self.history.append(("model", " ".join(now.lines)))
            logging.info("Memories | %s announced", now.name)
            if now.following and now.following.generation == self.generation and not stopped:
                self.announcement, self.announced_at = now.following, time.monotonic()
            return
        if now.name == FINALE:
            if now.playthrough == self.progression.playthrough[0]:
                self._story_cut_off(now)
        elif begun and now.playthrough == self.progression.playthrough[0]:
            self.memories.remind(now.name)
        logging.info("Memories | the announcement of %s was not heard, it comes again in a calm moment", now.name)

    def _first_words(self):
        self.cancel.clear()
        return self.render("Neural interface. I am"), self.voice.rate

    def _game_event(self, kind, event):
        if kind in ("KEYS", "SETTINGS"):
            try:
                if kind == "KEYS":
                    self.menu_keys.observe(event, load_config())
                else:
                    self.menu_settings.observe(event)
            except (OSError, ValueError) as error:
                logging.warning("Game menu | settings not saved: %s", error)
            return
        if kind == "LANGUAGE":
            self.german.language(event.get("subtitles"))
            return
        if kind == "CHOICES":
            self.completionist.observe(event)
            return
        if self.only_completionist():
            return
        if kind == "AWAKENING":
            if not self.game.flashback() and not self.progression.active and self.player.volume > 0 and not self.occupied():
                from awakening import first_sound
                self.cancel.clear()
                self.player.enqueue(first_sound(self.render("Neural interface. I am"), self.voice.rate))
                logging.info("A.R.C.H.I.E. | first sound at the landfill, speech fails")
            return
        if kind == "LANDFILL":
            if not self.progression.active or event.get("trial") is True:
                self.landfill.observe(event)
            return
        if kind == "PROGRESS":
            if self.game.in_world():  # in the main menu the game reports a placeholder character
                self.progression.observe(event)
            return
        if kind == "SERVER":
            self.server_scene.observe(event.get("step"))
            return
        if kind == "BOOK":
            self.book_scene.observe(event)
            return
        if kind == "JOHNNY_TALK":
            self.johnny.observe(event)
            return
        if kind == "JOB" and self.progression.active and not self.game.flashback():
            self.diary.job(event, self._place())
        self.reactor.observe(kind, event)
        if kind == "SHARD_POPUP":
            self.johnny.shard_opened()
        if kind == "SHARD_POPUP" and not self.game.flashback():
            self.next_shard()

    def warn_low_health(self):
        """Has priority over anything A.R.C.H.I.E. is saying, but not over the operator or his first words."""
        if self.listening or self.player.paused or self.progression.waking or self.game.flashback() or self.only_completionist():
            return False
        if self.player.busy() or self.announcement:
            self.interrupt()
        logging.info("A.R.C.H.I.E. (unprompted) | Warning: low health")
        text, clip = random.choice(self.warnings)
        # It is heard even while Johnny speaks. Without hush_lock: the reactor calls this holding its own.
        self.warning_until = time.monotonic() + len(clip) / self.voice.rate + 0.5
        self.player.release()
        self.say(text, clip)
        return True

    def report_fight(self, fight):
        """The figures at once, then a closing remark from the language model if it is quick."""
        from persona import came_out_unharmed, fight_report
        if self.occupied() or self.only_completionist():
            return False
        text, generation = fight_report(fight), self.generation
        if fight.get("setting") == "race":
            self.diary.fight(fight, self._place())
        self.cancel.clear()
        logging.info("A.R.C.H.I.E. (unprompted) | %s", text)
        self.history.append(("user", "[You reported this on your own after a fight or a takedown.]"))
        self.history.append(("model", text))
        self.sentences.put((generation, text, time.perf_counter()))
        threading.Thread(target=self._closing_remark,
                         args=(text, generation, "stealth" if fight.get("stealth") else fight.get("setting"), came_out_unharmed(fight)), daemon=True).start()
        return True

    def _closing_remark(self, report, generation, setting=None, unharmed=False):
        from persona import REPORT_RULES, SITUATIONS, about, event_prompt
        from text_tools import clean_for_speech, first_sentence, off_topic, sounds_alike
        started = time.perf_counter()
        if not self.budget.allows_remark():
            return
        try:
            system = event_prompt(about(f"report_{setting}", self.game.context_block()) + self.progression.manner_note(), list(self.remarks), REPORT_RULES)
            system, more = self.german.note(system), self.german.max_tokens
            if unharmed:  # the report sometimes leaves it out
                report = f"{report}\nFACT: The operator came out unharmed. Do not say it again."
            if setting in SITUATIONS:
                report = f"{report}\nSITUATION: {SITUATIONS[setting]}"
            text = first_sentence(clean_for_speech(self.german.split("".join(self._race(
                system, [], f"REPORT: {report}", generation, True, self.config["closing_remark_max_age_s"], more)))))
        except Exception as error:
            logging.info("Closing remark skipped: %s", short_error(error))
            return
        if not text or text.upper().strip(". !") == "SILENCE" or re.search(r"\d", text):
            logging.info("Closing remark skipped (empty or with figures): %s", text)
        elif len(text.split()) > CLOSING_MAX_WORDS:
            logging.info("Closing remark skipped (too long): %s", text)
        elif off_topic(text, self._names_here(), setting in ("vehicle", "race")):
            logging.info("Closing remark skipped (not about the report): %s", text)
        elif any(sounds_alike(text, earlier) for earlier in self.remarks):
            logging.info("Closing remark skipped (too similar to an earlier one): %s", text)
        elif time.perf_counter() - started > self.config["closing_remark_max_age_s"]:
            logging.info("Closing remark dropped, it came too late")
        elif generation == self.generation and not self.listening and not self.reactor.silent():
            logging.info("A.R.C.H.I.E. (closing remark) | %s", text)
            self.remarks.append(text)
            self.sentences.put((generation, text, started))

    def _car(self):
        """The vehicle V sits in right now, or None."""
        return self.facts.vehicles.current if self.facts.vehicles else None

    def _once_key(self, kind, subject):
        """None: not worth a word. Of the vehicles only V's own are."""
        from knowledge import vehicle_key
        if kind != "vehicle":
            return subject
        return vehicle_key(subject) if subject and self.garage.label(subject) is not None else None

    def _is_new(self, kind, subject):
        return self.firsts.new(kind, self._once_key(kind, subject))

    def _remember_once(self, kind, subject):
        from knowledge import vehicle_key
        self.firsts.add(kind, vehicle_key(subject) if kind == "vehicle" else subject)

    def _vehicle_label(self, record):
        return record and (self.garage.label(record) or self.facts.vehicles.names.get(record)) or None

    def _names_here(self):
        """The game's names of the place V is in and of the car V drove last."""
        names, cars = self._place().split(", "), self.facts.vehicles
        return names + [word for car in {cars.current, cars.last} if cars.names.get(car)
                        for word in re.findall(r"[^\W\d_]{4,}", cars.names[car])] if cars else names

    def shard_lines(self):
        return self._shard_word_for_word(self.game.last_shard)

    def _shard_word_for_word(self, shard):
        """By the local voice alone: no Gemini request. Floats are pauses."""
        if not shard:
            return ["I have no shard on record, Sir. Open one first, if you please."]
        if shard["crypted"]:
            return ["That shard is still encrypted, Sir. Crack it, and I shall gladly read it."]
        from text_tools import reading_lines
        return reading_lines(shard["title"], shard["text"]) or ["I can see the title, Sir, but not the text."]

    def last_shard(self):
        """The key: a summary of the last shard, pressed again every word of it. What he has begun to read he reads to
        the end, the key for that is "stop the answer"."""
        if self.listening or self.game.flashback() or self.only_completionist() or not self.game.in_world():
            return
        if not self.progression.active:
            logging.info("A.R.C.H.I.E. has not awakened yet and does not summarise shards.")
            return
        parts = self._shard_talk()
        if not parts and self.johnny.offers():  # the key is the answer to "just ask"
            self.greeting.talked()
            self._settle_announcement()
            self.interrupt()
            self.cancel.clear()
            self._settle_announcement()
            self.johnny.tell()
            return
        current = next((part for part in reversed(parts) if part.begun.is_set()), None)
        if parts and (not current or current.whole):
            return  # the summary is on its way, or he is already reading
        shard, waiting = self.game.last_shard, []
        if current:  # the one he is summing up, and afterwards the others that are lined up
            shard, whole, waiting = current.shard, True, parts[parts.index(current) + 1:]
        else:
            heard = self.summed_up and self.summed_up.begun.is_set() and self.summed_up.key == shard_key(shard)
            whole = bool(shard and (heard or not self.config["gemini_api_key"]))
        self.greeting.talked()
        self._settle_announcement()
        if not (self.progression.waking and self.announcement):  # his very first words are not cut off
            self.interrupt()
            self.cancel.clear()
            self._settle_announcement()
        self._start_shard(self._shard_part(shard, whole), "Summarise the last shard for me.")
        for part in waiting:
            self._start_shard(self._shard_part(part.shard, part.whole, following=True), NEXT_SHARD)

    def next_shard(self):
        """V has opened another shard while he still talks about one: it lines up, without the key."""
        shard, parts = self.game.last_shard, self._shard_talk()
        if (not parts or not self.progression.active or not shard or shard["crypted"] or not shard["text"].strip()
                or any(part.key == shard_key(shard) for part in parts)):
            return
        logging.info("Shard | the next one lines up: %s", shard["title"])
        self.reactor.drop("shard")  # evidence of a scanner job: he deals with it here
        whole = not self.config["gemini_api_key"] or not self.progression.allows("shard")
        self._start_shard(self._shard_part(shard, whole, following=True), NEXT_SHARD)

    def _shard_talk(self):
        """The shards of the talk that is going on, in their order. Empty once he has said the last word about them."""
        parts = [part for part in self.shard_parts if part.generation == self.generation]
        return parts if self.occupied() and any(not part.ended.is_set() for part in parts) else []

    def _shard_part(self, shard, whole=False, following=False, generation=None):
        parts = self._shard_talk()
        part = ShardPart(shard, self.generation if generation is None else generation, whole, following, parts[-1] if parts else None)
        self.shard_parts = [*parts, part]
        return part

    def _start_shard(self, part, question):
        self._busy(1)  # from now on, not only once the thread runs
        threading.Thread(target=self._shard_job, args=(part, question, None, True), daemon=True).start()

    def _shard_job(self, part, question, asked_at=None, counted=False):
        asked_at = asked_at or time.perf_counter()
        if not counted:
            self._busy(1)
        lines = None
        try:
            if part.previous:
                part.previous.ready.wait()  # one after the other, in the order in which they were opened
            if part.generation != self.generation:
                return
            lines = self._shard_word_for_word(part.shard) if part.whole else self._shard_in_short(part, question)
            if not lines or part.generation != self.generation:
                return
            if part.following:
                lines = [NEXT_SHARD_PAUSE_S, random.choice(NEXT_SHARD_LINES), *lines]
            part.lines = sum(isinstance(line, str) for line in lines)
            logging.info("A.R.C.H.I.E. (shard, %s) | %s", "read aloud" if part.whole else "summary",
                         " ".join(line for line in lines[:4] if isinstance(line, str)))
            for line in lines:
                self.sentences.put((part.generation, line, asked_at, *([part] if isinstance(line, str) else [])))
        except Exception as error:  # noqa: BLE001 - said aloud
            logging.warning("Summary failed: %s", short_error(error))
            self.sentences.put((part.generation, "My uplink is not responding, Sir.", asked_at))
            lines = None
        finally:
            if not lines:
                part.ended.set()
            part.ready.set()
            self._busy(-1)

    def _shard_in_short(self, part, question):
        """One request to Gemini for each shard. Asked again by voice, he says the same once more."""
        from persona import shard_prompt
        from text_tools import SentenceStream, clean_for_speech, plain_text
        shard = part.shard
        text = plain_text(shard["text"]) if shard and not shard["crypted"] else ""
        if len(text.split()) <= SHORT_SHARD_WORDS:  # also without a shard, encrypted or empty: then he says so
            part.whole = True
            return self._shard_word_for_word(shard)
        if not self.progression.allows("shard"):
            self.summed_up = part
            return ["Summaries are still beyond me, Sir. Ask me to read it, and you shall have every word."]
        summary = self.summaries.get(part.key)
        if not summary:
            filler_timer = threading.Timer(self.config["filler_after_s"], self._filler, (part.generation,))
            filler_timer.start()
            try:
                summary = clean_for_speech(self.german.split("".join(self._race(
                    self.german.note(shard_prompt(shard["title"], text[:SHARD_MAX_CHARS])), [], question, part.generation,
                    max_tokens=LONG_TOKENS))))
            finally:
                filler_timer.cancel()
            if part.generation != self.generation:
                return None
            if not summary:
                raise ValueError("empty answer")
            self.summaries[part.key] = summary
        self.summed_up = part
        self.history.append(("user", question))
        self.history.append(("model", summary))
        splitter = SentenceStream()
        return splitter.feed(summary) + splitter.flush()

    def read_new_shard(self):
        if self.occupied() or self.only_completionist():
            return
        self.cancel.clear()
        self._shard_job(self._shard_part(self.game.last_shard, whole=True), None)

    def remark(self, kind, event):
        if self.occupied() or self.only_completionist():
            return False  # the reactor tries again until the event is stale
        threading.Thread(target=self._remark, args=(kind, event, self.generation), daemon=True).start()
        return True

    def _remark(self, kind, event, generation):
        """What he says about a game event: one sentence, or a few on evidence, a district or a vehicle. Late or interrupted remarks are dropped; a finished
        job and its evidence are always acknowledged: with a fixed line if the language model is
        not available, and later if the conversation comes first."""
        from persona import JOB_LINES
        from text_tools import SentenceStream
        since, must = time.monotonic(), kind in JOB_LINES
        car = self._car() if kind == "vehicle" else None
        if kind == "vehicle" and not car:
            logging.info("Comment dropped, V has left the vehicle")
            return
        self._busy(1)
        try:
            limit = self.config["evidence_max_age_s" if kind in ("evidence", "district", "vehicle") else "remark_max_age_s"]
            text, started = self._compose_remark(event, generation, limit, kind), time.perf_counter()
            if not text and must:
                text = random.choice(JOB_LINES[kind])
            if not text:
                return
            if self.reactor.silent():
                logging.info("Comment dropped, a quiet story scene has begun")
                return
            if car and self._car() != car:
                logging.info("Comment dropped, V has left the vehicle")
                return
            # self.answering counts this remark as well
            dropped = (generation != self.generation or self.listening or self.answering > 1
                       or self.player.paused or self.player.busy() or not self.sentences.empty())
            talk = not dropped and self._in_the_way(kind)
            if talk and kind == "mind_words":
                logging.info("Advice dropped, the conversation has already begun")
                self.reactor.advice_unsaid()
                return
            dropped = dropped or talk
            if dropped and must:  # before the next one can be handed out
                self.reactor.again(kind, event, since)
        finally:
            self._busy(-1)
        if dropped:
            logging.info("Comment %s, the conversation comes first", "postponed" if must else "dropped")
            return
        self.cancel.clear()  # still set if the last answer was stopped by key
        logging.info("A.R.C.H.I.E. (unprompted, %s) | %s", kind, text)
        self.remarks.append(text)
        self.reactor.said_once(kind)
        splitter = SentenceStream()
        sentences = splitter.feed(text + " ") + splitter.flush()
        if must:
            self.unheard = (sentences[0], kind, event, since)
        self.history.append(("user", f"[Noticed by your sensors, not spoken by the operator] {event}"))
        self.history.append(("model", text))
        self.aside = (generation, kind)
        for sentence in sentences:
            self.sentences.put((generation, sentence, started))

    def _remark_prompt(self, event, kind):
        """(system, event, most tokens): one sentence, or more where there is more to say."""
        from persona import EVENT_RULES, ONCE, ONCE_RULES, about, event_prompt, shard_prompt
        from telemetry import district_path
        from text_tools import plain_text
        shard = self.game.last_shard if kind == "evidence" else None
        text = plain_text(shard["text"]) if shard and not shard["crypted"] else ""
        if len(text.split()) > SHORT_SHARD_WORDS:  # what it says, not just a remark on it (m4mF, 2027-01-02)
            return shard_prompt(shard["title"], text[:SHARD_MAX_CHARS], asked=False), "The operator just read this evidence. Tell them what it says.", LONG_TOKENS
        context, rules = about(kind, self.game.context_block()) if kind else self.game.context_block(), EVENT_RULES
        if kind in ONCE:
            rules = ONCE_RULES.format(**ONCE[kind])
            context += (self.knowledge.for_entering(district_path(self.facts.get("CURRENT_DISTRICT"))) if kind == "district"
                        else self.knowledge.for_ride(self._vehicle_label(self._car()) or "no name known"))
        return (event_prompt(context + self.memories.for_remark(event) + self.progression.manner_note(), list(self.remarks), rules), event,
                LONG_TOKENS if kind in ONCE else self.german.max_tokens)

    def _compose_remark(self, event, generation, limit, kind=None):
        """What the language model makes of it, or None."""
        from text_tools import claims_shared_past, clean_for_speech
        started = time.perf_counter()
        logging.info("Event | %s", event)
        if not self.budget.allows_remark():
            return None
        try:
            system, event, more = self._remark_prompt(event, kind)
            system = self.german.note(system)
            text = clean_for_speech(self.german.split("".join(self._race(system, [], f"EVENT: {event}", generation, True, limit, more))))
            if kind != "evidence" and claims_shared_past(text, event) and generation == self.generation:
                logging.info("Comment rephrased, it claims a past they do not share: %s", text)
                text = clean_for_speech(self.german.split("".join(self._race(
                    system, [], f'EVENT: {event}\nYour draft was "{text}" It claims an earlier visit or meeting that never '
                    "happened. Write another remark without any such claim.", generation, True, limit, more))))
                if claims_shared_past(text, event):
                    logging.info("Comment dropped, it claims a past they do not share: %s", text)
                    return None
        except Exception as error:
            logging.info("Comment skipped: %s", short_error(error))
            return None
        took = time.perf_counter() - started
        if generation != self.generation:
            logging.info("Comment | (interrupted)")
        elif not text or text.upper().strip(". !") == "SILENCE":
            logging.info("Comment | (stays silent)")
        elif text in self.remarks:
            logging.info("Comment dropped, same wording as an earlier one: %s", text)
        elif took > limit:
            logging.info("Comment dropped, it took %.1f s", took)
        else:
            return text
        return None

    # --- dialogue -------------------------------------------------------
    def ask(self, question, spoken_language=None, asked_at=None):
        from completionist import is_codeword
        asked_at = asked_at or time.perf_counter()
        if self.game.flashback():
            logging.info("Flashback | he is not there and does not answer")
            return
        if self.completionist.mode != "off" and is_codeword(question, self.only_completionist()):
            self.next_step()
            return
        if self.only_completionist():
            logging.info("Completionist | nothing else is switched on, so only the word \"Completionist\" gets an answer")
            return
        if not self.progression.active:
            logging.info("A.R.C.H.I.E. has not awakened yet and does not answer (quest \"The Sound of Silence\"). To wake him at once: "
                         "Mod Settings > A.R.C.H.I.E. > Story Progress, or activation in progression.json.")
            return
        self.greeting.talked()
        self._settle_announcement()  # the talk key may just have cut it off
        # Spoken to before his first words: they come first, and the answer lines up behind them.
        if not (self.progression.waking and self.announcement):
            self.interrupt()  # a new question always wins over the old answer
            self.cancel.clear()
            self.generation += 1
            self._settle_announcement()  # where was he? The answer has to know what V has heard
            if self.progression.waking:
                self.announce_memory(asked=True)
            elif self._tell_whole(question):
                return
            elif self.johnny.asked(question):
                self.johnny.tell(question)
                return
            elif self.player.volume > 0 and self.memories.wonder_asked(question):
                self._wonders_aloud(self.generation, self.memories.lines(WONDER), question=question)
                return
        generation = self.generation
        threading.Thread(target=self._answer, args=(question, spoken_language, asked_at, generation),
                         daemon=True).start()

    def _answer(self, question, spoken_language, asked_at, generation):
        self._busy(1)
        try:
            self._produce_answer(question, spoken_language, asked_at, generation)
        finally:
            self._busy(-1)

    def _relic_line(self, question):
        """His own word on one of the two shards about the Relic, if V asks about it, or None."""
        from persona import CHATBOT_LINE, PROTOTYPE_LINE
        if self._prototype_question(question):
            self.prototype_said = True
            return PROTOTYPE_LINE
        if self._chatbot_question(question):
            self.chatbot_said = True
            return CHATBOT_LINE
        return None

    def _prototype_question(self, question):
        if self.prototype_said or SUMMARY_REQUEST.search(question) or READ_REQUEST.search(question):
            return False
        shard = self.game.last_shard
        if shard and not shard["crypted"] and PROTOTYPE_SHARD.search(shard["text"]):
            return any(pattern.search(question) for pattern in (SHARD_WORD, PROTOTYPE, CRASHED))
        return bool(PROTOTYPE.search(question) and CRASHED.search(question))

    def _chatbot_question(self, question):
        """Does V ask about the shard on the Relic? Not if it is to be summed up or read out."""
        if self.chatbot_said or SUMMARY_REQUEST.search(question) or READ_REQUEST.search(question):
            return False
        shard = self.game.last_shard
        if shard and not shard["crypted"] and RELIC_SHARD.search(shard["text"]):
            return bool(CHATBOT.search(question) or SHARD_WORD.search(question))
        return bool(CHATBOT.search(question) and SHARD_WORD.search(question))

    def _produce_answer(self, question, spoken_language, asked_at, generation):
        from persona import system_prompt
        from telemetry import clean, district_path
        from text_tools import clean_for_speech
        splitter = None
        try:
            allows = self.progression.allows
            if allows("quickhack_ram") and RAM_QUESTION.search(question) and len(question.split()) <= 12:
                ram = self.game.fresh_ram()
                if ram:
                    line = random.choice(RAM_LINES).format(a=ram[0], m=ram[1])
                else:
                    line = random.choice(NO_RAM_LINES)
                    logging.info("Game events | RAM question without a current value (%s)", self.game.ram_status())
                logging.info("A.R.C.H.I.E. (instant) | %s", line)
                self.sentences.put((generation, line, asked_at))
                return
            line = self.book_scene.answer(question)
            if line:
                logging.info("A.R.C.H.I.E. (Spellbound) | %s", line)
                self.sentences.put((generation, line, asked_at))
                self.history.append(("user", question))
                self.history.append(("model", line))
                return
            line = self._relic_line(question)
            if line:
                logging.info("A.R.C.H.I.E. (on the shard) | %s", line)
                self.sentences.put((generation, line, asked_at))
                self.history.append(("user", question))
                self.history.append(("model", line))
                return
            if SUMMARY_REQUEST.search(question) and len(question.split()) <= 14:
                self._shard_job(self._shard_part(self.game.last_shard, generation=generation), question, asked_at)
                return
            if allows("shard_read") and READ_REQUEST.search(question) and len(question.split()) <= 14:
                self._shard_job(self._shard_part(self.game.last_shard, whole=True, generation=generation), question, asked_at)
                return
            filler_timer = threading.Timer(self.config["filler_after_s"], self._filler, (generation,))
            filler_timer.start()
            context = self.game.context_block() + self.memories.context(question) + self.server_scene.context(question) + self.book_scene.context(question) + self.johnny.context(question) + self.progression.missing_note() + self.progression.manner_note()
            more = self.german.max_tokens
            if allows("garage"):
                context += self.garage.context(question)
            told = ""
            if self.knowledge and allows("district"):
                told += self.knowledge.places_context(question, district_path(self.facts.get("CURRENT_DISTRICT")))
            if self.knowledge and allows("vehicle"):
                cars = self.facts.vehicles
                told += self.knowledge.vehicles_context(question, self._vehicle_label(cars.current or cars.last) if cars else None)
            if told:
                context, more = context + told, LONG_TOKENS
            if allows("situation") and self.game.in_world() and not self.facts.get("COMBAT_STATE").get("in_combat"):
                context += self.job_advice.context(question, clean(self.facts.get("ACTIVE_QUEST").get("quest_title")),
                                                   mind_words=self.reactor.s["mind_words"] is not False)
            if allows("diary") or allows("recent_memory"):
                context += self.diary.context(question, everything=allows("diary"))
            system, history = self.german.note(system_prompt(context, spoken_language)), self.german.history(self.history)
            for attempt in (1, 2):
                splitter, reply, spoken = self.german.stream(), [], False
                try:
                    for piece in self._race(system, history, question, generation, max_tokens=more):
                        if generation != self.generation:
                            return
                        if not reply:
                            logging.info("TIMING | Gemini first word after %.2f s", time.perf_counter() - asked_at)
                        reply.append(piece)
                        for sentence in splitter.feed(piece):
                            if sentence.upper().strip(". ") == "SILENCE":
                                continue
                            filler_timer.cancel()
                            spoken = True
                            self.sentences.put((generation, clean_for_speech(sentence), asked_at))
                    break
                except Exception as error:
                    if attempt == 2 or spoken or not reply:
                        raise
                    logging.info("Gemini | the answer broke off (%s), asking again.", short_error(error))
            for sentence in splitter.flush():
                filler_timer.cancel()
                if sentence.upper().strip(". ") != "SILENCE":
                    self.sentences.put((generation, clean_for_speech(sentence), asked_at))
            filler_timer.cancel()
            if generation != self.generation:
                return  # a newer question took over
            text = getattr(splitter, "english", None) or "".join(reply).strip()
            logging.info("A.R.C.H.I.E. | %s", text or "(stays silent)")
            if generation == self.generation:
                self.history.append(("user", question))
                self.history.append(("model", text))
                self.memories.said(text)
                self._wonder(generation, text)
        except Exception as error:
            logging.warning("Answer failed: %s", error)
            self.sentences.put((generation, "My uplink is not responding, Sir.", asked_at))
        finally:
            if hasattr(splitter, "close"):
                splitter.close()

    def _models(self):
        """Language models in the order to try them: those that just failed come last,
        those over their limit are left out."""
        now = time.monotonic()
        usable = [llm for llm in self.llms if llm.usable]
        rested = [llm for llm in usable if now >= llm.resting_until]
        tired = [llm for llm in usable if now < llm.resting_until and not llm.limited]
        return rested + tired or usable or [self.llm]

    def _model_failed(self, llm, error):
        code = getattr(error, "code", None)
        if code in (400, 403, 404) and llm is not self.llm:
            llm.usable = False
            logging.warning("Gemini | fallback model %s cannot be used with this key (HTTP %s).",
                            llm.model, code)
            return
        llm.resting_until = time.monotonic() + (self.budget.pause_s if code == 429 else MODEL_REST_S)
        llm.limited = code == 429
        now = time.monotonic()
        if all(m.limited and now < m.resting_until for m in self.llms if m.usable):
            self.budget.limit_hit()

    def _race(self, system, history, question, generation, spontaneous=False, limit=None, max_tokens=None,
              thinking=None, patience=None):
        """Stream from Gemini. If the first model fails, or is silent for gemini_fallback_after_s,
        the other one gets the same request and whichever answers first is kept (single requests
        on Google's free tier are refused with 503 or stall for many seconds)."""
        results, stop = queue.Queue(), threading.Event()
        limit = limit or (self.config["remark_max_age_s"] if spontaneous else 25)
        patience = patience or float(self.config.get("gemini_fallback_after_s") or limit)
        extra = {name: value for name, value in (("max_tokens", max_tokens), ("thinking", thinking)) if value}
        models = self._models()
        requests = [models[0], models[1] if len(models) > 1 else models[0]]
        begun = time.perf_counter()
        launched, running, winner, error = 0, 0, None, None

        def worker(wid, llm):
            try:
                for piece in llm.stream(system, history, question, stop, **extra):
                    results.put((wid, "piece", piece))
                results.put((wid, "end", None))
            except Exception as problem:  # noqa: BLE001 - reported to the consumer
                if not stop.is_set():
                    self._model_failed(llm, problem)
                results.put((wid, "error", problem))

        def launch():
            nonlocal launched, running
            llm = requests[launched]
            self.budget.count(spontaneous)
            threading.Thread(target=worker, args=(launched, llm), daemon=True).start()
            launched, running = launched + 1, running + 1

        launch()
        try:
            while running and time.perf_counter() - begun < limit:
                if generation is not None and generation != self.generation:
                    return
                spare = winner is None and launched < len(requests)
                left = patience - (time.perf_counter() - begun)
                if spare and left <= 0:
                    logging.info("Gemini | %s has not answered after %.1f s, asking %s as well.",
                                 requests[0].model, patience, requests[1].model)
                    launch()
                    continue
                try:
                    wid, kind, value = results.get(timeout=max(0.01, min(0.25, left)) if spare else 0.25)
                except queue.Empty:
                    continue
                if winner is not None and wid != winner:
                    continue
                if kind == "error":
                    running -= 1
                    error = value
                    if winner is not None:
                        break  # broke off in the middle of the answer
                    if spare and not (requests[1] is requests[0] and getattr(value, "code", None) == 429):
                        logging.info("Gemini | %s: %s. Asking %s.", requests[0].model,
                                     short_error(value), requests[1].model)
                        launch()
                    continue
                if winner is None:
                    winner = wid
                    if wid and requests[1] is not requests[0]:
                        logging.info("Gemini | the answer comes from %s.", requests[1].model)
                        # Start with this one for a while if the first is only slow.
                        requests[0].resting_until = max(requests[0].resting_until,
                                                        time.monotonic() + MODEL_REST_S)
                if kind == "end":
                    return
                yield value
            if error and not running:
                raise error
            raise TimeoutError(f"Gemini did not answer, or not completely, within {limit} s.")
        finally:
            stop.set()

    def _filler(self, generation):
        if not self.game.flashback() and generation == self.generation and not self.player.busy() and not self.announcement and self.fillers and not self.player.held:
            logging.info("Filler line (the answer takes longer)")
            self.say(*random.choice(self.fillers))

    # --- input loops ----------------------------------------------------
    @staticmethod
    def _keys_text(keys, completionist=False, checklist=False):
        talk, stop, pause, control = (keys[f"key_{name}"][0] for name in ("talk", "stop", "pause", "control"))
        parts = [f"hold {talk} and speak"] if talk else []
        if control:
            parts.append(f"tap {control} = pause/continue, hold = stop")
        if pause:
            parts.append(f"{pause} pause/continue")
        if stop:
            parts.append(f"{stop} stop")
        if completionist and keys["key_next"][0]:
            parts.append(f"{keys['key_next'][0]} next step for completionists")
        if keys["key_shard"][0]:
            parts.append(f"{keys['key_shard'][0]} last shard (summary, again = read aloud)")
        if checklist and keys["key_checklist"][0]:
            parts.append(f"{keys['key_checklist'][0]} checklist in the browser")
        return ", ".join(parts)

    def hotkey_loop(self):
        from reactions import SettingsFile
        hold_s = float(self.config.get("hold_to_stop_s") or 0.6)
        settings = SettingsFile(HERE / "config.json", DEFAULT_CONFIG)
        keys = hotkeys.load(settings.changed() or self.config)
        logging.info("Ready | %s, Ctrl+C quits.", self._keys_text(keys, self.completionist.mode != "off", self.checklist.mode != "off"))
        was = {"talk": False, "control": False, "pause": False, "stop": False, "next": False, "shard": False, "checklist": False}
        control_since, control_stopped = None, False
        looked_at = time.perf_counter()
        while True:
            # Changed with KEYS.bat, in the game's menu or by hand: no restart needed.
            if time.perf_counter() - looked_at >= 1 and not any(was.values()):
                looked_at = time.perf_counter()
                changed = settings.changed()
                if changed:
                    self.set_completionist(changed.get("completionist"))
                    self.checklist.set_mode(changed.get("checklist"))
                if changed and (new := hotkeys.load(changed)) != keys:
                    keys = new
                    logging.info("New keys | %s", self._keys_text(keys, self.completionist.mode != "off", self.checklist.mode != "off"))
                volume = changed.get("volume") if changed else None
                if type(volume) in (int, float) and volume >= 0 and volume != self.player.volume:
                    self.player.volume = volume
                    logging.info("New volume | %d %%", round(volume * 100))
            now = {name: combo_down(keys[f"key_{name}"][1]) for name in was}
            if self.mic and now["talk"] and not was["talk"]:
                self.listening = True
                quiet = not self.player.busy()
                self.interrupt()
                self.mic.start(with_before=quiet)
                logging.info("Recording (%s held)", keys["key_talk"][0])
            if self.mic and was["talk"] and not now["talk"]:
                threading.Thread(target=self._finish_recording, daemon=True).start()
            # control key: tap toggles pause, holding stops
            if now["control"] and not was["control"]:
                control_since, control_stopped = time.perf_counter(), False
            if now["control"] and control_since and not control_stopped \
                    and time.perf_counter() - control_since >= hold_s:
                control_stopped = True
                self.stop_speaking()
                logging.info("Stopped")
            if was["control"] and not now["control"]:
                if not control_stopped:
                    logging.info("Paused" if self.player.toggle_pause() else "Continued")
                control_since = None
            if now["pause"] and not was["pause"]:
                logging.info("Paused" if self.player.toggle_pause() else "Continued")
            if now["stop"] and not was["stop"]:
                self.stop_speaking()
                logging.info("Stopped")
            if now["next"] and not was["next"]:
                self.next_step()
            if now["shard"] and not was["shard"]:
                self.last_shard()
            if now["checklist"] and not was["checklist"]:
                self.checklist.open()
            was = now
            time.sleep(0.02)

    def _finish_recording(self):
        audio = self.mic.stop()
        if audio is None:  # already talking again
            return
        peak = float(np.abs(audio).max()) if audio.size else 0.0
        logging.info("Recording finished | %.1f s, level %.3f", audio.size / 16000, peak)
        if audio.size and peak < 0.01:
            logging.warning("The microphone delivers almost nothing but silence. Is mic_device in config.json "
                            "correct? --list-devices shows the devices.")
        self._transcribe_and_ask(audio)

    def _transcribe_and_ask(self, audio):
        started = time.perf_counter()
        try:
            text, language = self.stt.transcribe(audio)  # logs its own fallback, if any
        finally:
            self.listening = False
        logging.info("TIMING | speech recognition %.2f s | %s: %s", time.perf_counter() - started,
                     language or "?", text or "(nothing recognised)")
        if text:
            self.ask(text, language, started)

    def console_loop(self):
        for line in sys.stdin:
            line = line.strip()
            if line:
                self.ask(line)


def test_keys(config):
    if os.name != "nt":
        print("Windows only.")
        return 1
    print("Key test: press keys or mouse buttons. Ctrl+C quits.")
    for key in ("key_talk", "key_stop", "key_pause", "key_next", "key_shard", "key_checklist", "key_control"):
        if config.get(key):
            print(f"  config.json {key} = {config[key]}")
    held = set()
    try:
        while True:
            now = {vk for vk in range(1, 255) if vk not in (0x01, 0x02) and key_down(vk)}
            for vk in sorted(now - held):
                print(f"  pressed: {key_name(vk)}  (code {vk:#04x})", flush=True)
            held = now
            time.sleep(0.02)
    except KeyboardInterrupt:
        return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--with-game", type=int, metavar="PID",
                        help="Used by the mod: ends as soon as this process (the game) ends")
    parser.add_argument("--no-mic", action="store_true", help="Text input only, without microphone and Whisper")
    parser.add_argument("--list-devices", action="store_true", help="List the audio devices")
    parser.add_argument("--say", help="Speak one sentence in A.R.C.H.I.E.'s voice and quit")
    parser.add_argument("--try-effects", nargs="?", const=True, metavar="TEXT",
                        help="Save the same sentence with every effect preset as WAV in effects-test")
    parser.add_argument("--try-voice", nargs="+", metavar="WAV",
                        help="Save the same sentence in these voices in voices-test, intonation 1.0 and 1.2")
    parser.add_argument("--voice", metavar="WAV",
                        help="Another voice only for --say and --try-effects, e.g. voices/archie-release2.wav")
    parser.add_argument("--intonation", type=float, metavar="NUMBER",
                        help="Intonation for --say, --try-effects and --set-effect (1 = as spoken, up to 2)")
    parser.add_argument("--echo", type=float, metavar="NUMBER",
                        help="Strength of the echoes for --say, --try-effects and --set-effect (0 to 2, 1 = normal)")
    parser.add_argument("--echo-length", type=float, metavar="NUMBER",
                        help="Length of the echoes for --say, --try-effects and --set-effect (0.5 = half as long)")
    parser.add_argument("--synthetic", type=float, metavar="NUMBER",
                        help="Artificial shimmer for --say, --try-effects and --set-effect (0 to 2, 1 = normal)")
    parser.add_argument("--effect", metavar="NAME", help="Effect only for --say")
    parser.add_argument("--set-effect", metavar="NAME",
                        help="Keep this effect in config.json, optionally with --echo, --echo-length, --synthetic")
    parser.add_argument("--set-voice", metavar="WAV", help="Keep this voice in config.json")
    parser.add_argument("--setup-deepbide", action="store_true",
                        help="Check the DeepBide mods and switch Telemetry on for A.R.C.H.I.E.")
    parser.add_argument("--simulate-game", action="store_true",
                        help="Test without the game: plays a short fight to the running A.R.C.H.I.E.")
    parser.add_argument("--test-keys", action="store_true",
                        help="Shows every key or mouse button you press with its name for config.json")
    parser.add_argument("--try-voices", action="store_true",
                        help="Save a sample sentence in several voices as WAV in voices-test")
    args = parser.parse_args()

    if args.setup_deepbide:
        from deepbide_setup import setup
        config = load_config()
        return setup(config["deepbide_search"], config["telemetry_port"] or 20770)

    dials = {name: value for name, value in (
        ("effect_intonation", args.intonation), ("effect_echo", args.echo), ("effect_echo_length", args.echo_length),
        ("effect_synthetic", args.synthetic)) if value is not None}
    if args.set_voice or args.set_effect:
        failed = set_voice(args.set_voice) if args.set_voice else 0
        return failed or (set_effect(args.set_effect, dials) if args.set_effect else 0)

    if args.simulate_game:
        from simulate_game import run
        return run(load_config()["telemetry_port"] or 20770)

    if args.test_keys:
        return test_keys(load_config())

    if args.list_devices:
        import sounddevice as sd
        print(sd.query_devices())
        return 0

    log_dir = HERE / "logs"
    log_dir.mkdir(exist_ok=True)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", handlers=[
        logging.StreamHandler(),
        logging.FileHandler(log_dir / f"core-{datetime.now():%Y%m%d-%H%M%S}.log", encoding="utf-8"),
    ])
    # Errors in worker threads (hotkeys, recording, Whisper) go into the log, not only the console.
    threading.excepthook = lambda hook: logging.error(
        "Error in the background (%s)", hook.thread.name if hook.thread else "?",
        exc_info=(hook.exc_type, hook.exc_value, hook.exc_traceback))
    if os.name != "nt":
        logging.error("A.R.C.H.I.E. Core is built for Windows.")
        return 1
    lower_priority()
    config = load_config()
    if args.voice and (args.say or args.try_effects):
        config["tts_voice"] = args.voice
    if args.say or args.try_effects:
        config.update(dials)
        if args.effect:
            config["effect_preset"] = args.effect
    logging.info("A.R.C.H.I.E. %s | CPU only | model %s", VERSION, config["gemini_model"])

    if args.try_voices:
        import numpy as np
        from scipy.io import wavfile
        from speech import PocketVoice
        out = HERE / "voices-test"
        out.mkdir(exist_ok=True)
        line = ("Good evening, Sir. Your implants are operating within acceptable parameters. "
                "Mostly.")
        voice = PocketVoice(config["tts_language"], config["tts_voice"], config["tts_threads"])
        fx = make_effects(voice.rate, config)
        for name in ("george", "charles", "paul", "michael", "stuart_bell", "peter_yearsley",
                     "bill_boerst", "jean", "marius", "javert"):
            try:
                voice.voice_state = voice._load_voice(name)
                clip = fx.process(voice.synthesize(line))
                wavfile.write(out / f"{name}.wav", voice.rate, (clip * 32767).astype(np.int16))
                logging.info("Saved: voices-test\\%s.wav", name)
            except Exception as error:
                logging.warning("Voice %s failed: %s", name, error)
        return 0

    if args.try_voice:
        return try_voices(config, args.try_voice)

    if args.try_effects:
        import numpy as np
        from scipy.io import wavfile
        from effects import PRESETS
        from speech import PocketVoice
        out = HERE / "effects-test"
        out.mkdir(exist_ok=True)
        line = args.try_effects if isinstance(args.try_effects, str) else TRY_LINE
        voice = PocketVoice(config["tts_language"], config["tts_voice"], config["tts_threads"])
        dry = voice.synthesize(line)
        prefix = f"{Path(args.voice).stem}-" if args.voice else ""
        wavfile.write(out / f"{prefix}0-no-effect.wav", voice.rate, (dry * 0.9 * 32767).astype(np.int16))
        for number, name in enumerate(PRESETS, start=1):
            clip = make_effects(voice.rate, config, name).process(dry)
            wavfile.write(out / f"{prefix}{number}-{name}.wav", voice.rate, (clip * 32767).astype(np.int16))
            logging.info("Saved: effects-test\\%s%d-%s.wav", prefix, number, name)
        logging.info("Intonation %s, echoes %s, echo length %s, artificial shimmer %s", config["effect_intonation"],
                     config["effect_echo"],
                     config["effect_echo_length"], config["effect_synthetic"])
        logging.info("To keep your favourite: START_ARCHIE_CORE.bat --set-effect NAME")
        return 0

    if args.say:
        from audio_io import Player
        from speech import PocketVoice
        voice = PocketVoice(config["tts_language"], config["tts_voice"], config["tts_threads"])
        started = time.perf_counter()
        clip = make_effects(voice.rate, config).process(voice.synthesize(args.say))
        logging.info("TIMING | TTS %.2f s for %.1f s of audio", time.perf_counter() - started, len(clip) / voice.rate)
        player = Player(voice.rate, config["output_device"], config["volume"])
        player.enqueue(clip)
        while player.busy():
            time.sleep(0.1)
        time.sleep(0.3)
        return 0

    import autostart
    if args.with_game:
        logging.info("Started by the game.")
        autostart.end_with_game(args.with_game)
    if not autostart.only_instance(config.get("telemetry_port"), patience_s=15 if args.with_game else 0):
        logging.warning("A.R.C.H.I.E. is already running in another window, this one closes.")
        return 0 if args.with_game else 1
    autostart.remember_folder(HERE, config.get("start_with_game") is not False)
    try:
        archie = Archie(config, use_mic=not args.no_mic and config["use_mic"])
    except Exception as error:
        logging.error("Start failed: %s", error)
        return 0 if args.with_game else 1  # 1 keeps the window open, nobody looks at it then
    threading.Thread(target=archie.console_loop, daemon=True).start()
    logging.info("You can also type: enter a question and press Enter.")
    try:
        archie.hotkey_loop()
    except KeyboardInterrupt:
        logging.info("Ended")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
