"""localdive's live session, changed so that talking never kills the work and every turn is kept."""
from __future__ import annotations

import itertools
import json
import logging
import re
import threading
import time
from pathlib import Path
from typing import Any

from localdive.agent.commands import parse
from localdive.session.backend import LocalBackend
from localdive.session.duplex import DuplexSession, _Reply, _Request
from localdive.voice import listener as listening
from localdive.voice.commands import fixed_request, yes_or_no

import autonomy
import local_tools
from brain import BrainError, Claude, by_voice, describe, may_repeat
from voice import AT_ONCE, SteadyMicrophone, default_name, same_headset

# People stop to think. localdive ended a sentence after 0.8 s and cut it at 30 s.
listening.LONG_PAUSE = 1.1
listening.LONGEST = 60.0
listening.Microphone = SteadyMicrophone
listening._DEVICE_TIMEOUT = 6.0  # A sleeping headset needed up to 5 s for its first sound.
log = logging.getLogger(__name__)

ALLOW, DENY, ALWAYS = "Allow", "Don't allow", "Allow for this conversation"
_NOT_SPOKEN = [
    (re.compile(r"```.*?(```|$)", re.S), " "), (re.compile(r"\[([^\]]+)\]\([^)]*\)"), r"\1"),
    (re.compile(r"https?://\S+"), "the link"), (re.compile(r"[A-Za-z]:[\\/][^\s,;]*[\\/]([^\s\\/,;]+)"), r"\1"),
    (re.compile(r"[*_`#|>]+"), ""),
    # The microphone can hear Ember. Its own voice must never say the words of the switch.
    (re.compile(r"\bfull autonomy (on|off)\b", re.I), "the autonomy switch"),
    (re.compile(r"^\s*[*\-]*\s*(?:assumption|skipped):.*$", re.I | re.M), ""),
]


DETAILS = "[details]"  # What follows is for the screen only.
_ABOUT_SOUND = re.compile(r"\b(hear|heard|voice|sound|audio|speaker|headphones?|headset|silent|talk|speak|loud|quiet)", re.I)
_CLAUSE = re.compile(r"(?<=[\w)][,;:])\s+(?=\S.{15,})")


def spoken(text: str) -> str:
    for pattern, new in _NOT_SPOKEN:
        text = pattern.sub(new, text)
    return text.strip()


class Backend(LocalBackend):
    """Plain commands such as "open Notepad" run at once on this PC. Claude does everything else."""

    def __init__(self, runtime: Any, claude: Claude) -> None:
        super().__init__(runtime)
        self.claude = claude
        self.session: VoiceSession | None = None
        self._with_claude = False

    def preload(self, on_model: Any) -> None:
        self.claude.start()

    def route(self, text: str, turns: Any) -> str:
        return "act"

    def run(self, text, route, turns, emit, confirm, cancelled):  # type: ignore[no-untyped-def]
        if song := local_tools.lyrics_of(text):
            self._with_claude = True
            return self._lyrics(song, emit)
        self._with_claude = not parse(text)
        if self._with_claude:
            def ask(name: str, values: dict[str, Any], request: dict[str, Any]) -> str:
                assert self.session is not None
                return self.session.ask_permission(name, values)

            assert self.session is not None
            note = self.session.sound_note(text)
            reply: list[str] = []
            self.session.fill_the_wait()

            def keep(kind: str, data: dict[str, Any]) -> None:
                if kind == "delta":
                    reply.append(data["text"])
                emit(kind, data)

            try:
                return {**self.claude.run(note + text, keep, ask, cancelled), "streamed": True}
            finally:
                self.claude.switch.log_reply("".join(reply))

        def asked(prompt: str, options: list[str]) -> str:
            """localdive asks before a risky click. In full autonomy the switch answers."""
            switch = self.claude.switch
            if not switch.on:
                return confirm(prompt, options)
            why = autonomy.off_limits("risky", {"text": prompt})
            switch.log("skip" if why else "action", f"a direct command that localdive calls risky ({why or 'allowed'})")
            return options[1] if why else options[0]

        result = super().run(text, route, turns, emit, confirm and asked, cancelled)
        self.claude.switch.log("action", "a direct command such as open or click" + ("" if result.get("ok") else " (failed)"))
        return result

    def _lyrics(self, song: str, emit: Any) -> dict[str, Any]:
        """No model writes lyrics from memory. The page that has them opens, without a trip to the browser."""
        values = {"what": local_tools.search_address(f"{song} lyrics")}
        emit("command", {"id": "lyrics", "kind": "web", "label": f"Open the lyrics of {song}", "detail": values["what"]})
        result = local_tools.run("open", values, lambda prompt: False)
        ok = bool(result.get("ok"))
        emit("result", {"id": "lyrics", "ok": ok, **({} if ok else {"error": str(result.get("error", ""))})})
        self.claude.switch.log("action", "opened a lyrics search" + ("" if ok else " (failed)"))
        emit("delta", {"text": f"I opened a search for the lyrics of {song} on your screen." if ok
                       else "The browser did not open, so I could not show the lyrics."})
        return {"ok": ok, "code": "done" if ok else "failed", "streamed": True}

    def cancel(self) -> None:
        if not self._with_claude:  # Claude sees the cancelled flag by itself.
            super().cancel()


WAIT = 2.0  # seconds of silence after a spoken request before Ember says that it heard it
_MOMENT = itertools.cycle(AT_ONCE)


class VoiceSession(DuplexSession):
    _spoken_item = ""  # the last request that came by voice

    def fill_the_wait(self) -> None:
        """Claude needs a few seconds. Someone who asked by voice hears at once that Ember is on it."""
        request = self._active
        if request is None or request.item_id != self._spoken_item:
            return

        def tell() -> None:
            if not (request.done or request.cancelled.is_set() or request.response or self._speech or self._questions):
                self._say(request, next(_MOMENT))
                self._end_reply(request)
        timer = threading.Timer(WAIT, lambda: self._post(tell))
        timer.daemon = True
        timer.start()

    sound_problem = ""
    _held = ""
    _silent_part = False

    def sound_note(self, text: str) -> str:
        """The true state of the sound for Claude, which said "you can hear me" while nothing was played."""
        if not self.reply_voice:
            return "[App: read aloud is off in Settings, so your replies are only shown.]\n"
        if self.sound_problem:
            return f"[App: the last reply was NOT heard. {self.sound_problem}]\n"
        if _ABOUT_SOUND.search(text) and self._speaker is not None:
            name = self._speaker._player.playing_on
            state = f"the last reply was played on {name}" if name else "nothing was read aloud yet"
            return f"[App: {state}. If the person hears nothing, the wrong speaker is chosen or its volume is down.]\n"
        return ""

    def _spoken(self, reply: _Reply, error: Exception | None) -> None:
        """localdive turned the voice off for good after one error. Here every reply tries again."""
        if error is not None:
            log.warning("a reply was not heard: %s", error)
            self.sound_problem = str(error)
            self._publish("hint", text=self.sound_problem)
        elif self.sound_problem and not reply.stopped:
            self.sound_problem = ""
            self._publish("hint", text="")
        super()._spoken(reply, None)

    def _heard(self, kind: str, value: Any) -> None:
        if kind == "microphone":
            self._microphone_lost = bool(value)
            if value:
                self._speech = None
                log.warning("the microphone is silent: %s", value)
                name = (self.voice._listen.get("input_device") if self.voice else "") or default_name("input")
                player = self._speaker._player if self._speaker is not None else None
                if player is not None and same_headset(name, player.playing_on) and player.leave(player.playing_on):
                    # Seen on this PC: the headset plays or listens, and one half stays dead when both are open.
                    self._publish("hint", text="Your headset cannot listen and play at the same time now. Ember "
                                  "listens with it and speaks through another speaker. Unplug it and plug it in "
                                  "again, best in another USB port, then press Find devices.")
                    self._publish_state()
                    return
                self._publish("hint", text=f"{name or 'The microphone'} gives no sound. Unplug it and plug it in again, best in another "
                              "USB port. Ember keeps trying, and you can type meanwhile.")
            elif self._speaker is None or not self._speaker._player._avoid:
                self._publish("hint", text="")
            self._publish_state()
            self._speak_next()
            return
        super()._heard(kind, value)

    def speaker_changed(self, name: str, chosen: str) -> None:
        if chosen and name == chosen:
            self._publish("hint", text="")
        elif chosen:
            self._publish("hint", text=f"{chosen} takes no sound now, so Ember speaks through {name}.")

    def ask_permission(self, name: str, values: dict[str, Any]) -> str:
        what = describe(name, values)
        options = [ALLOW, DENY] + ([ALWAYS] if may_repeat(name) else [])
        voice = by_voice(name)
        request = self._active
        label = what["label"].rstrip(".?")
        self._post(self._speak_question, request, f"Can I do this: {label}?" if voice
                   else f"I need your OK on the screen: {label}.")
        choice = self._ask(label, options, request, detail=what["detail"], kind=what["kind"], voice=voice)
        return {ALLOW: "allow", ALWAYS: "always"}.get(choice, "deny")

    def _speak_question(self, request: _Request | None, text: str) -> None:
        if request is not None and not request.done:
            self._say(request, request.unspoken)
            request.unspoken = ""
            self._say(request, text)
            self._end_reply(request)

    def _say(self, request: _Request, sentence: str) -> None:
        # The second voice works out a whole piece before it starts, so a long sentence goes in at its commas.
        text = spoken(sentence)
        for piece in [text] if self._speaker is None or self._speaker.quick else _CLAUSE.split(text):
            super()._say(request, piece)

    def _progress(self, request: _Request, kind: str, data: dict[str, Any]) -> None:
        if kind == "delta":
            self._stream(request, data["text"])
        else:
            super()._progress(request, kind, data)

    def _stream(self, request: _Request, text: str) -> None:
        if self._silent_part:
            if request.response.endswith("\n"):
                text = text.lstrip()
            if text:
                self._show(request, text)
            return
        text = self._held + text
        before, found, after = text.partition(DETAILS)
        if found:
            self._held, self._silent_part = "", True
            self._wrote(request, before.rstrip() + "\n")
            self._say(request, request.unspoken)
            request.unspoken = ""
            if after.strip():
                self._show(request, after.lstrip())
            return
        # The end can be the start of the marker, so it waits for the next piece.
        keep = next((n for n in range(min(len(text), len(DETAILS)), 0, -1) if DETAILS.startswith(text[-n:])), 0)
        self._held = text[len(text) - keep:]
        if len(text) > keep:
            self._wrote(request, text[:len(text) - keep])

    def _finish(self, request: _Request, status: str) -> None:
        self._held, self._silent_part = "", False
        super()._finish(request, status)

    def _ran(self, request: _Request, result: dict[str, Any]) -> None:
        if result.get("streamed"):
            if self._held:
                self._wrote(request, self._held)
            self._complete(request, "completed" if result["ok"] else "failed")
        else:
            super()._ran(request, result)

    # The autonomy switch. Typed text comes only from this window, speech only from this microphone.

    def _typed(self, text: str) -> None:
        order = autonomy.typed(text) or autonomy.said(text)
        if order is None:
            super()._typed(text)
            return
        item_id = f"item-{next(self._item_ids)}"
        self._publish("input_text", item_id=item_id, text=text)
        self._switch(item_id, order, "typed on this PC")

    def press_switch(self, on: bool) -> None:
        self._post(self._switch, "", autonomy.Order("on" if on else "off"), "button on this PC")

    def autonomy_ended(self) -> None:
        def tell() -> None:
            self.backend.claude.sync_mode()
            self._tell("", "The time is over. " + self.backend.claude.switch.status())
        self._post(tell)

    def _switch(self, item_id: str, order: autonomy.Order, by: str) -> None:
        claude = self.backend.claude
        if order.what == "on" and not by.startswith("voice") and claude.at_the_screen:
            claude.switch.log("skip", f"autonomy on, {by}, while Ember itself used the mouse or keyboard")
            self._tell(item_id, "Ember is using the mouse or keyboard right now, so I changed nothing. Try again in a "
                       "moment. " + claude.switch.status())
            return
        text = claude.switch.apply(order, by)
        claude.sync_mode()
        self._tell(item_id, text)

    def _tell(self, item_id: str, text: str) -> None:
        """An answer of the app itself. It does not wait for the running request."""
        request = _Request(f"response-{next(self._response_ids)}", item_id, "")
        self._routed(request, "answer")
        self._wrote(request, text)
        self._complete(request, "completed")
        self._publish("autonomy")

    def _accept(self, item_id: str, text: str, began: int) -> None:
        """As in localdive, but a new request waits for the running one instead of ending it."""
        order = autonomy.said(text)
        if order is not None:
            self._switch(item_id, order, "voice on this PC")
            return
        last = re.split(r"(?<=[.!?])\s+", text.strip())[-1]
        if self._active is not None and last != text.strip() and fixed_request(last) is not None:
            text = last  # "... Stop." right after other words, heard as one piece.
        if fixed_request(text) is not None:
            super()._accept(item_id, text, began)
            return
        question = self._open_question(began)
        if question is not None:
            answer = yes_or_no(text)
            named = [option for option in question.options if option.casefold() == text.casefold()]
            if named or answer is not None:
                yes = named[0] != DENY if named else answer
                if yes and question.hints.get("voice") is False:
                    self._publish("hint", text="Press Allow on the screen for this one.")
                    return
                self._answer(question, named[0] if named else question.options[not answer])
                return
            if len(text.split()) <= 3:
                # Probably a yes or no that was heard wrong. It must not become a request.
                self._publish("hint", text=f"I heard “{text}”. Say yes or no, or press a button.")
                return
        elif self._questions and yes_or_no(text) is not None:
            self._publish("hint", text="That came before the question. Say it again, or press a button.")
            return
        self._hush()
        self._spoken_item = item_id
        self._waiting.append(_Request(f"response-{next(self._response_ids)}", item_id, text))
        if self._active is not None:
            self._publish("queued", item_id=item_id)
        self._next_request()

    def _failed(self, request: _Request, error: Exception) -> None:
        if isinstance(error, BrainError):
            log.warning("%s", error)
        super()._failed(request, error)

    # Devices.

    def set_devices(self, microphone: str | None, speaker: str | None) -> None:
        self._post(self._devices, microphone, speaker)

    def _devices(self, microphone: str | None, speaker: str | None) -> None:
        assert self.voice is not None
        if microphone != self.voice._listen.get("input_device"):
            self.voice._listen["input_device"] = microphone
            if self._listener is not None:
                self._listener.close()
                self._listener = None
        if self._speaker is not None and (speaker or "") != self._speaker._player.device:
            self._hush()
            self._speaker._player.use(speaker or "")
        self.voice._reply["output_device"] = speaker
        self._start_voice()
        self._publish_state()

    def say(self, text: str) -> None:
        """Words of the app itself, such as the greeting."""
        def test() -> None:
            request = _Request(f"test-{time.time_ns()}", "", "")
            if self._speaker is None:
                self._publish("hint", text="The voice is still loading. Try again in a moment.")
                return
            self._say(request, text)
            self._end_reply(request)
        self._post(test)


class History:
    """The conversation as the window shows it, kept on this PC in one file."""

    def __init__(self, file: Path) -> None:
        self._file = file
        self.entries: list[dict[str, Any]] = []
        self._by_id: dict[str, dict[str, Any]] = {}
        self._run = f"{time.time_ns():x}"
        self._lock = threading.Lock()
        try:
            for line in file.read_text(encoding="utf-8").splitlines():
                try:
                    self._keep(json.loads(line))
                except (ValueError, KeyError):
                    continue  # A line cut off by a crash must not hide the others.
        except OSError:
            pass
        for entry in self.entries:
            if entry.get("status") in {"working", "queued"}:
                entry["status"] = "cancelled"

    def _keep(self, entry: dict[str, Any]) -> None:
        old = self._by_id.get(entry["id"])
        if old is None:
            self._by_id[entry["id"]] = entry
            self.entries.append(entry)
        else:
            old.update(entry)

    def _save(self, entry: dict[str, Any]) -> None:
        with self._lock:
            self._file.parent.mkdir(parents=True, exist_ok=True)
            with self._file.open("a", encoding="utf-8") as file:
                file.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def clear(self) -> None:
        self.entries.clear()
        self._by_id.clear()
        self._file.unlink(missing_ok=True)

    def on_event(self, kind: str, data: dict[str, Any]) -> dict[str, Any] | None:
        """Take one event of the session. Returns the entry that changed."""
        def key(name: str) -> str:
            return f"{self._run}-{data.get(name)}"

        if kind in {"input_text", "transcript.final"}:
            entry = {"id": key("item_id"), "who": "you", "at": time.time(), "text": data["text"],
                     "by": "text" if kind == "input_text" else "voice", "status": "sent"}
            self._keep(entry)
            self._save(entry)
            return entry
        if kind == "queued":
            entry = self._by_id.get(key("item_id"))
            if entry:
                entry["status"] = "queued"
            return entry
        if kind == "response.created":
            entry = {"id": key("response_id"), "who": "assistant", "at": time.time(), "text": "",
                     "actions": [], "status": "working", "reply_to": key("item_id")}
            self._keep(entry)
            asked = self._by_id.get(key("item_id"))
            if asked:
                asked["status"] = "sent"
            return entry
        entry = self._by_id.get(key("response_id"))
        if entry is None:
            return None
        if kind == "response.text.delta":
            entry["text"] += data["delta"]
        elif kind == "response.text.done":
            entry["text"] = data["text"]
        elif kind == "computer.commands":
            for command in data["commands"]:
                entry["actions"].append({"id": command["id"], "label": command["label"],
                                         "detail": command.get("detail") or command.get("text", ""),
                                         "kind": command.get("kind", ""), "state": "running"})
        elif kind == "computer.command.results":
            for result in data["results"]:
                for action in entry["actions"]:
                    if action["id"] == result["id"]:
                        action["state"] = "done" if result["ok"] else "failed"
                        action["error"] = result.get("error", "")
        elif kind == "response.done":
            entry["status"] = data["status"]
            entry["seconds"] = round(time.time() - entry["at"], 1)
            for action in entry["actions"]:
                if action["state"] == "running":
                    action["state"] = "failed"
            self._save(entry)
        else:
            return None
        return entry
