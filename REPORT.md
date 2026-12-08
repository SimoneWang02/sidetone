State: working

# Report: overlay-drawing (branch work/overlay-drawing)

Brief: the steady motion at 32 frames a second; "Shadow Under Words", soft, on.

## 1. Built

- Steady motion from a timer (`overlay/Overlay.cs`): `Orb.Moving` is split into `Quick` (needs
  every frame of the screen) and `Steady` (the calm working arc, the needs-you pulse, the
  waiting clock and dot, and the clock sign); `Badge.Steady` is the clock badge once its
  entrance is over. `Step` sorts what it found into "again" (every frame) and "steady"; at its end
  `Pace(on, slowly)` either listens to `CompositionTarget.Rendering` as before or, when only steady
  things move, leaves it and starts `steadyTimer`, a `DispatcherTimer` asking for 25 ms, which
  Windows' 15.6 ms timer turns into a step every second tick: 32 a second. Anything that starts
  quick motion still calls `Run(true)` (every `Render`, the mouse, a drag, a wave), which goes
  back to every frame at once. Two things that only wait for a time and move nothing (a row's
  flash ending, the wheel's panel going back) count as steady too. Proof: a measurement (a
  speed change; no unit test can see WPF's frame pacing), section 2; the compile test
  (`tests/test_overlay_start.py`, `CompilingTheWindow`) builds it with Windows' `csc.exe`.

## 2. Pictures and numbers

Method: a private overlay built from the source into `%LOCALAPPDATA%\sidetone-drawing` (never the
live folder), three sessions, glass blur at 50 %, 2560x1440 at 200 Hz, display on; the overlay's
own processor time over 20 s as a share of one core, frames from its `bounds` reply. Script:
`~/personal/sidetone-work/pictures/overlay-drawing/tools/measure.py` (the night's `fps.py`, more cases), run
under `overlay-pictures.lock`.

Before (HEAD `3d6bd0b`):

| Case | CPU | Frames/s |
|---|---|---|
| Nothing working | 0.08% | 0 |
| One working (calm) | 13.00% | 199.6 |
| One working (lively) | 12.31% | 200.0 |
| One needs you | 14.48% | 199.8 |
| One waiting, clock mark | 13.55% | 198.5 |
| One working (calm), panel open | 12.00% | 198.4 |
| One speaking (bubble) | 23.61% | 199.4 |

After the timer (same script, same run conditions, 21:30):

| Case | CPU | Frames/s |
|---|---|---|
| Nothing working | 0.08% | 0 |
| One working (calm) | **0.23%** | **32.0** |
| One working (lively), full rate as decided | 13.17% | 199.5 |
| One needs you | **0.08%** | **32.0** |
| One waiting, clock mark | **0.00%** | **32.0** |
| One working (calm), panel open | **0.23%** | **31.9** |
| One speaking (bubble), full rate | 24.16% | 199.2 |

Far below the night's 5.76% for "a `DispatcherTimer` at 32": that scratch build may still have
listened to the per-frame event somewhere; here nothing listens while only steady things move.

## 3. Choices I made

## 4. Proposed text for TODO.md and docs/dev/features.md

## 5. Not checked
