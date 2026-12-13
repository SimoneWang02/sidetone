#!/bin/bash
# Six runs each of 521bea6 (before) and 1e5410f (malloc_trim), alternating, fresh process each,
# under the model lock and a 4 GB cap. argv: scratch folder holding <sha>/hub and parts.json
S=$1; HERE=$(dirname "$(readlink -f "$0")")
for i in 1 2 3 4 5 6; do
  for c in $([ $((i % 2)) = 1 ] && echo 521bea6 1e5410f || echo 1e5410f 521bea6); do
    avail=$(awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo)
    line=$(flock ~/personal/sidetone-swarm/model.lock systemd-run --user --scope -q -p MemoryMax=4G -- \
      ~/.local/share/kokoro/venv/bin/python -I "$HERE/hublike.py" "$S/$c/hub/" "$S/parts.json" "$HERE/recordings.txt")
    echo "${line%\}}, \"run\": $i, \"avail_mb\": $avail}"
  done
done
