# Ember (JumpLite Voice)

Ember is JumpLite Tech's assistant. Talk to this PC, or type. Every request and reply stays visible, and Claude Code does the work.

## Use it
1. Open **Ember** on the desktop.
2. Type in the box at the bottom, or press **Talk**, or Ctrl + Alt + J in any program. Speak normally, no key to hold. Press again to stop listening.
3. When something needs your OK, a yellow card shows exactly what. Press Allow, or say yes. Commands and connected accounts always need a press.
4. Say "stop", press Stop, or press Escape twice to end the work. New requests wait for the current one.
5. Ctrl + Alt + K brings the window to the front.

Typing and talking go to the same conversation.

Settings (button at the top right): microphone, speaker, sound test, read aloud, use another speaker if mine freezes, Ember's voice, Claude model, new conversation.

## Full autonomy
Off is the normal state: Ember asks. On means Ember finishes the task without asking.
- Switch: the "Full autonomy" switch at the top right, or type `/autonomy on`, `/autonomy on 2h`, `/autonomy off`, `/autonomy status`, or say "Ember, full autonomy on", "Ember, full autonomy off", "Ember, autonomy status". On ends after 4 hours unless you give a time. Off counts for the next action, also in the middle of a task.
- Also skipped when on: spending money, deleting for good, password or security changes, and sending participant or confidential information outside the organization. `engine/autonomy.py` checks this in code by names and words, and Claude Code's auto mode checks too. No check of this kind catches everything.
- `state/autonomy.json` holds the mode, `state/autonomy-log.md` the actions, sends, assumptions and skips.

## When Claude is not there
Usage limit, no internet or not signed in: Ember says so and switches to Qwen 4B on this PC (then Qwen 2B). It can open, look, click, type and search with localdive, under the same cards, autonomy switch and log. It cannot make videos or use email. Every new request tries Claude first, and Ember says when it is back. If Claude stops in the middle of a task, the rest waits: say continue. When Claude declines a request, such as writing out lyrics, Ember says so and Qwen takes that one request. A no stays a no for what could hurt someone or is illegal, for your own no, for the limits of the autonomy switch and for the confidentiality rule.

"Give me the lyrics of ..." opens a search on the screen at once, with any brain. Test: `tests/standin.py`.

## If you do not hear Ember
A yellow line in the window says what happened. Unplug the headset, plug it in again, best in another USB port, and press **Find devices**, then **Test the sound**. If the headset takes no sound, Ember speaks through another speaker. To keep replies private, switch that off in Settings.

## From the Ember repository
Copied from `Jumplitetech/ember` (commit c9d6e45) into `ember`: the manner and writing rules, the Telegram voice (Piper amy, medium), short spoken summary with the full text on screen, and four skills: morning brief, email drafts, client tracking, social post drafts. Email is only drafted, never sent. The files in that repository's `state` folder were not copied.

## What goes where
- Voice: Qwen3-TTS 0.6B (serena) on the graphics card through speech.cpp, in `D:\Programs\speech.cpp`. Piper amy speaks while it loads and if it fails. Lines of up to four words are listened to before they are played, and made again if a word is wrong.
- Hearing: Parakeet TDT 0.6B v3 on the processor. Whisper base takes over if it does not load.
- Speech recognition and the voice run on this PC. No sound leaves it.
- The text of a request goes to Claude, through your own Claude account and its usage limits. If you allow it to look at the screen, that picture goes to Claude too.
- Participant information and confidential JumpLite Tech information: only after signing the Confidentiality and Data Privacy Acknowledgment. Questions: admin@jumplitetech.org.
- History: `data/history.jsonl`. "New conversation" deletes it.

## Set it up on another PC
Made for one Windows 11 PC (GTX 1070 8 GB, 16 GB memory), so some folders are fixed in the code. There is no installer yet. It needs:
- [localdive](https://github.com/EschatiaLabs/localdive) 0.2.5 with voice, plus PySide6 and sherpa-onnx in the same Python. `LOCALDIVE` in `engine/brain.py` points to that Python.
- Claude Code, signed in. `HOME` in `engine/brain.py` is the folder it works in.
- speech.cpp 0.20.1 with `Qwen3-TTS-12Hz-0.6B-CustomVoice-Q8_0.gguf` and a `parakeet` folder in `models`. `HOME` in `engine/natural.py` points to it.
- Piper `en_US-amy-medium` and eSpeak NG in `voices`. They are not in this repository.
- Ollama with the Qwen models named in `engine/brain.py`, only for the time when Claude is away.
- The tests use `D:/Projects/jumplite-voice` as the folder of the app.

## Parts
- `client`: the window, adapted from NVIDIA PersonaPlex's client (layout, visualizers, conversation, message types). MIT, see `client/LICENSE`.
- `engine`: `app.py` window and settings, `voice.py` voice, speaker and microphone, `natural.py` the natural voice and the hearing, `device.py` the helper that opens one device, `session.py` live conversation (on localdive 0.2.5), `brain.py` Claude Code, `autonomy.py` the autonomy switch.
- `voices`: Piper amy and eSpeak NG (GPL, for pronunciation). Check the licenses before giving this app to others.
- `tests`: `natural.py` and `short_lines.py serena|ember` (the voice, no sound), `autonomy.py` (the switch, no sound or Claude), `talk.py switch`, `talk.py off`, `live.py` (real microphone and speaker together), `talk.py ask`, `talk.py work`, `talk.py stall` (frozen speaker), `voices.py`, `memory.py`, `real.py`, `look.py`. Run with `D:\Programs\localdive\venv\Scripts\python.exe -X utf8`.
- After a change in `client/src`: `npm run build` in `client`.

PersonaPlex's own 7B voice model is not used: moshi.cpp's published benchmark for this card (GTX 1070, Windows 11, 4-bit) is 6.94 frames per second, and live speech needs 12.5.
