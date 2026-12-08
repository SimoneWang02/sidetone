State: working

# Report: overlay-drawing (branch work/overlay-drawing)

Brief: the steady motion at 32 frames a second; "Shadow Under Words", soft, on.

The point first: a working session now costs 0.13% of a core instead of 13 to 14.5%, and the
light really changes 32 times a second on screen. The halo is on, soft (blur 6, black), lifts
every word over a white page and changes nothing to the eye over a dark one; it costs nothing
measurable except while the voice speaks (about 4 to 6 points of a core then). One build of
this branch was quarantined by Windows Defender as a machine-learning guess: see section 5.

Both need `sidetone overlay restart` (and `sidetone hub restart` for the new setting's default
and its line in the settings window).

## 1. Built

- `b033a15` Steady motion from a timer (`overlay/Overlay.cs`): `Orb.Moving` is split into `Quick`
  (needs every frame of the screen) and `Steady` (the calm working arc, the needs-you pulse, the
  waiting clock and dot, and the clock sign); `Badge.Steady` is the clock badge once its
  entrance is over. `Step` sorts what it found into "again" (every frame) and "steady"; at its
  end `Pace(on, slowly)` either listens to `CompositionTarget.Rendering` as before or, when only
  steady things move, leaves it and starts `steadyTimer`, a `DispatcherTimer` asking for 25 ms,
  which Windows' 15.6 ms timer turns into a step every second tick: 32 a second. Anything that
  starts quick motion still calls `Run(true)` (every `Render`, the mouse, a drag, a wave), which
  goes back to every frame at once. Two things that only wait for a time and move nothing (a
  row's flash ending, the wheel's panel going back) count as steady too. Lively's arc
  (`working_motion`, config only) keeps every frame, as decided.
  Proof: measurements (a speed change; no unit test can see WPF's frame pacing), section 2: the
  processor share, the frames counted by the overlay, and the light's picture counted on screen.
  The compile test (`tests/test_overlay_start.py`, `CompilingTheWindow`) builds it with
  Windows' `csc.exe`.
- `a342f13` Shadow Under Words: `Ui.WordShadow`, an implicit style for `TextBlock` with a
  `DropShadowEffect` (no offset, blur 6, black, opacity 1), set in the `Resources` of every glass
  window that does not take input (bar, panel, bubble, mute chip, perch, tag: not the settings
  window), so no word is left out, the key caps and tags included. `overlay.shadow_words`, on
  (`hub/overlay.py`), a switch "Shadow Under Words" under Glass Effect (`hub/settings.py`); the
  window has it by itself when an older hub says nothing, and a config with `shadow_words`
  adds or removes the style in each window. Test first:
  `tests/test_overlay_start.py` `test_the_shadow_under_words_is_on_in_a_window_no_hub_has_told`
  (failed before: no such setting). Shown working both ways in one run: the
  `glass-blur-open-no-shadow` picture is taken after `shadow_words: false`, the views after it
  with `true` again.
  `tests/overlay_check.py` (test tool): `--behind=white|dark` puts a plain page with lines of
  text behind the glass instead of the striped card; glass views of the history, a permission
  and the open panel without the halo; it builds into `%LOCALAPPDATA%\sidetone-check`, so its
  `build()` can never delete the live overlay's program (it deletes the other programs in its
  folder, and the live one, when not running, would be one).

## 2. Pictures and numbers

Method, as the night's: a private overlay built into `%LOCALAPPDATA%\sidetone-drawing` (never the
live folder), three sessions, glass blur at 50 %, 2560x1440 at 200 Hz, display on; the overlay's
own processor time as a share of one core, frames from its `bounds` reply; under
`overlay-pictures.lock`. Scripts in `~/personal/sidetone-work/pictures/overlay-drawing/tools/`:
`measure.py` (the night's `fps.py` with more cases), `onscreen.py` + `framecount.ps1` (the
bar's picture taken from its own window as the screen composer has it, `PrintWindow` 2 as
`tests/overlay_capture.ps1` does, as fast as it goes, and the changes counted), `halo-sheet.ps1`
(halo variants drawn offscreen), `halo_contrast.py` and `contrast_report.py` (contrast).

### The timer

Processor share, 20 s each, before (`3d6bd0b`) and after (`b033a15`):

| Case | Before CPU | Before frames/s | After CPU | After frames/s |
|---|---|---|---|---|
| Nothing working | 0.08% | 0 | 0.08% | 0 |
| One working (calm) | 13.00% | 199.6 | **0.23%** | **32.0** |
| One working (lively), full rate as decided | 12.31% | 200.0 | 13.17% | 199.5 |
| One needs you | 14.48% | 199.8 | **0.08%** | **32.0** |
| One waiting, clock mark | 13.55% | 198.5 | **0.00%** | **32.0** |
| One working (calm), panel open | 12.00% | 198.4 | **0.23%** | **31.9** |
| One speaking (bubble), full rate | 23.61% | 199.4 | 24.16% | 199.2 |

Asked by the orchestrator (21:47), because the 20 s figures sit at the grain of Windows' process
times (15.6 ms, 0.08% over 20 s): over 60 s (grain 0.03%), the source as committed: nothing
working 0.08%, one working (calm) **0.13%**, one needs you **0.10%**, one waiting with the clock
**0.44%**, each at 32.0 frames a second.

On screen, also asked: the bar's picture taken 200 times a second for 2 s (`onscreen.py`; this
way of looking sees at most about 100 changes a second, Lively and the old build reach it):

| Case | Before: changes a second | After |
|---|---|---|
| Nothing working | 0 | 0 |
| One working (calm) | 99.5 | **32.0** (64 in 2.00 s) |
| One working (lively) | 100.0 | 100.0 |
| One needs you | 87.0 | **30.5** (the pulse's top and bottom repeat a picture now and then) |
| One waiting, clock mark | 98.5 | **32.0** |

So the light does move 32 times a second, and nothing is drawn in between.

Why the night measured 5.76% for "a `DispatcherTimer` at 32": not something its build did each
frame. Its program is still on disk (`%LOCALAPPDATA%\sidetone-night-overlay\timer60-6a2b38b4.exe`);
measured today the same way (30 s, one working, calm): **0.47%** at 32.0 frames a second, and
its bar changes 32.0 times a second on screen; this branch's build 0.16% in the same minute. So
the 5.76% came from the conditions that night (00:34; five sessions busy, the live overlay
about to spin a whole core with the display asleep), not from the build. The night's "about 4%
just for listening to the per-frame event" may be inflated the same way; I did not re-measure it.

Display asleep (`407d49c`, the 3 ms floor): **not re-measured**: the display stayed on all
evening while the author worked, and sleeping it would change their machine. Why it cannot be
worse: steady motion no longer listens to `CompositionTarget.Rendering` at all, so a display
asleep cannot speed it up (the timer gives 32 either way); quick motion is stepped exactly as
before, with the 3 ms floor.

### The halo

Pictures (all in `~/personal/sidetone-work/pictures/overlay-drawing/`):

- `compare-white.png`, `compare-dark.png`: before (left) and after (right), the six glass views
  (bubble while speaking, open panel, history, permission, banner and card, card). Their right
  column was taken before two fixes to the picture tool and before the cache was taken out
  (soft words there): use the folders below for the final look.
- `before-white/`: before, over a white page with black lines of text. `after-white/`,
  `after-dark/` (#1E1E1E): the final source, blur and acrylic; each has
  `glass-blur-open-no-shadow.png`, the same view with the halo switched off in the same run,
  which is pixel for pixel the "before" picture except the turning light (checked).
- `zoom-open-before-off-on.png`: three rows enlarged 3 times: before, halo off, halo on.
- `zoom-chips-bubble.png`, `zoom-caps.png`: the bubble over the voice strip, the request and its
  key caps, with the halo, over white and dark.
- `halo-sheet.png`, `halo-sheet-white-zoom.png`: eight strengths drawn offscreen on the glass's
  grey over white (#93979F), mid-grey and dark.
- `settings/settings-overlay.png`: the switch in the settings window, under Glass Effect.

Contrast, as design took it (WCAG), of each word's color against the ring 1 to 3 px around its
letters, where the halo sits (`contrast_report.py`; the letters' shape is taken from the picture
without the halo, so the ring never holds their own edges). Open panel, blur at 50 %:

| Word | White page: before | on | Dark page: before | on |
|---|---|---|---|---|
| sidetone #8AB4FF | 2.00 | 2.29 | 5.64 | 6.00 |
| Title, white | 4.19 | 4.73 | 11.75 | 12.43 |
| Second line, white 78 % | 3.32 | 3.70 | 8.05 | 8.43 |
| api-server #FFA24D | 2.04 | 2.35 | 5.12 | 5.53 |
| Time, white 55 % | 2.24 | 2.37 | 4.73 | 4.84 |
| web-app #B07CFF | 1.70 | 1.96 | 4.36 | 4.63 |
| data-pipeline #7FDBCA | 3.32 | 3.82 | 8.31 | 8.79 |
| notes #FF8FA3 | 2.81 | 3.24 | 6.66 | 7.02 |

A soft halo lifts every word by about a seventh; it does not make the violet pass on a white page
(design's worked-out worst case, a plain white page with no text, is the glass at #93979F: there
the violet goes 1.00 to 1.16 with this halo, `halo-sheet.png`). To the eye the letters' edges
firm up more than the ring says, because the darkest part of the halo is within a pixel of them.
No single soft halo does much more: the strongest tried, blur 8 at full black, gives 1.22 there
and already looks like a glow.

Cost of the halo, with the timer in (two to four alternating runs of 20 s each, on/off):

| Case | Halo off | Halo on |
|---|---|---|
| One working (calm), panel closed | 0.08 to 1.55% | 0.08 to 0.77% (noise) |
| One working (calm), panel open | 0.00 to 0.62% | 0.00 to 1.47% (noise) |
| One speaking (bubble) | 23.9 to 24.9%, mean 24.3% | 26.6 to 30.2%, mean 28.4% |
| One speaking, panel open | 23.7 to 25.3%, mean 24.5% | 29.3 to 30.7%, mean 30.0% |

The halo is drawn again only when what is under it changes: while the voice speaks, its strip
behind the words is redrawn at every frame, and the words with it. Tried and left out: the
bubble's and the rows' words kept as a cached picture (`BitmapCache`, at the overlay's size):
the halo then cost nothing measurable (speaking 24.1% on, 24.7% off), but the words came out
soft and faded; with `SnapsToDevicePixels` plain words were sharp again and words with the halo
still soft. The cheapest way that looks right is the effect itself.

## 3. Choices I made (also in `questions/overlay-drawing.md`)

1. The halo's strength: blur 6, black at full opacity. 60 % (near design's 70 %) was barely
   visible on the glass's grey; blur 4 or 3 at full makes a tighter, harder edge; blur 8 is a
   glow. Two numbers in `Ui.Halo`.
2. The halo is on every word of the glass windows, the key caps, mode tags and the tag of a
   companion included, and not in the settings window (opaque, takes input).
3. The timer asks 25 ms: Windows' timer ticks every 15.6 ms, so it comes every second tick, 32 a
   second; it would be 32 to 40 a second on a machine whose timer ticks faster.
4. A row's flash ending and the wheel's panel going back count as steady: they move nothing and
   only wait for a time; their end is now seen within 31 ms instead of 5.

## 4. Proposed text for `TODO.md` and `docs/dev/features.md`

`TODO.md`, the two items in step 2 marked built, and in step 1 (try by hand):

- [ ] Built 2026-12-07 evening, not yet tried by the author: the steady motion of a light (the
      calm working arc, the needs-you pulse, the waiting clock) drawn from a timer at 32 a
      second, everything else at the screen's rate. One working session 13% of a core to 0.13%;
      on screen the light changes 32 times a second. Look at the arc and the pulse live: smooth?
- [ ] Built 2026-12-07 evening, not yet tried by the author: "Shadow Under Words", on: a soft
      dark halo (blur 6, black) behind every word on the glass. Over a white page every word is
      about a seventh clearer; web-app's violet 1.70 to 1.96 to 1, still faint. Look at it over
      a white web page: strong enough, too harsh? Costs about 4 to 6 points of a core while the
      voice speaks, nothing otherwise.

`docs/dev/features.md`, in the motion entry (after "... as the arc still turns."):

> Since 2026-12-07 (evening; the author chose 32 after a preview of arc and glow at each rate):
> while the only things moving are the steady motions of a light (the calm working arc, the
> needs-you pulse, the waiting clock and dot, the clock sign and badge), `Pace` leaves
> `CompositionTarget.Rendering` and steps from `steadyTimer`, a `DispatcherTimer` asking 25 ms,
> which Windows' 15.6 ms timer gives every second tick: 32 a second. `Orb.Quick` and
> `Orb.Steady` say which a light needs; anything quick (an entrance, a sign, the voice, the
> context gauge, Lively's arc, the mouse, a drag, the panel) goes back to every frame through
> `Run(true)`. Measured on the author's 200 Hz screen: one working session 13.0% of a core to
> 0.13% (60 s), needs you 14.5% to 0.10%, the waiting clock 13.6% to 0.44%; the bar's picture
> changed about 100 times a second before (the most the way of looking sees) and 32.0 after.
> What looks smooth is how far a thing moves in a frame: the calm arc 0.7 px at 32, Lively's
> 2.4, which keeps every frame. The night's 5.76% for a timer at 32 did not come back: its
> program measured 0.47% the next evening.

`docs/dev/features.md`, after the glass slider's paragraph ("... Over a dark editor all text passes."):

> - Shadow Under Words (2026-12-07, `overlay.shadow_words`, on; `Ui.WordShadow`): a soft dark
>   halo behind every word on the glass, the decision on design's F1 (the author: "don't make it
>   too harsh"). An implicit `TextBlock` style with a `DropShadowEffect` (no offset, blur 6,
>   black), in the `Resources` of each glass window but the settings window, so new words get it
>   too. Over a white page with text, the open panel's words against the ring 1 to 3 px around
>   their letters: web-app's violet 1.70 to 1.96, white titles 4.19 to 4.73, the second lines
>   3.32 to 3.70; over a dark page the same small rise, unseen. A plain white page with no text
>   is the worst case (#93979F under the glass): the violet 1.00 to 1.16; no single soft halo
>   does more (blur 8 at full black 1.22, a glow). Costs nothing measurable except while the
>   voice speaks, when the strip behind the words redraws them at every frame: 24% to 28% of a
>   core, 30% with the panel open. A cached picture of the words (`BitmapCache`) took that cost
>   away but drew them soft, with and without pixel snapping: left out.

## 5. Not checked, and for other sessions

- **Windows Defender quarantined one build of this branch** at 22:41, as
  `Trojan:Win32/Bearfoos.A!ml` (a machine-learning guess, threat id 2147731250): the private
  program `%LOCALAPPDATA%\sidetone-drawing\sidetone-overlay-60edc95211.exe`, built from this
  source with the halo at full opacity, after it had run once for a minute. A fresh build of the
  same source a minute later ran many times without being taken, and so did every other build
  this evening (the halo at 60 %, without it, the final one, the check builds). The live
  overlay is compiled on each machine the same way: if Defender takes its program, there is no
  overlay until the hub builds it again. Worth knowing for the first public version (a signed
  program, or the PowerShell fallback when the program cannot be started); for the author to
  decide, not something I can change here.
- The display-asleep case with the timer (section 2: why it cannot be worse).
- Other screens: a 60 Hz laptop gains less (there the old way drew 60 a second).
- Sizes other than 100 % and other display scales with the halo: not looked at.
- The PowerShell fallback (`overlay/overlay.ps1`) has neither change (only used without `csc.exe`).
- `tests/overlay_check.py` builds into `%LOCALAPPDATA%\sidetone-check` now; other branches'
  copies still build into the live folder.
