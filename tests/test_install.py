"""install.sh and uninstall.sh in a throwaway home: the hooks, and the offer of the VS Code extension.

Nothing here reaches the real VS Code, the real settings or the running hub: `code` is a
stand-in that writes down what it was asked, every real `code` is taken off the PATH, and
the home, settings and run folders are made for the test.
"""
import json
import os
import pty
import select
import shutil
import subprocess
import tempfile
import time
import unittest
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXTENSION = "sidetone.sidetone"
CODE = """#!/bin/sh
echo "$*" >> "$CODE_LOG"
case $1 in
  --list-extensions) echo someone.else; [ ! -f "$CODE_LOG.installed" ] || echo sidetone.sidetone ;;
  --install-extension) [ -z "${CODE_FAILS:-}" ] || exit 1; cp "$2" "$CODE_LOG.vsix" && : > "$CODE_LOG.installed" ;;
  --uninstall-extension) rm -f "$CODE_LOG.installed" ;;
esac
"""


class Installing(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="cs-test-")
        self.settings = os.path.join(self.tmp, ".claude", "settings.json")
        self.bin = os.path.join(self.tmp, "stand-ins")
        os.makedirs(self.bin)
        self.log = os.path.join(self.tmp, "code.log")
        without_code = [d for d in os.environ["PATH"].split(os.pathsep)
                        if d and not os.path.exists(os.path.join(d, "code"))]
        self.env = {**os.environ, "HOME": self.tmp, "PATH": os.pathsep.join([self.bin, *without_code]),
                    "XDG_CONFIG_HOME": os.path.join(self.tmp, "cfg"), "XDG_RUNTIME_DIR": os.path.join(self.tmp, "xdg"),
                    "CS_RUN": os.path.join(self.tmp, "run"), "CS_STATE": self.tmp,
                    "KOKORO_DIR": os.path.join(self.tmp, "kokoro"), "CODE_LOG": self.log}
        self.env.pop("CODE_FAILS", None)
        # Nothing is fetched, whatever install.sh a test runs: run against an older one (to see
        # the test fail), the wrong-code test fetched the real voice, 338 MB into /tmp.
        self.stand_in("curl", "#!/bin/sh\necho FETCHED by curl\nexit 1\n")

    def stand_in(self, name, text="#!/bin/sh\nexit 0\n"):
        path = os.path.join(self.bin, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)
        os.chmod(path, 0o755)

    def vs_code(self, installed=False):
        self.stand_in("code", CODE)
        if installed:
            open(self.log + ".installed", "w").close()

    def run_it(self, script, *args):
        return subprocess.run([os.path.join(ROOT, script), *args], env=self.env, stdin=subprocess.DEVNULL,
                              capture_output=True, text=True, timeout=60)

    def test_mode_events_on_writes_telemetry_for_the_hub_alone_and_off_takes_it_back(self):
        os.makedirs(os.path.dirname(self.settings))
        with open(self.settings, "w") as f:
            json.dump({"env": {"MY_VAR": "1"}, "model": "opus"}, f)
        done = self.run_it("bin/sidetone", "mode-events", "on")
        self.assertEqual(done.returncode, 0, done.stderr)
        with open(self.settings) as f:
            env = json.load(f)["env"]
        with open(os.path.join(self.tmp, "cfg", "sidetone", "config.json")) as f:
            config = json.load(f)
        self.assertEqual(env["OTEL_EXPORTER_OTLP_LOGS_ENDPOINT"], f"http://127.0.0.1:{config['mode_events_port']}/v1/logs")
        self.assertEqual(env["OTEL_EXPORTER_OTLP_LOGS_HEADERS"], "x-sidetone-token=" + config["mode_events_token"])
        self.assertGreater(len(config["mode_events_token"]), 20)
        self.assertEqual((env["MY_VAR"], env["CLAUDE_CODE_ENABLE_TELEMETRY"]), ("1", "1"))
        again = self.run_it("bin/sidetone", "mode-events", "on")  # the same port and secret
        with open(os.path.join(self.tmp, "cfg", "sidetone", "config.json")) as f:
            self.assertEqual(json.load(f), config, again.stderr)
        self.run_it("bin/sidetone", "mode-events", "off")
        with open(self.settings) as f:
            self.assertEqual(json.load(f), {"env": {"MY_VAR": "1"}, "model": "opus"})
        with open(self.settings, "w") as f:  # telemetry of the user's own: left alone
            json.dump({"env": {"CLAUDE_CODE_ENABLE_TELEMETRY": "1", "OTEL_METRICS_EXPORTER": "otlp"}}, f)
        refused = self.run_it("bin/sidetone", "mode-events", "on")
        self.assertEqual(refused.returncode, 1)
        with open(self.settings) as f:
            self.assertEqual(json.load(f), {"env": {"CLAUDE_CODE_ENABLE_TELEMETRY": "1", "OTEL_METRICS_EXPORTER": "otlp"}})
        self.run_it("bin/sidetone", "mode-events", "off")
        with open(self.settings) as f:
            self.assertEqual(json.load(f)["env"]["CLAUDE_CODE_ENABLE_TELEMETRY"], "1")

    def at_a_terminal(self, *args, typed="", options=("--no-models", "--languages", "en")):
        """A whole install as a person at a terminal would run it, minus the downloads: `uv`
        and the Python it would have set up are stand-ins. Returns what the terminal showed."""
        for name in ("uv", os.path.join("..", "kokoro", "venv", "bin", "python")):
            if not os.path.exists(os.path.join(self.bin, name)):
                self.stand_in(name)
        ours, theirs = pty.openpty()
        process = subprocess.Popen([os.path.join(ROOT, "install.sh"), *options, *args],
                                   env=self.env, stdin=theirs, stdout=theirs, stderr=theirs, close_fds=True)
        os.close(theirs)
        os.write(ours, typed.encode())
        shown, until = b"", time.monotonic() + 60
        while time.monotonic() < until:
            if not select.select([ours], [], [], 0.2)[0]:
                if process.poll() is not None:
                    break
                continue
            try:
                piece = os.read(ours, 4096)
            except OSError:  # the other end is closed: the script is done
                break
            if not piece:
                break
            shown += piece
        os.close(ours)
        self.assertEqual(process.wait(timeout=10), 0, shown.decode(errors="replace"))
        return shown.decode(errors="replace")

    def test_every_question_comes_before_the_first_download(self):
        # It asked about the languages after setting up Python and fetching the voice (350 MB),
        # and about the graphics card after the speech model: someone who walked away came back
        # to a question, and the downloads after it not begun.
        self.vs_code()
        self.stand_in("uv", "#!/bin/sh\necho FETCHED by uv\n")
        self.stand_in("curl", '#!/bin/sh\necho FETCHED by curl\nwhile [ $# -gt 0 ]; do [ "$1" = -o ] && echo x > "$2"; shift; done\n')
        self.stand_in("nvidia-smi", "#!/bin/sh\necho Stand-in RTX\n")
        self.stand_in(os.path.join("..", "kokoro", "venv", "bin", "python"),  # no graphics libraries yet
                      '#!/bin/sh\ncase "$*" in *gpu_libraries*) echo 0 ;; *download_model*) echo FETCHED by python ;; esac\n')
        shown = self.at_a_terminal(typed="en\nn\nn\n", options=())
        first = shown.find("FETCHED")
        self.assertGreater(first, 0, shown)
        for question in ("Which languages", "Use the graphics card?", "Install the extension?"):
            self.assertIn(question, shown[:first], shown)
        self.assertIn("Done.", shown)

    def test_a_wrong_language_code_stops_the_install_before_anything_is_fetched(self):
        self.stand_in("uv", "#!/bin/sh\necho FETCHED by uv\n")
        done = self.run_it("install.sh", "--languages", "en,xx")
        self.assertEqual(done.returncode, 2, done.stdout)
        self.assertIn("xx", done.stderr)
        self.assertNotIn("FETCHED", done.stdout)
        self.assertFalse(os.path.exists(self.settings))

    def asked_of_code(self):
        if not os.path.exists(self.log):
            return []
        with open(self.log) as f:
            return [line.split()[0] for line in f.read().splitlines()]

    def hooks(self):
        with open(self.settings) as f:
            return json.load(f).get("hooks", {})

    # The hooks

    def test_every_hook_of_the_snippet_is_registered_and_taken_out_again(self):
        with open(os.path.join(ROOT, "hooks", "settings-snippet.json")) as f:
            snippet = json.load(f)["hooks"]
        wanted = {event: [hook["command"].replace("$HOME/personal/sidetone", ROOT)
                          for group in groups for hook in group["hooks"]] for event, groups in snippet.items()}
        for script in ("stop.sh", "listen.sh", "permission.sh", "report.sh --start"):
            self.assertTrue(any(c.endswith("/hooks/" + script) for cs in wanted.values() for c in cs), script)
        # bash itself, not the script's "#!/usr/bin/env bash": env is 1.2 ms of every hook where it is uutils'
        self.assertTrue(all(c.startswith("bash " + ROOT + "/hooks/") for cs in wanted.values() for c in cs), wanted)
        own = {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "/usr/bin/true"}]}],
               "SubagentStop": [{"hooks": [{"type": "command", "command": "/usr/bin/true"}]}]}
        os.makedirs(os.path.dirname(self.settings))
        with open(self.settings, "w") as f:
            json.dump({"model": "opus", "hooks": own}, f)

        done = self.run_it("install.sh", "--hooks-only")
        self.assertEqual(done.returncode, 0, done.stderr)
        registered = {event: [hook["command"] for group in groups for hook in group["hooks"]]
                      for event, groups in self.hooks().items()}
        for event, commands in wanted.items():
            self.assertEqual([c for c in registered[event] if c.startswith("bash " + ROOT)], commands, event)
            for command in commands:  # and each one is a script that is there and can be run
                self.assertTrue(os.access(command.split()[1], os.X_OK), command)
        for event in ("PreToolUse", "PostToolUse"):
            self.assertIn("bash " + os.path.join(ROOT, "hooks", "stop.sh"), registered[event])
        self.assertIn("/usr/bin/true", registered["PreToolUse"])

        again = self.run_it("install.sh", "--hooks-only")  # a second run adds nothing twice
        self.assertEqual(again.returncode, 0, again.stderr)
        self.assertEqual({event: [hook["command"] for group in groups for hook in group["hooks"]]
                          for event, groups in self.hooks().items()}, registered)

        gone = self.run_it("uninstall.sh")
        self.assertEqual(gone.returncode, 0, gone.stderr)
        with open(self.settings) as f:
            self.assertEqual(json.load(f), {"model": "opus", "hooks": own})

    def test_hooks_written_with_home_are_replaced_not_doubled(self):
        # The snippet as it is, pasted by hand: its commands start with "$HOME/...", as the
        # author's own settings do. uninstall.sh knew that form; install.sh did not, and added
        # every hook a second time beside it, so each one ran twice.
        checkout = os.path.join(self.tmp, "personal", "sidetone")
        shutil.copytree(ROOT, checkout, ignore=shutil.ignore_patterns(".git", "__pycache__", "tests", "docs", "assets"))
        with open(os.path.join(checkout, "hooks", "settings-snippet.json")) as f:
            snippet = json.load(f)
        os.makedirs(os.path.dirname(self.settings))
        with open(self.settings, "w") as f:
            json.dump({"model": "opus", **snippet}, f)
        done = subprocess.run([os.path.join(checkout, "install.sh"), "--hooks-only"], env=self.env,
                              stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)
        for event, groups in self.hooks().items():
            commands = [hook["command"] for group in groups for hook in group["hooks"]]
            wanted = [hook["command"].replace("$HOME", self.tmp) for group in snippet["hooks"][event] for hook in group["hooks"]]
            self.assertEqual(commands, wanted, event)

    def test_hooks_of_an_install_from_before_bash_was_written_in_front_are_replaced(self):
        # Until 2026-12-13 a command was the script alone ("$HOME/personal/sidetone/hooks/stop.sh"),
        # as the author's settings still have it.
        checkout = os.path.join(self.tmp, "personal", "sidetone")
        shutil.copytree(ROOT, checkout, ignore=shutil.ignore_patterns(".git", "__pycache__", "tests", "docs", "assets"))
        with open(os.path.join(checkout, "hooks", "settings-snippet.json")) as f:
            snippet = json.load(f)
        before = json.loads(json.dumps(snippet).replace('"bash $HOME/', '"$HOME/'))
        os.makedirs(os.path.dirname(self.settings))
        for old in (before, json.loads(json.dumps(before).replace("$HOME", self.tmp))):  # pasted by hand, or installed
            with open(self.settings, "w") as f:
                json.dump(old, f)
            done = subprocess.run([os.path.join(checkout, "install.sh"), "--hooks-only"], env=self.env,
                                  stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
            self.assertEqual(done.returncode, 0, done.stderr)
            for event, groups in self.hooks().items():
                commands = [hook["command"] for group in groups for hook in group["hooks"]]
                wanted = [hook["command"].replace("$HOME", self.tmp) for group in snippet["hooks"][event] for hook in group["hooks"]]
                self.assertEqual(commands, wanted, event)

    def test_a_checkout_in_a_folder_with_a_space_gets_hooks_the_shell_can_run(self):
        # Claude Code hands a hook's command to a shell. Written as it was, a path with a space
        # was two words to it ("/home/me/My: not found"), and no hook ran.
        checkout = os.path.join(self.tmp, "My Projects & it's (1)", "sidetone")
        for part in ("hooks", "bin"):
            shutil.copytree(os.path.join(ROOT, part), os.path.join(checkout, part))
        for script in ("install.sh", "uninstall.sh"):
            shutil.copy(os.path.join(ROOT, script), checkout)
        run = lambda script, *args: subprocess.run([os.path.join(checkout, script), *args], env=self.env,  # noqa: E731
                                                   stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
        done = run("install.sh", "--hooks-only")
        self.assertEqual(done.returncode, 0, done.stderr)
        commands = [hook["command"] for groups in self.hooks().values() for group in groups for hook in group["hooks"]]
        self.assertGreater(len(commands), 10)
        for command in commands:  # the second word, as a shell reads the command, is one of the checkout's scripts
            word = subprocess.run(["sh", "-c", f"set -- {command}\nprintf %s \"$2\""], cwd=self.tmp, capture_output=True, text=True).stdout
            self.assertEqual(os.path.dirname(word), os.path.join(checkout, "hooks"), command)
            self.assertTrue(os.access(word, os.X_OK), command)
        self.assertEqual(run("install.sh", "--hooks-only").returncode, 0)  # known as ours in that form too: not added twice
        self.assertEqual(len([hook for groups in self.hooks().values() for group in groups for hook in group["hooks"]]), len(commands))
        self.assertEqual(run("uninstall.sh").returncode, 0)
        self.assertEqual(self.hooks(), {})

    def test_a_private_settings_file_linked_from_elsewhere_stays_private_and_linked(self):
        # Written anew and moved into place, a settings file kept to its owner (it may hold
        # keys) became readable by everyone, and a link into a dotfiles folder a plain file.
        kept = os.path.join(self.tmp, "dotfiles", "claude.json")
        os.makedirs(os.path.dirname(kept))
        os.makedirs(os.path.dirname(self.settings))
        mine = {"env": {"MY_KEY": "secret"}}
        with open(kept, "w") as f:
            json.dump(mine, f)
        os.chmod(kept, 0o600)
        os.symlink(kept, self.settings)
        for script, *args in (("install.sh", "--hooks-only"), ("bin/sidetone", "mode-events", "on"),
                              ("bin/sidetone", "mode-events", "off"), ("uninstall.sh",)):
            done = self.run_it(script, *args)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertTrue(os.path.islink(self.settings), (script, args))
            self.assertEqual(os.stat(kept).st_mode & 0o777, 0o600, (script, args))
            if script == "install.sh":
                self.assertIn("Stop", self.hooks())
        with open(kept) as f:
            self.assertEqual(json.load(f), mine)

    def test_files_made_to_hold_the_secret_are_the_owners_alone(self):
        # With no settings.json or config.json yet, both were made as any file is, readable
        # by every user of the machine, and then given the secret the hub asks of telemetry.
        done = self.run_it("bin/sidetone", "mode-events", "on")
        self.assertEqual(done.returncode, 0, done.stderr)
        for made in (self.settings, os.path.join(self.tmp, "cfg", "sidetone", "config.json")):
            self.assertEqual(os.stat(made).st_mode & 0o777, 0o600, made)

    def test_a_settings_file_that_may_not_be_written_is_left_as_it_is_with_nothing_beside_it(self):
        os.makedirs(os.path.dirname(self.settings))
        with open(self.settings, "w") as f:
            f.write('{"model": "opus"}')
        os.chmod(self.settings, 0o444)
        if os.access(self.settings, os.W_OK):
            self.skipTest("this user may write anything")
        done = self.run_it("install.sh", "--hooks-only")
        self.assertNotEqual(done.returncode, 0)
        with open(self.settings) as f:
            self.assertEqual(f.read(), '{"model": "opus"}')
        self.assertEqual([name for name in os.listdir(os.path.dirname(self.settings)) if name.endswith(".tmp")], [])

    def test_a_settings_file_that_may_not_be_written_is_named_in_a_plain_sentence(self):
        # The shell's own words were all it said: "settings-lib.sh: line 16:
        # .../settings.json.tmp: Permission denied", about a file the person never made.
        self.read_only(self.settings, '{"model": "opus"}')
        for command in (("install.sh", "--hooks-only"), ("uninstall.sh", "--keep-vscode"), ("bin/sidetone", "mode-events", "on")):
            done = self.run_it(*command)
            self.assertNotEqual(done.returncode, 0, command)
            self.assertEqual(done.stderr, f"Could not change {self.settings}: it, or the folder it is in, may not be written."
                                          " It is left as it was.\n", command)
        os.chmod(self.settings, 0o644)  # its folder, then: not even a backup can be made beside it
        os.chmod(os.path.dirname(self.settings), 0o555)
        self.addCleanup(os.chmod, os.path.dirname(self.settings), 0o755)
        done = self.run_it("install.sh", "--hooks-only")
        self.assertNotEqual(done.returncode, 0)
        self.assertEqual(done.stderr, f"Could not make a backup of {self.settings}: the folder it is in may not be written."
                                      " Nothing was changed.\n")

    def read_only(self, path, text="{}"):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)
        os.chmod(path, 0o444)
        if os.access(path, os.W_OK):
            self.skipTest("this user may write anything")

    def test_mode_events_does_not_say_on_when_the_secret_could_not_be_kept(self):
        # The failed write of config.json was not looked at: settings.json got a secret the
        # hub does not have, which refuses every post, and the command said "On".
        os.makedirs(os.path.dirname(self.settings))
        with open(self.settings, "w") as f:
            f.write('{"model": "opus"}')
        self.read_only(os.path.join(self.tmp, "cfg", "sidetone", "config.json"))
        done = self.run_it("bin/sidetone", "mode-events", "on")
        self.assertNotEqual(done.returncode, 0)
        self.assertNotIn("On", done.stdout)
        with open(self.settings) as f:
            self.assertEqual(f.read(), '{"model": "opus"}')
        self.assertEqual(os.listdir(os.path.dirname(self.settings)), ["settings.json"])

    def test_nor_on_or_off_when_settings_json_could_not_be_written(self):
        self.read_only(self.settings, '{"model": "opus"}')
        done = self.run_it("bin/sidetone", "mode-events", "on")
        self.assertNotEqual(done.returncode, 0)
        self.assertNotIn("On", done.stdout)
        os.chmod(self.settings, 0o644)
        self.assertEqual(self.run_it("bin/sidetone", "mode-events", "on").returncode, 0)
        os.chmod(self.settings, 0o444)
        done = self.run_it("bin/sidetone", "mode-events", "off")
        self.assertNotEqual(done.returncode, 0)
        self.assertNotIn("Off", done.stdout)
        with open(os.path.join(self.tmp, "cfg", "sidetone", "config.json")) as f:
            self.assertIn("mode_events_token", json.load(f), "still on: the hub must go on taking it")

    def test_an_install_that_cannot_turn_mode_events_on_is_whole_all_the_same(self):
        # It was turned on in the middle: when that was refused, the script ended there, with
        # the hooks registered and the command not on the PATH.
        os.makedirs(os.path.dirname(self.settings))
        with open(self.settings, "w") as f:
            json.dump({"env": {"OTEL_LOGS_EXPORTER": "otlp"}}, f)
        self.env["PATH"] = os.pathsep.join(d for d in self.env["PATH"].split(os.pathsep)
                                           if not os.path.exists(os.path.join(d, "sidetone")))
        done = self.run_it("install.sh", "--hooks-only", "--mode-events")
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("goes somewhere else", done.stderr)
        self.assertNotIn("Done.", done.stdout)
        self.assertTrue(os.path.islink(os.path.join(self.tmp, ".local", "bin", "sidetone")), done.stdout)

    def test_two_backups_in_the_same_second_are_both_kept(self):
        # install.sh --mode-events makes two within a moment. Named by the second alone, the
        # later one took the place of the earlier, and the settings as they were were gone.
        self.stand_in("date", "#!/bin/sh\necho 20260101-000000\n")
        os.makedirs(os.path.dirname(self.settings))
        with open(self.settings, "w") as f:
            json.dump({"model": "opus"}, f)
        done = self.run_it("install.sh", "--hooks-only", "--mode-events")
        self.assertEqual(done.returncode, 0, done.stderr)
        kept = []
        for name in sorted(os.listdir(os.path.dirname(self.settings))):
            if ".bak-sidetone-" in name:
                with open(os.path.join(os.path.dirname(self.settings), name)) as f:
                    kept.append(sorted(json.load(f)))
        self.assertEqual(kept, [["model"], ["hooks", "model"]])

    def test_with_only_our_hooks_nothing_of_them_is_left(self):
        self.assertEqual(self.run_it("install.sh", "--hooks-only").returncode, 0)
        with open(os.path.join(ROOT, "hooks", "settings-snippet.json")) as f:
            self.assertEqual(sorted(self.hooks()), sorted(json.load(f)["hooks"]))
        self.assertEqual(self.run_it("uninstall.sh").returncode, 0)
        with open(self.settings) as f:
            self.assertEqual(json.load(f), {})
        for name in ("sidetone", "st"):
            self.assertFalse(os.path.lexists(os.path.join(self.tmp, ".local", "bin", name)))

    # The VS Code extension

    def test_the_option_installs_the_extension(self):
        self.vs_code()
        done = self.run_it("install.sh", "--hooks-only", "--vscode")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.asked_of_code(), ["--install-extension"])
        with zipfile.ZipFile(self.log + ".vsix") as packed:  # what VS Code was handed is the extension
            self.assertIn("extension/extension.js", packed.namelist())
            self.assertEqual(json.loads(packed.read("extension/package.json"))["name"], "sidetone")

    def test_with_nobody_to_ask_vs_code_is_left_alone(self):
        self.vs_code()
        done = self.run_it("install.sh", "--hooks-only")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.asked_of_code(), [])
        self.assertNotIn("extension", done.stdout)

    def test_a_whole_install_with_nobody_to_ask_leaves_vs_code_alone_too(self):
        self.vs_code()
        self.stand_in("uv")
        self.stand_in(os.path.join("..", "kokoro", "venv", "bin", "python"))
        done = self.run_it("install.sh", "--no-models", "--languages", "en")  # from a script: no terminal
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("Python environment", done.stdout)
        self.assertEqual(self.asked_of_code(), [])

    def test_the_option_without_vs_code_only_says_so(self):
        done = self.run_it("install.sh", "--hooks-only", "--vscode")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("no 'code' command", done.stdout)
        self.assertIn("Done.", done.stdout)

    def test_an_extension_that_will_not_install_does_not_stop_the_install(self):
        self.vs_code()
        self.env["CODE_FAILS"] = "1"
        done = self.run_it("install.sh", "--hooks-only", "--vscode")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("could not be installed", done.stdout)
        self.assertIn("Stop", self.hooks())
        self.assertIn("Done.", done.stdout)

    def test_a_person_at_a_terminal_is_asked_and_enter_means_yes(self):
        self.vs_code()
        shown = self.at_a_terminal(typed="\n")
        self.assertIn("Install the extension?", shown)
        self.assertIn("which terminal you are in", shown)  # one line on what it is for
        self.assertIn("stop a session at once", shown)
        self.assertEqual(self.asked_of_code(), ["--list-extensions", "--install-extension"])
        self.assertIn("Done.", shown)

    def test_a_no_at_the_terminal_installs_nothing(self):
        self.vs_code()
        shown = self.at_a_terminal(typed="n\n")
        self.assertIn("Install the extension?", shown)
        self.assertIn("sidetone vscode install", shown)  # how to get it later
        self.assertEqual(self.asked_of_code(), ["--list-extensions"])

    def test_an_answer_given_ahead_is_not_asked_for(self):
        self.vs_code()
        self.assertNotIn("Install the extension?", self.at_a_terminal("--no-vscode"))
        self.assertEqual(self.asked_of_code(), [])
        self.assertNotIn("Install the extension?", self.at_a_terminal("--vscode"))
        self.assertEqual(self.asked_of_code(), ["--install-extension"])

    def test_an_extension_already_there_is_brought_up_to_date_without_asking(self):
        self.vs_code(installed=True)
        shown = self.at_a_terminal()
        self.assertNotIn("Install the extension?", shown)
        self.assertEqual(self.asked_of_code(), ["--list-extensions", "--install-extension"])

    def test_without_vs_code_nothing_is_asked(self):
        shown = self.at_a_terminal()
        self.assertNotIn("extension", shown)
        self.assertIn("Done.", shown)

    def test_uninstalling_takes_the_extension_out_again(self):
        self.vs_code()
        self.assertEqual(self.run_it("install.sh", "--hooks-only", "--vscode").returncode, 0)
        self.assertTrue(os.path.exists(self.log + ".installed"))
        gone = self.run_it("uninstall.sh")
        self.assertEqual(gone.returncode, 0, gone.stderr)
        self.assertIn("VS Code extension removed", gone.stdout)
        self.assertFalse(os.path.exists(self.log + ".installed"))
        self.assertEqual(self.asked_of_code()[1:], ["--list-extensions", "--uninstall-extension"])

    def test_uninstalling_can_leave_the_extension(self):
        self.vs_code(installed=True)
        self.assertEqual(self.run_it("install.sh", "--hooks-only").returncode, 0)
        gone = self.run_it("uninstall.sh", "--keep-vscode")
        self.assertEqual(gone.returncode, 0, gone.stderr)
        self.assertEqual(self.asked_of_code(), [])
        self.assertEqual(self.hooks(), {})

    def test_uninstalling_does_not_remove_an_extension_that_is_not_there(self):
        self.vs_code()
        self.assertEqual(self.run_it("install.sh", "--hooks-only").returncode, 0)
        gone = self.run_it("uninstall.sh")
        self.assertEqual(gone.returncode, 0, gone.stderr)
        self.assertEqual(self.asked_of_code(), ["--list-extensions"])
        self.assertNotIn("extension", gone.stdout)

    def test_an_unknown_option_to_uninstall_changes_nothing(self):
        self.assertEqual(self.run_it("install.sh", "--hooks-only").returncode, 0)
        gone = self.run_it("uninstall.sh", "--everything")
        self.assertEqual(gone.returncode, 2)
        self.assertIn("Stop", self.hooks())


if __name__ == "__main__":
    unittest.main()
