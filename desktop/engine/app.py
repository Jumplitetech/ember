"""Ember (JumpLite Voice): the window, the keys and the devices around the live session."""
from __future__ import annotations

import ctypes
import json
import logging
import logging.handlers
import queue
import sys
import threading
import time
from pathlib import Path
from typing import Any

import numpy as np
from PySide6.QtCore import QObject, Qt, QTimer, QUrl, Signal, Slot
from PySide6.QtGui import QColor, QIcon
from PySide6.QtWebChannel import QWebChannel
from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineSettings
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QApplication, QMainWindow, QMessageBox

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "engine"))

from localdive import api  # noqa: E402
from localdive.config import load_config  # noqa: E402
from localdive.hotkeys import GlobalHotkeys  # noqa: E402
from localdive.overlay.app import SessionOverlay  # noqa: E402
from localdive.overlay.pointer import PointerOverlay  # noqa: E402
from localdive.session.instance import notify_instance  # noqa: E402
from localdive.voice.audio import refresh_devices  # noqa: E402

from autonomy import Autonomy, when  # noqa: E402
from brain import Claude  # noqa: E402
from session import Backend, History, VoiceSession  # noqa: E402
from natural import load_ears  # noqa: E402
from voice import HELPER_VOICE, VOICES, SteadyPlayer, Voice, default_name, names  # noqa: E402

DATA = ROOT / "data"
TITLE = "Ember - JumpLite Voice"
HELLO = "Hi, I'm Ember. I'm listening."
TEST = "Hi, I'm Ember. If you hear this, my voice works."
KEYS = {"talk": "ctrl+alt+j", "show": "ctrl+alt+k"}
log = logging.getLogger("jumplite")


class Settings(dict):
    def __init__(self, file: Path) -> None:
        super().__init__(microphone="", speaker="", reply_voice=True, model="best", voice="serena", others=True)
        self._file = file
        try:
            self.update(json.loads(file.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            pass
        if "natural_voice" not in self:  # Once, for settings from before the natural voice.
            self.update(voice="serena", natural_voice=True)

    def change(self, **values: Any) -> None:
        self.update(values)
        self._file.write_text(json.dumps(self, indent=1), encoding="utf-8")


def devices(kind: str) -> list[str]:
    return names(kind)


class Bridge(QObject):
    """What the window can ask for. The messages are those of PersonaPlex's client."""

    message = Signal(str)

    def __init__(self, app: "App") -> None:
        super().__init__()
        self._app = app

    @Slot(str)
    def send(self, text: str) -> None:
        try:
            self._app.on_message(json.loads(text))
        except Exception:
            log.exception("message from the window failed")

    def emit_json(self, message: dict[str, Any]) -> None:
        self.message.emit(json.dumps(message, ensure_ascii=False))


class Page(QWebEnginePage):
    def acceptNavigationRequest(self, url: QUrl, kind: Any, main: bool) -> bool:  # noqa: N802
        return url.scheme() == "file" and url.path().startswith(QUrl.fromLocalFile(str(ROOT / "client/dist")).path())

    def javaScriptConsoleMessage(self, level: Any, text: str, line: int, source: str) -> None:  # noqa: N802
        log.info("window: %s (%s)", text, line)


class Window(QMainWindow):
    def __init__(self, app: "App") -> None:
        super().__init__()
        self._app = app
        self.setWindowTitle(TITLE)
        self.setWindowIcon(QIcon(str(ROOT / "client/public/assets/icon.png")))
        self.resize(1120, 780)
        self.setMinimumSize(420, 560)
        self.view = QWebEngineView(self)
        page = Page(self.view)
        page.setBackgroundColor(QColor("#0b1020"))
        self.view.setPage(page)
        page.settings().setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, False)
        self.channel = QWebChannel(page)
        self.channel.registerObject("bridge", app.bridge)
        page.setWebChannel(self.channel)
        self.setCentralWidget(self.view)
        page.load(QUrl.fromLocalFile(str(ROOT / "client/dist/index.html")))

    def closeEvent(self, event: Any) -> None:  # noqa: N802
        if self._app.busy and QMessageBox.question(
            self, TITLE, "Ember is still working on something. Close and stop it?"
        ) != QMessageBox.StandardButton.Yes:
            event.ignore()
            return
        event.accept()
        self._app.close()


class App(QObject):
    _talk = Signal()
    _show = Signal()

    def __init__(self, claude: Claude | None = None, data: Path = DATA, hotkeys: bool = True) -> None:
        super().__init__()
        data.mkdir(parents=True, exist_ok=True)
        self.settings = Settings(data / "settings.json")
        self.history = History(data / "history.jsonl")
        config = load_config()
        config["language"] = "en"
        config["listen"] = {**config.get("listen", {}), "mode": "always", "model": "stt-whisper-base",
                            "input_device": self.settings["microphone"] or None}
        config["reply"] = {**config.get("reply", {}), "output_device": self.settings["speaker"]}
        api.configure(config)
        runtime = api._get_runtime()
        self.voice = runtime.get_voice()
        self.voice._load_speaker = self._load_speaker
        self._load_whisper, self.voice._load_recognizer = self.voice._load_recognizer, self._load_ears
        self.claude = claude or Claude(
            data / "conversation.txt", self.settings["model"], switch=Autonomy(ROOT / "state" if data == DATA else data / "state"))
        backend = Backend(runtime, self.claude)
        self.session = VoiceSession(backend=backend, voice=self.voice, listen_mode="always",
                                    reply_voice=self.settings["reply_voice"])
        backend.session = self.session
        self.session._muted = True  # Nothing is heard before the person presses Start talking.
        self._events = self.session.bus.subscribe()
        self.state: dict[str, Any] = {}
        self.question: dict[str, Any] | None = None
        self.notice = ""
        self.keys: dict[str, str] = {}
        self._greet = 0  # 0 not yet, 1 as soon as the voice and the microphone are ready, 2 done
        self._out = queue.SimpleQueue()
        self._watch_output()

        self.bridge = Bridge(self)
        self.window = Window(self)
        self.pointer = PointerOverlay()
        self._overlay = SessionOverlay(self.pointer, parent=self)
        api.attach_overlay(self._overlay)
        self.hotkeys = GlobalHotkeys(ptt=KEYS["talk"], textbox=KEYS["show"], on_ptt_press=self._talk.emit,
                                     on_textbox=self._show.emit, on_stop=self.session.cancel) if hotkeys else None
        self._talk.connect(self.toggle_listening)
        self._show.connect(self.show_window)
        self._timer = QTimer(self)
        self._timer.setInterval(30)
        self._timer.timeout.connect(self._drain)
        self._clock = QTimer(self)
        self._clock.setInterval(1000)
        self._clock.timeout.connect(self._check_autonomy)
        self._shown_mode: Any = None

    def start(self, minimized: bool = False) -> None:
        self.pointer.sync_screens()
        if minimized:
            self.window.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
            self.window.showMinimized()
        else:
            self.window.show()
        self._timer.start()
        self._clock.start()
        self.session.start()
        threading.Thread(target=self._warm, daemon=True).start()
        if self.hotkeys:
            for problem in self.hotkeys.start():
                self.notice = str(problem)
            self.keys = dict(self.hotkeys.active)
            self._send_all()

    def _warm(self) -> None:
        """Load the ears before they are needed. The microphone stays closed."""
        try:
            self.voice._part("listen", self.voice._load_recognizer, lambda event: None)
        except Exception:
            log.exception("the speech recognition did not load")

    def _load_ears(self) -> Any:
        ears = load_ears(0.6)
        if ears is None:
            return self._load_whisper()
        from localdive.voice import models
        from localdive.voice.vad import SpeechDetector
        return ears, SpeechDetector(models.ensure_model(models.DEFAULT_VAD))

    def _load_speaker(self) -> Any:
        player = SteadyPlayer(self.settings["speaker"], lambda *block: self.voice._echo.played(*block),
                              lambda name: self.session._post(self.session.speaker_changed, name,
                                                           player.device or default_name("output")),
                              self.settings["others"])
        player.keep_open = lambda: not self.session._muted
        player.may_look = lambda: bool(self.session._muted)
        voice = Voice(self.settings["voice"] if self.settings["voice"] in VOICES else "serena", player)
        threading.Thread(target=voice.warm, daemon=True).start()
        return voice

    def _watch_output(self) -> None:
        """The echo filter gets every block that is played. Its loudness moves the circle."""
        played = self.voice._echo.played
        last = [0.0]

        def watch(block: np.ndarray, rate: int) -> None:
            played(block, rate)
            now = time.monotonic()
            if now - last[0] > 0.04:
                last[0] = now
                self._out.put(float(np.sqrt(np.mean(np.square(block)))))
        self.voice._echo.played = watch

    @property
    def busy(self) -> bool:
        return self.session._active is not None

    @Slot()
    def _check_autonomy(self) -> None:
        """The end of the time counts for the next action by itself. This tells the person and the window."""
        if self.claude.switch.ended():
            self.session.autonomy_ended()
        elif self.claude.switch.mode() != self._shown_mode:
            self._send_autonomy()

    def _send_autonomy(self) -> None:
        self._shown_mode = mode = self.claude.switch.mode()
        self._meta(autonomy={"on": mode.on, "ends": when(mode.expires_at) if mode.on else ""})

    def close(self) -> None:
        self._timer.stop()
        self._clock.stop()
        if self.hotkeys:
            self.hotkeys.stop()
        self.session.stop()
        if self.session._speaker is not None:
            self.session._speaker._player.close()
        HELPER_VOICE.close()
        self.claude.close()
        self._overlay.close()
        self.pointer.hide()
        QApplication.quit()

    @Slot()
    def toggle_listening(self) -> None:
        self.listen(bool(self.session._muted))

    def listen(self, on: bool) -> None:
        self.session.set_mic_muted(not on)
        if on and self._greet == 0 and self.settings["reply_voice"]:
            self._greet = 1  # The person knows at once whether the sound works.

    @Slot()
    def show_window(self) -> None:
        self.window.showNormal()
        self.window.raise_()
        self.window.activateWindow()

    # Messages from the window.

    def on_message(self, message: dict[str, Any]) -> None:
        kind = message["type"]
        if kind == "handshake":
            self.bridge.emit_json({"type": "handshake"})
            self._send_all()
        elif kind == "text":
            self.session.submit_text(message["data"])
        elif kind == "control":
            action = message["action"]
            if action in {"start", "pause"}:
                self.listen(action == "start")
            elif action == "endTurn":
                self.session.cancel()
            elif action == "restart":
                self.session.cancel()
                self.claude.new_conversation()
                self.history.clear()
                self._send_all()
                threading.Thread(target=self.claude.start, daemon=True).start()
        elif kind == "metadata":
            self._change(message["data"])

    def _change(self, data: dict[str, Any]) -> None:
        if "switch_autonomy" in data:
            self.session.press_switch(data["switch_autonomy"] is True)
            return
        if "answer" in data:
            self.session.answer_confirm(data["id"], data["answer"])
        if "model" in data and not self.busy:
            self.settings.change(model=data["model"])
            self.claude.set_model(data["model"])
            threading.Thread(target=self.claude.start, daemon=True).start()
        if "reply_voice" in data:
            self.settings.change(reply_voice=bool(data["reply_voice"]))
            self.session.set_reply_voice(bool(data["reply_voice"]))
        if "microphone" in data or "speaker" in data:
            self.settings.change(**{k: data[k] for k in ("microphone", "speaker") if k in data})
            self.session.set_devices(self.settings["microphone"] or None, self.settings["speaker"])
        if "others" in data:
            self.settings.change(others=bool(data["others"]))
            if self.session._speaker is not None:
                self.session._speaker._player.others = bool(data["others"])
                self.session._speaker._player.use(self.settings["speaker"])
        if data.get("voice") in VOICES:
            self.settings.change(voice=data["voice"])
            threading.Thread(target=self._switch_voice, args=(data["voice"],), daemon=True).start()
        if data.get("test_sound"):
            self.session.say(TEST)
        if data.get("find_devices"):
            refresh_devices()
            if self.session._speaker is not None:
                self.session._speaker._player.use(self.settings["speaker"])
                threading.Thread(target=self.session._speaker.warm, daemon=True).start()
        if data.get("close_old"):
            notify_instance("stop")
            QTimer.singleShot(2500, self._send_settings)
        self._send_settings()

    def _switch_voice(self, which: str) -> None:
        if self.session._speaker is not None:
            self.session._speaker.switch(which)
            self.session.say(TEST)

    # Messages to the window.

    def _meta(self, **data: Any) -> None:
        self.bridge.emit_json({"type": "metadata", "data": data})

    def _send_all(self) -> None:
        self._meta(history=self.history.entries[-400:], state=self.state, question=self.question,
                   notice=self.notice)
        self._send_autonomy()
        self._send_settings()

    def _send_settings(self) -> None:
        try:
            lists = {"microphones": devices("input"), "speakers": devices("output")}
        except Exception as error:
            lists = {"microphones": [], "speakers": []}
            self.notice = f"No sound devices were found: {error}"
        self._meta(settings={**self.settings, **lists, "voices": list(VOICES.items()), "talk_key": self.keys.get("push_to_talk", ""),
                             "show_key": self.keys.get("text_box", ""),
                             "old_bar": bool(ctypes.windll.user32.FindWindowW(None, "localdive"))})

    @Slot()
    def _drain(self) -> None:
        level = None
        while not self._out.empty():
            level = max(level or 0.0, self._out.get())
        if level is not None:
            self.bridge.emit_json({"type": "audio", "who": "assistant", "rms": level})
        while True:
            try:
                event = self._events.get_nowait()
            except queue.Empty:
                return
            self._event(event.type, event.data)

    def _event(self, kind: str, data: dict[str, Any]) -> None:
        if kind == "input_audio.level":
            self.bridge.emit_json({"type": "audio", "who": "you", "rms": data["rms"]})
            return
        if entry := self.history.on_event(kind, data):
            self._meta(entry=entry)
        if kind == "session.state":
            self.state = data
            if self._greet == 1 and data.get("listening") and self.session._speaker is not None:
                self._greet = 2
                self.session.say(HELLO)
            self._meta(state=data)
        elif kind == "autonomy":
            self._send_autonomy()
        elif kind == "transcript.partial":
            self._meta(partial=data["text"])
        elif kind in {"transcript.final", "input_audio.speech_stopped"}:
            self._meta(partial="")
        elif kind == "confirm.request":
            self.question = data
            self._meta(question=data)
            QApplication.alert(self.window)
        elif kind == "confirm.closed":
            self.question = None
            self._meta(question=None)
        elif kind == "pointer.show":
            self.pointer.show_point(int(data["x"]), int(data["y"]), str(data.get("label", "")))
        elif kind == "pointer.hide":
            self.pointer.hide()
        elif kind in {"notice", "error"}:
            log.warning("%s", data.get("message"))
            self.notice = str(data.get("message", ""))
            self._meta(notice=self.notice)
        elif kind == "hint":
            self._meta(notice=data["text"])


def main() -> int:
    DATA.mkdir(exist_ok=True)
    handler = logging.handlers.RotatingFileHandler(DATA / "app.log", maxBytes=500_000, backupCount=1, encoding="utf-8")
    logging.basicConfig(level=logging.INFO, handlers=[handler], format="%(asctime)s %(levelname)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    # A second start only brings the first window to the front.
    mutex = ctypes.windll.kernel32.CreateMutexW(None, False, "JumpLiteVoice")
    if ctypes.windll.kernel32.GetLastError() == 183:
        window = ctypes.windll.user32.FindWindowW(None, TITLE)
        ctypes.windll.user32.ShowWindow(window, 9)
        ctypes.windll.user32.SetForegroundWindow(window)
        return 0
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("JumpLiteTech.Voice")
    qt = QApplication(sys.argv)
    qt.setApplicationName(TITLE)
    app = App()
    app.start("--minimized" in sys.argv)
    code = qt.exec()
    del mutex
    return code


if __name__ == "__main__":
    sys.exit(main())
