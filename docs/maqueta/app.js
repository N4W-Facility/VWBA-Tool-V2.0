/* Pantallas de la maqueta. Nada se guarda: al recargar vuelve al estado inicial. */
"use strict";

const AG = D.portfolios.agricultural, CR = D.portfolios.conservation;

/* Bloques temáticos y pestañas como en la app MATLAB (App_1), con sus textos. */
const AP_SUB = "Agricultural BMPs including cover crops, mulching, reduced or no till, laser leveling, terraced/contour planting, agroforestry, regenerative agriculture, grazing management.";
const DM_SUB = "Legal transactions to keep water in-stream, operational efficiency measures, water reuse and recycling, changes in industrial processes or agricultural practices that reduce demand, changes in water sources, low flow fixtures, or other activities that reduce demand.";
const GGI_SUPPLY = "New water supply for irrigation or domestic use (including handwashing, bathing and cleaning), water reuse, water collection and storage, water treatment, rain barrels and others that provide an increased water supply.";
const GGI_HABITAT = "In-stream barrier removal, dam reoperation, floodplain reconnection, levee or berm removal, side channel reconnection, riparian habitat improvements, process-based restoration, wet meadow restoration, beaver dam analogs, water level management for habitat, wetland or peat bog protection or restoration, wetland creation and others.";
const NPS = "Improved water quality through nonpoint source pollution reduction", SUPPLY = "Improved water balance through increased supply", DEMAND = "Improved water balance through reduced demand";
const BLOCKS = {
  agricultural: { title: "Agricultural practices", description: "Agricultural practices include sub-activities with agriculture BMPs including cover crops, mulching, reduced or no till, laser leveling, terraced/contour planting, agroforestry, regenerative agriculture, grazing management.",
    tabs: [["ap1", "Reduced runoff", AP_SUB, NPS], ["ap2", "Volume captured", AP_SUB, SUPPLY], ["ap3", "Volume improved", AP_SUB, NPS]] },
  demand: { title: "Demand management", description: "Demand management includes actions such as legal transactions to keep water in the stream, operational efficiency measures, water reuse and recycling, changes in industrial processes or agricultural practices that reduce demand, changes in water sources, low-flow fixtures, or other activities that reduce demand.",
    tabs: [["wcn1", "Legal transactions", DM_SUB, DEMAND], ["wcn2", "Water use efficiency", DM_SUB, DEMAND], ["wcn3", "Non-revenue water", DM_SUB, DEMAND], ["wcn4", "Agricultural irrigation efficiency", DM_SUB, DEMAND], ["wcn5", "Land cover restoration", DM_SUB, DEMAND]] },
  infrastructure: { title: "Green and gray infrastructure", description: "Green infrastructure refers to natural systems including rain gardens, bioswales, stormwater detention or retention ponds, pond dredging/desilting, drainage water management, blind inlets, and others designed to capture runoff.",
    tabs: [["ggi1", "Volume captured", "Rain gardens, bioswales, stormwater detention or retention ponds, pond dredging/desilting, drainage water management, blind inlets, and others designed to capture runoff.", "Improved water quality through nonpoint source pollution reduction and improved water-related habitat"],
      ["ggi2", "Volume treated", "Green infrastructure activities including constructed wetland treatment system, bioretention basins, and others.", "Improved water quality through nonpoint source pollution reduction and improved water balance through flood/drought mitigation"],
      ["ggi3", "Volume provided: supply", GGI_SUPPLY, SUPPLY], ["ggi4", "Volume provided: habitat", GGI_SUPPLY, SUPPLY],
      ["ggi5", "Increased or maintained inundation", GGI_HABITAT, "Improved water-related habitat"], ["ggi7", "Increased recharge", GGI_HABITAT, "Increased or maintained recharge"], ["ggi6", "Volume improved", GGI_HABITAT, NPS]] },
  conservation: { title: "Land conservation and restoration", description: "Land restoration refers to the process of halting degradation or rehabilitating degraded land through activities such as reforestation and other actions that restore vegetative cover. Conservation focuses on the protection of natural areas through activities such as forest conservation and other actions that preserve the land's vegetative cover.",
    tabs: [["cr_runoff", "Avoided runoff", "Forest conservation, meadow conservation, grassland conservation, and other activities that preserve land vegetation cover.", NPS], ["cr_seasonal", "Maintained recharge", "Reforestation, grassland restoration, and other activities that restore vegetation cover.", SUPPLY]] },
  wash: { title: "WASH", description: "Water, sanitation and hygiene (WASH): the purposes of providing access to WASH services include achieving public health gains, improving human dignity in the case of sanitation, implementing the human right to water and sanitation, reducing the burden of collecting drinking water for women, reducing risks of violence against women, improving education and health outcomes at schools and health facilities, and reducing water pollution.",
    tabs: [["wash_provided", "Volume provided", "Activities that increase access to drinking water supply.", "Improved WASH"], ["wash_treated", "Volume treated", "Activities that increase access to sanitation facilities where excreta are safely disposed of in situ or removed and treated offsite.", "Improved WASH"]] },
};
const ACTIVITIES = Object.entries(BLOCKS).flatMap(([view, block]) =>
  block.tabs.map(([key, name, sub, objective]) => ({ key, view, name, sub, objective, ...D.views[view].subactivities[key] })));
const activity = key => ACTIVITIES.find(a => a.key === key);
const activityOf = indicator => ACTIVITIES.find(a => indicator in a.indicators);
const AUTOMATIC = { ap1: "agricultural", ap2: "agricultural", cr_runoff: "conservation", cr_seasonal: "conservation" };
const METRICS = ["Estimated length of rivers benefited (km)", "Estimated area of wetlands benefited (ha)",
  "Estimated total volumetric water benefit (Cubic Meter per Year)", "Maximum potential number of people benefited downstream (people)"];

const state = {
  open: false,
  tab: Object.fromEntries(Object.entries(BLOCKS).map(([view, b]) => [view, b.tabs[0][0]])),
  area: { agricultural: AG.default, conservation: CR.default },      // posición del control
  used: { ap1: AG.default, ap2: AG.default, cr_runoff: CR.default, cr_seasonal: CR.default },  // área de cada resultado
  values: { ...D.results },
  conservationPercent: 50,
  info: { organization: D.project.company, year: "2025" },
  report: { include: Object.fromEntries(D.indicators.map(i => [i.key, D.results[i.key] !== undefined])),
    metrics: false, metric: [false, false, false, false], endowment: "150", ownTotal: false, total: "", bio: false, carbon: false },
};

const steps = kind => D.portfolios[kind].steps;
const isStale = indicator => {
  const key = activityOf(indicator).key, kind = AUTOMATIC[key];
  return Boolean(kind) && state.values[indicator] !== undefined && state.area[kind] !== state.used[key];
};
function status(indicator) {
  if (state.values[indicator] !== undefined) return isStale(indicator) ? ["stale", "Outdated"] : ["ok", "Calculated"];
  return AUTOMATIC[activityOf(indicator).key] ? ["todo", "Ready to calculate"] : ["need", "Needs your data"];
}
const chip = key => { const [kind, text] = status(key); return el("span", { class: `chip ${kind}` }, text); };
function counts(view) {
  const list = D.indicators.filter(i => !view || activityOf(i.key).view === view).map(i => status(i.key)[0]);
  return { total: list.length, ok: list.filter(s => s === "ok").length, stale: list.filter(s => s === "stale").length, need: list.filter(s => s === "need").length };
}

function calculate(key) {
  const kind = AUTOMATIC[key];
  if (!kind) { toast("Mockup: the app calculates here with the same MATLAB methods."); return false; }
  const step = steps(kind)[state.area[kind]];
  state.used[key] = state.area[kind];
  for (const indicator of Object.keys(activity(key).indicators)) {
    state.values[indicator] = step.values[indicator];
    state.report.include[indicator] = true;
  }
  return true;
}

function picks(kind) {
  const map = new Map();
  if (kind === "agricultural") AG.order.slice(0, steps(kind)[state.area[kind]].n).flat().forEach(i => map.set(i, "#c2255c"));
  else for (const i of Object.keys(CR.cells[steps(kind)[state.area[kind]].n - 1])) map.set(+i, "#0891b2");
  return map;
}

/* ---------- marco ---------- */
const route = () => location.hash.slice(1).split("?")[0] || "home";
const go = name => { if (route() === name) render(); else location.hash = name; };
const openTab = key => { const view = activity(key).view; state.tab[view] = key; go(view); };

function rail() {
  const current = route();
  const dark = document.documentElement.dataset.theme === "dark";
  const item = (key, label, extra) => el("button", { class: "nav", type: "button", disabled: !state.open, "aria-current": current === key ? "page" : undefined, onclick: () => go(key) },
    el("span", { class: "label" }, label), extra);
  document.getElementById("rail").replaceChildren(
    el("div", { class: "brand" }, "VWBA", el("small", {}, "Volumetric Water Benefits")),
    el("button", { class: "project-chip", type: "button", onclick: () => go("home") },
      el("b", {}, state.open ? D.project.name : "No project open"), el("span", {}, state.open ? "Change project" : "Open or create one")),
    item("basin", "Basin"),
    el("div", { class: "nav-title" }, "Indicators"),
    ...Object.entries(BLOCKS).map(([view, b]) => item(view, b.title, state.open ? el("span", { class: "count" }, `${counts(view).ok}/${counts(view).total}`) : null)),
    el("div", { class: "nav-title" }, "Results"),
    item("summary", "Summary"), item("report", "Report"),
    el("div", { class: "rail-foot" },
      el("div", { class: "mock-note" }, "Mockup with sample data. Nothing is saved."),
      el("span", { class: "dot" }, "Database (example)"),
      el("span", { class: "dot" }, "Assistant qwen3:8b (example)"),
      el("button", { class: "btn", type: "button", onclick: () => { document.documentElement.dataset.theme = dark ? "light" : "dark"; render(); } }, dark ? "Light theme" : "Dark theme")));
}

const head = (title, sub, ...actions) => el("div", { class: "page-head" },
  el("div", {}, el("h1", {}, title), el("p", { class: "sub" }, sub)), el("div", { class: "row" }, actions));
const stat = (label, value, unit) => el("div", { class: "stat" }, el("span", {}, label), el("b", {}, value), unit && el("small", {}, unit));
const field = (label, input, badge, error) => el("div", { class: "field" }, el("label", {}, el("span", {}, label), badge), input, error);
const textInput = (value, props = {}, unit) => el("div", { class: "input" },
  el("input", { value, ...props }), unit && el("span", { class: "unit" }, unit));

/* ---------- inicio ---------- */
function home() {
  const open = () => { state.open = true; go("basin"); };
  const tile = (title, text, action) => el("button", { class: "card tile", type: "button", onclick: action }, el("b", {}, title), el("span", { class: "note" }, text));
  return el("div", { class: "home" },
    el("div", {}, el("h1", {}, "Volumetric Water Benefit Accounting"), el("p", { class: "sub" }, "Open a project or start a new one from a basin outlet.")),
    el("div", { class: "tiles" },
      tile("＋ New project", "Delineate a basin and prepare its data.", () => { wizard.step = 0; wizard.point = null; wizard.done = false; go("new"); }),
      tile("📂 Open folder…", "Open a project folder, including MATLAB projects.", () => { toast("Mockup: opens the sample project."); open(); })),
    el("h2", {}, "Recent"),
    el("div", { class: "tiles" }, tile(D.project.name, `${D.project.company} · ${fmt(D.project.area_m2 / 1e4)} ha · ${counts().ok} indicators calculated`, open)));
}

/* ---------- proyecto nuevo ---------- */
const wizard = { step: 0, point: null, done: false, name: "", progress: 0, timer: null };
const TASKS = ["Basin boundary and rivers", "Lakes and wetlands", "Elevation and slope", "Countries", "Land cover (today and business as usual)", "Biodiversity and population",
  "Soil: bulk density, groups, depth, conductivity", "Curve number and organic carbon", "Daily precipitation and evapotranspiration"];

function newProject() {
  const names = ["1  Project", "2  Outlet and basin", "3  Prepare data"];
  const stepper = el("div", { class: "stepper" }, names.map((n, i) => el("span", { class: i === wizard.step ? "on" : "" }, n)));
  let body;
  if (wizard.step === 0) {
    const error = el("span", { class: "error", hidden: true }, "Write a project name");
    const name = textInput(wizard.name, { placeholder: "e.g. Chishui River Basin", oninput: e => { wizard.name = e.target.value; error.hidden = true; } });
    body = el("div", { class: "card stack", style: "max-width:620px" },
      field("Project name *", name, null, error), field("Author", textInput("")), field("Organization", textInput("")),
      field("Accounting year", textInput("2026", { type: "number" }), el("span", { class: "badge manual" }, "report only")),
      field("Description", el("div", { class: "input" }, el("textarea", { rows: 3 }))),
      field("Project folder", textInput("Documents\\VWBA\\", {}, "Browse…")),
      el("div", { class: "row" }, el("button", { class: "btn", type: "button", onclick: () => go("home") }, "Cancel"),
        el("button", { class: "btn primary", type: "button", onclick: () => { if (!wizard.name.trim()) { error.hidden = false; return; } wizard.step = 1; render(); } }, "Continue")));
  } else if (wizard.step === 1) {
    const lat = el("input", { type: "number", step: "0.0001", value: wizard.point?.[1].toFixed(4) ?? "" });
    const lon = el("input", { type: "number", step: "0.0001", value: wizard.point?.[0].toFixed(4) ?? "" });
    const summary = el("div", { class: "stack" });
    const delineate = el("button", { class: "btn primary", type: "button", disabled: !wizard.point }, "Delineate basin");
    const map = new MapView({
      bounds: D.relief.bounds, clip: D.relief.bounds, rivers: D.relief.rivers, basin: () => wizard.done,
      marker: () => wizard.point && { at: wizard.point, color: "#c2255c" },
      outlet: () => wizard.done && { at: D.outlet, color: "#111111" },
      onClick: (x, y) => { wizard.point = [x, y]; wizard.done = false; lat.value = y.toFixed(4); lon.value = x.toFixed(4); update(); },
    });
    const typed = () => { if (lat.value && lon.value) { wizard.point = [+lon.value, +lat.value]; wizard.done = false; update(); } };
    lat.addEventListener("change", typed); lon.addEventListener("change", typed);
    const update = () => {
      delineate.disabled = !wizard.point;
      summary.replaceChildren(...(wizard.done ? [
        el("div", { class: "stats" }, stat("Basin area", fmt(D.project.area_m2 / 1e4), "ha"), stat("Region", D.project.region)),
        el("p", { class: "note" }, "Black point: outlet. Pink point: where you clicked, before snapping to the river."),
        el("p", { class: "warn" }, "Mockup: it always shows the sample basin."),
        el("button", { class: "btn primary", type: "button", onclick: () => { wizard.step = 2; wizard.progress = 0; render(); } }, "Confirm and prepare data"),
      ] : [el("p", { class: "note" }, "Click on a river to place the outlet, or type its coordinates.")]));
      map.draw();
    };
    delineate.addEventListener("click", () => {
      delineate.textContent = "Delineating…"; delineate.disabled = true;
      setTimeout(() => { wizard.done = true; delineate.textContent = "Delineate basin"; update(); map.fit([D.grid.bounds[0] - .03, D.grid.bounds[1] - .02, D.grid.bounds[2] + .03, D.grid.bounds[3] + .02]); }, 900);
    });
    const sample = el("button", { class: "btn", type: "button", onclick: () => { wizard.point = [...D.outlet]; wizard.done = false; lat.value = D.outlet[1].toFixed(4); lon.value = D.outlet[0].toFixed(4); update(); } }, "Use sample outlet");
    body = el("div", { class: "split left" },
      el("div", { class: "card stack" }, el("h2", {}, "Outlet (WGS 84)"),
        field("Latitude", el("div", { class: "input" }, lat, el("span", { class: "unit" }, "°"))),
        field("Longitude", el("div", { class: "input" }, lon, el("span", { class: "unit" }, "°"))),
        el("div", { class: "row" }, delineate, sample), summary),
      map.node);
    queueMicrotask(update);
  } else {
    const list = el("div", { class: "tasks" }), bar = el("i"), button = el("button", { class: "btn primary", type: "button", disabled: true, onclick: () => { state.open = true; go("basin"); } }, "Open project");
    const paint = () => {
      list.replaceChildren(...TASKS.map((t, i) => el("div", { class: `task ${i < wizard.progress ? "done" : ""}` }, el("span", {}, t), el("span", {}, i < wizard.progress ? "✓ done" : i === wizard.progress ? "working…" : "waiting"))));
      bar.style.width = `${wizard.progress / TASKS.length * 100}%`;
      button.disabled = wizard.progress < TASKS.length;
    };
    clearInterval(wizard.timer);
    wizard.timer = setInterval(() => { if (wizard.progress >= TASKS.length) clearInterval(wizard.timer); else { wizard.progress += 1; paint(); } }, 350);
    paint();
    body = el("div", { class: "card stack", style: "max-width:620px" }, el("h2", {}, "Preparing the basin data"), el("div", { class: "progress" }, bar), list,
      el("p", { class: "note" }, "Simulated progress. The real process clips every layer of the database to the basin."), button);
  }
  return el("div", {}, head("New project", "From a point on a river to a project ready to calculate.", el("button", { class: "btn", type: "button", onclick: () => go("home") }, "Close")), stepper, body);
}

/* ---------- cuenca ---------- */
function basinScreen() {
  const p = D.project, n = counts();
  const map = new MapView({ bounds: D.grid.bounds, layer: "LULC", selector: true, rivers: D.projectRivers, basin: () => true, outlet: () => ({ at: D.outlet, color: "#111111" }) });
  return el("div", {},
    head(p.name, p.description, el("button", { class: "btn", type: "button", onclick: () => toast("Mockup: edit name, author, organization, year and description.") }, "Edit project"),
      el("button", { class: "btn primary", type: "button", onclick: () => go("agricultural") }, "Go to indicators →")),
    el("div", { class: "split" }, map.node,
      el("div", { class: "stack" },
        el("div", { class: "stats" }, stat("Basin area", fmt(p.area_m2 / 1e4), "ha"), stat("Forest", fmt(p.forest_area_m2 / 1e4), "ha"), stat("River length", fmt(p.river_length_km, 1), "km"), stat("Wetlands", fmt(p.lakes_area_m2 / 1e4), "ha"), stat("People", fmt(p.people)), stat("Region", p.region)),
        el("div", { class: "card stack" }, el("h2", {}, "Progress"), el("div", { class: "progress" }, el("i", { style: `width:${n.total ? n.ok / n.total * 100 : 0}%` })),
          el("p", { class: "note" }, `${n.ok} of ${n.total} indicators calculated${n.stale ? ` · ${n.stale} outdated` : ""}`),
          el("button", { class: "btn", type: "button", onclick: () => go("summary") }, "See summary")),
        el("div", { class: "card stack" }, el("h2", {}, "Project"), el("p", { class: "note" }, `${p.author} · ${state.info.organization} · accounting year ${state.info.year}`)))));
}

/* ---------- bloque temático ---------- */
function block(view) {
  const b = BLOCKS[view], a = activity(state.tab[view]), kind = D.views[view].portfolio;
  const tabs = el("div", { class: "tabs", role: "tablist" }, b.tabs.map(([key, name]) => {
    const kinds = Object.keys(activity(key).indicators).map(i => status(i)[0]);
    const mark = kinds.includes("stale") ? "stale" : kinds.every(k => k === "ok") ? "ok" : "todo";
    return el("button", { type: "button", role: "tab", "data-tab": key, "aria-selected": String(key === a.key), title: mark === "ok" ? "Calculated" : mark === "stale" ? "Outdated" : "Not calculated",
      onclick: () => { state.tab[view] = key; render(); } }, el("i", { class: `mark ${mark}` }), name);
  }));
  let map = null;
  const form = activityForm(a);
  const method = el("div", { class: "card stack" }, el("h2", {}, a.method.title), el("p", { class: "method" }, a.method.body),
    ...D.indicators.filter(i => i.key in a.indicators).slice(0, 1).map(i => el("a", { href: i.Link, target: "_blank", rel: "noreferrer" }, `Open appendix ${i.Anexo}`)));
  if (kind) map = new MapView({ bounds: D.grid.bounds, layer: "LULC", selector: true, rivers: D.projectRivers, basin: () => true, picks: () => picks(kind),
    legendExtra: () => [[kind === "agricultural" ? "#c2255c" : "#0891b2", "Selected pixels"]] });
  const chart = a.key === "cr_seasonal" ? el("div", { class: "card stack" }, seasonalCharts(), el("p", { class: "note" }, "Mockup: chart of the saved 235 ha portfolio.")) : null;
  return el("div", {},
    head(b.title, b.description),
    kind ? portfolioBar(kind, () => map.draw()) : null,
    tabs,
    el("div", { class: "split block" }, form, el("div", { class: "stack" }, map?.node, method, chart)));
}
function portfolioBar(kind, moving) {
  const list = steps(kind);
  const typed = el("input", { type: "number", min: 0, "aria-label": "Area (ha)" });
  const pixels = el("span", { class: "note" });
  const slider = el("input", { type: "range", min: 0, max: list.length - 1, "aria-label": "Area slider" });
  const show = i => { typed.value = list[i].area; slider.value = String(i); pixels.textContent = `${list[i].n} pixels · maximum ${fmt(list.at(-1).area)} ha`; };
  show(state.area[kind]);
  slider.addEventListener("input", () => { state.area[kind] = +slider.value; show(+slider.value); moving(); });
  slider.addEventListener("change", render);
  typed.addEventListener("change", () => {
    const wanted = Number(typed.value);
    state.area[kind] = list.reduce((best, s, i) => Math.abs(s.area - wanted) < Math.abs(list[best].area - wanted) ? i : best, 0);
    if (wanted > list.at(-1).area) toast(`Only ${fmt(list.at(-1).area)} ha are available.`);
    render();
  });
  return el("div", { class: "card portfolio" },
    field("Area (ha)", el("div", { class: "input" }, typed, el("span", { class: "unit" }, "ha"))),
    el("div", { class: "stack", style: "gap:2px" }, slider, pixels),
    kind === "conservation" ? field("Conservation (%)", textInput(String(state.conservationPercent), { type: "number", min: 0, max: 100, oninput: e => { state.conservationPercent = e.target.value; } }, "%")) : null);
}
function activityForm(a) {
  const kind = AUTOMATIC[a.key];
  const step = kind ? steps(kind)[state.area[kind]] : null;
  const auto = { ...D.auto[a.key], ...(step?.forms[a.key] ?? {}) };
  const inputs = a.inputs.map(f => {
    const value = auto[f.key] ?? "";
    const fromData = value !== "" && f.source;
    const error = el("span", { class: "error", hidden: true });
    const badge = el("span", { class: `badge ${fromData ? "" : "manual"}` }, fromData ? "From database" : "You enter it");
    const input = textInput(f.type === "series" || value === "" ? value : String(+(+value).toFixed(4)), {
      oninput: e => {
        const x = Number(e.target.value);
        const bad = f.type === "number" && e.target.value !== "" && (Number.isNaN(x) || (f.min != null && x < f.min) || (f.max != null && x > f.max));
        error.hidden = !bad; error.textContent = `Enter a number between ${f.min ?? "−∞"} and ${f.max ?? "∞"}`;
        badge.className = "badge manual"; badge.textContent = "Edited by you";
      },
    }, f.unit);
    return field(f.label, input, badge, error);
  });
  const calculated = Object.keys(a.indicators).every(key => state.values[key] !== undefined);
  return el("div", { class: "card stack" },
    el("dl", { class: "facts" }, el("dt", {}, "Sub-activities"), el("dd", {}, a.sub), el("dt", {}, "Volumetric objective"), el("dd", {}, a.objective)),
    ...inputs,
    el("button", { class: "btn primary", type: "button", onclick: e => { if (!kind) { calculate(a.key); return; } runWithProgress(e.target, a.key === "cr_seasonal" ? 1600 : 400, () => { calculate(a.key); toast("Calculated."); render(); }); } }, calculated ? "Recalculate" : "Calculate"),
    el("h2", {}, "Outputs"),
    ...Object.entries(a.indicators).map(([key, name]) => el("div", { class: "result-big" }, el("div", { class: "row between" }, el("span", {}, name), chip(key)),
      el("b", {}, state.values[key] === undefined ? "—" : fmt(state.values[key])), ` ${a.unit}`)));
}
function runWithProgress(button, ms, then) {
  button.disabled = true; button.textContent = "Calculating…";
  setTimeout(then, ms);
}

/* ---------- resumen ---------- */
function summary() {
  const n = counts();
  const rows = Object.entries(BLOCKS).flatMap(([view, b]) => [
    el("tr", { class: "group-row" }, el("th", { colspan: 5 }, `${b.title} · ${counts(view).ok} of ${counts(view).total}`)),
    ...ACTIVITIES.filter(a => a.view === view).flatMap(a => Object.entries(a.indicators).map(([key, indicator]) => {
      const row = D.indicators.find(i => i.key === key);
      return el("tr", { class: "clickable", tabindex: 0, onclick: () => openTab(a.key), onkeydown: e => { if (e.key === "Enter") openTab(a.key); } },
        el("td", {}, el("b", {}, indicator), a.name === indicator ? null : el("div", { class: "note" }, a.name)),
        el("td", {}, el("span", { class: "badge" }, row.Anexo)),
        el("td", { class: "num" }, state.values[key] === undefined ? "—" : fmt(state.values[key])),
        el("td", { class: "note" }, a.unit),
        el("td", {}, chip(key)));
    })),
  ]);
  return el("div", {},
    head("Summary", `${n.ok} calculated · ${n.stale} outdated`,
      el("button", { class: "btn", type: "button", onclick: () => toast("Mockup: exports Report.csv") }, "Export CSV"),
      el("button", { class: "btn primary", type: "button", onclick: () => go("report") }, "Create report →")),
    el("div", { class: "card table-card" }, el("table", {},
      el("thead", {}, el("tr", {}, el("th", {}, "Indicator"), el("th", {}, "Appendix"), el("th", { class: "num" }, "Result"), el("th", {}, "Unit"), el("th", {}, "Status"))),
      el("tbody", {}, rows))));
}

/* ---------- reporte: solo la configuración, como en MATLAB (App_4) ---------- */
function report() {
  const r = state.report;
  const box = (label, checked, change, props = {}) => el("input", { type: "checkbox", checked, "aria-label": label, onchange: e => change(e.target.checked), ...props });
  const option = (label, checked, change, strong) => el("label", { class: "check" }, box(label, checked, change), el("span", {}, strong ? el("b", {}, label) : label));
  const indicators = el("div", { class: "card table-card" }, el("table", {},
    el("thead", {}, el("tr", {}, el("th", {}, "Activity"), el("th", {}, "Indicator"), el("th", { class: "center" }, "Result available"), el("th", { class: "center" }, "Include in report"))),
    el("tbody", {}, D.indicators.map(i => el("tr", {},
      el("td", {}, i.Activity.replace(/<br>/g, " ")), el("td", {}, i.Index),
      el("td", { class: "center" }, state.values[i.key] === undefined ? "—" : isStale(i.key) ? el("span", { class: "chip stale" }, "Outdated") : "✓"),
      el("td", { class: "center" }, box(`Include ${i.Index}`, r.include[i.key], v => { r.include[i.key] = v; }, { "data-include": i.key })))))));
  const metrics = el("fieldset", { class: "stack", disabled: !r.metrics },
    el("p", { class: "note" }, "Freshwater metrics are estimated using the global databases recommended by the Freshwater Metrics Guidance for 2030 Goals."),
    field("Per capita water consumption", textInput(r.endowment, { type: "number", min: 0, oninput: e => { r.endowment = e.target.value; } }, "L/day")),
    el("table", {}, el("thead", {}, el("tr", {}, el("th", {}, "Metric"), el("th", { class: "center" }, "Include in report"))),
      el("tbody", {}, METRICS.map((m, i) => el("tr", {}, el("td", {}, m), el("td", { class: "center" }, box(m, r.metric[i], v => { r.metric[i] = v; })))))),
    option("Enter the volume of water with which you want to estimate the metric (m³/year)", r.ownTotal, v => { r.ownTotal = v; render(); }),
    textInput(r.total, { type: "number", min: 0, disabled: !r.ownTotal, "aria-label": "Own total volume", oninput: e => { r.total = e.target.value; } }, "m³/yr"));
  const create = (label, file, primary) => el("button", { class: `btn ${primary ? "primary" : ""}`, type: "button", onclick: () => window.open(file, "_blank") }, label);
  return el("div", { class: "narrow" },
    head("Report", "Select the indicators and sections of the Volumetric Benefits Report: watershed description, location, volumetric benefits, metrics for rivers, wetlands and people, and areas important for biodiversity."),
    el("div", { class: "stack" }, indicators,
      el("div", { class: "card stack" }, option("The Nature Conservancy - Impact Metrics", r.metrics, v => { r.metrics = v; render(); }, true), metrics),
      el("div", { class: "card stack" }, option("Areas of biodiversity importance", r.bio, v => { r.bio = v; }, true), option("Total carbon equivalent storage", r.carbon, v => { r.carbon = v; }, true)),
      el("div", { class: "export-bar" }, el("span", { class: "note" }, "Mockup: both buttons open the sample report; these options do not change it."),
        create("Export HTML", "reporte.html"), create("Export PDF", "reporte.pdf", true))));
}

/* ---------- arranque ---------- */
const SCREENS = { home, new: newProject, basin: basinScreen, summary, report,
  ...Object.fromEntries(Object.keys(BLOCKS).map(view => [view, () => block(view)])) };
function render() {
  let name = route();
  if (!SCREENS[name]) name = "home";
  if (!["home", "new"].includes(name)) state.open = true;
  if (name !== "new") clearInterval(wizard.timer);
  const main = document.getElementById("main");
  const scroll = main.dataset.route === name ? main.scrollTop : 0;
  tip(null);
  rail();
  main.replaceChildren(SCREENS[name]());
  main.dataset.route = name;
  main.scrollTop = scroll;
  assistant.context(name);
}
window.addEventListener("hashchange", render);
const params = new URLSearchParams(location.hash.split("?")[1] ?? "");
if (params.get("theme")) document.documentElement.dataset.theme = params.get("theme");
if (params.get("tab")) state.tab[activity(params.get("tab")).view] = params.get("tab");
if (params.get("point")) { wizard.step = 1; wizard.name = "Sample"; wizard.point = [...D.outlet]; wizard.done = true; }
render();
if (params.get("chat")) { assistant.toggle(true); assistant.ask(params.get("chat")); }
