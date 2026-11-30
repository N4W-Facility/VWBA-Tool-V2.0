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
    home: ["What can you help me with?"],
    new: ["Where should I place the outlet?"],
    basin: ["Summarize this basin", "What is still missing?"],
    summary: ["Which indicators are calculated?", "¿Qué significa cada resultado calculado?"],
    report: ["Write an executive summary draft", "What is still missing?"],
    agricultural: ["Explain the reduced runoff method", "How are the pixels chosen?"],
    demand: ["What data do I need for water use efficiency?"],
    infrastructure: ["What data do I need for volume captured?"],
    conservation: ["Explain the maintained recharge method", "How are the pixels chosen?"],
    wash: ["What data do I need for volume provided?"],
  };

  function toggle(show) { box.hidden = !show; fab.hidden = show; if (show) input.focus({ preventScroll: true }); }
  function context(name) {
    screen = name;
    const open = S.project?.folder ?? null;
    if (open !== folder) { folder = open; log.replaceChildren(); }
    const title = C.blocks[name]?.title ?? { home: "Home", new: "New basin", basin: "Basin", summary: "Summary", report: "Report" }[name];
    where.textContent = `Looking at: ${title}${S.project ? ` · ${S.project.name}` : ""}`;
    chips.replaceChildren(...(SUGGEST[name] ?? []).map(q => el("button", { type: "button", onclick: () => { if (!working) ask(q); } }, q)));
  }
  function status(info) {
    if (!info) return;
    model.className = `note dot ${info.ok ? "ok" : "off"}`;
    model.textContent = info.ok ? `${info.model} on this computer` : info.message;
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
  function approval(event) {
    const card = el("div", { class: "approve" }, el("b", {}, "Approval needed"), el("span", {}, event.text));
    const answer = ok => {
      card.replaceChildren(el("span", { class: "note" }, `${event.text} — ${ok ? "approved" : "cancelled: nothing changed"}`));
      api("chat_approve", event.id, ok).catch(report_error);
    };
    card.append(el("div", { class: "row" }, el("button", { class: "btn primary", type: "button", onclick: () => answer(true) }, "Approve"), el("button", { class: "btn", type: "button", onclick: () => answer(false) }, "Cancel")));
    add(card);
    card.querySelector("button").focus({ preventScroll: true });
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
        if (event.type !== "done") body = null;
        if (event.type === "tool") add(el("div", { class: "tool" }, `✓ ${event.text}`));
        else if (event.type === "approval") approval(event);
        else if (event.type === "warning") add(el("div", { class: "warn" }, event.text));
        else if (event.type === "error") add(el("div", { class: "chat-error" }, event.text));
        else if (event.type === "refresh") refresh().catch(report_error);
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
