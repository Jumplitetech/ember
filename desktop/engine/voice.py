"""Ember's voice, and a speaker that does not give up when a device stops taking sound."""
from __future__ import annotations

import ctypes
import logging
import queue
import re
import struct
import subprocess
import sys
import threading
import time
from collections import deque
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np
import sherpa_onnx
from localdive.voice import audio
from localdive.voice.audio import AudioError
from localdive.voice.tts import SherpaTTS, load_tts

from natural import Helper, Natural

AT_ONCE = ("One moment.", "Let me look.", "Okay, give me a second.")  # said while Claude thinks

log = logging.getLogger(__name__)
HELPER_VOICE = Helper()
# The voice of JumpLite Tech's own Ember (notify.py in Jumplitetech/ember): Piper, en_US, amy, medium.
FILES = Path(__file__).resolve().parent.parent / "voices"
AMY = FILES / "vits-piper-en_US-amy-medium"
VOICES = {"serena": "Natural (new)", "ember": "Quick (as on Telegram)", "natural": "Second quick voice"}
SYSTEMS = ("Windows WASAPI", "Windows DirectSound")
WAKE = 3.5  # seconds a device gets to start. A sleeping headset needs some.
QUIET = 1.5  # seconds a running device may take no sound
AGAIN = 30.0  # seconds between two looks at the chosen speaker while another one is in use
HELPER = str(Path(__file__).with_name("device.py"))


def default_name(kind: str) -> str:
    """The device Windows uses. PortAudio's own "default" entry sometimes opens and stays silent."""
    for attempt in range(3):
        try:
            with audio._devices:  # Not while another thread reads the list of devices again.
                pa = audio._portaudio()
                for api in pa.query_hostapis():
                    if api["name"] == "Windows WASAPI" and api[f"default_{kind}_device"] >= 0:
                        return str(pa.query_devices(api[f"default_{kind}_device"])["name"])
        except Exception as error:
            log.warning("the sound devices cannot be read: %s", error)
        if attempt < 2:  # A headset can be missing for a moment, and PortAudio keeps the list it saw first.
            time.sleep(0.3)
            audio.refresh_devices()
    return ""


def names(kind: str) -> list[str]:
    found = [d for d in audio.list_devices() if (d.inputs if kind == "input" else d.outputs)]
    return list(dict.fromkeys(d.name for d in found if d.host_api == "Windows WASAPI")) or [d.name for d in found]


def same_headset(one: str, other: str) -> bool:
    """Windows calls the two halves "Headset Earphone (Product)" and "Headset Microphone (Product)"."""
    product = [re.search(r"\((.+)\)$", n) for n in (one, other)]
    return all(product) and product[0][1] == product[1][1]


class Link:
    """A running helper with one device. Nothing here waits for the device."""

    def __init__(self, kind: str, name: str, system: str, rate: int, on_data: Callable[[bytes], None], size: int):
        self._process = subprocess.Popen(
            [sys.executable.replace("pythonw.exe", "python.exe"), "-X", "utf8", HELPER, kind, name, system, str(rate)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW)
        self._out: queue.SimpleQueue[bytes | None] = queue.SimpleQueue()
        self.closed = False
        threading.Thread(target=self._read, args=(on_data, size), daemon=True).start()
        threading.Thread(target=self._write, daemon=True).start()

    def _read(self, on_data: Callable[[bytes], None], size: int) -> None:
        while len(data := self._process.stdout.read(size)) == size:
            if not self.closed:
                on_data(data)

    def _write(self) -> None:
        try:
            while (data := self._out.get()) is not None:
                self._process.stdin.write(data)
                self._process.stdin.flush()
            self._process.stdin.close()  # The helper closes its device by itself, if it still can.
        except OSError:
            pass
        try:
            self._process.wait(1.5)
        except subprocess.TimeoutExpired:
            self._process.kill()

    def send(self, data: bytes) -> None:
        self._out.put(data)

    @property
    def alive(self) -> bool:
        return self._process.poll() is None

    def close(self) -> None:
        self.closed = True
        self._out.put(None)


class SteadyPlayer:
    """The player of localdive's voices. When a speaker takes no sound it moves what was not heard yet
    to the next way out: another sound system, the speaker Windows uses, then other speakers."""

    link = Link

    def __init__(self, device: str, on_play: Callable[..., None],
                 changed: Callable[[str], None] = lambda name: None, others: bool = True) -> None:
        self.device, self.others = device or "", others
        self.keep_open: Callable[[], bool] = lambda: False
        self.may_look: Callable[[], bool] = lambda: True
        self.playing_on = ""
        self._avoid: set[str] = set()
        self._on_play, self._changed = on_play, changed
        self._lock = threading.RLock()
        self._chunks: deque[np.ndarray] = deque()
        self._played, self._stopped = threading.Event(), threading.Event()
        self._ended = False
        self._link: Any = None
        self._ways: list[tuple[str, str]] = []
        self._way = self._tried = 0
        self._rate = self._turn = 0
        self._beat = self._idle = self._looked = 0.0
        self._started = self._home = False

    def ways(self) -> list[tuple[str, str]]:
        # The list is read again, a headset that was plugged in again is new to the sound library.
        audio.refresh_devices()
        there = names("output")
        first = [n for n in (self.device, default_name("output")) if n]
        rest = sorted((n for n in there if "digital" not in n.lower()),
                      key=lambda n: not re.search("speaker|headphone|headset", n, re.I)) if self.others else []
        ways = [(n, system) for n in dict.fromkeys([*first, *rest])
                if n in there and n not in self._avoid for system in SYSTEMS]
        return ways

    def use(self, device: str) -> None:
        with self._lock:
            self.device, self._ways, self._way = device or "", [], 0
            self._avoid.clear()
            self._drop()

    def leave(self, name: str) -> bool:
        """Give up one speaker, so that the microphone of the same headset can work."""
        with self._lock:
            self._avoid.add(name)
            self._ways, self._way, self.playing_on = self.ways(), 0, ""
            self._drop()
            if self._chunks:
                self._open()
            return bool(self._ways)

    # One reply.

    def begin(self) -> None:
        with self._lock:
            self._new_turn()
            self._ended, self._tried = False, 0
            if self._home:
                self._home, self._ways, self._way = False, [], 0
                self._drop()
        self._played.clear()
        self._stopped.clear()
        chosen = self._ways[0][0] if self._ways else ""
        if chosen and self.playing_on != chosen and time.monotonic() - self._looked > AGAIN and self.may_look():
            self._looked = time.monotonic()
            threading.Thread(target=self._look, args=self._ways[0], daemon=True).start()

    def enqueue(self, samples: np.ndarray, sample_rate: int) -> None:
        if self._stopped.is_set():
            return
        samples = np.asarray(samples, dtype=np.float32).reshape(-1)
        with self._lock:
            self._chunks.append(samples)
            if self._link is None or self._rate != sample_rate or not self._link.alive:
                self._drop()
                self._rate = int(sample_rate)
                self._open()
            else:
                self._send(samples)

    def end(self) -> None:
        with self._lock:
            self._ended = True
            if not self._chunks:
                self._played.set()

    def stop(self) -> None:
        self._stopped.set()
        with self._lock:
            self._new_turn()
        self._played.set()

    def drain(self) -> None:
        while not self._played.wait(0.1):
            with self._lock:
                if not self._chunks or self._stopped.is_set():
                    continue
                wait = QUIET if self._started else WAKE
                if self._link is not None and self._link.alive and time.monotonic() - self._beat < wait:
                    continue
                if self._ways:
                    log.warning("speaker %s (%s) takes no sound", *self._ways[self._way])
                self._drop()
                self._tried += 1
                self._way += 1
                if self._way >= len(self._ways) or self._tried >= len(self._ways):
                    self._way = 0
                    if self._tried >= len(self._ways):
                        sorry = self._sorry()
                        self._ways = []
                        self.stop()
                        raise AudioError(sorry)
                self._open()
        self._stopped.wait(0.06)

    def close(self) -> None:
        self.stop()
        with self._lock:
            self._drop()

    # The helper.

    def _new_turn(self) -> None:
        self._chunks.clear()
        self._turn = (self._turn + 1) % 65536
        if self._link is not None:
            self._send(np.zeros(0, np.float32))

    def _send(self, samples: np.ndarray) -> None:
        self._link.send(struct.pack("<HI", self._turn, samples.size) + samples.tobytes())

    def _drop(self) -> None:
        link, self._link = self._link, None
        if link is not None:
            link.close()

    def _open(self) -> None:
        if not self._ways:
            self._ways, self._way = self.ways(), 0
        self._beat, self._idle, self._started = time.monotonic(), 0.0, False
        if not self._ways:
            return
        mine: list[Any] = [None]
        name, system = self._ways[self._way]
        mine[0] = self._link = self.link("output", name, system, self._rate,
                                         lambda data: self._took(mine[0], name, data), 6)
        for samples in self._chunks:
            self._send(samples)

    def _took(self, link: Any, name: str, data: bytes) -> None:
        """The speaker played one block. The echo filter gets it too, also when it is silent."""
        turn, frames, count = struct.unpack("<HHH", data)
        block, filled = np.zeros(frames, np.float32), 0
        with self._lock:
            if self._link is None or link not in (None, self._link):
                return
            self._beat = time.monotonic()
            self._started = True
            while turn == self._turn and filled < count and self._chunks:
                part = self._chunks[0][: count - filled]
                block[filled : filled + part.size] = part
                filled += part.size
                if part.size == self._chunks[0].size:
                    self._chunks.popleft()
                else:
                    self._chunks[0] = self._chunks[0][part.size :]
            if self._ended and not self._chunks:
                self._played.set()
            self._idle = 0.0 if filled else self._idle + frames / self._rate
            if self._idle > 30 and not self.keep_open():
                self._drop()  # An output that never closes keeps the PC awake.
            new = name != self.playing_on
            self.playing_on = name
        if new:
            self._changed(name)
        self._on_play(block, self._rate)

    def _look(self, name: str, system: str) -> None:
        """Is the chosen speaker back? Silence is enough to see it."""
        found = threading.Event()
        link = self.link("output", name, system, self._rate or 22050, lambda data: found.set(), 6)
        self._home = found.wait(WAKE)
        link.close()

    def _sorry(self) -> str:
        return (f"{self.device or default_name('output') or 'The speaker'} takes no sound now, so this reply is "
                "only on the screen. Unplug it and plug it in again, or choose another speaker in Settings. "
                "Ember tries again with every reply.")


class SteadyMicrophone:
    """localdive's Microphone, in a helper. localdive closes and opens it again when it stays silent,
    and each time it comes back through the other sound system."""

    _count = 0

    def __init__(self, on_block: Callable[[np.ndarray], None], device: str | None = None) -> None:
        self.on_block, self.device = on_block, device
        self._link: Link | None = None

    def open(self) -> None:
        if self._link is not None:
            return
        name = self.device or default_name("input")
        if not name:
            raise AudioError("no microphone is connected")
        system = SYSTEMS[self._count % len(SYSTEMS)]
        self._link = Link("input", name, system, audio.SAMPLE_RATE, self._data, 512 * 4)
        self._opened = time.monotonic()
        self._heard = False

    def _data(self, data: bytes) -> None:
        self._heard = True
        self.on_block(np.frombuffer(data, np.float32).copy())

    def close(self) -> None:
        link, self._link = self._link, None
        if link is not None:
            if not self._heard:
                SteadyMicrophone._count += 1
            link.close()


class Pronounce:
    """Text to the sounds Piper voices were trained on, with the eSpeak NG library that Piper ships."""
    _ENDS = {0x80028: ".", 0x82028: "?", 0x8302D: "!", 0x41014: ", ", 0x4001E: ": ", 0x4101E: "; "}

    def __init__(self) -> None:
        self._lib = ctypes.CDLL(str(FILES / "espeak/espeak-ng.dll"))
        if self._lib.espeak_Initialize(2, 0, str(FILES / "espeak").encode(), 0) < 0:
            raise RuntimeError("the pronunciation files are missing")
        self._lib.espeak_SetVoiceByName(b"en-us")
        self._next = self._lib.espeak_TextToPhonemesWithTerminator
        self._next.restype = ctypes.c_char_p

    def __call__(self, text: str) -> list[list[int]]:
        rest, sentences, now = ctypes.c_char_p(text.encode()), [], ""
        while rest.value:
            end = ctypes.c_int()
            sounds = self._next(ctypes.byref(rest), 1, 2, ctypes.byref(end)) or b""
            mark = self._ENDS.get(end.value & 0xFFFFF, ".")
            now += re.sub(r"\([^)]*\)", "", sounds.decode("utf-8")) + mark
            if not mark.endswith(" "):
                sentences.append(now)
                now = ""
        sentences.append(now.strip())
        return [[ord(c) for c in s] for s in sentences if re.search(r"\w", s)]


class Piper(SherpaTTS):
    def __init__(self, tts: Any, player: Any) -> None:
        super().__init__(tts, player=player)
        self._pronounce = Pronounce()

    def _synthesize(self, sentence: str) -> None:
        # One sentence at a time, so the first one is heard while the next is worked out.
        for sounds in self._pronounce(sentence):
            if self._stop.is_set():
                return
            how = sherpa_onnx.GenerationConfig()
            how.phoneme_codepoints = [sounds]
            how.speed = self.speed
            self._tts.generate(sentence, how, callback=self._on_chunk)


def load(which: str, player: Any) -> Any:
    if which == "serena":
        HELPER_VOICE.start()
        voice = Natural(player, load("ember", None), HELPER_VOICE)
        voice.prepare(AT_ONCE)
        return voice
    if which == "natural":
        voice = load_tts("tts-supertonic-3", language="en", player=player, num_threads=2)
        voice.num_steps = 4  # Whisper still understands every word, at 3 it did not.
        return voice
    config = sherpa_onnx.OfflineTtsConfig(model=sherpa_onnx.OfflineTtsModelConfig(
        vits=sherpa_onnx.OfflineTtsVitsModelConfig(
            model=str(AMY / "en_US-amy-medium.onnx"), tokens=str(AMY / "tokens.txt")),
        num_threads=2, provider="cpu"))
    return Piper(sherpa_onnx.OfflineTts(config), player)


class Voice:
    """What the session speaks with. The kind of voice can change between two replies."""

    def __init__(self, which: str, player: SteadyPlayer) -> None:
        self._player = player
        self._lock = threading.Lock()
        self._now = load(which, player)

    @property
    def quick(self) -> bool:
        """Fast enough to get whole sentences, which sound more natural."""
        return isinstance(self._now, (Piper, Natural))

    def speak(self, reply: Any) -> None:
        with self._lock:
            self._now.speak(reply)

    def warm(self) -> None:
        """Wake the speaker with silence, so a frozen one is found before the first word."""
        with self._lock:
            self._player.begin()
            self._player.enqueue(np.zeros(self._now.sample_rate // 20, np.float32), self._now.sample_rate)
            self._player.end()
            try:
                self._player.drain()
            except AudioError as error:
                log.warning("%s", error)

    def stop(self) -> None:
        self._now.stop()

    def switch(self, which: str) -> None:
        new = load(which, self._player)
        with self._lock:
            self._now = new
        if which != "serena":
            HELPER_VOICE.close()  # The other voices need no graphics memory.
