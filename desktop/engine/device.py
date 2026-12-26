"""One microphone or speaker in a program of its own. A frozen headset blocks whoever opens it, for good,
so the app never opens one itself: it ends this helper and starts another.
device.py output|input NAME SYSTEM RATE. Standard input and output carry the sound."""
import os
import queue
import struct
import sys
import threading

import numpy as np
import sounddevice as sd

kind, name, system, rate = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
source, sink = sys.stdin.buffer, sys.stdout.buffer
apis = [api["name"] for api in sd.query_hostapis()]
wanted = name[:31] if system == "MME" else name
index = next((i for i, d in enumerate(sd.query_devices()) if d["name"] == wanted
              and d[f"max_{kind}_channels"] and apis[d["hostapi"]] == system), None)
if index is None:
    sys.exit(3)
out: queue.SimpleQueue = queue.SimpleQueue()


def write() -> None:
    while True:
        try:
            sink.write(out.get())
            sink.flush()
        except OSError:
            os._exit(0)


threading.Thread(target=write, daemon=True).start()
extra = {"extra_settings": sd.WasapiSettings(auto_convert=True)} if "WASAPI" in system else {}
lock = threading.Lock()
buffer = np.zeros(0, np.float32)
turn = 0


def play(block, frames, when, status) -> None:
    global buffer
    with lock:
        part, buffer = buffer[:frames], buffer[frames:]
        now = turn
    block[:] = 0
    block[:part.size, 0] = part
    out.put(struct.pack("<HHH", now, frames, part.size))


def hear(block, frames, when, status) -> None:
    out.put(block[:, 0].astype(np.float32).tobytes())


options = dict(device=index, samplerate=rate, channels=1, dtype="float32", **extra)
stream = (sd.OutputStream(callback=play, blocksize=rate // 50, **options) if kind == "output"
          else sd.InputStream(callback=hear, blocksize=512, **options))
stream.start()
# Messages for a speaker: turn, count, samples. A new turn drops what is left of the one before.
while head := source.read(6):
    number, count = struct.unpack("<HI", head)
    samples = np.frombuffer(source.read(count * 4), np.float32)
    with lock:
        if number != turn:
            turn, buffer = number, np.zeros(0, np.float32)
        buffer = np.concatenate([buffer, samples])
stream.close()
os._exit(0)
