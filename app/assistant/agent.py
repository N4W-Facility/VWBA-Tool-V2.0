"""Conversation with the local model: context, tools, approval and figure check.

The host (app/web/api.py) gives the data and runs the calculations:
    host.model()                     name of the model
    host.context(screen)             text with the project data
    host.activity_names()            {key: "tab name (block)"} of the activities
    host.indicator(activity)         dict with method, inputs and outputs
    host.proposal(activity, area)    sentence describing a calculation (or raises)
    host.calculate_for_assistant(activity, area)   dict with the new results

Events for the screen are read with events().
"""
import json
import re
import threading
import unicodedata
import uuid

from . import library
from .knowledge import knowledge, named_activity
from .ollama import Ollama, OllamaError

MAX_TOOL_CALLS = 5
HISTORY = 8              # past messages sent again
APPROVAL_TIMEOUT = 600

SYSTEM = """You are the assistant inside a desktop app for Volumetric Water Benefit \
Accounting (VWBA), working on the project that is open. You help the user understand \
the methods of the app, the data it used and the results of this project.

SCOPE
- Answer only about this app, its methods (appendices of the VWBA guide), its global \
database and default parameters, and the data and results of the open project.
- Anything else (other subjects, general knowledge, news, other places or projects, \
programming): say in one sentence that you only help with this project and the app, \
and suggest one question you can answer.

WHERE FACTS COME FROM (nothing else)
- KNOWLEDGE and PROJECT DATA below, and the results of your tools:
  get_indicator: method, inputs and results of one activity.
  read_guide: text of the VWBA appendices and of the documents on the database and \
the default parameters. Use it to explain a method, an assumption, a limit, a default \
value or a data source.
  analyze_results: rankings, values per hectare, percent of the largest and \
with/without-project changes, already computed by the app.
  run_calculation: calculates; the app asks the user to approve it, so do not ask \
for confirmation yourself.
- If a fact is not there, say so and say where the user can get it (which tab, or \
that it is not calculated yet). Never fill a gap with your general knowledge.

HOW TO ANSWER
- First decide what is asked and which facts you need; call the tools you need \
before answering.
- Interpret, do not only repeat: explain what drives a result according to the \
method, why the project changes it, and the limits of the method.
- Copy figures exactly as written, with their unit. Never compute, convert, round or \
estimate numbers: for comparisons use analyze_results.
- Never add indicators together, even if asked: each one measures a different \
benefit. The only total is the report metric given in PROJECT DATA.
- Write the names of indicators, tabs and documents exactly as given (in English), \
even when answering in another language. Say briefly where each fact comes from \
(tab, appendix or document).
- Be brief: at most 8 sentences or a short list. No formulas or equations (the tab \
shows them). No tables."""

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
        self._approvals: dict[str, list] = {}
        self._generation = 0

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

    def approve(self, approval_id: str, accepted: bool) -> None:
        waiting = self._approvals.get(approval_id)
        if waiting:
            waiting[1] = bool(accepted)
            waiting[0].set()

    def reset(self) -> None:
        """Forget the conversation (another project was opened)."""
        self._generation += 1
        self.history.clear()
        for waiting in list(self._approvals.values()):
            waiting[0].set()
        self.events()

    # -- worker side -------------------------------------------------------

    def _emit(self, kind: str, **data) -> None:
        with self._lock:
            self._events.append({"type": kind, **data})

    def tools(self) -> list[dict]:
        names = self.host.activity_names()
        activity = {"type": "string", "enum": list(names),
                    "description": "Activity key. " + "; ".join(
                        f"{key} = {name}" for key, name in names.items())}

        def tool(name, description, properties, required):
            return {"type": "function", "function": {
                "name": name, "description": description,
                "parameters": {"type": "object", "properties": properties, "required": required}}}

        topics = ", ".join(library.documents())
        return [
            tool("get_indicator", "Method, current input values and results of an activity.",
                 {"activity": activity}, ["activity"]),
            tool("read_guide",
                 "Read the reference documents: the VWBA appendices (A-1 ... A-15) and the "
                 "documents on the global database and the default parameters. Returns the "
                 "sections closest to 'about'.",
                 {"topic": {"type": "string",
                            "description": f"Document: {topics}. Empty to search all of them."},
                  "about": {"type": "string",
                            "description": "What to look for, in English, e.g. 'root zone depth "
                                           "default value' or 'limits of the method'."}},
                 ["about"]),
            tool("analyze_results",
                 "Compare the calculated results of the project: ranking, value per hectare "
                 "of the portfolio, percent of the largest result and the change of the "
                 "inputs without and with the project. All figures are already computed.",
                 {}, []),
            tool("run_calculation",
                 "Calculate an activity. For agriculture or conservation, area_ha changes "
                 "the portfolio area. Needs the approval of the user.",
                 {"activity": activity,
                  "area_ha": {"type": "number", "description": "Portfolio area in hectares"}},
                 ["activity"]),
        ]

    def answer_now(self, text: str, screen: str = "") -> None:
        """Answer one message (blocking). ask() runs it in a thread."""
        generation = self._generation
        self.busy = True
        try:
            context, fixed = self.host.context(screen), f"{SYSTEM}\n\nKNOWLEDGE\n{knowledge()}"
            sources = [fixed, context, text]
            reminder = ["Use only the facts given. Do not add indicators or compute numbers."]
            # The activity the question is about is given in full, so it cannot be confused
            focus = named_activity(text) or screen.partition("/")[2]
            if focus in self.host.activity_names():
                detail = json.dumps(self.host.indicator(focus), ensure_ascii=False)[:3000]
                context = f"{context}\n\nACTIVITY IN QUESTION: {focus}\n{detail}"
                sources.append(detail)
                reminder.append(f"Unless the user names another activity, the question is "
                                f"about {focus}: answer about it.")
            hints = tool_hints(text)
            reminder += hints.values()
            # Last and in its own language: it is what a small model obeys best
            reminder.append(_ANSWER_IN[language_of(text)])
            # Fixed text first and changing data last, so Ollama reuses its cache
            messages = [{"role": "system", "content": fixed}, *self.history[-HISTORY:],
                        {"role": "system",
                         "content": f"PROJECT DATA\n{context}\n\n{' '.join(reminder)}"},
                        {"role": "user", "content": text}]
            reply, calls_made, retried = "", 0, False
            while True:
                tools = self.tools() if calls_made < MAX_TOOL_CALLS else None
                if tools and hints and not calls_made:
                    # First turn: only the tool the question needs, so it cannot be skipped
                    tools = [t for t in tools if t["function"]["name"] in hints]
                message = self.client.chat(self.host.model(), messages, tools,
                                           lambda t: self._emit("text", text=t))
                if generation != self._generation:
                    return
                reply += message["content"]
                if not message["tool_calls"] or tools is None:
                    if reply.strip() or retried:
                        break
                    # The reasoning used all the tokens: one more turn, straight to the answer
                    retried = True
                    messages.append({"role": "system", "content": "Answer now, briefly, with "
                                     "the facts you already have. Do not call tools."})
                    calls_made = MAX_TOOL_CALLS
                    continue
                # The reasoning goes back with the call, as Ollama asks for thinking models
                messages.append({"role": "assistant", "content": message["content"],
                                 "thinking": message.get("thinking", ""),
                                 "tool_calls": message["tool_calls"]})
                for call in message["tool_calls"]:
                    calls_made += 1
                    function = call.get("function", {})
                    name = function.get("name", "")
                    result = self._run_tool(name, function.get("arguments") or {})
                    content = json.dumps(result, ensure_ascii=False)[:6000]
                    sources.append(content)
                    messages.append({"role": "tool", "tool_name": name, "content": content})
                if generation != self._generation:
                    return
            if not reply.strip():
                self._emit("text", text="I could not answer that. Try asking in another way.")
            unknown = unverified_figures(reply, "\n".join(sources))
            if unknown:
                self._emit("warning", text="Check these figures, they are not in the project "
                                           f"data: {', '.join(unknown)}")
            self.history += [{"role": "user", "content": text},
                             {"role": "assistant", "content": reply}]
        except OllamaError as exc:
            self._emit("error", text=str(exc))
        except Exception as exc:  # noqa: BLE001  (the conversation must never stay blocked)
            self._emit("error", text=f"The assistant failed: {exc}")
        finally:
            self.busy = False
            self._emit("done")

    def _run_tool(self, name: str, args: dict) -> dict:
        if name == "read_guide":
            result = library.read(str(args.get("topic") or ""), str(args.get("about") or ""))
            if "sections" in result:
                titles = sorted({s["document"].partition(":")[0] for s in result["sections"]})
                self._emit("tool", text=f"Read {', '.join(titles) or 'the guide'}")
            return result
        if name == "analyze_results":
            try:
                result = self.host.analysis()
            except Exception as exc:  # noqa: BLE001  (returned to the model, never fatal)
                return {"error": str(exc)}
            self._emit("tool", text="Compared the results")
            return result
        activity = str(args.get("activity", ""))
        if activity not in self.host.activity_names():
            return {"error": f"Unknown activity. Use one of: {', '.join(self.host.activity_names())}"}
        try:
            if name == "get_indicator":
                self._emit("tool", text=f"Read {activity}")
                return self.host.indicator(activity)
            if name == "run_calculation":
                area = args.get("area_ha")
                area = None if area in (None, "") else float(area)
                if not self._ask_approval(self.host.proposal(activity, area)):
                    return {"error": "The user did not approve it. Nothing changed."}
                result = self.host.calculate_for_assistant(activity, area)
                self._emit("tool", text=f"Calculated {activity}")
                self._emit("refresh")
                return result
        except Exception as exc:  # noqa: BLE001  (returned to the model, never fatal)
            self._emit("tool", text=f"{name} failed: {exc}")
            return {"error": str(exc)}
        return {"error": f"Unknown tool: {name}"}

    def _ask_approval(self, text: str) -> bool:
        approval_id = uuid.uuid4().hex[:8]
        waiting = [threading.Event(), False]
        self._approvals[approval_id] = waiting
        self._emit("approval", id=approval_id, text=text)
        waiting[0].wait(APPROVAL_TIMEOUT)
        self._approvals.pop(approval_id, None)
        return waiting[1]


# Questions that need a tool: a small model obeys an order next to the question better
# than a general rule. Words in English, Spanish and Portuguese, without accents.
_NEEDS_GUIDE = re.compile(
    r"\b(why|por ?que|source|fuente|fonte|de donde|origen|origin|default|por defecto|padrao|"
    r"chosen|elig|escolh|limit|assum|supuesto|pressupost|reference|referencia|guide|guia|"
    r"apendice|appendix|anexo|literatur|estudio|study|autor|author)")
_NEEDS_ANALYSIS = re.compile(
    r"\b(compar|mayor|menor|largest|smallest|biggest|maior|rank|por hectarea|per hectare|"
    r"por ha\b|per ha\b|cuanto cambia|how much .*chang|cambi|change|mudanc|diferencia|"
    r"difference|diferenca|mas beneficio|more benefit|mejor|best|melhor)")


def tool_hints(text: str) -> dict[str, str]:
    """{tool: order} for the questions that need a tool first."""
    plain = unicodedata.normalize("NFKD", text.lower()).encode("ascii", "ignore").decode()
    hints = {}
    if _NEEDS_GUIDE.search(plain):
        hints["read_guide"] = ("Call read_guide first, with 'about' in English: reasons, "
                               "sources, default values and limits are only in the "
                               "reference documents.")
    if _NEEDS_ANALYSIS.search(plain):
        hints["analyze_results"] = ("Call analyze_results first and copy its figures: never "
                                    "compare or compute numbers yourself.")
    return hints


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


def unverified_figures(answer: str, sources: str) -> list[str]:
    """Numbers of the answer that are not (rounded) numbers of the sources.

    Small whole numbers and years are not checked.
    """
    sources = re.sub(r"(?<![\w.,])\.(\d)", r"0.\1", sources)      # ".5 degree"
    known = [value for token in _NUMBER.findall(sources) for value, _ in _readings(token)]
    unknown = []
    for token in _NUMBER.findall(answer):
        readings = _readings(token)
        if not readings or any(d == 0 and (v < 100 or 1900 <= v <= 2100) for v, d in readings):
            continue
        if not any(abs(value - other) <= 0.5 * 10 ** -decimals + 1e-9
                   for value, decimals in readings for other in known):
            unknown.append(token)
    return list(dict.fromkeys(unknown))
