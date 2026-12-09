"""Local assistant (Ollama). It answers questions on the project; it never calculates."""
from .agent import Assistant
from .ollama import DEFAULT_MODEL, Ollama, OllamaError

__all__ = ["DEFAULT_MODEL", "Assistant", "Ollama", "OllamaError"]
