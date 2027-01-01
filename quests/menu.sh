#!/bin/sh
# Builds ArchieMenu.archive, the texts of the Mod Settings page. $1: WolvenKit's console tool (NuGet: wolvenkit.cli 9.1.0), $2: folder for the result
set -e
cd "$(dirname "$0")"; T="$1"; W="$(mktemp -d)"; D=mod/archie_menu
python3 -B build_menu.py "$W/raw"
mkdir -p "$W/stage/ArchieMenu/$D" "$2"
for f in "$W/raw/$D"/*.json; do "$T" convert deserialize "$f" -o "$W/stage/ArchieMenu/$D"; done
"$T" pack "$W/stage/ArchieMenu" -o "$2"
cp ArchieMenu.archive.xl "$2/"
echo "$W"
