"""A prompt that is open says so: "needs you" for as long as Claude Code's own file says a
permission prompt waits, and its line said at once unless you are at its terminal.

Run: ~/.local/share/kokoro/venv/bin/python -I -m unittest discover -s tests
"""
import json
import os
import sys
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "hub"))
sys.path.insert(0, os.path.join(ROOT, "tests"))
import base  # noqa: E402
import hub as hub_module  # noqa: E402
from hub import serve  # noqa: E402
from test_hub import FakeOverlay, HubCase, ask, ask_question, ev, question, tag  # noqa: E402

AGENT = {"agent_id": "a1", "agent_type": "general-purpose"}


class PromptCase(HubCase):
    def make(self, **kw):
        hub = super().make(**kw)
        hub.overlay = self.overlay = FakeOverlay()
        for name in ("MIN_SHOWN", "PROMPT_LAG"):
            self.addCleanup(setattr, base, name, getattr(base, name))
        base.MIN_SHOWN = base.PROMPT_LAG = 0
        return hub

    def record(self, status, sid="s1", **more):
        """Claude Code's own file for the session, as it stands now."""
        os.makedirs(self.cfg.sessions_dir, exist_ok=True)
        with open(os.path.join(self.cfg.sessions_dir, f"{os.getpid()}.json"), "w") as f:
            json.dump({"pid": os.getpid(), "sessionId": sid, "status": status, "statusUpdatedAt": time.time() * 1000, **more}, f)
        self.hub.reconcile()

    def prompt_open(self):
        self.record("waiting", waitingFor="permission prompt")

    def light(self):
        return self.session()["state"]


class AnAgentsPromptThatStaysOpen(PromptCase):
    """What the lab showed on 2026-12-07 (Claude Code 2.1.337): a background agent asks, the
    hub holds its request for `permission_grace` and lets go, and only then is the prompt on
    screen. Nothing the hub held said so any more, and each later event of the session wiped
    "needs you": the prompt sat open for almost five minutes under "done"."""

    def agent_asks_and_the_hub_lets_go(self, lag=0):
        hub = self.make()
        base.PROMPT_LAG = lag
        hub.on_event(ev("UserPromptSubmit", prompt="start an agent"))
        hub.on_event(ev("Stop", last_assistant_message=tag("An agent is on it.")))
        self.record("busy")  # the agent runs; the hub holds its request, so no prompt is on screen yet
        req = hub.request_permission(ask(**AGENT))
        self.assertEqual(self.light(), "needs_you")
        hub.let_go(req)
        return hub

    def test_the_five_minutes_under_done(self):
        hub = self.agent_asks_and_the_hub_lets_go()
        self.prompt_open()
        hub.on_event(ev("Notification", notification_type="permission_prompt"))
        hub.on_event(ev("UserPromptSubmit", prompt="how far are you?"))  # you speak to the session meanwhile
        self.assertEqual(self.light(), "needs_you")
        hub.on_event(ev("Stop", last_assistant_message=tag("Still waiting for you.")))
        self.assertEqual(self.light(), "needs_you")  # was "done", until the prompt was answered
        self.prompt_open()  # a second later, a minute later: the file says the same
        self.assertEqual((self.light(), self.session()["note"]), ("needs_you", "needs your input"))

    def another_session_speaks(self):
        hub = self.make(duration=0.3, label="never", ask_at_once="always")
        hub.on_event(ev("UserPromptSubmit", prompt="go"))
        hub.on_display(ev("MessageDisplay", sid="other", cwd="/w/other", delta=tag("A long line.")))
        time.sleep(0.05)
        return hub

    def test_its_ask_still_waiting_behind_another_line_is_not_said_once_it_was_answered(self):
        hub = self.another_session_speaks()
        hub.let_go(hub.request_permission(ask(**AGENT)))  # said at once: it waits behind the other's line
        self.prompt_open()
        self.record("busy")  # "Yes" in the terminal
        self.assertEqual(self.spoken(), ["A long line."])

    def test_an_ask_still_waiting_is_not_said_once_escape_left_its_prompt(self):
        hub = self.another_session_speaks()
        hub.on_event(ev("Notification", notification_type="permission_prompt"))  # a prompt the hub holds no request for
        hub.sessions.by_id["s1"].updated -= 10
        self.record("idle", statusUpdatedAt=(time.time() - 10) * 1000)
        self.assertEqual((self.light(), self.session()["note"]), ("idle", "interrupted"))
        self.assertEqual(self.spoken(), ["A long line."])

    def test_it_ends_when_the_file_no_longer_says_so(self):
        hub = self.agent_asks_and_the_hub_lets_go()
        self.prompt_open()
        hub.on_event(ev("Stop", last_assistant_message=tag("Still waiting for you.")))
        self.record("busy")  # "Yes" in the terminal: the agent's command runs
        self.assertEqual((self.light(), self.session()["note"]), ("working", ""))

    def test_no_moment_of_working_as_the_hub_lets_go(self):
        """The file says `waiting` only once the hook has returned: read in between, it still
        says `busy`, and the light went to "working" for a second at every such prompt."""
        self.agent_asks_and_the_hub_lets_go(lag=30)
        self.assertEqual(self.light(), "needs_you")
        self.record("busy")
        self.assertEqual(self.light(), "needs_you")

    def test_a_file_that_never_says_so_leaves_it_as_it_was(self):
        """Claude Code before 2.1.332 said only `busy` and `idle`."""
        self.agent_asks_and_the_hub_lets_go()
        self.record("busy")
        self.assertEqual(self.light(), "working")

    def test_words_for_the_session_do_not_wait_for_the_agents_prompt(self):
        hub = self.agent_asks_and_the_hub_lets_go()
        self.prompt_open()
        with hub.lock:
            s = hub.sessions.by_id["s1"]
            self.assertFalse(hub._in_turn(s))  # at its prompt: the asking is its agent's
        hub.on_event(ev("UserPromptSubmit", prompt="how far are you?"))
        with hub.lock:
            self.assertTrue(hub._in_turn(s))  # in a turn of its own now, the prompt still open
        hub.on_event(ev("Stop", last_assistant_message=tag("Still waiting.")))
        with hub.lock:
            self.assertFalse(hub._in_turn(s))

    def test_a_step_of_another_agent_does_not_hide_it(self):
        hub = self.agent_asks_and_the_hub_lets_go()
        self.prompt_open()
        hub.on_event(ev("PreToolUse", tool_name="Grep", tool_input={"pattern": "x"}, agent_id="a2", agent_type="Explore"))
        hub.on_event(ev("PostToolUse", tool_name="Grep", tool_input={"pattern": "x"}, agent_id="a2", agent_type="Explore"))
        self.assertEqual(self.light(), "needs_you")

    def test_the_session_that_ends_takes_it_along(self):
        hub = self.agent_asks_and_the_hub_lets_go()
        self.prompt_open()
        hub.on_event(ev("SessionEnd", reason="other"))
        self.assertEqual((hub._prompt_open, hub._file_from), (set(), {}))


class TheSessionsOwnPrompt(PromptCase):
    """The same file says `waiting` for a prompt of the session itself. The hub holds that
    request and knows when it answers it: the file, read a moment too early, must not bring
    "needs you" back."""

    def test_answered_with_the_key_it_does_not_come_back(self):
        hub = self.make()
        hub.on_event(ev("UserPromptSubmit"))
        hub.request_permission(ask())
        self.prompt_open()
        base.PROMPT_LAG = 30
        self.assertTrue(hub.decide("allow"))
        self.assertEqual(self.light(), "working")
        self.prompt_open()  # read before Claude Code has written that the prompt is shut
        hub.on_event(ev("PostToolUse", tool_name="Bash", tool_input={"command": "npm test", "description": "Run tests"}))
        self.assertEqual(self.light(), "working")

    def test_a_second_prompt_behind_the_answered_one_shows_once_the_file_is_believed_again(self):
        hub = self.make()
        hub.on_event(ev("UserPromptSubmit"))
        hub.request_permission(ask())
        self.prompt_open()
        self.assertTrue(hub.decide("allow"))
        self.prompt_open()  # still open after the lag: another prompt, one the hub does not hold
        self.assertEqual(self.light(), "needs_you")

    def test_let_go_while_the_file_says_it_is_open_it_stays(self):
        """No notice within `permission_grace` was taken for "answered in the terminal"."""
        hub = self.make()
        hub.on_event(ev("UserPromptSubmit"))
        req = hub.request_permission(ask())
        self.prompt_open()
        hub.let_go(req)
        self.assertEqual(self.light(), "needs_you")

    def test_let_go_once_answered_in_the_terminal_it_works_on(self):
        hub = self.make()
        hub.on_event(ev("UserPromptSubmit"))
        req = hub.request_permission(ask())
        self.prompt_open()
        self.record("busy")
        self.assertEqual(self.light(), "needs_you")  # the hub still holds it: its word, not the file's
        hub.let_go(req)
        self.assertEqual(self.light(), "working")

    def test_a_picker_or_the_question_before_exiting_is_not_a_prompt(self):
        hub = self.make()
        hub.on_event(ev("UserPromptSubmit"))
        hub.on_event(ev("Stop", last_assistant_message=tag("Done.")))
        self.record("waiting", waitingFor="dialog open")
        self.assertEqual(self.light(), "done")

    def test_a_hub_started_with_a_prompt_open_shows_it(self):
        hub = self.make()
        hub.on_event(ev("SessionStart", source="resume"))
        self.prompt_open()
        self.assertEqual((self.light(), self.session()["note"]), ("needs_you", "needs your input"))
        self.assertEqual(self.spoken(), [])  # Claude Code's notice says it, or the request did


PERMISSION = "Permission needed: Run tests"
NOTICE = ev("Notification", notification_type="permission_prompt")


class SaidAtOnce(PromptCase):
    """What a session asks waited for Claude Code's own notice, about six seconds, so as not
    to nag someone answering in the terminal. Of the author's 87 prompts 17 were answered
    there. Now it is said the moment it comes up, unless you are at its terminal: the one in
    front in an editor's window that has the keyboard."""

    def make(self, **kw):
        hub = super().make(label="never", **kw)
        self.addCleanup(setattr, hub_module.terminal_mod, "tty_of", hub_module.terminal_mod.tty_of)
        hub_module.terminal_mod.tty_of = lambda pid: {4001: "/dev/pts/41", 4002: "/dev/pts/42"}.get(pid, "")
        hub.on_event(ev("SessionStart"))
        hub.sessions.by_id["s1"].tty = "/dev/pts/41"
        return hub

    def editor(self, front, pids=(4001, 4002)):
        """The editor's window asks the hub again, as it does every half minute, and says
        which of its terminals you are at (0: none, its window has not got the keyboard)."""
        self.hub.editor_sees(self.hub.editor_waits(list(pids)).ttys, front)

    def asked(self, request=None):
        """What is said as the session asks, and then all that is said once Claude Code's notice has come too."""
        self.hub.request_permission(request or ask())
        at_once = self.spoken()
        self.hub.on_event(NOTICE)
        return at_once, self.spoken()

    def test_in_another_program_it_is_said_at_once_and_not_again(self):
        self.make()
        self.editor(front=0)
        self.assertEqual(self.asked(), ([PERMISSION], [PERMISSION]))
        self.assertTrue(self.hub.requests[0].confirmed)  # the notice still says it waits: held on

    def test_at_its_terminal_it_waits_for_claude_codes_notice(self):
        self.make()
        self.editor(front=4001)
        self.assertEqual(self.asked(), ([], [PERMISSION]))

    def test_at_another_terminal_of_the_editor_it_is_said_at_once(self):
        self.make()
        self.editor(front=4002)
        self.assertEqual(self.asked(), ([PERMISSION], [PERMISSION]))

    def test_the_window_loses_the_keyboard(self):
        hub = self.make()
        self.editor(front=4001)
        hub.at_terminal(4001, False)
        self.assertEqual(self.asked()[0], [PERMISSION])

    def test_the_window_gets_the_keyboard_back(self):
        hub = self.make()
        self.editor(front=0)
        hub.at_terminal(4001, True)
        self.assertEqual(self.asked()[0], [])

    def test_you_go_to_another_terminal_in_the_window(self):
        hub = self.make()
        self.editor(front=4001)
        hub.at_terminal(4002, True)
        self.assertEqual(self.asked()[0], [PERMISSION])

    def test_two_windows_whichever_report_comes_first(self):
        """The window you leave and the one you go to report each on its own."""
        for first in ("away", "front"):
            with self.subTest(first=first):
                hub = self.make()
                self.editor(front=4001, pids=[4001])
                self.editor(front=0, pids=[4002])
                for step in (("away", "front") if first == "away" else ("front", "away")):
                    hub.at_terminal(*((4001, False) if step == "away" else (4002, True)))
                self.assertEqual(self.asked()[0], [PERMISSION])

    def test_the_keyboard_goes_to_a_window_with_an_older_extension(self):
        """That window says which terminal it has in front; the one you left says it lost the
        keyboard only after, or its word is lost."""
        hub = self.make()
        self.editor(front=4001, pids=[4001])
        hub.editor_waits([4002])
        hub.at_terminal(4002, True)
        self.assertEqual(self.asked()[0], [PERMISSION])

    def test_an_extension_from_before_this_waits_as_before(self):
        """It says which terminal came to the front and never that its window lost the
        keyboard, so the hub cannot tell where you are."""
        hub = self.make()
        hub.editor_waits([4001, 4002])
        hub.at_terminal(4002, True)
        self.assertEqual(self.asked(), ([], [PERMISSION]))

    def test_a_terminal_no_editor_has_waits_as_before(self):
        hub = self.make()
        self.editor(front=0)
        hub.sessions.by_id["s1"].tty = "/dev/pts/7"  # a terminal program of its own, tmux
        self.assertEqual(self.asked(), ([], [PERMISSION]))

    def test_an_editor_not_heard_of_for_a_while_is_not_believed(self):
        """Its window closed with the keyboard elsewhere; the terminal's number is handed out
        again, to a terminal no editor has."""
        hub = self.make()
        self.editor(front=0)
        hub._at_terminal = {tty: (there, told - base.EDITOR_SEEN - 1) for tty, (there, told) in hub._at_terminal.items()}
        self.assertEqual(self.asked(), ([], [PERMISSION]))

    def test_always_and_never_are_choices(self):
        self.make(ask_at_once="always")
        self.editor(front=4001)
        self.assertEqual(self.asked(), ([PERMISSION], [PERMISSION]))
        self.make(ask_at_once="never")
        self.editor(front=0)
        self.assertEqual(self.asked(), ([], [PERMISSION]))

    def test_a_question_the_keys_answer(self):
        self.make()
        self.editor(front=0)
        said = "Question: Which color? One: Red. Two: Blue."
        self.assertEqual(self.asked(ask_question(question("Which color?", "Red", "Blue"))), ([said], [said]))

    def test_a_question_the_keys_cannot_answer_and_a_plan(self):
        for request, said in ((ask_question(question("Which color?", "Red")), "Question: Which color?"),
                              (ev("PermissionRequest", tool_name="ExitPlanMode", tool_input={"plan": "# Plan: Tidy up\n\nSteps."}),
                               "My plan is ready: Tidy up. Say yes to approve it, or tell me what to change.")):
            with self.subTest(said=said):
                self.make()
                self.editor(front=0)
                self.assertEqual(self.asked(request), ([said], [said]))

    def test_the_next_one_is_said_too(self):
        hub = self.make()
        self.editor(front=0)
        self.asked(ask_question(question("Which color?", "Red")))
        hub.on_event(ev("PostToolUse", tool_name="AskUserQuestion", tool_input={}))  # answered in the terminal
        self.assertEqual(self.asked(ask_question(question("Which size?", "Big")))[1], ["Question: Which color?", "Question: Which size?"])

    def test_an_agents_request_is_said_once_though_its_notice_comes_after_the_hub_let_go(self):
        hub = self.make(unspoken_end="off")  # its turn's end without a line is not what this is about
        self.editor(front=0)
        hub.on_event(ev("UserPromptSubmit"))
        hub.on_event(ev("Stop", last_assistant_message=""))
        req = hub.request_permission(ask(**AGENT))
        hub.let_go(req)
        self.prompt_open()
        hub.on_event(NOTICE)  # fifteen seconds after it asked: no request of the hub's is left to name
        self.assertEqual(self.spoken(), [PERMISSION])
        self.assertEqual(self.light(), "needs_you")

    def test_an_agents_request_is_said_once_though_others_step_before_its_notice(self):
        hub = self.make()
        self.editor(front=0)
        hub.on_event(ev("UserPromptSubmit"))
        hub.let_go(hub.request_permission(ask(**AGENT)))
        self.prompt_open()
        self.assertEqual(self.spoken(), [PERMISSION])
        hub.on_event(ev("PostToolUse", tool_name="Read", agent_id="a2"))  # another agent of the session
        hub.on_event(ev("PostToolUse", tool_name="Read"))  # the session itself, still in its turn
        hub.on_event(NOTICE)
        self.assertEqual(self.spoken(), [PERMISSION])
        hub.on_event(ev("PostToolUse", tool_name="Bash", **AGENT))  # answered in the terminal: the agent's tool ran
        hub.on_event(NOTICE)  # of another prompt
        self.assertEqual(self.spoken(), [PERMISSION, "I need your input"])

    def test_a_notice_is_said_once_the_agent_whose_prompt_was_said_has_ended(self):
        """Refused in the terminal before Claude Code's notice of it, the agent ends without
        another step: the next notice is of something else."""
        hub = self.make()
        self.editor(front=0)
        hub.on_event(ev("UserPromptSubmit"))
        hub.on_event(ev("SubagentStart", **AGENT))
        hub.let_go(hub.request_permission(ask(**AGENT)))
        self.prompt_open()
        self.assertEqual(self.spoken(), [PERMISSION])  # said before the notice's line can take its place in the queue
        self.record("busy")
        hub.on_event(ev("SubagentStop", **AGENT))
        hub.on_event(NOTICE)
        self.assertEqual(self.spoken(), [PERMISSION, "I need your input"])

    def test_a_question_the_keys_cannot_answer_keeps_its_words_through_an_agents_step(self):
        for front, at_once in ((0, True), (4001, False)):
            with self.subTest(at_once=at_once):
                self.make()
                self.editor(front=front)
                self.hub.request_permission(ask_question(question("Which color?", "Red")))
                self.assertEqual(self.spoken(), ["Question: Which color?"] * at_once)
                self.hub.on_event(ev("PostToolUse", tool_name="Read", agent_id="a2"))
                self.hub.on_event(NOTICE)
                self.assertEqual(self.spoken(), ["Question: Which color?"])

    def test_an_agents_second_request_is_said_at_its_notice_when_the_first_was_refused(self):
        """Refused in the terminal, nothing reports it; the agent asks for something else, with
        you at the terminal now, so that one waits for the notice, and must not be taken for said."""
        hub = self.make()
        self.editor(front=0)
        hub.let_go(hub.request_permission(ask(**AGENT)))
        self.assertEqual(self.spoken(), [PERMISSION])  # said to its end: a line still waiting gives way to the session's next
        self.editor(front=4001)
        hub.let_go(hub.request_permission(ask(description="Push", command="git push", **AGENT)))
        hub.on_event(NOTICE)
        self.assertEqual(self.spoken(), [PERMISSION, "I need your input"])

    def test_a_notice_that_follows_another_is_said_as_before(self):
        """Only the notice of what was said as it asked is kept quiet, not the next dialog's."""
        hub = self.make()
        self.editor(front=0)
        self.asked(ask_question(question("Which color?", "Red")))  # said at once; its notice is in `asked`
        hub.on_event(ev("Notification", notification_type="elicitation_dialog"))
        self.assertEqual(self.spoken(), ["Question: Which color?", "I need your input"])

    def test_with_the_voice_off_it_is_shown_at_once(self):
        hub = self.make()
        self.editor(front=0)
        open(self.cfg.mute_file, "a").close()
        self.assertEqual(self.asked(), ([], []))
        self.assertEqual([m["text"] for m in self.overlay.of("flash")], [PERMISSION])


class TheNameWhenAsking(PromptCase):
    """By ear nothing said which session asks: "sidetone 6" and "sidetone 7" share a folder
    and the author cannot tell thirteen voices apart. What needs an answer starts with the
    session's title; its other lines stay as they are."""

    def make(self, **kw):
        hub = super().make(ask_name=True, ask_at_once="never", **kw)
        hub.on_event(ev("UserPromptSubmit"))
        hub.on_event(ev("Stop", last_assistant_message='<speak title="Night review decisions">Ready.</speak>'))
        self.assertEqual(self.spoken(), ["Ready."])  # an ordinary line: no name
        self.engine.spoken.clear()
        return hub

    def test_a_permission_a_question_and_a_plan_start_with_the_title(self):
        for request, said in ((ask(), PERMISSION), (ask_question(question("Which color?", "Red", "Blue")), "Question: Which color? One: Red. Two: Blue."),
                              (ask_question(question("Which color?", "Red")), "Question: Which color?")):
            with self.subTest(said=said):
                hub = self.make()
                hub.request_permission(request)
                hub.on_event(NOTICE)
                self.assertEqual(self.spoken(), [f"Night review decisions. {said}"])

    def test_with_nothing_more_to_say_the_name_is_the_line(self):
        hub = self.make()
        hub.on_event(NOTICE)
        self.assertEqual(self.spoken(), ["Night review decisions needs you"])

    def test_without_a_title_it_is_the_name(self):
        hub = super().make(ask_name=True, label="never")
        hub.on_event(ev("Notification", sid="b", cwd="/work/api-server", notification_type="permission_prompt"))
        self.assertEqual(self.spoken(), ["api server needs you"])

    def test_a_title_its_english_voice_cannot_read_gives_way_to_the_name(self):
        hub = self.make()
        hub.on_event(ev("Stop", last_assistant_message='<speak title="\u767b\u5f55\u9875\u9762\u91cd\u8bbe\u8ba1" lang="zh">\u597d\u4e86\u3002</speak>'))
        self.spoken()
        self.engine.spoken.clear()
        hub.request_permission(ask())
        hub.on_event(NOTICE)
        self.assertEqual(self.spoken(), [f"alpha. {PERMISSION}"])

    def test_the_folders_name_is_not_said_as_well(self):
        hub = self.make()
        hub.cfg.label = "always"
        hub.request_permission(ask())
        hub.on_event(NOTICE)
        self.assertEqual(self.spoken(), [f"Night review decisions. {PERMISSION}"])

    def test_the_question_after_one_you_answered_has_no_name(self):
        hub = self.make()
        hub.request_permission(ask_question(question("Which color?", "Red", "Blue"), question("Which size?", "Big", "Small")))
        self.assertTrue(hub.choose(1))
        self.assertEqual(self.spoken(), ["Next. Question 2 of 2: Which size? One: Big. Two: Small."])

    def test_off_it_is_as_before(self):
        hub = self.make()
        hub.cfg.ask_name = False
        hub.request_permission(ask())
        hub.on_event(NOTICE)
        hub.on_event(ev("Notification", sid="b", cwd="/w/b", notification_type="permission_prompt"))
        self.assertEqual(self.spoken(), [PERMISSION, "I need your input"])


class TheEditorSaysWhereYouAre(PromptCase):
    """The same over the hub's socket, as the extension sends it."""

    def test_away_and_front_reach_the_hub(self):
        import http.client
        import socket
        import threading
        hub = self.make(label="never")
        self.addCleanup(setattr, hub_module.terminal_mod, "tty_of", hub_module.terminal_mod.tty_of)
        hub_module.terminal_mod.tty_of = lambda pid: {4001: "/dev/pts/41"}.get(pid, "")
        hub.on_event(ev("SessionStart"))
        hub.sessions.by_id["s1"].tty = "/dev/pts/41"
        sock = os.path.join(self.tmp, "hub.sock")
        server = serve(hub, sock)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)

        def post(path, body, wait=True):
            conn = http.client.HTTPConnection("localhost")
            conn.sock = socket.socket(socket.AF_UNIX)
            conn.sock.connect(sock)
            conn.request("POST", path, json.dumps(body), {"Content-Type": "application/json"})
            self.addCleanup(conn.close)
            return json.loads(conn.getresponse().read() or b"null") if wait else None

        post("/editor", {"terminals": [4001], "can": [], "front": 4001}, wait=False)  # held by the hub
        deadline = time.monotonic() + 5
        while not hub._at_terminal and time.monotonic() < deadline:
            time.sleep(0.01)
        self.assertEqual({tty: there for tty, (there, _) in hub._at_terminal.items()}, {"/dev/pts/41": True})
        post("/terminal", {"away": 4001})
        self.assertFalse(hub._at_terminal["/dev/pts/41"][0])
        post("/terminal", {"front": 4001, "why": "window"})
        self.assertTrue(hub._at_terminal["/dev/pts/41"][0])
        self.assertEqual(post("/terminal", {"away": "x"}), {"error": "away is a process id"})


if __name__ == "__main__":
    unittest.main()
