"""What V can answer in the phone chats, for the core: archie-core-cpu/lore/chat_replies.json. Run after a change to texts.py.

Prints the table CHAT_CHOICES for the game mod (init.lua), which reports the replies V has picked.
"""

import json
from pathlib import Path
import sys

sys.argv[1:] = sys.argv[1:] or ["/tmp/unused"]  # build.py wants a folder
import build

TARGET = Path(__file__).resolve().parent.parent / "archie-core-cpu" / "lore" / "chat_replies.json"
CONTACT = {"chat1": build.UNKNOWN, "chat2": build.UNKNOWN, "chat3": build.UNKNOWN, "chat4": build.ARCHIE}


def replies():
    """id of the reply -> what he had written before it, what V wrote, what he answered"""
    found = {}
    for chat in build.CHATS:
        before = ""
        for id_, line, _ in build.steps(chat):
            if isinstance(line, str):
                before = line
                continue
            for c, choice in enumerate(line):
                found[build.option_id(id_, c)] = [before, choice[0], choice[1]]
            before = ""  # his answer depends on the choice
    return found


def choices():
    """contact -> the choices in it, as init.lua has them"""
    found = {}
    for chat in build.CHATS:
        for id_, line, _ in build.steps(chat):
            if isinstance(line, list):
                found.setdefault(CONTACT[chat], []).append(f"{id_}:{len(line)}")
    return {contact: " ".join(ids) for contact, ids in found.items()}


if __name__ == "__main__":
    TARGET.write_text(json.dumps(replies(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(choices())
