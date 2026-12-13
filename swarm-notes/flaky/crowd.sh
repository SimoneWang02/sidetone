#!/usr/bin/env bash
# Runs C copies of the full suite at once, in one 4 GB memory scope, R rounds; each copy isolated
# as RULES.md says. Usage: crowd.sh CHECKOUT OUT_DIR [COPIES] [ROUNDS]
tree=$1 out=$2 c=${3:-3} r=${4:-2}
export tree
mkdir -p "$out"
one() {  # one copy: its own folders, its own log
  local log=$1 run state conf
  run=$(mktemp -d /tmp/sw-cr-XXXX) state=$(mktemp -d /tmp/sw-cr-st-XXXX) conf=$(mktemp -d /tmp/sw-cr-cf-XXXX)
  ( cd "$tree" && env CS_RUN="$run" CS_STATE="$state" XDG_CONFIG_HOME="$conf" SIDETONE_OVERLAY=off \
      SIDETONE_TTS=null SIDETONE_TERMINAL=off \
      ~/.local/share/kokoro/venv/bin/python -I -m unittest discover -s tests -v ) > "$log" 2>&1
  echo "rc $?" >> "$log"
  rm -rf "$run" "$state" "$conf"
}
export -f one
for i in $(seq "$r"); do
  echo "round $i start $(date +%T) load $(cut -d' ' -f1-3 /proc/loadavg)" >> "$out/rounds.txt"
  args=(); for j in $(seq "$c"); do args+=("$out/crowd$i-$j.log"); done
  systemd-run --user --scope -q -p MemoryMax=4G -- bash -c 'for l in "$@"; do one "$l" & done; wait' _ "${args[@]}"
  echo "round $i end $(date +%T) load $(cut -d' ' -f1-3 /proc/loadavg)" >> "$out/rounds.txt"
done
