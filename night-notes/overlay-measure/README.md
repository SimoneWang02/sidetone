# Overlay measuring scripts (night of 2026-12-07)

Each starts a private overlay built from this worktree's `overlay/Overlay.cs` into
`%LOCALAPPDATA%\sidetone-night-overlay` (never the live one, and `build()` deletes nothing there),
feeds it over stdin, and reads its processor time, memory and handles with PowerShell.
Run each under the shared lock: `flock ~/personal/sidetone-night/overlay-pictures.lock python3 fps.py 20`.

- `fps.py SECONDS`: CPU and steps per second, nothing working and one session working.
- `idle.py SECONDS`: CPU and GPU with glass, motion and Reduce Motion on and off.
- `idle2.py`: the same with pixel characters and subagents.
- `soak.py N EVERY`: N sessions come and go; memory, handles, GDI and USER objects.
- `soak2.py N`: config, layout, mode and character changes.
- `settings_soak.py N EVERY`: the settings window refreshed N times.
- `reset_twice.py [X Y]`: Reset asked, done, asked again, clicked at 4.6 s; PASS when that click resets (finds the button when X Y are not given).
- `fuzz.py`: 45 kinds of odd messages; reports any error the overlay sends back.

`OVERLAY_SRC=path/Overlay.cs OVERLAY_TAG=name` builds and runs another copy instead.
`fuzz.py` uses `overlay.command` directly and so builds into `%LOCALAPPDATA%\sidetone`; set
`OVERLAY_PRIVATE=1` (the default in `common.py`) by importing `common` first if that matters.
