"""The Windows overlay: a child process the hub tells what to draw (see overlay/Overlay.cs).

The two sides exchange one JSON object per line over the child's stdin and stdout, so there is
no port to protect and the window disappears by itself when the hub exits.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import threading
import time
import traceback
from typing import Callable

import stale

SOURCES = ("Overlay.cs", "overlay.ps1")  # what the window is made from

DEFAULTS = {
    "enabled": True,
    "mode": "dots",  # dots = only the lights; the details come out under the mouse | list = every session's row, one line each | focus = the card and the chosen session's row alone, its sentence in full
    # How the sessions are shown: bar (a column of lights at the side, details beside it) |
    # island (a row of lights at the top middle of the screen, details dropping down from it)
    "layout": "bar",
    "island_x": 0.5,  # the island's own place: where its middle is across the screen (0 = left, 1 = right)
    "island_y": 10,  # and how far down from the top, in pixels. Dragging it sets both.
    "monitor": 0,  # 0 = the primary monitor, 1 and up = the others in Windows' order
    "corner": "top-right",  # top-right | top-left | bottom-right | bottom-left
    "offset_x": 12,
    "offset_y": 96,  # below the title bar and tabs of a maximized app
    # The closed capsules' opacity while nothing is happening. Only in config.json.
    "opacity": 1.0,
    "list_opacity": 1.0,
    "glass_clear": 50,  # how see-through the glass is, 0 (plain dark, no blur) to 100; 50 is the look it had
    "glass": "blur",  # blur = Windows blurs what is behind | acrylic = its heavier blur (the same picture as blur on Windows 11, measured on build 26300) | none = plain dark glass
    "flash_seconds": 4,
    # Reduce motion (2026-11-22, for people who find it distracting): the panel and bubble change
    # at once, with no springs, slides, pops or glints; the live voice levels still move. Also on
    # by itself while Windows' "Animation effects" are off. False = the motion as designed.
    "still": False,
    # How big the bar, the details and the bubble are drawn, in percent: 75 to 150 in the window.
    # The settings window is not changed by it.
    "size": 100,
    # How the light of a session at work moves: calm = its arc goes round once in five seconds, at
    # one length | lively = round in 1.4 seconds, breathing between short and long, its dot
    # beating. Calm, so that the pulse of "needs you" is the only thing on the bar that moves fast.
    "working_motion": "calm",
    # A tick of each session's color beside its light in the bar, on the side the details come
    # out, so that a closed bar says which session a light is (the island has its dash under
    # the light instead). Off by default: two colors on each light, and the first two sessions'
    # are nearly those of "working" and "needs you".
    "session_tick": False,
    # A session's permission mode as a small tag after its name in the details (Plan, Edits, Auto,
    # Bypass), only when it is not the default.
    "mode_label": True,
    # A session's check of "done" settles to a thin outline once you have seen how its turn ended
    # (Hub._at), so that the result you have not seen is the brightest. False = every check full.
    "settle_seen": True,
    # How a seen check is drawn: thin (a green outline, faint over a light window behind the
    # glass: 1.6 to 1 over white) | firmer (a white check on a stronger ring: 3.4 to 1).
    "seen_done": "thin",
    # A small pixel-art figure beside the speech bubble that acts what its session is doing
    # (hub/characters.py): none | familiars | operators | sketch (hub/sketch.py). None by default,
    # so that what people know does not change by itself.
    "character": "none",
    # Where it stands: edge = on the bubble's top edge, so the bubble keeps its size | inside = in
    # the bubble beside the words, smaller, so that the bubble is no taller.
    "character_place": "edge",
    # Which figure a session gets: color = by its color's place among the session colors, so the
    # same project keeps the same figure | random = by the session's id, the same for the
    # session's whole life.
    "character_pick": "color",
    # How much of its session color's strength a pixel figure keeps, in percent: 100 = the color
    # itself, 0 = a pastel of it (characters.calm). The sketch keeps the color as it is.
    "character_strength": 25,
    # Also with the details out: on their top edge in Selected Session, small beside each row in All
    # Sessions. Off: only with the bubble.
    "character_details": True,
    # While a session's subagents run, small copies of its character stand beside it on the edge,
    # one for each. Off by default.
    "character_agents": False,
    # Held by themselves these keys bring the panel out; with the mouse wheel they move the focus. "" = off
    "focus_wheel": "Ctrl+Alt",
    # Held to take hold of the bar with the mouse: drag it, or turn the wheel on it. "" (the
    # default since 2026-11-19, so that Ctrl+Alt can reorder) = the bar takes the mouse whenever
    # it is on it, with the plain arrow cursor, and a plain click still reaches what is underneath.
    # "Ctrl+Alt" = only then; without them the mouse goes straight through the bar.
    "drag_keys": "",
    # Held while dragging a light along the bar: that session goes to another place in it. "" = off
    "reorder_keys": "Ctrl+Alt",
    # Keeping the held talk key from other programs needs a keyboard hook. "held": in only while
    # the hotkey's Ctrl/Alt are down and during the hold; "always": for a talk key without them; "off".
    "keep_talk_key": "held",
    # While you talk, hide the talk hotkey's Ctrl and Alt from other programs, so that a click
    # is a plain click and not a Ctrl+Alt+click (which a video player, for one, ignores).
    "talk_frees_keys": True,
    # A key another program has already reserved (Windows gives each to one program only): true =
    # the overlay listens for it through a keyboard hook and passes it on, so both programs act on
    # it | false = that key does nothing for us. Not for the talk key, whose hold is ours alone.
    "share_taken_keys": True,
    # While the voice is off: "Voice is muted" in the details, and/or a small struck-out speaker
    # just past the end of the bar.
    "muted_line": True,
    # ... a slashed speaker in the top right of the bubble a line pops out in, and in the top right
    # of the card of figures.
    "muted_icon": True,
    "muted_card_icon": False,
    "muted_mark": False,
    # One session muted by itself (the key mute_session): a small struck-out speaker in the lower
    # right corner of its light, so a closed bar says which sessions are silent. The speaker by
    # its name in the details stays either way.
    "muted_session_mark": True,
    # What brings the details out: always = the mouse resting on the bar, or holding Ctrl+Alt |
    # keys = only holding Ctrl+Alt (or the key that keeps them out), so a mouse passing over
    # the bar, in a game for one, changes nothing
    "hover": "always",
    # With the details kept out (the list key), a drag on them moves the whole overlay; a click
    # on them still goes to what is behind. False: only the bar of lights can be grabbed.
    "panel_drag": True,
    # How the open details take a new height when the mouse goes to another session: quick = they
    # grow at once and shrink in about a tenth of a second | instant = both at once
    "resize": "quick",
    # How the details and the bubble fold away: swift = in 180 ms, what they hold gone in the first
    # 90 and a little back toward the bar | spring = on a spring with no bounce (measured on 125 px
    # of details: 430 ms, 290 of them an empty strip of glass creeping shut).
    "close_motion": "swift",
    # What the history under the kept-out details shows: session = the lines of the session the
    # mouse is on (before it touched one: the session in focus) | all = every session's lines
    "history": "session",
    # Seconds the mouse rests on the kept-out details before the history joins them (0.66 is
    # what it was at first; the details themselves come after 0.1)
    "history_after": 0.1,
    # In Selected Session: always = the session's history is in its card whenever the details are
    # out | rest = only once the mouse rests on them, as in All Sessions.
    "focus_history": "always",
    # In Selected Session: level = the session's row level with its own light, its card on the
    # side with room | foot = at the end of the details by the bar's end, as at first.
    "focus_row": "level",
    # The plan's usage at the foot of the card: rows = each bar on a line of its own, names in
    # one column | line = the five hours and the week side by side, as at first
    "usage_layout": "rows",
    # Lines a sentence may take in a session's row of the details: 1 = cut with dots, and the bar
    # never changes size; 2 or 3 = the row grows and the bar stretches to keep lights and rows level.
    "row_lines": 1,
    # Where push-to-talk's sign (dots, paper plane, not sent) goes: light = inside the session's
    # status light | line = at the right of its name in the details
    "talk_sign": "light",
    # Who has the bubble when a session starts to speak while the sign for words that went
    # out ("sent", "waiting", "stopped", "in focus") is still up: False = the speaker, at
    # once, and the sign shows on its own light only | True = the sign's words, for as long
    # as it is up, and the sentence only after that (as it was until 2026-11-19).
    "sent_first": False,
    # How "Release to send" moves while the talk key is held: shimmer = a glint of light runs
    # along the words | pulse = they breathe between two pinks | still = no motion
    # The microphone's color, "#RRGGBB": the light, the bars and the wave of the session you
    # are talking to while the talk key is held. The tool's own blue ("#FF6E8A" is the pink
    # it was at first; "#2E9CC9" a lighter step of the blue, easier to see on dark glass).
    "mic_color": "#006896",
    "talk_text": "shimmer",
    # The color of those words: "" = a soft white with a white glint, the color of no session |
    # "#RRGGBB" = your own ("#FF8FA6" is the microphone's pink they had at first)
    "talk_text_color": "",
    # The mark on the light of a session that has words of yours waiting: number = how many
    # messages, white on the color below; it covers the light for a moment as they are taken
    # in, then shrinks into the upper right | clock = a small clock whose hand goes round |
    # dot = a plain breathing dot
    "waiting_mark": "number",
    # Where that number goes: inside = in the middle of a working light, in place of its dot
    # (held back while the session needs you, which keeps its "!"); 9+ from ten | corner = on
    # the mark above, in the upper right
    "waiting_place": "inside",
    "waiting_size": 9.2,  # the radius of the number's disc in its corner, 5 to 13 (6.6 is what it was at first)
    "waiting_hold": 0.9,  # seconds the number covers the whole light before it goes to the corner
    "waiting_many": "face",  # more than nine messages waiting: face = a dismayed face | number = "9+"
    # Whether a number first shows itself across the whole light: never = it comes up in its
    # corner | first = the first message to wait does | each
    "waiting_cover": "never",
    # Its color: the red of a notification | "#RRGGBB" = your own ("#FF6E8A" is the microphone's pink)
    "waiting_color": "#FF3B30",
    # The arc around a light that says how full that session's context is (whether it is drawn
    # at all is `context_shown`, beside `overlay` in the settings). From `context_warn` percent
    # on it takes the second color; 0 = never. Colors: "#RRGGBB".
    # How a session's figures are set out under the rows (which figures: `detail_metrics`,
    # beside `overlay` in the settings): tiles = a card with a tile for each, its name small,
    # the figure large (and a bar: `details_bars`) | line = one line of
    # text, "Context 21%   Last reply 64k"
    "details_style": "tiles",
    # A thin bar under a tile's figure where it is a share of a whole (context, tasks). Off:
    # the context's arc says it already.
    "details_bars": False,
    # The number in front of each choice of a question: false = a plain number | true =
    # drawn as a key cap, like the keys in the line below the choices.
    "choice_caps": False,
    "context_warn": 80,
    "context_color": "#FFFFFF",
    "context_warn_color": "#FF8A3D",
    # A plan usage bar at its limit, past the warning color.
    "usage_full_color": "#EF5350",
    # The status lights' colors, "#RRGGBB" (2026-11-23). Each state has its own shape as well
    # (see Orb), so a light still reads without color vision. needs_you's amber also edges a
    # request and marks its keys.
    "working_color": "#4FC3F7",
    "needs_you_color": "#FFB300",
    "done_color": "#66BB6A",
    "failed_color": "#EF5350",
    "idle_color": "#B0B6C0",
    # The glass's own color: "" = the dark slate it always had | "#RRGGBB" = the top of the
    # glass in that color, the rest made darker from it as the slate is ("#3A4150" is the
    # slate). Dark colors keep white words readable: "#2E3A4A" a deeper blue, "#3A2E48" a plum.
    "glass_color": "",
    # allow, deny, cancel and option1-4 are only claimed while there is something for them to act on.
    "hotkeys": {"toggle": "Ctrl+Alt+L", "allow": "Ctrl+Alt+Y", "deny": "Ctrl+Alt+N",
                "talk": "Ctrl+Alt+Space", "cancel": "Ctrl+Alt+Backspace",
                "repeat": "Ctrl+Alt+R", "layout": "Ctrl+Alt+K",
                # Go to the terminal of the session in focus; claimed only while an editor with the
                # Sidetone extension holds that terminal. No key unless you give it one.
                "jump": "",
                # Open and close the settings window.
                "settings": "Ctrl+Alt+S",
                # /clear for the session in focus, pressed twice; claimed only while that session's
                # terminal is in an editor that can type it. Word has it for "©": shared then.
                "clear": "Ctrl+Alt+C",
                # A new session in a terminal beside the one in focus, and the session in focus
                # ended (pressed twice); claimed only while an editor with the extension (0.5.0 on)
                # can do it. Word has Ctrl+Alt+Minus for a long dash: shared.
                "new_session": "Ctrl+Alt+Plus", "end_session": "Ctrl+Alt+Minus",
                # The voice off for every session, or on again. The NVIDIA overlay has Ctrl+Alt+M
                # for its microphone by default; where it does, both act on the key
                # (share_taken_keys).
                "mute": "Ctrl+Alt+M",
                # The voice off for the session in focus alone, or on again. The mute key with
                # Shift; claimed only while there are two or more sessions, or one is muted.
                "mute_session": "Ctrl+Alt+Shift+M",
                "mode_session": "Ctrl+Alt+P",
                # Move the focus to the session before or after; claimed only while there are two or more.
                # The first pair is for the bar, where the lights run down; the second for the island,
                # where they run across. Only the pair of the layout in use is claimed.
                "focus_prev": "Ctrl+Alt+Up", "focus_next": "Ctrl+Alt+Down",
                "focus_left": "Ctrl+Alt+Left", "focus_right": "Ctrl+Alt+Right",
                "option1": "Ctrl+Alt+1", "option2": "Ctrl+Alt+2", "option3": "Ctrl+Alt+3", "option4": "Ctrl+Alt+4"},
}
LAYOUTS = ["bar", "island"]
RETRY_AFTER = 30.0  # seconds before a crashed overlay is started again
NEVER = float("-inf")  # "not started yet"; 0 would be the moment the machine booted, as the clock here counts from then
ASSEMBLIES = ["PresentationFramework", "PresentationCore", "WindowsBase", "System.Xaml", "System.Web.Extensions",
              "System.Windows.Forms", "System.Drawing"]


def _windows_path(path: str) -> str:
    return subprocess.run(["wslpath", "-w", path], capture_output=True, text=True, check=True).stdout.strip()


def windows_path(path: str) -> str:
    return _windows_path(path)


_folder: list[str] = []


def windows_folder() -> str:
    """%LOCALAPPDATA%\\sidetone as WSL sees it, where the overlay's program lives; "" off Windows."""
    if not _folder:
        try:
            powershell = shutil.which("powershell.exe") or ""
            windows = powershell.split("/System32/")[0]
            appdata = subprocess.run(["cmd.exe", "/c", "echo %LOCALAPPDATA%"], capture_output=True, text=True, cwd=windows,
                                     timeout=20).stdout.strip() if powershell else ""
            folder = subprocess.run(["wslpath", "-u", appdata], capture_output=True, text=True, check=True).stdout.strip() \
                if appdata and "%" not in appdata else ""
            _folder.append(os.path.join(folder, "sidetone") if folder else "")
        except (OSError, subprocess.SubprocessError):
            _folder.append("")
    return _folder[0]


def build(source: str, log: Callable[[str], None] = lambda line: None, folder: str = "") -> str | None:
    """Compile Overlay.cs into a Windows program and return its path (as WSL sees it).

    Uses the C# compiler that ships with Windows, so nothing has to be installed. The program is
    kept in `folder`, by default %LOCALAPPDATA%\\sidetone, under a name that changes with the source, so it is
    built once per version. Returns None when that is not possible; the caller then falls back
    to running the same source through PowerShell.
    """
    try:
        powershell = shutil.which("powershell.exe") or ""
        windows = powershell.split("/System32/")[0]  # .../Windows
        compiler = next((c for c in (f"{windows}/Microsoft.NET/Framework64/v4.0.30319/csc.exe",
                                     f"{windows}/Microsoft.NET/Framework/v4.0.30319/csc.exe") if os.path.isfile(c)), None)
        if not compiler:
            return None
        with open(source, "rb") as f:
            version = hashlib.sha1(f.read()).hexdigest()[:10]
        if not folder:
            appdata = subprocess.run(["cmd.exe", "/c", "echo %LOCALAPPDATA%"], capture_output=True, text=True, cwd=windows,
                                     timeout=20).stdout.strip()
            if not appdata or "%" in appdata:
                return None
            folder = subprocess.run(["wslpath", "-u", appdata], capture_output=True, text=True, check=True).stdout.strip()
            folder = os.path.join(folder, "sidetone")
        program = os.path.join(folder, f"sidetone-overlay-{version}.exe")
        if os.path.isfile(program):
            return program
        os.makedirs(folder, exist_ok=True)
        for old in os.listdir(folder):  # earlier versions; one still running cannot be deleted and is skipped
            if old.startswith("sidetone-overlay-") and old.endswith(".exe"):
                try:
                    os.unlink(os.path.join(folder, old))
                except OSError:
                    pass
        framework = _windows_path(os.path.dirname(compiler))
        done = subprocess.run(
            [compiler, "/nologo", "/target:winexe", "/optimize+", f"/out:{_windows_path(folder)}\\{os.path.basename(program)}",
             f"/lib:{framework}\\WPF", *[f"/r:{name}.dll" for name in ASSEMBLIES], _windows_path(source)],
            capture_output=True, text=True, cwd=windows, timeout=120)
        if done.returncode != 0 or not os.path.isfile(program):
            log("overlay could not be compiled: " + " ".join((done.stdout + done.stderr).split())[:400])
            return None
        log(f"overlay program built: {program}")
        return program
    except (OSError, subprocess.SubprocessError) as e:
        log(f"overlay could not be compiled: {e}")
        return None


def command(script: str, log: Callable[[str], None] = lambda line: None) -> list[str]:
    """How to start the overlay: the compiled program, or else the PowerShell script next to it."""
    if os.environ.get("SIDETONE_OVERLAY") != "script":
        program = build(os.path.join(os.path.dirname(script), "Overlay.cs"), log)
        if program:
            return [program]
    return ["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", _windows_path(script)]


class Overlay:
    def __init__(self, script: str, config: dict, on_message: Callable[[dict], None] = lambda m: None,
                 log: Callable[[str], None] = lambda line: None):
        self.script, self.config, self.on_message, self.log = script, config, on_message, log
        self.proc: subprocess.Popen | None = None
        self.ready = False
        self._lock = threading.Lock()
        self._state: dict | None = None  # last state message, replayed when the window (re)starts
        self._started = NEVER
        self._source: dict = {}  # the overlay's source files as they were when the window was started

    def outdated(self) -> bool:
        """The window on screen was started from an older source than is on disk now."""
        return bool(self.proc and self._source and stale.changed(self._source, os.path.dirname(self.script), SOURCES))

    @staticmethod
    def available() -> bool:
        return bool(shutil.which("powershell.exe") and shutil.which("wslpath"))

    def send(self, msg: dict) -> None:
        """Deliver a message, starting the window if needed. State is kept for a later start."""
        with self._lock:
            if msg.get("type") == "state":
                self._state = msg
            if not self.ready:
                self._start()
                return
            self._write(msg)

    def reconfigure(self) -> None:
        """Send the settings again after one of them changed."""
        with self._lock:
            if self.ready:
                self._write({"type": "config", **{k: v for k, v in self.config.items() if k != "enabled"}})

    def restart(self) -> None:
        self.stop()
        with self._lock:
            self._started = NEVER
            self._start()

    def stop(self) -> None:
        with self._lock:
            proc, self.proc, self.ready = self.proc, None, False
        if proc and proc.poll() is None:
            try:
                proc.stdin.close()  # the window exits when its input ends
                proc.wait(3)
            except (OSError, subprocess.TimeoutExpired):
                proc.kill()

    def _start(self) -> None:
        if self.proc or time.monotonic() - self._started < RETRY_AFTER:
            return
        self._started = time.monotonic()
        self._source = stale.prints(os.path.dirname(self.script), SOURCES)
        try:
            self.proc = subprocess.Popen(
                command(self.script, self.log), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                cwd="/mnt/c/Windows" if os.path.isdir("/mnt/c/Windows") else None,
            )
        except (OSError, subprocess.CalledProcessError) as e:
            self.log(f"overlay could not start: {e}")
            return
        threading.Thread(target=self._read, args=(self.proc,), name="overlay", daemon=True).start()

    def _write(self, msg: dict) -> None:
        try:
            self.proc.stdin.write((json.dumps(msg) + "\n").encode())  # ASCII-only: no code page trouble
            self.proc.stdin.flush()
        except (OSError, AttributeError, ValueError):
            self.ready = False

    def _read(self, proc: subprocess.Popen) -> None:
        for raw in proc.stdout:
            try:
                msg = json.loads(raw)
            except ValueError:
                continue
            kind = msg.get("type")
            if kind == "ready":
                with self._lock:
                    self.ready = True
                    self._write({"type": "config", **{k: v for k, v in self.config.items() if k != "enabled"}})
                    if self._state:
                        self._write(self._state)
                self.log("overlay ready")
            elif kind == "mode":
                self.config["mode"] = msg.get("mode", "dots")  # survives an overlay restart
            elif kind in ("error", "note"):
                self.log(f"overlay: {msg.get('message')}")
            try:
                self.on_message(msg)
            except Exception:  # noqa: BLE001  one message the hub could not act on must not end the
                # reading, and every hotkey with it, for the rest of the hub's life
                self.log(f"overlay message {kind} failed: {traceback.format_exc(limit=-3).strip()}")
        with self._lock:
            if self.proc is proc:
                self.proc, self.ready = None, False
        self.log("overlay exited")
