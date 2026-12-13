#!/usr/bin/env python3
"""sidetone hub: the one local process every Claude Code hook reports to.

It keeps the voice loaded, speaks sessions one at a time, and tracks what each session is
doing. It listens on a Unix socket only, so nothing outside this user account can make it
speak. The client side is hooks/lib.sh.
"""
from __future__ import annotations

import fcntl
import json
import os
import re
import signal
import sys
import threading
import time
import traceback
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # run with -I, so add our own dir
import collections  # noqa: E402

import characters  # noqa: E402
import claude_sessions  # noqa: E402
import clone  # noqa: E402
import language  # noqa: E402
import overlay as overlay_mod  # noqa: E402
import sounds as sounds_mod  # noqa: E402
import stale  # noqa: E402
import stt  # noqa: E402
import terminal as terminal_mod  # noqa: E402
from state import (FORGET_AFTER, Agent, Sessions, describe, short_title,  # noqa: E402
                   lang_from_message, speech_from_message, split_display, title_from_message)
from tts import LANG_LETTER, PREFERRED_VOICE, PRIORITY, Meter, NullEngine, SpeechQueue, Utterance, make_engine  # noqa: E402

import base  # noqa: E402
import usage  # noqa: E402
from base import (ASIDE_ASK, ASIDE_PROMPT, Aside, BUSY, CONFIRM_WINDOW, Config, EDITOR_WAIT, Editor, Ending,  # noqa: E402,F401
                  FLASH_LOOK, KEPT_LINES, Listener, MIN_SHOWN, NEEDS_INPUT, NUMBER_WORDS, OWN_DIALOG,  # noqa: E402,F401
                  OWN_SESSION, PROMPTING_MODES, Pending, Request, SAFE_ID, SAID, STOP_WAIT, Sent, Stopping,  # noqa: E402,F401
                  TAKE_BACK, TAP, VOICE_AT_PROMPT, _ago, _answerable, _dialog_line, _elapsed, _end, _read_out, _runs,  # noqa: E402,F401
                  _same_call, _spoken_name, aside_question, context_mode, log, session_model, spoken_answer)  # noqa: E402,F401
from permissions import Permissions  # noqa: E402
from server import Handler, Server, serve, serve_mode_events  # noqa: E402,F401
from talk import NEW_WAIT, Talk  # noqa: E402


# What a figure is called under the rows while it is not known (see Hub._figures).
DETAIL_NAMES = {"context": "Context", "tokens": "Turn Tokens", "time": "Turn Time", "session_tokens": "Total Tokens",
                "session_time": "Total Time", "tasks": "Tasks", "waiting": "Waiting"}


class Hub(Permissions, Talk):
    def __init__(self, cfg: Config, engine):
        self.cfg = cfg
        self.lock = threading.Lock()
        self._feeding = threading.Lock()  # held while the overlay is sent the sessions (see publish); taken before `lock`, never inside it
        self.sessions = Sessions(cfg.voice_pool, cfg.voices, os.path.join(cfg.state, "voices.json"), colors=cfg.colors)
        self.last_event = time.monotonic()
        self.overlay = None  # anything with send(dict); set by main() or the tests
        self.no_overlay = ""  # why there is none, for `sidetone status`; set by main()
        # Each session's character, drawn once into a sheet the overlay reads (hub/characters.py).
        # main() points it at a folder Windows can read; until then it draws into the state folder.
        self.sheets = characters.Sheets(os.path.join(cfg.state, "characters"), done=self.publish)
        self.terminals = terminal_mod.Terminals(cfg.terminal)  # marks each session's own terminal
        self._shown: dict | None = None  # last state sent to the overlay, to skip repeats
        self.plan: dict | None = None  # the plan's usage as last read (see Talk.usage), for the overlay
        self._plan_asked, self._plan_busy = float("-inf"), False
        self.requests: list[Request] = []  # open permission prompts, oldest first
        self.recorder = None  # stt.Recorder, set by main() or the tests
        self._mic = None  # what records now, or did last
        self.transcriber = None  # stt.Transcriber
        self.sounds = None  # sounds.Sounds, set by main() or the tests
        self.listeners: dict[str, Listener] = {}  # session id -> its waiting hook
        self.editors: list[Editor] = []  # editor windows waiting to be asked for a key
        # session id -> text not yet picked up. Kept on disk too (in the run folder, owner-only),
        # so what was said to a busy session is not lost when the hub restarts.
        self.followups: dict[str, list[str]] = self._kept_followups()
        # Sessions whose words could not be handed over yet (busy, or no listener): their light
        # carries a mark until they are.
        self._waiting: set[str] = set(self.followups)
        # session id -> the words of followups left in $CS_RUN/steer for its next step (see
        # `_leave_for_step`); a hub before this one may have left some there, which it is taking
        # over in followups, so they go.
        self._steering: dict[str, list[str]] = {}
        self._clear_steer()
        # session id -> what you said to it that its terminal has not shown yet (words_in_terminal;
        # see `_handed`): written above the next lines it shows.
        self._said: dict[str, list[str]] = {}
        self._clear_said()
        self._stopping: dict[str, Stopping] = {}  # sessions asked to end their turn, until they have
        self._clear_stops()  # what a hub before this one asked for is not wanted any more
        self.talk_target: str | None = None  # session a spoken follow-up goes to
        # The session you are at: chosen, typed or spoken to, its terminal in front. Not moved by
        # a session that speaks, unlike `talk_target`: a voice does not move your eyes.
        self._chosen: str | None = None
        self._kept_sessions: dict | None = None  # what sessions.json last said (see _keep_sessions)
        self._front = ""  # the terminal the editor last said you were in (see terminal_in_front)
        self._at_terminal: dict[str, tuple[bool, float]] = {}  # terminal -> (you are at it, when its editor last said so), for editors that say both (see Permissions.editor_sees)
        self._said_asking: dict[str, str] = {}  # sessions whose open prompt was said and is held by no request: Claude Code's notice of it is not said. Each with the agent that asks, "" for the session itself
        self._prompt_open: set[str] = set()  # sessions with a permission prompt open in their terminal that the hub holds no request for (see reconcile)
        self._file_from: dict[str, float] = {}  # session id -> when its file's word on that is taken again (base.PROMPT_LAG)
        self._shown_by: dict[str, float] = {}  # terminal -> when a request of an editor that can show it last ended
        self._show_wanted: tuple[str, float] = ("", base.NEVER)  # a terminal asked to the front while its editor was between two requests
        self._shown_at: dict[str, float] = {}  # terminal -> when it was last asked to the front
        self._folders: dict[str, str] = {}  # terminal -> the folder its editor's window has open, as that window says it
        self._window_timer: threading.Timer | None = None  # a window to be brought up once the focus has rested
        self._window_wanted: tuple[str, float] = ("", base.NEVER)  # a window's folder, for editors between two requests
        self._clears_by: dict[str, float] = {}  # terminal -> when a request of an editor that can type /clear into it last ended
        self._clear_wanted: tuple[str, float] = ("", base.NEVER)  # a terminal to be cleared while its editor was between two requests
        self._opens_by: float = base.NEVER  # when a request of an editor that can open a terminal last ended
        self._opening: float = base.NEVER  # when a new session was last asked of an editor (the new-session key)
        self._opening_task = ""  # what that session is to be told first (`sidetone new-session TASK`)
        self._clear_armed: tuple[str, float] | None = None  # the session the clear key asked about, and when
        self._end_armed: tuple[str, float] | None = None  # the session the end key asked about, and when
        self._end_anyway = False  # that question is the second one, in the place of Claude Code's about work in the background
        self._ending: dict[str, Ending] = {}  # sessions the end key had /exit typed into: each one's terminal is closed once it has ended
        self._modes_by: dict[str, float] = {}  # terminal -> when a request of an editor that can type Shift+Tab in it last ended
        self._confirms_by: dict[str, float] = {}  # terminal -> when a request of an editor that can answer that question in it last ended
        self._editor_wanted: list = []  # (what, terminal, when) asked while the editor was between two requests: "close"
        self._clearing: dict[str, tuple] = {}  # session -> (its voice, timers) while /clear has been asked for and not yet seen done
        self._clear_shown = ""  # the session whose clearing, or ending (`_show_ending`), the banner is about
        self._clear_after: dict[str, float] = {}  # session -> when "clear the chat" was said while it was busy: cleared once its turn ends
        self._ended: dict[str, float] = {}  # session -> when Claude Code said it ended: its listener must not bring it back
        self.history: collections.deque = collections.deque(maxlen=100)  # lines sessions said, newest last
        self._restore_sessions()
        self._talk_shown: tuple | None = None  # what the overlay shows for push-to-talk while it can still change session
        self._stopping_shown = ""  # the session whose "Stopping" is on the overlay until it has stopped
        self._mic_meter = Meter()  # turns microphone audio into a loudness for the overlay
        self._talking: float | None = None  # when the talk key went down
        self._transcribing = False  # the key is up and the words are not out of the speech model yet
        self._heard: object | None = None  # that recording; the cancel key clears it, and its words are dropped
        self._pending: Pending | None = None  # the follow-up being shown
        self._sent: Sent | None = None  # the one that went out last, while it can still be taken back
        self._asides: dict[str, Aside] = {}  # session id -> the side question a copy of it is answering
        self._aside_shown: Aside | None = None  # the one the overlay shows as being answered
        self._unload: threading.Timer | None = None  # frees the speech model after a quiet while
        self._focus_lost: tuple[str, float] = ("", 0.0)  # the session a speaker last took the focus from, and when
        self._keys: list | None = None  # hotkeys the overlay was last told to claim
        self._limit_said = False  # a session said the usage limit, and no turn has ended well since
        self.speech = SpeechQueue(engine, max_age=cfg.max_age, label_for=self._label_for,
                                  on_change=self._speech_changed, on_done=self._log_speech,
                                  on_audio=self._voice_levels, on_load_failed=self._voice_failed,
                                  on_loaded=self._voice_loaded)

    # --- hook events -------------------------------------------------------------------------

    def mode_changed(self, sid: str, mode: str) -> None:
        """Claude Code's telemetry says a session's permission mode changed (see server.ModeEvents)."""
        with self.lock:
            s = self.sessions.by_id.get(sid)
            if not s or s.permission_mode == mode:
                return
            s.permission_mode = mode
        log(self.cfg, "hub.log", f"mode [{sid[:8]}] {mode}, from telemetry")
        self.publish()

    def on_event(self, ev: dict) -> None:
        """Update a session from any hook payload other than MessageDisplay."""
        if ev.get("session_id"):
            if ev.get("hook_event_name") == "StopFailure" and ev.get("agent_id"):
                # A request of one of the session's agents failed: Claude Code reports it under
                # the session's own id and has no other event for it. The session's turn has
                # not ended and its open requests stand, so it is not taken for the session's
                # own failure (else each agent at the usage limit says so in the session's
                # voice).
                error = str(ev.get("error") or "unknown").replace("_", " ")
                log(self.cfg, "hub.log", f"an agent of [{ev['session_id'][:8]}] hit an error ({error}): not its session's, not said")
                with self.lock:  # that agent has ended, and not well: its companion goes without a cheer
                    s = self.sessions.by_id.get(ev["session_id"])
                    agent = s.agents.get(str(ev["agent_id"])) if s else None
                    if agent and not agent.done:
                        agent.done = time.monotonic() - base.AGENT_CHEER
                self.publish()
                return
            with self.lock:
                s = self.sessions.by_id.get(ev["session_id"])
                began = s.turn_started if s else None
            if ev.get("hook_event_name") in ("PreToolUse", "PostToolUse") and ev["session_id"] in self._steering:
                with self.lock:
                    self._steered(ev["session_id"])
            self._apply(ev)
            if began and ev.get("hook_event_name") in ("Stop", "StopFailure"):
                with self.lock:
                    s = self.sessions.by_id.get(ev["session_id"])
                    if s:
                        s.turn_took = time.monotonic() - began  # how long the turn that just ended ran
            self._count_context(ev)
            self._count_session(ev)  # before the turn, which is counted from it
            self._count_turn(ev)
            self.publish()

    def _count_context(self, ev: dict) -> None:
        """How full the session's context is, from the transcript its hook names; counted when
        a reply or a step has just been written there (2 ms for the end of the file)."""
        path = ev.get("transcript_path")
        if not (context_mode(self.cfg) != "off" and path and ev.get("hook_event_name") in ("Stop", "PostToolUse", "UserPromptSubmit", "SessionStart")):
            return
        named = ev.get("context_window")
        named = named.get("context_window_size") if isinstance(named, dict) else None
        with self.lock:
            s = self.sessions.by_id.get(ev["session_id"])
            if s and isinstance(named, int) and named > 0 and not ev.get("agent_id"):  # an agent's model may have another window
                s.window = named
            window = min(filter(None, (s.window if s else 0, int(self.cfg.context_window))))  # a model with less than the setting is full sooner
        try:
            read = usage.context(str(path), window)
        except Exception:  # an odd transcript is no reason to lose the event
            read = None
        if read:
            with self.lock:
                s = self.sessions.by_id.get(ev["session_id"])
                if s:
                    s.context = read.percent

    def _count_turn(self, ev: dict, again: bool = True) -> None:
        """What the turn that just ended used in tokens (see Config.turn_tokens): what the
        session has used by now (`_count_session`, which reads its record on from where it
        stopped) less what it had used when the turn's prompt came. Reading the turn from its
        start at every step took 20 ms a step by the 2,000th step of one turn. The last reply
        can reach the record a moment after its Stop, so it is counted once more."""
        how, event, path = self.cfg.turn_tokens, ev.get("hook_event_name"), ev.get("transcript_path")
        if how in ("off", False, None) or not path or event not in ("UserPromptSubmit", "PostToolUse", "Stop", "StopFailure"):
            return
        how = how if isinstance(how, str) else "new"
        ended = event != "PostToolUse"  # after a step it is what the turn has used so far
        sid = ev["session_id"]
        with self.lock:
            s = self.sessions.by_id.get(sid)
            if s and event == "UserPromptSubmit":  # with no record yet it is its first prompt: nothing used
                s.turn_base, s.turn_tokens, s.turn_since = s.tally or usage.Tally(str(path)), None, time.time()
            began, now = (s.turn_base, s.tally) if s else (None, None)
        if event == "UserPromptSubmit":
            return
        if began and now and began.path == now.path == str(path):
            used = usage._figure(now.output - began.output, now.fresh - began.fresh, now.reused - began.reused, how)
        else:  # the hub started in the middle of the turn: the record's end is searched for its prompt
            try:
                read = usage.turn(str(path))
            except Exception:  # an odd record is no reason to lose the event
                read = None
            used = read.tokens(how) if read else 0
        if used:
            with self.lock:
                s = self.sessions.by_id.get(sid)
                if s and (s.state == "working") != ended:  # not a late count of a turn after the next one began
                    s.turn_tokens = used
                    # The line it ended on keeps the figure in the history. A hub that started
                    # in the middle of the turn does not know when it began: the last half minute.
                    said = [e for e in self.history if e.get("session") == sid and e.get("kind") != "aside"
                            and e["time"] >= (s.turn_since or time.time() - 30)] if ended else []
                    if said:
                        said[-1]["tokens"] = s.turn_tokens
        if again and ended:
            # The context too: a turn that is one reply has nothing in the record at its Stop,
            # so the arc stayed empty after a first turn and lagged a reply behind after the
            # others (found in a lab, 2026-11-22).
            timer = threading.Timer(base.RECOUNT, lambda: (self._count_session(ev), self._count_turn(ev, again=False),
                                                           self._count_context(ev), self.publish()))
            timer.daemon = True
            timer.start()

    def _count_session(self, ev: dict) -> None:
        """What the whole session has used, in tokens and in time at work (see usage.tally): its
        record read on from where the last count stopped, all of it once when the hub first
        sees the session. After /clear the chat has a new id and record, so it starts again."""
        path = ev.get("transcript_path")
        if not path or ev.get("hook_event_name") not in ("SessionStart", "UserPromptSubmit", "PostToolUse", "Stop", "StopFailure"):
            return
        if (self.cfg.turn_tokens in ("off", False, None)
                and not {"session_tokens", "session_time"} & set(list(self.cfg.detail_metrics) + list(self.cfg.row_metrics))):
            return
        with self.lock:
            s = self.sessions.by_id.get(ev["session_id"])
            was = s.tally if s else None
        if not s:
            return
        try:
            read = usage.tally(str(path), was)
        except Exception:  # an odd record is no reason to lose the event
            read = None
        if read:
            with self.lock:
                s = self.sessions.by_id.get(ev["session_id"])
                if s and s.tally is was:  # else another event counted it meanwhile, and the next goes on from there
                    s.tally = read

    def _apply(self, ev: dict) -> None:
        sid, event = ev["session_id"], ev.get("hook_event_name", "")
        with self.lock:
            self.last_event = time.monotonic()
            ending = self.sessions.by_id.get(sid)
            shared = bool(event == "SessionEnd" and ending and len(ending.pids) > 1)
            # Cleared with the clear key or by voice, in one of two terminals: the hub typed /clear
            # into the terminal this light is about, so the light goes with that terminal like any
            # cleared one, and the conversation that goes on in the other terminal is a session of
            # its own from its next sign of life.
            cleared_here = shared and ev.get("reason") == "clear" and sid in self._clearing
            if shared and not cleared_here:
                # The same conversation is open in another terminal too (resumed there): it stays,
                # name and lines too; `reconcile` takes it away once no terminal has it, and finds
                # the terminal that is left. Cleared by hand in one of them, the same, as no hook
                # says in which: the new one in the cleared terminal is a session of its own.
                self._cleared(sid, ev.get("reason") == "clear")
                ending.pids = []  # read again from the files; a second end before that is the last one
                log(self.cfg, "hub.log", f"session [{sid[:8]}] ended in one terminal, still open in another")
                return
            if event == "SessionEnd":
                self._cleared(sid, ev.get("reason") == "clear")
                self._ended_by_key(sid)
                ending = self.sessions.by_id.get(sid)
                if ev.get("reason") == "clear":
                    self.sessions.clearing(sid)
                    # The chat is gone, so are its lines: the session that follows in the same
                    # terminal gets the same name, and the history (kept by name) showed them.
                    self.history = collections.deque((e for e in self.history if e.get("session") != sid),
                                                     maxlen=self.history.maxlen)
                self._forget(sid, "session ended")
                if ending and ev.get("reason") == "clear":
                    self.sessions.stand_in(ending)
                now = time.monotonic()
                self._ended = {k: v for k, v in self._ended.items() if now - v < 3600}
                if cleared_here:  # not ended: what its other terminal reports is still heard
                    log(self.cfg, "hub.log", f"session [{sid[:8]}] cleared in its terminal, still open in another")
                else:
                    self._ended[sid] = now
                return
            if event == "SessionStart" and ev.get("source") in ("resume", "startup"):
                # A conversation that ended can be resumed under the same id (`claude --resume`,
                # or the terminals an editor brings back): it is alive again (2026-11-22).
                self._ended.pop(sid, None)
            if sid in self._ended:  # an event of it that came after its end (hooks report on their own)
                return
            s = self.sessions.touch(sid, ev.get("cwd", ""),
                                    after_clear=event == "SessionStart" and ev.get("source") == "clear")
            s.permission_mode = str(ev.get("permission_mode") or s.permission_mode)
            self._agent_event(s, ev)
            if event == "SessionStart" and ev.get("source") == "startup" and time.monotonic() - self._opening < NEW_WAIT:
                self._opening = base.NEVER  # the session the new-session key opened: what you say next is for it
                self._focus_on(s)
                log(self.cfg, "hub.log", f"focus on {s.name}: started by the new-session key")
                if self._opening_task:
                    self._hand_over(s, self._opening_task)
                    self._opening_task = ""
            if event in ("PostToolUse", "PostToolUseFailure"):  # that tool ran: its prompt was answered
                self._settle(sid, "answered in the terminal", ev.get("tool_name"), ev.get("tool_input"))
            elif event in ("UserPromptSubmit", "Stop", "StopFailure"):
                self._settle(sid, "turn moved on")
            # Its dialog was answered, or the turn ended without it. A step of an agent says
            # neither: agents report under the session's id, and an agent's own prompt outlives
            # the session's turn.
            asker = str(ev.get("agent_id") or "")
            step, moved_on = event in ("PostToolUse", "PostToolUseFailure"), event in ("UserPromptSubmit", "Stop", "StopFailure")
            if moved_on or (step and not asker):
                s.asking = ""
            ended = bool(asker) and event == "SubagentStop"  # refused in the terminal, an agent can end without another step
            if ((step or ended) and self._said_asking.get(sid) == asker) or (moved_on and not self._said_asking.get(sid)):
                self._said_asking.pop(sid, None)
            # An agent in the background reports its steps under the session's id, also after the
            # session's own turn has ended: its row shows them, and the session is at its prompt.
            resting = bool(ev.get("agent_id")) and (s.state not in BUSY or s.resting)

            if event == "UserPromptSubmit":
                self._not_ending(sid)  # it goes on: the end key's /exit did not end it
                prompt = str(ev.get("prompt") or "")
                self._title_from(s, prompt=prompt)
                s.state, s.activity, s.note, s.resting = "working", "Thinking", "", False
                s.turn_started, s.spoken, s.turn_ended = time.monotonic(), None, False
                if s.tasks and all(s.tasks.values()):
                    s.tasks.clear()
                if base.typed(prompt):
                    s.yours = True
                    self._at(s)
                    # You typed: you have moved on and the old line is stale. A voice follow-up
                    # arrives as markup, often while you have not heard the reply yet, so that
                    # reply stays in the queue and is spoken in full.
                    self.speech.drop_session(sid)
                    self._unstop(sid, "a new prompt was typed")  # that is a new turn: it must run
                    self._shown_said(sid)  # words said to a turn that was interrupted are not this reply's
                    self._unclear(sid, "a new prompt was typed")  # clearing after it would throw it away
                    # You are at that session: what you say next is for it. Not in the middle
                    # of push-to-talk, where the words already have their session.
                    if self.cfg.focus_on_prompt and self._target() is not s and not (self._talking or self._transcribing or self._pending):
                        self._focus_on(s)
                        log(self.cfg, "hub.log", f"focus on {s.name}: a prompt was typed to it")
                elif sid in self._stopping:
                    # A turn you did not start, while the stop is on. A refusal before it was of
                    # the turn before: taken note of here, or it would be read as this turn's end.
                    self._stopping[sid].noticed = time.time()
                    self._own_step_refused(sid, self._stopping[sid])
            elif event == "PreToolUse":
                s.state, s.activity, s.resting = "working", describe(ev.get("tool_name", ""), ev.get("tool_input") or {}), resting
            elif event in ("PostToolUse", "PostToolUseFailure"):
                if ev.get("is_interrupt"):  # you pressed Esc; no Stop event will follow
                    s.state, s.activity, s.note, s.turn_started, s.yours = "idle", "", "interrupted", None, False
                else:
                    s.state, s.activity, s.resting = "working", "Thinking", resting
            if event in ("PreToolUse", "PostToolUse", "PostToolUseFailure") and s.state == "working" and any(r.session == sid for r in self.requests):
                # Tools called together, and agents, report each on its own: this was a step of
                # another one, or the asking call's own start come late. Its prompt is still open.
                s.state = "needs_you"
            if event == "TaskCreated":
                s.tasks.setdefault(ev.get("task_id", ""), False)
            elif event == "TaskCompleted":
                s.tasks[ev.get("task_id", "")] = True
            elif event == "Notification":
                if ev.get("notification_type") in NEEDS_INPUT:
                    waiting = [r for r in self.requests if r.session == sid and not r.confirmed]
                    if waiting:  # we know what it is asking for, so say that
                        waiting[0].confirmed = True
                        self._say_asking(s, waiting[0])
                    else:
                        s.resting = s.resting or s.state not in BUSY  # outside a turn of its own it is an agent's prompt
                        s.state, s.note = "needs_you", s.note if s.asking else "needs your input"
                        if sid in self._said_asking:
                            del self._said_asking[sid]  # the notice of what was said as it asked
                        else:
                            self._say_asking(s)
                        s.asking = ""
            elif event == "Stop":
                # Its reply waits on work left running: a command, an agent (`background_tasks`
                # is right in Stop; the file is for a Claude Code without it).
                waiting = (any(isinstance(t, dict) and t.get("status") == "running" for t in ev.get("background_tasks") or [])
                           or (claude_sessions.read(self.cfg.sessions_dir).get(sid) or {}).get("status") == "shell")
                s.state, s.activity, s.turn_started, s.turn_ended = "background" if waiting else "done", "", None, True
                s.done_seen = s.id == self._chosen
                message = str(ev.get("last_assistant_message") or "")
                speech = speech_from_message(message)
                s.note = speech or ("waiting on background work" if waiting else "done")
                self._title_from(s, reply=speech, given=title_from_message(message))
                if speech and speech != s.spoken and not self._spoken_without_hub(sid, speech):
                    self._say_line(s, speech, lang_from_message(message), "stop")
                elif not speech:
                    self._end_unspoken(s)
                stopping = self._stopping.get(sid)
                # With agents of it stopped or still to stop, `reconcile` ends the stop: they would run on.
                if stopping and not stopping.agents and all(a.done for a in s.agents.values()):
                    self._stopped(s)
                    self._unstop(sid, "its turn ended by itself")
                # Kept until the next turn starts: once, the streamed batch with the line reached
                # the hub six seconds after Stop had already said it, and it was said again.
                s.spoken = speech or None
                s.yours = s.limited = self._limit_said = False  # requests go through: the limit is over, or was never the account's
                asking = [r for r in self.requests if r.session == sid and r.agent]
                if asking:  # a subagent in the background still waits for an answer
                    s.state, s.note, s.resting = "needs_you", f"wants to: {asking[0].summary}", True
            elif event == "StopFailure":
                s.state, s.activity, s.turn_started = "failed", "", None
                error = str(ev.get("error") or "unknown").replace("_", " ")
                s.note = f"error: {error}"
                known = ev.get("error") == "rate_limit" and self._limit_known(s)
                s.yours = False
                if ev.get("error") == "rate_limit":
                    back = usage.clock(str(ev.get("last_assistant_message") or ""))
                    line = "Usage limit reached." + (f" Back at {back}." if back else "")
                else:
                    line = f"I hit an error: {error}" if error != "unknown" else "My turn failed. The terminal says why."
                self._say(s, line, "failed", "stop-failure", shown=known)
            if sid in self._prompt_open:
                self._prompt_stays(s)
            if moved_on or (step and not asker):
                self._ask_over(s)

    def _prompt_stays(self, s) -> None:
        """A permission prompt is open in the session's terminal (`_prompt_open`): it needs
        you, whatever it has just reported. Outside a turn of its own the prompt is an
        agent's. Call with the lock held."""
        if s.state != "needs_you":
            s.resting = s.resting or s.state not in BUSY
            s.state, s.note = "needs_you", "needs your input"

    def _agent_event(self, s, ev: dict) -> None:
        """Which of a session's subagents run, for the small companions beside its character
        (`overlay.character_agents`), from the four events that say so (measured in
        docs/dev/facts.md, "What the hooks say about subagents"). Call with the lock held."""
        event, aid, now = ev.get("hook_event_name"), str(ev.get("agent_id") or ""), time.monotonic()
        answer = ev.get("tool_response") if isinstance(ev.get("tool_response"), dict) else {}
        if event == "PreToolUse" and ev.get("tool_name") in ("Agent", "Task") and not aid:
            s.agent_task = str((ev.get("tool_input") or {}).get("description") or "")
        elif event == "SubagentStart" and aid and ev.get("agent_type"):
            # It starts, or is back at work under the same id (sent a message, or woken by a
            # command of its own that ended): then it keeps its task, and its place if it still
            # stands there cheering, else it stands last.
            was = s.agents.get(aid)
            if was and not was.done:
                return
            s.agents[aid] = Agent(was.task if was else s.agent_task, was.since if was and now - was.done < base.AGENT_CHEER else now)
            s.agent_task = s.agent_task if was else ""
        elif event == "PostToolUse" and answer.get("status") == "async_launched" and answer.get("agentId"):
            # The one event with both its id and its task; hooks report on their own, so this
            # may come before its SubagentStart.
            s.agents.setdefault(str(answer["agentId"]), Agent("", now)).task = str(answer.get("description") or "")
            s.agent_task = ""
        elif event == "SubagentStop" and aid in s.agents:  # not the agent Claude Code runs itself after every turn
            s.agents[aid].done = s.agents[aid].done or now
        elif event in ("Stop", "StopFailure") and isinstance(ev.get("background_tasks"), list):
            # What still runs is listed when a turn ends, and that list is right. One that was
            # stopped, by Claude or by hand, has no SubagentStop: not listed, it goes without a
            # cheer. One that is listed runs, whatever was heard of it (its stop and its next
            # start can cross on the way); if it is not known (it outlived a /clear, and reports
            # under the new session) it is taken in.
            # shortcut: a record is kept for the session's life, for its task if it comes back (one small record a subagent); prune if sessions ever run thousands
            running = {str(t.get("id")): t for t in ev["background_tasks"]
                       if isinstance(t, dict) and t.get("type") == "subagent" and t.get("status") == "running"}
            for a, agent in s.agents.items():
                if a in running:
                    agent.done = 0.0
                elif not agent.done:
                    agent.done = now - base.AGENT_CHEER
            for a, task in running.items():
                agent = s.agents.setdefault(a, Agent("", now))
                agent.task = agent.task or str(task.get("description") or "")

    def _companions(self, s) -> tuple[list, int]:
        """A session's subagents as the overlay draws them: the first `base.AGENTS_SHOWN` that
        started, each `[its id, its task, "working" or "done"]`, and how many more there are.
        One that finished cheers for `base.AGENT_CHEER` seconds and is gone (its record stays,
        for its task if it comes back). Call with the lock held."""
        if not self.cfg.overlay.get("character_agents") or self.cfg.overlay.get("character", "none") == "none":
            return [], 0
        now = time.monotonic()
        ordered = sorted(((a, agent) for a, agent in s.agents.items() if not agent.done or now - agent.done < base.AGENT_CHEER),
                         key=lambda item: item[1].since)
        return ([[a, agent.task, "done" if agent.done else "working"] for a, agent in ordered[:base.AGENTS_SHOWN]],
                max(0, len(ordered) - base.AGENTS_SHOWN))

    def _limit_known(self, s) -> bool:
        """A session's turn has just ended at the usage limit: whether you know that already,
        so it is shown and not said (`Config.limit_once`). The limit is the account's: said by
        one session it is known for all, until a turn ends well, and for a session that has
        hit it, until one of its own does (sessions on another model may go on meanwhile). A
        turn that began with words of yours says it all the same: silence would be no answer.
        A session whose voice is off has not said it for the others. Call with the lock held."""
        known = bool(self.cfg.limit_once and not s.yours and (s.limited or self._limit_said))
        s.limited = True
        if known:
            log(self.cfg, "hub.log", f"limit [{s.id[:8]}] at the usage limit: shown, not said again")
        elif not self._quiet(s, "failed"):
            self._limit_said = True
        return known

    def _forget(self, sid: str, why: str) -> None:
        self._settle(sid, why, agents=True)
        self._release(sid)
        self._sync_steer(sid)
        self._shown_said(sid)
        self.followups.pop(sid, None)
        self._waiting.discard(sid)
        self._unstop(sid)
        self._prompt_open.discard(sid)
        self._file_from.pop(sid, None)
        self._said_asking.pop(sid, None)
        self._clear_after.pop(sid, None)
        self._drop_aside(self._asides.get(sid))
        self._keep_followups()
        if self.talk_target == sid:
            self.talk_target = None
        self.sessions.remove(sid)
        self.speech.drop_session(sid)

    # --- who is who, across a restart ---------------------------------------------------------

    def _sessions_file(self) -> str:
        return os.path.join(self.cfg.run, "sessions.json")

    def _restore_sessions(self) -> None:
        """Bring back the sessions an earlier hub knew, each with its own name, color, voice,
        title and place in the bar.

        Those are handed out in the order sessions turn up, and after a restart they turn up in
        another order, so sessions of the same project would swap them. A session Claude Code
        still lists is back at once, working if it is busy there. One that had a session file and
        has none now ended meanwhile. The rest get theirs back when they next report.
        """
        try:
            path = self._sessions_file()
            if time.time() - os.path.getmtime(path) > FORGET_AFTER:
                return
            with open(path) as f:
                kept = json.load(f)
            self.sessions.keep(kept.get("sessions"))
        except (OSError, ValueError, AttributeError):
            return
        colors = {sid: was["color"] for sid, was in self.sessions.kept.items()}  # as they are now
        for e in kept.get("history") or []:  # what was said before the restart, for repeat and the history
            if (isinstance(e, dict) and isinstance(e.get("time"), (int, float))
                    and all(isinstance(e.get(k), str) for k in ("session", "name", "spoken_name", "voice", "text", "kind"))):
                self.history.append({**e, "color": colors.get(e["session"]) or str(e.get("color") or ""),
                                     "heard": bool(e.get("heard"))})
        live = claude_sessions.read(self.cfg.sessions_dir)
        can_tell = os.path.isdir(self.cfg.sessions_dir)
        for sid, was in list(self.sessions.kept.items()):
            info = live.get(sid)
            if info:
                s = self.sessions.touch(sid, was["cwd"])
                s.seen_file = True
                if info["status"] == "busy":
                    s.state, s.activity, s.note = "working", "Thinking", ""
                    if info["status_at"]:  # it became busy when its turn began
                        s.turn_started = time.monotonic() - max(0.0, time.time() - info["status_at"])
            elif was["seen_file"] and can_tell:
                del self.sessions.kept[sid]
        focus = kept.get("focus")
        if isinstance(focus, str) and focus in self.sessions.by_id:
            self.talk_target = focus
        if isinstance(kept.get("chosen"), str):
            self._chosen = kept["chosen"]
        log(self.cfg, "hub.log", f"sessions from before the restart: {len(self.sessions.by_id)} back, "
                                 f"{len(self.sessions.kept)} expected")

    def _keep_sessions(self) -> None:
        """Write down who is who whenever that changed (owner-only, in the run folder: titles can
        hold words from a prompt). Call with the lock held."""
        # The last lines said go along, so that repeat and the history have something after a
        # restart.
        kept = {"sessions": self.sessions.identities(), "focus": self.talk_target, "chosen": self._chosen,
                "history": [dict(e) for e in list(self.history)[-KEPT_LINES:]]}
        if kept == self._kept_sessions:
            return
        self._kept_sessions = kept
        try:
            path = self._sessions_file()
            with os.fdopen(os.open(path + ".tmp", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
                json.dump(kept, f)
            os.replace(path + ".tmp", path)
        except OSError:
            pass

    def reconcile(self) -> None:
        """Catch what hooks cannot report, from Claude Code's own session files: a turn you
        interrupted with Esc, and a session whose terminal was closed."""
        self._plan_due()
        live = claude_sessions.read(self.cfg.sessions_dir)
        changed = False
        with self.lock:
            for s in list(self.sessions.by_id.values()):
                info, quiet = live.get(s.id), time.monotonic() - s.updated
                if info:
                    s.seen_file = True
                    pids = info.get("pids") or [info["pid"]]
                    if s.pids != pids:
                        # A terminal it was open in has closed: its terminal is one that is left.
                        ttys = {terminal_mod.tty_of(pid) for pid in pids}
                        if s.tty and all(ttys) and s.tty not in ttys:  # only when every one is known
                            s.tty = None
                        s.pids = pids
                    if s.tty is None:  # the terminal it runs in, to mark it (see terminal.py)
                        s.tty = terminal_mod.tty_of(info["pid"])
                    if info.get("name") and info["name"] != s.named:  # Claude Code's own name for the session
                        s.named = info["name"]
                        if not s.given:  # its own words for what it is doing say more than that name
                            s.title = short_title(info["name"])
                    # A prompt the hub holds no request for: an agent's in the background, which
                    # is on screen only once the hub has let go of it, and then for as long as
                    # nobody answers. No hook says it is still open; the file does.
                    if time.monotonic() >= self._file_from.get(s.id, base.NEVER):
                        if claude_sessions.asks(info):
                            self._prompt_open.add(s.id)
                        elif s.id in self._prompt_open:
                            self._prompt_open.discard(s.id)
                            if s.state == "needs_you" and not any(r.session == s.id for r in self.requests):
                                s.state, s.note = "working", ""
                                self._ask_over(s)
                                changed = True
                    if s.id in self._prompt_open and s.state != "needs_you":
                        self._prompt_stays(s)
                        changed = True
                    at_prompt = info["status"] in claude_sessions.AT_PROMPT and quiet > 3 and time.time() - info["status_at"] > 2
                    if (s.state in ("working", "needs_you") and (at_prompt or self._interrupted_beside_an_agent(s, info))
                            and not any(r.session == s.id and r.agent for r in self.requests)):  # a subagent still asks
                        self._settle(s.id, "interrupted")
                        s.state, s.activity, s.note, s.turn_started = "idle", "", "interrupted", None
                        self._ask_over(s)
                        changed = True
                    elif s.state == "background" and info["status"] == "idle" and at_prompt:  # its work ended without waking it
                        s.state, s.note = "done", "done"
                        changed = True
                elif s.seen_file and quiet > 5:  # it had a file and no longer does: the session is gone
                    self._forget(s.id, "session gone")
                    changed = True
            # A command allowed in the terminal: no hook says so, and the session went on showing
            # "needs you" until the command was done, minutes later for a long one. But the
            # command then starts, as a child of the session that was not there when it asked.
            for req in [r for r in self.requests if r.shells is not None]:
                pid = (live.get(req.session) or {}).get("pid")
                started = [line for shell, line in claude_sessions.tool_shells(pid).items()
                           if shell not in req.shells] if pid else []
                if any(_runs(line, str(req.tool_input.get("command") or "")) for line in started):
                    self._resolve(req, None, "allowed in the terminal: its command is running")
                    changed = True
            # A session the end key had /exit typed into, and Claude Code asks first (it has
            # work in the background): no hook says so, its file does. A dialog that was open
            # before is not it (Escape, typed before /exit, closes that), nor is a permission
            # prompt, which the file names differently.
            for sid, ending in list(self._ending.items()):
                info = live.get(sid)
                if not info:
                    continue
                asks = (info["status"] == "waiting" and info["waiting_for"] == "dialog open" and info["status_at"] >= ending.asked)
                if asks and not ending.held:
                    ending.held = True
                    self._end_held(sid)
                    changed = True
                elif ending.held and not asks:  # "Stay", answered in its terminal: it goes on
                    self._not_ending(sid)
                    log(self.cfg, "hub.log", f"end [{sid[:8]}] not ended: its question was answered in its terminal, and it goes on")
                    changed = True
            # A session that was asked to stop: its hook takes the file away as it ends a turn,
            # and leaves one for each agent it ends. The stop stays until the turn and every
            # agent have ended, so that none runs on; then it has stopped.
            for sid, stopping in list(self._stopping.items()):
                s, now = self.sessions.by_id.get(sid), time.monotonic()
                if not s:
                    self._unstop(sid)
                    continue
                ended = self._stopped_agents(sid)
                for agent in ended:
                    if agent in s.agents and not s.agents[agent].done:
                        s.agents[agent].done = now - base.AGENT_CHEER  # stopped: it goes without a cheer
                # The turn the notices of their end start has begun: for one stopped later, another comes.
                noticed = stopping.noticed and all(at <= stopping.noticed for at in ended.values())
                agents = any(not a.done for a in s.agents.values())
                stopping.agents = stopping.agents or agents
                if self._own_step_refused(sid, stopping):  # the turn it was in has ended
                    self._settle(sid, "stopped")
                    s.resting, s.turn_started = True, None  # what it shows from here on is its agents' work
                    if not agents:
                        s.state, s.activity, s.note, s.resting = "idle", "", "stopped", False
                    changed = True
                if agents or self._in_turn(s):
                    stopping.busy = True
                    if self._in_turn(s) and not stopping.pressed:  # it had not begun when it was asked, or no editor was waiting yet
                        stopping.pressed = self._press(s)
                elif stopping.said:
                    # It has stopped, and the stop is kept for the turn the notices of its agents'
                    # end start: that turn has come and gone, or none came.
                    if noticed or now - stopping.said > STOP_WAIT:
                        s.state, s.activity, s.note, s.resting, s.turn_started = "idle", "", "stopped", False, None
                        self._unstop(sid, "the turn its agents' end started is over" if noticed else "no turn followed its agents' end")
                        changed = True
                elif stopping.told or (stopping.busy and (stopping.pressed or stopping.agents)):
                    s.state, s.activity, s.note, s.resting, s.turn_started = "idle", "", "stopped", False, None
                    self._stopped(s)
                    log(self.cfg, "hub.log", f"stop [{sid[:8]}] stopped {now - stopping.at:.1f} s after the key")
                    if stopping.agents and not noticed:
                        # The notices of their end start a turn that may know nothing of the key
                        # (measured: it went on with its plan) and takes them for finished.
                        stopping.said = now
                    else:
                        self._unstop(sid)
                    changed = True
                elif s.state in BUSY:  # at work for an agent the hub has no record of
                    stopping.busy = True
                elif stopping.busy or now - stopping.at > STOP_WAIT:
                    self._unstop(sid, "its turn ended by itself")
                    changed = True
            # Words that waited for a busy session go out once it is no longer busy. After a
            # reply that happens by itself (its new listener asks for them); after an interrupt
            # no hook runs, so the listener it has had since its last prompt is woken here.
            for sid, waiting in self.followups.items():
                s, listener = self.sessions.by_id.get(sid), self.listeners.get(sid)
                if waiting and s and listener and not listener.wake.is_set() and not self._in_turn(s):
                    listener.wake.set()
                    log(self.cfg, "hub.log", f"follow-up [{sid[:8]}] sent, now that the session has stopped")
            if self._clear_after:
                changed = self._clear_when_done() or changed
        if changed:
            self.publish()

    def _interrupted_beside_an_agent(self, s, info: dict) -> bool:
        """Esc in a session's own turn while an agent of it works in the background: Claude
        Code's file goes on saying "busy" until the agent has ended, so only the session's
        record tells. Read only for a session in a turn that has such an agent. Not for one
        asked to stop: its stop file has to stay for the agent's next step (hooks/stop.sh)."""
        if (info["status"] != "busy" or s.resting or not s.turn_started or s.id in self._stopping
                or all(a.done for a in s.agents.values())):
            return False
        began = time.time() - (time.monotonic() - s.turn_started)
        return usage.interrupted(usage.transcript(self.cfg.projects_dir, s.id)) > began

    def on_display(self, ev: dict) -> dict | None:
        """MessageDisplay: speak a speak-tag line as soon as it streams in; return the rewrite.
        With words_in_terminal, what you said to the session goes above the first lines it
        shows after that, with or without a speak tag among them."""
        speech, shown, title, lang = split_display(str(ev.get("delta") or ""))
        sid = ev.get("session_id")
        if not sid:
            return None
        with self.lock:
            said = self._shown_said(sid)
            if speech:
                self.last_event = time.monotonic()
                s = self.sessions.touch(sid, ev.get("cwd", ""))
                # Stop got here first and said it. Not by the state: a step or a request of one
                # of its agents has changed that since.
                late = s.turn_ended and speech == s.spoken
                s.spoken = speech
                self._title_from(s, reply=speech, given=title)
                if not late:
                    self._say_line(s, speech, lang, "stream")
        if not speech and not said:
            return None
        if speech:
            self.publish()
        if said:  # a line each, then an empty one: without it the terminal joins them to the reply's first line
            shown = "".join(f"{SAID} {text}\n\n" for text in said) + shown
        return {"hookSpecificOutput": {"hookEventName": "MessageDisplay", "displayContent": shown}}

    def _voice_for(self, s, lang: str, text: str = "") -> str | None:
        """The voice for a line in another language than English: one of Kokoro's voices for
        that language, of the same kind (female or male) as the session's own where there is
        one, and always the same for a session. None = the session's own voice, for English,
        for a language Kokoro has no voice for, and with `reply_language: en`. `text`: the
        line itself, whose language is guessed when its tag has no `lang` (see language.py)."""
        lang = self._line_language(s, lang, text)
        if not lang:
            return None
        pool, choices = self._voices_of(lang)
        if pool:
            return self._share(s, lang, pool)
        if not choices:
            return None
        kind = s.voice[1:2] if re.fullmatch(r"[a-z][fm]_\w+", s.voice or "") else ""
        same = [v for v in choices if v[1] == kind] or choices
        return same[zlib.crc32(s.name.encode()) % len(same)]

    def _line_language(self, s, lang: str, text: str = "") -> str:
        """The language a spoken line is in: its tag's, else guessed from its words; "" for
        English, and for every line with `reply_language: en`."""
        if lang == "en" or base.fixed_language(self.cfg) == "en":
            return ""
        if not lang and text:
            lang = language.guess(text, stt.codes(self.cfg.whisper_language))
            if lang:
                log(self.cfg, "hub.log", f"[{s.id[:8]}] a line with no lang, guessed {lang}: {text[:80]}")
        return lang

    def _voices_of(self, lang: str) -> tuple:
        """The voices a language can be said in here: the chosen or preferred ones installed (to
        share out in order), else Kokoro 1.0's own for it. Kokoro 1.0's Chinese goes through
        espeak and is not used (agreed 2026-11-23: Chinese is spoken only once installed)."""
        engine = self.speech.engine
        for wanted in (self.cfg.language_voices.get(lang), PREFERRED_VOICE.get(lang)):
            pool = [v for v in ([wanted] if isinstance(wanted, str) else wanted or [])
                    if isinstance(v, str) and hasattr(engine, "has") and engine.has(v)]
            if pool:
                return pool, []
        letter = LANG_LETTER.get(lang)
        known = getattr(engine, "voices", None) or ()
        return [], sorted(v for v in known if letter and letter != "z" and re.fullmatch(letter + r"[fm]_\w+", v))

    def _say_line(self, s, speech: str, lang: str, src: str) -> None:
        """A session's spoken line, in its language's voice. A line in a language that is off, or
        that has no voice here, is not read out in a voice of another language: a short English
        notice says so, and the written reply has the line (agreed with the author 2026-11-23)."""
        lang = self._line_language(s, lang, speech)
        if lang and hasattr(self.speech.engine, "has"):  # an engine that cannot tell has every voice
            on = base.languages_on(self.cfg)
            pool, choices = self._voices_of(lang)
            if (on and lang not in on) or not (pool or choices):
                log(self.cfg, "hub.log", f"[{s.id[:8]}] a line in {lang}, which is off or has no voice: {speech[:80]}")
                self._say(s, base.not_spoken(lang, lang == "zh" or bool(pool or choices)), "done", src)
                return
        self._say(s, speech, "done", src, self._voice_for(s, lang))

    def _share(self, s, lang: str, pool: list) -> str:
        """A voice of `pool` for this session's lines in `lang`: the one it had, else the first
        that no other open session speaks that language with, else one by its name."""
        chosen = self.__dict__.setdefault("_lang_voices", {})
        live = {x.name for x in self.sessions.by_id.values()}
        mine = chosen.get((lang, s.name))
        if mine in pool:
            return mine
        taken = {v for (lg, name), v in chosen.items() if lg == lang and name != s.name and name in live}
        pick = next((v for v in pool if v not in taken), pool[zlib.crc32(s.name.encode()) % len(pool)])
        chosen[(lang, s.name)] = pick
        return pick

    def _title_from(self, s, prompt: str = "", reply: str = "", given: str = "") -> None:
        """What a session is called beside its name.

        Best is `given`: the title the session wrote into the speak tag of a reply (the hook
        asks for one, see `Config.titles`). It says what the session is working on, in its own
        words, follows the work as it moves on, and from the first one nothing else replaces it.

        Without one: Claude Code's own name for the session (see reconcile), and failing that
        our own title, for a session Claude Code has not named (it names one within a second
        of the first typed prompt, but never one that was started by voice).

        The first reply decides: its spoken line says what the session turned out to be about,
        and that title then stays. Until then a typed prompt stands in. A prompt that opens with
        markup is no one's words (a voice follow-up reaches Claude wrapped in
        "<task-notification>"), and the follow-up itself is not used either: the author asked
        to wait for the reply instead of naming a session from the start of a spoken ramble.
        """
        if given and self.cfg.titles != "auto":
            s.title, s.given = short_title(given), True
        if s.given or s.named or s.settled:
            return
        if reply:
            s.title, s.settled = short_title(reply), True
        elif prompt and base.typed(prompt):
            s.title = short_title(prompt)

    def say(self, text: str, voice: str | None = None, kind: str = "notice", session: str = "") -> None:
        """A line from the command line. `session`: the session whose command it is (its Bash
        tool hands every command the session's id), and then it is that session's line, a
        word on the way: its voice unless one is named, its bubble and wave in the overlay,
        and a place in its history. Without one it is tied to no session and only heard."""
        with self.lock:
            s = self.sessions.by_id.get(session) if session else None
            if s:
                self._say(s, text, "progress", "cli", voice)
        if not s and not self._muted():  # muted: nothing to show it on, so it is only left unsaid
            self.speech.put(Utterance(text=text, voice=voice or self.cfg.default_voice, kind=kind, src="cli"))

    def snapshot(self) -> dict:
        with self.lock:
            sessions = [s.snapshot() for s in self.sessions.by_id.values()]
        outdated = {"hub": stale.changed(), "overlay": bool(getattr(self.overlay, "outdated", lambda: False)())}
        return {"sessions": sessions, "muted": self._muted(), "outdated": outdated, "no_overlay": self.no_overlay,
                **self.speech.snapshot()}

    # --- saying it again ----------------------------------------------------------------------

    def repeat(self) -> bool:
        """Say again the last line of the session in focus (the one the wheel or the last speaker
        chose); with none in focus, the last line anyone said."""
        with self.lock:
            s = self._target()
            lines = [e for e in self.history if not s or e.get("session") == s.id]
            entry = lines[-1] if lines else None
            nothing = f"Nothing from {_spoken_name(s.name)} yet." if s else "Nothing to repeat."
        if not entry:
            self.say(nothing, kind="notice")
            return False
        self._replay(entry, "repeat")
        return True

    def roll_call(self) -> str:
        """The roll call key: where every session stands, in one line (`base.roll_call`), in
        the default voice as it is no session's line. A session muted alone is counted: the
        line answers a key. With the voice off for all it is not said. Pressed again while it
        is heard it starts over, as a replay does."""
        with self.lock:
            line = base.roll_call([(self._who(s), "needs_you" if self._asks(s) else s.state)
                                   for s in self.sessions.by_id.values()])
        if not self._muted():
            self.speech.drop_src("roll_call")
            self.speech.put(Utterance(text=line, voice=self.cfg.default_voice, kind="notice", src="roll_call"))
        return line

    def _replay(self, entry: dict, src: str) -> None:
        """Say a line from the history again. It belongs to its session like the first time, so
        the overlay shows it at that session's light."""
        with self.lock:
            s = self.sessions.by_id.get(entry.get("session", ""))
            live = s is not None
            if live and self._muted():
                # The voice is off: shown at its light instead of said.
                self._flash(s, entry["text"], FLASH_LOOK.get(entry.get("kind", ""), entry.get("kind") or None))
        if self._muted():
            self.publish()
            return
        # Pressed again while the line is heard, as a replay or the first time: it starts over at
        # once instead of being queued behind itself, as a voice's preview does (`drop_src`).
        self.speech.drop_src(src)
        now = self.speech.current
        if now and now.text == entry["text"] and now.session == entry.get("session", ""):
            self.speech.skip()
        self.speech.put(Utterance(text=entry["text"], voice=entry["voice"], session=entry["session"] if live else "",
                                  kind="notice", src=src, entry=entry,
                                  label=entry["spoken_name"] if not live else None))

    # --- voices ------------------------------------------------------------------------------

    def voices(self) -> dict:
        engine = self.speech.engine
        with self.lock:
            projects = {**self.sessions.remembered, **self.sessions.pinned}
            open_now = {s.name: s.voice for s in self.sessions.by_id.values()}
        return {"choosable": hasattr(engine, "custom"), "builtin": sorted(getattr(engine, "voices", [])),
                "custom": sorted(getattr(engine, "custom", {})) + sorted(v for v in getattr(engine, "clones", {}) if not v.startswith("clone:.")), "pool": list(self.cfg.voice_pool),
                "piper": sorted(getattr(engine, "piper", {})),
                "zh": sorted("zh:" + v for v in (engine.zh_voices() if hasattr(engine, "zh_voices") else ())),
                "projects": {**projects, **open_now}}

    def set_voice(self, project: str, voice: str) -> str | None:
        """Give a project a voice. Returns an error message, or None when done."""
        engine = self.speech.engine
        if not hasattr(engine, "has"):
            return "this machine's voice engine has only one voice"
        if not engine.has(voice):
            return f"no voice called {voice}; see: sidetone voices"
        with self.lock:
            # Given by hand (`sidetone voice PROJECT VOICE`): pinned, so it stays even when the
            # voice is not ticked in the settings window, and kept in config.json's "voices".
            self.sessions.pinned[project] = voice
            self.sessions.set_voice(project, voice)
        import settings as settings_mod
        settings_mod._save(self.cfg, ["voices", project], voice)
        return None

    def add_voice(self, name: str, path: str | None = None, mix: dict | None = None) -> str | None:
        """Add one of the user's own voices: from a Kokoro voice file, or as a blend of existing ones."""
        import numpy as np

        engine = self.speech.engine
        if not hasattr(engine, "save_custom"):
            return "own voices need the Kokoro voice engine"
        if not re.fullmatch(r"[a-z0-9_]{1,32}", name) or name in engine.voices:
            return "a voice name is 1 to 32 lowercase letters, digits or _, and not a built-in name"
        try:
            if mix:
                unknown = [v for v in mix if not engine.has(v)]
                total = sum(float(w) for w in mix.values())
                if unknown or total <= 0:
                    return f"unknown voice: {unknown[0]}" if unknown else "the weights must add up to more than zero"
                array = sum(engine.style(v) * (float(w) / total) for v, w in mix.items())
            elif path and path.endswith(".pt"):
                return ("that is a PyTorch file; convert it first with: "
                        "python -c \"import torch, numpy; numpy.save('voice.npy', torch.load('FILE').numpy())\"")
            else:
                loaded = np.load(path, allow_pickle=False)
                if hasattr(loaded, "files"):  # an archive of several voices, like Kokoro's own voices file
                    if name not in loaded.files:
                        return f"that archive holds several voices ({', '.join(loaded.files[:8])}...); name one of them"
                    loaded = loaded[name]
                array = loaded
            engine.save_custom(name, array)
        except OSError as e:
            return f"could not read the file: {e.strerror or e}"
        except ValueError as e:
            reason = str(e) if str(e).startswith("not a Kokoro voice") else "it is not a plain numeric .npy array"
            return f"that file cannot be used as a voice: {reason}"
        return None

    def remove_voice(self, name: str) -> str | None:
        engine = self.speech.engine
        if name in getattr(engine, "clones", {}) or clone.PREFIX + name in getattr(engine, "clones", {}):
            name = name if name.startswith(clone.PREFIX) else clone.PREFIX + name
        if not hasattr(engine, "remove_custom") or not engine.remove_custom(name):
            return f"no voice of yours is called {name}"
        # Wherever it was given out, as `rename_voice` does: a project would ask for a voice gone.
        changes = []
        with self.lock:
            if name in self.cfg.voice_pool and len(self.cfg.voice_pool) > 1:
                self.cfg.voice_pool.remove(name)
                changes.append((["voice_pool"], list(self.cfg.voice_pool)))
            pinned = [p for p, v in self.sessions.pinned.items() if v == name]
            for project in pinned:
                del self.sessions.pinned[project]
            if pinned:
                changes.append((["voices"], dict(self.sessions.pinned)))
            for project in [p for p, v in self.sessions.remembered.items() if v == name]:
                del self.sessions.remembered[project]
            self.sessions._save()
            for s in self.sessions.by_id.values():
                if s.voice == name:
                    s.voice = self.cfg.voice_pool[0]
        import settings as settings_mod
        settings_mod.save_all(self.cfg, changes)
        self.publish()
        return None

    def clone_voice(self, name: str, paths: list | None = None, draft: str = "") -> str | None:
        """Copy a voice from recordings: the files given, or else the newest of your kept English
        ones (`clone.recordings`). `draft`: a copy already made from those same recordings and
        heard, kept under this name instead of made again. Returns an error message, or None."""
        engine = self.speech.engine
        name = name.strip()
        if not hasattr(engine, "save_clone"):
            return "copied voices need the Kokoro voice engine"
        if not clone.has_pocket():
            return "Pocket TTS, which says copied voices, is not installed"
        if not clone.NAME.fullmatch(name):
            return "a voice's name is 1 to 32 letters, digits or spaces"
        if engine.has(clone.PREFIX + name):
            return f"you already have a voice called {name}"
        if not paths:
            paths = [r["path"] for r in clone.recordings(os.path.join(self.cfg.state, "recordings")) if r["ticked"]]
            if not paths:
                return "no recordings to copy from: turn on Keep My Recordings and talk for a while, or give files"
        if draft in engine.clones:
            voice = engine.rename_clone(draft, name)
            log(self.cfg, "hub.log", f"voice {voice} kept from the sample heard")
            return None
        try:
            pcm = clone.example(paths)
        except (OSError, ValueError) as e:
            return str(e)
        voice = engine.save_clone(name, pcm)
        try:
            engine.time("Hello.", voice)  # Pocket and the voice loaded now, not on its first line
        except Exception as e:  # noqa: BLE001 - whatever stops Pocket, the voice is not kept
            engine.remove_custom(voice)
            if clone.refused(e):
                return ("Pocket TTS keeps voice copying behind Kyutai's terms: accept them at "
                        "https://huggingface.co/kyutai/pocket-tts, then log in with: hf auth login")
            return f"Pocket TTS could not copy the voice: {type(e).__name__}: {e}"
        log(self.cfg, "hub.log", f"voice {voice} copied from {len(paths)} recordings ({len(pcm) / 2 / engine.RATE:.1f} s of speech)")
        return None

    def rename_voice(self, old: str, new: str) -> str | None:
        """Another name for a copied voice, wherever it is used: the voices ticked, projects given
        it by hand, projects that have it."""
        engine = self.speech.engine
        old_id = old if old.startswith(clone.PREFIX) else clone.PREFIX + old
        new = new.strip()
        if old_id not in getattr(engine, "clones", {}):
            return f"no voice copied from recordings is called {old}"
        if not clone.NAME.fullmatch(new):
            return "a voice's name is 1 to 32 letters, digits or spaces"
        if engine.has(clone.PREFIX + new):
            return f"you already have a voice called {new}"
        new_id = engine.rename_clone(old_id, new)
        changes = []
        with self.lock:
            if old_id in self.cfg.voice_pool:
                self.cfg.voice_pool[:] = [new_id if v == old_id else v for v in self.cfg.voice_pool]
                changes.append((["voice_pool"], list(self.cfg.voice_pool)))
            for project, voice in list(self.sessions.pinned.items()):
                if voice == old_id:
                    self.sessions.pinned[project] = new_id
                    changes.append((["voices", project], new_id))
            for project, voice in list(self.sessions.remembered.items()):
                if voice == old_id:
                    self.sessions.set_voice(project, new_id)
            for s in self.sessions.by_id.values():
                if s.voice == old_id:
                    s.voice = new_id
        import settings as settings_mod
        settings_mod.save_all(self.cfg, changes)
        self.publish()
        return None

    # --- overlay -----------------------------------------------------------------------------

    def publish(self) -> None:
        """Send the overlay what to draw, if it changed. Call without the lock held."""
        with self.lock:
            self._keep_sessions()
            several = len(self.sessions.by_id) > 1
            marks = {s.tty: terminal_mod.Mark(s.color, several and self._target() is s,
                                              " \u00b7 ".join(filter(None, [s.name, s.title])))
                     for s in self.sessions.by_id.values() if s.tty}
        self.terminals.show(marks)
        if not self.overlay:
            return
        # One thread at a time, from working the rows out to sending them: two at once sent them
        # in either order, and older rows sent last stayed, the next look finding nothing new.
        with self._feeding:
            self._feed_overlay()

    def _feed_overlay(self) -> None:
        """The second half of `publish`: the rows, the history and the live keys, sent if they changed."""
        current = self.speech.current
        speaking = current.session if current else None
        to_say = {id(u.entry) for u in self.speech.waiting() if u.entry is not None}  # asked for before our own lock is taken
        context = context_mode(self.cfg)
        # A row's right end: what the settings name, and what older settings still ask for there.
        in_row = list(self.cfg.row_metrics) + ["waiting"] * bool(self.cfg.waiting_words) + ["context"] * (context in ("text", "both"))
        style, pick = self.cfg.overlay.get("character", "none"), self.cfg.overlay.get("character_pick", "color")
        strength = self.cfg.overlay.get("character_strength")
        with self.lock:
            rows = [{
                "name": s.name,
                "color": s.color,
                "state": s.state,
                "title": s.title,
                "text": self._stop_words(s.id) or (s.activity if s.state == "working" else s.note),
                "meta": base.gap(self.cfg).join(figures[key][0] for key in in_row if figures.get(key, ("",))[0]),
                # Its figures for under the rows, each [what it is, the figure, its share of a
                # whole or None, "warn" or ""], in the order of the settings. One that is not
                # known is not left out: its figure is "", so that each keeps its place.
                "details": [list(figures[key][1:]) if figures.get(key) else [DETAIL_NAMES.get(key, str(key)), "", None, ""]
                            for key in self.cfg.detail_metrics
                            if key not in ("tokens", "session_tokens") or self.cfg.turn_tokens not in ("off", False, None)],  # Show Tokens off: no tile
                "context": s.context if context in ("arc", "both") else None,  # percent of its window: the arc around its light
                "waiting": self._waiting_count(s.id),  # words of yours it has not been handed yet
                "speaking": s.id == speaking,
                "target": len(self.sessions.by_id) > 1 and self._target() is s,  # in focus: follow-ups go here
                "muted": s.muted,  # its own voice is off: a struck-out speaker at its light and by its name
                "seen": s.state == "done" and s.done_seen and bool(self.cfg.overlay.get("settle_seen", True)),  # its check settles to an outline
                "mode": base.MODE_LABELS.get(s.permission_mode, "") if self.cfg.overlay.get("mode_label") else "",
                "synth": not self.speech.meter,  # no real loudness to draw: the overlay makes up a motion
                # Its character's sheet ("" for none, or while it is being drawn): the figure by
                # its color, or by its id when the pick is at random (overlay.character_pick).
                "sprite": self.sheets.path(style, s.color, kind=characters.pick(style, s.color, s.id, pick), strength=strength),
                # Its subagents as small companions beside that character, and how many more than those.
                "agents": agents, "agents_more": more,
            } for s in self.sessions.by_id.values() for figures in [self._figures(s)] for agents, more in [self._companions(s)]]
            asking = self.requests[0].question if self.requests else None
            keys = sorted(([f"option{i}" for i in range(1, len(asking["options"]) + 1)]
                           + (["allow"] if asking.get("multiSelect") else []) if asking
                           else ["allow", "deny"] if self.requests else [])
                          + (["cancel"] if self._talking or self._transcribing or self._pending or current or self._unsendable()
                             or self._asides or self._asked() or self._stoppable() else [])
                          + (["focus_next", "focus_prev"] if len(self.sessions.by_id) > 1 else [])
                          # One session of several; with one alone the mute key says the same. Kept
                          # while any is muted, so that the last one left can be given its voice back.
                          + (["mute_session"] if len(self.sessions.by_id) > 1 or any(s.muted for s in self.sessions.by_id.values()) else [])
                          + (["jump"] if self._showable(self._target()) else [])
                          + (["clear"] if self._clearable_here(self._target()) else [])
                          + (["new_session"] if self._can_open() else [])
                          + (["end_session"] if self._endable_here(self._target()) else [])
                          + (["mode_session"] if self._modable(self._target()) else []))
            now = time.time()
            # Newest first, and up to four lines of each session: the overlay shows those of the
            # session under the mouse, so one that talks a lot must not push the others out.
            each, history = collections.Counter(), []
            # The overlay finds a session's lines by its name, and names come back (a new
            # "sidetone 2" would show an ended one's lines): a line of a session that has ended
            # is left out once a live one has its name.
            named = {s.name: s.id for s in self.sessions.by_id.values()}
            for e in reversed(self.history):
                if named.get(e["name"], e.get("session")) != e.get("session"):
                    continue
                if each[e["name"]] < 4 and len(history) < 24:
                    each[e["name"]] += 1
                    history.append({"ago": _ago(now - e["time"]) if self.cfg.history_time else "", "name": e["name"], "color": e.get("color", ""), "text": e["text"],
                                    "tokens": usage.tokens_text(e["tokens"]) if self.cfg.turn_tokens_history and e.get("tokens") else "",
                                    # How that turn ended (done, failed, needs_you, progress, aside), for a
                                    # mark in front of the line; and whether it was never heard to its end:
                                    # cut off, too old when its turn came, or replaced by a newer one.
                                    "kind": e.get("kind", ""),
                                    "missed": self.cfg.history_missed and not (e.get("heard") or e.get("shown") or id(e) in to_say)})
            new_keys, self._keys = keys != self._keys, keys
            bars = self._plan_bars()
            muted = self._muted()
            quiet = self._muted_sessions_line()
            new_rows, self._shown = (rows, history, bars, muted, quiet) != self._shown, (rows, history, bars, muted, quiet)
        if new_keys:  # claim allow/deny/cancel only while they can do something
            self.overlay.send({"type": "keys", "live": keys})
        if new_rows:
            self.overlay.send({"type": "state", "sessions": rows, "history": history, "usage": bars, "muted": muted,
                               "quiet": quiet, "sprite_layout": characters.LAYOUT})

    def _muted_sessions_line(self) -> dict | None:
        """The line that stays in the details while a session is muted by itself, under "Voice is
        muted" when that is there too: who is muted, and the key that gives the voice back. The key
        acts on the session in focus, so the line says it turns the voice on only while that one is
        muted, else that the session has to be selected first. Several muted: how many. Call with
        the lock held."""
        quiet = [s for s in self.sessions.by_id.values() if s.muted and not s.standin]
        if not quiet:
            return None
        focus = self._target()
        here = focus is not None and focus.muted
        key = self.cfg.overlay.get("hotkeys", {}).get("mute_session", "")
        if len(quiet) == 1:
            text, hint = f"{quiet[0].name} is muted", "turns it on" if here else "when selected"
        else:
            text, hint = f"{len(quiet)} sessions are muted", "turns this one on" if here else "when selected"
        return {"text": text, "hint": f"{key} {hint}" if key else ""}

    def _figures(self, s) -> dict:
        """What can be said in figures about a session right now. For each (see
        Config.row_metrics): how the right end of its row writes it ("" = not there), what
        it is called under the rows, the figure there, how much of a whole it is (0 to 1, for
        a small bar; None = no whole) and "warn" when that is nearly all of it. Call with the
        lock held."""
        working, waiting, found = s.state == "working", self._waiting_count(s.id), {}
        if s.tasks:
            done, of = sum(s.tasks.values()), len(s.tasks)
            found["tasks"] = (f"{done}/{of}", "Tasks", f"{done}/{of}", done / of, "")
        if working and s.turn_started:
            ran = _elapsed(time.monotonic() - s.turn_started)
            found["time"] = (ran, DETAIL_NAMES["time"], ran, None, "")
        elif s.turn_took is not None:
            found["time"] = ("", DETAIL_NAMES["time"], _elapsed(s.turn_took), None, "")
        if waiting:
            found["waiting"] = ("1 message waiting" if waiting == 1 else f"{waiting} messages waiting", "Waiting", str(waiting), None, "")
        if s.context is not None and context_mode(self.cfg) != "off":
            warn = float(self.cfg.overlay.get("context_warn") or 0)
            found["context"] = (f"context {s.context:.0f}%", "Context", f"{s.context:.0f}%", s.context / 100,
                                "warn" if warn and s.context >= warn else "")
        if s.turn_tokens:
            used = usage.tokens_text(s.turn_tokens)
            found["tokens"] = ("" if working else f"{used} {self.cfg.turn_tokens_label}".strip(),
                               DETAIL_NAMES["tokens"], used, None, "")
        how, t = self.cfg.turn_tokens, s.tally
        if t and how not in ("off", False, None) and t.tokens(how if isinstance(how, str) else "new"):
            used = usage.tokens_text(t.tokens(how if isinstance(how, str) else "new"))
            found["session_tokens"] = (used, DETAIL_NAMES["session_tokens"], used, None, "")
        if t:
            worked = t.seconds
            if working and s.turn_started:  # and the time since the last line written, or since the prompt
                began = time.time() - (time.monotonic() - s.turn_started)
                worked += max(0.0, time.time() - max(t.last or 0.0, began))
            if worked:
                found["session_time"] = (_elapsed(worked), DETAIL_NAMES["session_time"], _elapsed(worked), None, "")
        return found

    def _waiting_count(self, sid: str) -> int:
        return len(self.followups.get(sid, ())) if sid in self._waiting else 0

    def _flash(self, s, text: str, state: str | None = None) -> None:
        """Expand the overlay's dots into one line about this session for a few seconds."""
        if self.overlay:
            self.overlay.send({"type": "flash", "state": state or s.state, "name": s.name, "text": text,
                               "seconds": self.cfg.overlay.get("flash_seconds", 4)})

    def _voice_levels(self, u: Utterance, levels: list[float], step: float) -> None:
        """How loud the line being spoken is right now: the overlay draws it as a wave."""
        if not self.overlay or not u.session:
            return
        with self.lock:
            s = self.sessions.by_id.get(u.session)
            name = s.name if s else None
        if name:
            self.overlay.send({"type": "wave", "name": name, "levels": levels, "step": step})

    def _speech_changed(self, u: Utterance | None) -> None:
        """A line starts or ends: show it while it is heard, and mark which session is speaking."""
        # A voice's preview in the settings window: its ▶ shows a square to stop it while it plays.
        previewing = (u.voice or "").removeprefix("sample:") if u and u.src == "preview" else ""
        if previewing != getattr(self, "_previewing", ""):
            self._previewing = previewing
            if getattr(self, "_settings_open", False) and self.overlay:
                import settings as settings_mod
                self.overlay.send({"type": "settings", "open": True, "title": settings_mod.NAME, "sections": settings_mod.describe(self)})
        if u and u.session:
            with self.lock:
                s = self.sessions.by_id.get(u.session)
                if s:
                    # A follow-up answers whoever spoke last. Not while the talk key is held: moving
                    # the focus then moves who gets the words. Once the key is up they have their
                    # session (`talk_end`), so a line that starts while they are being worked out
                    # takes the focus like any other.
                    if u.kind not in ("allowed", "denied", "progress") and not self._talking:
                        if self.talk_target and self.talk_target != s.id:  # who had it, and since when it is gone
                            self._focus_lost = (self.talk_target, time.monotonic())
                        self.talk_target = s.id
                    kind = u.entry["kind"] if u.kind == "notice" and u.entry else u.kind  # said again: as it first looked
                    self._flash(s, u.text, FLASH_LOOK.get(kind, kind))
        level = self.cfg.other_volume / 100 if u else 1
        if self.overlay and (level < 1 or not u):  # other programs quieter while it is heard
            self.overlay.send({"type": "duck", "level": max(0.0, level)})
        self.publish()

    # --- helpers -----------------------------------------------------------------------------

    def _muted(self) -> bool:
        return os.path.exists(self.cfg.mute_file)

    def _quiet(self, s, kind: str) -> bool:
        """Whether a line of this session is shown and not said: the voice is off for everyone,
        or for this session alone (`Session.muted`). What a muted session says by itself is
        quiet: a turn's end, an error, a word on the way; and its asking for you too, unless
        `muted_asks` (on) lets that through. Answers to what you did to it ("Allowed.") are said."""
        if self._muted():
            return True
        return s.muted and (kind in ("done", "failed", "progress") or (kind == "needs_you" and not self.cfg.muted_asks))

    def _signal(self, name: str, s=None, words: str = "", lang: str = "") -> None:
        """Answer something the user did by voice: with a sound, played at once beside whatever
        is being spoken, or with `words` in the session's voice (see `Config.talk_feedback`),
        in the language of the summaries or else of `lang`, the one the words were heard in,
        where `base.FEEDBACK_WORDS` has them."""
        mode = self.cfg.talk_feedback
        if mode == "sound" and self.sounds:
            if not self._muted():
                self.sounds.play(name)
        elif mode != "none" and s and words:
            lang = base.fixed_language(self.cfg) or lang
            said = base.FEEDBACK_WORDS.get(words, {}).get(lang, words)
            self._say(s, said, "allowed", "follow-up", self._voice_for(s, lang) if said != words else None)

    def _end_unspoken(self, s) -> None:
        """A turn ended without its spoken line (`Config.unspoken_end`): mostly a reply that
        waits on background work, and every turn of a session that never had a typed prompt.
        Not while its turn is being stopped: "Stopped" says it. Call with the lock held."""
        mode = self.cfg.unspoken_end
        if mode in ("title", "sound") and self.sounds and not (self._quiet(s, "done") or s.id in self._stopping):
            self.sounds.play("done")
        if mode == "title":
            self._say(s, f"{self._who(s)} is {s.note}", "done", "stop")
        else:
            self._flash(s, s.note)

    def _say(self, s, text: str, kind: str, src: str, voice: str | None = None, shown: bool = False,
             label: str | None = None) -> None:
        """A line of a session: said in its voice, and kept in the history. `shown`: only
        shown at its light, as with its voice off (you know it already). `label`: what is
        said before it; None leaves that to the settings: who it is before what it asks
        (`ask_name`), else its name before every line or none (`label`)."""
        if label is None and kind == "needs_you" and self.cfg.ask_name:
            label = self._who(s)
        if s.id in self._stopping and kind in ("done", "progress"):
            log(self.cfg, "hub.log", f"stop [{s.id[:8]}] not spoken, its turn is being stopped: {text[:80]}")
            return
        s.last_speech = text
        entry = None
        if kind in ("done", "failed", "needs_you", "progress"):  # what a session said, not our own feedback
            entry = {"time": time.time(), "session": s.id, "name": s.name, "color": s.color,
                     "spoken_name": _spoken_name(s.name), "voice": voice or s.voice, "text": text, "kind": kind, "heard": False}
            self.history.append(entry)
        if shown or self._quiet(s, kind):
            self._flash(s, text, FLASH_LOOK.get(kind, kind))  # voice is off, or this session's is
            if entry:
                entry["shown"] = True  # read, not heard: nothing was missed
        else:
            # At the end of its own turn the state already says "done" here, while a request of
            # one of its agents is still open.
            self.speech.put(Utterance(text=text, voice=voice or s.voice, session=s.id, kind=kind, src=src, entry=entry, label=label),
                            keep_asks=self._asks(s))

    def _ask_over(self, s) -> None:
        """Its prompt was answered or its turn ended: what it asked is not said any more, waiting
        behind another line or half said. Its next line would replace the one waiting
        (`SpeechQueue.put`), but after a yes in the terminal none comes for a while, and a
        session muted alone queues none. Not on a step of one of its agents, which says nothing
        about the session's own dialog. Call with the lock held."""
        if not self._asks(s):
            self.speech.drop_session(s.id, spare=tuple(k for k in PRIORITY if k != "needs_you"))

    def _asks(self, s) -> bool:
        """The session needs you: by its state, or a request of one of its agents is open while
        its own turn works on or is over. Call with the lock held."""
        return s.state == "needs_you" or s.id in self._prompt_open or any(r.session == s.id for r in self.requests)

    def _who(self, s) -> str:
        """Who a session is, in a line said in English in its own voice: its title, or its
        name when the title is in a script that voice does not read (Chinese)."""
        who = base.name_to_say(s)
        return _spoken_name(s.name) if language.guess(who) in ("zh", "ja", "hi") else who

    def _spoken_without_hub(self, sid: str, speech: str) -> bool:
        """True if display.sh spoke this line itself while the hub was down (it leaves a marker)."""
        marker = os.path.join(self.cfg.state, ".state", f"{sid}.spoken")
        try:
            if not SAFE_ID.match(sid):
                return False
            with open(marker) as f:
                said = f.read()
            os.unlink(marker)
        except OSError:
            return False
        return said == speech

    def _label_for(self, u: Utterance) -> str:
        """The spoken project name, with `label: always`."""
        with self.lock:
            s = self.sessions.by_id.get(u.session)
        if s is None or self.cfg.label != "always":
            return ""
        return _spoken_name(s.name)

    def _voice_loaded(self, engine) -> None:
        """Say in the log where the voice is made (`voice_device`), and why not on the card when it was wanted."""
        running = getattr(engine, "running", "")
        if running:
            why = getattr(engine, "why_not_gpu", "")
            log(self.cfg, "hub.log", f"the voice is made on {running}" + (f" (not the graphics card: {why})" if why else ""))

    def _voice_failed(self, queue: SpeechQueue, error: Exception) -> None:
        """The chosen voice failed to load (a damaged model file, no memory for it); a system
        voice took over. Said once, so a quieter, plainer voice is not a mystery."""
        name = type(queue.engine).__name__
        log(self.cfg, "hub.log", f"the voice failed to load ({type(error).__name__}: {error}); using {name} instead")
        queue.put(Utterance(text="My main voice failed to load. The reason is in the hub log.",
                            voice=self.cfg.default_voice, kind="notice", src="hub"))

    def _log_speech(self, u: Utterance, label: str, waited: float, first: float | None, outcome: str) -> None:
        if u.entry is not None and outcome == "spoken" and first is not None:
            u.entry["heard"] = True
        timing = f"waited={waited * 1000:.0f}ms"
        if first is not None:
            timing += f" first_audio={first * 1000:.0f}ms"
        if u.heard is not None:  # measured on the speakers' own output
            timing += f" heard={u.heard * 1000:.0f}ms"
        said = f"{label}. {u.text}" if label else u.text
        log(self.cfg, "voice.log", f"[{u.session[:8] or 'cli'}] src={u.src} {outcome} voice={u.voice} {timing} speech={said}")


def main() -> int:
    cfg = Config.load()
    os.makedirs(cfg.run, mode=0o700, exist_ok=True)
    os.makedirs(cfg.state, exist_ok=True)
    lock = open(os.path.join(cfg.run, "hub.lock"), "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return 0  # another hub already owns the socket

    hub = Hub(cfg, make_engine(cfg.engine, cfg.kokoro_dir, cfg.speed, cfg.default_voice, cfg.voices_dir, cfg.voice_device))
    if not cfg.overlay.get("enabled"):
        hub.no_overlay = "turned off (overlay.enabled, or SIDETONE_OVERLAY=off)"
    elif not overlay_mod.Overlay.available():
        hub.no_overlay = "powershell.exe or wslpath not found: not WSL, or Windows' PATH is not passed in (appendWindowsPath)"
    if hub.no_overlay:
        log(cfg, "hub.log", f"no overlay: {hub.no_overlay}")
    else:
        script = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "overlay", "overlay.ps1")
        hub.overlay = overlay_mod.Overlay(script, cfg.overlay, on_message=hub.on_overlay,
                                          log=lambda line: log(cfg, "hub.log", line))
        folder = overlay_mod.windows_folder()
        if folder:  # beside the overlay's program, where Windows reads it
            hub.sheets.folder, hub.sheets.windows = os.path.join(folder, "characters"), overlay_mod.windows_path
        hub.sheets.log = lambda line: log(cfg, "hub.log", line)
        if Meter.available() and not isinstance(hub.speech.engine, NullEngine):
            hub.speech.meter = Meter()  # the overlay's voice wave follows the real sound
        hub.publish()  # starts the window now, so it is ready before the first session speaks
    if sounds_mod.Sounds.available() and not isinstance(hub.speech.engine, NullEngine):
        hub.sounds = sounds_mod.Sounds(cfg.sound_volume)
    base.set_volume(hub)
    if stt.Recorder.available() and stt.Transcriber.available():
        hub.recorder = stt.Recorder(cfg.mic_source)
        hub.recorder.on_chunk = hub._mic_heard
        hub.transcriber = stt.Transcriber(cfg.whisper_model, cfg.whisper_language, cfg.whisper_device, cfg.whisper_gpu_model)
    server = serve(hub, cfg.sock)
    events = serve_mode_events(hub, cfg.mode_events_port) if cfg.mode_events_port and cfg.mode_events_token else None
    stop = lambda *_: threading.Thread(target=server.shutdown, daemon=True).start()  # noqa: E731
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)

    def exit_when_idle() -> None:
        while cfg.idle_exit:
            time.sleep(30)
            with hub.lock:
                idle = not hub.sessions.by_id and time.monotonic() - hub.last_event > cfg.idle_exit
            if idle:
                log(cfg, "hub.log", "no sessions left, exiting")
                server.shutdown()
                return

    def keep_current() -> None:  # elapsed times and Claude Code's session files change without any event
        last = ""
        while True:
            time.sleep(1)
            try:
                hub.reconcile()
                hub.publish()
                last = ""
            except Exception:  # noqa: BLE001  one bad second must not freeze the overlay for good
                error = traceback.format_exc(limit=-3).strip()
                if error != last:  # once, not every second
                    log(cfg, "hub.log", f"updating the overlay failed: {error}")
                last = error

    threading.Thread(target=exit_when_idle, daemon=True).start()
    threading.Thread(target=keep_current, daemon=True).start()
    log(cfg, "hub.log", f"hub started pid={os.getpid()} engine={type(hub.speech.engine).__name__}")
    try:
        server.serve_forever()
    finally:
        if events:  # before the socket goes: a restart waits for that, and the next hub needs the port
            events.shutdown()
            events.server_close()
        hub.speech.close()
        hub.terminals.close()
        if hub.overlay:
            hub.overlay.stop()
        server.server_close()
        try:
            os.unlink(cfg.sock)
        except OSError:
            pass
        log(cfg, "hub.log", "hub stopped")
    return 0


if __name__ == "__main__":
    sys.exit(main())
