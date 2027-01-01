"""Lines that always sound the same: finished recordings of A.R.C.H.I.E.'s own voice, effect included.

lore/recordings/recordings.json names the voice and effect they were made with and the exact text of each
file. With another voice, another effect or a changed text the line is spoken live, like any other.
"""

import json
import logging
import wave

import numpy as np

PEAK = 32000  # the files were written with this as full scale
NEUTRAL = ("effect_echo", "effect_synthetic", "effect_echo_length")


def load(folder, config, rate):
    """text -> samples, or {} if they do not go with the voice in use"""
    try:
        made = json.loads((folder / "recordings.json").read_text(encoding="utf-8-sig"))
        same = (str(config.get("tts_voice")).replace("\\", "/") == made["voice"]
                and (config.get("effect_preset") or "swarm") == made["effect_preset"]
                and config.get("effect_intonation", 1.0) == made["effect_intonation"]
                and all(config.get(key, 1.0) == 1.0 for key in NEUTRAL)
                and not config.get("effect_tweaks") and (config.get("effects") or {}).get("enabled") is not False)
        if not same:
            logging.info("Recordings | not used, voice or effect was changed")
            return {}
        found = {}
        for text, name in made["lines"].items():
            with wave.open(str(folder / name), "rb") as file:
                if (file.getframerate(), file.getnchannels(), file.getsampwidth()) != (rate, 1, 2):
                    raise ValueError(f"{name} has another format")
                found[text] = np.frombuffer(file.readframes(file.getnframes()), "<i2").astype(np.float32) / PEAK
        logging.info("Recordings | %d lines", len(found))
        return found
    except (OSError, ValueError, KeyError, AttributeError, EOFError, wave.Error) as error:
        logging.warning("Recordings | not used: %s", error)
        return {}
