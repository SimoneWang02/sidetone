"""When the hub starts the overlay's window, and when it holds off."""
import os
import sys
import types
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "hub"))
import overlay  # noqa: E402


class StartingTheWindow(unittest.TestCase):
    def window(self, clock):
        """An overlay whose program is `cat` (it stays until its input ends) and whose clock is ours."""
        for patch in (mock.patch.object(overlay, "command", lambda script, log=None: ["cat"]),
                      mock.patch.object(overlay, "time", types.SimpleNamespace(monotonic=lambda: clock[0]))):
            patch.start()
            self.addCleanup(patch.stop)
        window = overlay.Overlay("/nowhere/overlay.ps1", {})
        self.addCleanup(window.stop)
        return window

    def test_it_starts_at_once_on_a_machine_that_has_just_booted(self):
        # The clock counts from the boot. The first session of the day starts the hub seconds
        # after it, and the window used to wait until the machine had been up for half a minute.
        clock = [5.0]
        window = self.window(clock)
        window.send({"type": "state", "sessions": []})
        self.assertIsNotNone(window.proc)

    def test_one_that_went_away_is_not_started_again_right_away(self):
        clock = [5.0]
        window = self.window(clock)
        window.send({"type": "state", "sessions": []})
        window.stop()  # as if it had crashed
        clock[0] += overlay.RETRY_AFTER - 1
        window.send({"type": "state", "sessions": []})
        self.assertIsNone(window.proc)
        clock[0] += 2
        window.send({"type": "state", "sessions": []})
        self.assertIsNotNone(window.proc)

    def test_asked_to_restart_it_does_not_wait(self):
        clock = [5.0]
        window = self.window(clock)
        window.send({"type": "state", "sessions": []})
        first = window.proc
        window.restart()
        self.assertIsNotNone(window.proc)
        self.assertIsNot(window.proc, first)



class ReadingTheWindow(unittest.TestCase):
    def test_a_message_the_hub_cannot_act_on_does_not_end_the_reading(self):
        # Before, one error ended the reader for the rest of the hub's life, and every hotkey with it.
        got, logged = [], []

        def on_message(msg):
            if msg["type"] == "talk_end":
                raise OSError("recorder gone")
            got.append(msg["type"])
        window = overlay.Overlay("overlay.ps1", {}, on_message=on_message, log=logged.append)
        proc = types.SimpleNamespace(stdout=iter(['{"type": "talk_end"}\n', '{"type": "allow"}\n']))
        window._read(proc)
        self.assertEqual(got, ["allow"])
        self.assertTrue(any("talk_end failed" in line and "recorder gone" in line for line in logged), logged)


class Colors(unittest.TestCase):
    def test_every_color_setting_is_a_color_the_window_reads(self):
        # A color the hub sends but the window never reads would change nothing on screen.
        with open(os.path.join(ROOT, "overlay", "Overlay.cs"), encoding="ascii") as f:
            source = f.read()
        colors = [key for key in overlay.DEFAULTS if key.endswith("_color")]
        for key in ["working_color", "needs_you_color", "done_color", "failed_color", "idle_color", "glass_color"]:
            self.assertIn(key, colors)
        for key in colors:
            self.assertRegex(overlay.DEFAULTS[key], r"^(#[0-9A-F]{6})?$", key)
            self.assertIn(f'"{key}"', source, key)


class Lights(unittest.TestCase):
    def test_the_calm_working_light_and_the_session_tick_are_read_by_the_window(self):
        # A window started by a hub from before these settings is sent neither, so the window's
        # own values must be what a new install has.
        with open(os.path.join(ROOT, "overlay", "Overlay.cs"), encoding="ascii") as f:
            source = f.read()
        self.assertEqual(overlay.DEFAULTS["working_motion"], "calm")
        self.assertIs(overlay.DEFAULTS["session_tick"], False)
        self.assertIn('Str(msg, "working_motion") != "lively"', source)
        self.assertIn("public static bool WorkingCalm = true;", source)
        self.assertIn('msg.ContainsKey("session_tick")', source)
        self.assertIn("bool sessionTick = false;", source)

    def test_the_swift_close_is_what_the_window_has_by_itself(self):
        # As above: a hub from before close_motion sends none, and the window must not need it.
        with open(os.path.join(ROOT, "overlay", "Overlay.cs"), encoding="ascii") as f:
            source = f.read()
        self.assertEqual(overlay.DEFAULTS["close_motion"], "swift")
        self.assertIn('public static string Fold = "swift";', source)
        self.assertIn('Glass.Fold = Str(msg, "close_motion", "swift")', source)


    def test_the_settings_lists_are_not_kept_after_the_window_is_drawn_again(self):
        # DependencyPropertyDescriptor.AddValueChanged keeps what it is given in a table of WPF's
        # own: every drop-down list of every refresh of the settings window stayed, about
        # 200 KB each (1,500 refreshes: 125 MB to 421 MB; a download refreshes it 3 times a second).
        with open(os.path.join(ROOT, "overlay", "Overlay.cs"), encoding="ascii") as f:
            self.assertNotIn(".AddValueChanged(", f.read())

@unittest.skipUnless(overlay.Overlay.available(), "needs Windows and its C# compiler")
class CompilingTheWindow(unittest.TestCase):
    def test_the_window_compiles_with_windows_own_compiler(self):
        # Every other test reads Overlay.cs as text: a slip in the C# passed them all and left no
        # overlay at the next restart. Built into a folder of its own, never the one in use.
        import tempfile
        said = []
        with tempfile.TemporaryDirectory() as folder:
            program = overlay.build(os.path.join(ROOT, "overlay", "Overlay.cs"), said.append, folder)
            self.assertTrue(program and os.path.isfile(program), said)

    def test_the_script_used_where_that_compiler_is_missing_compiles_it_too(self):
        # PowerShell's Add-Type takes a compiler warning for an error unless told otherwise; the
        # compiler above does not. With no input the window says it is ready and ends.
        import json
        import subprocess
        with mock.patch.dict(os.environ, {"SIDETONE_OVERLAY": "script"}):
            command = overlay.command(os.path.join(ROOT, "overlay", "overlay.ps1"))
        self.assertEqual(command[0], "powershell.exe")
        done = subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True, timeout=300,
                              cwd="/mnt/c/Windows" if os.path.isdir("/mnt/c/Windows") else None)  # as the hub starts it
        self.assertEqual(json.loads(done.stdout.splitlines()[0]), {"type": "ready"})


if __name__ == "__main__":
    unittest.main()
