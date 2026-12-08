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

## 5. Not checked

(filled in at the end)
