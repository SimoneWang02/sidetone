"""Push-to-talk and what follows from it: words on their way to a session, side questions,
taking words back and stopping a turn. A part of the hub (see hub.py).
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import threading
import time
import urllib.parse

import base
import claude_sessions
import usage
import stt
import terminal as terminal_mod
from tts import Utterance
from base import (aside_mode, interrupts, ASIDE_ASK, Aside, BUSY, Editor, Ending, Listener, OWN_SESSION, PROMPTING_MODES, Pending,
                  SAFE_ID, STEER, Sent, Stopping, TAKE_BACK, VOICE_AT_PROMPT, _end, _spoken_name, aside_question, log,
                  session_model, spoken_answer, spoken_verdict)

CLEAR_TWICE = 3.0  # seconds the clear key's question stays up for the second press
END_TWICE = 3.0  # the same for the end key
NEW_WAIT = 60.0  # seconds after the new-session key in which the first session to start is the one it opened
CLEAR_BUSY = "it is still working"  # why a clear cannot be typed yet, and waits
WINDOW_REST = 0.25  # seconds the focus rests on a session before its window comes up: turning the wheel past it does not
WINDOW_GAP = 1.0  # seconds a window asked for is handed to an editor between two requests; later, you may be elsewhere
SHOWN_ECHO = 1.0  # seconds in which the editor's report of a terminal the hub asked to the front is only that


class Talk:
    usage_ask = staticmethod(usage.ask)  # the call to Claude Code; the tests put their own in its place
    _usage_shown = False  # the overlay shows "Reading your usage" and nothing newer
    """The hub's methods for the talk and cancel keys. They use the hub's lock, sessions, speech and overlay."""

    # --- push-to-talk ------------------------------------------------------------------------

    def talk_start(self) -> bool:
        """The talk key went down: go quiet and record."""
        mic = self.recorder
        with self.lock:
            if self._talking or not mic:
                return False
            s = self._target()
            before, since = self._focus_lost
            if time.monotonic() - since < self.cfg.focus_reach_back and before in self.sessions.by_id:
                # Another session began to speak in the moment the key went down and took the
                # focus: the words are for the one that had it when you decided to speak.
                s = self.sessions.by_id[before]
            self._focus_lost = ("", 0.0)
            if not s:
                self._talk("failed", None, "No Claude session to talk to", seconds=2)
                return False
            self._talking, self._mic = time.monotonic(), mic
            self._sent = None  # speaking again: what went out before stays out
            self.talk_target = s.id  # the session shown as listening is the one that gets it
            self._at(s)
            if not (self._pending and self._pending.confirm):  # that one may be about to get its confirming tap
                self._cancel_pending()
                self._talk("listening", s)
        self.speech.pause()
        self.speech.drop_src("roll_call")  # it belongs to no session, so it would come back after your words, which may have changed what it says
        self._push_to_mute(True)  # first, so the call hears none of the first word
        mic.start()
        if self.transcriber:  # load the model while the user is still speaking
            threading.Thread(target=self.transcriber.load, daemon=True).start()
        self._unload_later()  # not in the middle of this hold
        self.publish()
        return True

    def talk_end(self) -> None:
        """The talk key came up. A hold is transcribed. A quick tap confirms the follow-up on
        screen if one is waiting for that, and otherwise picks the next session."""
        with self.lock:
            if not self._talking:
                return
            held, self._talking = time.monotonic() - self._talking, None
            confirming = self._pending if self._pending and self._pending.confirm else None
            tap, said_to, heard = held < base.TAP, None, None
            if not tap:
                # Who was listening when the key came up gets the words. Decided here, before
                # the tail of the recording and the second or two of turning it into text:
                # the focus may move on in that time, and the words must not follow it.
                said_to = self._target()
                self._cancel_pending()
                self._transcribing = True
                heard = self._heard = object()
                self._talk("transcribing", said_to)
        try:
            pcm = self._mic.stop(tail=0 if tap else self.cfg.talk_tail)
        except Exception:
            self._transcribing, self._heard = False, None
            raise
        finally:
            self._push_to_mute(False)
        # A line cut by the key is said again, unless you held the key to answer that very session.
        answering = said_to.id if said_to else ""
        if answering and any(u.session == answering and u.kind == "needs_you" for u in self.speech.waiting()):
            # Its prompt's line came while you were answering it. Said now, it would start
            # before the hub knows your words, and be cut by the yes, no or more they are.
            threading.Thread(target=self._resume_once_answered, args=(answering,), daemon=True).start()
        else:
            self.speech.resume(answering=answering)
        if tap and confirming:
            self._send(confirming)
        elif tap:
            with self.lock:
                ids = list(self.sessions.by_id) if self.cfg.talk_tap == "next" else []
                if ids:
                    self.talk_target = ids[(ids.index(self._target().id) + 1) % len(ids)]
                    self._at(self.sessions.by_id[self.talk_target])
                    self._talk("focus", self.sessions.by_id[self.talk_target], seconds=1.6)
                else:
                    # Nothing follows a tap, so nothing else would take "Release to send" away:
                    # it stayed on the light as if the key were still held.
                    self._talk(None)
            log(self.cfg, "hub.log", f"talk: a press of {held:.2f}s, too short to be a recording")
        else:
            threading.Thread(target=self._transcribe, args=(pcm, said_to.id if said_to else None, heard),
                             daemon=True).start()
        self.publish()

    def _unload_later(self) -> None:
        """Free the speech model's memory `whisper_unload_minutes` from now, counted again from
        each press of the talk key and each recording written down."""
        if self._unload:
            self._unload.cancel()
        if self.transcriber and self.cfg.whisper_unload_minutes:
            self._unload = threading.Timer(self.cfg.whisper_unload_minutes * 60, self.transcriber.unload)
            self._unload.daemon = True
            self._unload.start()

    def _resume_once_answered(self, sid: str) -> None:
        """Bring the voice back once the words said to `sid` are understood and dealt with (they
        drop its line if they answer it), or after `ANSWER_WAIT`: a speech model that loads
        first must not keep every session silent."""
        end = time.monotonic() + base.ANSWER_WAIT
        while time.monotonic() < end:
            with self.lock:
                pending = self._pending
                if self._talking or not (self._transcribing or (pending and pending.session == sid and not pending.confirm)):
                    break
            time.sleep(0.02)
        with self.lock:
            if not self._talking:  # held again meanwhile: the end of that hold brings it back
                self.speech.resume(answering=sid)

    def _keep_recording(self, pcm: bytes, text: str, language: str, session: str | None) -> None:
        """Saves a recording and what it was heard as (`keep_recordings`), for a voice model later."""
        import wave
        folder = os.path.join(self.cfg.state, "recordings")
        now = time.time()
        name = time.strftime("%Y-%m-%d_%H%M%S", time.localtime(now)) + f"_{int(now * 1000) % 1000:03d}.wav"
        try:
            os.makedirs(folder, mode=0o700, exist_ok=True)
            with wave.open(os.path.join(folder, name), "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(stt.RATE)
                w.writeframes(pcm)
            sess = self.sessions.by_id.get(session or "")
            line = {"file": name, "text": text, "language": language or self.cfg.whisper_language,
                    "seconds": round(len(pcm) / 2 / stt.RATE, 2), "time": time.strftime("%FT%T%z", time.localtime(now)),
                    "model": (getattr(self.transcriber, "running", "") or self.cfg.whisper_model).split(" on ")[0], "project": sess.name if sess else ""}
            with open(os.path.join(folder, "list.jsonl"), "a") as f:
                f.write(json.dumps(line, ensure_ascii=False) + "\n")
        except (OSError, wave.Error) as e:  # a full disk must not lose the words themselves
            log(self.cfg, "hub.log", f"talk: the recording could not be kept: {e}")

    def _transcribe(self, pcm: bytes, session: str | None = None, job: object | None = None) -> None:
        started = time.monotonic()
        try:
            if self.transcriber:
                self.transcriber.lean = self.cfg.whisper_lean
                self.transcriber.mixed = self.cfg.whisper_mixed
                self.transcriber.mixed_cpu_max = self.cfg.whisper_mixed_cpu_max
                self.transcriber.unsure = self.cfg.whisper_unsure
            text = self.transcriber.transcribe(pcm) if self.transcriber else ""
        except Exception as e:  # a broken model must not take the hub down
            log(self.cfg, "hub.log", f"transcription failed: {e}")
            text = ""
        # Read now: the transcriber is shared, and the next recording's words replace these.
        heard, marked = (getattr(self.transcriber, "heard", ""), getattr(self.transcriber, "marked", "")) if text else ("", "")
        running = getattr(self.transcriber, "running", "")
        if running and running != getattr(self, "_running_said", ""):  # once each time it changes
            self._running_said = running
            why = getattr(self.transcriber, "why_not_gpu", "")
            log(self.cfg, "hub.log", f"talk: speech model {running}" + (f" (not the graphics card: {why})" if why else ""))
        leaned = " (leaned to it: unsure, and the last language)" if text and getattr(self.transcriber, "leaned", False) else ""
        if text and getattr(self.transcriber, "parts", None):
            leaned = f" (mixed: {', '.join(self.transcriber.parts)})"
        log(self.cfg, "hub.log", f"talk: {len(pcm) / 2 / stt.RATE:.1f}s recorded, peak level {stt.loudness(pcm):.2f}, "
                                 f"transcribed in {time.monotonic() - started:.1f}s"
                                 f"{' as ' + heard if heard else ''}{leaned}: {text or '(nothing heard)'}")
        if text and self.cfg.keep_recordings:
            self._keep_recording(pcm, text, heard, session)
        self._unload_later()
        if job is not None and self._heard is not job:  # the cancel key, while this was being worked out
            log(self.cfg, "hub.log", "talk: cancelled before it was sent")
            return
        try:
            said_to = self.sessions.by_id.get(session or "")
            if not text:
                self._talk("failed", said_to or self._target(), "Didn't catch that", seconds=2)
                self._signal("failed")
            elif session and not said_to:  # it ended while the words were being worked out
                self._talk("failed", None, "That session is gone, not sent", seconds=2.5)
                self._signal("failed")
                log(self.cfg, "hub.log", f"follow-up [{session[:8]}] not sent: the session is gone")
            else:
                self.follow_up(text, session, lang=heard, marked=marked)
        finally:
            if job is None or self._heard is job:
                self._transcribing, self._heard = False, None

    def follow_up(self, text: str, session: str | None = None, delay: float | None = None, lang: str = "",
                  marked: str = "") -> bool:
        """Show a follow-up, then send it to the session.

        A heard follow-up (no `delay` given) goes out after `followup_delay` (at once by default),
        or, with `followup_confirm` on, only after a confirming tap of the talk key. `lang`: the
        language the speech model heard it in, which a side question is answered in. `marked`:
        the same words with those the model was unsure of marked, which is what the session gets.
        """
        with self.lock:
            s = self.sessions.by_id.get(session) if session else self._target()
            if not s:
                return False
            self._cancel_pending()
            keys = self.cfg.overlay.get("hotkeys", {})
            confirm = delay is None and self._needs_confirmation(s)
            pending = self._pending = Pending(s.id, text, confirm, lang=lang, marked=marked)
            if confirm:
                hint = f"tap {keys.get('talk') or 'the talk key'} to send{base.gap(self.cfg, True)}{keys.get('cancel', '')} cancels"
                pending.timer = threading.Timer(base.CONFIRM_WINDOW, self._expire, args=(pending,))
            else:
                hint = f"{keys.get('cancel', '')} cancels" if keys.get("cancel") else ""
                pending.timer = threading.Timer(self.cfg.followup_delay if delay is None else delay,
                                                self._send, args=(pending,))
            # Words that go out at once ask nothing of you: they give way to a speaker as the
            # steps before and after them do, or the bubble would jump to them and back.
            at_once = not confirm and not (self.cfg.followup_delay if delay is None else delay)
            self._talk("ready", s, text, hint, quiet=at_once and not self.cfg.overlay.get("sent_first"))
            pending.timer.daemon = True
            pending.timer.start()
        self.publish()
        return True

    def _send(self, pending: Pending) -> None:
        with self.lock:
            if self._pending is not pending:
                return  # cancelled or replaced meanwhile
            pending.timer.cancel()
            self._pending = None
            s = self.sessions.by_id.get(pending.session)
            if not s:
                self._talk(None)
                return
            question = self._aside_question(s, pending.text)
            if self.cfg.clear_by_voice and base.asks_to_clear(pending.text, self.cfg.clear_words):
                self._clear_chat(s, pending.text)
            elif self.cfg.usage_by_voice and (asked := usage.asked(pending.text))[0]:
                self._ask_usage(s, pending.text, *asked)
            elif question:
                self._ask_aside(s, pending.text, question, pending.lang)
            else:
                self._hand_over(s, pending.text, pending.lang, pending.marked)
        self.publish()

    # --- clearing a conversation -------------------------------------------------------------

    def _clear_chat(self, s, text: str) -> None:
        """Words that order the conversation cleared: the session does not get them, its
        editor types /clear into its terminal (see `Config.clear_by_voice`). Call with the
        lock held."""
        why = self._cannot_clear(s)
        if why == CLEAR_BUSY:  # it is in a turn: cleared as soon as that ends (`_clear_when_done`)
            self._clear_after[s.id] = time.monotonic()
            self._talk("queued", s, text, seconds=3.5)
            self._signal("queued", s, "Clears when it is done.")
            log(self.cfg, "hub.log", f"clear [{s.id[:8]}] waits for the end of its turn: {text[:80]}")
            return
        if why:
            self._not_cleared(s, why, text)
            return
        if s.id in self._clearing:
            # Typed already and not yet seen done: a second /clear would land in the next
            # conversation and clear that one too (the author said it twice, 2026-11-19).
            if self._show_clearing(s):
                self._talk(None)  # the words leave the light: the banner says it
            else:
                self._talk("sent", s, "Already clearing", seconds=2.5)
            log(self.cfg, "hub.log", f"clear [{s.id[:8]}] already asked for, not typed again: {text[:80]}")
            return
        self._type_clear(s, text)

    def clear_key(self) -> None:
        """The clear key: pressed once it asks, with the key that confirms beside it; pressed
        again within `CLEAR_TWICE` it clears the session in focus as "clear the chat" does, and
        otherwise the question goes by itself (no cancel key needed). A conversation cleared by a
        stray press could not be had back."""
        with self.lock:
            s = self._target()
            if not s:
                return
            now, armed = time.monotonic(), self._clear_armed
            if s.id in self._clearing and self._show_clearing(s):  # nothing to ask: it is under way
                log(self.cfg, "hub.log", f"clear [{s.id[:8]}] already asked for, not typed again: the clear key")
            elif armed and armed[0] == s.id and now - armed[1] < CLEAR_TWICE:
                self._clear_armed = None
                log(self.cfg, "hub.log", f"clear [{s.id[:8]}] asked for with the clear key")
                self._clear_chat(s, "the clear key")
                if self.overlay and self._clear_shown != s.id:  # else its progress took the question's place
                    self.overlay.send({"type": "banner"})
            else:
                # Only the question on screen counts: the end key's, which this banner replaces, is
                # dropped (the author, 2026-11-22: clear asked, end asked, and the clear key again
                # cleared with no question on screen).
                self._clear_armed, self._end_armed, self._clear_shown = (s.id, now), None, ""
                # The first press is written down too: asked which key had closed a terminal, the
                # log could only name the second (2026-11-26).
                log(self.cfg, "hub.log", f"clear [{s.id[:8]}] \"Clear {s.name}?\" asked: the clear key, once")
                key = self.cfg.overlay.get("hotkeys", {}).get("clear", "")
                if self.overlay:
                    self.overlay.send({"type": "banner", "icon": "clear", "text": f"Clear {s.name}?",
                                       "hint": f"{key} to confirm" if key else "", "seconds": CLEAR_TWICE})
        self.publish()

    # --- opening and ending sessions -----------------------------------------------------------

    def new_session_key(self, task: str = "", cwd: str = "") -> bool:
        """The new-session key: the editor opens a terminal split beside the one of the session in
        focus, in that session's folder, and starts Claude Code in it (the extension types
        `claude` itself; the hub only names the folder and the terminal to sit beside). The
        session that starts there gets the focus. With no session, or one whose terminal is in no
        editor, a terminal of its own in any editor that can open one. With `terminal.new_session`
        "tab" it is always a terminal of its own: the hub names no terminal to sit beside (the
        extension from 0.5.0 takes that). `task`: words the session that starts gets as its first
        prompt (`sidetone new-session`). `cwd`: a folder to open it in instead, in the editor that
        has that folder open if one does (`sidetone new-session --in`). False: no editor could be asked."""
        with self.lock:
            s = self._target()
            tty = s.tty if s and s.tty else ""
            editors = [e for e in self.editors if e.opens and not e.wake.is_set()]
            editor = (next((e for e in editors if cwd and urllib.parse.unquote(e.folder).rstrip("/").endswith(cwd.rstrip("/"))), None)
                      or next((e for e in editors if tty in e.ttys), None) or next(iter(editors), None))
            if not editor:
                log(self.cfg, "hub.log", "new session not asked: no editor that can open one is waiting")
                return False
            beside = editor.ttys.get(tty) if self.cfg.terminal.get("new_session") != "tab" and not cwd else None
            cwd = cwd or (s.cwd if s else "")
            editor.open.append({"cwd": cwd, "beside": beside})
            editor.wake.set()
            self._opening = time.monotonic()
            self._opening_task = task
            if self.overlay and self.cfg.terminal.get("raise", True):  # a hidden window starts the terminal late
                name = urllib.parse.unquote(editor.folder.rstrip("/").rsplit("/", 1)[-1]).removesuffix(".code-workspace")
                self.overlay.send({"type": "raise", "name": name})
        log(self.cfg, "hub.log", f"new session asked of the editor, in {cwd or 'its own folder'}"
            + (f", beside the terminal of {s.name} ({tty})" if beside else ", in a tab of its own"))
        return True

    def end_session_key(self) -> None:
        """The end key: pressed once it asks, as the clear key does; pressed again within
        `END_TWICE` the editor ends the session in focus (Escape stops a turn, Ctrl+C empties a line
        half typed, /exit ends it: measured on a working session and an idle one, 2026-11-22) and,
        once Claude Code has ended it, closes its terminal. A session with work in the background
        is not ended by /exit: Claude Code asks first, in its terminal. `_end_held` then has the
        overlay ask in its place, and the key pressed once more answers it."""
        with self.lock:
            s = self._target()
            if not self._endable_here(s):
                return
            now, armed = time.monotonic(), self._end_armed
            mine = bool(armed and armed[0] == s.id)
            if mine and self._end_anyway and s.id in self._ending and now - armed[1] < base.END_ANYWAY:
                self._end_armed = None
                if self._asks_before_exit(s.id):
                    self._exit_anyway(s, "the end key, once more")
                    self._show_ending(s)
                else:  # answered in its terminal meanwhile: an Enter now would go to whatever is there
                    log(self.cfg, "hub.log", f"end [{s.id[:8]}] its question is gone from its terminal: nothing typed")
                    if self.overlay:
                        self.overlay.send({"type": "banner"})
            elif mine and not self._end_anyway and now - armed[1] < END_TWICE:
                self._end_armed = None
                editor = next(e for e in self.editors if e.opens and s.tty in e.ttys and not e.wake.is_set())
                editor.keys.append({"pid": editor.ttys[s.tty], "key": "exit"})
                editor.wake.set()
                self._ending[s.id] = Ending(s.tty, time.time())
                self._show_ending(s)
                log(self.cfg, "hub.log", f"end [{s.id[:8]}] /exit asked of the editor for its terminal ({s.tty}): the end key")
            else:
                # as the clear key's question
                self._end_armed, self._end_anyway, self._clear_armed, self._clear_shown = (s.id, now), False, None, ""
                log(self.cfg, "hub.log", f"end [{s.id[:8]}] \"End {s.name}?\" asked: the end key, once")
                key = self.cfg.overlay.get("hotkeys", {}).get("end_session", "")
                if self.overlay:
                    self.overlay.send({"type": "banner", "icon": "end", "text": f"End {s.name}?",
                                       "hint": f"{key} to confirm" if key else "", "seconds": END_TWICE})
        self.publish()

    def _show_ending(self, s) -> None:
        """The end key's question gives way to the banner that the end is under way
        (`end_progress`): the ring of a clear, until the session has ended ("Ended ...", from
        `_ended_by_key`) or goes on (`_not_ending`). Switched off, the question only goes. Call
        with the lock held."""
        if not self.overlay:
            return
        if not self.cfg.end_progress:
            self.overlay.send({"type": "banner"})
            return
        self._clear_shown = s.id
        self.overlay.send({"type": "banner", "icon": "clearing", "text": f"Ending {s.name}\u2026", "hint": "", "seconds": base.END_SHOWN})

    def _asks_before_exit(self, sid: str) -> bool:
        """Whether Claude Code is asking, right now, before it exits the session the end key
        had /exit typed into: its own file says it waits with a dialog open, since then (see
        `reconcile`). Call with the lock held."""
        ending, info = self._ending.get(sid), claude_sessions.read(self.cfg.sessions_dir).get(sid)
        return bool(ending and info and info["status"] == "waiting" and info["waiting_for"] == "dialog open"
                    and info["status_at"] >= ending.asked)

    def _end_held(self, sid: str) -> None:
        """/exit was typed and Claude Code asks first, in the terminal, as it does for a session
        with work in the background (a command, an agent, a watch): "Background work is running.
        The following will stop when you exit", then "Exit and stop tasks", "Move to background
        and exit" for some, and "Stay". Enter takes the first and Escape the last (measured
        2026-11-26, Claude Code 2.1.332, with a command left running). What happens then is
        `Config.end_background`: the overlay asks in its place ("ask"), the editor answers at
        once ("end"), or the question is left where it is and the overlay says so ("terminal",
        and with an editor that cannot type the answer). Called by `reconcile`, once for each
        time /exit was typed, with the lock held."""
        s, ending = self.sessions.by_id.get(sid), self._ending.get(sid)
        if not s or not ending:
            return
        how = self.cfg.end_background if self._can_confirm(ending.tty) else "terminal"
        log(self.cfg, "hub.log", f"end [{sid[:8]}] Claude Code asks before it exits (work in the background): "
            + {"ask": f"\"{s.name} has background work\" asked in its place",
               "end": "answered for you (end_background: end)"}.get(how, "left in its terminal"))
        if how == "end":
            self._exit_anyway(s, "end_background: end")
        elif how == "ask":
            self._end_armed, self._end_anyway, self._clear_armed, self._clear_shown = (sid, time.monotonic()), True, None, ""
            self._say(s, f"{self._who(s)} is still running something. Press again to end it.", "notice", "end")
            key = self.cfg.overlay.get("hotkeys", {}).get("end_session", "")
            if self.overlay:
                # The key on a line of its own ("below"): the two do not fit on one.
                self.overlay.send({"type": "banner", "icon": "end", "text": f"{s.name} has background work",
                                   "hint": f"{key} to end anyway" if key else "", "below": True, "seconds": base.END_ANYWAY})
        else:
            self._say(s, f"{self._who(s)} asks in its terminal before it ends.", "notice", "end")
            if self.overlay:
                self._clear_armed = self._end_armed = None  # its row takes the place of a question
                self._clear_shown = ""
                self.overlay.send({"type": "banner", "icon": "end", "text": f"{s.name} asks in its terminal", "hint": "", "seconds": 4})

    def _exit_anyway(self, s, why: str) -> None:
        """Have the editor type the Enter that takes "Exit and stop tasks", the first answer to
        what Claude Code asks before it exits with work in the background. Only for a session
        `_ending` has, whose file says the question is open. Call with the lock held."""
        tty = self._ending[s.id].tty
        for editor in self.editors:
            if editor.confirms and tty in editor.ttys and not editor.wake.is_set():
                editor.keys.append({"pid": editor.ttys[tty], "key": "confirm"})
                editor.wake.set()
                break
        else:  # its editor is between two requests: the next one is handed it
            self._editor_wanted.append(("confirm", tty, time.monotonic()))
        log(self.cfg, "hub.log", f"end [{s.id[:8]}] Enter (\"Exit and stop tasks\") asked of the editor for its terminal ({tty}): {why}")

    def _modable(self, s) -> bool:
        """Whether an editor can type Shift+Tab into this session's terminal now or in a moment
        (the mode key is claimed only then). Call with the lock held."""
        return bool(s and not s.standin and s.tty and (any(e.modes and s.tty in e.ttys for e in self.editors)
                                                        or time.monotonic() - self._modes_by.get(s.tty, base.NEVER) < base.EDITOR_GAP))

    def mode_key(self) -> str | None:
        """The mode key: Shift+Tab typed into the terminal of the session in focus, which moves
        it to its next permission mode, and that mode on its tag at once (`MODE_NEXT`): no notice,
        as the card's heading already shows it. Only
        while Claude Code's own file says it is at its prompt or working: in a dialog Shift+Tab
        answers it (in the plan's, it approved the plan). Returns the mode it now shows, or
        None when nothing was typed."""
        with self.lock:
            s = self._target()
            if not self._modable(s):
                return None
            info = claude_sessions.read(self.cfg.sessions_dir).get(s.id)
            if not info or info["status"] not in ("idle", "busy", "shell"):
                self._clear_armed = self._end_armed = None
                self._clear_shown = ""
                if self.overlay:
                    self.overlay.send({"type": "banner", "icon": "mode", "text": f"{s.name} is asking you something: answer it first",
                                       "seconds": 3})
                log(self.cfg, "hub.log", f"mode [{s.id[:8]}] not switched: its file says {info['status'] if info else 'nothing'}")
                return None
            for editor in self.editors:
                if editor.modes and s.tty in editor.ttys and not editor.wake.is_set():
                    editor.keys.append({"pid": editor.ttys[s.tty], "key": "mode"})
                    editor.wake.set()
                    break
            else:  # its editor is between two requests: the next one is handed it
                self._editor_wanted.append(("mode", s.tty, time.monotonic()))
            s.permission_mode = mode = base.MODE_NEXT.get(s.permission_mode, "default")
        log(self.cfg, "hub.log", f"mode [{s.id[:8]}] Shift+Tab asked of the editor, shown as {mode}")
        self.publish()
        return mode

    def _can_confirm(self, tty: str) -> bool:
        """Whether an editor can type that Enter into this terminal: one that holds it is waiting
        to be asked, or was a moment ago and is about to ask again. Call with the lock held."""
        return (any(e.confirms and tty in e.ttys for e in self.editors)
                or time.monotonic() - self._confirms_by.get(tty, base.NEVER) < base.EDITOR_GAP)

    def _not_ending(self, sid: str, done: str = "") -> str:
        """The /exit the end key had typed for `sid` no longer counts: it has ended, or it goes
        on ("Stay" in its terminal). The question the overlay asks in Claude Code's place goes,
        and so does "Ending ...", or it says `done` for a moment.
        Returns its terminal, or "" if the end key had not asked for it. Call with the lock held."""
        ending = self._ending.pop(sid, None)
        if not ending:
            return ""
        self._hide_clearing(sid, done)
        if self._end_anyway and self._end_armed and self._end_armed[0] == sid:
            self._end_armed = None
            if self.overlay:
                self.overlay.send({"type": "banner"})
        return ending.tty

    def _ended_by_key(self, sid: str) -> None:
        """A session ended: if the end key asked for it, its terminal is closed now. Call with
        the lock held."""
        s = self.sessions.by_id.get(sid)
        tty = self._not_ending(sid, f"Ended {s.name}" if s else "")
        if not tty:
            return
        for editor in self.editors:
            if editor.opens and tty in editor.ttys and not editor.wake.is_set():
                editor.close.append(editor.ttys[tty])
                editor.wake.set()
                break
        else:  # its editor is between two requests: the next one is handed it
            self._editor_wanted.append(("close", tty, time.monotonic()))
        log(self.cfg, "hub.log", f"end [{sid[:8]}] ended: its terminal ({tty}) asked closed")
        # Its own sound once it has really ended, as a clear has (or the words, in its voice).
        if self.cfg.talk_feedback == "sound" and self.sounds:
            if not self._muted():
                self.sounds.play("ended")
        elif self.cfg.talk_feedback != "none" and s and not self._muted():
            self.speech.put(Utterance(text="Session ended.", voice=s.voice, kind="allowed", src="follow-up"))

    def _can_open(self) -> bool:
        """The new-session key is claimed while an editor that can open a terminal is there."""
        return any(e.opens for e in self.editors) or time.monotonic() - self._opens_by < base.EDITOR_GAP

    def _endable_here(self, s) -> bool:
        """The end key is claimed only for a session whose terminal an editor can end and close."""
        return bool(s and s.tty and any(e.opens and s.tty in e.ttys for e in self.editors))

    def _clearable_here(self, s) -> bool:
        """The clear key is claimed only for a session whose terminal an editor can type into."""
        return bool(s and s.tty and any(e.clears and s.tty in e.ttys for e in self.editors))

    def _talk_held(self) -> bool:
        """Push-to-talk is under way (key held, words being worked out or waiting for a
        go-ahead): news that comes later must not take its sign off the overlay, which shows
        one step at a time. Call with the lock held."""
        return bool(self._talking or self._transcribing or self._pending)

    def _not_cleared(self, s, why: str, text: str, late: bool = False) -> None:
        if not (late and self._talk_held()):
            self._talk("failed", s, f"Not cleared: {why}", seconds=4)
        self._signal("failed")
        log(self.cfg, "hub.log", f"clear [{s.id[:8]}] not done, {why}: {text[:80]}")

    def _clear_when_done(self) -> bool:
        """A clear said during a turn: typed once the session is back at its prompt; given up
        when no editor can type it any more or the turn runs past `CLEAR_WAIT`. Called by
        `reconcile` each second with the lock held; true when something changed."""
        changed = False
        for sid, since in list(self._clear_after.items()):
            s = self.sessions.by_id.get(sid)
            why = self._cannot_clear(s) if s else "the session is gone"
            if why == CLEAR_BUSY and time.monotonic() - since < base.CLEAR_WAIT:
                continue
            del self._clear_after[sid]
            changed = True
            if not s:
                continue
            if not why:
                self._type_clear(s, "(said during its turn, which has ended)", late=True)
            else:
                self._not_cleared(s, "its turn ran too long" if why == CLEAR_BUSY else why, "(said during its turn)", late=True)
        return changed

    def _unclear(self, sid: str, why: str) -> None:
        """Forget a clear that waited for the end of a turn. Call with the lock held."""
        if self._clear_after.pop(sid, None) is not None:
            log(self.cfg, "hub.log", f"clear [{sid[:8]}] that waited for the end of its turn dropped: {why}")

    def _type_clear(self, s, text: str, late: bool = False) -> None:
        """`late`: typed when a turn it waited for ended, so maybe while you talk to another
        session; then its light is left as it is."""
        for editor in self.editors:
            if editor.clears and s.tty in editor.ttys and not editor.wake.is_set():
                editor.keys.append({"pid": editor.ttys[s.tty], "key": "clear"})
                editor.wake.set()
                break
        else:  # its editor is between two requests: the next one is handed it
            self._clear_wanted = (s.tty, time.monotonic())
        if not (late and self._talk_held()):
            # Nothing on the light: the arc winding back to 0 shows it is done, and "sent" is for
            # words that went to a session.
            self._talk(None)
        log(self.cfg, "hub.log", f"clear [{s.id[:8]}] /clear asked of the editor for its terminal ({s.tty}): {text[:80]}")
        old = self._clearing.pop(s.id, None)
        timers = (threading.Timer(base.CLEAR_SLOW, self._clear_slow, args=(s.id,)),
                  threading.Timer(base.CLEAR_CONFIRM, self._clear_late, args=(s.id,)))
        self._clearing[s.id] = (s.voice, timers)
        for timer in (old[1] if old else ()):
            timer.cancel()
        for timer in timers:
            timer.daemon = True
            timer.start()
        if not (late and self._talk_held()):
            self._show_clearing(s)

    def _show_clearing(self, s, slow: bool = False) -> bool:
        """The banner that a clear is under way (`clear_progress`), up until `_hide_clearing`.
        False: it is switched off, or there is no overlay. Call with the lock held."""
        if not (self.overlay and self.cfg.clear_progress):
            return False
        asked = self._clearing.get(s.id)
        slow = slow or bool(asked and not asked[1][0].is_alive())
        self._clear_shown = s.id
        self._clear_armed = self._end_armed = None  # it takes the place of a question, which no longer counts
        self.overlay.send({"type": "banner", "icon": "clearing", "text": f"Clearing {s.name}\u2026",
                           "hint": "waiting for the editor" if slow else "", "seconds": base.CLEAR_CONFIRM + 5})
        return True

    def _hide_clearing(self, sid: str, done: str = "") -> None:
        """The clear is over: its banner goes, or says `done` for a moment. Another banner that
        took its place stays. Call with the lock held."""
        if self._clear_shown != sid:
            return
        self._clear_shown = ""
        if self.overlay:
            self.overlay.send({"type": "banner", "icon": "cleared", "text": done, "hint": "", "seconds": 1.5} if done
                              else {"type": "banner"})

    def _clear_slow(self, sid: str) -> None:
        """Not done yet, when a clear usually is: its progress, if it is still up, says why."""
        with self.lock:
            s = self.sessions.by_id.get(sid)
            if s and sid in self._clearing and self._clear_shown == sid:
                self._show_clearing(s, slow=True)

    def _cleared(self, sid: str, by_clear: bool) -> None:
        """The conversation of `sid` ended. If /clear had been typed for it, that is the proof
        it worked (Claude Code ends it with the reason "clear" and starts a new one in the same
        terminal): the sound of "sent", or "Chat cleared." in its voice. Call with the lock held."""
        asked = self._clearing.pop(sid, None)
        if not asked:
            return
        for timer in asked[1]:
            timer.cancel()
        s = self.sessions.by_id.get(sid)
        self._hide_clearing(sid, f"Cleared {s.name}" if s and by_clear else "")
        if not by_clear:
            log(self.cfg, "hub.log", f"clear [{sid[:8]}] its session ended otherwise, not cleared")
            return
        log(self.cfg, "hub.log", f"clear [{sid[:8]}] done: Claude Code cleared the conversation")
        mode = self.cfg.talk_feedback
        if mode == "sound" and self.sounds:
            if not self._muted():
                self.sounds.play("cleared")
        elif mode != "none" and not self._muted():
            self.speech.put(Utterance(text="Chat cleared.", voice=asked[0], kind="allowed", src="follow-up"))

    def _clear_late(self, sid: str) -> None:
        """No sign of /clear having worked in `CLEAR_CONFIRM` seconds: said so on the light."""
        with self.lock:
            if not self._clearing.pop(sid, None):
                return
            self._hide_clearing(sid)
            s = self.sessions.by_id.get(sid)
            log(self.cfg, "hub.log", f"clear [{sid[:8]}] not seen done in {base.CLEAR_CONFIRM:.0f}s")
            if s and not self._talk_held():
                self._talk("failed", s, "Not cleared: the chat is still there", seconds=4)
            self._signal("failed")
        self.publish()

    def _cannot_clear(self, s) -> str:
        """Why /clear cannot be typed into this session's terminal now, or "". It goes with
        an Enter, which would answer whatever dialog is open there, and the hub cannot see a
        terminal: so only for a session that the hooks and Claude Code's own file both have
        at its prompt. Call with the lock held."""
        if not s.tty or not (any(e.clears and s.tty in e.ttys for e in self.editors)
                             or time.monotonic() - self._clears_by.get(s.tty, base.NEVER) < base.EDITOR_GAP):
            return "no editor to type it"
        if s.state in BUSY or s.id in self._stopping or any(r.session == s.id for r in self.requests):
            return CLEAR_BUSY
        info = claude_sessions.read(self.cfg.sessions_dir).get(s.id)
        if info and info.get("status") not in claude_sessions.AT_PROMPT:
            return CLEAR_BUSY
        return ""

    # --- the plan's usage --------------------------------------------------------------------

    def _ask_usage(self, s, text: str, what: str = "usage", lang: str = "en") -> None:
        """Words that ask how much of the plan is used, or how full this session's context is
        (`what`: usage, context or both): the hub answers them itself, aloud, in the language
        they were asked in, and no session gets them. Call with the lock held."""
        self._signal("sent", s)
        log(self.cfg, "hub.log", f"{'usage' if what != 'context' else 'context'} asked by voice: {text[:80]}")
        if what == "context":  # known already: said at once
            self._talk(None)
            self._say_aside(s, usage.say_context(s.context, lang), self._voice_for(s, lang))
            return
        self._talk("aside", s, text, "Reading your usage\u2026")
        self._usage_shown = True
        threading.Thread(target=self._answer_usage, args=(s.id, what, lang), daemon=True).start()

    def _answer_usage(self, sid: str, what: str = "usage", lang: str = "en") -> None:
        line = self.usage(lang=lang)["line"]
        with self.lock:
            if self._usage_shown:  # nothing newer is on screen
                self._talk(None)
            s = self.sessions.by_id.get(sid) or self._target()
            if s:
                if what == "both":
                    line += " " + usage.say_context(s.context, lang)
                # in that session's voice (or its voice for that language), without touching its own lines
                self._say_aside(s, line, self._voice_for(s, lang))
        self.publish()

    def usage(self, quiet: bool = False, lang: str = "en") -> dict:
        """The plan's usage as it is this moment, asked of Claude Code (about a second and a
        half, no model request): the sentence to say and the figures. They are kept for the
        overlay (`plan`). `quiet`: the regular reading, which is not worth a line in the log
        each time. Not to be called with the lock held."""
        started = time.monotonic()
        try:
            text, why = self.usage_ask(self.cfg.aside_claude, 20.0)
        except Exception as e:  # nothing here may take the hub down
            text, why = "", str(e)
        read = usage.parse(text)
        line = usage.say(read, lang)
        if why or not quiet:
            log(self.cfg, "hub.log", f"usage read in {time.monotonic() - started:.1f}s: {line}" + (f" ({why[:200]})" if why else ""))
        window = lambda w: {"used": w.used, "resets": w.resets} if w else None  # noqa: E731
        got = {"line": line, "five_hour": window(read.five_hour), "week": window(read.week),
               "models": {name: window(w) for name, w in read.models.items()}}
        if got["five_hour"] or got["week"]:  # a reading that failed leaves the last figures
            with self.lock:
                self.plan = got
        return got

    def _plan_due(self) -> None:
        """Read the plan's usage again for the overlay when the last reading is old enough."""
        if not (self.cfg.usage_shown and self.overlay and self.sessions.by_id):
            return
        now = time.monotonic()
        with self.lock:
            if self._plan_busy or now - self._plan_asked < max(30.0, float(self.cfg.usage_every)):
                return
            self._plan_busy, self._plan_asked = True, now

        def read() -> None:
            try:
                self.usage(quiet=True)
            finally:
                self._plan_busy = False
            self.publish()
        threading.Thread(target=read, name="usage", daemon=True).start()

    def _plan_bars(self) -> list:
        """The plan's usage for the foot of the overlay's card: [what, percent, "warn", "full" or "",
        when it starts again or ""].
        After the five hours and the week, the week of each model that has a figure of its
        own (`usage_models`: all, near = only from the warning on, none). `usage_labels`
        names the first two "5H" and "7D" or "5 hours" and "Week"."""
        plan = (self.plan if self.cfg.usage_shown else None) or {}
        warn = float(self.cfg.usage_warn or 0)
        near = lambda w: bool(warn and w["used"] >= warn)  # noqa: E731
        level = lambda w: "full" if w["used"] >= 100 else "warn" if near(w) else ""  # noqa: E731
        short = str(self.cfg.usage_labels).lower() != "long"
        bars = [[name, w] for name, w in (("5H" if short else "5 hours", plan.get("five_hour")),
                                          ("7D" if short else "Week", plan.get("week"))) if w]
        which = str(self.cfg.usage_models).lower()
        if bars and which in ("all", "near"):
            bars += [[name, w] for name, w in (plan.get("models") or {}).items() if w and (which == "all" or near(w))]
        resets = bool(self.cfg.usage_resets)
        return [[name, round(w["used"]), level(w),
                 usage.reset_shown(w.get("resets", ""), week=i > 0) if resets else ""]
                for i, (name, w) in enumerate(bars)]

    def _hand_over(self, s, text: str, lang: str = "", marked: str = "") -> None:
        """Words for a session go out: as the answer to the question it is asking, to its
        listener, or into the hub to wait for the end of its reply. `lang`: the language they
        were heard in, which a spoken "Sent." is said in. `marked`: the words as the session
        gets them, unsure ones marked; the screen and an answer to a question keep `text`.
        Call with the lock held."""
        shown = max(2.5, self.cfg.unsend_seconds)  # what went out, for as long as it can be taken back
        self._unclear(s.id, "words came after it")  # they are for this conversation; a clear first would lose them
        self._talk("sent", s, text, seconds=shown)
        asking = next((r for r in self.requests if r.session == s.id and r.question), None)
        if asking:  # it is waiting on a question, so these words are the answer to it
            self._answer(asking, text, "voice", echo=False)
            log(self.cfg, "hub.log", f"follow-up [{s.id[:8]}] given as the answer to its question")
            self._signal("sent", s, "Sent.", lang)
        else:
            prompt = next((r for r in self.requests if r.session == s.id), None)
            verdict = spoken_verdict(text) if prompt else None
            if verdict:  # a bare yes or no: the answer, as the allow and deny keys give it
                self._resolve(prompt, verdict, "voice")
                self.speech.drop_session(s.id)
                self._say(s, "Allowed." if verdict == "allow" else "Denied.",
                          "allowed" if verdict == "allow" else "denied", "decision")
                return
            if prompt and self.cfg.voice_at_prompt != "wait":
                # More to go on, said while it waits for a yes or no. A request can only be
                # allowed or refused, and Claude does not take a refusal's message for the
                # user's words, so: refused for now, its turn ended, and the words follow as
                # the next message, which it builds on with all it knows of the task.
                prompt.message = VOICE_AT_PROMPT
                self._resolve(prompt, "deny", "voice: more details follow")
                self._stop_turn(s)
            listener = self._deliver(s, marked or text)
            if not listener:
                self._talk("queued", s, text, seconds=max(3.5, shown))
            log(self.cfg, "hub.log", f"follow-up [{s.id[:8]}] {'sent' if listener else 'waiting for the session to stop'}")
            self._signal("sent" if listener else "queued", s, "Sent." if listener else "Queued.", lang)
        # The take-back key finds the words in `followups` by what was delivered.
        self._sent = Sent(s.id, text if asking else marked or text, time.monotonic(), answer=bool(asking))
        if self.cfg.unsend_seconds > 0:
            done = threading.Timer(self.cfg.unsend_seconds + 0.05, self.publish)  # gives the cancel key back
            done.daemon = True
            done.start()

    # --- side questions ----------------------------------------------------------------------

    def _aside_question(self, s, text: str) -> str:
        """The question in words that are a side question for this session right now, else ""."""
        mode = aside_mode(self.cfg)
        if mode not in ("busy", "always") or (mode == "busy" and s.state not in BUSY):
            return ""
        return aside_question(text, self.cfg.aside_words) if SAFE_ID.match(s.id) else ""

    def _ask_aside(self, s, text: str, question: str, lang: str = "") -> None:
        """Have a throwaway copy of the session answer a side question, in the language it was
        heard in, or the one chosen in `reply_language`. Call with the lock held."""
        self._drop_aside(self._asides.get(s.id))  # a newer question for the same session replaces the older
        fixed = base.fixed_language(self.cfg)
        lang = ("" if fixed == "en" else fixed) if fixed else lang
        aside = self._asides[s.id] = Aside(s.id, text, lang=lang)
        self._talk("aside", s, text, "Answering on the side\u2026")
        self._aside_shown = aside
        self._signal("sent", s)
        log(self.cfg, "hub.log", f"side question [{s.id[:8]}] asked: {question[:120]}")
        threading.Thread(target=self._answer_aside, args=(aside, s.cwd, question), daemon=True).start()

    def _answer_aside(self, aside: Aside, cwd: str, question: str) -> None:
        started = time.monotonic()
        try:
            answer, why = self.aside_run(aside, cwd, question)
        except Exception as e:  # no such program, no such folder
            answer, why = "", str(e)
        took = time.monotonic() - started
        with self.lock:
            if self._asides.get(aside.session) is aside:
                del self._asides[aside.session]
            shown, s = self._aside_shown is aside, self.sessions.by_id.get(aside.session)
            if shown:
                self._talk(None)
            if aside.dropped or not s:
                pass  # taken back, replaced by a newer one, or the session ended
            elif answer:
                log(self.cfg, "hub.log", f"side question [{s.id[:8]}] answered in {took:.1f}s")
                self._say_aside(s, answer, self._voice_for(s, aside.lang, answer))
            else:  # the words are not lost: the session gets them like any others
                log(self.cfg, "hub.log", f"side question [{s.id[:8]}] not answered after {took:.1f}s ({why[:200]}); "
                                         "the words go to the session instead")
                if shown:
                    self._hand_over(s, aside.text, aside.lang)
                else:  # push-to-talk is showing something newer: hand them over without a sign
                    self._deliver(s, aside.text)
        self.publish()

    def aside_run(self, aside: Aside, cwd: str, question: str) -> tuple[str, str]:
        """Ask a copy of the session and wait for it: (the answer, "") or ("", why there is none).

        `--resume` with `--fork-session` reads the session's record up to this moment under a
        new id, and `--no-session-persistence` keeps no record of the copy, so the session is
        not touched. Hooks are off for the copy: it must neither speak nor show up here as a
        session. Measured on a session in the middle of a turn: an answer in about 5 s.

        On the session's own model (`aside_model: session`) the request must begin exactly as
        the session's own requests do, or what the session has saved is not reused: same
        model, same effort, same tools. So no tool is taken away (measured: `--tools ""` and
        `--disallowedTools` both make the copy read everything anew, and so does plan mode
        for a part). Rules that make every acting tool ask keep the reuse, and asking is a
        refusal where nobody can answer: a copy told to run a command was refused."""
        program = self.cfg.aside_claude or shutil.which("claude") or os.path.expanduser("~/.local/bin/claude")
        cmd = [program, "-p", "--resume", aside.session, "--fork-session", "--no-session-persistence"]
        env = {k: v for k, v in os.environ.items() if not OWN_SESSION.match(k)}
        if self.cfg.aside_model in ("", "session"):
            model, effort = session_model(self.cfg.projects_dir, aside.session)
            cmd += ["--permission-mode", "default",
                    "--settings", json.dumps({"disableAllHooks": True, "permissions": {"ask": ASIDE_ASK}})]
            cmd += ["--model", model] if model else []
            cmd += ["--effort", effort] if effort else []
        else:
            cmd += ["--settings", '{"disableAllHooks": true}', "--strict-mcp-config", "--tools", "",
                    "--model", self.cfg.aside_model]
            # Another model reads the whole conversation once and is gone. Saving it for reuse
            # costs up to twice the price of reading it, and a second question seconds later was
            # measured not to reuse it: 16 cents with the saving against 10 without.
            env["DISABLE_PROMPT_CACHING"] = "1"
        with self.lock:
            if aside.dropped:
                return "", "dropped"
            aside.proc = subprocess.Popen(cmd + ["--", base.aside_prompt(question, aside.lang)], cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                          start_new_session=True)
        try:
            out, err = aside.proc.communicate(timeout=self.cfg.aside_timeout)
        except subprocess.TimeoutExpired:
            _end(aside.proc)
            aside.proc.communicate()
            return "", f"no answer in {self.cfg.aside_timeout:.0f}s"
        if aside.proc.returncode != 0:
            return "", (err or out).strip() or f"exit {aside.proc.returncode}"
        return spoken_answer(out), "" if out.strip() else "an empty answer"

    def _say_aside(self, s, answer: str, voice: str | None = None) -> None:
        """Say the answer in the session's voice (or `voice`, its voice for another language). It is not what the session said, so it neither
        replaces the session's waiting line nor is replaced by it; it is in the history, so the
        repeat key and catching up have it. Call with the lock held."""
        entry = {"time": time.time(), "session": s.id, "name": s.name, "color": s.color,
                 "spoken_name": _spoken_name(s.name), "voice": voice or s.voice, "text": answer, "kind": "aside", "heard": False}
        self.history.append(entry)
        if self._muted():
            self._flash(s, answer)  # voice is off
            entry["shown"] = True
        else:
            self.speech.put(Utterance(text=answer, voice=voice or s.voice, session=s.id, kind="notice", src="aside", entry=entry))

    def _drop_aside(self, aside: Aside | None) -> bool:
        """Stop waiting for a side question's answer. Call with the lock held."""
        if not aside or aside.dropped:
            return False
        aside.dropped = True
        if aside.proc:
            _end(aside.proc)
        return True

    def _in_turn(self, s) -> bool:
        """Whether a turn of the session's own runs, so that words for it wait. Not while it
        only shows a step of an agent in the background (`Session.resting`): it takes words at
        its prompt then (measured: woken 0.15 s after them), and left for its next step they
        went to the agent, whose step it was."""
        return s.state in BUSY and not s.resting

    def _deliver(self, s, text: str) -> bool:
        """Hand words to a session. True: its listener has them now. False: they wait in the
        hub. Call with the lock held."""
        self.followups.setdefault(s.id, []).append(text)
        self._keep_followups()
        # A session has a listener all the time (see listen.sh), also in the middle of
        # a reply; then the words wait and it gets them right after (see reconcile).
        listener = self.listeners.get(s.id) if not self._in_turn(s) else None
        if listener:
            listener.wake.set()
        else:
            self._waiting.add(s.id)
            self._leave_for_step(s.id)
        return bool(listener)

    # --- words for a busy session's next step ------------------------------------------------

    def _steer_file(self, sid: str) -> str:
        return os.path.join(self.cfg.run, "steer", sid)

    def _clear_steer(self) -> None:
        try:
            for name in os.listdir(os.path.join(self.cfg.run, "steer")):
                os.unlink(os.path.join(self.cfg.run, "steer", name))
        except OSError:
            pass

    def _leave_for_step(self, sid: str) -> None:
        """Put the words waiting for a busy session where its hook (hooks/stop.sh) finds them
        after the step it is on: Claude reads them then, within the same reply, instead of at
        its end. They stay in followups until the hook has taken them, so the cancel key can
        still take them back. Call with the lock held."""
        self._sync_steer(sid)
        texts = [t for t in self.followups.get(sid, []) if t != TAKE_BACK]
        if not texts or self.cfg.followup_when != "step" or not SAFE_ID.match(sid):
            return
        path = self._steer_file(sid)
        try:
            os.makedirs(os.path.dirname(path), mode=0o700, exist_ok=True)
            with os.fdopen(os.open(path + ".tmp", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
                f.write(STEER.format(text=" ".join(texts)))
            os.replace(path + ".tmp", path)
        except OSError as e:
            log(self.cfg, "hub.log", f"could not leave words for [{sid[:8]}]'s next step: {e}")
            return
        self._steering[sid] = texts

    def _sync_steer(self, sid: str) -> bool:
        """Take back the words left for a session's next step, if its hook has not taken them.
        True: they were still there (the file is gone now, the words stay in followups). False:
        the session has them, so they leave followups. Call with the lock held."""
        given = self._steering.pop(sid, None)
        if not given:
            return True
        path = self._steer_file(sid)
        claimed = os.path.join(os.path.dirname(path), f".{sid}.hub")  # the hook takes it the same way
        try:
            os.rename(path, claimed)
            os.unlink(claimed)
            return True
        except OSError:
            pass
        waiting = self.followups.get(sid, [])
        for text in given:
            if text in waiting:
                waiting.remove(text)
        if not waiting:
            self.followups.pop(sid, None)
            self._waiting.discard(sid)
        self._keep_followups()
        self._handed(sid, given)
        log(self.cfg, "hub.log", f"follow-up [{sid[:8]}] read by the session after a step")
        return False

    def _steered(self, sid: str) -> None:
        """A step of a session that had words left for it: if its hook took them, show it."""
        if sid in self._steering and not os.path.exists(self._steer_file(sid)):
            given = " ".join(self._steering.get(sid, []))
            if not self._sync_steer(sid):
                s = self.sessions.by_id.get(sid)
                if s and not (self._talking or self._transcribing or self._pending):
                    self._talk("sent", s, given, seconds=2.5, quiet=True)

    def _said_file(self, sid: str) -> str:
        return os.path.join(self.cfg.run, "said", sid)

    def _clear_said(self) -> None:
        try:
            for name in os.listdir(os.path.join(self.cfg.run, "said")):
                os.unlink(os.path.join(self.cfg.run, "said", name))
        except OSError:
            pass

    def _handed(self, sid: str, texts: list[str]) -> None:
        """A session has just been given these words of yours. With words_in_terminal they are
        kept to be written above the next lines its terminal shows (`on_display`), and a file
        named after the session tells hooks/display.sh to ask the hub about lines with no speak
        tag too: the reply may begin with other words, or have no tag at all with the voice
        off. One line for all of them, as Claude is given them; not the hub's own "ignore the
        last thing I said". The turn they start, or join, is one of yours (`Session.yours`).
        Call with the lock held."""
        text = " ".join(word for t in texts if t != TAKE_BACK for word in t.split())
        s = self.sessions.by_id.get(sid)
        if text and s:
            s.yours = True
        if not text or not self.cfg.words_in_terminal or not SAFE_ID.match(sid):
            return
        self._said.setdefault(sid, []).append(text)
        path = self._said_file(sid)
        try:
            os.makedirs(os.path.dirname(path), mode=0o700, exist_ok=True)
            os.close(os.open(path, os.O_WRONLY | os.O_CREAT, 0o600))
        except OSError as e:  # then they are shown with the spoken line, which the hook always sends
            log(self.cfg, "hub.log", f"could not mark [{sid[:8]}] as having words to show: {e}")

    def _shown_said(self, sid: str) -> list[str]:
        """Your words a session was handed and has not shown: they are being shown now, or are
        not wanted any more (a prompt was typed, the session ended). Call with the lock held."""
        said = self._said.pop(sid, [])
        if said:
            try:
                os.unlink(self._said_file(sid))
            except OSError:
                pass
        return said

    def _unsendable(self) -> Sent | None:
        """The follow-up the cancel key would take back right now, if any: one still waiting in
        the hub for a busy session, however long ago it went, or one the session got in the
        last `unsend_seconds`, which is then stopped (it would be anyway, by `cancel_stops`)."""
        sent = self._sent
        if not sent:
            return None
        if time.monotonic() - sent.at < self.cfg.unsend_seconds:
            return sent
        return sent if not sent.answer and sent.text in self.followups.get(sent.session, []) else None

    def _take_back(self) -> bool:
        """The cancel key shortly after sending: words still waiting in the hub are removed;
        words the session already has cannot be, so it is told to ignore them. Call with the
        lock held."""
        sent, self._sent = self._unsendable(), None
        s = self.sessions.by_id.get(sent.session) if sent else None
        if not s:
            return False
        self._sync_steer(s.id)  # left for its next step: back in the hub's hands, or already read
        waiting = self.followups.get(s.id, [])
        after = f"{time.monotonic() - sent.at:.1f} s after it went out"  # the log's own times are whole seconds
        if not sent.answer and sent.text in waiting:
            del waiting[len(waiting) - 1 - waiting[::-1].index(sent.text)]
            if not waiting:
                self.followups.pop(s.id, None)
                self._waiting.discard(s.id)
            self._keep_followups()
            self._leave_for_step(s.id)  # what else was waiting goes back for its next step
            self._talk("failed", s, "Taken back", seconds=2)
            log(self.cfg, "hub.log", f"follow-up [{s.id[:8]}] taken back {after}, before the session got it")
        elif interrupts(self.cfg) and self._stop_turn(s):
            self._talk("stopped", s, "Taken back: stopping it")
            log(self.cfg, "hub.log", f"follow-up [{s.id[:8]}] taken back {after}, when the session had it: its turn is being stopped")
        else:
            self._deliver(s, TAKE_BACK)
            self._talk("failed", s, "Taken back: it is told to ignore that", seconds=3)
            log(self.cfg, "hub.log", f"follow-up [{s.id[:8]}] taken back {after}, when the session had it: told to ignore it")
        self._signal("failed")
        return True

    # --- stopping a turn ---------------------------------------------------------------------

    def _stop_file(self, sid: str, mark: str = "") -> str:
        """A session's file for hooks/stop.sh, or with `mark` one of those beside it ("+" is in
        no session id): "+all" refuses every step under its id for as long as it is there."""
        return os.path.join(self.cfg.run, "stop", sid + mark)

    def _own_step_refused(self, sid: str, stopping: Stopping) -> bool:
        """Whether hooks/stop.sh has refused a step of the session's own since the last look,
        which ended the turn it was in: the hook took the session's file. The file is put
        back, for the end of a later turn to be seen too while the stop is on. Call with the
        lock held."""
        if os.path.exists(self._stop_file(sid)):
            return False
        if not stopping.told:
            stopping.told = True
            log(self.cfg, "hub.log", f"stop [{sid[:8]}] its turn was ended {time.monotonic() - stopping.at:.1f} s after the key")
        try:
            os.close(os.open(self._stop_file(sid), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600))
        except OSError:
            pass
        return True

    def _stopped_agents(self, sid: str) -> dict:
        """The agents of a session that hooks/stop.sh has refused a step, which ends them, and
        when (time.time). It leaves a file for each: no event reports that end (measured,
        Claude Code 2.1.339)."""
        ended = {}
        try:
            for name in os.listdir(os.path.join(self.cfg.run, "stop")):
                if name.startswith(sid + "+") and name.endswith(".ended"):
                    ended[name[len(sid) + 1:-len(".ended")]] = os.stat(self._stop_file(sid, name[len(sid):])).st_mtime
        except OSError:
            pass
        return ended

    def _stop_turn(self, s) -> bool:
        """Ask a session to end the turn it is in, and its agents to end. Nothing outside a
        terminal can press Esc in it, and a signal ends the whole session, so files named
        after the session are left for hooks/stop.sh, which then refuses every step under
        the session's id, at its next tool call or as the one that is running finishes: its
        own, which ends the turn, and its agents', which ends them. The hook takes the
        session's own file as it refuses a step of its own (`_own_step_refused`); "+all" stays
        until `reconcile` has seen the turn and every agent end. Until then the session is not
        spoken for: what it says about that turn is not wanted. Call with the lock held."""
        if not SAFE_ID.match(s.id):
            return False
        try:
            os.makedirs(os.path.dirname(self._stop_file(s.id)), mode=0o700, exist_ok=True)
            for mark in ("", "+all"):  # in this order: without the first, "+all" says its own step was refused
                os.close(os.open(self._stop_file(s.id, mark), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600))
        except OSError:
            return False
        # Escape ends a turn, and closes a dialog; at a prompt where nothing is asked it does neither.
        self._stopping[s.id] = Stopping(time.monotonic(), s.state in BUSY,
                                        (self._in_turn(s) or s.state == "needs_you") and self._press(s),
                                        agents=any(not a.done for a in s.agents.values()))
        self.speech.drop_session(s.id)
        return True

    def _press(self, s, key: str = "escape") -> bool:
        """Have the editor type a key into the session's terminal, if an editor that holds
        that terminal is waiting to be asked. One Escape interrupts a session that is working
        (measured: so does one Ctrl+C, but a second Ctrl+C closes the session, and a second
        Escape at an idle prompt opens its rewind list), so it is asked for once, and only of
        a session in the middle of a turn. Call with the lock held."""
        if not self.cfg.stop_at_once or not s.tty:
            return False
        for editor in self.editors:
            if s.tty in editor.ttys and not editor.wake.is_set():
                editor.keys.append({"pid": editor.ttys[s.tty], "key": key})
                editor.wake.set()
                log(self.cfg, "hub.log", f"stop [{s.id[:8]}] {key} asked of the editor for its terminal ({s.tty})")
                return True
        return False

    def editor_waits(self, pids: list, shows: bool = False, clears: bool = False, opens: bool = False,
                     theme: str = "", windows: bool = False, folder: str = "", confirms: bool = False,
                     modes: bool = False) -> Editor:
        """An editor's window asks to be told when a key is wanted in one of its terminals,
        which it names by the process each one runs (its shell). `shows`: it can also bring
        one of them to the front. `clears`: it can also type /clear into one. `opens`: it can
        also open a terminal with a new session, end a session and close its terminal.
        `theme`: "light" or "dark", what its terminals' tint is mixed into. `windows`: it can
        also bring up another window of the editor. `folder`: what its own window has open.
        `confirms`: it can also type the Enter that answers what Claude Code asks before it
        exits with work in the background. `modes`: it can also type Shift+Tab."""
        ttys = {tty: pid for pid in pids for tty in [terminal_mod.tty_of(pid)] if tty}
        editor = Editor(ttys, shows=shows, clears=clears, opens=opens, windows=windows, confirms=confirms, modes=modes, folder=folder)
        repaint = False
        with self.lock:
            self.editors.append(editor)
            if theme in ("light", "dark"):
                light = self.terminals.light
                now = (light | set(ttys)) if theme == "light" else (light - set(ttys))
                repaint = now != light
                self.terminals.light = now
            for tty in ttys:
                self._folders[tty] = folder
            if windows and time.monotonic() - self._window_wanted[1] < WINDOW_GAP:  # asked for between two requests
                editor.window = self._window_wanted[0]
                editor.wake.set()
            if opens or modes:
                now, kept = time.monotonic(), []
                for what, tty, since in self._editor_wanted:
                    if now - since >= base.EDITOR_GAP:
                        continue
                    if what == "close" and opens and tty in ttys:
                        editor.close.append(ttys[tty])
                        editor.wake.set()
                    elif what in ("confirm", "mode") and (confirms if what == "confirm" else modes) and tty in ttys:
                        editor.keys.append({"pid": ttys[tty], "key": what})
                        editor.wake.set()
                    else:
                        kept.append((what, tty, since))
                self._editor_wanted = kept
            if clears:
                tty, since = self._clear_wanted
                if tty in ttys and time.monotonic() - since < base.EDITOR_GAP:  # asked for between two requests
                    editor.keys.append({"pid": ttys[tty], "key": "clear"})
                    editor.wake.set()
                    self._clear_wanted = ("", base.NEVER)
            if shows:
                tty, since = self._show_wanted
                if tty in ttys and time.monotonic() - since < base.EDITOR_GAP:  # asked for between two requests
                    editor.show.append(ttys[tty])
                    editor.wake.set()
                    self._show_wanted = ("", base.NEVER)
        if shows or modes or repaint:
            self.publish()  # the key that goes to a terminal can act now; a new theme, its tint
        return editor

    def editor_done(self, editor: Editor) -> list:
        """Its request ends: what it is asked to type, if anything."""
        with self.lock:
            if editor in self.editors:
                self.editors.remove(editor)
            if editor.shows:
                self._shown_by.update(dict.fromkeys(editor.ttys, time.monotonic()))
            if editor.clears:
                self._clears_by.update(dict.fromkeys(editor.ttys, time.monotonic()))
            if editor.opens:
                self._opens_by = time.monotonic()
            if editor.confirms:
                self._confirms_by.update(dict.fromkeys(editor.ttys, time.monotonic()))
            if editor.modes:
                self._modes_by.update(dict.fromkeys(editor.ttys, time.monotonic()))
            return editor.keys

    def _showable(self, s) -> bool:
        """Whether an editor can bring this session's terminal to the front: one that holds
        it is waiting to be asked, or was a moment ago and is about to ask again. Call with
        the lock held."""
        return bool(s and s.tty) and (any(e.shows and s.tty in e.ttys for e in self.editors)
                                      or time.monotonic() - self._shown_by.get(s.tty, base.NEVER) < base.EDITOR_GAP)

    def show_terminal(self, name: str = "") -> str | None:
        """Bring the terminal of the session called `name`, or of the one in focus, to the
        front in its editor, with the keyboard in it: the way from a session chosen in the
        overlay to the place where you type to it. Only the editor can do that (see
        vscode/extension.js), and only inside its own window. Returns the session's name, or
        None when there is no such session or no editor that could show its terminal."""
        with self.lock:
            s = (next((x for x in self.sessions.by_id.values() if x.name == name), None) if name
                 else self._target())
            if not self._ask_show(s):
                return None
            found = (s.name, s.tty, s.color)
        log(self.cfg, "hub.log", f"terminal of {found[0]} ({found[1]}) asked to the front")
        self.terminals.pulse(found[1], found[2])
        return found[0]

    def _ask_show(self, s) -> bool:
        """Have the editor that holds this session's terminal bring it to the front. Only the
        newest ask counts: one still on its way to the editor is replaced, so turning the
        wheel over three sessions does not show all three in turn. Call with the lock held."""
        if not self._showable(s):
            return False
        self._shown_at[s.tty] = time.monotonic()
        for editor in self.editors:
            if editor.shows and s.tty in editor.ttys:
                if editor.wake.is_set():  # it has been woken and not answered yet
                    editor.show[:] = [editor.ttys[s.tty]]
                else:
                    editor.show.append(editor.ttys[s.tty])
                    editor.wake.set()
                return True
        self._show_wanted = (s.tty, time.monotonic())  # its editor is between two requests: the next one is handed it
        return True

    def _bring_window(self, sid: str, tty: str) -> None:
        """The focus has rested on this session: have the editor bring its window up. Every
        window is told, and the one in front does it (it alone knows that it is; with another
        program in front, none does). It is done by opening the folder that the session's
        window has open, which VS Code answers by showing that window, so only a window that
        is still there is asked for: one that is not would be opened anew."""
        with self.lock:
            s = self.sessions.by_id.get(sid)
            folder = self._folders.get(tty, "")
            if not s or s.tty != tty or self._target() is not s or not folder or not self._showable(s):
                return
            self._shown_at[tty] = time.monotonic()  # what that window then reports is only this
            self._window_wanted = (folder, time.monotonic())
            for editor in self.editors:
                if editor.windows:
                    editor.window = folder
                    editor.wake.set()
            name = s.name
        log(self.cfg, "hub.log", f"window of {name} ({tty}) asked to the front")

    def _stop_words(self, sid: str) -> str:
        """What a session's row says while it is being stopped, "" when it is not."""
        stopping = self._stopping.get(sid)
        if not stopping or stopping.said:
            return ""
        return "Stopping" if stopping.pressed else "Stopping at its next step"

    def _stopped(self, s) -> None:
        """A session that was asked to stop has: shown, and answered as a key is (a sound of
        its own, or the word in its voice). Call with the lock held."""
        if not (self._talking or self._transcribing or self._pending):
            self._talk("stopped", s, "Stopped", seconds=2.5)
        self._signal("stopped", s, "Stopped.")

    def _unstop(self, sid: str, why: str = "") -> None:
        """The turn is over, or another one is wanted: nothing is to be stopped any more."""
        if self._stopping.pop(sid, None) is None:
            return
        if self._stopping_shown == sid:
            self._talk(None)
        for mark in ["+all", ""] + [f"+{agent}.ended" for agent in self._stopped_agents(sid)]:
            try:
                os.unlink(self._stop_file(sid, mark))
            except OSError:
                pass
        if why:
            log(self.cfg, "hub.log", f"stop [{sid[:8]}] not needed: {why}")

    def _clear_stops(self) -> None:
        try:
            for name in os.listdir(os.path.join(self.cfg.run, "stop")):
                os.unlink(os.path.join(self.cfg.run, "stop", name))
        except OSError:
            pass

    def _stoppable(self):
        """The session whose turn the cancel key would end when there is nothing else for it
        to cancel: the one in focus, while it works or (`Config.cancel_at_prompt`) asks."""
        s = self._target() if interrupts(self.cfg) and self.cfg.cancel_stops != "sent" else None
        states = BUSY if self.cfg.cancel_at_prompt else ("working",)
        return s if s and s.state in states and s.id not in self._stopping else None

    def _expire(self, pending: Pending) -> None:
        """Nobody confirmed it in time: better dropped than sent late and out of context."""
        with self.lock:
            if self._pending is not pending:
                return
            self._pending = None
            self._talk("failed", self.sessions.by_id.get(pending.session), "Not sent", seconds=2)
            self._signal("failed")
        self.publish()

    def cancel(self) -> None:
        """The cancel key: stop recording, or take back a follow-up (one still being worked
        out, one on screen, or one sent in the last few seconds), or say no to the question of
        the clear or end key, or cut the line being spoken, or, with none of those, end the turn
        of the session in focus and its agents, refusing what it asks."""
        stopped = dropped = unasked = False
        with self.lock:
            talking, self._talking = self._talking, None
            about = self.sessions.by_id.get(self._pending.session) if self._pending else self._target()
            had_pending = self._cancel_pending()
            # Let go already, the words not out of the speech model yet: they are dropped when they come.
            hearing, took_back = self._transcribing and self._heard is not None, False
            if hearing:
                self._transcribing, self._heard = False, None
            if talking or had_pending or hearing:
                self._talk("failed", about, "Cancelled", seconds=1.5)
                self._signal("failed")
            elif self._asked():  # "Clear X?" or "End X?" is on screen: the key takes it back
                log(self.cfg, "hub.log", f"{'clear' if self._clear_armed else 'end'} [{self._asked()[:8]}] not done: the cancel key took the question back")
                unasked, self._clear_armed, self._end_armed = True, None, None
                if self.overlay:
                    self.overlay.send({"type": "banner"})
            elif self._asides:  # a side question is being answered: that is what the key takes back
                asked = self._asides.get(about.id if about else "") or list(self._asides.values())[-1]
                dropped = self._drop_aside(asked)
                self._talk("failed", self.sessions.by_id.get(asked.session), "Cancelled", seconds=1.5)
                self._signal("failed")
                log(self.cfg, "hub.log", f"side question [{asked.session[:8]}] dropped with the cancel key")
            else:
                took_back = self._take_back()
                s = self._stoppable()
                if not took_back and s and not self.speech.current and self._stop_turn(s):
                    stopped = True
                    if self._refuse_all(s.id):
                        self._stopping[s.id].pressed = True
                    self._talk("stopped", s, self._stop_words(s.id))  # until it has stopped
                    self._signal("failed", s, "Stopping.")
                    log(self.cfg, "hub.log", f"stop [{s.id[:8]}] asked for with the cancel key")
        if talking:
            self._mic.stop()
            self._push_to_mute(False)
            self.speech.resume()
        elif not (had_pending or took_back or hearing or stopped or dropped or unasked):
            self.speech.skip()
        self.publish()

    def _asked(self) -> str:
        """The session the clear or end key has asked about and still waits for its second
        press on ("Clear X?", "End X?"); "" with no such question up. Not Claude Code's own
        question before it exits ("X has background work"): that one stays open in its
        terminal whatever the hub takes back. Call with the lock held."""
        now, clear, end = time.monotonic(), self._clear_armed, self._end_armed
        if clear and now - clear[1] < CLEAR_TWICE:
            return clear[0]
        return end[0] if end and not self._end_anyway and now - end[1] < END_TWICE else ""

    def listen(self, sid: str, cwd: str = "", after_clear: bool = False) -> Listener:
        """A session's hook starts waiting for follow-ups; it replaces that session's older one."""
        with self.lock:
            if sid in self._ended:
                # A listener can outlive its conversation: after /clear, Claude Code keeps the
                # hook started for the old one running in the same terminal, and its asking
                # again brought the ended session back as a second one in the bar (2026-11-19).
                listener = Listener(sid, released=True)
                listener.wake.set()
                return listener
            # After a hub restart this is how an idle session reappears. After /clear this hook and
            # report.sh's SessionStart race, and whichever comes first must take the cleared place.
            self.sessions.touch(sid, cwd, after_clear=after_clear)
            self._release(sid)
            listener = self.listeners[sid] = Listener(sid)
            s = self.sessions.by_id.get(sid)
            if self.followups.get(sid) and not (s and self._in_turn(s)):
                listener.wake.set()
            return listener

    def collect(self, listener: Listener) -> str | None:
        """What the hook should hand to Claude, or None if it should just exit."""
        with self.lock:
            if listener.released or self.listeners.get(listener.session) is not listener:
                return None
            del self.listeners[listener.session]
            self._sync_steer(listener.session)  # read after a step already: not again
            texts = self.followups.pop(listener.session, [])
            text = " ".join(texts) or None
            self._keep_followups()
            self._handed(listener.session, texts)
            waited = listener.session in self._waiting
            self._waiting.discard(listener.session)
            if text:
                self._unstop(listener.session, "it was given new words")  # they start a turn that must run
            s = self.sessions.by_id.get(listener.session)
            # Words that had to wait are now with the session: say so on its light, unless
            # push-to-talk is showing something of its own there.
            last = self._unsendable()  # words that can still be taken back keep their own sign
            if (text and waited and s and TAKE_BACK not in text and (not last or last.session == s.id)
                    and not (self._talking or self._transcribing or self._pending)):
                self._talk("sent", s, text, seconds=2.5, quiet=True)
        if text and waited:
            self.publish()  # the mark for waiting words leaves the light
        return text

    def stop_listening(self, listener: Listener) -> None:
        with self.lock:
            if self.listeners.get(listener.session) is listener:
                del self.listeners[listener.session]

    def _followups_file(self) -> str:
        return os.path.join(self.cfg.run, "followups.json")

    def _kept_followups(self) -> dict[str, list[str]]:
        """Follow-ups an earlier hub had not delivered yet, unless they are stale (over an hour old)."""
        try:
            path = self._followups_file()
            if time.time() - os.path.getmtime(path) > 3600:
                return {}
            with open(path) as f:
                kept = json.load(f)
            return {str(sid): [str(t) for t in texts] for sid, texts in kept.items() if texts}
        except (OSError, ValueError, AttributeError):
            return {}

    def _keep_followups(self) -> None:
        try:
            path = self._followups_file()
            if not self.followups:
                if os.path.exists(path):
                    os.unlink(path)
                return
            with os.fdopen(os.open(path + ".tmp", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
                json.dump(self.followups, f)
            os.replace(path + ".tmp", path)
        except OSError:
            pass

    def _release(self, sid: str) -> None:
        old = self.listeners.pop(sid, None)
        if old:
            old.released = True
            old.wake.set()

    def focus(self, step: int) -> str | None:
        """Move the focus (who a spoken follow-up goes to) to the next or previous session.
        It stops at the first and the last one: turning the wheel further does not jump round."""
        with self.lock:
            ids = list(self.sessions.by_id)
            if not ids:
                return None
            s = self.sessions.by_id[ids[max(0, min(len(ids) - 1, ids.index(self._target().id) + step))]]
            self._focus_on(s)
            name, tty, color = s.name, s.tty, s.color
            window = self.cfg.terminal.get("window")
            if (self.cfg.terminal.get("jump") or window) and self._ask_show(s):  # its terminal comes up in the editor
                log(self.cfg, "hub.log", f"terminal of {name} ({tty}) asked to the front: the focus moved to it")
            if self._window_timer:
                self._window_timer.cancel()
                self._window_timer = None
            if window and tty:
                self._window_timer = threading.Timer(WINDOW_REST, self._bring_window, args=(s.id, tty))
                self._window_timer.daemon = True
                self._window_timer.start()
        self.publish()
        if tty:  # chosen by hand: its terminal lights up for a moment, so it can be found
            self.terminals.pulse(tty, color)
        return name

    def _focus_on(self, s) -> None:
        """Give this session the focus because the user chose it. Call with the lock held."""
        self.talk_target = s.id
        self._at(s)
        self._focus_lost = ("", 0.0)  # chosen by hand: nothing to reach back to
        if self._talk_shown:  # what is on screen for push-to-talk follows the focus
            if self._pending:
                self._pending.session = s.id
            self._talk(self._talk_shown[0], s, *self._talk_shown[1:])

    def terminal_in_front(self, pid: int, switched: bool = True) -> str | None:
        """The editor says you are now in the terminal that process `pid` (its shell) runs in:
        the session running there gets the focus. Returns its name, or None when nothing changed.

        `switched`: you went to another terminal inside the editor. Otherwise the editor's
        window only came to the front, which counts when that is another terminal than the
        last one reported (several windows), and not when it is the same one: coming back to
        the window should not take the focus away from a session that spoke meanwhile.
        No pulse: you are looking at that terminal already."""
        if not self.cfg.terminal.get("follow", True):
            return None
        tty = terminal_mod.tty_of(pid)
        with self.lock:
            same, self._front = tty == self._front, tty
            s = next((x for x in self.sessions.by_id.values() if tty and x.tty == tty), None)
            if not s or time.monotonic() - self._shown_at.get(tty, base.NEVER) < SHOWN_ECHO:
                return None  # the editor only did as asked, for a focus that has moved on since
            news = self._at(s)  # in front of you, even where the focus does not move
            name = None if (same and not switched) or self._target() is s else s.name
            if name:
                self._focus_on(s)
        if name:
            log(self.cfg, "hub.log", f"focus on {name}: its terminal ({tty}) came to the front")
        if name or news:
            self.publish()
        return name

    def _at(self, s) -> bool:
        """You are at this session: how its turn ended counts as seen, and so does the end of
        the turn it is in. Returns whether that is news. Call with the lock held."""
        news = self._chosen != s.id or (s.state == "done" and not s.done_seen)
        self._chosen, s.done_seen = s.id, True
        return news

    def _target(self):
        """Who a follow-up goes to: the chosen session, else the one that spoke last, else the newest."""
        s = self.sessions.by_id.get(self.talk_target or "")
        if not s and self.sessions.by_id:
            s = max(self.sessions.by_id.values(), key=lambda x: x.updated)
        return s

    def _cancel_pending(self) -> bool:
        if not self._pending:
            return False
        self._pending.timer.cancel()
        self._pending = None
        self._talk(None)
        return True

    def _needs_confirmation(self, s) -> bool:
        wanted = self.cfg.followup_confirm
        return s.permission_mode not in PROMPTING_MODES if wanted == "auto" else bool(wanted)

    def _talk(self, state: str | None, s=None, text: str = "", hint: str = "", seconds: float = 0, quiet: bool = False) -> None:
        """Tell the overlay where push-to-talk stands: listening, transcribing, ready (waiting for a
        go-ahead), sent, failed (the text says why), focus (a tap moved it), or None for nothing.
        It is shown on the session it is about; it stays until replaced unless `seconds` is given.
        `quiet`: it is news of the hub's own and not something the user is doing just now, so
        the overlay shows it on the light and leaves the bubble to a session that is speaking."""
        # A step that only reports (your words went out, it stopped) or only waits (they are
        # being worked out) gives way to a sentence that is being said; what you are doing right
        # now (talking, a go-ahead to give, a question on the side) and what went wrong keep the
        # bubble.
        quiet = quiet or (state in ("transcribing", "sent", "queued", "stopped", "focus") and not self.cfg.overlay.get("sent_first"))
        self._talk_shown = (state, text, hint) if state in ("listening", "ready") else None
        self._stopping_shown = s.id if s and state == "stopped" and not seconds else ""
        self._aside_shown = None  # whatever is shown now, it is not a side question being answered
        self._usage_shown = False
        if self.overlay:
            self.overlay.send({"type": "talk", "state": state, "name": s.name if s else "", "text": text,
                               "hint": hint, "seconds": seconds, **({"quiet": True} if quiet else {})} if state else {"type": "talk"})

    def _push_to_mute(self, on: bool) -> None:
        """Hold `push_to_mute_key` down while you talk, and let it go: Discord's Push to Mute,
        bound to that key, keeps the call from hearing you. The overlay presses it, on Windows."""
        key = self.cfg.push_to_mute_key if on and self.cfg.push_to_mute else ""
        if self.overlay and (key or not on):
            self.overlay.send({"type": "hold_key", "key": key})

    def _mic_heard(self, chunk: bytes) -> None:
        """A moment of the microphone while the talk key is held: the overlay shows it as a wave."""
        if self.overlay:
            self.overlay.send({"type": "mic", "levels": [self._mic_meter.level(chunk)], "step": len(chunk) / 2 / stt.RATE})
