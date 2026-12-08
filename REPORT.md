State: done

# done-seen: "Settle Done Once Seen"

## 1. Built

- `f44b522` **The hub keeps whether a session's end was seen.** `Session.done_seen` (in
  `hub/state.py`, kept in `sessions.json` with the rest, only for a state that has ended) and
  `Hub._chosen`, the session you are at (also kept in `sessions.json` as `chosen`). `Talk._at(s)`
  sets both; it is called where you show you are at a session: `_focus_on` (wheel, arrow keys,
  terminal → session, the new-session key, a typed prompt with `focus_on_prompt`), a typed
  prompt (always), `talk_start` (the session you talk to), the talk tap's `next`, and
  `terminal_in_front` (also when the focus does not move: the session already had it from
  speaking, or the window came back with the same terminal). At `Stop`,
  `done_seen = s.id == _chosen`. A session that speaks moves `talk_target` (the overlay's focus
  frame) but not `_chosen`. Each row sends `seen`: state `done`, `done_seen`, and
  `overlay.settle_seen` on. Setting `overlay.settle_seen` (default on) with its line in
  `settings.SECTIONS` ("Settle Done Once Seen", Overlay page, before "Permission Mode by the
  Name").
  Tests: `tests/test_hub.py`, class `DoneSeen`:
  `test_a_session_that_finishes_away_from_you_keeps_its_full_check_until_selected` (finish
  unseen, then the wheel), `test_its_terminal_coming_to_the_front_is_seeing_it` (the VS Code
  report, while the session already had the focus from speaking),
  `test_the_session_you_are_at_settles_when_it_finishes_even_after_another_spoke` (in focus as
  it finished; then you go to the other terminal and it no longer is),
  `test_a_new_turn_makes_it_unseen_again`, `test_talking_to_a_session_is_seeing_it`,
  `test_kept_over_a_hub_restart`, `test_the_setting_off_keeps_every_check_full`. Written first,
  seen failing (7 errors), then passing; all tests passed on the push.
- `6637789` **The overlay draws it.** `Orb.Seen` from the row's `seen`; the `done` case of
  `Orb.OnRender` draws, when seen, no fill, the ring at 50 % and 1.2 px, the check in the done
  color at 75 % and 1.5 px and 85 % of its size (the design's proposal 2, its SVG values
  scaled to the overlay's light). The stroke-by-stroke drawing of the check when a turn ends is
  kept for both looks. `tests/overlay_check.py`: views `done-seen`, `done-seen-off` (each closed
  and `-open`), `done-seen-island` and `glass-blur-done-seen`/`glass-acrylic-done-seen` with `--glass`;
  `glass_shot` now keeps to `--only` like `shot` (it took every glass picture before).

Files outside the brief's list: `hub/talk.py` (`_focus_on`, `terminal_in_front`, `talk_start`
and the tap live there; four small additions and `_at`), `tests/overlay_check.py` (the views).

## 2. Pictures and numbers

In `~/personal/sidetone-work/pictures/done-seen/`, `before/` taken with this branch's parent's
`Overlay.cs` (an export of `HEAD` before the overlay step, the same picture tool), `after/`
with this branch. Five sessions: sidetone done (seen), api-server done (seen, in focus),
web-app working, data-pipeline done (new), notes needs you.

- `before/done-seen.png`, `after/done-seen.png`: the bar. Before: three identical full checks.
  After: two thin outlines and data-pipeline's full check.
- `before/done-seen-open.png`, `after/done-seen-open.png`: the details out (card and rows). The
  rows carry no check of their own; only the lights beside them change.
- `after/done-seen-off.png`, `-off-open.png`: the setting off: the same as before.
- `after/done-seen-island.png`: the island layout: the same lights, the same rule.
- `before/glass-blur-done-seen.png`, `after/glass-blur-done-seen.png`: on real blur glass over
  the striped test card (white rows): the settled ones are faint but still read as checks.

No speed claim: drawing the settled light is one ellipse and two lines, as the full one.

## 3. Choices made (also in `questions/done-seen.md`)

- Speaking does not count as being in focus: `_chosen` is moved only by you. Otherwise every
  turn's line, which starts before its `Stop`, would settle its own check.
- Talking to a session, even a tap of the talk key, counts as seeing it.
- VS Code's window coming back with the same terminal in front counts as seeing that session
  (the focus still does not move, as before).
- Settles at once, no fade.
- The design's look as drawn; is it too faint over white glass?
- Failed keeps its full look; only done settles.

## 4. Proposed text

`TODO.md`, step 2, the item "Done you have not seen": mark it built:

> - [x] Done you have not seen: a finished session keeps its full check until seen, then a
>       thin outline. — "Settle Done Once Seen", on. **Agreed by the author, 2026-12-07.**
>       Built 2026-12-07 (branch `work/done-seen`); **not yet tried by the author**. Seen =
>       chosen in the overlay, its terminal in front, typed or spoken to, or the session you
>       were at as it finished; a session that speaks takes the focus, not your eyes.

`docs/dev/features.md`, near "Focus":

> - Done you have not seen (2026-12-07, `overlay.settle_seen`, "Settle Done Once Seen", on;
>   the night review's design proposal 2, agreed by the author by voice that evening: with five
>   sessions the bar showed a row of identical checks and could not say whose result was new).
>   A session that finished while you were elsewhere keeps the full check; once you have seen
>   it, its check settles to a thin outline: no fill, the ring at half strength, the check in
>   the done green, thinner and a little smaller (`Orb.Seen`). No new color and no new mark (a
>   white dot was refused on 2026-11-22). The hub keeps `Session.done_seen` and `Hub._chosen`,
>   the session you are at: set by `Talk._at` when you move the focus by hand (wheel, keys,
>   tap), when its terminal comes to the front (also when the focus was already there, from
>   its speaking, or the editor's window came back with the same terminal), when you type to
>   it or hold the talk key for it. A session that speaks takes `talk_target` (the frame in
>   the bar) but not `_chosen`: its line starts before `Stop`, so counting it would settle
>   every check as it is drawn. At `Stop`, `done_seen` is whether it is the session you are
>   at; choosing it later settles it; a new turn decides again at its end. Both are kept in
>   `sessions.json` over a hub restart. Rows send `seen`; only `done` settles (failed keeps
>   its look). The lights are the only place a session's done shows (bar, island, Selected
>   Session, All Sessions: the same `Orb`); the history's per-line checks are about lines, not
>   sessions, and are left as they were. Pictures: `done-seen.png`, `done-seen-open.png`,
>   `done-seen-off.png`, `glass-blur-done-seen.png`.

## 5. Not checked, and for others

- Not seen live in the real overlay with real sessions; the pictures are made-up rows.
- After /clear, `_chosen` still names the cleared session until you type or speak to the new
  one: a turn of the new one that ends before that (a task handed to it by the clear) keeps its
  full check though you were there. Benign (it shows as new), not mended.
- `sidetone target NAME` (`/target` in `hub/server.py`) moves the focus without counting as
  seen: it is a shell command, not a look.
- Stopped once by a PC crash at 20:26; the hub commit was pushed after it.
