# Inspiration from similar products

Features from other voice tools, coding-agent notch apps and Windows overlays that Sidetone
could borrow. Researched on 2026-11-22 from the products' own sites, docs and changelogs,
plus reviews and Product Hunt pages where nothing better exists. Each line links its source.
Where a source is a third party, or something could not be checked, the line says so.

Things Sidetone already has (push-to-talk, confirm before sending, take back, side questions,
clear by voice, release delay, Discord push to mute, allow and deny keys, answering questions,
usage, history, mute, repeat, glass, bar and island) are left out. Ideas already on `TODO.md`
get one line saying so. Each idea is marked **Fits well**, **Maybe** or **Not for us**.

## Top picks

Ranked by how much they cut attention latency or would delight someone using it.

1. **Lower Other Sound While Sidetone Speaks** (Superwhisper, Wispr Flow, Aqua Voice). The
   author's own setup is a YouTube video playing while sessions talk. Turning the video down
   for the length of a spoken line and while the talk key is held means a summary is heard the
   first time, with no repeat key and no glance at the bubble. Superwhisper offers Keep
   Playing, Pause, Mute, Lower and Muffle
   ([modes](https://superwhisper.com/docs/modes/modes)). Wispr Flow mutes by default on Windows
   ([auto-mute](https://docs.wisprflow.ai/articles/7231650589-auto-mute-music-while-dictating-on-macos-how-audio-detection-works)).
   On Windows the overlay could lower other apps' playback sessions. The Discord attempt that
   failed was on a capture stream; playback streams are what the Volume Mixer itself changes
   ([ISimpleAudioVolume](https://learn.microsoft.com/en-us/windows/win32/api/audioclient/nn-audioclient-isimpleaudiovolume)).
   The WSL voice stream (`msrdc`) must be left alone. **Built 2026-11-26** for the spoken
   line (`other_volume`, see `docs/dev/features.md`); not while the talk key is held.
2. **Session-Aware Dictionary** (Wispr Flow Dictionary and Variable Recognition, Aqua Deep
   Context). Give faster-whisper the words this session is likely to hear: session names,
   the project folder, file and function names in its working folder, and words you corrected
   before. faster-whisper takes `hotwords` and `initial_prompt`
   ([transcribe.py](https://raw.githubusercontent.com/SYSTRAN/faster-whisper/master/faster_whisper/transcribe.py)).
   A misheard name means another round trip to the session. Aqua matches dictionary terms
   by how they sound ([changelog](https://aquavoice.com/changelog)), and `espeak-ng` is
   already installed.
3. **Hands-Free Lock** (Wispr Flow). Start recording without holding three keys, for a long
   instruction or a hand on the mouse. Wispr starts it with a double tap of the push-to-talk
   key within half a second, or with a separate key, and stops it with one more press
   ([hands-free](https://docs.wisprflow.ai/articles/6391241694-Use-Flow-hands-free)). In
   Sidetone a quick tap already moves the focus, so a key of its own (or the talk key plus a
   second key while held) fits better than a double tap.
4. **Waiting Clock and Reminders** (AgentValley, CodeIsland, Chimlo). A light that needs you
   shows how long it has waited, the oldest comes first, and after a few minutes the voice
   says it again, shorter. AgentValley shows a red badge with the wait time, oldest first
   ([Product Hunt](https://www.producthunt.com/products/agentvalley)). CodeIsland has opt-in
   follow-up reminders for approvals and questions nobody answered
   ([README](https://github.com/wxtsky/CodeIsland)). This deals with a session that waits
   20 minutes on a prompt, the problem Notchcode's maker built his app for
   ([Product Hunt](https://www.producthunt.com/products/notchcode)).
5. **Always Allow, and Hold for Risky Commands** (AgentPeek, CodeIsland, Chimlo, Coder Island,
   ClaudeNotch). A third answer beside Allow and Deny, by key or by saying "always". Claude Code's
   PermissionRequest hook can return `updatedPermissions`, and it hands the hook the
   `permission_suggestions` to send back
   ([hooks docs](https://code.claude.com/docs/en/hooks.md)). ClaudeNotch asks for a
   press-and-hold for `rm -rf`, `sudo` and force-push, and shows them on a card of their own
   ([site](https://rawsun007.github.io/claude-notch/)). The same safeguard would stop a
   quick spoken "yes" from allowing a destructive command.
6. **Copied Text Goes With Your Words** (Superwhisper). Copy an error from the browser, hold
   the talk key, say "fix this", and the session gets the words and the copied text. You
   don't have to switch to the terminal and paste. Superwhisper takes clipboard text copied
   within 3 seconds before or during a recording, and a sign lights up when it does
   ([recording window](https://superwhisper.com/docs/get-started/interface-rec-window)). The
   overlay runs on Windows and can read the clipboard. Show a small sign on the light when it
   is attached.
7. **Resend or Retry the Last Words** (Wispr Flow, Aqua Voice). Keep the last recording. One
   key sends the same words to the session in focus, for words that went to the wrong one.
   Another runs the recording again through a bigger model or in another language. Wispr has
   Paste Last Transcript, an Undo after a cancel, and retry from history
   ([shortcuts](https://docs.wisprflow.ai/articles/2612050838-supported-unsupported-keyboard-hotkey-shortcuts),
   [hands-free](https://docs.wisprflow.ai/articles/6391241694-Use-Flow-hands-free),
   [what's new](https://wisprflow.ai/whats-new)). Aqua can rerun a transcription from history
   ([changelog](https://aquavoice.com/changelog)). It is also a quick fix for the wrong
   language heard on short clips (`TODO.md` step 3).
8. **Your Attention Latency** (Wispr Flow Insights). A weekly page or spoken line with how
   long sessions waited for you, median and worst, and how many were answered without opening
   the terminal. Wispr's Insights tab shows words per minute, a daily streak heatmap and a
   "Your Voice" profile ([what's new](https://wisprflow.ai/whats-new)). Sidetone's version
   would measure its own pitch, and give the numbers `TODO.md` step 6 wants to publish.

## Wispr Flow

A dictation app for Mac, Windows, iOS and Android
([what is Flow](https://docs.wisprflow.ai/articles/2772472373-what-is-flow)). It processes speech
in the cloud. Details of how the Flow Bar looks come partly from a
[third-party design reference](https://cdn.jsdelivr.net/npm/@agent-native/core@0.124.6/corpus/templates/clips/desktop/design-refs/wispr-ux.md)
written for another project, not from Wispr; those lines say so.

### The Flow Bar: how it looks and moves

- **Idle Bubble** (Maybe). A small bubble stays on screen when idle. It shows that Flow is
  ready, and clicking it starts dictation
  ([hands-free](https://docs.wisprflow.ai/articles/6391241694-Use-Flow-hands-free); size,
  colors and motion are not published, per the
  [design reference](https://cdn.jsdelivr.net/npm/@agent-native/core@0.124.6/corpus/templates/clips/desktop/design-refs/wispr-ux.md)).
  Sidetone's bar already does this job.
- **White Bars That Follow Your Voice** (already built). While listening the bar widens and
  shows white bars that stay low in silence and rise as you speak, the same widget as the
  microphone test in onboarding (design reference above). Sidetone's voice bars in the light
  match this.
- **No Separate Processing State** (Maybe). On release the bars stop and the text is pasted;
  the paste is the success signal (design reference above). Sidetone shows a "transcribing"
  sign. Once transcription is under about half a second, that sign could be dropped too.
- **Shrinks and Fades When Unused** (Maybe). Flow's Android bubble shrinks after 5 seconds of
  inactivity and has an opacity slider from 20 to 100 percent
  ([what's new](https://wisprflow.ai/whats-new), April 24, 2026). In Sidetone, the bar could
  dim when nothing is happening and come back to full strength when a session speaks or
  needs you, as a setting.
- **Drag to Any Edge, Remembered** (already built). The bar can be dragged to the left, right
  or bottom edge and stays there ([what's new](https://wisprflow.ai/whats-new), July 9, 2026).
- **Language Picker in the Bar** (Maybe). One click on the bar switches the dictation
  language, among the languages chosen in settings
  ([what's new](https://wisprflow.ai/whats-new), March 31, 2026). For Sidetone, a key or a
  click on the light could fix the language of the next recording. That deals with the
  short-clip problem in `TODO.md` step 3 without guessing.
- **Quiet Start on Windows** (already built). Flow starts at login with the tray icon and
  bar ready, and its hub window does not open
  ([what's new](https://wisprflow.ai/whats-new), August 21, 2026).

### Hotkeys

- **Hold or Toggle** (Fits well, top pick 3). Hold to talk, or start hands-free with its own
  key or a double tap, and stop with one more press
  ([hands-free](https://docs.wisprflow.ai/articles/6391241694-Use-Flow-hands-free)).
- **Cancel Within Half a Second** (Maybe). Pressing the hands-free key again within half a
  second of starting cancels instead of pasting, and the cancel notice offers Undo
  ([hands-free](https://docs.wisprflow.ai/articles/6391241694-Use-Flow-hands-free)). An Undo
  after Sidetone's cancel key during a recording would send the words after all.
- **Keys Ignored While Busy** (Maybe). Presses are ignored while Flow is stopping,
  processing or retrying (same page). Worth checking that Sidetone handles a talk press
  during transcription on purpose.
- **Mouse Buttons as Keys** (Fits well). Middle click and mouse buttons 4 and 5 can be the
  push-to-talk key, alone or with modifiers, and they no longer reach other apps
  ([shortcuts](https://docs.wisprflow.ai/articles/2612050838-supported-unsupported-keyboard-hotkey-shortcuts)).
  Aqua and Raycast added the same ([Aqua changelog](https://aquavoice.com/changelog),
  [Raycast changelog](https://www.raycast.com/changelog/windows/2)). With a hand on the mouse
  during a video, a side button as the talk key saves reaching for Ctrl+Alt+Space. The
  overlay's mouse hook could take it.
- **Up to Four Keys per Action, Conflict Warning** (Maybe). Each action takes up to four
  bindings, and a hands-free key inside the push-to-talk key saves but warns for five
  seconds (same page). Sidetone's settings window could warn the same way when one key
  contains another.
- **Rebindable Cancel and Enter** (already built). Cancel and Enter can be rebound, for Vim
  and terminals ([what's new](https://wisprflow.ai/whats-new), March 31, 2026).

### Command Mode

- **A Key for Instructions, Not Words** (Maybe). A separate key: hold it, say an instruction,
  and Flow edits the selected text, drafts a reply, or searches with Perplexity
  ([Command Mode](https://docs.wisprflow.ai/articles/4816967992-how-to-use-command-mode)).
  Sidetone does this today with spoken openings ("by the way", usage, clear the chat). A
  separate "talk to Sidetone" key would let any wording reach the hub instead of the session
  ("allow all", "stop everything", "which one is waiting?"), with no magic phrases.
- **Result Where You Can See It** (Not for us). With no text field focused, Flow shows the
  result in a notification and copies it (same page). Sidetone speaks.

### Auto-Editing and Filler Removal

- **Backtrack** (Not for us). "Coffee at 2 actually 3" becomes "coffee at 3", and "scratch
  that" drops the abandoned part
  ([Smart Formatting & Backtrack](https://docs.wisprflow.ai/articles/5373093536-how-do-i-use-smart-formatting-backtrack)).
  Claude reads a correction in a raw transcript without help. A spoken discard was also
  turned down for Sidetone ("never mind" could throw away a message meant).
- **Cleanup Levels** (Not for us). None, Light (removes fillers, fixes grammar) and Medium
  (also rewrites for clarity) (same page). It would add a model call before sending, and
  Claude does not need it.
- **Spoken Punctuation and Lists** (Not for us). "New line", "question mark", and numbers
  spoken in a row become a list (same page).
- **Prompt Engineer Transform** (Not for us). Rewrites a dictation into a structured AI
  prompt ([what's new](https://wisprflow.ai/whats-new), May 1, 2026). Claude is the reader
  already.

### Personal Dictionary and Context

- **Dictionary That Learns** (Fits well, top pick 2). Correct a misheard word and Flow adds
  it; terms can be added by hand ([features](https://wisprflow.ai/features)). Sidetone could
  learn from a recording that is taken back and then typed the right way, or offer
  `sidetone word add NAME`, as Raycast has "Add Word to Vocabulary"
  ([Raycast changelog](https://www.raycast.com/changelog/windows/2)).
- **Variable Recognition** (Fits well, part of top pick 2). Flow reads function, class and
  variable names from the editor and wraps them in backticks
  ([variable recognition](https://docs.wisprflow.ai/articles/8554805225-variable-recognition),
  [IDEs](https://docs.wisprflow.ai/articles/6434410694-use-flow-with-cursor-vs-code-and-other-ides)).
  The hub knows each session's working folder, so it can collect names from it without
  reading the screen.
- **File Tagging** (Fits well). Saying a file name with its extension, or "at" before it,
  makes an @-tag in Cursor and Windsurf (same IDE page). Claude Code reads `@path` too: the
  hub could turn "at hub dot py" into `@hub/hub.py` when the file exists in that session's
  folder.
- **Context Awareness** (Not for us as built). Flow sends app info, the text box and on-screen
  text with each dictation ([context awareness](https://docs.wisprflow.ai/articles/4678293671-feature-context-awareness);
  the page's two versions disagree on what is sent when it is off). Reading the screen
  is more than Sidetone needs, and one review reports controversy over screenshots
  ([Spokenly review](https://spokenly.app/blog/wispr-flow-review), a competitor's blog, not
  verified).

### Snippets and Styles

- **Snippets** (Fits well). A spoken cue inserts a longer saved text
  ([features](https://wisprflow.ai/features)). Sidetone version: "run the checks" expands
  to a saved instruction or a slash command before the hub hands it over, with a list in
  the settings window. Long requests you repeat every day get shorter to say.
- **Styles per App** (Not for us). Tone set per kind of app, casual to formal, English and
  desktop only ([features](https://wisprflow.ai/features),
  [AlternativeTo news](https://alternativeto.net/news/2025/10/wispr-flow-introduces-personalized-text-formatting-by-app-type)).
  The spoken line could go the other way, with its length and tone chosen per project.
  Maybe, later.

### Whispering

- **Works When You Whisper** (Maybe). Flow keeps working when you speak quietly
  ([features](https://wisprflow.ai/features)). One guide puts accuracy at 92 to 95 percent
  against 97 at normal volume ([Sid Saladi](https://sidsaladi.substack.com/p/wispr-flow-101-the-complete-guide);
  not verified). For Sidetone, raise the gain of a quiet recording before Whisper, and
  measure whether short whispered words still come through.

### The Hub, History and Insights

- **Searchable History With Retry and Playback** (Fits well, top pick 7). History is grouped
  by date, entries can be copied, flagged or retried, and audio from the last 14 days can be
  played back ([navigating the app](https://docs.wisprflow.ai/articles/5096240724-navigating-the-wispr-flow-app-desktop-ios-and-android),
  [what's new](https://wisprflow.ai/whats-new), August 5, 2026). Hearing your own clip next to
  what Whisper wrote is also the "practice speaking" item, already on `TODO.md` step 7.
- **Recover After Quitting** (Not for us). Audio from a dictation cut off by quitting is kept
  and can be finished from history ([what's new](https://wisprflow.ai/whats-new), May 1,
  2026). That is a development-time fault for Sidetone.
- **Insights** (Fits well, top pick 8). Words per minute against other users, words cleaned
  up, top apps, a daily streak heatmap, a "Your Voice" profile after 2,000 words, team
  leaderboards ([what's new](https://wisprflow.ai/whats-new), April 24, 2026).
- **Usage Dashboards for Teams** (Not for us) ([features](https://wisprflow.ai/features)).

### Errors and Latency

- **Silent Microphone Warning** (Fits well). If the microphone picks up nothing when you
  start, Flow warns at once, so you don't learn it after letting go
  ([what's new](https://wisprflow.ai/whats-new), October 9, 2026). In Sidetone, after about a
  second of a flat level while the key is held, the light could show a struck microphone and
  play the "not sent" sound, before the hold is wasted.
- **"Speaking a Different Language?"** (Maybe). When it hears a language outside the chosen
  set, Flow offers to add it ([what's new](https://wisprflow.ai/whats-new), September 28 and
  October 9, 2026). It ties to `TODO.md` step 3.
- **One-Tap Retry, Marked in Orange** (Fits well, top pick 7). Failed transcripts are marked
  and have a retry button ([what's new](https://wisprflow.ai/whats-new), June 17, 2026).
- **Latency Down 30 Percent** (for comparison). Wispr published a 30 percent drop since
  January, with no absolute figure ([what's new](https://wisprflow.ai/whats-new), July 9,
  2026). Flow publishes no end-to-end latency figure
  (design reference above), so a measured number from Sidetone would stand out on release.
- **Time Limit Warnings** (Not for us). A warning at 19 minutes and a stop at 20, keeping the
  audio ([hands-free](https://docs.wisprflow.ai/articles/6391241694-Use-Flow-hands-free)).

### Sounds

- **Interaction Sounds** (Maybe). A ping when Flow is ready to listen, as a setting
  ([auto-mute page](https://docs.wisprflow.ai/articles/7231650589-auto-mute-music-while-dictating-on-macos-how-audio-detection-works);
  the design reference says there is no stop sound). Sidetone has sent, waiting and not sent,
  but no "listening" sound. A very short tick when the recorder is really open would tell an
  eyes-free user when to start talking. Short sounds for states are already on `TODO.md`
  step 4.
- **Mute or Pause Media While Dictating** (Fits well, top pick 1). Mute is off by default on
  Mac and on by default on Windows, and "Pause music while dictating" is an alternative
  (same page).
- **Notification Categories Muted One by One** (Maybe). Tips, reminders and milestones can be
  muted separately ([what's new](https://wisprflow.ai/whats-new), March 31, 2026).

### Coding Agents and Sending

- **"Press Enter"** (Not for us). Ending a dictation with "press enter" submits it; it is
  off by default because it sends at once
  ([prommer.net](https://prommer.net/en/productivity/wispr-flow-press-enter/), which measured
  106 of 145 hits, 73 percent; one report says it did not register in Claude Code
  ([issue](https://claudeissues.com/issue/39983-simulated-enter-keypress-from-voice-tools-wispr-flow-not-registered-in-raw-mode))).
  Sidetone sends on release already.
- **Long Dictations Stay Visible in Claude Code** (Not for us). Flow stopped long pastes
  collapsing into "[Pasted N lines]" in Claude Code and Codex
  ([what's new](https://wisprflow.ai/whats-new), May 1, 2026). Sidetone does not paste into
  the terminal.

### Onboarding

- **Try It Yourself Sandbox** (already on `TODO.md` step 7, "practice speaking"). Setup
  ends in a practice area with a pretend Gmail and Notion, after a microphone test with the
  same bars as the Flow Bar (third-party
  [design reference](https://cdn.jsdelivr.net/npm/@agent-native/core@0.124.6/corpus/templates/clips/desktop/design-refs/wispr-ux.md),
  not verified with Wispr). New detail: Sidetone's made-up sessions (`hub/demo.py`) could be
  that sandbox, with one demo session that speaks, asks permission and answers by voice.
- **Sign-In Slides** (Not for us). The login screen shows what Flow can do
  ([what's new](https://wisprflow.ai/whats-new), August 21, 2026).

## Superwhisper

A Mac dictation app, local or cloud, built around modes.

- **Modes per App** (Maybe). A mode (voice only, message, mail, note, custom instructions)
  turns on by itself in chosen apps or websites, and each mode has its own speech model
  ([modes](https://superwhisper.com/docs/modes/modes)). For Sidetone: talking settings per
  project, such as a bigger model or confirm before sending for one repo.
- **What Happens to Other Sound** (Fits well, top pick 1). Keep Playing, Pause, Mute, Lower
  or Muffle, per mode (same page).
- **Clipboard and Selection as Context** (Fits well, top pick 6). Text copied within 3 seconds
  before or during a recording is taken along, with a sign that lights when it is
  ([recording window](https://superwhisper.com/docs/get-started/interface-rec-window)).
- **Confirm Before Throwing Away a Long Recording** (Fits well). Esc cancels a recording under
  30 seconds at once and asks first for a longer one (same page). Sidetone's cancel key could
  do the same, so a long instruction is not lost to a slip.
- **Mini Window** (already built). A compact indicator that, on hover, shows the mode and a
  stop button; right click opens settings and history (same page). Like Sidetone's bar.
- **Live Words While Recording** (Maybe). With a realtime model, words appear as you speak
  (same page). Sidetone would need streaming Whisper. On the graphics card (`TODO.md` step 3)
  it might fit; measure the cost first.

## Aqua Voice

Dictation focused on accuracy, with its own model, Avalon, for English
([Aqua vs Wispr](https://aquavoice.com/blog/aqua-voice-vs-wispr-flow)).

- **Deep Context** (Fits well as a dictionary, part of top pick 2). Reads the active screen to
  get a variable name, a teammate's handle or a CLI flag right
  ([voice coding](https://aquavoice.com/blog/voice-coding-cursor-claude-code)).
- **Custom Dictionary, Matched by Sound** (Fits well, top pick 2). Up to 800 entries on Pro,
  and terms matched by how they sound (same page,
  [changelog](https://aquavoice.com/changelog), October 6, 2026).
- **Microphone Start From 298 to 122 ms** (Fits well, as a measurement). Aqua measured and cut
  the time to open the microphone on Windows ([changelog](https://aquavoice.com/changelog),
  September 14, 2026). Sidetone should measure the time from key press to the first recorded
  sample (`parec` start), since words said in that gap are lost.
- **Aqua Pet** (Maybe). A pet sits where the floating bar is, listens while you talk and
  "throws your words into the text field" (changelog, October 15, 2026). A delight option
  for a layout setting.
- **Liquid Glass Bar With an Orb and Waveform** (already built, close). Mac, September 22,
  2026 (changelog).
- **Send It** (Not for us). Saying "send it" ends a hands-free dictation and presses a key you
  choose (changelog, July 26 and 29, 2026).
- **Ignore Virtual Microphones** (Maybe). Virtual inputs can be blacklisted so a real
  microphone is picked (changelog, September 4, 2026). Sidetone records the default source
  (`mic_source`); a check that it is not a monitor or virtual device would help new users.
- **Edit Mode** (Not for us). Select text and say the change (changelog, July 20, 2026).

## OpenWhispr

Open source dictation for Mac, Windows and Linux, local or cloud
([llms.txt](https://openwhispr.com/llms.txt)).

- **Call the Agent by Name** (Maybe). Saying the agent's name at the start of a dictation
  sends it to the agent instead of typing it ([agent mode](https://docs.openwhispr.com/guides/agent-mode.md)).
  For Sidetone: start with a session's name ("docs, run the tests") to reach it without
  moving the focus. Names that sound alike could send words to the wrong session, so it
  needs care.
- **Tap or Hold** (Fits well, top pick 3). The hotkey works as tap-to-record or
  hold-to-talk ([scriptbyai](https://www.scriptbyai.com/openwhispr-dictation-meeting-notes/),
  third party).
- **Answer in a Floating Panel** (Not for us). A spoken command's answer streams into a
  panel ([v1.9.0 release](https://newreleases.io/project/github/OpenWhispr/openwhispr/release/v1.9.0)).

## PipeVoice

Free, open source Windows dictation. Only directory pages were found, not the project's own
site, so none of this is verified.

- **Profile Chosen by the Window in Front** (Maybe). Per-app settings picked from the focused
  window ([similarlabs](https://similarlabs.com/p/pipevoice)).
- **Read Selected Text Aloud** (Maybe). Windows OCR reads selected screen text with a local
  voice (same page). For Sidetone, a key that reads the whole reply of the session in
  focus, not just its summary. It relates to "the full message" on `TODO.md` step 4 (Larger
  extras), for a listener rather than a reader.
- **Local Whisper Plus Local Ollama** (already built, the local part) (same page).

## Willow Voice

- **Style Matching** (Not for us). Learns to sound like you, adjustable in a Style Matching
  tab ([Product Hunt](https://www.producthunt.com/products/willow-voice?page=1),
  [YC launch](https://www.ycombinator.com/launches/NT7-willow-voice-voice-is-your-new-keyboard)).
  Sources disagree on whether it runs locally or in the cloud.
- **Context-Aware Names** (part of top pick 2)
  ([YC launch](https://www.ycombinator.com/launches/NT7-willow-voice-voice-is-your-new-keyboard)).

## MacWhisper

- **Always on Top, as a Toggle** (already built). The Global window floats over every app,
  and can be set not to ([Global](https://macwhisper.helpscoutdocs.com/article/16-global)).
- **AI Prompts per App** (Not for us)
  ([Sweet Bits review](https://thesweetbits.com/tools/macwhisper-review/)).
- **Send Transcripts to Webhooks, Notion, Obsidian** (Maybe, not verified on the official site)
  ([Gumroad](https://goodsnooze.gumroad.com/l/macwhisper)). For Sidetone, a webhook out for
  events, see CodeIsland below.

## Talon

Hands-free control by voice, noises and eye tracking.

- **Noises as Commands** (Maybe). A "pop" or "hiss" can be bound to an action
  ([docs](https://talonvoice.com/docs/), [1.0 changelog](https://talonvoice.com/dl/latest/changelog.html)).
  A mouth click to allow would be fun, but with a video playing it would fire by mistake.
- **Sleep Mode** (already built, as mute). Talon ignores everything until a wake command
  ([wiki mirror](https://scour.ing/@abnv/p/https://talon.wiki/Basic%20Usage/basic_usage)).
- **Eye Tracking** (Not for us). Needs a Tobii tracker (1.0 changelog).

## Notch and Overlay Apps for Coding Agents

All Mac, all silent, all fed by hooks like Sidetone. Several are on
`docs/dev/similar-projects.md` already. Product Hunt pages were the only source for some,
so those lines are the makers' claims.

### CodeIsland (wxtsky)

The fullest of them ([README](https://github.com/wxtsky/CodeIsland)).

- **Follow-Up Reminders** (Fits well, top pick 4). Opt-in reminders for approvals, questions
  and finished work nobody looked at.
- **Quiet Hours, and Mute While Away** (Fits well). Sounds stop in set hours and while the
  screen is locked or asleep. In Sidetone, lines said to a locked screen are lost. The
  overlay could tell the hub when Windows locks, and the hub would hold the lines and mark
  them not heard for catching up.
- **Push Only While Away** (new detail for `TODO.md` "phone notification"). Pushes to ntfy,
  Telegram, Slack and others go out only while you are away, and never for subagents.
- **Silence Rules per Folder** (Maybe). No alerts for chosen directories. A per-project
  "quiet" switch beside the per-project voice.
- **A Glance Dot Instead of a Sound** (Maybe). A quieter way to say a turn is done. The
  settings window could choose, per state, between voice, sound and light only.
- **Error Sound Only for a Failed Turn** (Fits well, check). A failed tool call makes no sound;
  only a turn that fails does. Worth checking Sidetone treats `PostToolUseFailure` the same.
- **Auto-Expand for Approvals and Questions, With a Hover Delay** (Maybe). Separate switches.
- **Mascot per Tool, Animated by State; a Desk Buddy** (Maybe). Pixel mascots, and an ESP32
  desk toy that sleeps, types and waves.
- **Git Branch and Worktree on Each Card** (Fits well). Tells two sessions of the same repo
  apart at a glance. The hub knows the working folder; the branch is one `git` call.
- **Short Window Labels: "5h" and "7d"** (for the usage labels). CodeIsland shows "5h and 7d
  usage percentages" ([dev.to](https://dev.to/krisying/i-turned-my-macbooks-notch-into-a-control-center-for-ai-coding-agents-2o57)),
  and AgentPeek writes "5-hour and 7-day windows" ([site](https://agentpeek.app/)).
- **Webhook Forwarding of Raw Events** (Maybe). For people's own automations.
- **SSH Remote Hosts** (Maybe). Sessions on a server beside local ones.

### Coder Island

([site](https://luokebi.github.io/coder-island/))

- **Sound Presets and Your Own Files** (Maybe, adds to `TODO.md` step 4 "short sounds").
  Mario, Pop and Chime presets, per-event toggles, and imported audio files.
- **Don't Expand for the Terminal in Front** (Not for us). Close to "stay quiet for the
  session whose terminal is in front", which the author turned down for a mute key
  (`TODO.md`, Built).
- **Usage Inline Next to Each Agent, Reset Time on Hover** (already built, close).

### ClaudeNotch

([site](https://rawsun007.github.io/claude-notch/))

- **Red and Green Diff in the Permission Card** (Fits well). Edits show their diff before you
  allow them. Sidetone's card shows the command. For an edit, a few lines of diff (or "12
  lines in hub.py") would make Allow from the overlay safe without switching.
- **Hold for Risky Commands** (Fits well, top pick 5).
- **Enter Allows, Esc Denies** (already built, as Ctrl+Alt+Y and N).
- **Limit Projection** (Fits well). Estimates when you will hit the cap at the current rate.
  Spoken with Sidetone's usage line: "at this pace the five-hour limit runs out at 16:40".
- **Spend Cap, Skill Costs, Usage Heatmap** (Not for us; the author is on a subscription).
- **Drag a Folder Onto the Notch to Start a Session** (Maybe).
- **Pet Mode** (Maybe). A creature that backflips when booped.

### Vibe Island

([Claude Code page](https://vibeisland.app/claude-code/))

- **Plan Review in the Notch** (Fits well). On ExitPlanMode the full plan shows with Markdown,
  and you approve it or send feedback. Sidetone never offers plan approvals to the keys. A
  spoken plan summary, a key to approve, and push-to-talk for feedback would cover it.
- **Jump to the Exact Tab and Split Pane in 20+ Terminals** (already built for VS Code).
- **Usage Alerts Before the Limit** (already built, `usage_warn`).

### AgentValley

([Product Hunt](https://www.producthunt.com/products/agentvalley))

- **Waiting Time Badge, Oldest First, "3 Need You"** (Fits well, top pick 4).
- **A Character That Waves and Says What It Needs** (already built, as the voice).
- **A Fishing Break at the Usage Limit** (Maybe). At the limit the crew goes fishing until
  it resets. A small delight for the light when usage runs out.
- **Finished Subagent Reports in a "Green Book"** (Maybe). Shows how many are new.

### Chimlo

([Product Hunt](https://www.producthunt.com/products/chimlo-agents-in-your-macbook-notch))

- **Allow Once or Allow for This Session** (Fits well, with top pick 5).
- **Needs-Attention Rows Move to the Top** (Maybe). Sidetone keeps your own order on purpose;
  a setting could float waiting sessions up.
- **Reopen Completed Work** (Maybe).

### AgentPeek

([site](https://agentpeek.app/), [Product Hunt](https://www.producthunt.com/products/agentpeek))

- **Always Allow Saved Into Claude Code's Own Settings** (Fits well, top pick 5). The maker
  says the rule goes back to Claude Code
  ([Product Hunt search summary](https://www.producthunt.com/products/agentpeek/launches), not
  read in full).
- **Pending Prompts Stack** (already built). Sidetone shows the oldest.
- **Local Dev Servers in the Notch** (Not for us).
- **Agent Board by Status** (Maybe). A reviewer asked for clearer priority between needs you,
  working and idle (Product Hunt page).

### Agent Notch, Notchcode, Vibe Notch, Claude Island

- **Green "Finished Since You Last Looked," Cleared by Focusing the Terminal** (already built,
  close: the white dot on lines not heard) ([Agent Notch](https://www.producthunt.com/products/agent-notch)).
- **Notchcode on Windows as a Top-Center Pill That Glows When an Agent Needs Input**
  (already built) ([Product Hunt](https://www.producthunt.com/products/notchcode)).
- **Vibe Notch, Formerly Claude Island: Approve and Deny, Chat History With Markdown**
  (already built, close) ([SourceForge](https://sourceforge.net/mirror/vibe-notch/),
  [Homebrew](https://formulae.brew.sh/cask/vibe-notch)).

## Windows Islands and Overlays

### Notchify, Isle Notch, WinIsland, DynamicWin

Media and notification islands, not for agents. The Windows Central articles could not be
read past the headline, so these come from listings.

- **Island or Notch Look** (already built, as bar and island). Notchify has a detached island
  and a notch joined to the screen top
  ([AlternativeTo](https://alternativeto.net/software/notchify/about/)).
- **Hide in Full Screen or on Chosen Apps, a Key to Show or Hide** (Maybe). Isle Notch
  ([toolradar](https://toolradar.com/tools/isle-notch)). Sidetone already handles games; a
  list of apps to hide over could be a setting.
- **One Island per Monitor, Each Set on Its Own** (Maybe). Isle Notch (same page).
- **Scroll to Switch Views** (already built, as the wheel moving the focus). DynamicWin
  ([GitHub](https://github.com/FlorianButz/DynamicWin)).

### Xbox Game Bar

- **Two Transparencies: Click-Through and Interactive** (Fits well). Pinned widgets have one
  opacity while clicks pass through and another while they take clicks
  ([transparency](https://learn.microsoft.com/en-us/gaming/game-bar/guide/transparency),
  [click-through](https://learn.microsoft.com/en-us/gaming/game-bar/guide/click-through)). For
  Sidetone: fainter while you only watch, solid while Ctrl+Alt is held. That pairs with
  "Shrinks and Fades When Unused" above.
- **Hide Input Boxes While Click-Through** (already built, close). Microsoft's own advice for
  widgets (same click-through page).

### Discord Overlay

- **Show People Always or Only While Speaking** (Fits well). The voice widget can list
  everyone or only who is talking, and names can show only while speaking
  ([Game Overlay](https://support.discord.com/hc/en-us/articles/217659737)). For Sidetone: a
  setting where idle sessions' lights fade out and only the one speaking or needing you is
  shown, for full-screen video.

### Raycast for Windows

([changelog](https://www.raycast.com/changelog/windows/2))

- **Import Settings From Wispr Flow, Aqua and Handy** (Maybe). Hotkeys included. On release,
  reading a Wispr Flow user's talk key would make switching easy.
- **Single or Double Tap of Modifiers as Hotkeys; the Recorder Warns of Conflicts** (Maybe).
- **Diagnostics Flag a Missing Microphone or Sticky Keys Conflict** (Fits well).
  `sidetone status` could check the microphone too: a short recording, and its level.
- **Background Notification When a Reply Finishes or Needs Input** (already built, by voice).

### PowerToys Command Palette Dock

([Dock docs](https://learn.microsoft.com/windows/powertoys/command-palette/dock))

- **Reserves Screen Space Like the Taskbar** (Maybe). The Dock uses the AppBar API so windows
  don't go under it. A bar along an edge would no longer cover a window's title bar.
- **Auto-Hide Until You Touch the Edge, Pinned if the Edge Is Taken** (Maybe).
- **A Key That Walks the Items** (already built, as the focus keys). Win+Alt+J focuses the
  Dock, again moves on, Shift goes back, Enter acts, Esc leaves.
- **Tint From the Windows Accent Color, Custom Color or Image** (already on `TODO.md` step 4,
  "glass tint"). New detail: "Accent Color" as one of the choices.

## What could not be verified

- The Flow Bar's exact size, colors and animation timing: Wispr does not publish them, and
  the only description is a third-party design reference.
- PipeVoice, Isle Notch, Notchify: only directory or listing pages were found; the Windows
  Central articles on Notchify could not be read past their headlines.
- AgentValley, Chimlo, Agent Notch, Notchcode and AgentPeek's Always Allow: the makers' own
  words on Product Hunt only.
- Willow's processing: its own launch post says cloud, a directory page says local.
- WinIsland: several projects share the name; the GitHub mirror that was found is gone.

## Inspiration from tools that run several coding agents

Features from cmux, Claude Code's own Agent View and agent teams, Claude Squad, CCManager and
Emdash that Sidetone could borrow. Researched on 2026-11-30 from READMEs, docs, source files
and issues on GitHub, plus the Hacker News launch threads. Each line links its source. Star
counts come from the GitHub API on 2026-11-30. Where something could not be checked, the line
says so.

None of these five is an overlay or always on top. Four are terminals or terminal UIs, and one
is a desktop app in a normal window. Sidetone stays the only one you can follow without looking at
its window. Things Sidetone already has, and ideas already in `inspiration.md` or `TODO.md`,
get one line saying so. Each idea is marked **Fits well**, **Maybe** or **Not for us**, with how
small it is.

### Top picks

Ranked by how much they cut the time between a session needing you and you noticing (and back).

1. **Background Sessions Speak and Can Be Answered** (Agent View). Claude Code's own way to run
   several sessions is now `claude --bg` and `claude agents`. A waiting row turns yellow, but you
   only see it if you are looking at that terminal. Agent View's peek **cannot answer permission
   prompts** ("Attach with → to answer them",
   [agent view](https://code.claude.com/docs/en/agent-view)), so Sidetone's allow and deny keys
   would do something Claude Code itself can't. Background sessions do run `PermissionRequest`
   hooks: v2.1.248 shows a hook's invalid answer on the row (same page, version history).
   `docs/dev/developers.md` already says "Sidetone should make those sessions speak". What to
   do: test a throwaway `claude --bg` against a silent hub (CLAUDE.md, Testing) to see which hooks
   fire (`MessageDisplay` with no terminal attached is the doubtful one). For the jump key, open a
   VS Code terminal running `claude attach <id>`, the way `new_session` already types `claude`.
   **Fits well.** Testing takes about an hour, and the jump is a few lines. Not checked: which hooks run.
2. **"2 Need You" in Every Session's Status Line** (Agent View). In a regular session the footer
   shows `← 2 agents` while background sessions wait, and the tab title reads
   `2 awaiting input · claude agents` (same page). Sidetone could ship a status line command that
   asks the hub and prints `2 need you: docs, api`, or nothing. A status line that prints nothing takes
   no row (`TODO.md`, usage item). This helps when you are deep in one terminal with the overlay
   out of sight. The author has no status line of their own (`docs/dev/facts.md`).
   **Fits well**, small: one script and an installer line. It is opt-in, because people who
   already have a status line would have to chain it.
3. **The Terminal That Needs You Lights Up** (cmux notification rings). In cmux, panes that need
   you get a blue ring and their tabs light up
   ([README](https://github.com/manaflow-ai/cmux)). Sidetone already writes OSC 11 to a
   session's terminal to tint it with the session's color (`hub/terminal.py`). The same write in
   amber, while the session needs you, marks the right terminal when you switch to the editor.
   Windows Terminal also takes OSC 9;4 with state 4 ("paused"), which shows on its tab and taskbar
   button ([Windows Terminal docs](https://learn.microsoft.com/en-us/windows/terminal/tutorials/progress-bar-sequences)).
   **Fits well**, small: a new tint state, as a setting. Not checked: whether VS Code's terminal
   shows OSC 9;4. Only a third-party crate claims it does, and VS Code's release notes for 1.98 to
   1.104 don't mention it.
4. **Reminders From Claude Code's Own `idle_prompt`** (cmux's `idle-reminder` category). cmux
   notification hooks tell "turn-complete", "needs-permission" and "idle-reminder" apart
   ([notifications](https://cmux.com/docs/notifications)). Claude Code sends the `Notification`
   type `idle_prompt` about 60 s after a reply if you haven't typed since, and not while a
   background agent still runs ([hooks](https://code.claude.com/docs/en/hooks)). This is a new
   detail for `inspiration.md` top pick 4 (Waiting Clock and Reminders): a reminder needs no timer
   of the hub's own. One more matcher in `notify.sh`, and a short line ("docs is still done").
   **Fits well**, tiny. Like the other types, it only fires when you seem to be away from that
   terminal (same page).

### cmux

A macOS terminal built on libghostty, with vertical tabs, notifications, an in-app browser and a
CLI with a socket API. It is a terminal app, not an overlay. **29,034 stars.** macOS only; Linux
([#330](https://github.com/manaflow-ai/cmux/issues/330), 221 reactions) and Windows
([#1012](https://github.com/manaflow-ai/cmux/issues/1012)) are the most-wanted issues
([README](https://github.com/manaflow-ai/cmux)). It reached #2 on HN on 2026-02-19
([thread](https://news.ycombinator.com/item?id=47079718)). Its maker built it because Claude
Code's notification "is always just 'Claude is waiting for your input' with no context"
(README, "Why cmux?").

Praised most. In the maker's poll ([#469](https://github.com/manaflow-ai/cmux/issues/469)) the votes went:
vertical tabs 55, scriptable CLI 22, split panes 20, browser 20, notification rings 19.

- **Vertical Tabs With Branch, PR, Folder, Ports and the Latest Notification** (Maybe). Each
  workspace in the sidebar shows its git branch, its linked PR status and number, its working
  folder, listening ports, and the last notification's text (README). The branch is already in
  `inspiration.md` (CodeIsland, Fits well). The PR is new, see Agent View below.
- **Notification Rings and Lit Tabs** (Fits well, top pick 3) (README).
- **Jump to Latest Unread, ⌘⇧U** (Maybe). It goes to the workspace with the newest unread
  notification. ⌃⌘U marks the current one as oldest unread and jumps to the next
  (README, Keyboard Shortcuts). In Sidetone the focus already moves to whoever says "I need your
  input", and allow and deny act on the oldest request. A key would only help when another
  session spoke afterwards. The catch-up key was taken out once (`docs/dev/features.md`, History),
  so ask before adding a key. Small: the hub picks the oldest "needs you" and calls `focus`.
- **A Notification Command That Gets Title, Subtitle and Body** (already in `inspiration.md` as
  webhook forwarding, Maybe). It runs on every notification, and its docs give text-to-speech as
  the first example ([notifications](https://cmux.com/docs/notifications)). People wire up speech
  themselves, which is evidence that Sidetone's core is wanted.
- **No Desktop Alert When That Workspace Is in Front** (Not for us). Alerts are suppressed while
  cmux is focused or the workspace is active (notifications page). This is close to "stay quiet for
  the terminal in front", which the author turned down (`inspiration.md`, Coder Island).
- **Hooks That Can Move a Workspace to the Top** (already in `inspiration.md`, Chimlo, Maybe).
  `reorderWorkspace` is one of the hook effects (notifications page).
- **Subagent Notifications Dropped by Default** (check). `automation.suppressSubagentNotifications`
  is on by default (notifications page). Worth checking that a subagent's Stop never speaks in
  Sidetone.
- **Flaky "Running" and "Needs Input" Indicators** (a lesson, not a feature). 45 reactions on
  wrong states in both directions ([#1027](https://github.com/manaflow-ai/cmux/issues/1027)).
  Sidetone's states come from hooks, not the screen. A measured "never wrong" claim would stand
  out on release.
- **In-App Browser, SSH Workspaces, Session Restore, iOS App** (Not for us) (README).

### Claude Code Agent View (`claude --bg`, `claude agents`)

Part of the Claude Code CLI, in research preview since v2.1.139 (May 2026). It is a full-screen
terminal UI listing background sessions, with a supervisor process that keeps them running
([agent view](https://code.claude.com/docs/en/agent-view)). It is not an overlay. Stars:
Claude Code's repo has 157,661, so there is no separate count. Platforms: macOS, Linux and
Windows; the version history fixes Windows and WSL cases (same page).

Praised most. The docs are the only source here; the two HN posts have almost no comments.

- **States in Groups: Needs Input, Working, Ready for Review, Completed, Failed, Stopped**
  (already built, as the lights) (same page).
- **Peek and Reply Without Attaching**: Space shows the exact question and a reply box (already
  built, as push-to-talk to the session in focus). Peek can't answer permission prompts, and
  Sidetone can (top pick 1).
- **Footer Count `← 2 agents` and the Tab Title** (Fits well, top pick 2).
- **A Notification and the `agent_needs_input` / `agent_completed` Hook Types** (Maybe). They
  fire only while `claude agents` is open in a terminal
  ([hooks](https://code.claude.com/docs/en/hooks)), so on their own they are no route for
  Sidetone. A background session's own hooks are the route (top pick 1).
- **Row Summaries by a Haiku-Class Model, Every 15 s While Working** (already built, close:
  titles that say what a session is doing, `TODO.md` Built).
- **`waiting 3m` in the Peek Panel** (already in `inspiration.md`, top pick 4) (same page,
  v2.1.207).
- **Pull Request Badge, Colored by Checks** (Maybe). Yellow means waiting on checks, review or a
  failure, green passing, purple merged and grey draft. The session is linked when it runs `gh pr`
  commands (same page). cmux shows the same in its sidebar, and Emdash monitors CI
  ([README](https://github.com/generalaction/emdash)). For Sidetone the spoken part matters most:
  "docs: checks passed" when CI turns green, which ends a wait nobody watches. Medium: get the PR
  number from a `PostToolUse` of `gh pr create`, then poll `gh pr checks`. A badge alone is
  small.
- **Pin, Rename, Reorder, Find by Name** (already built, close: own order, names) (same page).
- **`/color` Tints the Row's Name** (Maybe). If Sidetone sent each session its own color through
  the VS Code extension (`/color` is a local command and starts no turn), a session would look the
  same in Agent View and in the overlay. It is small, but `/color` offers only a few named colors.
  Not checked: the exact list of names.
- **Worktree per Dispatched Session** (Maybe, under Claude Squad below).

### Claude Code Agent Teams

An experimental mode, enabled with `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1`. A lead session
spawns teammates that share a task list and message each other
([agent teams](https://code.claude.com/docs/en/agent-teams)). Teammates run inside the lead's
terminal (any terminal) or in split panes (tmux or iTerm2 only). It is not an overlay. It has
no stars of its own (Claude Code).

Praised most: direct messages to any teammate, a shared task list with dependencies, plan
approval, and quality-gate hooks (`TeammateIdle`, `TaskCreated`, `TaskCompleted`) (same page). No
community comments were found.

- **Teammates' Permission Prompts Show in the Lead** (already built, by accident). They "appear
  in the lead session" (same page), so Sidetone's allow key reaches them. Not tested with a real
  team.
- **`TeammateIdle` Hook** (Fits well, a detail for `TODO.md` "Subagents in the Overlay"). It
  fires when a teammate is about to go idle, and its final answer goes to the lead
  ([hooks](https://code.claude.com/docs/en/hooks)). Teammates could be rows like subagents and
  fold away the same way. Small, once that item is built.
- **Talk to One Teammate Directly** (Not for us). In the lead's agent panel you select it and
  type. Push-to-talk can't reach it without typing into the lead's panel.

### Claude Squad

A terminal UI (`cs`) on top of tmux, with one git worktree per session. It is not an overlay.
**8,894 stars.** macOS and Linux; it needs tmux and gh, and the README says nothing about Windows
(WSL only, not checked) ([README](https://github.com/smtg-ai/claude-squad)). Its last release
was v1.0.20 on 2026-08-20. An issue asking whether it is abandoned
([#250](https://github.com/smtg-ai/claude-squad/issues/250)) has 11 reactions.

Praised most: background tasks (including auto-accept), one terminal window for all sessions,
reviewing the diff before applying, and one isolated worktree per task (README, Highlights).

- **Lines Added and Removed on Each Row** (Maybe). The list shows the branch and `+N −M` per
  session ([ui/list.go](https://github.com/smtg-ai/claude-squad/blob/main/ui/list.go)). In
  Sidetone, `git diff --shortstat` in the session's folder after `Stop` could go in the panel row,
  so a turn that changed nothing can wait. Emdash users ask for the diff of the last turn only
  ([#1635](https://github.com/generalaction/emdash/issues/1635)). Small. Two sessions in one folder
  share one diff, so the figure would be the folder's.
- **New Session in Its Own Worktree** (Maybe). All five tools do this. For Sidetone it would be a
  choice on the `new_session` key that types `claude --worktree` instead of `claude`. Tiny, as a
  setting.
- **AutoYes: Accept Every Prompt** (Not for us). CCManager's README notes that it "bypasses
  Claude Code's built-in security confirmations" ([CCManager](https://github.com/kbwo/ccmanager)).
- **Prompt Found by Reading the Screen** (Not for us). It looks for "Yes, allow once" in the tmux
  pane
  ([tmux.go](https://github.com/smtg-ai/claude-squad/blob/main/session/tmux/tmux.go)). Sidetone's
  hooks are more reliable.
- **Pause and Checkout, Commit and Push From the List** (Not for us) (README).

### CCManager

A terminal UI (`ccmanager`, Node) for sessions across worktrees and projects, with no tmux. It is
not an overlay. **1,281 stars.** It runs on macOS, Linux and Windows: the README gives the
`%APPDATA%` path ([README](https://github.com/kbwo/ccmanager)). Last release v4.4.11,
2026-10-27.

Praised most: live states (busy, waiting, idle) in the menu, which is its stated edge over Claude
Squad; no tmux; sessions restored after a restart or crash; status-change hooks; `[active/busy/
waiting]` counts per project; experimental auto-approval (README).

- **Status Change Hooks With Plain Environment Variables** (already in `inspiration.md` as
  webhook forwarding, Maybe). If it is built, copy the shape: `CCMANAGER_OLD_STATE`,
  `CCMANAGER_NEW_STATE`, path and branch
  ([status hooks](https://github.com/kbwo/ccmanager/blob/main/docs/status-hooks.md)).
- **Waiting Counts per Project** (Maybe). The README shows `[active/busy/waiting]` beside each
  repository. A closed bar could show one count instead of every light. Small, as a setting.
- **Filter Sessions by State** (already in `inspiration.md`, the Discord overlay's "only who is
  speaking") ([#310](https://github.com/kbwo/ccmanager/issues/310)).
- **Auto Approval by Haiku** (Not for us). Haiku decides whether a prompt needs you
  ([auto approval](https://github.com/kbwo/ccmanager/blob/main/docs/auto-approval.md)). Claude
  Code's auto mode now does this itself, and "always allow" is `inspiration.md` top pick 5.
- **Per-Project Config Merged Over the Global One** (already in `inspiration.md`, Superwhisper's
  modes per app, Maybe) (README).

### Emdash (Emdash Classic)

An open-source desktop app (Electron) that runs agents in parallel, each in a worktree, with
diffs, PRs, CI checks, issue trackers and SSH. It is a normal window, not an overlay. **6,324
stars.** macOS, Windows and Linux ([README](https://github.com/generalaction/emdash)). It is now
called "Emdash Classic" because Emdash 2.0, a cloud product for teams, is on a waitlist
([docs](https://emdash.com/docs/tasks)). Launched on HN on 2026-02-24
([thread](https://news.ycombinator.com/item?id=47140322)).

Praised most, from the README and the HN thread: provider-agnostic (Codex and Claude side by
side), a worktree per task with setup scripts and a `$EMDASH_PORT` per task, remote work over
SSH, diff and PR review in one place, and "much better to avoid flipping between agents"
([thread](https://news.ycombinator.com/item?id=47140322)).

- **A Distinct Icon for "Waiting for Approval", Not a Spinner** (already built: amber "!")
  ([#531](https://github.com/generalaction/emdash/issues/531)). Users missed approvals because a
  spinner looks like work.
- **The Task's Name in the Notification** (already built: each session speaks in its own voice,
  says its question, and its name shows)
  ([#1191](https://github.com/generalaction/emdash/issues/1191)).
- **Badge on the App Icon** (Not for us)
  ([#2645](https://github.com/generalaction/emdash/issues/2645)). The overlay is on screen
  already. When it hides in full screen, so does the taskbar.
- **Custom Notification Sound** (already in `inspiration.md`, Coder Island's sound presets)
  ([#2085](https://github.com/generalaction/emdash/pull/2085)).
- **Next and Previous Task, Ctrl+Alt+↓/↑; Jump to Tab 1–9** (already built as `focus_next` and
  `focus_prev`. Numbered keys: Not for us, since Ctrl+Alt+digits are AltGr characters on the
  author's Italian layout) ([shortcuts](https://emdash.com/docs/keyboard-shortcuts)).
- **Issues From Linear or Jira Into an Agent, CI Checks, SSH Machines** (Not for us; CI is part of
  the PR badge above) (README).

### What could not be verified

- Which Sidetone hooks fire in a `claude --bg` session, especially `MessageDisplay` and the
  `asyncRewake` listener. `PermissionRequest` is implied by Agent View's v2.1.248 note, not tested.
- Whether VS Code's terminal shows OSC 9;4: it is not in VS Code's release notes 1.98 to 1.104,
  and only a third-party crate claims it does.
- The list of `/color` names.
- Reddit: no threads came up in search, so "praised most" rests on READMEs, docs, cmux's own
  poll, GitHub reactions and the two HN launch threads. Agent View and agent teams have no
  community comments here.
- Claude Squad on Windows: the README does not say.

## Inspiration from multi-session tools

Features from popular tools for running several coding-agent sessions at once that Sidetone
could borrow. Researched on 2026-11-30 from the projects' READMEs, docs, changelogs and source,
plus their most-upvoted GitHub issues and Hacker News threads. Each line links its source.
Where a source is a third party, or something could not be checked, the line says so. Star
counts are from the GitHub API on 2026-11-30.

Things Sidetone already has, and ideas already in `docs/dev/inspiration.md` (waiting clock and
reminders, always allow, plan review, a diff in the permission card, branch on each card,
webhooks, quiet hours, a phone push while away, calling a session by name, snippets) are left
out or get one line saying so. Each idea is marked **Fits well**, **Maybe** or **Not for us**,
with how small it is.

**None of the six is an overlay or always on top.** They are full windows (desktop apps, web
pages, phone apps) where you go to look at your sessions. The nearest thing is a menu bar or
tray icon: Conductor's experimental one shows usage and opens recent workspaces, and CloudCLI's
desktop companion lives in the tray. Sidetone's way, a voice plus a bar you never switch to,
has no match among them.

### Top picks

Ranked by how much they cut the time between a session needing you and you noticing, and back.

1. **Next Needs-You Key** (Conductor). One key moves the focus to the session that has
   waited longest for you and brings its terminal to the front. Conductor has "jump to the next
   session needing attention" in its command palette
   ([0.39.0](https://www.conductor.build/changelog/0.39.0-insta-summarize-command-palette-opus-4-6)),
   a jump between chats that need attention or are unread
   ([0.36.4](https://www.conductor.build/changelog/0.36.4-next-workspace)), and clicking the
   selected workspace again goes to its oldest unread chat
   ([0.44.0](https://www.conductor.build/changelog/0.44.0-new-sidebar-rebuilt-composer-codex-checkpoints)).
   Sidetone's focus keys go one row at a time, and the jump key has no default. Small: pick the
   oldest "needs you" (then the oldest unheard line) and reuse `terminal show`.
2. **Roll Call** (Happy). One key (or `sidetone status say`, like `usage say`) speaks one short line for
   all sessions in order: "Hub needs you, docs is working, tests finished four minutes ago."
   Happy's voice agent gets a one-line-per-session directory when a call starts, so it can
   answer "what's going on"
   ([voice architecture](https://github.com/slopus/happy/blob/main/docs/voice-architecture.md)).
   After a phone call or a coffee break, this answers "did anything need me?" with no glance.
   Small: the hub has every state; it builds one line and queues it.
   (`inspiration.md` mentions "which one is waiting?" only as an example of a command key.)
3. **No "Done" While More Is Queued** (Happy). Happy pushes "It's ready!" only when the turn did
   not fail, nothing is pending and the session's message queue is empty
   ([claudeRemoteLauncher.ts](https://github.com/slopus/happy/blob/main/packages/happy-cli/src/claude/claudeRemoteLauncher.ts),
   lines 427 to 440). In Sidetone, when your words are already on their way to a session
   (`followups.json`, `steer`), its "done" line only tells you what you know, and it is about to
   start again. Tiny: skip or shorten that line. Check first what the hub does today.
4. **Limit Reset Line** (Conductor, Crystal). When the five-hour window resets and a session had
   stopped on the limit, say "Limit reset, hub can go on". As a setting, also send it
   "continue". Conductor resumes chats by itself once the limit resets, as a setting
   ([0.99.0](https://www.conductor.build/changelog/0.99.0-auto-resume-for-claude-code-and-codex));
   Crystal users asked for a countdown and an auto-resume
   ([issue #18](https://github.com/stravu/crystal/issues/18)). `TODO.md` step 1 already has a
   look of its own for a session waiting on the limit; the spoken line at the reset and the
   optional "continue" are new. Small: the hub knows the reset time (`usage_resets`).
5. **Same Line Not Said Twice** (Agent Orchestrator). A line identical to the last one that
   session said, within a few minutes, is shown, not spoken. Orchestrator only sends a new nudge
   when its content changes, "not on every poll"
   ([reactions guide](https://docs.orchestrator.inc/guides/reactions.md)). It generalises
   `limit_once` to "I hit an error" repeats and the like. Tiny.
6. **Words Go Where the Key Was Pressed** (CloudCLI, as a check). A CloudCLI contributor listed
   three dictation bugs: sending while recording during a running turn aborted the turn, a
   transcript landed in the session on screen rather than the one it was dictated in, and a
   failed clip was thrown away
   ([PR #1470](https://github.com/siteboon/claudecodeui/pull/1470),
   [issue #1469](https://github.com/siteboon/claudecodeui/issues/1469)). Worth a test each in
   Sidetone: the focus can move while the key is held (a session that speaks or asks).

### Happy (slopus/happy)

A phone app (iOS, Android, web) plus a CLI that wraps Claude Code and Codex, with a newer
desktop app for macOS, Windows and Linux. Not an overlay; the phone is the second screen.
24,921 stars ([repo](https://github.com/slopus/happy)); the desktop app has 122
([happy-desktop](https://github.com/slopus/happy-desktop)). MIT, end-to-end encrypted relay.

What people praise (README and [Show HN](https://news.ycombinator.com/item?id=44904039)):
the same session on laptop and phone with no handoff
([real-time sync](https://happy.engineering/docs/features/real-time-sync/)), end-to-end
encryption, reusing your Claude and Codex subscriptions, push notifications, and voice
([README](https://github.com/slopus/happy)). Its top issues are about other agents (OpenCode,
pi), not about voice ([issues by reactions](https://github.com/slopus/happy/issues?q=is%3Aissue+sort%3Areactions-%2B1-desc)).

#### Voice

On the phone only, through a hosted ElevenLabs agent also called Happy
([voice page](https://happy.engineering/voice/)).

- **Speaks Only When Addressed** (Not for us). It answers to "Happy, …" or a clear follow-up and
  otherwise skips its turn, so you can talk to someone in the room; one sentence at a time
  ([voice page](https://happy.engineering/voice/)). An always-open microphone with a video
  playing is what push-to-talk avoids.
- **A Bridge, Not a Coder** (already built). It assumes you are thinking aloud and sends the
  request once you have formed it (same page). Sidetone sends what you said.
- **Reports Back Unasked** (already built). It tells you when the coding agent finishes, even if
  you said nothing (same page).
- **Permissions by Voice, "Accept the Ones That Follow"** (already built, close). It reads each
  request with the tool's arguments and allows or denies only on your word, unless you tell it to
  accept the ones that follow (same page). Sidetone has the keys, and since commit `a87982e` a
  key that switches the permission mode, which covers "accept the rest".
- **Follows the Session You Look At, Hears the Others** (already built). It gets a list of all
  sessions, up to 50 messages of the focused one, and updates from the others, and it can message
  a session in the background
  ([voice coding](https://happy.engineering/docs/features/voice-coding-with-claude-code/)).
- **Prompts Wait While Anyone Talks, Then Go as One** (Maybe). "Ready" and permission events
  are queued while the agent or the user speaks and flushed as a single batch when both are quiet
  ([voice architecture](https://github.com/slopus/happy/blob/main/docs/voice-architecture.md)).
  For Sidetone: when three lines wait behind a long one, say them as one ("docs and tests
  finished; hub needs you"). It changes how the voice sounds, so a setting, off by default.
  Small to medium.
- **The Agent's Voice Beats Your Microphone** (Not for us). Voice activity above 0.5, with
  300 ms of silence to end, counts as you speaking, but while the agent speaks your microphone is
  taken for crosstalk (same page). Push-to-talk makes this moot.
- **Twenty Free Minutes, Then a Subscription** (for the release). Voice is Happy's one paid
  feature: 20 minutes per 30 days free, more with a subscription, or bring your own ElevenLabs
  agent ([voice page](https://happy.engineering/voice/)). The docs disagree on the subscribed
  limit: 5 hours on the site, 2 hours in
  [paid-voice.md](https://github.com/slopus/happy/blob/main/docs/paid-voice.md). ElevenLabs hears
  your audio, session list, recent chat and permission arguments
  ([voice page](https://happy.engineering/voice/)). Sidetone is local and has no minutes: worth
  saying on release.
- **Desktop Voice Stages, You Press Send** (Not for us). Happy Desktop's experimental GPT-Live
  call navigates the window and stages a message; you press Send
  ([voice page](https://happy.engineering/voice/)).

#### How it notifies

- **Three Kinds, Each With Its Own Title** (Maybe, check). Pushes say "It's ready!",
  "Permission request" or "Clarification needed", and the body is the session's title or its
  folder name
  ([pushNotifications.ts](https://github.com/slopus/happy/blob/main/packages/happy-cli/src/api/pushNotifications.ts)).
  A question is pushed once per question
  ([claudeRemoteLauncher.ts](https://github.com/slopus/happy/blob/main/packages/happy-cli/src/claude/claudeRemoteLauncher.ts)).
  Sidetone says "Permission needed: …" for a request but "I need your input" for a question
  (`CLAUDE.md`). Saying the question's first words ("Question: which database?") would tell you
  whether to come now. Tiny, if the hub has the text.
- **Quiet in the Foreground** (Not for us). With the app open, a push only badges and lists; a tap
  opens its session
  ([PushNotifications.swift](https://github.com/slopus/happy/blob/main/packages/happy-ios/Sources/HappyApp/PushNotifications.swift)).
  The author turned down "stay quiet for the terminal in front" (`inspiration.md`, Coder Island).
- **A Command That Sends a Push** (Maybe). `happy notify -p MESSAGE -t TITLE` sends one from the
  shell ([push guide](https://github.com/slopus/slopus.github.io/blob/main/content/docs/guides/push-notifications.mdx)).
  Sidetone has `sidetone say`. A `-s SESSION` option and one sentence in the reminder hook would
  let Claude speak a milestone in a long turn ("tests started, about ten minutes") under its own
  label and voice. Small; the risk is chattiness.

### Conductor (conductor.build)

A Mac desktop app (Apple silicon) that runs Claude Code, Codex and Cursor in parallel, each in
its own git worktree, with an iPhone app for remote control. Not on Windows or Linux
([docs](https://www.conductor.build/llms-full.txt), line 762). Closed source, so no stars.
Not an overlay; an experimental menu bar icon shows usage and opens recent workspaces
([0.101.0](https://www.conductor.build/changelog/0.101.0-multi-repo-workspaces)). Joining Meta:
sign-ups closed on 2026-11-04, Cloud shut down in November, local "will start winding down in
early 2027" (quoted on [HN](https://news.ycombinator.com/item?id=50369503) from
[the announcement](https://www.conductor.build/announcement), which now reads differently).

What people praise: a clean, simple extension of how Claude Code already works, freeing the
main branch, and the design ([launch HN](https://news.ycombinator.com/item?id=44594584)); "my
main development tool", "my favorite IDE" ([HN](https://news.ycombinator.com/item?id=50369503)).

- **Next Unread, Mark as Unread** (Fits well, top pick 1; marking Maybe). Jump to the next chat
  that needs you; right-click to mark a workspace unread
  ([0.25.11](https://www.conductor.build/changelog/0.25.11-fetch-comments-from-github-mark-workspaces-as-unread)).
  For Sidetone, a click on a row could put the white "not heard" dot back, as a note to come back.
  Tiny.
- **One Badge per Workspace** (Maybe). Unread marks in the sidebar and the Mac Dock count one per
  workspace, not per message, "to reduce noise"
  ([0.0.19](https://www.conductor.build/changelog/0.0.19-misc-improvements)). For Sidetone, while
  the bar is hidden (full screen, toggled off), the number of sessions needing you on its taskbar
  button, if it has one. Small in WPF (`TaskbarItemInfo.Overlay`); not checked whether the overlay
  shows a taskbar button.
- **Auto-Resume at the Limit** (Fits well, top pick 4)
  ([0.99.0](https://www.conductor.build/changelog/0.99.0-auto-resume-for-claude-code-and-codex)).
- **Your Own Completion Sounds, Train Chimes** (already on `TODO.md` step 4, "short sounds").
  Add a file and name it; novelty sounds from the SF Muni, NYC subway and Paris Métro
  ([0.93.0](https://www.conductor.build/changelog/0.93.0-conductor-is-joining-meta),
  [0.52.0](https://www.conductor.build/changelog/0.52.0-sounds-colors)).
- **Restart for an Update Once All Agents Are Idle** (Maybe). The update notice can wait to
  restart until no agent runs
  ([0.39.0](https://www.conductor.build/changelog/0.39.0-insta-summarize-command-palette-opus-4-6)).
  For Sidetone after release, a hub restart that waits until nothing is spoken, recorded or
  asked. `CLAUDE.md` rules out code for development-only restarts; an update is a user's, so it
  may count. Small.
- **Countdown Ring on Timed Notices** (Maybe). A notice that will close by itself shows a ring
  counting down ([0.48.0](https://www.conductor.build/changelog/0.48.0-big-terminal-mode)). For
  the bubble: you see how long it stays. Tiny, a look to agree first.
- **Messages Sent While It Works Steer It** (already built, `steer`)
  ([0.86.0](https://www.conductor.build/changelog/0.86.0-share-your-loadouts)).
- **Bold Title While a Question or Plan Waits** (already built, "needs you")
  ([0.35.2](https://www.conductor.build/changelog/0.35.2-group-workspaces-by-repo-gpt-5-3-codex-spark)).
- **Dictation With Live Words and a Level** (already in `inspiration.md`, Superwhisper)
  ([0.91.0](https://www.conductor.build/changelog/0.91.0-a-mostly-boring-update)).
- **Worktrees, Diff Review, PRs, Cloud, Artifacts** (Not for us). The core of the app; Sidetone
  sits beside the terminal, not instead of it.

### Vibe Kanban (BloopAI/vibe-kanban)

A web app started with `npx vibe-kanban` that opens in the browser, with a self-hosted cloud
option ([README](https://github.com/BloopAI/vibe-kanban),
[getting started](https://vibekanban.com/docs/getting-started.md)). Runs where Node runs. Not an
overlay. 28,867 stars. Its company shut down on 2026-04-10; the code stays open source and
community maintained, local workspaces keep working
([shutdown post](https://www.vibekanban.com/blog/shutdown)).

What people praise: plan with kanban issues, a workspace (branch, terminal, dev server) per
agent, inline diff comments sent to the agent, a built-in preview browser, ten agents
([README](https://github.com/BloopAI/vibe-kanban)); "the same increase in productivity as when I
first used Cursor" ([HN](https://news.ycombinator.com/item?id=44533004)). Its top issues ask to
keep the old kanban UI ([#2687](https://github.com/BloopAI/vibe-kanban/issues/2687),
[#2509](https://github.com/BloopAI/vibe-kanban/issues/2509)).

- **Sounds for Done, Needs Attention and Error; Browser Pushes** (already built, by voice and
  sound) ([settings](https://vibekanban.com/docs/settings/general.md)).
- **"Needs Attention" With a Raised Hand** (already built)
  ([workspaces](https://vibekanban.com/docs/workspaces/index.md)).
- **Tags Inserted by @name** (already in `inspiration.md` as Snippets)
  ([tags](https://vibekanban.com/docs/settings/creating-task-tags.md)).
- **Kanban, Inline Review, Preview Browser** (Not for us).
- **What HN Disliked** (for the release). Analytics on by default, collecting email and GitHub
  username, and GitHub permissions far wider than a board needs
  ([HN](https://news.ycombinator.com/item?id=44533004)); the same about Conductor's GitHub access
  ([HN](https://news.ycombinator.com/item?id=44594584)). Sidetone asks for no account and sends
  nothing: say so up front.

### Agent Orchestrator (OrchestratorInc/agent-orchestrator)

A desktop app for macOS, Windows and Linux, with iPhone and Android apps, that plans work and
runs a fleet of agents, each in its own worktree, through CI and review to a merged PR
([README](https://github.com/OrchestratorInc/agent-orchestrator)). Moved from ComposioHQ. Not an
overlay. 15,339 stars.

What people praise: could not be checked well. Its Show HN had 3 points
([HN](https://news.ycombinator.com/item?id=47219229)) and its top issues have at most 3 upvotes;
the list below is the README's own.

- **Lanes Sorted So What Needs You Is on Top** (already in `inspiration.md`, Chimlo)
  ([README](https://github.com/OrchestratorInc/agent-orchestrator)).
- **Waiting for Input vs Blocked** (already built). Idle, waiting at an empty prompt, and blocked
  on an approval are separate states, and nothing is typed into a blocked session
  ([dashboard](https://docs.orchestrator.inc/dashboard.md)).
- **Nudges Only When Content Changes** (Fits well, top pick 5)
  ([automation reference](https://docs.orchestrator.inc/configuration/lifecycle-automation.md)).
- **A Notification Feed That Is Kept** (already built, as history). Needs input, PR ready, merged,
  closed; newest first, a click opens the session
  ([notifications](https://docs.orchestrator.inc/plugins/notifiers.md)).
- **Cues: a Saved Instruction Sent in One Click** (already in `inspiration.md` as Snippets)
  ([dashboard](https://docs.orchestrator.inc/dashboard.md)).
- **CI Failures and Review Comments Routed Back to the Worker; Scheduled Automations** (Not for
  us) ([reactions](https://docs.orchestrator.inc/guides/reactions.md)).

### CloudCLI, formerly Claude Code UI (siteboon/claudecodeui)

A web UI (local server, open in any browser, so phone too), a Docker sandbox mode, a hosted
cloud, and a tray companion for macOS, Windows and Linux
([README](https://github.com/siteboon/claudecodeui)). Not an overlay. 14,861 stars. AGPL.

What people praise: finds every existing session in `~/.claude`, works from the phone, a file
explorer and git panel, plugins ([README](https://github.com/siteboon/claudecodeui)). Its most
upvoted request was allow and deny per tool in the UI
([#15](https://github.com/siteboon/claudecodeui/issues/15)).

- **Users Asking for Sidetone** (for the pitch). Open proposals there: read each reply aloud by
  itself ([#1298](https://github.com/siteboon/claudecodeui/issues/1298)); speak a closing
  `<spoken>` line of each turn instead of the whole reply
  ([PR #1470](https://github.com/siteboon/claudecodeui/pull/1470)), the same idea as Sidetone's
  speak tag; and say "project, session" after the notification sound, because "with many
  sessions running, the sound alone does not say which session finished or needs approval"
  ([PR #1892](https://github.com/siteboon/claudecodeui/pull/1892), opened 2026-11-30).
- **Never Catch Up on Lines From While You Were Away** (Not for us, a counter-view). #1298 asks
  that speech never surprise: only the conversation on screen speaks, and replies that finished
  while you were elsewhere are not read
  ([#1298](https://github.com/siteboon/claudecodeui/issues/1298)). Sidetone speaks every session
  on purpose; it marks unheard lines instead.
- **Dictation Bugs to Test For** (Fits well, top pick 6)
  ([#1469](https://github.com/siteboon/claudecodeui/issues/1469)).
- **Notification Events Each on or Off, Test Sound** (already in `inspiration.md`, "a glance dot
  instead of a sound"). Action required, stopped and error are separate switches
  ([settings tab](https://github.com/siteboon/claudecodeui/blob/main/src/modules/settings/tabs/NotificationsSettingsTab.tsx)).

### Crystal, now Nimbalyst (stravu/crystal)

An Electron desktop app that ran Claude Code and Codex sessions in parallel git worktrees;
macOS builds, Windows from source
([README, Nov 2025](https://github.com/stravu/crystal/blob/5f36368addeede63872280adb28e932d5ad142e5/README.md)).
Deprecated in February 2026 for Nimbalyst, a visual workspace for macOS, Windows and Linux with a
phone companion ([README](https://github.com/stravu/crystal),
[nimbalyst](https://github.com/Nimbalyst/nimbalyst)). Not an overlay. 3,128 stars (Nimbalyst
2,132).

What people praised: isolated worktrees, a commit per iteration, a diff viewer, squash and
rebase to main ([README, Nov 2025](https://github.com/stravu/crystal/blob/5f36368addeede63872280adb28e932d5ad142e5/README.md));
"open source, unlike Conductor" ([HN](https://news.ycombinator.com/item?id=44594584)).

- **"Completed, Not Viewed" as a Status of Its Own** (already built, the white dot)
  ([useNotifications.ts](https://github.com/stravu/crystal/blob/main/frontend/src/hooks/useNotifications.ts)).
- **Separate Switches: Status Changes, Input Required, Task Completion** (already in
  `inspiration.md`) ([NotificationSettings.tsx](https://github.com/stravu/crystal/blob/main/frontend/src/components/NotificationSettings.tsx)).
- **Countdown and Auto-Resume at the Limit** (Fits well, top pick 4)
  ([#18](https://github.com/stravu/crystal/issues/18)).
- **Its Sound Toggle Did Not Work, Sounds at the Wrong Time** (a warning)
  ([#109](https://github.com/stravu/crystal/issues/109),
  [#58](https://github.com/stravu/crystal/issues/58)). Mute has to be total and right every time.

### What the threads say about the problem

- "The limiting factor is my attention. Even when I really tried … I could not meaningfully run
  more than three sessions" ([HN](https://news.ycombinator.com/item?id=46682551)).
- "Once I have about 3 or more running at a time it's very easy to forget about one and have it
  paused waiting" ([HN](https://news.ycombinator.com/item?id=44594584)). That is Sidetone's pitch
  in a stranger's words.
- Three of the six are ending or ended (Vibe Kanban's company, Crystal, Conductor), and people
  in the Conductor thread talk about lock-in ([HN](https://news.ycombinator.com/item?id=50369503)).
  A small local MIT tool that sits beside Claude Code, not in place of it, is easy to trust.

### What could not be verified

- Conductor's announcement page now says "development of Conductor will continue"; the shutdown
  dates come from an HN comment quoting an earlier version, and its platforms from its docs
  and a search summary.
- Reddit threads were not read; praise comes from READMEs, docs, issues and HN.
- Agent Orchestrator's praised features: too little public discussion; the README's list is used.
- Happy's subscribed voice limit: 5 hours on the site, 2 hours in the repo's doc.
- Whether Sidetone already skips "done" when words are queued, keeps a failed clip, binds words
  to the session at the press, or has a taskbar button: not checked in the code.
