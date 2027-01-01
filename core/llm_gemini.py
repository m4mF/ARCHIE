"""Streaming Gemini client (generateContent SSE), without extra dependencies."""

import http.client
import json
import logging
import threading
import time

HOST = "generativelanguage.googleapis.com"
PATH = "/v1beta/models/{model}:streamGenerateContent?alt=sse"


NO_KEY = "none"  # for a core without a key, see archie_core.py: asks nobody and fails at once


class GeminiError(RuntimeError):
    pass


class HTTPError(GeminiError):
    def __init__(self, code, detail):
        super().__init__(f"HTTP {code}: {detail[:300]}")
        self.code, self.detail = code, detail


class GeminiLLM:
    """Yields text pieces as Gemini streams them. Provider is swappable: any
    class with the same stream(system, history, user) method works."""

    def __init__(self, api_key, model="gemini-3.5-flash-lite", thinking_level="minimal",
                 max_output_tokens=120, temperature=0.7, timeout=15):
        if not api_key:
            raise GeminiError("No Gemini key found (GEMINI_API_KEY or config.json). Run SETUP.bat.")
        self.api_key = api_key
        self.model = model
        self.thinking_level = thinking_level
        self.max_output_tokens = max_output_tokens
        self.temperature = temperature
        self.timeout = timeout
        self._thinking_supported = True
        self.usable = True         # False: this key has no access to the model
        self.resting_until = 0.0   # time.monotonic() until which another model goes first
        self.limited = False       # the last error was 429
        self._idle = []  # kept-alive HTTPS connections, saves the TLS handshake per question
        self._lock = threading.Lock()

    # --- connections ------------------------------------------------------
    def _take(self):
        with self._lock:
            if self._idle:
                return self._idle.pop()
        return http.client.HTTPSConnection(HOST, timeout=self.timeout)

    def _give_back(self, conn):
        with self._lock:
            if len(self._idle) < 2:
                self._idle.append(conn)
                return
        conn.close()

    def warm_up(self):
        """Open a TLS connection ahead of the first question (no tokens used)."""
        started = time.perf_counter()
        conn = self._take()
        try:
            conn.request("GET", f"/v1beta/models/{self.model}", headers={"x-goog-api-key": self.api_key})
            response = conn.getresponse()
            response.read()
            if response.status != 200:
                logging.warning("Gemini | connection test: HTTP %s (model %s)", response.status, self.model)
            self._give_back(conn)
            if response.status == 200:
                logging.info("Gemini | %s is reachable (%.2f s)", self.model, time.perf_counter() - started)
        except OSError as error:
            conn.close()
            logging.warning("Gemini | connection test failed: %s", error)

    def _body(self, system, history, user, max_tokens=None, thinking=None):
        contents = [
            {"role": "user" if role == "user" else "model", "parts": [{"text": text}]}
            for role, text in history
        ]
        contents.append({"role": "user", "parts": [{"text": user}]})
        config = {"maxOutputTokens": max_tokens or self.max_output_tokens, "temperature": self.temperature}
        if self.thinking_level and self._thinking_supported:
            config["thinkingConfig"] = {"thinkingLevel": thinking or self.thinking_level}
        return {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": contents,
            "generationConfig": config,
        }

    def stream(self, system, history, user, stop=None, max_tokens=None, thinking=None):
        """thinking: another level than usual for this one request. Its tokens count towards max_tokens."""
        if self.api_key == NO_KEY:
            raise GeminiError("no Gemini key")
        try:
            yield from self._stream(self._body(system, history, user, max_tokens, thinking), stop)
        except HTTPError as error:
            if error.code == 400 and "thinking" in error.detail.lower() and thinking and thinking != self.thinking_level:
                yield from self.stream(system, history, user, stop, max_tokens)
                return
            # Older/other models may reject thinkingConfig: retry once without it.
            if error.code == 400 and "thinking" in error.detail.lower() and self._thinking_supported:
                logging.info("Gemini | thinkingConfig rejected, trying without it.")
                self._thinking_supported = False
                yield from self._stream(self._body(system, history, user, max_tokens), stop)
                return
            raise

    def _stream(self, body, stop=None):
        started = time.perf_counter()
        payload = json.dumps(body).encode("utf-8")
        headers = {"Content-Type": "application/json", "x-goog-api-key": self.api_key}
        conn = self._take()
        try:
            conn.request("POST", PATH.format(model=self.model), body=payload, headers=headers)
            response = conn.getresponse()
        except (OSError, http.client.HTTPException):
            conn.close()  # a kept-alive connection may have been closed by Google: retry fresh once
            conn = http.client.HTTPSConnection(HOST, timeout=self.timeout)
            conn.request("POST", PATH.format(model=self.model), body=payload, headers=headers)
            response = conn.getresponse()
        logging.info("TIMING | Gemini response header after %.2f s (HTTP %s, %s)",
                     time.perf_counter() - started, response.status, self.model)
        if response.status != 200:
            detail = response.read(600).decode("utf-8", "replace")
            conn.close()
            raise HTTPError(response.status, detail)
        finished = False
        try:
            for piece in parse_sse(iter(response.readline, b"")):
                if stop is not None and stop.is_set():
                    return
                yield piece
            finished = True
        finally:
            if finished:
                self._give_back(conn)
            else:
                conn.close()


def parse_sse(lines):
    """Parse an SSE byte-line iterable from streamGenerateContent into text pieces."""
    for raw in lines:
        line = raw.decode("utf-8", "replace").strip()
        if not line.startswith("data:"):
            continue
        data = line[5:].strip()
        if not data or data == "[DONE]":
            continue
        try:
            event = json.loads(data)
        except ValueError:
            continue
        if "error" in event:
            raise GeminiError(str(event["error"])[:300])
        for candidate in event.get("candidates", []):
            for part in candidate.get("content", {}).get("parts", []):
                if part.get("thought"):
                    continue
                text = part.get("text")
                if text:
                    yield text
