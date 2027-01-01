"""Counts Gemini requests per day so that spontaneous remarks never use up the free
quota. The operator's own questions are always sent and may use the rest."""

from datetime import datetime, timedelta, timezone
import json
import logging
import threading
import time


def quota_day():
    # Google resets the free quota at midnight Pacific time. UTC-8 is exact in
    # winter and an hour late in summer, which is close enough here.
    return (datetime.now(timezone.utc) - timedelta(hours=8)).date().isoformat()


class GeminiBudget:
    def __init__(self, path, spontaneous_max, pause_s=600):
        self.path, self.spontaneous_max, self.pause_s = path, spontaneous_max, pause_s
        self.lock = threading.Lock()
        self.paused_until = 0.0
        self.told = None
        self.day, self.total, self.spontaneous = quota_day(), 0, 0
        try:
            saved = json.loads(path.read_text(encoding="utf-8"))
            if saved["day"] == self.day:
                self.total, self.spontaneous = int(saved["total"]), int(saved["spontaneous"])
        except (OSError, ValueError, KeyError, TypeError):
            pass

    def _roll(self):
        today = quota_day()
        if today != self.day:
            self.day, self.total, self.spontaneous = today, 0, 0

    def count(self, spontaneous):
        with self.lock:
            self._roll()
            self.total += 1
            self.spontaneous += bool(spontaneous)
            try:
                self.path.parent.mkdir(exist_ok=True)
                self.path.write_text(json.dumps({"day": self.day, "total": self.total,
                                                 "spontaneous": self.spontaneous}), encoding="utf-8")
            except OSError:
                pass  # counting goes on in memory

    def allows_remark(self):
        with self.lock:
            self._roll()
            if time.monotonic() < self.paused_until:
                return False
            if self.spontaneous < self.spontaneous_max:
                return True
            if self.told != self.day:
                self.told = self.day
                logging.info("Gemini | %d of his own comments today, the rest is kept for your questions.",
                             self.spontaneous)
            return False

    def limit_hit(self):
        """Google answered 429 (too many requests)."""
        with self.lock:
            self.paused_until = time.monotonic() + self.pause_s
        logging.warning("Gemini | limit reached, his own comments pause for %d minutes.", self.pause_s // 60)
