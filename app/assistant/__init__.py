"""Local assistant (Ollama). It reads the project and, with approval, runs calculations."""
from .agent import Assistant
from .ollama import DEFAULT_MODEL, Ollama, OllamaError

__all__ = ["DEFAULT_MODEL", "Assistant", "Ollama", "OllamaError"]
