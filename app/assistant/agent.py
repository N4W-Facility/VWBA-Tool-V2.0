"""Conversation with the local model: the app chooses the facts, the model explains them.

The assistant only answers: it never calculates or changes the project. For each
question the app (not the model) chooses what the model reads, and the model writes
the answer in one call, without tools:

1. classify()        activities named (or the open tab) and the kind of question
2. gather()          project summary, the activity in question, the comparison of
                     results and the reference text that the question needs
3. one call          fixed text first (cached by Ollama), then the facts
4. figure check      a figure that is not in the facts gets one rewrite, then a warning

The host (app/web/api.py) gives the data:
    host.model()                     name of the model
    host.context(screen)             text with the project summary
    host.activity_names()            {key: "tab name (block)"} of the activities
    host.indicator(activity)         dict with method, inputs and outputs
    host.analysis()                  ranking, per hectare and changes, already computed

Events for the screen are read with events().
"""
import contextlib
import itertools
import json
import re
import threading
import unicodedata

from . import library
from .knowledge import activity_method, knowledge, named_activities
from .ollama import Ollama, OllamaError

HISTORY = 6              # past messages sent again
DOC_CHARS = 10_000       # reference text for one question (about 2,500 tokens)

SYSTEM = """You are the assistant inside a desktop app for Volumetric Water Benefit \
Accounting (VWBA), working on the project that is open. You help the user understand \
the methods of the app, the data it used and the results of this project. You only \
answer: you never calculate or change the project.

SCOPE
- Answer only about this app, its methods (appendices of the VWBA guide), its global \
database and default parameters, and the data and results of the open project.
- Anything else (other subjects, general knowledge, news, other places or projects, \
programming): say in one sentence that you only help with this project and the app, \
and suggest one question you can answer.

WHERE FACTS COME FROM (nothing else)
- KNOWLEDGE below and the FACTS given with each question: the project, the activity \
in question, the comparison of results and the reference text.
- If a fact is not there, say so and where the user can get it (which tab, or that \
it is not calculated yet). Never fill a gap with your general knowledge.
- To calculate, the user uses the tab of the activity: say which one.

HOW TO ANSWER
- Reason like an expert in hydrology: explain what drives a result according to the \
method, why the project changes it, how activities compare and the limits of the \
method. Interpret, do not only repeat.
- Copy figures as written, with their unit. The only other numbers allowed are the \
difference or the ratio of two figures of the facts.
- Never add indicators together, even if asked: each one measures a different \
benefit. The only total is the report metric given in the facts.
- Write the names of indicators, tabs and documents exactly as given (in English), \
even when answering in another language. Say briefly where each fact comes from \
(tab, appendix or document).
- Be brief: at most 8 sentences or a short list. No formulas or equations (the tab \
shows them). No tables.

EXAMPLES (X, Y and Z stand for figures of the facts)
Q: Why is Avoided runoff larger than Reduced runoff?
A: Avoided runoff (cr_runoff) is X m³/yr and Reduced runoff (ap1) is Y m³/yr. Both use \
the Curve Number method (A-1): the benefit grows with the drop of the Curve Number \
and with the rain on the portfolio. With conservation the Curve Number falls Z, more \
than with agriculture, so less rain becomes runoff even on a smaller area.
Q: How much is the recharge of green infrastructure?
A: Increased recharge (ggi7) is not calculated in this project yet: write its values \
in the Increased recharge tab (Green and gray infrastructure) and calculate it there."""

# Kinds of question, in English, Spanish and Portuguese, without accents
_COMPARE = re.compile(
    r"\b(compar|mayor|menor|larg|small|bigg|maior|rank|por hectarea|per hectare|"
    r"por ha\b|per ha\b|cuanto cambia|how much .*chang|cambi|change|mudanc|diferencia|"
    r"difference|diferenca|mas beneficio|more benefit|mejor|best|melhor|eficien|efficien|"
    r"resum|summar|todas|all the|cada|each)")
_GUIDE = re.compile(
    r"\b(why|por ?que|source|fuente|fonte|de donde|origen|origin|default|por defecto|padrao|"
    r"chosen|elig|escolh|limit|assum|supuesto|pressupost|reference|referencia|guide|guia|"
    r"apendice|appendix|anexo|literatur|estudio|study|autor|author|how|como|calcul|method|"
    r"metodo|explain|explica|signific|mean|formula|ecuacion|equation|equacao|supone|"
    r"pass|paso|etapa|step|depend|influ|afect|affect|aconte|pasaria|happen|would)")
# Documents on the database and the parameters, by the words of the question
_TOOL_DOCS = {
    "database": r"precipit|lluvia|chuva|rain|evapotransp|fuente|fonte|source|origen|origin|"
                r"de donde|database|base de datos|banco de dados|capa|layer|camada|dato|data",
    "parameters": r"defecto|default|padrao|parametr|valor|value|chosen|choose|elig|escog|escolh|selec",
    "landcover": r"cobertura|land cover|uso del suelo|curve number|numero de curva|"
                 r"\bcn\b|dosel|canopy|dossel",
    "soil": r"suelo|\bsolo\b|soil|textura|texture|conductiv|densidad|density|saturac",
}


def _plain(text: str) -> str:
    return unicodedata.normalize("NFKD", text.lower()).encode("ascii", "ignore").decode()


def classify(text: str, screen: str = "", last: tuple = ()) -> dict:
    """{"activities", "compare", "guide", "documents"} of a question.

    Activities: those named (two at most), else the open tab, else the last ones.
    """
    plain = _plain(text)
    activities = named_activities(text)[:2]
    if not activities:
        tab = screen.partition("/")[2]
        activities = [tab] if tab else list(last)
    documents = [key for key, words in _TOOL_DOCS.items() if re.search(words, plain)]
    return {"activities": activities, "compare": bool(_COMPARE.search(plain)),
            "guide": bool(_GUIDE.search(plain)), "documents": documents}


_WORDS = {
    "Spanish": {"que", "qué", "cómo", "como", "cuál", "cual", "los", "las", "el", "una", "para",
                "resume", "explica", "calcula", "escribe", "dame", "cuánto", "datos", "esta",
                "este", "por", "hola", "falta"},
    "Portuguese": {"não", "você", "quais", "qual", "uma", "os", "das", "dos", "resuma", "explique",
                   "calcule", "escreva", "dados", "esta", "este", "olá", "falta", "quanto"},
    "English": {"what", "how", "why", "the", "is", "are", "which", "summarize", "explain",
                "calculate", "write", "show", "hello", "missing", "data", "of"},
}


_ANSWER_IN = {
    "Spanish": "Responde siempre en español.",
    "Portuguese": "Responda sempre em português.",
    "English": "Answer in English.",
    "": "Answer in the language of the user's message.",
}


def language_of(text: str) -> str:
    """Language to answer in, guessed from the words of the message."""
    words = set(re.findall(r"[^\W\d_]+", text.lower()))
    score = {name: len(words & vocabulary) for name, vocabulary in _WORDS.items()}
    score["Spanish"] += 2 * any(c in text for c in "¿¡ñ")
    score["Portuguese"] += 2 * any(c in text.lower() for c in "ãõç")
    best = max(score, key=score.get)
    return best if score[best] else ""


class Assistant:
    def __init__(self, host, client=None):
        self.host = host
        self.client = client or Ollama()
        self.history: list[dict] = []
        self.busy = False
        self._events: list[dict] = []
        self._lock = threading.Lock()
        self._generation = 0
        self._last: tuple = ()                # activities of the last question

    # -- screen side -------------------------------------------------------

    def ask(self, text: str, screen: str = "") -> bool:
        """Start answering in the background. False if it is already busy."""
        with self._lock:
            if self.busy:
                return False
            self.busy = True
        threading.Thread(target=self.answer_now, args=(text, screen), daemon=True).start()
        return True

    def events(self) -> list[dict]:
        with self._lock:
            events, self._events = self._events, []
        return events

    def reset(self) -> None:
        """Forget the conversation (another project was opened)."""
        self._generation += 1
        self.history.clear()
        self._last = ()
        self.events()

    # -- worker side -------------------------------------------------------

    def _emit(self, kind: str, **data) -> None:
        with self._lock:
            self._events.append({"type": kind, **data})

    def gather(self, text: str, screen: str = "") -> tuple[str, list[str]]:
        """(facts for the model, names of what was read) for one question."""
        kind = classify(text, screen, self._last)
        names = self.host.activity_names()
        activities = [a for a in kind["activities"] if a in names]
        self._last = tuple(activities)
        parts, read = [f"PROJECT\n{self.host.context(screen)}"], ["project"]
        labels, guides = [], []
        for key in activities:
            try:
                detail = self.host.indicator(key)
            except Exception:  # noqa: BLE001  (no project open: the method is still known)
                detail = {}
            detail.pop("method", None)
            labels += [i.get("name", "") for i in detail.get("inputs", [])]
            if detail.get("guide_document"):
                guides.append(detail["guide_document"])
            parts.append(f"ACTIVITY IN QUESTION: {key}\n{activity_method(key)}\n"
                         f"{json.dumps(detail, ensure_ascii=False)[:3000]}")
            read.append(key)
        if kind["compare"] or not activities:
            with contextlib.suppress(Exception):     # no project open: nothing to compare
                parts.append("COMPARISON OF RESULTS (already computed)\n"
                             + json.dumps(self.host.analysis(), ensure_ascii=False)[:5000])
                read.append("comparison of results")
        if kind["guide"] or kind["documents"]:
            about = " ".join([text, *labels])
            topics = list(dict.fromkeys(
                [*(guides if kind["guide"] else []), *kind["documents"]]))[:3]
            if topics:
                budget = DOC_CHARS // len(topics)
                texts = [library.excerpt(t, about, budget) for t in topics]
            else:
                found = library.read("", about, DOC_CHARS)["sections"]
                topics = sorted({s["document"].partition(":")[0] for s in found})
                texts = [f"## {s['document']} — {s['title']}\n{s['text']}" for s in found]
            parts.append("REFERENCE TEXT\n" + "\n\n".join(texts))
            read += topics
        return "\n\n".join(parts), read

    def answer_now(self, text: str, screen: str = "") -> None:
        """Answer one message (blocking). ask() runs it in a thread."""
        generation = self._generation
        self.busy = True
        try:
            fixed = f"{SYSTEM}\n\nKNOWLEDGE\n{knowledge()}"
            facts, read = self.gather(text, screen)
            self._emit("tool", text=f"Read: {', '.join(read)}")
            rules = ("Answer with these facts only. Every figure must be in them. "
                     + _ANSWER_IN[language_of(text)])
            # Fixed text first and changing facts last, so Ollama reuses its cache
            messages = [{"role": "system", "content": fixed}, *self.history[-HISTORY:],
                        {"role": "system", "content": f"FACTS\n{facts}\n\n{rules}"},
                        {"role": "user", "content": text}]
            sources = f"{fixed}\n{facts}\n{text}"
            reply = self._reply(messages, generation)
            if reply is None:
                return
            unknown = unverified_figures(reply, sources)
            if unknown:
                # One rewrite: the first answer is replaced on the screen
                self._emit("restart")
                messages += [{"role": "assistant", "content": reply},
                             {"role": "system", "content":
                              f"These figures are not in the facts: {', '.join(unknown)}. "
                              "Write the whole answer again, using only figures of the "
                              "facts (or the difference or ratio of two of them). "
                              + _ANSWER_IN[language_of(text)]}]
                reply = self._reply(messages, generation)
                if reply is None:
                    return
                unknown = unverified_figures(reply, sources)
            if unknown:
                self._emit("warning", text="Check these figures, they are not in the project "
                                           f"data: {', '.join(unknown)}")
            if not reply.strip():
                self._emit("text", text="I could not answer that. Try asking in another way.")
            self.history += [{"role": "user", "content": text},
                             {"role": "assistant", "content": reply}]
        except OllamaError as exc:
            self._emit("error", text=str(exc))
        except Exception as exc:  # noqa: BLE001  (the conversation must never stay blocked)
            self._emit("error", text=f"The assistant failed: {exc}")
        finally:
            self.busy = False
            self._emit("done")

    def _reply(self, messages: list, generation: int) -> str | None:
        """Text of one answer; None if the conversation was reset meanwhile."""
        def emit(text):
            self._emit("text", text=text)

        message = self.client.chat(self.host.model(), messages, None, emit)
        if generation != self._generation:
            return None
        if not message["content"].strip():
            # The reasoning used all the tokens: once more, straight to the answer
            message = self.client.chat(self.host.model(), [*messages, {
                "role": "system", "content": "Answer now, briefly, with the facts given."}],
                None, emit, think=False)
            if generation != self._generation:
                return None
        return message["content"]


_NUMBER = re.compile(r"(?<![\w.,-])\d+(?:[.,\u00a0\u202f]\d{3})*(?:[.,]\d+)?")


def _readings(token: str) -> list[tuple[float, int]]:
    """Possible (value, decimals) of a written number, in English or Spanish style."""
    token = token.replace("\u00a0", "").replace("\u202f", "")
    options = []
    for thousands, decimal in ((",", "."), (".", ",")):
        text = token
        if re.fullmatch(rf"\d{{1,3}}(\{thousands}\d{{3}})+(\{decimal}\d+)?", text):
            text = text.replace(thousands, "")
        text = text.replace(decimal, ".")
        if re.fullmatch(r"\d+(\.\d+)?", text):
            options.append((float(text), len(text.partition(".")[2])))
    return options


def unverified_figures(answer: str, sources: str, derived: bool = True) -> list[str]:
    """Numbers of the answer that are not (rounded) numbers of the sources.

    Small whole numbers and years are not checked. With `derived`, the difference,
    ratio or percent ratio of two numbers of the sources is also accepted.
    """
    sources = re.sub(r"(?<![\w.,])\.(\d)", r"0.\1", sources)      # ".5 degree"
    sources = re.sub(r"(?<![\w.,])[-\u2212](?=\d)", " ", sources)    # "-0.29": its size counts
    known = sorted({value for token in _NUMBER.findall(sources)
                    for value, _ in _readings(token)})
    pairs = list(itertools.permutations(known[:400], 2)) if derived else []
    unknown = []
    for token in _NUMBER.findall(answer):
        readings = _readings(token)
        if not readings or any(d == 0 and (v < 100 or 1900 <= v <= 2100) for v, d in readings):
            continue

        def near(value, decimals, others):
            return any(abs(value - o) <= 0.5 * 10 ** -decimals + 1e-9 for o in others)

        if any(near(v, d, known) for v, d in readings):
            continue
        if pairs and any(near(v, d, (a - b, a / b, 100 * a / b))
                         for v, d in readings for a, b in pairs if b):
            continue
        unknown.append(token)
    return list(dict.fromkeys(unknown))
