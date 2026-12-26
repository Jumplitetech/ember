"""localdive's screen tools for the local models, and song lyrics without any model."""
from __future__ import annotations

import re
import shutil
import subprocess
import time
import urllib.request
from collections.abc import Callable
from typing import Any
from urllib.parse import quote_plus


def _tool(name: str, description: str, needed: str = "", **fields: Any) -> dict[str, Any]:
    kinds = {str: {"type": "string"}, bool: {"type": "boolean"}, list: {"type": "array", "items": {"type": "string"}}}
    return {"type": "function", "function": {"name": name, "description": description, "parameters": {
        "type": "object", "required": needed.split(),
        "properties": {key: {**kinds[kind], "description": text} for key, (kind, text) in fields.items()}}}}


TOOLS = [
    _tool("search_web", "Open a web search in the browser, so the person sees the results.", "query", query=(str, "What to search for")),
    _tool("open", "Open a program, a web address or a file.", "what", what=(str, "Program name, web address or file path")),
    _tool("look", "Take a picture of the screen to see its state or check a result."),
    _tool("click", "Click one control, named by the words on the screen.", "target", target=(str, "For example: Save button"),
          double=(bool, "Double click")),
    _tool("type_text", "Type text into a field.", "text", text=(str, "The exact text"), target=(str, "The field, if it is not chosen yet"),
          enter=(bool, "Press Enter after it")),
    _tool("press_keys", "Press one key or one shortcut.", "keys", keys=(list, "Keys held together, such as ctrl and s")),
    _tool("scroll", "Scroll the page.", "direction", direction=(str, "up or down")),
]
NAMES = {tool["function"]["name"] for tool in TOOLS}
_FIELDS = {tool["function"]["name"]: set(tool["function"]["parameters"]["properties"]) for tool in TOOLS}


def search_address(words: str) -> str:
    return f"https://www.google.com/search?q={quote_plus(words)}"


def run(tool: str, values: dict[str, Any], confirm: Callable[[str], bool]) -> dict[str, Any]:
    from localdive import api

    try:
        if tool == "screenshot":
            return api.screenshot(None, 1024)
        with api._with_task_confirmer(confirm):
            return getattr(api, tool)(**{key: value for key, value in values.items() if key in _FIELDS[tool]})
    except Exception as error:  # A wrong argument of a small model must not end the request.
        return {"ok": False, "error": str(error)}


def start_ollama() -> None:
    program = shutil.which("ollama")
    if not program:
        return
    subprocess.Popen([program, "serve"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     creationflags=subprocess.CREATE_NO_WINDOW)
    direct = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for _ in range(30):
        try:
            direct.open("http://127.0.0.1:11434/api/version", timeout=1).close()
            return
        except OSError:
            time.sleep(0.5)


_LYRICS = re.compile(
    r"(?:(?:hey |hi )?ember,? )?(?:(?:can|could|would|will) you |please |i (?:want|need) you to )*"
    r"(?:(?:give|show|get|find|open|bring|pull)(?: up)?(?: me| us)?|i (?:want|need)|what are) (?:up )?"
    r"(?:the )?lyrics (?:of|to|for|from) (?:the song )?(?!an? |my |our )(?P<song>.{2,80}?)(?:,? please)?[.?!]*", re.I)


def lyrics_of(text: str) -> str:
    """The song, when the person only wants to see lyrics. Else nothing, and a model answers."""
    match = _LYRICS.fullmatch(" ".join(text.split()))
    return match["song"].strip(" \"\u201c\u201d") if match else ""
