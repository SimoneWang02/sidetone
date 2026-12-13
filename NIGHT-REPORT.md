# Night report: overlay (branch swarm/overlay), 2026-12-13

The point first. Two of the looks built on December 10 had faults, both in Selected Session,
both fixed with pictures: the session's row stood off its light whenever the overlay was not
drawn at 100 % (27 px at 75 %), and the card had uneven room round it at a bottom bar (6 px
above, 13 below). The two mends you had agreed to are built: a hotkey that another Sidetone
key already has is refused with a sentence in the window, and the bar goes back to its place
when the taskbar or the display changes. A third fault turned up with design's help: with a
character inside the row, the details were cut 8 px short until the next redraw; fixed. The
Reduce Motion circle, the number inside the light, the key caps, the twenty sessions and the
settings headings held up in pictures. On speed nothing is wrong: the overlay is ready
0.29 s after it starts, rests at about 1 % of a core, and a working session costs 1 to 5 %.
One speed fault fixed (Reduce Motion with the lively arc redrew 59 times a second for a
still picture). And the PowerShell fallback, used where Windows' C# compiler is missing,
had not started since at least November 17; one flag, fixed.

**Morning (after the 06:00 reset).** Built on the orchestrator's word: **Seen Done**, a
setting for the check of a session you have seen. Thin Green is the default and is today's
look, the same pixels as main in five pictures. Firmer is design's proposal: a white check
on a stronger ring. On the opaque bar the check goes from 5.2 to 12.9 to 1 and the ring from
2.5 to 4.3 to 1. **Not pictured on the real glass over white or dark**: the display is
asleep, and then the picture tool's test card never reaches the screen (Found 12). Design's
mock and its numbers for glass over white stand in for that until the screen is awake. The
hunt where Firmer meets the other looks found nothing wrong (section 10).

Everything in `Overlay.cs` needs `sidetone overlay restart`; the hotkey mend needs
`sidetone hub restart`. Nothing here was tried by the author.

Pictures: `~/personal/sidetone-swarm/pictures/overlay/` (`before/`, `after/`, `probe1/`,
`probe2/`, `edges-after/`). The display was asleep all night (see Measured).

## 1. Found

Ranked by how much it would hurt a user.

1. **Selected Session: the row is off its light at any size but 100 % when its card is over
   it.** Fixed (`36bee69`). `overlay/Overlay.cs` `PlaceSides` took the row's place inside the
   details unscaled. With Size at 75 % the row stood 27 px above its light, at 150 % 36 px
   below; the same with a bar that `Fit` shrank for many sessions (a row far down the bar
   is exactly where the card goes over it). With a request showing at 59 % the row was
   108 px off (`probe1/p-focus-top-up-request.png`). Reproduce: Details = Selected Session,
   Size 75, a bar at the bottom of the screen, select the last session. From the change of
   2026-12-10 (`8cb438e`), which was only pictured at 100 %.
2. **The bar stays where it is when the taskbar moves, hides or shows, or the resolution
   changes.** Fixed (`7f3a5c5`). Found by the night of 2026-12-07 and agreed
   as a mend; built tonight.
3. **Selected Session: uneven room round the card.** Fixed (`d5e5b22`). The card's margins
   and the hairlines went by the bar's end of the screen (`Low`), the order of the details
   by where the card has room (`stacked`). Where the two differ, a bottom bar with the card
   under the row (the usual case there) or a top bar with the card over it, the card had
   6 px above and 13 below in place of 10 and 9; beside a key's notice ("Voice is muted")
   15 and 3 in place of 8 and 9. Measured in `design/run1/focus-only.png` against
   `focus-top.png`, and `focus-banner-mute.png`. From `8cb438e` too.
4. **One of Sidetone's keys set to another's combination.** Fixed (`f87fbad`). Found on
   2026-12-07 and agreed as a mend; built tonight.
5. **A character inside the row (Character Place = Inside, Character in the Details on,
   Selected Session): the details are cut 8 px short.** Fixed (`9090fa2`). `Render` measured the details, then `UpdateSprite` put the figure into the row,
   which made the row 8 px taller: 249 px shown for 257, the card's last 2 px cut and its
   edge 3 px from the glass, until something else redrew it. Design saw the 3 px in its
   pictures of my branch and wrote to me; older than tonight. Off by default (Character
   None).
6. **The PowerShell fallback has not started since at least 2026-11-17.** Fixed (`19a5001`). `overlay/overlay.ps1` is what the hub runs when
   Windows' C# compiler is not found or `SIDETONE_OVERLAY=script` is set. PowerShell takes a
   compiler warning for an error, and the source has had one since the digits drawn on a
   light (`FormattedText`, `Overlay.cs:687`, of that date): the script answered "error" and there was no overlay,
   with one line in `hub.log`. Nobody met it because the compiler is on every Windows 10 and
   11; it is the safety net that had the hole. Reproduce: `SIDETONE_OVERLAY=script` and
   `sidetone overlay restart`, or run the script with no input and read its first line.
7. **Reduce Motion with `working_motion: lively` redraws at the screen's rate while nothing
   moves.** Fixed (`770f400`). `Orb.Quick` asked for every frame for a lively working light
   even when Reduce Motion draws it as a still circle. Only reachable through `config.json`
   (`working_motion` is not in the window). From `5d09a17`.
8. **`settings-typing-key.png` showed no key being typed.** Fixed in the picture tool
   (`f71337c`). Its click was placed for the Keys page before the headings of
   2026-12-11 and landed between two rows. A test tool's fault, not the window's: the window
   takes a key as before (`after/settings-typing-key.png`).
9. **With a request while the bar is drawn smaller for many sessions, the card and the
   other small sections stand narrow in the middle of the details.** Not fixed: a look, for
   the author (Decide 1). Twenty sessions, a permission request, Selected Session
   (`probe2/p-many-bottom-right-focus-sidetone-request.png`): the row is 380 px wide, the
   request full size, the card with the four figures 204 px wide and centred. `Section()`
   (`overlay/Overlay.cs`) gives each section a fixed width, centred when the window is wider.
10. **A hotkey without Ctrl, Alt, Shift or Win is written as a word, not drawn as a key, in a
   notice.** Not fixed. `HintRuns` (`overlay/Overlay.cs`) knows a key by its "+", so
   "Ctrl+Alt+M turns it on" gets caps and "F9 turns it on" stays words. Only with a key of
   one's own such as F9 for Mute. A fix needs the hub to send the key apart from the words
   (`hub/permissions.py`, `hub/talk.py`: not my files); small.
11. **Under Reduce Motion the waiting clock's hand still turns and the waiting dot still
   breathes** (`waiting_mark: clock` or `dot`, both only in `config.json`), and the dots of
   "working out what you said" still move. Not fixed: what they should look like still is a
   look, for the author (Decide 2).
12. **The picture tool kept glass pictures of the author's own screen and called them "over
   the test card".** Fixed in the tool (`4bed43d`). `tests/overlay_check.py --glass`: with
   the display asleep the card says it is drawn and never reaches the screen, so the copy
   of the screen held the windows that were really behind the overlay (VS Code here).
   Three times of three at 06:15; design's glass pictures of 00:40, with the screen still
   on, are right. A test tool's fault, not the overlay's. The pictures were deleted; they
   never left the machine (pictures are outside git).

Checked and found sound:

- **Reduce Motion circle** (`design/run1/reduce-motion.png`, `reduce-motion-context.png`): a
  whole blue circle with its dot; the context arc is white (orange past the warning) on a
  ring 4.5 px further out with a dark gap between, so the two do not read as one. With
  Reduce Motion nothing is redrawn: 0 frames a second.
- **Twenty sessions** (`many-20-speaking.png`, `many-20-request.png`): bubble and request at
  full size, rows level with their lights. In Selected Session too, first, eleventh and last
  session, top and bottom bar, with and without a request (`probe2/p-many-*.png`): the row
  ends level with its light in each (after tonight's fix), nothing overlaps.
- **The number inside the light** (`waiting.png`, `context-waiting.png`, `talk-queued.png`):
  the digit reads at 100 %, at 75 % and 150 %, and in the small lights of twenty sessions
  (`probe2/p-waiting-75.png`, `p-waiting-150.png`, `p-many-waiting.png`); ten or more is
  "9+" in smaller figures and still inside the ring (`p-waiting-nine-plus-inside.png`).
  While the session needs you its "!" stays; a failed light keeps the corner badge. While
  the working session speaks, its bars take the middle and the number goes to a red badge
  at the corner until the line ends (`p-waiting-while-speaking.png`). With Reduce Motion
  the number sits inside the still circle (`p-waiting-still.png`).
- **Key caps** (`permission.png`, `question*.png`, `plan.png`, `focus-banner-*.png`): one
  look; keys that do not begin alike are each drawn in full, a key left empty is left out.
- **Settings headings, faint Character settings** (`settings-overlay.png`,
  `settings-overlay-character.png`, `settings-keys.png`): nothing cut or out of line.

## 2. Built

One commit per change, each pushed.

- `f87fbad` **A hotkey another Sidetone key already has is refused.** `hub/settings.py`
  (`_taken_by`, `apply`, `reset`, `describe`). The window keeps the old key and says under
  the setting's name, in its red: "Ctrl+Alt+M is already the key for Mute. Change that one
  first, or choose another." (`after/settings-key-refused.png`). The note goes with the next
  change or after a minute. The bar's and the island's focus keys may share a combination
  (only one pair is claimed at a time). Reset of Keys still puts swapped keys back; if a key
  outside the window (`jump`) has a default's combination, the reset is refused whole, not
  left half done, and the window says so under the key that could not go back: "Not reset:
  Ctrl+Alt+R is already the key for Go to the Terminal (jump in config.json). Change that
  one first, or choose another." (`after/settings-key-refused-reset.png`, two lines, nothing
  cut). Design found that this refusal first came with no word in the window; mended in a
  third small commit, with the test. No change in the overlay. Design read the sentence in the window's red on
  the card: 6.0 to 1. Tests: `tests/test_settings.py`
  `test_a_key_another_hotkey_has_is_refused_and_the_window_says_why`,
  `test_keys_that_may_be_the_same`, `test_no_two_keys_of_a_new_install_are_the_same`,
  `test_keys_swapped_go_back_with_reset` (all four failed before).
- `36bee69` **The Selected Session row level at every size** (Found 1). One factor in
  `PlaceSides`. Test: `tests/overlay_check.py --only=focus-low` now also takes the view at
  75 % and 150 % and says how far apart the details and the bar end: -27 px and 36 px
  before, 1 px and -3 px after (the 3 px are the bar's own edge, drawn bigger at 150 %).
- `d5e5b22` **Even room round the card** (Found 3). The hairlines and margins moved into
  `Edges()`, which goes by the order in use. As the two orders now differ by a few pixels
  of height, the card keeps its side until the other fits with 12 px to spare; without
  that it could go back and forth. Proof: `swarm-notes/probe.py edges`, pictures in
  `edges-after/`, read with `swarm-notes/measure.py PICTURE x=200`: a bottom bar and a top
  bar now measure the same (10 above, 9 below; 8 and 9 beside a notice), and over 40 places
  a pixel apart the card changed sides once and was steady at each.
- `770f400` **Reduce Motion with the lively arc: no redraws** (Found 7). One condition in `Orb.Quick`. Measured with `swarm-notes/probe.py still`
  (display asleep): 59 frames a second and 4.6 to 7.5 % of a core before, 0 frames and 0 to
  0.8 % after.
- `f71337c` **The picture tool**: Found 8, and the new picture `settings-key-refused`.
- `9090fa2` **Character inside the row: the details at full height at once** (Found 5). `Render`
  measures the details once more after the figure is in, only when a character is on. Test:
  `tests/overlay_check.py --only=character` sends the same rows again and says whether the
  details change height: "249 px tall, 257 px when drawn again: !! THE DETAILS WERE CUT
  SHORT" before, "257, 257: all of them shown at once" after. Under the card 3 px before,
  9 px after (`before/` and `after/character-sketch-focus-inside.png`).
- `19a5001` **The PowerShell fallback compiles again** (Found 6). One flag in `overlay/overlay.ps1`
  (`-IgnoreWarnings`, as the compiled build has it). Test: `tests/test_overlay_start.py`
  `test_the_script_used_where_that_compiler_is_missing_compiles_it_too` runs the script
  with no input and reads "ready" (it read "error" before). It takes about a second.
- `7f3a5c5` **The bar is placed again when the usable area or the display changes** (Found 2). `Overlay.cs` listens to .NET's `SystemEvents`
  (`UserPreferenceChanged` of the desktop, which Windows raises for a changed work area, and
  `DisplaySettingsChanged`) and then draws and places everything again. Test:
  `tests/overlay_check.py --only=placed-again` pushes the test overlay's bar 200 px aside
  from outside and tells that overlay alone what Windows would say (two new requests to
  `tests/overlay_capture.ps1`, `push` and `tell`); the bar comes back. Without the change it
  stays where it was pushed (run on the reverted source). Nothing on the screen is changed
  by the check. A wallpaper that changes by itself also counts as news of the desktop: the
  bar is then drawn and placed again where it already is (about 3 ms). **Not proved:** a real taskbar being moved; that needs the author's hand
  (see Not checked).
- `c55db82` **Seen Done: Thin Green (today) or Firmer** (the morning's job; design's
  proposal 2). `hub/overlay.py` `seen_done: thin`; a line in `settings.SECTIONS` under
  Settle Done Once Seen, faint with "With Settle Done Once Seen on." while that is off; two
  pens in `Orb` (`Ui.SeenFirm`). Firmer: the ring in Done's color at 80 % and 1.5 px, the
  check in white at 80 % and 1.7 px, still at 85 % of a new check's size and with no fill.
  Proof: `tests/overlay_check.py --only=done-seen` run on main's code and on this branch:
  `done-seen`, `-open`, `-off`, `-off-open` and `-island` hold the same pixels
  (`pictures/overlay/seen/main/` and `branch/`); the new `done-seen-firmer.png` differs
  from `done-seen.png` only in the two seen lights (and the two lights that move). Test:
  `tests/test_settings.py` `test_seen_done_keeps_the_thin_check_and_is_faint_while_checks_do_not_settle`.
  Contrast on the opaque bar (`#282D36`), brightest dot of each against the bar: check 5.2
  to 1 thin and 12.9 firmer, ring 2.5 and 4.3. With a dark Done color of one's own
  (`#1B5E20`) the thin check is 2.3 to 1 and the firmer one 17.8.
- `538b61d` **Settle Done Once Seen no longer says "a thin outline"** (design's check of
  c55db82, 06:40): the description ended "Then its check settles to a thin outline.",
  untrue with Firmer; now "to an outline." One word, in the window. Design's numbers for
  Firmer in its own pictures (`pictures/design/check3/`): check 9.8 to 1 opaque (thin
  4.1), 8.0 over dark, 3.4 over white (thin 1.6). **For the author, from design:** over a
  white window a Firmer seen check (3.4) is about as strong as a new done's (3.5); to
  look at live, and if they read alike, Firmer's check at 65 %.
- `4bed43d` **The picture tool keeps no glass picture without its test card** (Found 12).
  `glass_shot` counts the card's own color in the copy of the screen (296 dots at least in
  every good picture of design's, 20 at most in the wrong ones; the line is at 100) and
  drops the picture with "the test card is not in the copy of the screen (is the display
  asleep?)". Tried: both of this morning's glass pictures are refused. The same commit
  adds two pictures of the settings window from Marks on (`settings-overlay-marks`, and
  `-unsettled` with Seen Done faint under its note; `pictures/overlay/seen/window/`):
  nothing cut, the note on a line of its own.

## 3. Measured

A private overlay (`swarm-notes/probe.py OUT rate|rate20|lines|start`), 2560x1440 at 200 Hz,
100 % scale. Processor share = the overlay's own processor time over 10 to 20 s, as a share
of one core; frames are counted by the overlay. **The display was asleep** (the night keeps
the PC awake, not the screen), so anything that runs at the screen's rate ran at 60 to 90
frames a second, not 200. The same state measured twice differs by up to 5 points, even
with the machine calm, so differences under that mean nothing.

| State (five sessions) | Frames a second | Share of a core (runs) |
|---|---|---|
| Nothing moves (four done, one idle) | 0 | 1.1 %, 0.5 %, 0.9 % |
| One works (calm), one needs you | 31.5, 31.7 | 1.4 %, 4.1 %, 4.9 % |
| The same with Reduce Motion | 0 | 1.1 %, 0.6 %, 0.5 % |
| Reduce Motion and `working_motion: lively`, before the fix | 59.2, 58.7 | 7.5 %, 4.6 % |
| The same after the fix | 0 | 0.8 %, 0.5 %, 0.0 %, 0.8 % |
| `working_motion: lively` | 60.9, 57.8, 62.3 | 6.0 %, 9.5 %, 4.9 % |
| One speaks, bubble out | 90.5, 88.8, 82.8 | 10.1 %, 13.8 %, 19.2 % |

| Twenty sessions (seven work, three need you) | Frames a second | Share of a core |
|---|---|---|
| Bar only | 31.5 | 3.0 to 6.8 % (six runs) |
| All Sessions out | 31.7 | 1.1 to 5.6 % (six runs) |
| Bar only, seven state messages a second | | 5.9 to 9.5 % (five runs) |
| All Sessions out, seven state messages a second | | 14.9 to 22.9 % (four runs) |

- **The 32-a-second timer of 2026-12-07 is in force**: 31.5 where it was 200, and twenty
  sessions cost 3 to 7 % of a core where the night of December 7 measured 14.5 %.
- **Start**: from starting the program to its "ready" line 0.28 to 0.30 s (five starts, the
  program already built; the build after a change of `Overlay.cs` was not timed).
- **Lines from the hub** (`swarm-notes/lines.py`: a silent hub in one process, a counter in
  the overlay's place, twenty sessions, seven starting a tool every two seconds): 7.0
  `state` lines a second, 8.0 KB each, one for each tool start; nothing else is sent while
  nobody speaks. A turn's time is written in minutes, so a quiet working session sends one
  line a minute. While the voice speaks, up to 25 `wave` lines a second (one for each 0.04 s
  heard); while you hold the talk key, 20 `mic` lines a second. The hub session counted the
  same on its side (8.4 a second, 12.9 KB with the history).
- **What a `state` line costs**, timed inside the overlay with a stopwatch that is not in
  the code: 0.5 ms with the bar alone, 3.4 ms with All Sessions out and twenty rows (2.4 ms
  of it measuring the details). At seven a second: 0.4 % and 2.4 % of a core. The rest of
  the rise in the table (to about 15 %) is drawing: about half is the fade-in of a row's
  new words (8.9 % and 8.7 % with the fade switched off, in an experiment).
- **Tried and not kept** (no number that held): building a row's name line only when it
  changed (16.4 % and 11.7 % after, 16.0 % and 14.9 % before); the fade at 30 pictures a
  second (10.4 % and 19.4 %).
- I told the hub session not to cap its messages for the overlay's sake: at most a few
  points, only with about twenty sessions and the details kept out.

## 4. Proposed

Not built. Ranked by what they would give. Looks went to design's inbox as well.

1. **The voice's bars at a calmer rate.** While a session speaks, the overlay redraws at
   the screen's rate: 10 to 19 % of a core tonight at 83 to 90 frames a second with the
   display asleep, more at 200. The loudness itself arrives 25 times a second. Who it helps:
   laptops on battery, and anyone whose fans come on; a few seconds each turn, so a small
   gain. Setting: **Voice Motion** in Overlay, "Screen's Rate" (default, today) or "Calm"
   (the 32-a-second timer the working arc already uses). Size: small, about ten lines in
   `Pace` and `Orb.Quick`, plus a look by the author with the display on, as the bars move
   further in a frame than the arc does.
2. **Selected Session: the bar at full size when the card is beside the row.** `Fit` makes
   the bar smaller to leave room past its end for the card and a request, though in this
   view they stand beside the row. Five sessions on a top bar that ends 8 px from the
   screen's end: lights at 70 %, at 59 % with a request, where 100 % fits
   (`probe1/p-focus-top-up.png`, `p-focus-top-up-request.png`). With twenty sessions the
   gain is small (61 to 65 % now, about 70 % at most in 620 px). Helps a bar that reaches
   the screen's end. No setting: a mend of the view. Size: small, in `Fit`; low value.
3. **A key without Ctrl or Alt drawn as a key in notices** (Found 10). The hub would send the
   key apart from the words. Helps the few who give Mute or Talk a single key such as F9.
   No setting. Size: small, in `hub/permissions.py`, `hub/talk.py` and `HintRuns`.

## 5. For the author to decide

1. **Small sections at the left when the details are wider than they are** (Found 9).
   Recommended: yes. One line (`Section()`); nothing changes at 100 %. Today:
   `probe2/p-many-bottom-right-focus-sidetone-request.png`; as it would be (a build that is
   not committed): `proposed/` with the same name. The card then starts under the row's
   name, in line with the request.
2. **Reduce Motion also holds the waiting clock, the waiting dot and the "working out what
   you said" dots** (Found 11). Recommended: yes, as part of Reduce Motion, no new setting:
   the setting says "the lights hold still". The clock's hand would stand at twelve, the dot
   keep one size. Only seen with `waiting_mark` set to clock or dot in `config.json`.
3. **The refused-key sentence** stays under the setting until the next change or for a
   minute. I chose that so it cannot be missed and does not stay for ever; say if it should
   stay until the window closes.
4. **The bar's and the island's focus keys may have the same combination** (only one pair
   is in use at a time). I allowed it; today's defaults are different anyway.
5. **From scout, in my file, not built:** in `hub/settings.py` `_clone_job`, the window is
   drawn again after the worker thread is started; if the worker ever finished first, Keep
   would leave the window on Clone a Voice, not Your Voices. Nobody has seen it happen
   outside a test with an instant engine, and the test that could prove it is voice's.
   Recommended: move the `_show(hub)` line above the `.start()` line when the branches are
   merged, together with voice's mend of its test.

## 6. Proposed text for TODO.md / features.md

**TODO.md, step 2**, in place of the two open mends:

- [x] A hotkey another Sidetone key already has is refused in the settings window, which
  says which setting has it ("Ctrl+Alt+M is already the key for Mute. Change that one first,
  or choose another."). The bar's and the island's focus keys may share. Built 2026-12-13,
  **not tried by the author**.
- [x] The bar is placed again when the screen's usable area or the display changes (a
  taskbar moved, hidden or shown; another resolution; a monitor gone). Built 2026-12-13,
  checked with a stand-in for Windows' news, **not tried by the author with a real taskbar**.

**TODO.md, under "Built 2026-12-10, not seen by the author"**, add: Selected Session's row
was off its light at sizes other than 100 % and the card had uneven room at a bottom bar;
both mended 2026-12-13.

**TODO.md, step 2, to decide**: the five points of "For the author to decide" above.

**TODO.md, step 2, built and not tried**: Seen Done (Overlay, Marks): Thin Green as today,
or Firmer, a white check on a stronger ring for light windows behind the glass. Built
2026-12-13, **not tried by the author**, not yet pictured on the real glass (the display
was asleep). Design recommends Firmer as the default once seen.

**features.md**, at Settle Done Once Seen (`overlay.settle_seen`):

- Seen Done (2026-12-13, `overlay.seen_done`: thin | firmer, `Ui.SeenFirm`): thin is the
  outline as built (ring at 50 % and 1.2 px, check in Done's color at 75 % and 1.5 px);
  firmer the ring at 80 % and 1.5 px and the check in white at 80 % and 1.7 px, for a light
  window behind the glass, where design measured the thin check at 1.57 to 1 and the firmer
  at 3.38. Faint in the window while Settle Done Once Seen is off.
- `tests/overlay_check.py --glass` drops a picture that does not hold the test card's own
  color: with the display asleep the card never reaches the screen and the copy held the
  windows really behind the overlay.

**features.md**, at the settings window's Keys:

- A key another has (2026-12-13, `settings._taken_by`): `apply` refuses a combination that
  another of `overlay.hotkeys` already has, comparing the parts whatever their order
  ("Alt+Ctrl+M" is "Ctrl+Alt+M"), and returns the sentence; `describe` gives it as that
  row's `help` with `warn` for `REFUSED_SHOWN` (60 s) or until the next change. Only the
  pair in use of `focus_prev`/`focus_next` and `focus_left`/`focus_right` is claimed, so
  the two pairs may be the same. `reset` of Keys checks every key first with the ones being
  reset left out, so swapped keys go back, and refuses whole when a key outside the section
  has a default's combination (only `jump`, named "Go to the Terminal (jump in
  config.json)"), with the same note under the key that could not go back, begun "Not
  reset:". Before, Windows gave the second key to nobody and the window
  showed both as set.

**features.md**, at the bar's placing:

- Placed again on Windows' news (2026-12-13): `SystemEvents.UserPreferenceChanged` with the
  category Desktop (what `SPI_SETWORKAREA` raises) and `DisplaySettingsChanged` call
  `Render` and `Place` from the dispatcher at background priority, after Windows Forms' own
  listener has dropped the `Screen` it keeps, which `WorkArea` reads. A changing wallpaper
  raises the same category; the bar is then placed where it already is. The check
  (`overlay_check.py --only=placed-again`) moves the bar with `SetWindowPos` and sends
  `WM_SETTINGCHANGE` and `WM_DISPLAYCHANGE` to the overlay's own `.NET-BroadcastEventWindow`
  only (`SendMessageTimeout`; `PostMessage` refuses `WM_SETTINGCHANGE`).

**features.md**, at Selected Session (`overlay.focus_row`):

- 2026-12-13: the row's place inside the details is multiplied by `zoom` in `PlaceSides`
  (it was 27 px off at 75 %, 36 px at 150 %, 108 px with a request at 59 %). The hairlines
  and the card's margins are in `Edges()` and go by `stacked`, the order in use, not by the
  bar's end of the screen: 10 px above the card and 9 below in both orders (6 and 13
  before at a bottom bar). The card changes sides only when the other side fits with 12 px
  to spare, as the two orders differ in height by a few pixels. At 150 % the details end
  3 px from the bar's end: the bar's own edge is drawn bigger, the details' is not.
- 2026-12-13: with a character inside the row, `Render` measures the details again after
  `UpdateSprite` (the figure makes the row 8 px taller).

**features.md**, at the overlay's start (`hub/overlay.py` `command`):

- 2026-12-13: `overlay.ps1` passes `-IgnoreWarnings` to `Add-Type`. Windows PowerShell's
  `Add-Type` fails on a compiler warning; `csc.exe` as `build` calls it does not, so a
  warning in `Overlay.cs` (an obsolete `FormattedText` constructor) stopped only the
  fallback. A test now starts the script with no input and reads "ready".

**features.md**, at "The steady motion at 32 a second":

- 2026-12-13: Reduce Motion with `working_motion: lively` asked for every frame though the
  circle is still (59 frames a second, 5 to 7 % of a core with the display asleep); `Orb.Quick`
  now leaves it out: 0 frames. Measured that night with the display asleep: nothing moves
  0.5 to 1.1 % of a core, one working and one needing you 31.5 frames and 1.4 to 4.9 %,
  twenty sessions 3 to 7 %, one speaking 83 to 90 frames and 10 to 19 %; ready 0.29 s after
  the start; a `state` line costs 0.5 ms with the bar alone and 3.4 ms with twenty rows out.

## 7. Not checked

- **A real taskbar moved or hidden, a resolution changed, a monitor unplugged.** Changing
  them would have changed the author's desktop while they sleep. The check tells the test
  overlay what Windows would tell it; that Windows does say so when a taskbar moves is from
  its documentation, not seen. To try by hand: set the taskbar to hide itself, or move the
  bar to the second monitor and change its resolution; the bar should jump to its place.
- **Processor share with the display on** (see Measured), and with it the check the night
  of December 7 left open: the 3 ms floor between frames at 200 Hz.
- **The fade-in of a row's new words as a cost.** It looked like half of the rise with
  twenty sessions and the details out, but two runs each way are not enough against a
  spread of 5 points. To settle it: `swarm-notes/probe.py OUT lines` with the display on and
  nothing else running, ten runs each.
- **The island layout** for tonight's Selected Session fixes: the level row is a bar-only
  view; the island's pictures in design's full run of my branch show no change.
- **The fallback `overlay.ps1` beyond its start**: it compiles and says "ready" again; no
  pictures were taken through it (it is the same source).
- **Twenty sessions with a character in every row** (All Sessions, Character in the
  Details): pictured for five sessions only.
- **`tests/keys_check.py`** was not run, so as not to press keys on the machine while the
  author's overlay is live. The hotkey mend is in the hub's settings, which the tests cover.

- **Seen Done = Firmer on the real glass, over a white and over a dark window.** The
  display was asleep (Found 12). To see it: Settings, Overlay, Marks, Seen Done = Firmer,
  with a browser behind the bar; or, with the screen awake, `tests/overlay_check.py OUT
  --glass --behind=white --only=glass-blur-done-seen` and the same with `dark`.

## 8. Cross-review of the voice session's commits (asked by the orchestrator, 02:25)

Read only, with runs in a scratch copy of `swarm/voice` (fb1170c), since deleted. The full
note is in `inbox/voice.md`. In short: nothing blocks a merge.

- **521bea6, the first pass on silence while the key is held: sound.** Its test fails
  without the change. A key let go before the pass ends waits for it and then takes a quick
  pass, never worse than the slow first pass it replaces; a second recording and the unload
  timer queue behind it, no two passes at once, nothing hangs (timed with a stand-in model,
  `swarm-notes/voice-review/order.py`).
- **1e5410f, memory given back after Whisper is let go: sound**, no test (a memory change
  with its numbers). At most 0.07 s in which another thread may wait, once per unload, not
  heard.
- **49408c1 and 8cb8289, the voice warmed up at a prompt: it cannot be heard and cannot lose
  or reorder a line**; a line arriving while it runs waits for one short sentence at most.
  All four tests fail without the changes. Two small things for the voice session: a line in
  a copied, Piper or Chinese voice, or a recording played in the settings window, also
  counts as "a sentence made" and holds the warm-up off for five minutes though Kokoro was
  not used; and two prompts at the same moment warm twice (harmless).
- **76b500a, the test_clone mend: right.** The scout's repro fails before it and passes
  three times of three after.
- **Met on the way, older than tonight** (`hub/stt.py`, the voice session's file): a
  recording with nothing in it forgets the last language spoken, so the next short, unsure
  recording is not leaned to it. Shown with the real model
  (`swarm-notes/voice-review/empty.py`): last language Italian, two seconds of silence, then
  none. One condition mends it; sent to the voice session.

## 9. The voice session's review of this branch (02:27, in `inbox/overlay.md`)

No bug found; it ran the hotkey tests and the placed-again check against the code before
each fix (they fail there) and read the rest. Two limits it named, both left as they are:

- **A key spelled two ways.** The refusal compares spellings; Windows knows "Back" and
  "Backspace", "Esc" and "Escape", "Return" and "Enter" as one key each. The settings
  window writes one spelling only, so this needs a `config.json` edited by hand.
- **Three monitors** (older than tonight, in `WorkArea()`): unplugging the first of two
  second monitors while the bar is on it puts the bar on the other second monitor, not the
  main one. Before tonight that showed at the next session; now at once. Not tried by
  either of us (one and two monitors here).

Design's second look at the branch (02:45, `pictures/design/check2/`): the character fix, the
placed-again fix and the key's name are right in its pictures; it found the silent Reset
above, since mended.


## 10. The morning's hunt where Seen Done and the Keys page meet other things

Pictures: `pictures/overlay/seen/probe/` (`swarm-notes/probe.py OUT seen`; `sheet-a.png`
and `sheet-twenty.png` put thin and firmer side by side). Nothing wrong found.

- **Firmer with Reduce Motion, the island, Selected Session, Size 75 and 150, twenty
  sessions**: the ring and check are drawn the same in each; a new done stays the brightest
  light; at twenty sessions (lights at about 60 %) the firmer check still reads, the thin
  one is close to gone.
- **Firmer with the number of waiting words and a muted session's mark** on a seen light:
  both sit at their corners as with thin. **With the context arc**: the arc is 3.5 px
  outside the ring, as before.
- **Firmer with Done colors of one's own**: a pale one (`#F2F2F2`) and a dark one
  (`#1B5E20`) both read; the check is white in either.
- **Changing the setting** redraws the lights at once, with no new word from the hub
  (`done-seen-firmer.png` is taken that way).
- **The Keys page with a key left empty**, read in the code and covered by last night's
  tests: an empty key is never "already the key for" another, two empty keys do not clash
  (so the hub's Roll Call key, empty at first, is safe), Reset of Keys puts an emptied key
  back unless another key now has its combination (then the refusal of last night), the
  window shows "No key", and "the mute key" in a description gets no brackets.
