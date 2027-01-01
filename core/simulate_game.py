"""--simulate-game: plays a short fake fight to a running A.R.C.H.I.E. (no game needed)."""

import socket
import time
import uuid

from telemetry import observation_frame

KABUKI = {"current_district_id": "Districts.Kabuki", "native_hierarchy": [
    {"district_id": "Districts.Watson", "localized_name": "Watson"},
    {"district_id": "Districts.Kabuki", "localized_name": "Kabuki"}]}


def life(percent):
    return {"health_current": percent * 4.0, "health_max": 400.0, "life_state": "alive"}


# (seconds to wait before sending, what the operator would see, type, payload)
SCRIPT = (
    (0, "Game loaded", "MENU_STATE", {"is_menu": False, "is_loading": False}),
    (0, "", "PLAYER_LIFE_STATE", life(100)),
    (0, "", "CURRENT_DISTRICT", KABUKI),
    (0, "", "COMBAT_STATE", {"in_combat": False}),
    (2, "Fight begins", "COMBAT_STATE", {"in_combat": True}),
    (4, "Health 60 %", "PLAYER_LIFE_STATE", life(60)),
    (3, "Health 40 %, the warning should come now", "PLAYER_LIFE_STATE", life(40)),
    (8, "Health 75 %", "PLAYER_LIFE_STATE", life(75)),
    (1, "Fight over, the report should come in about 5 s", "COMBAT_STATE", {"in_combat": False}),
)


def run(port, script=SCRIPT, linger=20):
    session = str(uuid.uuid4())
    try:
        conn = socket.create_connection(("127.0.0.1", int(port)), timeout=5)
    except OSError as error:
        print(f"A.R.C.H.I.E. cannot be reached ({error}). Please start him in another window first.")
        return 1
    with conn:
        for wait, note, kind, payload in script:
            time.sleep(wait)
            if note:
                print(note, flush=True)
            conn.sendall(observation_frame(kind, payload, session, str(uuid.uuid4())))
            conn.recv(4096)
        time.sleep(linger)
    print("Simulation finished.")
    return 0
