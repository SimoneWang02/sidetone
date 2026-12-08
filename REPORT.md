State: working

# done-seen: "Settle Done Once Seen"

## 1. Built

- `f44b522` The hub keeps one flag per session, `Session.done_seen`, and sends it in each row as
  `seen` (only while the state is `done` and `overlay.settle_seen` is on). Tests:
  `tests/test_hub.py` class `DoneSeen` (finish unseen, select, terminal in front, finish in
  focus, a new turn, talking to it, a hub restart, the setting off).
- (working) The overlay draws the settled check; picture views `done-seen*` in `tests/overlay_check.py`.

## 5. Not checked

- Stopped once by a PC crash at 20:26; the hub commit was not pushed then, pushed after.
