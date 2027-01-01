"""CPU-only speech: Pocket TTS (output), Parakeet or faster-whisper (input)."""

import logging
from pathlib import Path
import time

import numpy as np

import text_tools


class PocketVoice:
    """Pocket TTS on the CPU. Load once, keep the voice state in memory."""

    def __init__(self, language="english", voice="stuart_bell", threads=2, quantize=False):
        import torch
        from pocket_tts import TTSModel

        torch.set_num_threads(max(1, int(threads)))
        started = time.perf_counter()
        self.model = TTSModel.load_model(language=language, quantize=quantize)
        self.rate = self.model.sample_rate
        try:
            self.voice_state = self._load_voice(voice)
        except Exception as error:  # noqa: BLE001
            if not str(voice).lower().endswith(".wav"):
                raise
            logging.warning("Custom voice %s cannot be loaded (%s). Is the Hugging Face login for "
                            "kyutai/pocket-tts missing? Using stuart_bell for now.", voice, error)
            voice = "stuart_bell"
            self.voice_state = self._load_voice(voice)
        logging.info("Voice ready | Pocket TTS %s, voice %s, %d CPU threads, %.1f s",
                     language, voice, threads, time.perf_counter() - started)

    def _load_voice(self, voice):
        path = Path(voice)
        if not path.is_absolute():
            path = Path(__file__).resolve().parent / path  # e.g. "voices/archie-release.wav"
        if path.suffix.lower() == ".wav" and path.is_file():
            path = _as_pcm16_mono(path)
            cached = path.with_suffix(".safetensors")
            if cached.is_file() and cached.stat().st_mtime >= path.stat().st_mtime:
                return self.model.get_state_for_audio_prompt(cached)
            try:
                state = self.model.get_state_for_audio_prompt(path, truncate=True)
            except Exception:
                # Making a voice needs a Hugging Face login, using a finished one does not.
                if not cached.is_file():
                    raise
                return self.model.get_state_for_audio_prompt(cached)
            try:
                from pocket_tts.models.model_state import export_model_state
                export_model_state(state, cached)
            except Exception as error:  # cache is only an optimisation
                logging.info("Voice cache not saved: %s", error)
            return state
        return self.model.get_state_for_audio_prompt(voice)  # preset name, e.g. "george"

    def synthesize(self, text, stop_event=None):
        text = text_tools.spell_thousands(text)  # the subtitle keeps the figures
        chunks = [chunk.numpy() for chunk in self.model.generate_audio_stream(
            self.voice_state, text, copy_state=True, stop=stop_event)]
        if not chunks:
            return np.zeros(0, np.float32)
        audio = np.concatenate(chunks).astype(np.float32).reshape(-1)
        peak = float(np.max(np.abs(audio)) or 1.0)
        return audio / max(peak, 1.0)


def load_recognizer(config):
    """Parakeet, or Whisper if Parakeet is not installed, cannot be downloaded or is switched off."""
    if str(config.get("stt_engine") or "parakeet").lower() != "whisper":
        try:
            return ParakeetCPU(config["stt_threads"])
        except Exception as error:  # noqa: BLE001 - rather a weaker ear than none
            logging.warning("The better speech recognition cannot be loaded (%s). Using Whisper for now. "
                            "Run SETUP.bat again to install it.", error)
    return WhisperCPU(config["stt_model"], config["stt_threads"], config["stt_language"],
                      config["stt_fallback_language"], config["stt_min_language_prob"])


class ParakeetCPU:
    """NVIDIA Parakeet TDT 0.6B v3 (int8) through ONNX Runtime.

    Much better with accents than Whisper base, and faster: Whisper always works through 30 s,
    Parakeet only through what was said. It finds the language by itself.
    """

    REPO = "istupakov/parakeet-tdt-0.6b-v3-onnx"
    REVISION = "14bad591109f9512ad41f964d38c55b3c5d4a67e"
    FILES = ("config.json", "vocab.txt", "nemo128.onnx", "encoder-model.int8.onnx", "decoder_joint-model.int8.onnx")

    def __init__(self, threads=4):
        import onnx_asr
        import onnxruntime

        started = time.perf_counter()
        options = onnxruntime.SessionOptions()
        options.intra_op_num_threads = max(1, int(threads))
        options.inter_op_num_threads = 1
        # Waiting threads sleep instead of spinning: half the CPU time, which the game needs.
        options.add_session_config_entry("session.intra_op.allow_spinning", "0")
        self.model = onnx_asr.load_model("nemo-conformer-tdt", self._folder(), quantization="int8",
                                         sess_options=options, providers=["CPUExecutionProvider"])
        logging.info("Speech recognition ready | Parakeet v3, %d CPU threads, %.1f s",
                     threads, time.perf_counter() - started)

    def _folder(self):
        from huggingface_hub import snapshot_download

        wanted = {"repo_id": self.REPO, "revision": self.REVISION, "allow_patterns": list(self.FILES)}
        try:
            folder = snapshot_download(**wanted, local_files_only=True)
            if all((Path(folder) / name).is_file() for name in self.FILES):
                return folder
        except Exception:  # noqa: BLE001 - not downloaded yet
            pass
        logging.info("Downloading the speech recognition once (about 670 MB) ...")
        return snapshot_download(**wanted)

    def transcribe(self, audio16k):
        from text_tools import fix_names, sounds_german

        if audio16k.size < 16000 * 0.3:
            return "", None
        # A little silence around it: without, the first and last word suffer.
        audio = np.pad(audio16k.astype(np.float32), 3200)
        text = fix_names(self.model.recognize(audio, sample_rate=16000).strip())
        return text, ("de" if sounds_german(text) else "en") if text else None


class WhisperCPU:
    """faster-whisper on the CPU with int8, like in the prototype."""

    def __init__(self, model="base", threads=4, language=None, fallback_language="de", min_prob=0.7):
        from faster_whisper import WhisperModel

        started = time.perf_counter()
        self.model = WhisperModel(model, device="cpu", compute_type="int8", cpu_threads=int(threads))
        self.language = language or None
        self.fallback_language = fallback_language or None
        self.min_prob = float(min_prob or 0)
        logging.info("Speech recognition ready | faster-whisper %s, %d CPU threads, %.1f s",
                     model, threads, time.perf_counter() - started)

    # Words the small model otherwise mishears ("Shard" became "Schad" or "Schable"). Keep this
    # short: with a longer list it sometimes returned the list instead of what was said.
    HOTWORDS = "Archie, Shard"

    def transcribe(self, audio16k):
        if audio16k.size < 16000 * 0.3:
            return "", None
        audio = audio16k.astype(np.float32)
        text, language, probs = self._run(audio, self.language)
        # Short clips make language detection guess. Below min_prob only English and the fallback
        # language count, whichever is more likely. (Always taking the fallback turned accented
        # English into German nonsense.)
        if self.language is None and self.fallback_language and probs.get(language, 0) < self.min_prob:
            likely = max(("en", self.fallback_language), key=lambda name: probs.get(name, 0))
            if likely != language:
                logging.info("Speech recognition unsure (%s %.2f: %s), trying again as %s",
                             language, probs.get(language, 0), text or "-", likely)
                text, language, _ = self._run(audio, likely)
        return text, language

    def _run(self, audio, language):
        segments, info = self.model.transcribe(
            audio, language=language, beam_size=1, condition_on_previous_text=False, vad_filter=True,
            hotwords=self.HOTWORDS,
        )
        text = " ".join(segment.text.strip() for segment in segments).strip()
        return text, info.language, dict(info.all_language_probs or {info.language: 1.0})


def _as_pcm16_mono(path):
    """Pocket TTS wants a plain WAV. 24/32-bit, float or stereo files get a 16-bit mono copy."""
    from scipy.io import wavfile

    rate, data = wavfile.read(path)
    if data.dtype == np.int16 and data.ndim == 1:
        return path
    target = path.with_name(path.stem + ".pcm16.wav")
    if target.is_file() and target.stat().st_mtime >= path.stat().st_mtime:
        return target
    audio = data.astype(np.float64)
    if data.dtype.kind in "iu":
        audio /= float(np.iinfo(data.dtype).max)
    if audio.ndim == 2:
        audio = audio.mean(axis=1)
    audio = audio / (np.abs(audio).max() + 1e-9) * 0.89
    wavfile.write(target, rate, (audio * 32767).astype(np.int16))
    logging.info("Voice sample converted to 16-bit mono: %s", target.name)
    return target
