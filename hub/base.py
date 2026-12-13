"""What the parts of the hub share: its settings, the small records it keeps (a request, a
follow-up on its way, a session asked to stop) and helpers that need no hub.
"""
from __future__ import annotations

import glob
import json
import os
import re
import signal
import subprocess
import threading
import time
import dataclasses
from dataclasses import dataclass, field

import overlay as overlay_mod
import terminal as terminal_mod
from state import COLORS, VOICE_POOL, speech_from_message


NEEDS_INPUT = ("permission_prompt", "elicitation_dialog")  # Notification types worth interrupting for
OWN_DIALOG = ("AskUserQuestion", "ExitPlanMode")  # tools whose prompt is a question, not a yes/no
MIN_SHOWN = 0.7  # a request must be on screen this long before a hotkey can answer it
ANSWER_WAIT = 3.0  # seconds the voice is held, at most, for words said to a session that asks to be understood
TAP = 0.35  # a talk-key press shorter than this picks the next session instead of recording
CONFIRM_WINDOW = 20.0  # seconds a follow-up waits for its confirming tap before it is dropped
PROMPTING_MODES = ("", "default", "plan")  # permission modes in which Claude asks before acting
# Where one Shift+Tab goes from each mode (measured, Claude Code 2.1.333). No hook reports the
# switch, so the mode key shows this until the session's next event says what it really is.
# shortcut: guesses wrong where Auto is turned off or Bypass is on; upgrade if Claude Code reports a switch.
MODE_NEXT = {"": "acceptEdits", "default": "acceptEdits", "acceptEdits": "plan", "plan": "auto", "auto": "default", "bypassPermissions": "auto"}
MODE_LABELS = {"plan": "Plan", "acceptEdits": "Edits", "auto": "Auto", "bypassPermissions": "Bypass"}  # the overlay's tag; others show none


@dataclass
class Stopping:
    """A session that was asked to end its turn (see Hub._stop_turn)."""
    at: float
    busy: bool  # it has been seen in the middle of a turn since it was asked
    pressed: bool = False  # stopped at once: Escape was typed into its terminal through the editor, or its request refused with `interrupt`
    told: bool = False  # a step of its own was refused: it knows of the key
    agents: bool = False  # agents of it were at work when it was asked, or since
    noticed: float = 0.0  # when a turn last began that you did not start (time.time): the notice of an agent's end does that
    said: float = 0.0  # when "Stopped" was said with the stop kept on, for the turn its agents' notices start


@dataclass
class Ending:
    """A session the end key had /exit typed into, until it has ended (see Talk.end_session_key)."""
    tty: str  # its terminal, closed once it has ended
    asked: float  # when, in epoch seconds as Claude Code's session files tell time
    held: bool = False  # Claude Code was seen asking first, about work in the background (Talk._end_held)


@dataclass
class Editor:
    """A window of the editor that waits to be asked for a key in one of its terminals (see
    vscode/extension.js): only the editor can type into them."""
    ttys: dict  # terminal -> the process id the editor knows that terminal by
    keys: list = field(default_factory=list)  # what it is asked for: {"pid": ..., "key": "escape"}
    wake: threading.Event = field(default_factory=threading.Event)
    shows: bool = False  # it can also bring a terminal to the front (the extension from 0.3.0 on says so)
    show: list = field(default_factory=list)  # the terminals it is asked to bring to the front, by process id
    clears: bool = False  # it can also type the command that clears a session's conversation (0.4.0 on)
    opens: bool = False  # it can also open a terminal and start Claude Code in it, and close one (0.5.0 on)
    open: list = field(default_factory=list)  # new sessions asked of it: {"cwd": ..., "beside": a terminal's process id or None}
    close: list = field(default_factory=list)  # terminals it is asked to close, by process id
    windows: bool = False  # it can also bring another of the editor's windows up (0.7.0 on)
    confirms: bool = False  # it can also type the Enter that answers what Claude Code asks before it exits with work in the background (0.8.0 on)
    modes: bool = False  # it can also type Shift+Tab, which switches the permission mode (0.9.0 on)
    window: str = ""  # the folder of the window it is asked to bring up, if it is the one in front
    folder: str = ""  # what its own window has open, as a URI


EDITOR_WAIT = 25.0  # seconds an editor's request is held before it is sent back empty and asked again
CLEAR_WAIT = 1800.0  # seconds "clear the chat" said to a busy session waits for its turn to end
CLEAR_SLOW = 5.0  # seconds after /clear was asked of the editor when its progress says it takes longer than usual
# ... and when it counts as not cleared. VS Code types through its window, whose timers run once a
# minute while it is hidden, so what it is asked to type can wait that long and then all come at
# once (measured 2026-11-24: two asked 11 s apart, both typed 8 s after the second).
CLEAR_CONFIRM = 75.0
# Seconds the overlay asks for, in the place of what Claude Code asks in the terminal before it
# exits a session with work in the background (`end_background`): longer than the end key's own
# question, which you have your finger ready for.
END_ANYWAY = 8.0
# Seconds "Ending ..." stays up with no end seen (`end_progress`): every end measured took under
# three, and the question about work in the background takes its place within two.
END_SHOWN = 10.0
# Subagents as small companions (`overlay.character_agents`): how many stand beside a session's
# character before the rest are counted ("+2"), and the seconds one cheers after it finished.
AGENTS_SHOWN = 3
AGENT_CHEER = 3.0
EDITOR_GAP = 3.0  # seconds an editor counts as still there after a request of its ended: the next one is on its way
# Seconds an editor's word on where the keyboard is holds: it says so again with each request,
# and a terminal no request has named since belongs to no window of its any more.
EDITOR_SEEN = EDITOR_WAIT + 2 * EDITOR_GAP
# Seconds Claude Code's session file may lag what the hub has just learned about a prompt: one it
# answered may still read `waiting`, and an agent's it let go reads `busy` until it is on screen
# ("within the same second", measured 2026-12-07).
PROMPT_LAG = 2.0
NEVER = float("-inf")  # "has not happened", for times on the clock that counts from the boot
RECOUNT = 1.5  # seconds after a turn ended until what it used is added up once more (its last reply may be written late)
STOP_WAIT = 20.0  # seconds a session that was asked to stop may take to show that it is in a turn at all
SAFE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}\Z")  # a session id that can be a file name


@dataclass
class Sent:
    """The follow-up that went out last: for a few seconds the cancel key takes it back."""
    session: str
    text: str
    at: float
    answer: bool = False  # it was given as the answer to a question, so it cannot be waiting


# What a session is told when words it already has are taken back. It reaches Claude through
# the listener like spoken words, so it is written as the user would say it.
# How words left for a session's next step are put to it (hooks/stop.sh hands this over).
STEER = ("The user said this by voice while you were working (push-to-talk, transcribed by a local speech model, "
         "so a word may be slightly off; one followed by (?) is one it was unsure of): \"{text}\" Take it into account from your next step on.")
SAID = "🎤"  # opens the line of your words in a terminal (words_in_terminal), as "🔊" opens the spoken one
TAKE_BACK = ("Ignore the last thing I said by voice: it was misheard or sent by mistake, and I took it back. "
             "Stop acting on it. If you already changed something because of it, tell me what in one line, "
             "and do not undo it unless I ask.")

# How Claude Code opens what another session, or one of the session's own agents handing its work
# back, sent to a session (read in the program of 2.1.332; the session's record has it so).
FROM_A_SESSION = ("Another Claude session sent a message", "A peer session sent a message")


def typed(prompt: str) -> bool:
    """Whether a prompt is words you typed. Not one that opens with markup: what wakes a session
    by itself does (a background task's end, "<task-notification>"), and so does a spoken
    follow-up, which the hub knows of without it. Nor what another session sent."""
    return not prompt.lstrip().startswith(("<",) + FROM_A_SESSION)


@dataclass
class Aside:
    """A side question being answered by a throwaway copy of a session (see Hub._ask_aside)."""
    session: str
    text: str  # the words as they were heard, opening words and all
    proc: subprocess.Popen | None = None
    dropped: bool = False  # the cancel key, a newer side question, or the session ended
    lang: str = ""  # the language the words were heard in, which the answer is given in


# What the copy is asked. It has the whole conversation of the session in front of it, and
# that conversation asks for a speak tag in every reply, hence the words about the tag.
ASIDE_PROMPT = ("This is a side question from me, asked by voice while you work (transcribed by a local speech "
                "model, so a word may be slightly off). Answer it directly from what you already know in this "
                "conversation, in one or two short sentences of plain spoken English: it is read aloud, so no "
                "speak tag, no code, no paths, no symbols and no markdown. You cannot use tools here: if the "
                "answer would need reading a file, running a command or searching, say that it cannot be checked "
                "from a side question. Do not continue or change the task you were working on. ")
# Small words a spoken sentence may begin with before the opening of a side question ("Oh,
# by the way, ..."); the Italian ones after the English.
ASIDE_LEAD = ("oh|ah|so|hey|and|also|alright|all right|right|ok|okay|um|uh|well|yeah|actually|claude"
              "|e|allora|senti|ehi|beh|dai|quindi|ma")
# The name of a language a side question may be heard in, for telling the copy which to answer in.
LANGUAGE_NAMES = {"it": "Italian", "zh": "Chinese", "es": "Spanish", "fr": "French", "de": "German",
                  "pt": "Portuguese", "ja": "Japanese", "hi": "Hindi"}


# The hub's spoken answers to your words, in the language you used; a language not listed stays
# English.
FEEDBACK_WORDS = {"Sent.": {"it": "Inviato.", "zh": "已发送。"},
                  "Queued.": {"it": "In attesa.", "zh": "排队中。"}}


def set_volume(hub) -> None:
    """Give the voice and the sounds the volume in `Config.volume`: both players get it, so
    the sounds keep their level beside the voice (`sound_volume`)."""
    cfg = hub.cfg
    share = max(0.0, min(1.0, float(cfg.volume) / 100))
    if hasattr(hub.speech.engine, "volume"):
        hub.speech.engine.volume = share
    if hub.sounds:
        hub.sounds.master = share


def fixed_language(cfg) -> str:
    """The language every spoken line is in, as a two-letter code, or "" when it follows the
    language you wrote or spoke in (`reply_language: spoken`). "english" is the name it had
    before other languages could be chosen."""
    chosen = str(cfg.reply_language or "spoken")
    return "" if chosen == "spoken" else "en" if chosen == "english" else chosen


def languages_on(cfg) -> list:
    """The languages that are on: the ones push-to-talk listens for, which are also the only ones
    spoken lines may be in. Empty means any ("auto"). A summary language chosen in the settings
    (`reply_language`) is on as well."""
    model = str(cfg.whisper_model or "")
    on = ["en"] if model.endswith(".en") else [c.lower() for c in str(cfg.whisper_language or "en").replace(",", " ").split()]
    if any(c in ("auto", "any", "all") for c in on):
        return []
    fixed = fixed_language(cfg)
    return on + ([fixed] if fixed and fixed not in on else [])


def not_spoken(lang: str, installable: bool) -> str:
    """What is said in place of a line in a language that is off or has no voice here: the
    written reply has the line, this says why nothing else was heard."""
    name = LANGUAGE_NAMES.get(lang, "another language")
    return f"Answered in {name}, which is not installed." if installable else f"Answered in {name}, which has no voice here."


def aside_prompt(question: str, lang: str = "") -> str:
    """What the copy is asked. It is told the day and the time, which it cannot look up.
    `lang`: the language the answer is to be in ("" or "en": English)."""
    told = ASIDE_PROMPT.replace("plain spoken English", f"plain spoken {LANGUAGE_NAMES[lang]}") if lang in LANGUAGE_NAMES else ASIDE_PROMPT
    return told + time.strftime("Right now it is %A, %d %B %Y, %H:%M. ") + "The question: " + question
# Tools a copy on the session's own model may not use: it would have to ask, and nobody is there.
ASIDE_ASK = ["Bash", "Edit", "Write", "NotebookEdit", "Read", "Grep", "Glob", "WebFetch", "WebSearch", "Agent", "Skill", "mcp__*"]
# Variables that tie a new Claude Code process to the session whose hook started the hub.
OWN_SESSION = re.compile(r"CLAUDECODE\Z|CLAUDE_(PID|EFFORT)\Z|CLAUDE_CODE_(CHILD|MESSAGING|SESSION)_"
                         r"|CLAUDE_CODE_(SSE_PORT|ENTRYPOINT|EXECPATH)\Z")


# What Claude is told when its request is turned down because the user began to speak to it.
# What a session is told when the cancel key ends its turn (hooks/stop.sh says the same at its next step).
STOP_TOLD = "The user stopped this turn with the cancel key. Do not go on with it unless they ask."
VOICE_AT_PROMPT = ("Not approved for now: the user is answering by voice with more details instead of a yes or a no. "
                   "Do not retry this or work around it; their message follows.")


@dataclass
class Pending:
    """A follow-up on screen, not sent yet."""
    session: str
    text: str
    confirm: bool  # True: wait for a tap of the talk key; False: goes out when the timer ends
    timer: threading.Timer | None = None
    lang: str = ""  # the language the speech model heard it in ("" when not known)
    marked: str = ""  # the words with those the model was unsure of marked: what the session gets


@dataclass
class Listener:
    """A session's background hook, waiting to carry a spoken follow-up into that session."""
    session: str
    released: bool = False  # a newer listener took over, or the session ended
    wake: threading.Event = field(default_factory=threading.Event)


@dataclass
class Request:
    """One permission prompt a session is showing, which the hub may answer on the user's behalf."""
    session: str
    tool: str
    tool_input: dict
    summary: str  # what is being asked, in a few words
    detail: str  # the exact command or path
    created: float = field(default_factory=time.monotonic)
    shown: float | None = None  # when it became the one the hotkeys act on
    confirmed: bool = False  # Claude Code told us the prompt is still waiting
    said: bool = False  # it was said aloud, or shown with the voice off: once is enough
    decision: str | None = None  # allow | deny | answer | None (answered elsewhere)
    questions: list = field(default_factory=list)  # for AskUserQuestion: the questions, each with options
    answers: dict = field(default_factory=dict)  # question text -> chosen option label
    message: str = ""  # with a deny: what Claude is told beside it (it reads this as the tool's output, not as the user)
    interrupt: bool = False  # with a deny: the turn ends with it, as Esc at the prompt ends it (the cancel key)
    ticked: set = field(default_factory=set)  # a question with several choices to tick: those ticked so far, counted from 0
    shells: set | None = None  # the session's commands that were already running when it asked (None: not known)
    agent: str = ""  # the subagent that asks (Claude Code's agent_id), "" for the session itself

    @property
    def question(self) -> dict | None:
        """The question the number keys answer next, if this is a question at all."""
        return self.questions[len(self.answers)] if len(self.answers) < len(self.questions) else None

    @property
    def place(self) -> str:
        """Where that question stands when the dialog has several ("1 of 2"), else nothing. The
        terminal goes on showing the first one until the last is answered, so we say it."""
        return f"{len(self.answers) + 1} of {len(self.questions)}" if len(self.questions) > 1 and self.question else ""
    done: threading.Event = field(default_factory=threading.Event)


@dataclass
class Config:
    run: str  # socket and lock
    state: str  # logs
    kokoro_dir: str = ""
    engine: str = "auto"  # auto | kokoro | say | spd-say | espeak-ng | null
    default_voice: str = "af_heart"
    speed: float = 1.1
    voices: dict = field(default_factory=dict)  # project name -> voice
    voice_pool: list = field(default_factory=lambda: list(VOICE_POOL))
    # The colors sessions' names are written in ("#RRGGBB"). A session that joins others gets
    # the one furthest from theirs, so a short list of very different colors serves best.
    colors: list = field(default_factory=lambda: list(COLORS))
    # Say the session's name before its line: always | never.
    label: str = "never"
    # Where a session's title comes from. "ask": each session is asked to name what it is working
    # on, in its speak tag, and may change that as the work moves on. "auto": never asked; the
    # title is Claude Code's own name for the session, else the start of its first spoken line.
    titles: str = "ask"
    # The language of the spoken line. "spoken": the one you wrote or spoke in; a line that is not
    # English carries lang="it" (or another code) in its tag and is said by a voice of that
    # language. A code ("en", "it", ...): always that language, whatever you used. "english" is
    # the old name of "en". The hook asks for it in its reminder.
    reply_language: str = "spoken"
    # A voice per language for those lines, such as {"it": "if_sara"}; else tts.PREFERRED_VOICE,
    # else a Kokoro voice of that language picked per session.
    language_voices: dict = field(default_factory=dict)
    # What a quick tap of the talk key does (a press too short to be speech). "none": nothing,
    # the focus is moved with the arrow keys or the wheel. "next": the focus goes to the next
    # session, as it did before those keys existed.
    talk_tap: str = "none"
    # Seconds after a session takes the focus by starting to speak in which the talk key still
    # goes to the session that had the focus before (nobody reacts that fast). 0 = always
    # whoever has the focus.
    focus_reach_back: float = 1.0
    # A typed prompt gives its session the focus; this covers what the editor cannot report
    # (a terminal outside it). False: only the keys, the wheel, the terminal in front and
    # whoever speaks move the focus.
    focus_on_prompt: bool = True
    max_age: float = 60.0  # seconds a line may wait before it is dropped
    idle_exit: float = 1800.0  # seconds with no sessions before the hub exits; 0 = never
    # Claude Code sends a notification once a permission prompt has waited about 6 s. A request
    # with no such notification after this long was answered in the terminal.
    permission_grace: float = 9.0
    whisper_model: str = "small.en"
    # Where push-to-talk is written down: "auto" (an NVIDIA card with its libraries, else the
    # processor), "cpu" or "gpu". On the card the model is `whisper_gpu_model` (speeds in
    # docs/dev/facts.md).
    whisper_device: str = "auto"
    whisper_gpu_model: str = "large-v3-turbo"
    # Where the voice (Kokoro) is made, the same way: "auto", "cpu" or "gpu". On the card the first
    # sentence of a line is ready in about 0.12 s instead of 0.78 s (measured 2026-11-22).
    voice_device: str = "auto"
    mic_source: str = ""  # PulseAudio source for push-to-talk; empty = the default microphone
    followup_delay: float = 0.0  # seconds a transcript is shown (and can be cancelled) before it is sent; 0 = at once
    talk_tail: float = 0.4  # seconds to keep recording after the talk key is released
    unsend_seconds: float = 4.0  # how long after sending the cancel key still takes the words back; 0 = never
    # Whether the cancel key interrupts Claude, as Ctrl+C once does: words taken back from a
    # session that already has them end its turn, and with nothing else to cancel the key ends
    # the turn of the session in focus. False: neither; a session that already has the words is
    # told to ignore them. The old values "always", "sent" and "never" are still read: "sent"
    # counts as on (see `interrupts`).
    cancel_stops: bool | str = True
    # Whether the cancel key also acts on a session that asks: its requests are refused with
    # `interrupt` and its turn is ended, as Esc does in its terminal. False: it is left alone.
    cancel_at_prompt: bool = True
    # Asking for the plan's usage by voice ("what's my usage", "how much of the five hours have
    # I used"): the hub answers aloud, the five-hour window first, and the words do not go to
    # a session. False: such words are a session's like any others.
    usage_by_voice: bool = True
    # "Clear the chat" by voice: words that are one of `clear_words` and nothing else (but a
    # greeting before, a "please" after) are not handed to the session; its editor types
    # /clear into its terminal, since no session can run /clear itself. Only for a session at
    # its prompt: the Enter would answer an open dialog.
    clear_by_voice: bool = True
    # A banner with a turning ring from the moment /clear is asked of the editor until Claude Code
    # has cleared.
    clear_progress: bool = True
    # What the end key does when Claude Code asks "Exit and stop tasks" or "Stay" (a session
    # with work in the background). "ask": the overlay asks and a second press has the editor
    # answer | "end": the editor answers at once | "terminal": the question stays in the
    # terminal. Needs the extension from 0.8.0; an older one counts as "terminal".
    end_background: str = "ask"
    # A banner with the ring of a clear from the end key's confirming press until the session has
    # ended, then "Ended ..." for a moment. False: the question only goes.
    end_progress: bool = True
    clear_words: list = field(default_factory=lambda: [
        "clear the chat", "clear the context", "clear the conversation", "clear the session", "clear the history",
        "slash clear", "run slash clear", "do a slash clear", "use slash clear",
        "clear the shot"])  # how the speech model wrote "chat" once (2026-11-19)
    # The plan's usage at the foot of the card: the five-hour window and the week, each a bar
    # and its percent. Read every `usage_every` seconds while a session is open and the
    # overlay is up (about a second, no request to a model); from `usage_warn` percent a bar
    # is in the warning color.
    usage_shown: bool = True
    usage_every: float = 300.0
    usage_warn: float = 80.0
    # The week of one model, where the plan counts it apart ("Fable 89%"), as a bar after those
    # two: none | all | near = only from `usage_warn` on. Off unless asked for: such a limit
    # comes and goes with the plans.
    usage_models: str = "none"
    # What the two bars are called: short = "5H" and "7D", which leaves the bars more room
    # | long = "5 hours" and "Week". A model's own week keeps its name either way.
    usage_labels: str = "short"
    # When each bar starts again, beside its percent: the time for the five hours, the day for
    # a week.
    usage_resets: bool = True
    # How full each session's context is, counted from its transcript, and where it shows: arc
    # = a thin arc around the session's light, filling clockwise from the top | text =
    # "context 56%" at the end of its row of the details | both | off. true and false are
    # still read as arc and off. `context_window`: the size it is held against, in tokens. Not
    # the models' million: Claude Code compacts near 400K on them since 2.1.334, so full means
    # about to compact. A session whose hooks name a smaller window (`context_window_size`,
    # Claude Code 2.1.345 on; the transcript does not say it) is held against that one.
    context_shown: str | bool = "arc"
    context_window: int = 400_000
    # What a turn used in tokens, at the right end of the session's row from the turn's end
    # until its next prompt: new = what the model wrote plus what it read for the first
    # time (what it reads again each step would make every figure millions) | output | all
    # | off.
    turn_tokens: str | bool = "new"
    # A word after that figure: "" = the bare number, "64k", which leaves the words of the row
    # more room | "tokens", or any word of your own.
    turn_tokens_label: str = ""
    # The same figure at the right end of each line in the history, where it stays.
    turn_tokens_history: bool = True
    # How long ago each line of the history was said ("3m"), before its tokens. Off: the
    # lines are in order, newest first, which says most of it.
    history_time: bool = False
    # A white dot on the mark of a history line that was never heard to its end (cut off,
    # too old, replaced).
    history_missed: bool = False
    # Where a session's figures go. `row_metrics`: what the right end of each row says, as
    # bare figures. `detail_metrics`: what is said under the rows about the session the mouse
    # is on (else the one in focus), each with its name; [] = nothing. How that looks is the
    # overlay's `details_style`. Both are lists of: tasks (done/all of its task list), time
    # (how long the turn has run, or the last one ran), context, tokens (what the turn has
    # used, or the last one did), waiting (messages of yours held for it), session_tokens and
    # session_time (what the whole session has used, and how long Claude has been at work in
    # it, since it began or was cleared).
    row_metrics: list = field(default_factory=lambda: ["time"])
    detail_metrics: list = field(default_factory=lambda: ["context", "session_tokens", "session_time"])
    # What stands between the parts of a line the hub writes for the overlay (tasks and time
    # in a row, the keys under a request): "" = only a gap | a sign of your own, "·" for a
    # raised dot.
    separator: str = ""
    # "2 messages waiting" in words at the end of a session's row; the number on the light
    # says it already.
    waiting_words: bool = False
    # Stopping at once: where the session runs in a terminal of an editor with the Sidetone
    # extension, Escape is typed into that terminal, which ends the turn in the same moment.
    # False: only by the hook, at the session's next step (which is also what happens anywhere else).
    stop_at_once: bool = True
    # Words spoken to a busy session: "step" = left where its PostToolUse hook (hooks/stop.sh)
    # finds them, so Claude reads them after the step it is on | "end" = they wait for the end
    # of its reply. A reply with no further step gets them at its end either way.
    followup_when: str = "step"
    # Words spoken to a session that waits at a permission prompt: "details" = they are neither
    # a yes nor a no but more to go on: the request is turned down for now, the turn is ended
    # and the words are the session's next message, so it goes on from them (the terminal's
    # "No, and tell Claude what to do differently") | "wait" = they wait until the prompt is
    # answered some other way
    voice_at_prompt: str = "details"
    # The mode a plan approved from the overlay (key or voice) goes on in: "auto", "acceptEdits"
    # or "default". Without it Claude Code returns to the mode before plan mode, which is
    # acceptEdits whenever plan was reached with Shift+Tab (the cycle passes through it).
    plan_approved_mode: str = "auto"
    # Ask for a confirming tap before sending a spoken follow-up: False (the default; it is sent
    # after followup_delay unless cancelled), True, or "auto" (only for sessions that would act
    # on it without asking, i.e. not in default or plan mode).
    followup_confirm: bool | str = False
    # What you said to a session, written in its terminal above the next lines it shows ("🎤
    # ..."); Claude Code itself shows only "Stop hook feedback" there. On screen only (the
    # saved conversation keeps the reply as written), and it comes with the reply, not when
    # you speak.
    words_in_terminal: bool = False
    # Side questions: spoken words that open with one of `aside_words` are answered at once by a
    # throwaway copy of the session, which never sees them. `aside`: True/"busy" = only mid-turn |
    # False/"off" | "always". `aside_model`: "session" = the session's own model and saved
    # conversation (tools that act are refused) | a model's name = that model reads the conversation
    # anew, no tools. No answer within `aside_timeout` seconds: the words go to the session.
    # `aside_claude`: the Claude Code program, "" = the one on the PATH.
    aside: bool | str = True
    aside_words: list = field(default_factory=lambda: ["by the way", "btw", "comunque", "a proposito",
                                                       "顺便问一下", "顺便问下", "顺便说一下"])
    aside_model: str = "session"
    aside_timeout: float = 60.0
    aside_claude: str = ""
    projects_dir: str = os.path.expanduser("~/.claude/projects")  # Claude Code's records of each session
    # How the hub answers a spoken follow-up, and an answer given with the keys: "sound" (a short sound the moment it goes out, a
    # different one when it has to wait for a busy session or was not sent), "voice" ("Sent."
    # in the session's voice, which waits its turn behind a line being spoken) or "none".
    # Without a way to play sounds, "sound" falls back to the voice.
    talk_feedback: str = "sound"
    sound_volume: float = 0.3  # 0 to 1: the short sounds beside the voice
    volume: float = 100  # 0 to 100, like a game's master volume: the voice and the sounds together
    # 0 to 100: how loud other programs stay while a line is spoken, of their own level; 100
    # leaves them alone. The overlay sets it, on Windows.
    other_volume: float = 30
    whisper_language: str = "en"  # for multilingual models such as "small": "it", "en,it" (the ones you speak), or "auto"
    # With several languages: a short recording whose language the model is unsure of is also
    # written in the language you last spoke clearly in, and kept so unless clearly worse
    # (see stt.Transcriber.UNSURE). False: the model's guess always stands.
    whisper_lean: bool = True
    # With several languages: a message that mixes them is written down part by part, each in
    # its own language, cut at the pauses (see stt.Transcriber.MIXED_SURE). Only for a long
    # recording whose language the model is unsure of, so others cost nothing more.
    whisper_mixed: bool = True
    # On the processor that check is slow for a long take (12.7 s for an unsure 59 s one): a
    # recording longer than this many seconds is not split there; 0 splits every length.
    # The graphics card splits every length.
    whisper_mixed_cpu_max: float = 60
    # Words the speech model was less sure of than this reach Claude followed by "(?)"
    # (stt.Transcriber.MARK); 0: none. Shown and matched as commands without the mark.
    whisper_unsure: float = 0.4
    # Each push-to-talk recording that was heard is kept as a WAV beside what it was heard as,
    # in <state>/recordings (list.jsonl: one line per recording). Off for new installs: it
    # keeps your voice on disk.
    keep_recordings: bool = False
    # While the talk key is held (and the tail after it) the overlay holds this key down, for
    # Discord's "Push to Mute" bound to it. A key no keyboard has, so nothing else reacts;
    # `sidetone discord-key` presses it while Discord records the keybind.
    push_to_mute: bool = True
    push_to_mute_key: str = "F24"
    whisper_unload_minutes: float = 10  # free the speech model's memory after this long unused; 0 = keep
    sessions_dir: str = os.path.expanduser("~/.claude/sessions")  # Claude Code's own session files
    config_path: str = ""  # the user's config.json; overlay placement chosen by dragging is saved there
    voices_dir: str = os.path.expanduser("~/.local/share/sidetone/voices")  # the user's own voices
    overlay: dict = field(default_factory=lambda: {**overlay_mod.DEFAULTS, "hotkeys": dict(overlay_mod.DEFAULTS["hotkeys"])})
    # How each session's own terminal is marked (see terminal.py): tint, strength, background, pulse, title.
    terminal: dict = field(default_factory=lambda: dict(terminal_mod.DEFAULTS))
    mute_file: str = os.path.expanduser("~/.claude/voice-off")
    # A session whose own voice is off (the key `mute_session`) still says when it needs you: a
    # question, a permission, "I need your input". Its other lines are only shown. Off: nothing
    # of it is said, and it waits until you look.
    muted_asks: bool = True
    # When what a session asks (a permission, a question, a plan) is said. "away": the moment
    # it asks, unless you are at its terminal, the one in front in an editor's window that has
    # the keyboard (the VS Code extension says so from 0.10.0 on); there, and in a terminal no
    # such editor has, only once Claude Code's own notice says it still waits, about 6 s later,
    # as you may be answering it. "always": the moment it asks. "never": after that notice.
    ask_at_once: str = "away"
    # What a session asks starts with who it is (`name_to_say`): "Login page redesign.
    # Permission needed: ...", or "Login page redesign needs you" when there is no more to
    # say. Its other lines do not (`label`). Off: only its voice tells which session asks.
    ask_name: bool = True
    # The usage limit is the account's: the first session that hits it says so; the others, and
    # that one when a background agent's end wakes it, only show it. A turn you began yourself
    # still says it. News again once a turn has ended well. Off: every session says it every
    # time.
    limit_once: bool = True
    # A turn that ends without its spoken line: "title" (a short sound, then "<title> is done",
    # or "is waiting on background work"), "sound" (the sound only) or "off" (only shown).
    unspoken_end: str = "title"
    # Claude Code's telemetry posts each permission mode change to the hub (`sidetone mode-events
    # on` writes these and the same in ~/.claude/settings.json): a port on 127.0.0.1 (0: none) and
    # the secret every post must carry. Telemetry cannot use a Unix socket, so this is the hub's one TCP port.
    mode_events_port: int = 0
    mode_events_token: str = ""

    @property
    def sock(self) -> str:
        return os.path.join(self.run, "hub.sock")

    @classmethod
    def load(cls) -> "Config":
        env, home = os.environ, os.path.expanduser("~")
        run = env.get("CS_RUN") or (
            os.path.join(env["XDG_RUNTIME_DIR"], "sidetone")
            if env.get("XDG_RUNTIME_DIR") else f"/tmp/sidetone-{os.getuid()}")
        cfg = cls(
            run=run,
            state=env.get("CS_STATE") or os.path.join(
                env.get("XDG_STATE_HOME") or f"{home}/.local/state", "sidetone"),
            kokoro_dir=env.get("KOKORO_DIR") or f"{home}/.local/share/kokoro",
            engine=env.get("SIDETONE_TTS", "auto"),
            default_voice=env.get("KOKORO_VOICE", "af_heart"),
            speed=float(env.get("KOKORO_SPEED", "1.1")),
        )
        path = cfg.config_path = os.path.join(env.get("XDG_CONFIG_HOME") or f"{home}/.config",
                                              "sidetone", "config.json")
        try:
            with open(path) as f:
                user = json.load(f)
        except FileNotFoundError:
            user = {}
        except (OSError, ValueError) as e:  # a slip while editing it by hand: the defaults, not no hub at all
            log(cfg, "hub.log", f"{path} cannot be read ({e}); using the default settings")
            user = {}
        if not isinstance(user, dict):
            log(cfg, "hub.log", f"{path} is not a set of settings; using the default settings")
            user = {}
        user = cfg._checked(user, path)
        for key in ("voices", "voice_pool", "colors", "label", "max_age", "idle_exit", "default_voice", "speed",
                    "permission_grace", "whisper_model", "whisper_device", "whisper_gpu_model", "voice_device", "mic_source", "followup_delay", "talk_tail", "unsend_seconds", "cancel_stops", "cancel_at_prompt", "stop_at_once", "followup_when", "voice_at_prompt", "plan_approved_mode", "usage_by_voice", "clear_by_voice", "clear_progress", "clear_words", "usage_shown", "usage_every", "usage_warn", "usage_models", "usage_labels", "usage_resets", "context_shown", "context_window", "turn_tokens", "turn_tokens_label", "turn_tokens_history", "history_time", "history_missed", "separator", "waiting_words", "row_metrics", "detail_metrics",
                    "followup_confirm", "end_background", "end_progress", "words_in_terminal", "whisper_language", "whisper_lean", "whisper_mixed", "whisper_mixed_cpu_max", "whisper_unsure", "keep_recordings", "push_to_mute", "push_to_mute_key", "whisper_unload_minutes", "talk_tap", "focus_reach_back", "focus_on_prompt", "titles", "reply_language", "language_voices",
                    "talk_feedback", "sound_volume", "volume", "other_volume", "muted_asks", "ask_at_once", "ask_name", "limit_once", "unspoken_end", "mode_events_port", "mode_events_token", "aside", "aside_words", "aside_model", "aside_timeout", "aside_claude", "projects_dir"):
            if key in user:
                setattr(cfg, key, user[key])
        wanted = user.get("overlay") or {}
        cfg.overlay.update({k: v for k, v in wanted.items() if k != "hotkeys"})
        cfg.overlay["hotkeys"].update(wanted.get("hotkeys") or {})
        if env.get("SIDETONE_OVERLAY") == "off":
            cfg.overlay["enabled"] = False
        cfg.terminal.update(user.get("terminal") or {})
        if env.get("SIDETONE_TERMINAL") == "off":  # write to no terminal at all
            cfg.terminal.update(tint="off", pulse=False, title=False)
        return cfg

    def _checked(self, user: dict, path: str) -> dict:
        """`user` without the values of the wrong kind (a word where a number belongs:
        "context_warn": "80%"), each named in hub.log, so its default stays. Before, one such
        value made every overlay update fail."""
        kinds = {f.name: f.type for f in dataclasses.fields(self)}
        out = {}
        for key, value in user.items():
            if key in ("overlay", "terminal") and isinstance(value, dict):
                defaults = overlay_mod.DEFAULTS if key == "overlay" else terminal_mod.DEFAULTS
                value = {k: v for k, v in value.items() if self._fits_default(f"{key}.{k}", v, defaults.get(k), path)}
                if key == "overlay" and "hotkeys" in user[key]:
                    hotkeys = user[key]["hotkeys"]
                    value["hotkeys"] = ({k: v for k, v in hotkeys.items() if self._fits_default(f"overlay.hotkeys.{k}", v, "", path)}
                                        if isinstance(hotkeys, dict) else {})
            elif key in kinds and not _fits(value, str(kinds[key])):
                log(self, "hub.log", f"{path}: {key} = {json.dumps(value)} is not a {kinds[key]}; using the default")
                continue
            out[key] = value
        return out

    def _fits_default(self, name: str, value, default, path: str) -> bool:
        """Whether `value` is of the kind of `default` (anything, when there is no default)."""
        if default is None or _fits(value, type(default).__name__):
            return True
        log(self, "hub.log", f"{path}: {name} = {json.dumps(value)} is not a {type(default).__name__}; using the default")
        return False


def _fits(value, annotation: str) -> bool:
    """Whether a value read from config.json is of a kind its annotation allows ("bool | str").
    Whole and decimal numbers stand for each other; true and false are not numbers."""
    for kind in (k.strip() for k in annotation.split("|")):
        if kind in ("float", "int"):
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                return True
        elif kind in ("str", "bool", "dict", "list"):
            if isinstance(value, {"str": str, "bool": bool, "dict": dict, "list": list}[kind]):
                return True
        else:
            return True  # a kind not checked here
    return False




def _runs(shell: str, command: str) -> bool:
    """Is this shell of the Bash tool running that command? Its command line holds the command
    in single quotes, so a command is known by its start, up to its first quote. Two commands
    of one session can start at the same moment (a helper of the session runs its own), and
    only the one that was asked about says the question is answered."""
    start = command.split("'")[0].strip()[:60]
    return start in shell if len(start) >= 6 else True


def _spoken_name(name: str) -> str:
    """A session's name as it is said aloud: "api-server" becomes "api server"."""
    return re.sub(r"[-_.]+", " ", name).strip()


def name_to_say(s) -> str:
    """Who a session is, said aloud: its title, which tells sessions of one folder apart by
    ear ("sidetone 6" does not), else its name."""
    return s.title.rstrip(" .!?\u2026") or _spoken_name(s.name)


KEPT_LINES = 40  # how many of the last lines said are kept across a restart
BUSY = ("working", "needs_you")  # states of a session in the middle of a turn
# Speech kind -> overlay glyph. None: the session's own state (a side answer comes while it works on).
FLASH_LOOK = {"allowed": "done", "denied": "failed", "progress": "working", "aside": None}
NUMBER_WORDS = ("One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten", "Eleven", "Twelve")


def roll_call(sessions: list) -> str:
    """The roll call key's line, from each session's (name as said, state), in the bar's order:
    those that need you first and by name, then those that failed, then the rest counted. One
    of a kind is named. A turn that ended with its work still running counts as working."""
    def said(states: tuple, one: str, many: str, named: bool) -> str:
        names = [who for who, state in sessions if state in states]
        if len(names) < 2:
            return f"{names[0]} {one}." if names else ""
        count = NUMBER_WORDS[len(names) - 1] if len(names) <= len(NUMBER_WORDS) else str(len(names))
        return f"{count} {many}" + (": " + ", ".join(names) if named else "") + "."

    parts = (said(("needs_you",), "needs you", "need you", True), said(("failed",), "failed", "failed", True),
             said(("working", "background"), "is working", "are working", False),
             said(("done",), "is done", "are done", False), said(("idle",), "is idle", "are idle", False))
    return " ".join(p[0].upper() + p[1:] for p in parts if p) or "No sessions are open."


CJK = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uf900-\ufaff]")


def aside_question(text: str, words: list) -> str:
    """The question in spoken words that open with one of `words` ("By the way, where is it?"
    gives "where is it?"), or "" when they do not, or nothing follows."""
    for opening in sorted((w for w in words if isinstance(w, str) and w.strip()), key=len, reverse=True):
        spaced = r"\s+".join(map(re.escape, opening.split()))
        end = "" if CJK.match(opening.strip()[-1]) else r"\b"  # Chinese is written without spaces between words
        m = re.match(rf"\W*(?:(?:{ASIDE_LEAD})\W+)*{spaced}{end}\W*(\w.*)", text, re.IGNORECASE | re.DOTALL)
        if m:
            return m.group(1).strip()
    return ""


# What may stand before and after the words that clear a conversation. The speech model
# writes "Claude" as "cloud" as often as not.
CLEAR_LEAD = re.compile(r"((hey|hi|hello|ok|okay|alright|all right|right|yeah|yes|sure|oh|so|um|uh|well|and|also|then|now|"
                        r"claude|cloud|please|just|quickly|can you|could you|would you|will you|lets|i want to|i want you to|"
                        r"ill|i will|id like to|i would like to) )+")  # "I'll": how "alright" came through once
CLEAR_TAIL = re.compile(r"( (please|now|for me|thanks|thank you|claude|cloud|again))+$")
CLEAR_SMALL = re.compile(r"\b(the|this|that|your|my|our|a|whole|entire|current)\b")


def asks_to_clear(text: str, words: list) -> bool:
    """Whether these spoken words are the order to clear the conversation: one of `words`,
    with nothing before it but a greeting and nothing after it but a "please". Small words
    count for nothing ("clear chat", "clear this chat", "clear your context"). Anything
    more is a sentence for the session ("clear the chat history file from the repo")."""
    def plain(said: str) -> str:
        said = re.sub(r"['\u2019]", "", str(said or "").lower())
        said = " ".join(re.sub(r"[^\w]+", " ", said.replace("/", " slash ")).split())
        return " ".join(CLEAR_SMALL.sub(" ", said).split())
    said = plain(text)
    m = CLEAR_LEAD.match(said)
    said = said[m.end():] if m else said
    said = CLEAR_TAIL.sub("", said)
    return bool(said) and said in {plain(w) for w in words if isinstance(w, str)} - {""}


def session_model(projects_dir: str, sid: str) -> tuple[str, str]:
    """The model and effort a session last answered with, read from the end of Claude Code's
    record of it; "" for what cannot be found. The model can change in the middle of a
    session, so it is looked up each time."""
    for path in glob.glob(os.path.join(glob.escape(projects_dir), "*", glob.escape(sid) + ".jsonl")):
        try:
            with open(path, "rb") as f:
                f.seek(max(0, os.path.getsize(path) - 1_000_000))
                lines = f.read().decode("utf-8", "replace").splitlines()
        except OSError:
            continue
        for line in reversed(lines):
            if '"assistant"' not in line:
                continue
            try:
                entry = json.loads(line)
            except ValueError:  # the first line of the part that was read is cut
                continue
            if not isinstance(entry, dict) or entry.get("type") != "assistant" or entry.get("isSidechain"):
                continue
            message = entry.get("message") if isinstance(entry.get("message"), dict) else {}
            model, effort = message.get("model"), entry.get("effort")
            if isinstance(model, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._\[\]-]*", model):
                return model, effort if isinstance(effort, str) and re.fullmatch(r"[a-z]+", effort) else ""
    return "", ""


def spoken_answer(reply: str, limit: int = 500) -> str:
    """A side answer as it is said aloud: the speak line if the copy wrote one after all, no
    markup, and no more than a few sentences."""
    text = speech_from_message(reply) or re.sub(r"</?speak[^>]*>", " ", reply)
    text = re.sub(r"\s+", " ", re.sub(r"[`*#_]+", "", text)).strip()
    if len(text) > limit:
        cut = text[:limit]
        text = cut[:max(cut.rfind(". "), cut.rfind("? "), cut.rfind("! ")) + 1] or cut.rsplit(" ", 1)[0] + "\u2026"
    return text


def _end(proc: subprocess.Popen) -> None:
    """End a process we started in a group of its own, with whatever it started."""
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except OSError:
        pass


def _same_call(tool: str, asked: dict, ran: dict) -> bool:
    """Is the tool call that ran the one a prompt was open for? A question answered in the
    terminal comes back with the answers added to it, so only its questions are compared."""
    if tool == "AskUserQuestion":
        return asked.get("questions") == ran.get("questions")
    if tool == "ExitPlanMode":  # one plan open at a time; what comes back may carry the plan as edited
        return True
    return asked == ran


def _answerable(tool_input: dict) -> list:
    """The questions of an AskUserQuestion call if the number keys can answer all of them:
    two to four options each, one to choose or several to tick. Otherwise an empty list."""
    questions = tool_input.get("questions")
    if not isinstance(questions, list) or not questions:
        return []
    for q in questions:
        options = q.get("options") if isinstance(q, dict) else None
        if (not isinstance(options, list) or not 2 <= len(options) <= 4
                or not q.get("question") or not all(isinstance(o, dict) and o.get("label") for o in options)):
            return []
    return questions


def _read_out(question: dict, place: str = "") -> str:
    options = " ".join(f"{NUMBER_WORDS[i]}: {o['label']}." for i, o in enumerate(question["options"]))
    return f"Question{' ' + place if place else ''}: {question['question']} {options}" + (" Tick any, then confirm." if question.get("multiSelect") else "")


def _plan_title(tool_input: dict) -> str:
    """The first heading of an ExitPlanMode plan, without "Plan:", else ""."""
    heads = [l.lstrip("#").strip() for l in str(tool_input.get("plan") or "").splitlines() if l.startswith("#")]
    return re.sub(r"^plan\s*:\s*", "", heads[0], flags=re.I).replace("`", "").rstrip(".") if heads else ""


def _plan_summary(tool_input: dict) -> tuple[str, bool]:
    """The plan's "Summary:" line (asked for by hooks/voice-reminder.sh in plan mode) and True,
    else its first paragraph of text and False: that one is often context, not fit to be said."""
    paragraphs = re.split(r"\n\s*\n", str(tool_input.get("plan") or ""))
    for p in paragraphs:
        line = re.sub(r"^[>*_\s]*summary[*_]*\s*:[*_]*\s*", "", p.strip(), flags=re.I)
        if line != p.strip():
            return " ".join(line.split()).replace("`", ""), True
    texts = ("\n".join(l for l in p.splitlines() if not l.lstrip().startswith("#")) for p in paragraphs)
    return " ".join(next((t for t in texts if t.strip()), "").split()), False


def _dialog_line(tool: str, tool_input: dict) -> str:
    """What to say for a plan, or a question the number keys cannot answer, once Claude Code says it waits."""
    if tool == "ExitPlanMode":
        title = _plan_title(tool_input)
        summary, given = _plan_summary(tool_input)
        said = f" {summary.rstrip('.')}." if given and summary else ""
        return f"My plan is ready{': ' + title if title else ''}.{said} Say yes to approve it, or tell me what to change."
    questions = tool_input.get("questions")
    first = questions[0] if isinstance(questions, list) and questions and isinstance(questions[0], dict) else {}
    return f"Question: {first['question']}" if first.get("question") else "I have a question for you."


def _ago(seconds: float) -> str:
    """How long ago a line of the history was said, in at most three letters so the column
    keeps one width: now, 1m to 59m, 1h to 23h, then days."""
    minutes = int(seconds // 60)
    if minutes < 1:
        return "now"
    return f"{minutes}m" if minutes < 60 else f"{minutes // 60}h" if minutes < 1440 else f"{min(minutes // 1440, 99)}d"


def gap(cfg: Config, wide: bool = False) -> str:
    """What goes between two parts of a line (see Config.separator); `wide` for a line of keys."""
    sign = str(cfg.separator or "").strip()
    if sign:
        return f"  {sign}  " if wide else f" {sign} "
    return "    " if wide else "   "


def context_mode(cfg: Config) -> str:
    """Where a session's context shows: arc, text, both or off (see Config.context_shown)."""
    wanted = cfg.context_shown
    if wanted is False or wanted in ("off", "none", "never"):
        return "off"
    return wanted if wanted in ("text", "both") else "arc"


def _elapsed(seconds: float) -> str:
    minutes = int(seconds // 60)
    if minutes < 1:
        return "<1m"
    return f"{minutes}m" if minutes < 60 else f"{minutes // 60}h{minutes % 60:02d}"


# A permission prompt answered by voice with a bare yes or no. Only the whole utterance counts,
# so "no, use pnpm instead" is still more to go on. "Okay" is left out: it is said to oneself
# too.
SPOKEN_YES = {"yes", "yeah", "yep", "yup", "sure", "go ahead", "go for it", "do it", "allow it", "allow", "approve",
              "approved", "yes do it", "yes go ahead", "sì", "si", "certo", "vai", "procedi", "va bene", "fallo",
              "好", "好的", "是", "是的", "可以", "行"}
SPOKEN_NO = {"no", "nope", "nah", "don't", "dont", "do not", "don't do it", "deny", "deny it", "refuse", "no thanks",
             "non farlo", "no grazie", "不", "不要", "不行", "别", "不用"}


def spoken_verdict(text: str) -> str | None:
    """"allow" or "deny" for words that are nothing but a yes or a no, else None."""
    words = re.sub(r"[^\w\s']+", " ", text.lower()).split()
    while words and words[-1] in ("please", "thanks", "thank", "you", "grazie"):
        words.pop()
    said = " ".join(words)
    return "allow" if said in SPOKEN_YES else "deny" if said in SPOKEN_NO else None


def aside_mode(cfg: Config) -> str:
    """`Config.aside` as "busy", "always" or "off" (a switch since 2026-11-21: on is "busy")."""
    if isinstance(cfg.aside, bool):
        return "busy" if cfg.aside else "off"
    return str(cfg.aside)


def interrupts(cfg: Config) -> bool:
    """Whether the cancel key may interrupt a session (`Config.cancel_stops`, old words too)."""
    return cfg.cancel_stops not in (False, "never", "false", "off")


def log(cfg: Config, name: str, line: str) -> None:
    try:
        with open(os.path.join(cfg.state, name), "a") as f:
            f.write(f"{time.strftime('%F %T')} {line}\n")
    except OSError:
        pass
