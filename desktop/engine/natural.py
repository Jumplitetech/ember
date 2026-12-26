"""Ember's natural voice: Qwen3-TTS on the graphics card, through speech.cpp. All of it runs on this PC.
Piper, the older voice, speaks while it loads and when it fails, so a reply is never lost."""
from __future__ import annotations

import ctypes
import http.client
import json
import logging
import re
import socket
import subprocess
import threading
import time
from ctypes import wintypes
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

import numpy as np
from localdive.voice.models import get
from localdive.voice.stt import SherpaSTT, build_recognizer
from localdive.voice.tts import Speaker

log = logging.getLogger(__name__)
HOME = Path(r"D:\Programs\speech.cpp")
MODEL = HOME / "models/Qwen3-TTS-12Hz-0.6B-CustomVoice-Q8_0.gguf"
EARS = HOME / "models/parakeet"
RATE = 24000
WHO = "serena"
AGAIN = 60.0  # seconds before a voice that broke is started again
SHORT = 4  # words. Lines up to this length come out wrong too often, so they are listened to first.
SEEDS = (3, 1, 2)


def _with_ember(process: subprocess.Popen) -> Any:
    """Windows ends the helper when Ember ends, also after a crash. Otherwise it would keep the graphics memory."""
    class Basic(ctypes.Structure):
        _fields_ = [("a", ctypes.c_int64 * 2), ("flags", wintypes.DWORD), ("b", ctypes.c_size_t * 2),
                    ("c", wintypes.DWORD), ("d", ctypes.c_size_t), ("e", wintypes.DWORD * 2)]

    class Limits(ctypes.Structure):
        _fields_ = [("basic", Basic), ("io", ctypes.c_uint64 * 6), ("memory", ctypes.c_size_t * 4)]
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateJobObjectW.restype = wintypes.HANDLE
    kernel.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    kernel.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    job, limits = kernel.CreateJobObjectW(None, None), Limits()
    limits.basic.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    if not (kernel.SetInformationJobObject(job, 9, ctypes.byref(limits), ctypes.sizeof(limits))
            and kernel.AssignProcessToJobObject(job, int(process._handle))):
        log.warning("the voice helper is not tied to Ember: %s", ctypes.get_last_error())
    return job


class Helper:
    """The running speech.cpp. It listens only on this PC."""

    def __init__(self) -> None:
        self.ready = False
        self._lock = threading.Lock()
        self._process: subprocess.Popen | None = None
        self._job: Any = None
        self._began = 0.0
        self.port = 0

    def start(self) -> None:
        """Returns at once. ready turns true when the voice can speak."""
        with self._lock:
            running = self._process is not None and self._process.poll() is None
            if running or not MODEL.exists() or time.monotonic() - self._began < AGAIN and self._began:
                return
            self.ready, self._began = False, time.monotonic()
            with socket.socket() as free:
                free.bind(("127.0.0.1", 0))
                self.port = free.getsockname()[1]
            self._process = subprocess.Popen(
                [str(HOME / "speech.exe"), "serve", str(MODEL), "--port", str(self.port)], cwd=str(HOME),
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW)
            self._job = _with_ember(self._process)
            threading.Thread(target=self._wait, args=(self._process,), daemon=True).start()

    def _wait(self, process: subprocess.Popen) -> None:
        while process.poll() is None and time.monotonic() - self._began < 180:
            try:
                link = http.client.HTTPConnection("127.0.0.1", self.port, timeout=2)
                link.request("GET", "/health")
                if link.getresponse().status == 200:
                    for _ in self.sound("Hello.", threading.Event()):  # The first words are slow, so nobody hears them.
                        pass
                    self.ready = True
                    log.info("the natural voice is ready after %.0f s", time.monotonic() - self._began)
                    return
            except OSError:
                pass
            except RuntimeError as error:
                log.warning("the natural voice cannot speak: %s", error)
                return
            time.sleep(0.5)
        log.warning("the natural voice did not start")

    def sound(self, text: str, stop: threading.Event, seed: int = 1) -> Any:
        """The sound of one text, piece by piece as it is made. Closing the link ends the work on the card."""
        link = http.client.HTTPConnection("127.0.0.1", self.port, timeout=20)
        try:
            link.request("POST", "/v1/audio/speech", json.dumps({
                "input": text, "voice": WHO, "language": "en", "response_format": "pcm", "seed": seed,
                "max_seconds": 4 + len(text) * 0.15}), {"Content-Type": "application/json"})
            answer = link.getresponse()
            if answer.status != 200:
                raise RuntimeError(answer.read(300).decode("utf-8", "replace"))
            rest = b""
            while not stop.is_set() and (data := answer.read1(16384)):
                data = rest + data
                even = len(data) // 2 * 2
                rest = data[even:]
                yield np.frombuffer(data[:even], np.int16).astype(np.float32) / 32768
        finally:
            link.close()

    def close(self) -> None:
        self.ready = False
        with self._lock:
            if self._process is not None and self._process.poll() is None:
                self._process.kill()


class _SameRate:
    """The player for the backup voice: its sound at the rate of the natural voice, so both fit in one reply."""

    def __init__(self, player: Any) -> None:
        self._player = player

    def enqueue(self, samples: np.ndarray, rate: int) -> None:
        self._player.enqueue(np.interp(np.arange(0, len(samples), rate / RATE), np.arange(len(samples)), samples), RATE)


class Natural(Speaker):
    sample_rate = RATE

    def __init__(self, player: Any, backup: Any, helper: Helper) -> None:
        super().__init__(player)
        self._backup, self._helper = backup, helper
        backup._player = _SameRate(player)
        backup._stop = self._stop
        self._good: dict[str, list[np.ndarray]] = {}  # short lines that were heard right, such as "One moment."

    def prepare(self, lines: Any) -> None:
        """Make lines that must come at once while nobody waits for them."""
        def work() -> None:
            while not self._helper.ready:
                if time.monotonic() - self._helper._began > 180:
                    return
                time.sleep(0.3)
            for line in lines:
                try:
                    list(self._pieces(line))
                except (OSError, RuntimeError, http.client.HTTPException):
                    return

        threading.Thread(target=work, daemon=True).start()

    def _pieces(self, sentence: str) -> Any:
        """The sound of a sentence. A short one is made whole and listened to, and made again if a word is wrong."""
        want = _plain(sentence)
        if Ears.now is None or len(want) > SHORT or re.search(r"\d", sentence):
            yield from self._helper.sound(sentence, self._stop)
            return
        if sentence not in self._good:
            best: tuple[float, list[np.ndarray]] = (-1.0, [])
            for seed in SEEDS:
                pieces = list(self._helper.sound(sentence, self._stop, seed))
                if self._stop.is_set() or not pieces:
                    return
                sound = np.concatenate(pieces)
                sound = np.interp(np.arange(0, len(sound), RATE / 16000), np.arange(len(sound)), sound)
                got = _plain(Ears.now.transcribe(sound.astype(np.float32), 16000))
                like = SequenceMatcher(None, " ".join(want), " ".join(got)).ratio()
                if like > best[0]:
                    best = (like, pieces)
                if got == want:
                    break
            if best[0] < 1:
                log.info("a short line was never heard quite right (%.2f)", best[0])
                yield from best[1]
                return
            if len(self._good) >= 200:
                self._good.clear()
            self._good[sentence] = best[1]
        yield from self._good[sentence]

    def _synthesize(self, sentence: str) -> None:
        if not re.search(r"\w", sentence):
            return
        if self._helper.ready:
            heard = False
            try:
                for piece in self._pieces(sentence):
                    if not heard:
                        loud = np.flatnonzero(np.abs(piece) > 0.01)
                        if not loud.size:
                            continue  # The model often starts with silence. It only makes the person wait.
                        piece, heard = piece[max(0, loud[0] - RATE // 50):], True
                    self._player.enqueue(piece, RATE)
            except (OSError, RuntimeError, http.client.HTTPException) as error:
                log.warning("the natural voice failed: %s", error)
                self._helper.ready = False
            if heard or self._stop.is_set():
                return
        self._helper.start()
        self._backup._synthesize(sentence)


_NAMES = [(re.compile(r"\bjump\s?-?(?:light|lite)\b", re.I), "JumpLite")]


def _plain(text: str) -> list[str]:
    return re.findall(r"[\w']+", re.sub(r"\bokay\b", "ok", text.lower().replace("\u2019", "'")))


class Ears(SherpaSTT):
    """Parakeet, with the name of the organization written right."""

    now: "Ears | None" = None  # the ones in use. The voice checks its short lines with them.
    _one = threading.Lock()

    def transcribe(self, *args: Any, **kwargs: Any) -> str:
        with Ears._one:
            text = super().transcribe(*args, **kwargs)
        for heard, right in _NAMES:
            text = heard.sub(right, text)
        return text


def load_ears(partial_interval: float) -> Ears | None:
    """None when they are not there or do not load. Ember then hears with Whisper, as before."""
    try:
        if EARS.is_dir():
            Ears.now = Ears(build_recognizer(get("stt-parakeet-tdt-0.6b-v3"), EARS, num_threads=4), partial_interval=partial_interval)
            return Ears.now
        log.warning("Parakeet is not in %s", EARS)
    except Exception:
        log.exception("Parakeet did not load")
    return None
