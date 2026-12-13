# Shared paths and hub client for the hooks (sourced, not executed).
# The hub (hub/hub.py) does the speaking when it is running; every hook can also work without it.
if [ -z "${CS_ROOT:-}" ]; then
  case ${BASH_SOURCE[0]} in   # a subshell is 0.33 ms of every hook (measured); only a relative path needs it
    /?*/hooks/lib.sh) CS_ROOT=${BASH_SOURCE[0]%/hooks/lib.sh} ;;
    *) CS_ROOT=$(cd "${BASH_SOURCE[0]%/*}/.." && pwd) ;;
  esac
fi
if [ -z "${CS_RUN:-}" ]; then
  if [ -n "${XDG_RUNTIME_DIR:-}" ]; then CS_RUN=$XDG_RUNTIME_DIR/sidetone; else CS_RUN=/tmp/sidetone-$UID; fi
fi
# /tmp/sidetone-UID is a name any other user of the machine can make first. A run folder that
# is not ours holds no hub of ours: the hooks then go on as with no hub, and none is started in it.
# One not there yet is made here, so that nobody can take the name between this line and its use.
# Nor a link, which they can point at a folder of ours that others may write in.
[ -e "$CS_RUN" ] || mkdir -p -m 700 "$CS_RUN" 2>/dev/null
[ ! -L "$CS_RUN" ] && [ -O "$CS_RUN" ] || { CS_RUN_REFUSED=$CS_RUN; CS_RUN=/dev/null/sidetone; }
CS_STATE=${CS_STATE:-${XDG_STATE_HOME:-$HOME/.local/state}/sidetone}
CS_SOCK=$CS_RUN/hub.sock
KOKORO_DIR=${KOKORO_DIR:-$HOME/.local/share/kokoro}

# The hook's input into $input. Not $(cat): starting cat is 1.4 ms (uutils' on Ubuntu 26.04, measured).
# bash 5 reads a pipe in blocks itself; an older one does it byte by byte or has no -N, and keeps cat.
read_input() {
  if [ "${BASH_VERSINFO[0]}" -ge 5 ]; then IFS= read -r -N 2147483647 input || :; else input=$(cat); fi
}

voice_off() { [ -e "$HOME/.claude/voice-off" ]; }

# POST stdin to the hub and print its reply. $1 = path, $2 = max seconds (default 1).
# Fails fast when the hub is not running, so callers can fall back.
hub_post() {
  [ -S "$CS_SOCK" ] || return 1
  curl -sf -m "${2:-1}" --unix-socket "$CS_SOCK" -H 'Expect:' --data-binary @- "http://hub$1"
}

# Start the hub in the background and return at once. A second hub exits by itself (it takes a lock).
hub_start() {
  local py=$KOKORO_DIR/venv/bin/python
  [ -x "$py" ] || py=$(command -v python3) || return 1   # no Kokoro: the hub uses a system voice
  [ -f "$CS_ROOT/hub/hub.py" ] || return 1
  if [ -n "${CS_RUN_REFUSED:-}" ]; then
    echo "The run folder $CS_RUN_REFUSED is not yours (another user made it, or it is a link), so no hub can start there. Set XDG_RUNTIME_DIR to a folder of your own, or have it removed." >&2
    return 1
  fi
  mkdir -p "$CS_RUN" "$CS_STATE" && chmod 700 "$CS_RUN" || return 1
  CS_RUN=$CS_RUN CS_STATE=$CS_STATE KOKORO_DIR=$KOKORO_DIR \
    setsid nohup "$py" -I "$CS_ROOT/hub/hub.py" </dev/null >>"$CS_STATE/hub.log" 2>&1 &
}
