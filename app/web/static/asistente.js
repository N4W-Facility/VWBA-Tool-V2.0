/* Assistant panel. The answers come from the local model through Python. */
"use strict";

const assistant = (() => {
  const box = document.getElementById("chat"), fab = document.getElementById("chat-fab");
  const log = el("div", { class: "chat-log", "aria-live": "polite" });
  const where = el("span", { class: "note" });
  const model = el("span", { class: "note dot" }, "Checking the model…");
  const chips = el("div", { class: "suggest" });
  const input = el("input", { placeholder: "Ask about this project…", "aria-label": "Message", maxlength: 2000 });
  const send = el("button", { class: "btn primary", type: "submit" }, "Send");
  let screen = "home", working = false, folder = null;

  box.append(
    el("div", { class: "chat-head" }, el("div", { class: "row between" }, el("h2", {}, "Assistant"), el("button", { class: "btn", type: "button", "aria-label": "Close assistant", onclick: () => toggle(false) }, "✕")),
      model, where),
    log,
    el("div", { class: "chat-foot" }, chips,
      el("form", { class: "chat-form", onsubmit: e => { e.preventDefault(); const text = input.value.trim(); if (text && !working) { input.value = ""; ask(text); } } },
        el("div", { class: "input" }, input), send)));
  fab.addEventListener("click", () => toggle(true));

  const SUGGEST = {
    home: ["What can you help me with?", "Explain the reduced runoff method"],
    new: ["Where should I place the outlet?"],
    basin: ["Summarize this basin", "What is still missing?"],
    summary: ["Which indicators are calculated?", "What does each result mean?"],
    report: ["Write an executive summary draft", "What is still missing?"],
    agricultural: ["Explain the reduced runoff method", "How are the pixels chosen?"],
    demand: ["What data do I need for water use efficiency?"],
    infrastructure: ["What data do I need for volume captured?"],
    conservation: ["Explain the maintained recharge method", "How are the pixels chosen?"],
    wash: ["What data do I need for volume provided?"],
    wqb: ["Which method fits my activity?", "Why are percentages not added?"],
    "wqb-edit": ["Which method fits my activity?", "What is a unit area load?"],
  };

  function toggle(show) { box.hidden = !show; fab.hidden = show; if (show) input.focus({ preventScroll: true }); }
  function context(name) {
    screen = name;
    const open = S.project?.folder ?? null;
    if (open !== folder || !log.childElementCount) { folder = open; log.replaceChildren(); greet(); }
    const title = C.blocks[name]?.title ?? { home: "Home", new: "New project", basin: "Basin", summary: "Summary", report: "Report", wiki: "Wiki", wqb: "Water quality benefits", "wqb-edit": "Water quality benefit" }[name];
    where.textContent = `Looking at: ${title}${S.project ? ` · ${S.project.name}` : ""}`;
    chips.replaceChildren(...(SUGGEST[name] ?? []).map(q => el("button", { type: "button", onclick: () => { if (!working) ask(q); } }, q)));
  }
  /* Fixed welcome, written by the page: instant and without the model. */
  function greet() {
    const body = message("bot", "Assistant");
    body.replaceChildren(...(S.project
      ? ["Project ", el("strong", {}, S.project.name), " is open. Ask me about its basin, indicators or results, or about any method."]
      : ["Hi! I can explain the VWBA methods, indicators and parameters. To work with your data, ",
         el("strong", {}, "open or create a project"), " from Home."]));
  }
  function status(info) {
    if (!info) return;
    model.className = `note dot ${info.starting ? "" : info.ok ? "ok" : "off"}`;
    model.textContent = info.ok ? `${info.model} on this computer` : info.message;
    // Without a model the button stays (the panel explains why) but does not call attention
    fab.classList.toggle("off", !info.ok && !info.starting);
    fab.title = info.ok ? "" : info.message ?? "";
  }
  const scroll = () => { log.scrollTop = log.scrollHeight; };
  function add(node) { log.append(node); scroll(); return node; }
  function message(kind, who) {
    const body = el("div", { class: "body" });
    add(el("div", { class: `msg ${kind}` }, el("div", { class: "who" }, who), body));
    return body;
  }
  /* Bold and bullets of the model text, always as text nodes. */
  function formatted(text) {
    const clean = text.replace(/<think>[\s\S]*?(<\/think>|$)/g, "").replace(/^#{1,4}\s+/gm, "").replace(/^(\s*)[-*]\s+/gm, "$1• ").trim();
    return clean.split(/(\*\*[^*\n]+\*\*)/).map(part => part.startsWith("**") && part.endsWith("**") && part.length > 4 ? el("strong", {}, part.slice(2, -2)) : part);
  }
  async function ask(text) {
    if (working) return;
    working = true; send.disabled = true;
    message("user", "You").textContent = text;
    const thinking = add(el("div", { class: "thinking" }, "Thinking… (the first answer loads the model)"));
    let body = null, written = "";
    const handle = event => {
      if (event.type === "text") {
        if (!body) { body = message("bot", "Assistant"); written = ""; }
        written += event.text;
        body.replaceChildren(...formatted(written));
        if (!written.trim()) body.parentElement.hidden = true; else body.parentElement.hidden = false;
      } else {
        if (event.type === "restart") { if (body) body.parentElement.remove(); body = null; return; }  // the answer is written again
        if (event.type !== "done") body = null;
        if (event.type === "tool") add(el("div", { class: "tool" }, `✓ ${event.text}`));
        else if (event.type === "warning") add(el("div", { class: "warn" }, event.text));
        else if (event.type === "error") add(el("div", { class: "chat-error" }, event.text));
      }
    };
    try {
      const place = C.blocks[screen] ? `${screen}/${UI.tab[screen] ?? C.blocks[screen].tabs[0].key}` : screen;
      if (!await api("chat_ask", text, place)) throw new Error("The assistant is still answering.");
      for (let done = false; !done;) {
        await new Promise(resolve => setTimeout(resolve, 150));
        for (const event of await api("chat_events")) {
          handle(event);
          done ||= event.type === "done";
        }
        log.append(thinking); thinking.hidden = done; scroll();
      }
    } catch (error) {
      add(el("div", { class: "chat-error" }, error.message));
    }
    thinking.remove();
    working = false; send.disabled = false;
  }

  return { toggle, context, status, ask, get working() { return working; } };
})();
