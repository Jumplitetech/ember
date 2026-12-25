import os
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request
import uuid

ENV_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")

PIPER_DIR = os.path.expanduser("~/.local/share/piper")
PIPER_BIN = os.path.join(PIPER_DIR, "piper")
PIPER_MODEL = os.path.join(PIPER_DIR, "voices", "en_US-amy-medium.onnx")
PIPER_CONFIG = PIPER_MODEL + ".json"
PIPER_ESPEAK_DATA = os.path.join(PIPER_DIR, "espeak-ng-data")
FFMPEG_BIN = os.path.expanduser("~/.local/bin/ffmpeg")


def load_env(path: str) -> None:
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip())


def notify(message: str) -> None:
    bot_token = os.environ["TELEGRAM_BOT_TOKEN"]
    chat_id = os.environ["TELEGRAM_CHAT_ID"]
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    data = urllib.parse.urlencode({"chat_id": chat_id, "text": message}).encode()
    with urllib.request.urlopen(url, data=data) as response:
        if response.status != 200:
            raise RuntimeError(f"Telegram API returned status {response.status}")


def synthesize_voice(text: str) -> bytes:
    """Render text to speech with piper, then transcode to OGG/Opus for Telegram."""
    with tempfile.TemporaryDirectory() as tmp:
        wav_path = os.path.join(tmp, "speech.wav")
        ogg_path = os.path.join(tmp, "speech.ogg")
        subprocess.run(
            [
                PIPER_BIN,
                "-m", PIPER_MODEL,
                "-c", PIPER_CONFIG,
                "--espeak_data", PIPER_ESPEAK_DATA,
                "-f", wav_path,
            ],
            input=text.encode(),
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        subprocess.run(
            [
                FFMPEG_BIN, "-y",
                "-i", wav_path,
                "-c:a", "libopus", "-b:a", "32k", "-ar", "48000", "-ac", "1",
                ogg_path,
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        with open(ogg_path, "rb") as f:
            return f.read()


def _encode_multipart(fields: dict, files: dict) -> tuple[bytes, str]:
    boundary = uuid.uuid4().hex
    parts = []
    for name, value in fields.items():
        parts.append(f"--{boundary}\r\n".encode())
        parts.append(f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode())
        parts.append(str(value).encode() + b"\r\n")
    for name, (filename, content, content_type) in files.items():
        parts.append(f"--{boundary}\r\n".encode())
        parts.append(
            f'Content-Disposition: form-data; name="{name}"; filename="{filename}"\r\n'.encode()
        )
        parts.append(f"Content-Type: {content_type}\r\n\r\n".encode())
        parts.append(content + b"\r\n")
    parts.append(f"--{boundary}--\r\n".encode())
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


def notify_voice(text: str) -> None:
    bot_token = os.environ["TELEGRAM_BOT_TOKEN"]
    chat_id = os.environ["TELEGRAM_CHAT_ID"]
    url = f"https://api.telegram.org/bot{bot_token}/sendVoice"
    ogg_bytes = synthesize_voice(text)
    body, content_type = _encode_multipart(
        {"chat_id": chat_id},
        {"voice": ("digest.ogg", ogg_bytes, "audio/ogg")},
    )
    request = urllib.request.Request(url, data=body, headers={"Content-Type": content_type})
    with urllib.request.urlopen(request) as response:
        if response.status != 200:
            raise RuntimeError(f"Telegram API returned status {response.status}")


if __name__ == "__main__":
    args = sys.argv[1:]
    voice = "--voice" in args
    if voice:
        args = [a for a in args if a != "--voice"]
    message = " ".join(args) or "Ember: test message"

    load_env(ENV_PATH)
    if voice:
        notify_voice(message)
    else:
        notify(message)
