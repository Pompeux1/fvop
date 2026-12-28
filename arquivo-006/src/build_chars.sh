#!/bin/bash
# Builds every character of the film into assets/lib (not in git: 70 MB, made from the code). BPY = a python with Blender's bpy module.
cd "$(dirname "$0")/bl"
BPY=${BPY:-/opt/bl/v/bin/python}
for c in "mae('eyes')" "mae('neck')" "mae('chest')" "mae('under')" "raimundo('water')" "raimundo('stand')" "raimundo('hang')" "avo()" "braco()"; do
  "$BPY" chars.py "$c" || exit 1
done
