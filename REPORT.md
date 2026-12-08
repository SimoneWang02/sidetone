State: working

# silent-end: a turn that ends without its line; questions said, not signalled

## 1. Built

- **A turn with no spoken line says so** (`hub/hub.py` `_end_unspoken`, the `Stop` branch):
  a new "done" sound (`sounds.TONES["done"]`, one note left to ring, the only one-note sound),
  then "<title> is done" in the session's voice, or "<title> is waiting on background work"
  when `Stop`'s `background_tasks` lists something running or Claude Code's session file says
  `shell`. Setting `unspoken_end`, "Turn Ends Without a Line": Sound and Title (default),
  Sound Only, Off. The name is `base.name_to_say(s)`: the session's title, else its folder name
  as said ("api server"), for other branches to use. Not while its turn is being stopped
  ("Stopped" says it); no sound with the voice off or the session muted (the line is shown).
- **"Waiting on background work" is a state of its own**, `background`, not `done`, whether or
  not the line was spoken. Back to `done` when its file says `idle` (its work ended without
  waking it); a turn that wakes makes it `working` as before. Kept across a hub restart. A late
  streamed batch with the line already said by `Stop` is not said again in this state either.
  Tests: `tests/test_silent_end.py` (`NameToSay`, `TurnWithoutALine`).

- **The end key's question is said, not a sound** (`hub/talk.py` `_end_held`): "<title> is
  still running something. Press again to end it." and "<title> asks in its terminal before it
  ends.", in the session's voice, whatever `talk_feedback` is (before: the "queued" sound and no
  words with the default). Tests: `tests/test_session_keys.py` (the end key with background work).
- **The usage limit says when work can go on** (`hub/hub.py`, `StopFailure`): "Usage limit
  reached. Back at 4:20 AM.", the time from the event's `last_assistant_message`
  (`usage.clock`); "Usage limit reached." when it has none. No reason given ("unknown"): "My
  turn failed. The terminal says why." Other errors as before ("I hit an error: server error").
  Tests: `tests/test_silent_end.py` (`UsageLimitSaysWhen`), `tests/test_hub.py` (`AtTheUsageLimit`).

- **The overlay's light for `background`** (`overlay/Overlay.cs`, `Orb`): the blue of work,
  filled as "done" is, with three still white dots where "done" has its check; it does not
  move. A picture view `background-closed` / `background-open` in `tests/overlay_check.py`
  ("notes" waiting on background work beside the other states).

## 2. Pictures and numbers

- `~/personal/sidetone-work/pictures/silent-end/before/background-{closed,open}.png`: the code
  before this branch fed the same state: an idle light (grey dot), as a state it does not know.
- `~/personal/sidetone-work/pictures/silent-end/after/background-{closed,open}.png`: the new
  light, bottom of the bar, beside done (green check), working (blue arc), needs you (amber),
  failed (red cross). Opaque only; not taken with `--glass` or over a white window.
  Dots: 1.7 px radius, 5 px apart, centred in the 13 px light.

## 3. Choices I made

In `~/personal/sidetone-work/questions/silent-end.md`: the sound's shape, the setting's name,
the light's look, English-only words, and the "asks in its terminal" line said as well.

## 5. Not checked

(filled in at the end)
