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
from test_hub import FakeOverlay, HubCase, ask, ev, tag  # noqa: E402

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


if __name__ == "__main__":
    unittest.main()
