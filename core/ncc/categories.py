"""Sorts the entries of the list: group, subgroup, fixer, district."""
import json
import re
from collections import Counter
from pathlib import Path

GROUPS = {
    "main": "Main Jobs",
    "side": "Side Jobs",
    "gigs": "Gigs",
    "rewards": "Fixer Rewards",
    "ncpd": "NCPD Scanner Activities",
    "cyberpsycho": "Cyberpsycho Sightings",
    "vehicles": "Vehicles",
    "courier": "Courier Jobs",
    "map": "Other Map Activities",
    "review": "Unclassified / Technical",
}
DISTRICTS = {"wat":"Watson", "wbr":"Westbrook", "cct":"City Center", "hey":"Heywood",
             "std":"Santo Domingo", "pac":"Pacifica", "bls":"Badlands"}
DISTRICT_PATHS = {"watson":"Watson", "wesbrook":"Westbrook", "westbrook":"Westbrook",
                  "city_center":"City Center", "heywood":"Heywood", "santo_domingo":"Santo Domingo",
                  "pacifica":"Pacifica", "badlands":"Badlands"}
SUBDISTRICTS = {"kab":"Kabuki","lch":"Little China","nid":"Northside","hil":"Charter Hill",
                "jpn":"Japantown","nok":"North Oak","cpz":"Corpo Plaza","dtn":"Downtown",
                "gle":"The Glen","rey":"Vista del Rey","spr":"Wellsprings",
                "arr":"Arroyo","rcr":"Rancho Coronado","cvi":"Coastview","wwd":"West Wind Estate"}
VARIANTS = {"GangWatchVariant":("ncpd","Assault in Progress"),
            "OutpostVariant":("ncpd","Suspected Organized Crime Activity"),
            "HiddenStashVariant":("ncpd","Reported Crime"),
            "HuntForPsychoVariant":("cyberpsycho","Map markers"),
            "ResourceVariant":("map","Illegal Entry"),
            "Zzz12_WorldEncounterVariant":("map","World encounter markers")}
FIXER_FILE = Path(__file__).resolve().parent / "data" / "fixers.json"
_fixers = json.loads(FIXER_FILE.read_text(encoding="utf-8-sig"))
FIXERS = _fixers["fixers"]
GIG_FIXERS = {key: entry["fixer"] for key, entry in _fixers["gigs"].items()}
TECHNICAL_IDS = {"generic_sts_quest","investigative_testing","investigative_testing_002","vsr_test"}

def classify(row, records):
    identifier, name, category = row["id"], row["name"], row["category"]
    paths = row["paths"]
    parts = {part for path in paths for part in path.split("/")}
    group, subgroup, basis = "review", "Other unclassified entries", "No recognized source category"
    district, subdistrict, location_basis = "", "", ""
    # Only use known regional path tokens or structured regional ID prefixes.
    regions = {DISTRICT_PATHS[p] for p in parts if p in DISTRICT_PATHS}
    match = re.match(r"^(?:ma|sts)_([a-z]+)_([a-z]+)_", identifier)
    if match and match[1] in DISTRICTS:
        regions.add(DISTRICTS[match[1]])
        subdistrict = SUBDISTRICTS.get(match[2], "")
        location_basis = "Regional ID prefix"
    elif regions:
        location_basis = "Journal path"
    if len(regions) == 1:
        district = next(iter(regions))
    elif not regions and row["origin"] == "Phantom Liberty" and (
        category == "StreetStory" or identifier == "combat_zone_reward"):
        district, location_basis = "Dogtown", "Expansion street-story group (provisional)"
    elif len(regions) > 1:
        subdistrict, location_basis = "", "Conflicting district hints"
    if identifier in TECHNICAL_IDS:
        subgroup, basis = "Possible placeholders / test entries", "Known generic or test-like ID; not removed"
    elif row["kind"] == "activity":
        variants = {r.get("map_variant") for r in records}
        variant = next(iter(variants)) if len(variants)==1 else None
        if variant in VARIANTS:
            group, subgroup = VARIANTS[variant]
            basis = "Map marker variant"
        else:
            group, subgroup, basis = "review","Unclassified map markers","Unknown or conflicting marker variant"
    elif category == "MainQuest":
        group, basis = "main","Journal category"
        if "meta" in parts:
            subgroup = "Story journal groups"
        elif row["origin"] == "Phantom Liberty":
            subgroup = "Phantom Liberty"
        elif "prologue" in parts:
            subgroup = "Prologue"
        elif "epilogues" in parts:
            subgroup = "Epilogues"
        else:
            subgroup = "Main storyline"
    elif category in ("SideQuest","MinorQuest"):
        if "vehicle_metaquest" in parts:
            group, subgroup, basis = "vehicles","Vehicle entries","Vehicle journal path"
        else:
            group, subgroup, basis = "side",("Side quests" if category=="SideQuest" else "Minor quests"),"Journal category"
    elif category == "StreetStory":
        if identifier.endswith("_reward"):
            group, subgroup, basis = "rewards","Fixer reward quests","Street-story reward ID"
        else:
            group, subgroup, basis = "gigs","Street stories","Journal category"
    elif category == "CyberPsycho" or (category=="Contract" and name.startswith("Cyberpsycho Sighting:")):
        group, subgroup, basis = "cyberpsycho","Named sightings","Journal category / localized title"
    elif category == "Contract":
        if name.startswith("Reported Crime:"):
            group, subgroup, basis = "ncpd","Reported Crime","Localized journal title"
        elif name.startswith("Suspected Organized Crime Activity:"):
            group, subgroup, basis = "ncpd","Suspected Organized Crime Activity","Localized journal title"
        else:
            group, subgroup, basis = "review","Other contracts","Contract subtype not established"
    elif category == "VehicleQuest":
        group, subgroup, basis = "vehicles","Vehicle entries","Journal category"
    elif category in ("CourierQuest","CourierSideQuest"):
        group, subgroup, basis = "courier",("Courier missions" if category=="CourierQuest" else "Courier side quests"),"Journal category"
    return {"display_group":group, "display_subgroup":subgroup, "classification_basis":basis,
            "fixer":GIG_FIXERS.get(identifier, "") if group in ("gigs","rewards") else "",
            "district":district, "subdistrict":subdistrict, "location_basis":location_basis}

STATUSES = ("completed", "active", "failed", "inactive", "open", "unclear")


def group_counts(rows):
    out = {}
    for group in GROUPS:
        items = [r for r in rows if r["display_group"] == group]
        if items:
            out[group] = {"entries": len(items), **dict(Counter(r["status"] for r in items))}
    return out
