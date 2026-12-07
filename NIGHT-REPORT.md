# Night report: overlay (branch night/overlay), 2026-12-07

Owner of `overlay/`, `hub/overlay.py`, `hub/settings.py`, `hub/characters.py`, `hub/sketch.py`,
`hub/terminal.py`, `vscode/`. Work in progress; updated as it goes.

The point first: the overlay held up. It survived every odd message thrown at it and did not
leak over 1,200 sessions coming and going. The one big cost: while any session is working, it
redraws 200 times a second on this 200 Hz screen and uses 14.5% of a CPU core, all day.

## 1. Found

(ranked by how much it would hurt a user)

1. **A working session costs 14.5% of a CPU core, for as long as it works.** Not fixed: it
   changes how smooth the motion looks, so it is the author's call (section 4).
   `overlay/Overlay.cs:4511` (`Run`) subscribes to `CompositionTarget.Rendering`, which fires
   once per screen refresh, 200 times a second here, and `Step` (`:4581`) redraws every light
   whose `Orb.Moving` is true (`:409`): any session "working" or "needs you". The calm arc
   turns once in five seconds, so most of those frames move it by a quarter of a pixel.
   Reduce Motion (`overlay.still`) does not stop it: 13.6% with it on. Numbers in section 3.
2. **The bar does not move when the screen's usable area changes**: the taskbar moved to a
   side or set to hide, the resolution changed, the monitor it is on unplugged. Not fixed:
   can't be proved tonight without changing the author's display settings.
   `overlay/Overlay.cs:5959` (`Place`) is called on a config message, at the end of a drag and
   when the bar's own size changes (`:3743`), never on `WM_DISPLAYCHANGE` or on
   `WM_SETTINGCHANGE` with `SPI_SETWORKAREA` (the hook at `:6105` only handles hotkeys). So
   the bar stays where it was (under a taskbar now on that side, or wherever Windows put it
   when its monitor went) until a session comes or goes. Fix to propose: in `WndProc`, on
   those two messages, `Render(); Place();`.
3. **One of Sidetone's own hotkeys set to the combination of another fires both, and the log
   blames "another program".** Not fixed (a new refusal in the settings window is a
   behaviour the author sees). The settings window takes any combination
   (`overlay/Overlay.cs:3023`, `OnKey`) and the hub accepts it (`hub/settings.py:1316`,
   `_fit`, checks only its form). In `RegisterHotkeys` (`overlay/Overlay.cs:6089`) the second
   `RegisterHotKey` for the same combination fails, `share_taken_keys` (on by default) then
   listens for it through the keyboard hook, and one press acts twice: Toggle Details and
   Repeat, say. The log says "already taken by another program". Fix to propose: `_fit` (or
   `apply`) refuses a combination another `overlay.hotkeys.*` already has, naming it.
4. **VS Code: two terminals opening close together could leave the hub without the newer
   one for up to half a minute.** Fixed (section 2). `vscode/extension.js:161` (`listen`):
   each opened terminal starts a new request, each waits for every shell to start, and the
   one that waited on fewer terminals was sent and kept by the hub; the later one saw it and
   gave up. Meanwhile the cancel key could not type Escape there, nor /clear, nor bring
   that terminal up. Happens when a window is reloaded with several terminals.
5. **Two sessions with the same name, or an empty name, make every redraw fail.** Latent
   only: the hub never sends that (`hub/state.py:408` `_unique_name`, and the /clear heir and
   stand-in paths keep names unique). Seen with the fuzz driver: "Specified Visual is already
   a child of another Visual" on each redraw while two rows share a name; the overlay keeps
   running and recovers as soon as names differ. Rows are kept by name
   (`overlay/Overlay.cs:4257`). Not fixed: nothing reaches it.

Checked and found sound (no change needed):

- Odd messages from the hub. 45 kinds sent to a private overlay: odd characters in names
  (emoji, half a surrogate pair, right-to-left, newlines), 20,000-character names and lines,
  missing fields, nulls, wrong types, huge and negative numbers, 60 sessions, 60 subagents,
  a wave step of 0, unknown message types, text that is not JSON. The overlay never exited;
  wrong types are caught by `DispatcherUnhandledException` (`overlay/Overlay.cs:3782`) and
  reported to the hub as errors. Every error seen needs a value of the wrong type, which
  the hub never sends.
- An overlay that restarts gets the open request and the live keys again
  (`hub/permissions.py:357`, `on_overlay` on "ready").

## 2. Fixed

- `9fbaadf` VS Code extension: only the latest `listen()` sends its request, so the hub holds
  every terminal. Test: `tests/test_vscode_extension.py` (new file; node runs the real
  extension with a stand-in editor whose shells take 200 and 500 ms to start; the hub held
  `[101]` before the fix, `[101, 102]` after). Reaches the editor with
  `sidetone vscode install` and a window reload.
- `ff858f0` `tests/overlay_check.py` (test tool only, reported by the design session): the
  click that brings the settings window back from maximized was at x 1366, right only for
  another screen; on 2560x1440 the window stayed maximized and the click checks after it
  failed ("answers to clicks: NO"). It now uses the maximized width less 58, as the earlier
  restore click does. The click on "Keys" hit "Terminal" (a section added since); it is now
  counted from the list of sections. Run with `--only=settings`: "answers to clicks: yes",
  and `settings-clicked-keys.png` shows Keys.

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

What a cap on the frame rate would save (one working, calm; scratch builds, not committed):

| Variant | CPU | Frames/s |
|---|---|---|
| As it is (`CompositionTarget.Rendering`) | 14.55% | 199.7 |
| Same event, frames skipped to about 60/s | 9.00% | 46.9 |
| Same event, frames skipped to about 30/s | 6.37% | 23.8 |
| A `DispatcherTimer` asking for 60/s (Windows' timer gives 32) | 5.76% | 32.0 |
| A `DispatcherTimer` asking for 30/s | 4.23% | 21.3 |

Staying subscribed to the per-frame event costs about 4% by itself, even when the frame is
skipped: WPF keeps its render loop at 200 Hz while anyone listens.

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

(to come)

## 6. Not checked

(to come)
