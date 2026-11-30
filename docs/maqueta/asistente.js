/* Asistente de la maqueta: respuestas de ejemplo armadas con los datos del proyecto.
   En la app real responderá un modelo local (Ollama). Las cifras siempre salen de la app. */
"use strict";

const assistant = (() => {
  const box = document.getElementById("chat"), fab = document.getElementById("chat-fab");
  const log = el("div", { class: "chat-log", "aria-live": "polite" });
  const where = el("span", { class: "note" });
  const chips = el("div", { class: "suggest" });
  const input = el("input", { placeholder: "Ask about this project…", "aria-label": "Message" });
  let screen = "home", busy = false;

  box.append(
    el("div", { class: "chat-head" }, el("div", { class: "row between" }, el("h2", {}, "Assistant"), el("button", { class: "btn", type: "button", "aria-label": "Close assistant", onclick: () => toggle(false) }, "✕")),
      el("span", { class: "note dot" }, "qwen3:8b on this PC (example)"), where),
    log,
    el("div", { class: "chat-foot" }, chips,
      el("form", { class: "chat-form", onsubmit: e => { e.preventDefault(); const text = input.value.trim(); if (text) { input.value = ""; ask(text); } } },
        el("div", { class: "input" }, input), el("button", { class: "btn primary", type: "submit" }, "Send"))));
  fab.addEventListener("click", () => toggle(true));

  const BLOCK_SUGGEST = {
    agricultural: ["How are the pixels chosen?", "Calculate agriculture with 300 ha"],
    demand: ["What is still missing?"], infrastructure: ["What is still missing?"], wash: ["What is still missing?"],
    conservation: ["How are the pixels chosen?", "Why is seasonal storage much larger than recharge?"],
  };
  const SUGGEST = {
    home: ["What can this tool do?"],
    new: ["Where should I place the outlet?"],
    basin: ["Summarize this basin", "What is still missing?"],
    summary: ["What is still missing?", "Why is seasonal storage much larger than recharge?", "Calculate agriculture with 300 ha"],
    report: ["Write the executive summary", "What is still missing?"],
    ...BLOCK_SUGGEST,
  };
  const NAMES = { home: "Home", new: "New project", basin: "Basin", summary: "Summary", report: "Report" };

  function toggle(show) { box.hidden = !show; fab.hidden = show; if (show) input.focus({ preventScroll: true }); }
  function context(name) {
    screen = name;
    where.textContent = `Looking at: ${NAMES[name] ?? BLOCKS[name].title}${state.open ? ` · ${D.project.name}` : ""}`;
    chips.replaceChildren(...SUGGEST[name].map(q => el("button", { type: "button", onclick: () => ask(q) }, q)));
  }
  function add(kind, who) {
    const body = el("div", { class: "body" });
    const node = el("div", { class: `msg ${kind}` }, el("div", { class: "who" }, who), body);
    log.append(node);
    log.scrollTop = log.scrollHeight;
    return { node, body };
  }
  const tool = name => { log.append(el("div", { class: "tool" }, `✓ ${name}`)); };
  function say(text, then) {
    const { body } = add("bot", "Assistant");
    let i = 0;
    const timer = setInterval(() => {
      i += 4;
      body.textContent = text.slice(0, i);
      log.scrollTop = log.scrollHeight;
      if (i >= text.length) { clearInterval(timer); busy = false; then?.(); }
    }, 16);
  }

  const name = key => activityOf(key).indicators[key];
  const value = key => `${fmt(state.values[key])} ${activityOf(key).unit}`;
  const done = () => D.indicators.filter(i => state.values[i.key] !== undefined);

  const ANSWERS = [
    [/summarize this basin/i, () => { tool("read_project_summary"); const p = D.project; say(`${p.name} covers ${fmt(p.area_m2 / 1e4)} ha. It has ${fmt(p.forest_area_m2 / 1e4)} ha of forest, ${fmt(p.river_length_km, 1)} km of rivers and about ${fmt(p.people)} people.\n\n${done().length} indicators are calculated so far.`); }],
    [/missing/i, () => {
      tool("list_indicators");
      const lines = Object.entries(BLOCKS).map(([view, block]) => { const n = counts(view); return `• ${block.title}: ${n.ok} of ${n.total} calculated${n.stale ? `, ${n.stale} outdated` : ""}`; });
      say(`${lines.join("\n")}\n\nFill in only the activities your project actually does.`);
    }],
    [/larger than recharge/i, () => { tool("read_method A-15"); tool("read_results"); say(`Seasonal storage is ${value("cr_soil_water")} and recharge is ${value("cr_recharge")}.\n\nBoth use only dry months (SPI < 0). Storage adds, for each dry day, the extra water the soil holds above wilting point. Recharge adds only the extra water that percolates that day.`); }],
    [/pixels/i, () => { tool("read_method portfolio"); say("The app ranks the candidate pixels by high precipitation, low evapotranspiration and high curve number, and takes them in that order until the area is covered. Agriculture only uses pixels that are agricultural in both scenarios."); }],
    [/300 ha/i, () => {
      const list = steps("agricultural");
      const index = list.reduce((best, s, i) => Math.abs(s.area - 300) < Math.abs(list[best].area - 300) ? i : best, 0);
      busy = false;
      const card = el("div", { class: "approve" }, el("b", {}, "Approval needed"), el("span", {}, `Change the agricultural portfolio to ${fmt(list[index].area)} ha and recalculate AP1 and AP2?`));
      const answer = ok => {
        card.replaceChildren(el("span", { class: "note" }, ok ? "Approved" : "Cancelled: nothing changed"));
        if (!ok) return;
        busy = true;
        state.area.agricultural = index; calculate("ap1"); calculate("ap2"); render();
        tool("create_portfolio agricultural"); tool("calculate ap1, ap2");
        say(`Done with ${fmt(list[index].area)} ha:\n• ${name("ap1")}: ${value("ap1")}\n• ${name("ap2")}: ${value("ap2")}`);
      };
      card.append(el("div", { class: "row" }, el("button", { class: "btn primary", type: "button", onclick: () => answer(true) }, "Approve"), el("button", { class: "btn", type: "button", onclick: () => answer(false) }, "Cancel")));
      log.append(card); log.scrollTop = log.scrollHeight;
    }],
    [/executive summary/i, () => {
      tool("read_project_summary"); tool("read_results");
      say(`DRAFT — please review before using it.\n\n${D.project.name} (${fmt(D.project.area_m2 / 1e4)} ha), accounting year ${state.info.year}.\n\nEstimated benefits:\n${done().map(i => `• ${BLOCKS[activityOf(i.key).view].title}, ${name(i.key).toLowerCase()}: ${value(i.key)}`).join("\n")}\n\nEach indicator measures a different benefit, so they are listed and not added.`);
    }],
    [/outlet/i, () => say("Click on a river, near the lowest point of the area your project influences. The app moves the point to the closest river before delineating.")],
    [/what can/i, () => say("It delineates a basin, prepares its data, calculates volumetric water benefit indicators and builds the report. I can explain methods and results of the open project.")],
  ];

  function ask(text) {
    if (busy) return;
    busy = true;
    add("user", "You").body.textContent = text;
    const found = ANSWERS.find(([pattern]) => pattern.test(text));
    setTimeout(() => (found ? found[1] : () => say("Mockup: I only answer the suggested questions. The real assistant will use a local model with your project data."))(), 250);
  }

  return { toggle, context, ask };
})();
