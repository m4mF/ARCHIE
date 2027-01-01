#!/bin/sh
# Builds ARCHIE.archive. $1: WolvenKit's console tool (NuGet: wolvenkit.cli 9.1.0), $2: folder for the result
set -e
cd "$(dirname "$0")"; T="$1"; W="$(mktemp -d)"; D=mod/archie_quests
python3 -B build.py "$W/raw"
mkdir -p "$W/stage/ARCHIE/$D" "$W/back" "$2"
for f in "$W/raw/$D"/*.json; do "$T" convert deserialize "$f" -o "$W/stage/ARCHIE/$D"; done
"$T" pack "$W/stage/ARCHIE" -o "$2"
cp ARCHIE.archive.xl "$2/"
echo "$W"
