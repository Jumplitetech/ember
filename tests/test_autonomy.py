"""The switch in the listener, with a made-up Telegram and a made-up Claude. python3 tests/test_autonomy.py"""
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import autonomy
import listener as L

os.environ.update(TELEGRAM_BOT_TOKEN="x", TELEGRAM_CHAT_ID="42")
os.environ.pop("TELEGRAM_OWNER_ID", None)
folder = Path(tempfile.mkdtemp()) / "state"
L.STATE_DIR, L.SWITCH = str(folder), autonomy.Autonomy(folder)
sent, bad = [], 0
L.api_call = lambda method, params=None, timeout=35: sent.append((method, params)) or {"result": []}
L.notify_text = L.notify_voice = lambda text: sent.append(("notify", text))
L.download_file = lambda file_id, path: None
heard = [""]
L.transcribe = lambda path: heard[0]
real_run = subprocess.run
s = L.SWITCH


def ok(name, passed):
    global bad
    bad += not passed
    print("PASS" if passed else "FAIL", name)


def msg(text, user=42, chat=42, edited=False, **more):
    sent.clear()
    L.handle_message({"chat": {"id": chat}, "from": {"id": user}, "text": text, "date": time.time(), **more}, "42", edited)


def voice(words, **more):
    heard[0] = words
    msg(None, voice={"file_id": "1"}, **more)


def taken():
    text = L.TASKS.get(timeout=5)[0]
    L.TASKS.task_done()
    return text


ok("missing state file is off", not s.on)
msg("/autonomy on", user=7)
ok("wrong user ID in the right chat is ignored", not s.on and not sent and L.TASKS.empty())
msg("/autonomy on", user=7, chat=7)
ok("wrong chat is ignored", not s.on and not sent)
msg("/autonomy on", forward_origin={"type": "user"})
ok("forwarded message does not switch", not s.on and "never a command" in taken())
msg("/autonomy on", edited=True)
ok("edited message does not switch", not s.on)
taken()
msg("/autonomy on", date=time.time() - 900)
ok("old message does not switch on", not s.on and "old" in sent[0][1]["text"])
msg("/autonomy on 2h")
ok("on 2h, with reply and buttons", s.on and "ends at" in sent[0][1]["text"]
   and len(sent[0][1]["reply_markup"]["inline_keyboard"][0]) == 2 and L.TASKS.empty())
msg("/autonomy status")
ok("status", "is on" in sent[0][1]["text"])
c = L.claude_command("hi", "text", s.mode())
ok("on starts auto, never bypass", c[c.index("--permission-mode") + 1] == "auto" and "bypass" not in " ".join(c).lower())
L.handle_button({"id": "1", "from": {"id": 7}, "data": "/autonomy off"})
ok("button of another user is ignored", s.on)
L.handle_button({"id": "1", "from": {"id": 42}, "data": "/autonomy off"})
ok("button switches off", not s.on)
c = L.claude_command("hi", "text", s.mode())
ok("off starts as today", "--permission-mode" not in c and "none" in c and L.ALLOWED_TOOLS in c)
voice("Ember, full autonomy on.")
ok("voice switches on", s.on)
voice("Ember, full autonomy oh")
ok("unclear voice changes nothing and says so", s.on and "not sure" in sent[0][1]["text"])
voice("Ember, full autonomy off", forward_date=1)
ok("forwarded voice changes nothing", s.on)
taken()
s.switch(True, 1, "test")
time.sleep(1.1)
ok("ends by itself", not s.on and s.ended())

# A task runs, "off" arrives, and the real check stops the next action of that task.
s.switch(True, 99, "test")
running, switched, seen = threading.Event(), threading.Event(), {}


def fake_claude(cmd, **more):
    if cmd[0] != L.CLAUDE_BIN:
        return real_run(cmd, **more)
    hooks = json.loads(cmd[cmd.index("--settings") + 1])["hooks"]

    def check():
        call = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": "mkdir a"}}
        return real_run([sys.executable, os.path.join(L.EMBER_DIR, "autonomy.py"), "hook", str(folder), "--auto"],
                        input=json.dumps(call), capture_output=True, text=True).stdout

    seen["flag"] = hooks["PreToolUse"][0]["hooks"][0]["command"].endswith("--auto")
    seen["before"] = check()
    running.set()
    switched.wait(20)
    seen["after"] = check()
    return subprocess.CompletedProcess(cmd, 0, "Done.\nAssumption: the newest file", "")


L.subprocess.run = fake_claude
threading.Thread(target=L.work, daemon=True).start()
msg("make a folder")
running.wait(20)
msg("/autonomy off")
ok("off is heard while a task runs", not s.on)
switched.set()
L.TASKS.join()
ok("the next action of the running task is stopped", seen["flag"] and "deny" not in seen["before"] and "deny" in seen["after"])
ok("assumption is logged", "| assumption | the newest file" in (folder / autonomy.LOG).read_text())
print("FAILED" if bad else "ALL PASSED", bad)
sys.exit(bool(bad))
