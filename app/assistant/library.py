"""Reference documents the assistant may read (config/knowledge/*.md).

- vwba/A-*.md   appendices of the VWBA guide (one method each).
- tool/*.md     how the global database and the default parameters were built
                (DataBase.xlsx).

The model never receives a whole document: read() returns the sections that
share the most words with the question, so the answer stays inside the text.
"""
import functools
import math
import re

from ..core.paths import BASE

FOLDER = BASE / "config" / "knowledge"
MAX_CHARS = 4500            # what one tool result may bring back
TOOL_TOPICS = {
    "database": "layers of the global database and their data sources",
    "landcover": "curve number and canopy storage of each land cover",
    "soil": "saturated water content, conductivity, bulk density and organic carbon of each soil",
    "parameters": "how the default values of the methods were chosen, with sources",
}
_STOP = frozenset({
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "does", "for", "from", "has",
    "have", "how", "in", "is", "it", "its", "of", "on", "or", "that", "the", "this", "to",
    "was", "were", "what", "when", "where", "which", "why", "with", "without", "you", "your"})


def _words(text: str) -> list[str]:
    return [w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in _STOP and len(w) > 1]


def topic_key(text: str) -> str:
    """'A-01', 'a1', 'Appendix A-1' -> 'A-1'; tool topics as they are."""
    text = str(text).strip()
    if match := re.search(r"\ba\s*-?\s*0*(\d+)\b", text, re.IGNORECASE):
        return f"A-{int(match.group(1))}"
    return text.lower()


@functools.cache
def documents() -> dict[str, dict]:
    """{topic: {"title", "sections": [(heading, text)]}}."""
    docs = {}
    for path in sorted(FOLDER.glob("*/*.md")):
        lines = path.read_text(encoding="utf-8").splitlines()
        title = lines[0].lstrip("# ").strip() if lines else path.stem
        sections, heading, body = [], "Introduction", []
        for line in lines[1:]:
            if line.startswith(("## ", "### ")):
                if "".join(body).strip():
                    sections.append((heading, "\n".join(body).strip()))
                heading, body = line.lstrip("# ").strip(), []
            else:
                body.append(line)
        if "".join(body).strip():
            sections.append((heading, "\n".join(body).strip()))
        docs[topic_key(path.stem) if path.parent.name == "vwba" else path.stem] = {
            "title": title, "sections": sections}
    return docs


def index() -> str:
    """One line per document, for the fixed knowledge of the model."""
    lines = []
    for key, doc in documents().items():
        about = TOOL_TOPICS.get(key, "")
        lines.append(f"- {key}: {doc['title']}" + (f" ({about})" if about else ""))
    return "\n".join(lines)


def read(topic: str = "", about: str = "", max_chars: int = MAX_CHARS) -> dict:
    """The sections closest to `about`: of one document, or of all if topic is empty."""
    key = topic_key(topic) if str(topic).strip() else ""
    if key and key not in documents():
        return {"error": f"Unknown document. Use one of: {', '.join(documents())}"}
    pool = [(k, h, t) for k, doc in documents().items() if not key or k == key
            for h, t in doc["sections"]]
    order = list(range(len(pool)))
    if words := set(_words(about)):
        # Words found in most sections say little about which one to read
        df = {w: sum(w in set(_words(h + " " + t)) for _, h, t in pool) for w in words}
        weight = {w: math.log((len(pool) + 1) / (n + 0.5)) for w, n in df.items()}

        def score(i):
            _, heading, text = pool[i]
            found, title = _words(heading + " " + text), set(_words(heading))
            return sum(weight[w] * (min(found.count(w), 3) + 3 * (w in title)) for w in words)

        order.sort(key=lambda i: -score(i))
        if not key:
            order = order[:3]
    chosen, size = [], 0
    for i in order:
        text = pool[i][2]
        if size and size + len(text) > max_chars:
            continue
        chosen.append(i)
        size += len(text)
        if size > max_chars * 0.6:
            break
    result = {"sections": [{"document": f"{pool[i][0]}: {documents()[pool[i][0]]['title']}",
                            "title": pool[i][1], "text": pool[i][2][:max_chars]}
                           for i in sorted(chosen)]}
    if key:
        result["other_sections"] = [h for i, (_, h, _) in enumerate(pool) if i not in chosen]
    return result


def excerpt(topic: str, about: str, max_chars: int) -> str:
    """A document as text: whole if it fits in max_chars, else its sections closest to `about`."""
    doc = documents()[topic_key(topic)]
    sections = doc["sections"]
    if sum(len(h) + len(t) + 5 for h, t in sections) > max_chars:
        sections = [(s["title"], s["text"]) for s in read(topic, about, max_chars)["sections"]]
    return f"[{topic_key(topic)}: {doc['title']}]\n" + "\n".join(
        f"## {h}\n{t}" for h, t in sections)
