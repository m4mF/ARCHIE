"""Writes the texts of the Mod Settings page as JSON for WolvenKit. Run by menu.sh: python3 -B build_menu.py <folder>"""

import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
from menu_texts import PREFIX, TEXTS

folder = Path(sys.argv[1]) / "mod" / "archie_menu"
folder.mkdir(parents=True, exist_ok=True)
for column, language in enumerate(("en", "de")):
    entries = [{"$type": "localizationPersistenceOnScreenEntry", "femaleVariant": words[column], "maleVariant": "",
                "primaryKey": "0", "secondaryKey": PREFIX + key} for key, words in TEXTS.items()]
    root = {"$type": "JsonResource", "cookingPlatform": "PLATFORM_PC",
            "root": {"HandleId": "0", "Data": {"$type": "localizationPersistenceOnScreenEntries", "entries": entries}}}
    data = {"Header": {"WolvenKitVersion": "8.17.4", "WKitJsonVersion": "0.0.9", "GameVersion": 2310,
                       "ExportedDateTime": "1970-01-01T00:00:00Z", "DataType": "CR2W", "ArchiveFileName": ""},
            "Data": {"Version": 195, "BuildVersion": 0, "RootChunk": root, "EmbeddedFiles": []}}
    (folder / f"menu_{language}.json.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
