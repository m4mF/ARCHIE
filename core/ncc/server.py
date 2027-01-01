"""The checklist in the browser. The core switches it on and off and opens it, see archie_core.py.

Off: no thread, no server, nothing is read. On: it looks every few seconds whether a save has changed, reads the newest
one and shows it at http://127.0.0.1:8765/, only on this PC.
"""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import logging
import os
from pathlib import Path
import subprocess
import threading
import time
import uuid
import webbrowser

from ncc.guard import Guard, Save
from ncc.entries import load_hints, load_reference, read
from ncc.page import render, waiting_page
from ncc.saves import default_root, newest, read_metadata, saved_at, snapshot

MODES = ("off", "key")  # in this order in the game's menu, see ArchieSettings.reds
OLDER_NAMES = {"start": "key"}  # up to 0.68a it could also open by itself when the game starts (removed at m4mF's wish)
PORT, PORTS = 8765, 10
LOOK_S = 2.0    # a save counts as written once it looks the same twice
RETRY_S = 10.0  # one that could not be read
OLDER, OLDER_PAUSE_S = 40, 0.1  # so many older saves are looked through at most, with a pause so that his voice does not falter
HEADERS = {
    "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer",
    "Content-Security-Policy": "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; img-src data:; "
                               "form-action 'none'; frame-ancestors 'none'; base-uri 'none'",
}


class _Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = os.name != "nt"  # on Windows two programs would share the port


class Checklist:
    """german: a function, whether the page is German. root: V's saves, by default where the game puts them.
    store: where copies of saves are kept, see guard.py; without it nothing warns."""

    def __init__(self, german, root=None, port=PORT, store=None):
        self.german, self.root, self.port, self.store = german, root, port, store
        self.guard, self.news = None, None  # news: (playthrough, {job: name}, a save to load?) he has not spoken about yet
        self.mode = "off"
        self.lock = threading.Lock()
        self.page, self.revision, self.ready, self.unreadable = None, None, False, False
        self.server, self.stop = None, None

    def set_mode(self, mode):
        mode = OLDER_NAMES.get(mode, mode) if isinstance(mode, str) else "off"
        mode = mode if mode in MODES else "off"
        if mode == self.mode:
            return
        before, self.mode = self.mode, mode
        logging.info("Checklist | %s", {"off": "off", "key": "on, the key opens it in the browser"}[mode])
        if mode == "off":
            self._end()
        elif before == "off":
            self._begin()

    def open(self):
        """Shows it in the browser."""
        if self.mode == "off" or not self.server:
            return
        logging.info("Checklist | %s", self.address())
        threading.Thread(target=self._open, args=(self.address(),), daemon=True).start()

    @staticmethod
    def _open(address):
        """On Windows the Explorer opens it. A browser that we start ourselves belongs to the game, because the game has
        started A.R.C.H.I.E.: Steam then shows Cyberpunk as running until the browser is closed (m4mF, 31 December 2026)."""
        try:
            if os.name == "nt":
                try:
                    subprocess.Popen([str(Path(os.environ.get("SystemRoot", r"C:\Windows")) / "explorer.exe"), address], close_fds=True)
                    return
                except OSError as error:
                    logging.warning("Checklist | the Explorer did not start, opening the browser directly: %s", error)
            webbrowser.open(address)
        except Exception as error:  # noqa: BLE001 - no browser set up: the address is in the log
            logging.warning("Checklist | the browser did not open: %s", error)

    def address(self):
        return f"http://127.0.0.1:{self.server.server_port}/"

    # --- the page ---------------------------------------------------------
    def _begin(self):
        self.page, self.revision, self.ready, self.unreadable, self.news = None, None, False, False, None
        for port in range(self.port, self.port + PORTS):
            try:
                self.server = _Server(("127.0.0.1", port), self._handler())
                break
            except OSError:
                continue
        else:
            logging.warning("Checklist | no free port from %d on, it stays off", self.port)
            return
        self.stop = threading.Event()
        threading.Thread(target=self.server.serve_forever, name="Checklist server", daemon=True).start()
        threading.Thread(target=self._watch, args=(self.stop,), name="Checklist", daemon=True).start()

    def _end(self):
        server, self.server, self.news = self.server, None, None
        if self.stop:
            self.stop.set()
        if server:
            threading.Thread(target=lambda: (server.shutdown(), server.server_close()), daemon=True).start()

    def answer(self, path):
        with self.lock:
            if path == "/status.json":
                return "application/json", json.dumps({"revision": self.revision, "state": "ready" if self.ready else "waiting"}).encode()
            page = self.page
        return "text/html", page or waiting_page(self.german(), self.unreadable).encode("utf-8")

    def _handler(checklist):  # noqa: N805
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                path, port = self.path.split("?")[0], self.server.server_port
                if self.headers.get("Host") not in (f"127.0.0.1:{port}", f"localhost:{port}"):
                    self.send_error(403)  # another website that pretends to be this address
                    return
                if path not in ("/", "/status.json"):
                    self.send_error(404)
                    return
                kind, content = checklist.answer(path)
                self.send_response(200)
                for name, value in {"Content-Type": f"{kind}; charset=utf-8", "Content-Length": str(len(content)), **HEADERS}.items():
                    self.send_header(name, value)
                self.end_headers()
                try:
                    self.wfile.write(content)
                except OSError:  # the browser is gone already
                    pass

            def log_message(self, *_):
                pass
        return Handler

    # --- what V has missed, see guard.py ------------------------------------
    def _missed(self, folder, meta, rows, seen, reference, stop):
        """What the page warns of, or None if that could not be found out."""
        if self.store is None or meta.get("isEndGameSave") is True:  # after the end the game goes back to before it
            return []
        try:
            self.guard = self.guard or Guard(self.store)
            save, names = Save(folder, meta, rows), {r["id"]: r["name"] for r in rows if r["kind"] != "activity"}
            warnings = self.guard.check(save, lambda: self._older(save, seen, reference, stop))
            for warning in warnings:
                warning["name"], warning["by_name"] = names[warning["job"]], names.get(warning.get("by"), "")
                for copy in filter(None, (warning["clean"], warning["earlier"])):
                    copy["there"] = self._still_there(folder.parent / copy["name"], copy["time"])
                    copy["path"] = str(self.store / copy["copy"])
            new = self.guard.to_tell(save.playthrough, warnings)
            soon = [job for job in new if job.startswith("soon:")]
            for job in new:
                logging.info("Checklist | %s %s", names[job.removeprefix("soon:")], "should be done now" if job in soon else "is lost for good")
            if soon:  # first what V can still change, the rest after the next save
                job = soon[0].removeprefix("soon:")
                self.news = (save.playthrough, {soon[0]: names[job]}, next(w["by_name"] for w in warnings if w["job"] == job))
            else:
                self.news = (save.playthrough, {job: names[job] for job in new}, all(w["clean"] for w in warnings if w["job"] in new)) if new else None
            return warnings
        except Exception:  # noqa: BLE001 - the list itself is still right
            logging.exception("Checklist | could not find out what V has missed")
            self.news = None
            return None

    @staticmethod
    def _still_there(folder, time_):
        try:
            return read_metadata(folder)["timestampString"] == time_
        except (OSError, ValueError, KeyError, TypeError):
            return False

    @staticmethod
    def _older(save, seen, reference, stop):
        """(hours played, load) of the other saves of this playthrough, the latest first."""
        found = []
        for folder in seen:
            try:
                meta = read_metadata(folder)
                if folder != save.folder and str(meta.get("playthroughID") or "") == save.playthrough and meta.get("isEndGameSave") is not True:
                    found.append((float(meta.get("playthroughTime") or 0), saved_at(meta), folder.name, folder, meta))
            except (OSError, ValueError, KeyError, TypeError):
                continue

        def load(folder, meta):
            stop.wait(OLDER_PAUSE_S)
            try:
                return Save(folder, meta, read(folder, meta, reference))
            except (OSError, ValueError, KeyError):
                return None  # from another version of the game, or just being overwritten
        older = [entry for entry in sorted(found, key=lambda entry: entry[:3], reverse=True) if entry[0] < save.played]
        for played, _, _, folder, meta in older[:OLDER]:
            yield played, lambda folder=folder, meta=meta: load(folder, meta)

    def told(self, playthrough, jobs):
        """He has said it."""
        self.guard.told(playthrough, jobs)
        news = self.news
        if news and news[0] == playthrough and set(news[1]) <= set(jobs):
            self.news = None

    # --- the saves --------------------------------------------------------
    def _watch(self, stop):
        root = self.root or default_root()
        reference, hints = load_reference(), load_hints()
        before, shown, failed, retry_at = None, None, None, 0.0
        while not stop.is_set():
            seen = snapshot(root)
            now = (seen, self.german())
            if seen and seen == before and now != shown and (now != failed or time.monotonic() >= retry_at):
                try:
                    started = time.perf_counter()
                    folder, meta = newest(seen)
                    rows = read(folder, meta, reference)
                    revision = uuid.uuid4().hex
                    if snapshot(root)[folder] != seen[folder]:
                        raise ValueError("the save changed while it was read")
                    missed = self._missed(folder, meta, rows, seen, reference, stop)
                    page = render(meta, rows, hints, revision, now[1], missed, str(root)).encode("utf-8")
                    if stop.is_set():
                        return
                    with self.lock:
                        self.page, self.revision, self.ready = page, revision, True
                    shown = now
                    logging.info("Checklist | %s read in %.2f s, %d done", folder.name, time.perf_counter() - started,
                                 sum(r["status"] == "completed" for r in rows))
                except Exception as error:  # noqa: BLE001 - the last good list stays, and so does everything else about him
                    with self.lock:
                        self.ready, self.unreadable = False, True
                    if now != failed:
                        logging.warning("Checklist | waiting for a readable save: %s", error)
                    failed, retry_at = now, time.monotonic() + RETRY_S
            before = seen
            stop.wait(LOOK_S)
