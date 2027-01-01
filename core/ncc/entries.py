"""Every job and activity of the game with what the save says about it."""

import json
from pathlib import Path

from ncc.categories import GROUPS, classify
from ncc.saves import LIFE_PATHS, quest_states

DATA = Path(__file__).resolve().parent / "data"
STARTS = {"q000_street_kid": "StreetKid", "q000_nomad": "Nomad", "q000_corpo": "Corpo"}
STATES = {"Succeeded": "completed", "Active": "active", "Failed": "failed", "Inactive": "inactive", "Undefined": "open"}
# In the journal from the first minute of a new game, but it begins with a call at the end of this job.
NOT_BEFORE = {"q300_phantom_liberty": "quests/main_quest/act_01/q110_03_cyberspace"}


def load_reference():
    return json.loads((DATA / "game_reference.json").read_text(encoding="utf-8"))["entries"]


def load_hints():
    return json.loads((DATA / "completion_hints.json").read_text(encoding="utf-8"))["hints"]


def finished(save_ids, reference):
    """The ids of the reference that the save lists as finished. One of its ids can stand for several quests ("q001"):
    then only the journal knows which."""
    done = set()
    for save_id in save_ids:
        exact = [r for r in reference if r["id"] == save_id]
        found = exact or [r for r in reference if r["kind"] != "activity" and r["id"].startswith(save_id + "_")]
        if any(r["kind"] != "activity" for r in found):
            found = [r for r in found if r["kind"] != "activity"]
        if len({r["name"] for r in found}) == 1:
            done |= {(r["origin"], r["id"], r["kind"]) for r in found}
    return done


def rows(meta, states, reference):
    """One row per entry. states: from quest_states()."""
    life_path = LIFE_PATHS.get(meta.get("lifePath"), meta.get("lifePath"))
    done = finished(dict.fromkeys(meta["finishedQuests"].split()), reference)
    groups = {}
    for record in reference:  # the same one is sometimes in two categories of the journal
        groups.setdefault((record["origin"], record["id"], record["name"], record["kind"]), []).append(record)
    out = []
    for (origin, identifier, name, kind), records in groups.items():
        if identifier in STARTS and life_path in STARTS.values() and STARTS[identifier] != life_path:
            continue
        categories = [r["category"] for r in records]
        paths = list(dict.fromkeys(r["path"] for r in records))
        # A marker on the map stays "Active" in the journal after it is done, so only the finished ids count for it.
        found = {states[p] for p in paths if p in states} if kind != "activity" else set()
        if len(found) > 1:
            status = "unclear"
        elif found:
            status = STATES[found.pop()]
        else:
            status = "completed" if (origin, identifier, kind) in done else "open"
        first = NOT_BEFORE.get(identifier)
        if first and status == "active" and states.get(first) not in ("Active", "Succeeded"):
            status = "open"
        row = {"id": identifier, "name": name, "origin": origin, "kind": kind, "paths": paths, "status": status,
               "category": "CyberPsycho" if "CyberPsycho" in categories else categories[0]}
        row.update(classify(row, records))
        out.append(row)
    return shown(out)


def shown(found):
    """Without test entries, and without the second marker of the same thing."""
    encounters = {(r["origin"], r["id"]) for r in found if r["display_subgroup"] == "World encounter markers"}
    return [r for r in found if r["display_group"] != "review"
            and not (r["display_group"] == "cyberpsycho" and r["display_subgroup"] == "Map markers")
            and not (r["id"].endswith("_entry_mappin") and (r["origin"], r["id"][:-len("_entry_mappin")]) in encounters)]


def read(folder, meta, reference):
    paths = {r["path"] for r in reference if r["kind"] != "activity"}
    return sorted(rows(meta, quest_states(folder, meta, paths), reference),
                  key=lambda r: (list(GROUPS).index(r["display_group"]), r["display_subgroup"], r["name"].casefold(), r["id"]))
