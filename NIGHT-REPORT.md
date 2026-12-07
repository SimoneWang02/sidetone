# Night report: overlay (branch night/overlay), 2026-12-07

Owner of `overlay/`, `hub/overlay.py`, `hub/settings.py`, `hub/characters.py`, `hub/sketch.py`,
`hub/terminal.py`, `vscode/`.

The point first. The overlay held up against odd messages, and sessions coming and going
leak nothing. Three real faults, fixed: with the display asleep, one working session made the
overlay use a whole CPU core (it was doing it tonight); the settings window never let go of
its lists, 200 KB a refresh; and the VS Code extension could leave a new terminal unknown to
the hub for half a minute. Late in the night, also fixed: the extension took a run folder
that is a link, or another user's, for the hub's (a Mac risk, not reachable here), and the
Reset and Remove second click. One cost is for you to decide: with the display on, a working
session costs 14.5% of a core, because the light is redrawn 200 times a second.

The overlay fixes need `sidetone overlay restart`; the extension fix needs
`sidetone vscode install` and a reload of the window.

## 1. Found

(ranked by how much it would hurt a user)

1. **With the display asleep, a working session made the overlay use a whole CPU core.**
   Fixed (section 2). `overlay/Overlay.cs:4521` (`Frame`): the motion is stepped on
   `CompositionTarget.Rendering`, which only the screen's refresh paces. With the display
   off (here after 10 minutes without input), WPF called it 2,000-2,300 times a second, and
   the overlay used 100% of a core for as long as any session was working, all night if
   sessions work overnight. Seen on the live overlay tonight at 01:25 (read only, its own
   processor time over 5 s): 99.4% of a core. Reproduce: a private overlay, one session
   "working", the display off: 101.5% of a core, 2,324 steps a second.
2. **The settings window kept every drop-down list it ever drew, about 200 KB at each
   refresh, for the overlay's whole life.** Fixed (section 2). `overlay/Overlay.cs` `Pick`
   and the color picker used `DependencyPropertyDescriptor.AddValueChanged`, which WPF keeps
   in a static table. The window is refreshed on every setting changed, every voice preview,
   the mute key while it is open, and three times a second during a language download
   (`hub/settings.py:709`): a 3-minute download is about 540 refreshes, 100 MB. Measured:
   125 MB to 421 MB over 1,500 refreshes, never given back.
3. **With the display on, a working session costs 14.5% of a CPU core, for as long as it
   works.** Not fixed: lowering it changes how smooth the motion looks, so it is the author's
   call (section 4).
   `overlay/Overlay.cs:4511` (`Run`) subscribes to `CompositionTarget.Rendering`, which fires
   once per screen refresh, 200 times a second here, and `Step` (`:4581`) redraws every light
   whose `Orb.Moving` is true (`:409`): any session "working" or "needs you". The calm arc
   turns once in five seconds, so most of those frames move it by a quarter of a pixel.
   Reduce Motion (`overlay.still`) does not stop it: 13.6% with it on. Numbers in section 3.
4. **The bar does not move when the screen's usable area changes**: the taskbar moved to a
   side or set to hide, the resolution changed, the monitor it is on unplugged. Not fixed:
   can't be proved tonight without changing the author's display settings.
   `overlay/Overlay.cs:5959` (`Place`) is called on a config message, at the end of a drag and
   when the bar's own size changes (`:3743`), never on `WM_DISPLAYCHANGE` or on
   `WM_SETTINGCHANGE` with `SPI_SETWORKAREA` (the hook at `:6105` only handles hotkeys). So
   the bar stays where it was (under a taskbar now on that side, or wherever Windows put it
   when its monitor went) until a session comes or goes. Fix to propose: in `WndProc`, on
   those two messages, `Render(); Place();`.
5. **One of Sidetone's own hotkeys set to the combination of another fires both, and the log
   blames "another program".** Not fixed (a new refusal in the settings window is a
   behaviour the author sees). The settings window takes any combination
   (`overlay/Overlay.cs:3023`, `OnKey`) and the hub accepts it (`hub/settings.py:1316`,
   `_fit`, checks only its form). In `RegisterHotkeys` (`overlay/Overlay.cs:6089`) the second
   `RegisterHotKey` for the same combination fails, `share_taken_keys` (on by default) then
   listens for it through the keyboard hook, and one press acts twice: Toggle Details and
   Repeat, say. Seen on a private overlay given `toggle` and `repeat` both on Ctrl+Alt+F9: it
   reports "hotkey Ctrl+Alt+F9 is already taken by another program; listening for it as
   well, so both act on it". Fix to propose: `apply` in `hub/settings.py` refuses a
   combination another `overlay.hotkeys.*` already has, naming that key ("Ctrl+Alt+L is
   already Toggle Details"), and the overlay could skip its own keys when it decides a key
   is "taken by another program".
6. **VS Code: two terminals opening close together could leave the hub without the newer
   one for up to half a minute.** Fixed (section 2). `vscode/extension.js:161` (`listen`):
   each opened terminal starts a new request, each waits for every shell to start, and the
   one that waited on fewer terminals was sent and kept by the hub; the later one saw it and
   gave up. Meanwhile the cancel key could not type Escape there, nor /clear, nor bring
   that terminal up. Happens when a window is reloaded with several terminals.
7. **Two sessions with the same name, or an empty name, make every redraw fail.** Latent
   only: the hub never sends that (`hub/state.py:408` `_unique_name`, and the /clear heir and
   stand-in paths keep names unique). Seen with the fuzz driver: "Specified Visual is already
   a child of another Visual" on each redraw while two rows share a name; the overlay keeps
   running and recovers as soon as names differ. Rows are kept by name
   (`overlay/Overlay.cs:4257`). Not fixed: nothing reaches it.

8. **`sidetone settings speed inf` (or `1e999`, `nan`) got no answer.** Fixed (section 2).
   `hub/settings.py` `_fit`: `float()` takes them, then `round()` raised an `OverflowError`
   nothing caught, and the request was dropped instead of saying "speed is a number from 0.5
   to 2". The window's sliders cannot send such a value; only the command line can.

9. **Reset (and Remove) could stop asking too soon, after a second ask.** Fixed (section 2).
   Found by the voice session's cross-review. `overlay/Overlay.cs` `Confirm`: each first click
   started its own 4-second wait and none stopped the one before, so an earlier ask's wait
   ended a later ask of the same thing early, and the "second" click asked a third time.
   Reached by: Reset in Speech, Reset in Talking, back to Speech and Reset there, then a
   second click within 4 s. Fails safe (one click more), and rare.

10. **VS Code extension: a run folder that is a link, or another user's, was taken for the
    hub's.** Fixed (section 2). Found by the voice session's read of the hooks. On a Mac
    (no `XDG_RUNTIME_DIR`, and macOS follows a link in /tmp) another user can put a link at
    `/tmp/sidetone-UID` pointing at a folder of yours that they may write in, such as
    ~/Public/Drop Box. A program of theirs answering there was taken for the hub, and could
    have the extension type Escape, /clear, /exit, Shift+Tab or Enter into your terminals;
    an Enter answers a permission prompt. Not reachable on this Linux, which does not follow
    another user's link in /tmp. `vscode/extension.js:43` (`socket()`) took the folder unchecked;
    the hooks refuse one since `f104e27` on `night/hooks`.

Checked and found sound (no change needed):

- The settings window's values (brief item 5): numbers are sliders clamped to their range
  and step, choices must be one of the options, colors `#RRGGBB`, hotkeys one key with the
  keys held; a wrong one is refused with a sentence and changes nothing. Only the infinite
  number above got through.
- The VS Code extension's error paths (brief item 6): no hub, an old hub (not 200), a hub that
  hangs (60 s timeout) all retry after 5 s; a terminal closed in the middle of a key sequence
  takes the rest without error; a folder that is gone opens the new terminal in the editor's
  own. One untidy corner, not worth code: a response cut off by a terminal opening in the
  same instant has no `error` listener, so VS Code would log an "aborted" error; it retries
  anyway.

- Odd messages from the hub. 45 kinds sent to a private overlay: odd characters in names
  (emoji, half a surrogate pair, right-to-left, newlines), 20,000-character names and lines,
  missing fields, nulls, wrong types, huge and negative numbers, 60 sessions, 60 subagents,
  a wave step of 0, unknown message types, text that is not JSON. The overlay never exited;
  wrong types are caught by `DispatcherUnhandledException` (`overlay/Overlay.cs:3782`) and
  reported to the hub as errors. Every error seen needs a value of the wrong type, which
  the hub never sends.
- `hub/terminal.py`: tints, pulses and titles; the writes never block and a pulse that is
  overtaken stops cleanly. Nothing found.
- `hub/characters.py` `Sheets`: one drawing thread, files written whole then renamed. On the
  author's machine 147 sheets, 7 MB, after weeks of versions: not worth cleaning up. (A sheet
  that fails to draw is drawn again at the next change of state; only matters on a full or
  read-only disk.)
- An overlay that restarts gets the open request and the live keys again
  (`hub/permissions.py:357`, `on_overlay` on "ready").

## 2. Fixed

- `407d49c` The display-asleep spin: a step now waits at least 3 ms after the last, which skips
  no frame of a screen up to 240 Hz (a 200 Hz frame is 5 ms). Proof, a measurement (it is a
  speed fault; no unit test can see WPF's frame pacing): private overlay, one session
  working, display off, own processor time over 10 s: before 101.5% of a core at 2,324 steps
  a second (and 102.5% with the build from before tonight's other fixes), after 0.3% at 64.
  Not yet measured with the display on: the display stayed off all night and waking it
  would have changed the author's machine. Expected unchanged there (200 steps a second,
  14.5%); worth one run of the fps script in the morning (section 6).
- `ceb9937` Settings window leak: the lists are a `Popup` of their own (`Drop`) that says when
  it opens or shuts from `OnPropertyChanged`, with nothing registered in WPF's tables. Proof:
  a private overlay refreshed 1,500 times went from 125 MB to 421 MB before, stayed at
  130-134 MB after (section 3). Test: `tests/test_overlay_start.py`
  `test_the_settings_lists_are_not_kept_after_the_window_is_drawn_again` (fails on the old
  source). Pictures: `tests/overlay_check.py --only=settings` before and after are the same
  pixel for pixel in the settings window, the open list and the picker included (the only
  differences are the bar's turning light); "answers to clicks: yes". Needs
  `sidetone overlay restart`.
- `030b792` A test that compiles `Overlay.cs` with Windows' own `csc.exe`
  (`tests/test_overlay_start.py`, `CompilingTheWindow`; 0.24 s, skipped off Windows).
  Suggested by the research session: before it, a C# slip passed every test and showed only
  as no overlay at the next restart. Shown to fail on a source with a missing `;`.
  `build()` takes a folder for it, so the test never touches the program in use.
- `9fbaadf` VS Code extension: only the latest `listen()` sends its request, so the hub holds
  every terminal. Test: `tests/test_vscode_extension.py` (new file; node runs the real
  extension with a stand-in editor whose shells take 200 and 500 ms to start; the hub held
  `[101]` before the fix, `[101, 102]` after). Reaches the editor with
  `sidetone vscode install` and a window reload.
- `3bcc6fc` An infinite number from the command line is refused with the usual sentence. Test:
  `tests/test_settings.py` `test_what_cannot_be_is_refused_and_changes_nothing` (now also
  "inf", "-1e999", "nan"; failed with the `OverflowError` before).
- `ca0c9d9` Reset and Remove keep one 4-second wait; a new ask stops the one before. Remove
  repeated `Confirm` word for word and now calls it. Proof, on a private overlay
  (`night-notes/overlay-measure/reset_twice.py`, Reset clicked at 0, 1, 2 and 4.6 s): the old
  source asked again at 4.6 s, the new one resets. `tests/overlay_check.py --only=settings`
  now does the same clicks with its other click checks ("Reset clicked at 0, 1, 2 and 4.6 s:
  two resets"; "answers to clicks: yes"). No unit test can drive WPF's timers. Needs
  `sidetone overlay restart`.
- `b4a47e1` `tests/test_settings.py`: two tests failed when run with `SIDETONE_TERMINAL=off`,
  which tonight's rules and CLAUDE.md's private-hub recipe set (reported by the research
  session). They now clear it while they load a config file. Test code only.
- `ff858f0` `tests/overlay_check.py` (test tool only, reported by the design session): the
  click that brings the settings window back from maximized was at x 1366, right only for
  another screen; on 2560x1440 the window stayed maximized and the click checks after it
  failed ("answers to clicks: NO"). It now uses the maximized width less 58, as the earlier
  restore click does. The click on "Keys" hit "Terminal" (a section added since); it is now
  counted from the list of sections. Run with `--only=settings`: "answers to clicks: yes",
  and `settings-clicked-keys.png` shows Keys.
- `37d2ba2` VS Code extension: `socket()` uses the run folder only if it is a real folder
  that you own (`lstat`, as `hooks/lib.sh` does), else no hub, which is retried every 5 s as
  before. Test: `tests/test_vscode_extension.py`
  `test_a_run_folder_that_is_a_link_is_not_the_hubs` (without the fix the stand-in hub
  behind the link gets the terminal list: `[[101]] != []`); the ten hub tests that drive the
  extension pass, and the live run folder (a folder, owned by you) passes the check. The
  folder's owner half cannot be tested without a second user. At the merge with
  `mac-overlay`: its `runDir()` needs the same check.
  Reaches the installed extension only after `sidetone vscode install`; its version is still
  0.9.0, as after `9fbaadf`.

## 3. Measured

All on a private overlay built from this branch into a folder of its own, never the live one,
with three sessions, glass on, at 2560x1440, 200 Hz, 100% scale. CPU is the overlay process's
own processor time over 30 s (20 s for frame rates), as a share of one core; GPU is the
`\GPU Engine(pid_*engtype_3D)\Utilization Percentage` counter.

| Setup | CPU | GPU 3D | Frames/s |
|---|---|---|---|
| Nothing working, motion on | 0.55% | 0.00% | 0 |
| One working (calm), glass, motion | 14.10% | 1.48% | 199.7 |
| One working (lively) | 14.36% | 1.51% | |
| One needs you | 14.46% | 1.57% | |
| One working (calm), Reduce Motion on | 13.56% | 1.59% | |
| One working (calm), no glass | 13.92% | 1.56% | |
| Nothing working, Reduce Motion on | 0.40% | 0.00% | 0 |

With the display asleep (after 01:00; no input for 52 minutes, display off after 10), one
session working, 10 s each:

| Build | CPU | Steps/s |
|---|---|---|
| Before tonight's fixes | 102.5% | 2,227 |
| This branch before the 3 ms floor | 101.5% | 2,324 |
| Steps skipped to about 60/s (scratch) | 1.37% | 60 |
| A `DispatcherTimer` at "60/s" (scratch) | 0.30% | 32 |
| This branch with the 3 ms floor (`407d49c`) | 0.30% | 64 |
| The live overlay, read only, 01:25 | 99.4% | |

With the display on, what a cap on the frame rate would save (one working, calm; scratch
builds, not committed):

| Variant | CPU | Frames/s |
|---|---|---|
| As it is (`CompositionTarget.Rendering`) | 14.55% | 199.7 |
| Same event, frames skipped to about 60/s | 9.00% | 46.9 |
| Same event, frames skipped to about 30/s | 6.37% | 23.8 |
| A `DispatcherTimer` asking for 60/s (Windows' timer gives 32) | 5.76% | 32.0 |
| A `DispatcherTimer` asking for 30/s | 4.23% | 21.3 |

Staying subscribed to the per-frame event costs about 4% by itself, even when the frame is
skipped: WPF keeps its render loop at 200 Hz while anyone listens.

Settings window, refreshed 1,500 times (a refresh every 50 ms, closed every third), private
memory in MB at 0 / 300 / 600 / 900 / 1,200 / 1,500, then 8 s later:

| | 0 | 300 | 600 | 900 | 1,200 | 1,500 | after |
|---|---|---|---|---|---|---|---|
| Before | 124.9 | 188.7 | 246.7 | 302.7 | 364.3 | 420.8 | 420.8 |
| After the fix | 125.8 | 133.8 | 131.8 | 132.6 | 130.4 | 130.5 | 130.5 |

Handles, GDI and USER objects were flat in both.

Leaks: 1,200 sessions each came, flashed, spoke a wave, sometimes asked a request, talked,
opened the details and the banner, and went, in 4 minutes. Private memory 125 MB at the start,
188-190 MB throughout (no growth from round 200 to 1,200), 112 MB ten seconds after;
handles 535-547, GDI objects 42, USER objects 26-27: flat.

## 4. For the author to decide

1. **The frame rate of slow motion.** Recommendation: when the only thing moving is the
   steady motion of a light (the working arc, the needs-you pulse, the waiting clock), draw it
   from a timer at about 30 frames a second instead of every screen refresh; keep openings,
   slides, drags and the voice bars at the full rate. Saves about 9 of the 14.5 points of a
   core on this machine, and a quarter of that on a 60 Hz laptop. The calm arc moves 21 px a
   second at 100% scale: 0.7 px a frame at 30/s, 0.1 px at 200/s. Lively moves 76 px a
   second, 2.5 px a frame at 30/s, where it may look less smooth; it could keep 60. Worth
   looking at side by side before choosing.
2. **Reduce Motion and the working arc.** With Reduce Motion on, the arc still turns and the
   needs-you light still pulses. Someone who turned it on because motion bothers them still
   has a spinning light. Recommendation: with Reduce Motion, a still arc (a fixed segment) and
   a steady needs-you light; it would also bring the cost to 0.4%.

## 5. Proposed text for TODO.md / features.md

For `docs/dev/features.md`, under the overlay's motion:

> The motion is stepped on `CompositionTarget.Rendering`, once per refresh of the screen
> (200 a second on the author's 200 Hz screen). With the display asleep nothing paces it:
> WPF called it over 2,000 times a second and a working session cost a whole core (found the
> night of 2026-12-07, live overlay at 99.4%). A step now waits at least 3 ms after the last
> (`Frame`): 0.3% with the display off, no frame skipped on a screen up to 240 Hz. With the
> display on, one working session costs 14.5% of a core and nothing working 0.5%; Reduce
> Motion does not change it (13.6%), as the arc still turns.

Under the settings window:

> The drop-down lists (`Pick`, the color picker) are a `Popup` of their own, `Drop`, which
> says when it opens or shuts from `OnPropertyChanged`. They used
> `DependencyPropertyDescriptor.AddValueChanged`, which WPF keeps in a static table: every
> refresh of the window (every setting, preview, and three a second during a download) kept
> about 200 KB for good, 125 MB to 421 MB over 1,500 refreshes (2026-12-07).

Under the VS Code extension:

> Only the latest call of `listen()` sends its request: two terminals opening close together
> each started one, and the one that waited on fewer shells was the one the hub kept, without
> the newer terminal, for up to half a minute (2026-12-07, `tests/test_vscode_extension.py`).

For `TODO.md`, in the step for deciding:

- Frame rate of the steady motion (working arc, needs-you pulse, waiting clock) when nothing
  else moves: about 30 a second from a timer would take a working session from 14.5% to
  about 5.8% of a core; look at it side by side first (night report, overlay, section 4).
- Reduce Motion: should it also stop the working arc and the needs-you pulse?
- Refuse a hotkey that another Sidetone key already has (now both act on it, and the log
  blames "another program").
- Place the bar again when the screen's usable area changes (taskbar moved, monitor
  unplugged): `WM_DISPLAYCHANGE` and `WM_SETTINGCHANGE`/`SPI_SETWORKAREA`. Not yet tried.

In the step for trying by hand:

- The 3 ms floor with the display on: `night-notes/overlay-measure/fps.py` should still show
  about 200 steps a second; and the motion should look the same.

## Cross-review of voice

Asked by the orchestrator at 05:25; read only, notes sent to `inbox/voice.md`.

- **The language guess (`ed52ad3`, `f0bf178`) still sends a short English line with a quoted
  Chinese word to Chinese**: "Renamed the label to 设置." and "The button now says 发送." are
  guessed `zh`. For someone who speaks only English the whole line becomes "Answered in
  Chinese, which is not installed". Better than before tonight (then any two characters did
  it), but the test's line passes only because it is long. A rule that also counts English
  small words ("the", "to", "now") parts them: tried on 17 lines and on the 10 lines of
  voice.log guessed as a script, none wrong. Sent as a suggestion.
- **Push-to-talk taking turns (`9fd0efa`)** holds by timing, not by the lock: the language
  heard is read after the lock is let go. In practice safe (the next pass writes only after
  its model has run). Nearby and older: the model's unload timer can take the model away in
  the middle of a pass; one line fixes it now that the lock exists.
- **Stereo uploads (`698f4aa`)**: right, but a long file is read whole; a one-hour stereo
  file would take about 2 GB in the hub (arithmetic).
- **`359ed30` (one stretch at a time) and `fb20734` (the negative wait)** hold: each test
  fails on the old code, order of waiting lines is kept.

## Cross-review of hub (the last fixes)

Asked by the orchestrator at 06:42; read only, on a `git archive` copy; notes sent to
`inbox/hub.md`. **No fix is wrong, and each test fails without its fix.**

- **A session id with a path in it (`f5bf0c3`, `bf5f4d3`)**: every file the hub names after a
  session (the stop file, the words to show, the words for the next step, display.sh's
  marker) now asks the one id check the hub already had. Each half alone makes the test fail.
  The hooks refuse such an id on `night/hooks` (`2e9f25a`), so the commit's claim holds once
  both branches merge. Only a program of the author's own could send such an id.
- **Esc while an agent works on, read from Claude Code's record (`cb91fdd`)**: checked against
  the 45 interrupts in this machine's own records. Nothing else is written after one until the
  next prompt or task notice, and an agent's records are separate files, so an agent's own Esc
  cannot end the session's turn. Without the fix the test shows "working" where it should be
  "interrupted".
- **The stop left for the agent (`9df8eb1`)**: right, with a trade-off for the author. After
  the cancel key with an agent running, words said to the session wait until the agent's next
  step. That is the 54-second wait `cb91fdd` removed for a plain Esc, and minutes for an agent
  in a long command. Settling the turn there would let those words start a turn that the stop
  file then ends, so it is a real choice; I left it to the hub session's report.
- **The flaky test (`1e1e7c1`)**: on one core with three busy loops, 24 of 200 failed before,
  0 of 200 after.

## Cross-review of my fixes, by voice

- **The 3 ms floor (`407d49c`)** can skip a frame that comes right after a late one (a frame
  more than 2 ms late on this 200 Hz screen makes the next, on-time one less than 3 ms after
  it): that frame is shown twice, 5 ms. Nothing is starved: every timed end is checked at the
  next step. Kept as it is; the morning fps check with the display on settles it. If it
  shows clearly under 200 steps a second, a 2 ms floor, or skipping only when WPF's own
  `RenderingTime` has not moved, would keep every frame.
- **The Reset and Remove second click**: a real old bug, fixed (finding 9).
- Everything else held: the extension's test fails without its fix, the settings lists fix
  keeps WPF's order of events, the compile test really compiles.

## 6. Not checked

- **The 3 ms floor with the display on.** The display was asleep from about 00:40 on; I did
  not wake it. The script that measures it: `night-notes/overlay-measure/fps.py` (README
  there); the numbers for "display on, before" are in section 3.
- **Screen arithmetic on a second monitor, another scale, a monitor unplugged, a taskbar at
  the side.** One monitor here, and changing the display or the taskbar would have changed
  the author's machine. Read only: the overlay is system-DPI aware (WPF's default), so a
  second monitor at another scale is stretched by Windows rather than drawn sharp;
  `WorkArea` falls back to the primary monitor when the chosen one is gone. Finding 4 is from
  reading the code.
- **GPU with the display off**, and the cost of the lock screen with the display on (the
  3 ms floor should cover any case the refresh does not pace).
- **The keyboard hook under load** (`tests/keys_check.py` not run): it presses keys, and the
  author's sessions were running.
- **`hub/sketch.py` and the drawing in `hub/characters.py`** beyond the sheet cache: they
  make pictures, nothing that runs for long or takes input.
- **The PowerShell fallback** (`overlay/overlay.ps1`): only used where `csc.exe` is missing.

How the test overlays were run: a private build of the branch's `Overlay.cs` in a folder of its
own (`%LOCALAPPDATA%\sidetone-night-overlay`, so `build()` deleted nothing of anyone's), fed
by scripts over stdin and stdout, each run under the shared pictures lock; the live overlay
was only read (its processor time), never touched. `tests/overlay_check.py` (my runs at 01:00
and 05:39, and the design session's) builds into the live folder `%LOCALAPPDATA%\sidetone`,
and `build()` deletes the other overlay programs there; the live one, running, cannot be and
was not (checked at 05:40: it still runs from its own program, since 00:27). I removed the
test program my run left there. Harmless, but `overlay_check.py` could pass `build()` a
folder of its own, as the compile test does.

## Where I stopped

At 07:20, at the orchestrator's end of the night, with nothing in hand. Every job in my inbox
is done: my brief's list, the cross-reviews of voice and of the hub's last fixes, the design
session's picture-tool clicks, research's two settings tests, voice's notes on my fixes, and
the extension's run folder. All committed and pushed on `night/overlay`.

What is left, for the morning:

- With the display on, measure the steps a second after `407d49c` (`night-notes/overlay-measure/fps.py`):
  if clearly under 200, a 2 ms floor (see "Cross-review of my fixes, by voice").
- Decide the two items in section 4 (the frame rate of slow motion; Reduce Motion and the
  working arc).
- After the merge: `sidetone overlay restart`, then `sidetone vscode install` and a reload of
  the VS Code window. At the merge with `mac-overlay`, give its `runDir()` the same run folder check.
- Not built, only proposed: finding 5 (a hotkey set to another of Sidetone's own),
  finding 4 (the bar and a moved taskbar), and `overlay_check.py` building into a folder of
  its own.
