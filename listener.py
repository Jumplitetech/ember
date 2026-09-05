"""Telegram listener for Ember.

Long-polls getUpdates, ignores anything not from TELEGRAM_CHAT_ID, passes the
message text to `claude -p` running in this directory, and sends the response
back via notify.py. Voice notes get downloaded and transcribed with local
whisper (faster-whisper, in a dedicated venv) before being passed through the
same path as a text message.

Conversation continuity: each call uses `claude --continue`, so the chat is one
ongoing conversation per this directory, not a fresh one-shot per message -
that's what makes a follow-up question ("which entity did you mean?") usable
from a reply. There's no separate reset command; ask Claude directly if you
want to start fresh.

Run via the ember-listener systemd user service, not directly.
"""
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

EMBER_DIR = os.path.dirname(os.path.abspath(__file__))
ENV_PATH = os.path.join(EMBER_DIR, ".env")

# Pinned to the npm-global install rather than resolved via PATH: under the
# systemd user service, PATH puts the stale ~/.local/bin/claude (native
# installer, older version without --permission-prompts) ahead of this one.
CLAUDE_BIN = os.path.expanduser("~/.npm-global/bin/claude")
WHISPER_PYTHON = os.path.expanduser("~/.local/share/ember/venv/bin/python3")
WHISPER_SCRIPT = os.path.join(EMBER_DIR, "whisper_transcribe.py")
WHISPER_MODEL = "base.en"

# Kept intentionally narrower than a full interactive session: covers what the
# existing skills need (Gmail, Calendar, git, notify.py), excludes things with
# a bigger blast radius for something triggered by a phone message with nobody
# watching in real time (no git push, no arbitrary Bash, no web access).
ALLOWED_TOOLS = (
    "Skill Read Write Edit "
    "Bash(python3 notify.py:*) Bash(git status) Bash(git log:*) "
    "Bash(git diff:*) Bash(git add:*) Bash(git commit:*) "
    "mcp__claude_ai_Gmail__search_threads mcp__claude_ai_Gmail__get_thread "
    "mcp__claude_ai_Gmail__create_draft mcp__claude_ai_Gmail__update_draft "
    "mcp__claude_ai_Gmail__list_drafts mcp__claude_ai_Gmail__get_draft "
    "mcp__claude_ai_Gmail__list_labels "
    "mcp__claude_ai_Google_Calendar__list_events "
    "mcp__claude_ai_Google_Calendar__search_events"
)

POLL_TIMEOUT = 30  # seconds, Telegram long-poll
CLAUDE_TIMEOUT = 300  # seconds to wait for a claude -p reply
TELEGRAM_MAX_LEN = 3500  # stay under sendMessage's 4096-char limit with room to spare


def load_env(path: str) -> None:
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip())


def api_call(method: str, params: dict | None = None, timeout: int = 35) -> dict:
    bot_token = os.environ["TELEGRAM_BOT_TOKEN"]
    url = f"https://api.telegram.org/bot{bot_token}/{method}"
    data = json.dumps(params).encode() if params is not None else None
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read())


def download_file(file_id: str, dest_path: str) -> None:
    bot_token = os.environ["TELEGRAM_BOT_TOKEN"]
    info = api_call("getFile", {"file_id": file_id})
    file_path = info["result"]["file_path"]
    url = f"https://api.telegram.org/file/bot{bot_token}/{file_path}"
    urllib.request.urlretrieve(url, dest_path)


def transcribe(ogg_path: str) -> str:
    result = subprocess.run(
        [WHISPER_PYTHON, WHISPER_SCRIPT, ogg_path, WHISPER_MODEL],
        capture_output=True,
        text=True,
        timeout=120,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip()[-1000:] or "whisper failed with no output")
    return result.stdout.strip()


def ask_claude(text: str) -> str:
    result = subprocess.run(
        [
            CLAUDE_BIN, "-p", text,
            "--continue",
            "--permission-prompts", "none",
            "--allowedTools", ALLOWED_TOOLS,
        ],
        cwd=EMBER_DIR,
        capture_output=True,
        text=True,
        timeout=CLAUDE_TIMEOUT,
    )
    if result.returncode != 0:
        detail = result.stderr.strip()[-500:] or "no error detail"
        return f"Ember ran into an error: {detail}"
    reply = result.stdout.strip() or "(no response)"
    if len(reply) > TELEGRAM_MAX_LEN:
        reply = reply[:TELEGRAM_MAX_LEN] + "\n\n[truncated, see state/ for full output]"
    return reply


def notify_text(message: str) -> None:
    subprocess.run(
        [sys.executable, os.path.join(EMBER_DIR, "notify.py"), message],
        cwd=EMBER_DIR,
        check=False,
    )


def handle_message(message: dict, expected_chat_id: str) -> None:
    chat_id = str(message.get("chat", {}).get("id", ""))
    if chat_id != expected_chat_id:
        return  # not Pyro's chat - ignore silently

    text = message.get("text")
    voice = message.get("voice")

    if voice:
        with tempfile.TemporaryDirectory() as tmp:
            ogg_path = os.path.join(tmp, "voice.ogg")
            try:
                download_file(voice["file_id"], ogg_path)
                text = transcribe(ogg_path)
            except Exception as e:
                notify_text(f"Couldn't transcribe that voice note: {e}")
                return

    if not text:
        return  # nothing actionable (sticker, photo with no caption, etc.)

    reply = ask_claude(text)
    notify_text(reply)


def main() -> None:
    load_env(ENV_PATH)
    expected_chat_id = os.environ["TELEGRAM_CHAT_ID"]
    offset = 0
    print("Ember listener started.", flush=True)

    while True:
        try:
            resp = api_call(
                "getUpdates",
                {"offset": offset, "timeout": POLL_TIMEOUT},
                timeout=POLL_TIMEOUT + 10,
            )
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            print(f"getUpdates error: {e}", flush=True)
            time.sleep(5)
            continue

        for update in resp.get("result", []):
            offset = update["update_id"] + 1
            message = update.get("message") or update.get("edited_message")
            if not message:
                continue
            try:
                handle_message(message, expected_chat_id)
            except Exception as e:
                print(f"handle_message error: {e}", flush=True)


if __name__ == "__main__":
    main()
