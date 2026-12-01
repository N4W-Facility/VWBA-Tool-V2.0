"""Minimal client of the Ollama API (standard library only)."""
import json
import os
import urllib.error
import urllib.request

# Own variable: OLLAMA_HOST is often 0.0.0.0 on the server side and cannot be used here
HOST = os.environ.get("VWBA_OLLAMA_HOST", "http://localhost:11434").rstrip("/")
DEFAULT_MODEL = os.environ.get("VWBA_OLLAMA_MODEL", "qwen3:4b")
OPTIONS = {"num_ctx": 8192, "temperature": 0.1, "num_predict": 900}
KEEP_ALIVE = "30m"
TIMEOUT = 300          # the first load of a model may take a while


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

    def models(self) -> list[str]:
        """Installed models. Raises OllamaError if Ollama does not answer."""
        with self._open("/api/tags", timeout=4) as response:
            return sorted(m["name"] for m in json.load(response).get("models", []))

    def chat(self, model: str, messages: list, tools=None, on_text=None) -> dict:
        """One streamed answer. Returns {"content": str, "tool_calls": list}."""
        payload = {"model": model, "messages": messages, "stream": True, "think": False,
                   "keep_alive": KEEP_ALIVE, "options": OPTIONS}
        if tools:
            payload["tools"] = tools
        content, calls = [], []
        try:
            with self._open("/api/chat", payload) as response:
                for line in response:
                    chunk = json.loads(line)
                    if chunk.get("error"):
                        raise OllamaError(str(chunk["error"]))
                    message = chunk.get("message") or {}
                    calls += message.get("tool_calls") or []
                    if text := message.get("content"):
                        content.append(text)
                        if on_text:
                            on_text(text)
        except (OSError, ValueError) as exc:
            raise OllamaError(f"The answer was interrupted: {exc}") from exc
        return {"content": "".join(content), "tool_calls": calls}
