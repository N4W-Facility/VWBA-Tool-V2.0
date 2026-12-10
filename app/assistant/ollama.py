"""Minimal client of the Ollama API (standard library only)."""
import json
import os
import shutil
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

# Own variable: OLLAMA_HOST is often 0.0.0.0 on the server side and cannot be used here
HOST = os.environ.get("VWBA_OLLAMA_HOST", "http://localhost:11434").rstrip("/")
DEFAULT_MODEL = os.environ.get("VWBA_OLLAMA_MODEL", "qwen3:4b")
# Sampling recommended by Qwen3 for thinking mode: a temperature near 0 makes it
# repeat itself. Facts are kept by the prompt, the tools and the figure check.
OPTIONS = {"num_ctx": 12288, "temperature": 0.6, "top_p": 0.95, "top_k": 20, "min_p": 0,
           "num_predict": 4096}
# qwen3:4b always reasons: with think=False the reasoning comes out as the answer
THINK = os.environ.get("VWBA_OLLAMA_THINK", "1") not in ("0", "false", "no", "off")
KEEP_ALIVE = "30m"
TIMEOUT = 300          # the first load of a model may take a while
START_WAIT = 60        # seconds the server may take to answer after being launched


def find_executable() -> Path | None:
    """ollama.exe on the PATH or where its installer puts it, or None."""
    found = shutil.which("ollama")
    if found:
        return Path(found)
    local = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Ollama" / "ollama.exe"
    return local if os.environ.get("LOCALAPPDATA") and local.is_file() else None


class OllamaError(Exception):
    """A message for the user."""


class Ollama:
    def __init__(self, host: str = HOST):
        self.host = host
        # Local server: never through the corporate proxy
        self._opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def _open(self, path: str, payload=None, timeout: float = TIMEOUT):
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            self.host + path, data, {"Content-Type": "application/json"})
        try:
            return self._opener.open(request, timeout=timeout)
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")[:300]
            raise OllamaError(f"Ollama answered {exc.code}: {detail}") from exc
        except (urllib.error.URLError, OSError) as exc:
            raise OllamaError("Ollama is not running on this computer") from exc

    def running(self) -> bool:
        try:
            with self._open("/api/version", timeout=2):
                return True
        except OllamaError:
            return False

    def start(self) -> bool:
        """Launch the local Ollama server without a window; it stays on after the app closes.

        False if the server is not on this computer or Ollama is not installed.
        """
        if urllib.parse.urlparse(self.host).hostname not in ("localhost", "127.0.0.1", "::1"):
            return False
        exe = find_executable()
        if exe is None:
            return False
        tray = exe.with_name("ollama app.exe")      # Windows app: tray icon and server
        command = [str(tray)] if tray.is_file() else [str(exe), "serve"]
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        try:
            subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL, creationflags=flags, close_fds=True)
        except OSError:
            return False
        return True

    def models(self) -> list[str]:
        """Installed models. Raises OllamaError if Ollama does not answer."""
        with self._open("/api/tags", timeout=4) as response:
            return sorted(m["name"] for m in json.load(response).get("models", []))

    def chat(self, model: str, messages: list, tools=None, on_text=None,
             think: bool | None = None, options: dict | None = None) -> dict:
        """One streamed answer. Returns {"content", "thinking", "tool_calls"}.

        The reasoning ("thinking") is kept apart: it is never shown as the answer.
        """
        payload = {"model": model, "messages": messages, "stream": True,
                   "think": THINK if think is None else think,
                   "keep_alive": KEEP_ALIVE, "options": {**OPTIONS, **(options or {})}}
        if tools:
            payload["tools"] = tools
        content, thinking, calls = [], [], []
        try:
            with self._open("/api/chat", payload) as response:
                for line in response:
                    chunk = json.loads(line)
                    if chunk.get("error"):
                        raise OllamaError(str(chunk["error"]))
                    message = chunk.get("message") or {}
                    calls += message.get("tool_calls") or []
                    thinking.append(message.get("thinking") or "")
                    if text := message.get("content"):
                        content.append(text)
                        if on_text:
                            on_text(text)
        except (OSError, ValueError) as exc:
            raise OllamaError(f"The answer was interrupted: {exc}") from exc
        return {"content": "".join(content), "thinking": "".join(thinking), "tool_calls": calls}
