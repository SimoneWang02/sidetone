#!/usr/bin/env bash
# Runs the full suite of a checkout N times, one after another, each isolated as RULES.md says
# (own run, state and config folders, no overlay, no voice, no terminal tint), in a 4 GB memory
# scope, without the hooks' test lock, so it overlaps whatever the other sessions are testing.
# Usage: run.sh CHECKOUT OUT_DIR [N]
tree=$1 out=$2 n=${3:-3}
mkdir -p "$out"
for i in $(seq "$n"); do
  run=$(mktemp -d /tmp/sw-fl-XXXX) state=$(mktemp -d /tmp/sw-fl-st-XXXX) conf=$(mktemp -d /tmp/sw-fl-cf-XXXX)
  {
    echo "run $i start $(date +%T) load $(cut -d' ' -f1-3 /proc/loadavg)"
    echo "other unittest runs at start: $(pgrep -fc 'unittest discover' ) (this one not yet started)"
  } > "$out/run$i.log"
  start=$(date +%s.%N)
  ( cd "$tree" && env CS_RUN="$run" CS_STATE="$state" XDG_CONFIG_HOME="$conf" SIDETONE_OVERLAY=off \
      SIDETONE_TTS=null SIDETONE_TERMINAL=off \
      systemd-run --user --scope -q -p MemoryMax=4G -- \
      ~/.local/share/kokoro/venv/bin/python -I -m unittest discover -s tests -v --durations 10 ) >> "$out/run$i.log" 2>&1
  rc=$?
  echo "run $i end $(date +%T) rc $rc seconds $(echo "$(date +%s.%N) - $start" | bc) load $(cut -d' ' -f1-3 /proc/loadavg)" >> "$out/run$i.log"
  rm -rf "$run" "$state" "$conf"
done
