"""Starting and ending together with the game (Windows).

The mod's ArchieLauncher.dll starts START_ARCHIE_CORE.bat --with-game <process id>. It finds the
folder in %LOCALAPPDATA%\\ARCHIE\\core-path.txt, which the core writes on every start. Nothing is
entered into the Windows autostart.
"""

import ctypes
import logging
import os
from pathlib import Path
import socket
import threading
import time

LOCK_NAME = "Local\\ARCHIE_CORE"
ALREADY_EXISTS = 183
SYNCHRONIZE = 0x00100000
INFINITE = 0xFFFFFFFF
_lock = None  # held until the process ends


def _kernel32():
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateMutexW.restype = kernel32.OpenProcess.restype = ctypes.c_void_p
    kernel32.CreateMutexW.argtypes = (ctypes.c_void_p, ctypes.c_int, ctypes.c_wchar_p)
    kernel32.OpenProcess.argtypes = (ctypes.c_uint32, ctypes.c_int, ctypes.c_uint32)
    kernel32.WaitForSingleObject.argtypes = (ctypes.c_void_p, ctypes.c_uint32)
    kernel32.CloseHandle.argtypes = (ctypes.c_void_p,)
    return kernel32


def _port_in_use(port):
    """Versions before the lock existed can only be told by their port."""
    if not port:
        return False
    with socket.socket() as probe:
        try:
            probe.bind(("127.0.0.1", int(port)))
        except OSError:
            return True
    return False


def only_instance(port, patience_s=0):
    """False if A.R.C.H.I.E. is running already. patience_s: time for an old one to finish ending."""
    global _lock
    kernel32, deadline = _kernel32(), time.monotonic() + patience_s
    while True:
        handle = kernel32.CreateMutexW(None, 0, LOCK_NAME)
        taken = ctypes.get_last_error() == ALREADY_EXISTS
        if handle and not taken and not _port_in_use(port):
            _lock = handle
            return True
        if handle:
            kernel32.CloseHandle(handle)
        if time.monotonic() >= deadline:
            return False
        time.sleep(0.5)


def remember_folder(folder, wanted=True):
    """Lets the mod find this folder; with wanted=False it finds nothing and starts nothing."""
    base = os.environ.get("LOCALAPPDATA")
    if not base:
        return
    path = Path(base) / "ARCHIE" / "core-path.txt"
    try:
        if not wanted:
            path.unlink(missing_ok=True)
        elif not path.is_file() or path.read_text(encoding="utf-8").strip() != str(folder):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f"{folder}\n", encoding="utf-8")
            logging.info("Autostart | folder saved for the mod: %s", path)
    except (OSError, ValueError) as error:
        logging.warning("Autostart | %s not written: %s", path, error)


def end_with_game(pid):
    """Ends this process as soon as the game has ended."""
    kernel32 = _kernel32()
    game = kernel32.OpenProcess(SYNCHRONIZE, 0, pid)

    def wait():
        if game:
            kernel32.WaitForSingleObject(game, INFINITE)
        last = threading.Timer(3, os._exit, (0,))  # even if the log hangs, or Steam shows the game as running
        last.daemon = True
        last.start()
        logging.info("The game has ended, A.R.C.H.I.E. ends as well.")
        logging.shutdown()
        os._exit(0)  # daemon threads (audio, keyboard, console) would hold up a normal exit

    threading.Thread(target=wait, name="Game end", daemon=True).start()
