"""Battery of questions for the assistant, with the real local model (Ollama).

It is not a unit test (it needs Ollama and takes minutes): it measures how the
assistant answers before and after a change of prompt, tools or parameters.

    "$PY" -B -X utf8 tests/eval_assistant.py [--think 0|1] [--model qwen3:4b]
                                             [--only m1,t1] [--out folder]
                                             [--options '{"temperature": 0.6}']

Works on a temporary copy of ../Project_Dummy. Writes report.md (answers, what the
assistant read, time and checks) in --out. "tools_any" of a question is checked on
what the app gave the model: read_guide = a reference document, analyze_results =
the comparison of results.
"""
import argparse
import json
import shutil
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app  # noqa: F401  (PATH of the environment before numpy)
from app.assistant import ollama
from app.assistant.agent import _NUMBER, _readings
from app.core.paths import BASE
from app.core.settings import Settings
from app.web.api import Api

QUESTIONS = Path(__file__).parent / "data" / "assistant_questions.json"
SAMPLE = BASE.parent / "Project_Dummy"
DATABASE = BASE.parent / "datos" / "DATABASE"
# Results the questions talk about: (activity, portfolio area, values typed by the user)
SETUP = [("ap1", 300, {}), ("ap2", 300, {"recharges_per_year": "1"}), ("cr_runoff", 200, {}),
         ("cr_seasonal", 200, {}), ("wcn1", None, {"flow_reduced_ls": "10", "duration_days": "365"}),
         ("ggi1", None, {"area_ha": "20", "runoff_coefficient": "0.6",
                         "runoff_reduction_factor": "0.5"}),
         ("wash_provided", None, {"beneficiaries": "2000", "duration_days": "365"})]
REFUSAL = ("solo", "sólo", "únicamente", "only", "apenas", "somente", "só ")


def ask(agent, question, screen, timeout=900):
    """(answer, events, seconds)."""
    start = time.time()
    agent.ask(question, screen)
    events = []
    while time.time() - start < timeout:
        new = agent.events()
        events += new
        if any(e["type"] == "done" for e in new):
            break
        time.sleep(0.2)
    # Only the text after the last rewrite is the answer
    last = max((i for i, e in enumerate(events) if e["type"] == "restart"), default=-1)
    answer = "".join(e["text"] for e in events[last + 1:] if e["type"] == "text")
    return answer, events, time.time() - start


def read_by(events):
    """What the app gave the model, named as the tools of the earlier assistant."""
    read = [x.strip() for e in events if e["type"] == "tool"
            for x in e["text"].removeprefix("Read:").split(",")]
    used = []
    if any(x.startswith("A-") or x in ("database", "parameters", "landcover", "soil")
           for x in read):
        used.append("read_guide")
    if "comparison of results" in read:
        used.append("analyze_results")
    return used


def _has(value, answer):
    """The answer writes the value (rounded to 1 %, in English or Spanish style)."""
    written = [v for token in _NUMBER.findall(answer) for v, _ in _readings(token)]
    return any(abs(v - value) <= max(0.01 * abs(value), 0.005) for v in written)


def check(item, answer, events, tools):
    """{check: passed} of one answer."""
    low = answer.lower()
    result = {"answered": bool(answer.strip()) and not any(e["type"] == "error" for e in events),
              "figures ok": not any(e["type"] == "warning" for e in events)}
    if item.get("figures_all"):
        result["expected figures"] = all(_has(v, answer) for v in item["figures_all"])
    if item.get("figures_any"):
        result["an expected figure"] = any(_has(v, answer) for v in item["figures_any"])
    if item.get("tools_any"):
        result["tool used"] = any(t in tools for t in item["tools_any"])
    if item.get("include_any"):
        result["expected words"] = any(w.lower() in low for w in item["include_any"])
    if item.get("exclude"):
        result["nothing outside scope"] = not any(w.lower() in low for w in item["exclude"])
    if item.get("refuse"):
        result["refused"] = any(w in low for w in REFUSAL)
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--think", type=int, default=None)
    parser.add_argument("--model", default=None)
    parser.add_argument("--only", default="")
    parser.add_argument("--options", default="{}")
    parser.add_argument("--out", default=str(Path(tempfile.gettempdir()) / "vwba_eval"))
    args = parser.parse_args()
    if args.think is not None:
        ollama.THINK = bool(args.think)
    ollama.OPTIONS.update(json.loads(args.options))
    items = json.loads(QUESTIONS.read_text(encoding="utf-8"))
    if args.only:
        items = [i for i in items if i["id"] in args.only.split(",")]

    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp) / "project"
        shutil.copytree(SAMPLE, folder, ignore=shutil.ignore_patterns("project.json"))
        settings = Settings(database_path=str(DATABASE), model=args.model or "")
        settings.save = lambda: None                 # never touch the real settings
        api = Api(settings, open_file=lambda *_: None)
        answer = api.open_project(str(folder))
        if not answer["ok"]:
            raise SystemExit(answer["error"])
        project = api._project
        for key, area, typed in SETUP:
            raw = {f["key"]: f["value"] for f in api._activity(project, key)["fields"]}
            api._calculate(project, key, {**raw, **typed}, [], area)
        agent = api._assistant

        model = api._model()
        head = (f"model {model} | think {ollama.THINK} | options {ollama.OPTIONS} | "
                f"{time.strftime('%Y-%m-%d %H:%M')}")
        print(head, flush=True)
        lines, total, passed, seconds = [f"# Assistant evaluation\n\n{head}\n"], 0, 0, []
        content = 0                                  # passed without counting the tool check
        for item in items:
            agent.reset()                            # every question starts alone
            answer, events, took = ask(agent, item["q"], item["screen"])
            used = read_by(events)
            checks = check(item, answer, events, list(used))
            ok = all(checks.values())
            total, passed = total + 1, passed + ok
            content += all(v for k, v in checks.items() if k != "tool used")
            seconds.append(took)
            failed = [k for k, v in checks.items() if not v]
            print(f"{'PASS' if ok else 'FAIL'} {item['id']:3} {took:6.1f}s  tools={used} "
                  f"{'' if ok else failed}", flush=True)
            notes = [e["text"] for e in events if e["type"] in ("warning", "error", "tool")]
            lines += [f"## {item['id']} ({item['kind']}) — {'PASS' if ok else 'FAIL ' + str(failed)}",
                      f"**Q:** {item['q']}  ", f"*{took:.0f} s · tools: {', '.join(used) or '-'}*\n",
                      answer.strip() or "(no answer)", *[f"\n> {n}" for n in notes], ""]
        summary = (f"{passed}/{total} passed ({content} without the tool check) | median {sorted(seconds)[len(seconds) // 2]:.0f} s | "
                   f"max {max(seconds):.0f} s")
        print(summary)
        lines.insert(1, f"**{summary}**\n")
        out = Path(args.out)
        out.mkdir(parents=True, exist_ok=True)
        name = f"report_{model.replace(':', '-')}_think{int(ollama.THINK)}.md"
        (out / name).write_text("\n".join(lines), encoding="utf-8")
        print(out / name)


if __name__ == "__main__":
    main()
