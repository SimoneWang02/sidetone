#!/bin/bash
# Two rounds over the five recordings, main (85899a1) and 521bea6 alternating, each in a fresh
# process under the model lock and a 4 GB cap. argv: scratch folder holding <sha>/hub
S=$1; R=~/.local/state/sidetone/recordings; HERE=$(dirname "$(readlink -f "$0")")
for round in 1 2; do
  for rec in $(cat "$HERE/recordings.txt"); do
    for c in 85899a1 521bea6; do
      [ $round = 2 ] && c=$([ $c = 85899a1 ] && echo 521bea6 || echo 85899a1)  # other order in round 2
      card=$(nvidia-smi --query-gpu=utilization.gpu,memory.used --format=csv,noheader,nounits | tr -d ' ')
      line=$(flock ~/personal/sidetone-swarm/model.lock systemd-run --user --scope -q -p MemoryMax=4G -- \
        ~/.local/share/kokoro/venv/bin/python -I "$HERE/first.py" "$S/$c/hub/" "$R/$rec")
      echo "${line%\}}, \"round\": $round, \"card_before\": \"$card\", \"load1\": \"$(cut -d' ' -f1 /proc/loadavg)\"}"
    done
  done
done
