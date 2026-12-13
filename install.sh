#!/usr/bin/env bash
# Installs Sidetone from this checkout: the Python environment, the voice model, and the
# hooks in ~/.claude/settings.json (your existing hooks are kept; a backup is written first).
# Re-running is safe. Options: --no-models (skip downloads), --hooks-only (only settings.json),
# --languages CODES (what you will speak to it, for example en,it; without it the script asks once),
# --vscode or --no-vscode (the VS Code extension; without either the script asks once),
# --gpu or --no-gpu (push-to-talk and the voice on an NVIDIA graphics card; asked once where one is found),
# --mode-events (Claude Code's telemetry to the hub alone, so a permission mode switch shows at once).
set -euo pipefail
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
KOKORO_DIR=${KOKORO_DIR:-$HOME/.local/share/kokoro}
SETTINGS=$HOME/.claude/settings.json
MODELS=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
CONFIG=${XDG_CONFIG_HOME:-$HOME/.config}/sidetone/config.json
models=1 hooks_only=0 languages= vscode=ask gpu=ask mode_events=0
EXTENSION=sidetone.sidetone
. "$ROOT/hooks/settings-lib.sh"
while [ $# -gt 0 ]; do
  case $1 in
    --no-models) models=0 ;;
    --hooks-only) hooks_only=1 ;;
    --languages) [ $# -gt 1 ] || { echo "--languages needs codes, for example: --languages en,it" >&2; exit 2; }
                 languages=$2; shift ;;
    --languages=*) languages=${1#*=} ;;
    --vscode) vscode=yes ;;
    --no-vscode) vscode=no ;;
    --gpu) gpu=yes ;;
    --no-gpu) gpu=no ;;
    --mode-events) mode_events=1 ;;
    *) echo "unknown option: $1" >&2; exit 2 ;;
  esac
  shift
done

if [ $hooks_only = 0 ]; then
  missing=()
  for tool in jq curl paplay; do command -v "$tool" >/dev/null || missing+=("$tool"); done
  if [ ${#missing[@]} -gt 0 ]; then
    echo "Missing: ${missing[*]}. On Debian/Ubuntu: sudo apt install jq curl pulseaudio-utils" >&2
    exit 1
  fi
  command -v uv >/dev/null || { echo "Missing: uv (https://docs.astral.sh/uv/). Install it, then run this again." >&2; exit 1; }
  command -v parec >/dev/null || echo "Note: parec not found, so push-to-talk will be off."
fi

# Every question comes first and the downloads after them, so that someone who walks away
# during the downloads comes back to an install that is done, not to a question.
py=$KOKORO_DIR/venv/bin/python
stt() { local code=$1; shift; "$py" -I -c "import sys; sys.path.insert(0, sys.argv[1]); import stt; $code" "$ROOT/hub" "$@"; }

# Which languages push-to-talk listens for. The speech model is told which ones to expect, so
# a short recording is not taken for a language you never speak. Asked once, of a person at a
# terminal: a choice already in config.json (or --languages) is kept.
# Each language's voices are fetched when it is turned on (Chinese about 430 MB), with the
# downloads below; here a code is only checked. Python may not be set up yet: any python3 can check.
languages_known() {
  local py=$py said
  [ -x "$py" ] || py=$(command -v python3) || return 0
  said=$(stt "
try: stt.setup(sys.argv[2])
except ValueError as e: print(e); sys.exit(3)" "$1" 2>/dev/null) && return 0
  [ $? = 3 ] || return 0   # a python3 too old to read stt.py: turning the languages on checks again
  echo "$said" >&2
  return 1
}
if [ -n "$languages" ]; then
  languages_known "$languages" || exit 2
elif [ $hooks_only = 0 ] && [ -t 0 ] && [ -t 1 ] &&
     ! jq -e 'has("whisper_model") or has("whisper_language")' "$CONFIG" >/dev/null 2>&1; then
  echo "Which languages will you speak to it? Name only those, so a short recording is not taken for another language."
  echo "Its spoken lines are in these languages only. English and Italian come with it; Chinese is about 430 MB more."
  for _ in 1 2 3; do
    read -r -p "Language codes, for example en or en,it (Enter = en): " answer || answer=
    languages_known "${answer:-en}" && languages=${answer:-en} && break
  done
  echo "Change it any time with: sidetone languages en,it"
fi

# Push-to-talk and the voice on an NVIDIA graphics card: a larger speech model that gets more
# words right, as fast as the small one on the processor, and each spoken line starting sooner
# (whisper_device and voice_device "auto" use the card once this is installed). It needs
# NVIDIA's CUDA libraries and onnxruntime-gpu in the environment, about 2.9 GB, and the model,
# 1.6 GB, so it is asked, and only where a card is found; with nobody to ask it is left out.
if [ $hooks_only = 1 ] || [ $gpu = no ] || ! command -v parec >/dev/null; then
  gpu=no
else
  smi=$(command -v nvidia-smi || echo /usr/lib/wsl/lib/nvidia-smi)
  card=$("$smi" --query-gpu=name --format=csv,noheader 2>/dev/null | head -n 1) || card=
  if [ -z "$card" ]; then
    [ $gpu = yes ] && echo "Note: no NVIDIA graphics card found, so push-to-talk stays on the processor."
    gpu=no
  elif [ -x "$py" ] && [ "$(stt 'print(len(stt.gpu_libraries()))')" != 0 ]; then
    gpu=yes  # installed before: kept, and the model fetched if it is missing
  elif [ $gpu = ask ] && [ $models = 1 ] && [ -t 0 ] && [ -t 1 ]; then
    echo "Found an NVIDIA graphics card ($card). Push-to-talk and the voice can run on it: a larger"
    echo "speech model that gets more words right, and each spoken line starting sooner."
    echo "It needs about 4.5 GB of downloads."
    read -r -p "Use the graphics card? (Enter = yes, n = no): " answer || answer=n
    case $answer in ""|[Yy]*) gpu=yes ;; *) gpu=no; echo "Left out. Any time later: ./install.sh --gpu" ;; esac
  fi
fi

# The VS Code extension: it tells the hub which terminal you are in, so going to a terminal
# gives the session running there the focus, and it types Escape into a session's terminal
# when the cancel key stops it. Only where VS Code's `code` command is found.
# Asked once, of a person at a terminal; an extension that is already there is brought up to
# date without asking. With nobody to ask and no option given, VS Code is left alone.
if [ $vscode = ask ]; then
  if [ $hooks_only = 1 ] || ! [ -t 0 ] || ! [ -t 1 ] || ! command -v code >/dev/null 2>&1; then
    vscode=no
  elif code --list-extensions 2>/dev/null | grep -qix "$EXTENSION"; then
    vscode=yes
  else
    echo "VS Code is here. Its Sidetone extension tells the hub which terminal you are in, so going to a terminal gives its session the focus, and it lets the cancel key stop a session at once."
    read -r -p "Install the extension? (Enter = yes, n = no): " answer || answer=n
    case $answer in ""|[Yy]*) vscode=yes ;; *) vscode=no; echo "Not installed. Any time later: sidetone vscode install" ;; esac
  fi
fi

# The downloads.
if [ $hooks_only = 0 ]; then
  echo "Python environment in $KOKORO_DIR/venv"
  mkdir -p "$KOKORO_DIR"
  [ -x "$py" ] || uv venv --python 3.12 "$KOKORO_DIR/venv"
  uv pip install --quiet --python "$py" kokoro-onnx faster-whisper

  if [ $models = 1 ]; then
    for file in kokoro-v1.0.onnx voices-v1.0.bin; do
      [ -s "$KOKORO_DIR/$file" ] && continue
      echo "Downloading $file (the voice model is about 350 MB in total)"
      curl -fL --progress-bar -o "$KOKORO_DIR/$file.part" "$MODELS/$file"
      mv "$KOKORO_DIR/$file.part" "$KOKORO_DIR/$file"
    done
  fi
fi

nofetch=; [ $models = 1 ] || nofetch=--no-download
[ -z "$languages" ] || "$ROOT/bin/sidetone" languages "$languages" $nofetch || exit 2

# The speech model for push-to-talk. Without this it is fetched at the first hold of the talk
# key, which then seems to do nothing for as long as the download takes.
if [ $hooks_only = 0 ] && [ $models = 1 ] && command -v parec >/dev/null; then
  model=$(jq -r '.whisper_model // empty' "$CONFIG" 2>/dev/null) || model=
  echo "Fetching the speech model ${model:=small.en} for push-to-talk (several hundred MB the first time)"
  "$py" -I -c 'import sys; from faster_whisper import download_model; download_model(sys.argv[1])' "$model" >/dev/null 2>&1 ||
    echo "Note: that did not work now; it will be fetched at the first push-to-talk instead."
fi

if [ $gpu = yes ]; then
  echo "Installing NVIDIA's libraries for the graphics card (about 2.9 GB the first time)"
  read -r -a packages <<< "$(stt 'import gpu; print(" ".join(gpu.VOICE_PACKAGES))')"
  uv pip install --quiet --python "$py" "${packages[@]}"
  # onnxruntime-gpu is the same module as onnxruntime, which kokoro-onnx and faster-whisper
  # bring (again, at every run of this script): that one goes, and this one is put back whole.
  ort=$(stt 'import gpu; print(gpu.ONNXRUNTIME)')
  uv pip uninstall --quiet --python "$py" onnxruntime 2>/dev/null || true
  uv pip install --quiet --python "$py" --reinstall-package onnxruntime-gpu "$ort"
  if [ $models = 1 ]; then
    gmodel=$(jq -r '.whisper_gpu_model // empty' "$CONFIG" 2>/dev/null) || gmodel=
    echo "Fetching the speech model ${gmodel:=large-v3-turbo} for the graphics card (about 1.6 GB the first time)"
    "$py" -I -c 'import sys; from faster_whisper import download_model; download_model(sys.argv[1])' "$gmodel" >/dev/null 2>&1 ||
      echo "Note: that did not work now; it will be fetched at the first push-to-talk instead."
  fi
fi

# Add our hooks next to whatever is already registered. An entry of ours from an earlier
# install (any command under this checkout's hooks/) is replaced, so paths stay current; so is
# one written as "$HOME/..." (hooks/settings-snippet.json pasted by hand), as uninstall.sh does.
mkdir -p "$(dirname "$SETTINGS")"
[ -s "$SETTINGS" ] || echo '{}' > "$SETTINGS"
backup=$(settings_backup "$SETTINGS")
# A shell runs each command: a path with a space or a sign of the shell's in it is written quoted,
# or it would be read as several words. The snippet's commands start with "bash ": the scripts'
# own "#!/usr/bin/env bash" costs 1.2 ms a hook where env is uutils' (Ubuntu 26.04, measured).
jq --arg root "$ROOT" '($root | if test("^[A-Za-z0-9_@%+:,./-]+$") then . else @sh end) as $path
    | walk(if type == "string" then split("$HOME/personal/sidetone") | join($path) else . end)' \
  "$ROOT/hooks/settings-snippet.json" |
  jq --arg ours "$ROOT/hooks/" --arg home_form "\$HOME${ROOT#"$HOME"}/hooks/" --slurpfile current "$backup" '
    .hooks as $new
    | ($current[0].hooks // {}) as $old
    | def ours: (.command // "" | ltrimstr("bash ")) as $c
        | any($ours, $home_form, ($ours | rtrimstr("/hooks/") | @sh) + "/hooks/"; . as $start | $c | startswith($start));
      def without_ours: map(.hooks |= map(select(ours | not)) | select(.hooks | length > 0));
      $current[0] + {hooks: (reduce (($old | keys) + ($new | keys) | unique)[] as $event ({};
        .[$event] = (($old[$event] // []) | without_ours) + ($new[$event] // [])))}' | settings_write "$SETTINGS"
echo "Hooks registered in $SETTINGS (backup: $backup)"

# Put the command on the PATH as `sidetone` and the short `st`. A name that already
# belongs to something else is left alone.
BIN=$HOME/.local/bin
mkdir -p "$BIN"
try=$ROOT/bin/sidetone
for name in sidetone st; do
  link=$BIN/$name
  if [ -L "$link" ] && [ "$(readlink -f "$link")" = "$ROOT/bin/sidetone" ]; then
    :
  elif [ -e "$link" ] || [ -L "$link" ] || command -v "$name" >/dev/null 2>&1; then
    echo "Note: '$name' already exists, so it was not linked."
    continue
  else
    ln -s "$ROOT/bin/sidetone" "$link"
  fi
  case ":$PATH:" in *":$BIN:"*) try=$name ;; *) echo "Note: $BIN is not on your PATH, so '$name' will not be found yet." ;; esac
done

# The VS Code extension, as asked above.
if [ $vscode = yes ]; then
  if ! command -v code >/dev/null 2>&1; then
    echo "Note: no 'code' command here, so the VS Code extension was not installed. In a VS Code terminal: sidetone vscode install"
  elif ! "$ROOT/bin/sidetone" vscode install; then
    echo "Note: the VS Code extension could not be installed. Try in a VS Code terminal: sidetone vscode install"
  fi
fi
# Last: when it cannot be turned on the script ends here, with all the rest in place.
[ "$mode_events" = 0 ] || "$ROOT/bin/sidetone" mode-events on
echo "Done. Start a new Claude Code session and it will speak. Try: $try demo"
