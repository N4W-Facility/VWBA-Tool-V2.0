/* Water quality benefits (WQBA): list, editor and summary tables. Python checks and calculates. */
"use strict";

const hasFramework = name => Boolean(S.project?.frameworks?.includes(name));
const wqbCatalog = () => C.wqba;

/* Loads in kg/yr (cfu/yr for bacteria) and reductions in % */
function wqbValue(value, unit) {
  if (value === null || value === undefined) return "—";
  if (unit === "cfu/yr" && Math.abs(value) >= 1e6) return value.toExponential(2).replace("e+", " × 10^");
  const size = Math.abs(value);
  return fmt(value, unit === "%" ? 1 : size < 10 ? 2 : size < 1000 ? 1 : 0);
}
const wqbPollutant = r => r.names.pollutant + (r.constituent ? ` · ${r.constituent}` : "");

/* ---------- list ---------- */
function wqbScreen() {
  const records = S.project.wqb;
  const add = button("+ Add benefit", () => { UI.wqb = { inputs: {} }; go("wqb-edit"); }, true, { id: "wqb-add" });
  const remove = r => modal("Delete this benefit?", el("p", {}, `${r.names.activity} · ${wqbPollutant(r)} · ${r.names.indicator}`),
    close => button("Delete", e => busy(e.target, "Deleting…", async () => { setState(await api("wqb_delete", r.id)); close(); render(); }), true));
  const edit = r => { UI.wqb = JSON.parse(JSON.stringify({ ...r, names: undefined })); go("wqb-edit"); };
  const table = records.length ? el("div", { class: "card table-card" }, el("table", {},
    el("thead", {}, el("tr", {}, el("th", {}, "Activity"), el("th", {}, "Pollutant"), el("th", {}, "Indicator"), el("th", {}, "Method"),
      el("th", { class: "num" }, "Benefit"), el("th", {}, "Unit"), el("th", {}))),
    el("tbody", {}, records.map(r => el("tr", { class: "clickable", tabindex: 0, "data-wqb": r.id, onclick: () => edit(r), onkeydown: e => { if (e.key === "Enter") edit(r); } },
      el("td", {}, el("b", {}, r.names.activity), el("div", { class: "note" }, r.names.category)),
      el("td", {}, wqbPollutant(r)),
      el("td", {}, r.names.indicator),
      el("td", {}, r.names.method, el("div", { class: "note" }, r.names.variant)),
      el("td", { class: "num" }, wqbValue(r.value, r.unit)),
      el("td", { class: "note" }, r.unit),
      el("td", {}, el("button", { class: "linkish", type: "button", title: "Delete", onclick: e => { e.stopPropagation(); remove(r); } }, "Delete")))))))
    : el("div", { class: "card stack" }, el("b", {}, "No water quality benefits yet."),
        el("p", { class: "note" }, "Each benefit is one activity, one pollutant and one indicator, calculated with one of the methods D-1 to D-7 of the Water Quality Benefit Accounting guide. You enter the values; the app checks them and calculates."));
  return el("div", {},
    head("Water quality benefits", "Pollutant load reductions, avoided loads, and concentration and temperature reductions.", add),
    el("div", { class: "stack" }, table, records.length ? wqbTotals() : null,
      el("p", { class: "note" }, "Loads are added only within the same pollutant and indicator. Percentages are never added."),
      el("a", { href: "#", onclick: e => { e.preventDefault(); openWiki("wqba"); } }, "Open in wiki → how water quality benefits are calculated")));
}

/* Totals of loads of the same pollutant and indicator (Python adds them) */
function wqbTotals() {
  const rows = S.project.wqb_totals.filter(t => t.count > 1);
  if (!rows.length) return null;
  const P = wqbCatalog().pollutants, I = wqbCatalog().indicators;
  return el("div", { class: "card table-card" }, el("table", {},
    el("thead", {}, el("tr", {}, el("th", {}, "Total of"), el("th", {}, "Indicator"), el("th", { class: "num" }, "Total"), el("th", {}, "Unit"), el("th", { class: "num" }, "Benefits"))),
    el("tbody", {}, rows.map(t => el("tr", {}, el("td", {}, el("b", {}, P[t.pollutant] + (t.constituent ? ` · ${t.constituent}` : ""))), el("td", {}, I[t.indicator]),
      el("td", { class: "num" }, wqbValue(t.value, t.unit)), el("td", { class: "note" }, t.unit), el("td", { class: "num" }, t.count))))));
}

/* ---------- method: intro, equations and steps of its wiki page (one source for both, as in the VWBA tabs) ---------- */
const wqbPage = method => C.wiki.find(p => p.method === method)?.id;
function wqbMethodCard(method) {
  const page = wqbPage(method);
  if (!page) return null;
  return el("div", { class: "method-card wqb-method" }, later(async () => {
    const card = await api("method_card", page);
    return el("div", { class: "wiki-body method-body" }, ...card.intro.map(wikiBlock),
      el("details", { class: "method-steps" }, el("summary", {}, "Calculation steps"), ...card.flow.map(wikiBlock)),
      el("a", { href: "#", onclick: e => { e.preventDefault(); openWiki(page); } }, "Open in wiki → how it is calculated"));
  }));
}
// Equations of the chosen form: those common to the method and those under its "###" heading
function wqbEquations(method, option) {
  const page = wqbPage(method);
  if (!page) return null;
  return el("div", { class: "method-card" }, later(async () => {
    const card = await api("method_card", page);
    return el("div", { class: "method-equations" }, ...card.equations.map(wikiBlock), ...(card.options[option] ?? []).map(wikiBlock));
  }));
}

/* ---------- editor: activity → pollutant → indicator → method → data ---------- */
function wqbEditor() {
  UI.wqb ??= { inputs: {} };
  const d = UI.wqb, cat = wqbCatalog();
  const place = el("div", { class: "card wqb-steps" }, el("p", { class: "loading" }, "Loading…"));
  const token = UI.token;
  const step = (n, title, on, ...body) => el("section", { class: `wqb-step ${on ? "" : "off"}` },
    el("span", { class: "step-num", "aria-hidden": "true" }, n), el("div", { class: "stack" }, el("h3", {}, title), ...body));
  const pick = (text, pressed, enabled, onclick, extra = {}) => el("button", { class: "pick", type: "button", "aria-pressed": String(pressed), disabled: !enabled, onclick, ...extra }, text);
  const result = el("div", {});

  async function paint() {
    const answer = await api("wqb_choices", d);
    if (token !== UI.token) return;
    Object.assign(d, answer.choice);
    const a = cat.activities[d.activity];
    // 1. activity, grouped by the categories of Table C-2
    const activitySelect = el("select", { class: "wqb-activity", name: "activity", "aria-label": "Activity", onchange: e => { d.activity = e.target.value; change(); } },
      el("option", { value: "" }, "Choose an activity…"),
      cat.categories.map(c => el("optgroup", { label: c }, Object.entries(cat.activities).filter(([, x]) => x.category === c)
        .map(([key, x]) => el("option", { value: key, selected: key === d.activity }, x.name)))));
    // 2. pollutant and optional constituent
    const constituent = el("input", { name: "constituent", value: d.constituent ?? "", placeholder: "Constituent (optional), e.g. total phosphorus",
      oninput: e => { d.constituent = e.target.value; } });
    // 4. methods: every method of the guide, the ones that do not apply are disabled
    const methods = Object.entries(cat.methods).map(([key, m]) => el("button", {
      class: "method-pick", type: "button", "data-method": key, "aria-pressed": String(key === d.method), disabled: !answer.methods.includes(key),
      title: answer.methods.includes(key) ? "" : "The WQBA guide does not use this method for this activity, pollutant and indicator",
      onclick: () => { d.method = key; change(); } }, el("b", {}, `${m.section} ${m.name}`), el("small", {}, m.summary)));
    const f = answer.form;
    place.replaceChildren(
      step(1, "Activity", true, activitySelect),
      step(2, "Pollutant", Boolean(a), el("div", { class: "picks" }, Object.entries(cat.pollutants).map(([key, name]) =>
        pick(name, key === d.pollutant, answer.pollutants.includes(key), () => { d.pollutant = key; change(); }, { "data-pollutant": key }))),
        el("div", { class: "input", style: "max-width:420px" }, constituent)),
      step(3, "Indicator", Boolean(d.pollutant), el("div", { class: "picks" }, Object.entries(cat.indicators).map(([key, name]) =>
        pick(name, key === d.indicator, answer.indicators.includes(key), () => { d.indicator = key; change(); }, { "data-indicator": key })))),
      step(4, "Method", Boolean(d.indicator), el("div", { class: "method-picks" }, methods), d.method ? wqbMethodCard(d.method) : null),
      step(5, "Values", Boolean(f), f ? wqbForm(d, answer) : el("p", { class: "note" }, "Choose the method first.")));
  }
  function change() { result.replaceChildren(); paint().catch(report_error); }
  paint().catch(error => { place.textContent = error.message; });
  return el("div", {},
    head(d.id ? "Edit water quality benefit" : "Add water quality benefit", "Each choice shows only the options the WQBA guide allows for it.",
      button("← Back to the list", () => go("wqb"))),
    place);

  function wqbForm(d, answer) {
    const f = answer.form;
    d.inputs ??= {};
    const variants = answer.variants.length > 1 ? el("div", { class: "segmented", role: "group", "aria-label": "How the method is applied" },
      answer.variants.map(v => el("button", { type: "button", "aria-pressed": String(v.key === d.variant), "data-variant": v.key, onclick: () => { d.variant = v.key; change(); } }, v.label))) : null;
    // Limits are checked while typing, as in the VWBA tabs: the error under the field, Calculate disabled
    const errors = {};
    const coverNote = el("p", { class: "rule-error", hidden: true });
    const inputs = f.fields.map(spec => {
      const value = d.inputs[spec.key] ?? spec.default ?? "";
      d.inputs[spec.key] = value;
      const set = e => { d.inputs[spec.key] = e.target.value.trim(); result.replaceChildren(); check(); };
      if (spec.type === "choice") {
        return field(spec.label, el("select", { name: spec.key, "aria-label": spec.label, onchange: set },
          spec.options.map(o => el("option", { value: o.value, selected: o.value === value }, o.label))));
      }
      errors[spec.key] = el("span", { class: "error", hidden: true });
      return field(spec.label + (spec.optional ? " (optional)" : ""), textInput(value, {
        name: spec.key, inputmode: spec.type === "number" ? "decimal" : "text", oninput: set }, spec.unit === "-" ? "" : spec.unit),
        null, errors[spec.key], spec.hint ? el("span", { class: "note" }, spec.hint) : null);
    });
    // D-2: the four covers of each condition add up to 100 % (same tolerance as core/wqb.py)
    const covers = ["a", "b"].map(c => ["impervious", "turf", "open", "forest"].map(k => `${k}_${c}`))
      .filter(keys => keys.every(k => f.fields.some(x => x.key === k)));
    function check() {
      let ok = true;
      for (const spec of f.fields) {
        if (!errors[spec.key]) continue;
        const message = numberProblem(spec, String(d.inputs[spec.key] ?? "").trim());
        errors[spec.key].hidden = !message;
        errors[spec.key].textContent = message;
        ok &&= !message;
      }
      const sums = covers.map(keys => keys.map(k => String(d.inputs[k] ?? "").trim()))
        .filter(values => values.every(v => v !== "" && Number.isFinite(Number(v))))
        .map(values => values.reduce((total, v) => total + Number(v), 0))
        .filter(total => Math.abs(total - 100) > 0.5);
      coverNote.hidden = !sums.length;
      coverNote.textContent = sums.length ? `The land cover shares of each condition must add up to 100 % (they add up to ${sums.map(t => +t.toFixed(2)).join(" % and ")} %)` : "";
      calculate.disabled = !ok || sums.length > 0;
    }
    const calculate = button("Calculate", e => busy(e.target, "Calculating…", async () => {
      const r = await api("wqb_preview", d);
      UI.wqbPending = true;
      result.replaceChildren(el("div", { class: "card result-big wqb-result" },
        el("div", { class: "row between" }, el("span", {}, `${cat.indicators[d.indicator]} · ${cat.pollutants[d.pollutant]}${d.constituent ? ` · ${d.constituent}` : ""}`)),
        el("div", {}, el("b", { "data-result": "wqb" }, wqbValue(r.value, r.unit)), ` ${r.unit}`),
        ...r.warnings.map(w => el("p", { class: "warn" }, w)),
        el("div", { class: "row" }, button(d.id ? "Save changes" : "Save benefit", ev => busy(ev.target, "Saving…", save), true, { id: "wqb-save" }))));
    }), true, { id: "wqb-calculate" });
    check();
    return el("div", { class: "stack" }, variants,
      wqbEquations(d.method, f.wiki),
      el("div", { class: "wqb-fields" }, inputs),
      coverNote,
      el("div", { class: "row" }, calculate), result);
  }
  async function save() {
    const answer = await api("wqb_save", d);
    UI.wqbPending = false;
    setState(answer.state);
    UI.wqb = null;
    toast(answer.warnings.length ? `Saved. ${answer.warnings.join(" · ")}` : "Benefit saved.");
    go("wqb");
  }
}

/* ---------- summary ---------- */
function wqbSummary() {
  const records = S.project.wqb;
  return el("div", { class: "stack" },
    el("h2", {}, "Water quality benefits (WQBA)"),
    records.length ? el("div", { class: "card table-card" }, el("table", {},
      el("thead", {}, el("tr", {}, el("th", {}, "Activity"), el("th", {}, "Pollutant"), el("th", {}, "Indicator"), el("th", {}, "Method"), el("th", { class: "num" }, "Result"), el("th", {}, "Unit"))),
      el("tbody", {}, records.map(r => el("tr", { class: "clickable", tabindex: 0, onclick: () => { UI.wqb = JSON.parse(JSON.stringify({ ...r, names: undefined })); go("wqb-edit"); } },
        el("td", {}, r.names.activity), el("td", {}, wqbPollutant(r)), el("td", {}, r.names.indicator), el("td", {}, el("span", { class: "badge" }, r.names.method)),
        el("td", { class: "num" }, wqbValue(r.value, r.unit)), el("td", { class: "note" }, r.unit))))))
      : el("p", { class: "note" }, "No water quality benefits yet."),
    records.length ? wqbTotals() : null);
}
