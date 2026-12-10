/* Screens. The project lives in Python; here only what the screen needs. */
"use strict";

let C = null;                    // catalog (api boot)
let S = null;                    // state of the app and the open project
const UI = { tab: {}, area: {}, draft: {}, report: null, status: null, map: null, layers: {}, relief: undefined, token: 0, wizard: null };
const AREA_KEY = { agricultural: "area_agricultural_ha", conservation: "area_conservation_ha" };

const activity = key => C.activities[key];
const activityOf = indicator => Object.values(C.activities).find(a => indicator in a.indicators);
const indicatorInfo = key => C.indicators.find(i => i.key === key);
const route = () => location.hash.slice(1).split("?")[0] || "home";
const go = name => { if (route() === name) render(); else location.hash = name; };
const openTab = key => { const view = activity(key).view; UI.tab[view] = key; go(view); };

/* ---------- state ---------- */
function setState(state) {
  // Another project, or the same one opened again (e.g. after Edit basin): drop what the page cached
  const changed = S?.project?.folder !== state.project?.folder || S?.project?.revision !== state.project?.revision;
  const before = S?.project?.portfolio;
  S = state;
  document.documentElement.dataset.theme = S.theme || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
  if (changed) Object.assign(UI, { tab: {}, area: {}, draft: {}, report: null, map: null, layers: {}, relief: undefined, profile: null, wqb: null, wqbPending: false, summaryAll: false });
  if (!S.project) return;
  for (const [kind, key] of Object.entries(AREA_KEY)) {
    // A new saved portfolio replaces the area on screen
    if (UI.area[kind] === undefined || before?.[key] !== S.project.portfolio[key]) UI.area[kind] = S.project.portfolio[key];
  }
}
async function refresh() { setState(await api("state")); render(); }
function isStale(indicator) {
  const item = S.project.indicators[indicator], a = activityOf(indicator);
  if (item.value === null) return false;
  const used = S.project.result_areas[a.key];
  return item.stale || Boolean(a.portfolio && used !== undefined && Math.abs(UI.area[a.portfolio] - used) > .01);
}
function status(indicator) {
  if (S.project.indicators[indicator].value === null) return ["todo", "Not calculated"];
  return isStale(indicator) ? ["stale", "Outdated"] : ["ok", "Calculated"];
}
const chip = key => { const [kind, text] = status(key); return el("span", { class: `chip ${kind}` }, text); };
function counts(view) {
  const list = C.indicators.filter(i => !view || activityOf(i.key).view === view).map(i => status(i.key)[0]);
  return { total: list.length, ok: list.filter(s => s === "ok").length, stale: list.filter(s => s === "stale").length };
}

/* ---------- common pieces ---------- */
const head = (title, sub, ...actions) => el("div", { class: "page-head" },
  el("div", {}, el("h1", {}, title), el("p", { class: "sub" }, sub)), el("div", { class: "row" }, actions));
const frameworkBadges = list => el("span", { class: "project-meta" }, list.map(f => el("span", { class: `badge fw-${f}`, title: f === "vwba" ? "Volumetric benefits" : "Water quality benefits" }, f.toUpperCase())));
const stat = (label, value, unit, title) => el("div", { class: "stat", title }, el("span", {}, label), el("b", {}, value), unit && el("small", {}, unit));
const field = (label, input, badge, ...extra) => el("div", { class: "field" }, el("label", {}, el("span", {}, label), badge), input, ...extra);
const textInput = (value, props = {}, unit) => el("div", { class: "input" },
  el("input", { ...props, value: String(value ?? "") }), unit && el("span", { class: "unit" }, unit));
const button = (text, onclick, primary, props = {}) => el("button", { class: `btn ${primary ? "primary" : ""}`, type: "button", onclick, ...props }, text);

function modal(title, body, actions) {
  const close = () => { node.remove(); removeEventListener("keydown", onKey); };
  const onKey = e => { if (e.key === "Escape") close(); };
  const node = el("div", { class: "modal", role: "dialog", "aria-modal": "true", "aria-label": title },
    el("div", { class: "card stack" }, el("h2", {}, title), body, el("div", { class: "row", style: "justify-content:flex-end" }, button("Cancel", () => close()), actions(close))));
  document.body.append(node);
  addEventListener("keydown", onKey);
  node.querySelector("input, select, button")?.focus();
}

/* ---------- side bar: three steps in order (basin -> indicators -> results) ---------- */
function rail() {
  const current = route(), open = Boolean(S.project);
  const vwba = !open || hasFramework("vwba"), wqba = !open || hasFramework("wqba"), basin = open && S.project.has_basin;
  const n = open && vwba ? counts() : { ok: 0, stale: 0, total: 0 };
  const quality = open && wqba ? S.project.wqb.length : 0;
  const calculated = n.ok + n.stale + quality;
  const item = (key, label, extra, locked) => el("button", { class: "nav", type: "button", disabled: locked, "aria-current": current === key ? "page" : undefined, onclick: () => go(key) },
    el("span", { class: "label" }, label), extra);
  // state: done | now | locked
  const step = (number, title, state, note, ...children) => el("section", { class: `step ${state}` },
    el("div", { class: "step-head" },
      el("span", { class: "step-num", "aria-hidden": "true" }, state === "done" ? "✓" : number),
      el("b", {}, title), note ? el("span", { class: "step-note" }, note) : null),
    el("div", { class: "step-body" }, ...children));
  const basinState = !open ? "locked" : basin ? "done" : "now";
  const indicatorsState = !basin ? "locked" : n.ok === n.total ? "done" : "now";
  const qualityState = !open ? "locked" : quality ? "done" : "now";
  const resultsState = calculated ? ((!vwba || indicatorsState === "done") && (!wqba || quality) ? "done" : "now") : "locked";
  const dot = (id, label, info, onclick) => el(onclick ? "button" : "span", { class: `dot ${info && !info.starting ? (info.ok ? "ok" : "off") : ""} ${onclick ? "linkish" : ""}`, id, type: onclick ? "button" : undefined, onclick, title: info?.message || info?.path || "" }, label);
  const bot = UI.status?.assistant;
  // The project holds the basin, indicators and results: shown apart from the steps.
  const project = open
    ? el("section", { class: "project-card", title: S.project.folder },
        el("span", { class: "project-kicker" }, "Project"),
        el("b", { class: "project-name" }, S.project.name),
        S.project.info.year ? el("span", { class: "project-meta" }, `Accounting year ${S.project.info.year}`) : null,
        frameworkBadges(S.project.frameworks),
        el("div", { class: "project-actions" },
          el("button", { class: "nav small", type: "button", "aria-current": current === "home" ? "page" : undefined, onclick: () => go("home") }, el("span", { class: "label" }, "Other project…")),
          el("button", { class: "nav small", type: "button", onclick: editProject }, el("span", { class: "label" }, "Info…"))))
    : el("section", { class: "project-card empty" },
        el("span", { class: "project-kicker" }, "Project"),
        el("b", { class: "project-name" }, "No project open"),
        current === "home" ? null : button("Create or open…", () => go("home"), true));
  document.getElementById("rail").replaceChildren(
    el("div", { class: "brand" }, "Water Benefit Accounting", el("small", {}, "Volumetric · Water quality")),
    project,
    el("div", { class: "steps" }, ...railSteps()),
    el("div", { class: "rail-foot" },
      dot("db-dot", databaseReady() ? "Database connected" : S.database ? "Database incomplete" : "Database not found",
        { ok: databaseReady(), path: S.database }, databaseReady() ? null : () => go("home")),
      dot("bot-dot", bot ? (bot.ok ? `Assistant ${bot.model}` : bot.starting ? "Starting assistant…" : "Assistant unavailable") : "Assistant…", bot),
      el("button", { class: "nav", type: "button", "aria-current": current === "wiki" ? "page" : undefined, onclick: () => go("wiki") }, el("span", { class: "label" }, "Wiki: methods and data")),
      button("Settings", settings),
      el("div", { class: "logos" },
        el("img", { src: "img/logo_tnc.png", alt: "The Nature Conservancy" }),
        el("img", { src: "img/logo_n4w.png", alt: "Nature for Water Facility" }))));
  // Steps of the frameworks of the project (both when no project is open), numbered in order
  function railSteps() {
    const list = [];
    const add = (title, state, note, ...children) => list.push(step(list.length + 1, title, state, note, ...children));
    if (vwba) {
      add("Basin", basinState, open && !basin ? "VWBA" : null,
        !open ? el("p", { class: "step-hint" }, "Needs a project.")
          : basin ? item("basin", "Map and data", null, false)
          : item("basin", "Delineate the basin", null, false));
      add("Volumetric", indicatorsState, basin ? `${n.ok}/${n.total}` : null,
        ...Object.entries(C.blocks).map(([view, b]) => item(view, b.title, basin ? el("span", { class: "count" }, `${counts(view).ok}/${counts(view).total}`) : null, !basin)),
        open && !basin ? el("p", { class: "step-hint" }, "Needs the basin.") : null);
    }
    if (wqba) {
      add("Water quality", qualityState, open ? String(quality) : null,
        item("wqb", "Benefits", null, !open),
        el("button", { class: "nav", type: "button", disabled: !open, "aria-current": current === "wqb-edit" ? "page" : undefined,
          onclick: () => { UI.wqb = { inputs: {} }; go("wqb-edit"); } }, el("span", { class: "label" }, "+ Add benefit")));
    }
    add("Results", resultsState, null,
      item("summary", "Summary", null, !calculated), item("report", "Report", null, !reportable()),
      calculated || !open ? null : el("p", { class: "step-hint" }, "Calculate at least one indicator or benefit."));
    return list;
  }
}
// The global database is required to create basin projects
const databaseReady = () => Boolean(S.database) && !S.database_missing?.length;
async function chooseDatabase() {
  setState(await api("choose_database"));
  render(); loadStatus();
}
function databaseCard() {
  const ready = databaseReady(), found = Boolean(S.database);
  return el("section", { class: `card db-card ${ready ? "ok" : "off"}` },
    el("div", { class: "row between" },
      el("b", {}, "Global database"),
      el("span", { class: `dot ${ready ? "ok" : "off"}` }, ready ? "Connected" : found ? "Incomplete" : "Not connected")),
    ready ? el("p", { class: "note" }, S.database)
      : el("p", { class: "note" }, found
          ? `The folder ${S.database} lacks: ${S.database_missing.join(", ")}.`
          : "Required to create basin projects. Choose the DATABASE folder of the tool (about 30 GB, with CN.csv, DEM, Rivers…)."),
    el("div", { class: "row" }, button(ready ? "Change…" : "Choose database folder…", e => busy(e.target, "Choosing…", chooseDatabase), !ready)));
}
async function loadStatus() {
  try { UI.status = await api("status"); } catch (error) { report_error(error); }
  rail();
  assistant.status(UI.status?.assistant);
  // Ollama is being launched by the app: ask again until it answers or gives up
  clearTimeout(UI.statusTimer);
  if (UI.status?.assistant?.starting) UI.statusTimer = setTimeout(loadStatus, 2000);
}
function settings() {
  const bot = UI.status?.assistant;
  const models = [...new Set([S.model, ...(bot?.models ?? []).filter(m => !/embed|vl/i.test(m))])];
  const model = el("select", {}, models.map(m => el("option", { value: m }, m)));
  model.value = S.model;
  const theme = el("select", {}, [["", "As Windows"], ["light", "Light"], ["dark", "Dark"]].map(([v, t]) => el("option", { value: v }, t)));
  theme.value = S.theme;
  const path = el("span", { class: "note" }, S.database || "Not found");
  const body = el("div", { class: "stack" },
    field("Global database folder", el("div", { class: "row between" }, path,
      button("Choose…", e => busy(e.target, "Choosing…", async () => { await chooseDatabase(); path.textContent = S.database || "Not found"; })))),
    field("Assistant model (Ollama)", model, null, bot && !bot.ok ? el("span", { class: "hint" }, bot.message) : null),
    field("Theme", theme));
  modal("Settings", body, close => button("Save", e => busy(e.target, "Saving…", async () => {
    setState(await api("save_settings", { model: model.value, theme: theme.value }));
    close(); render(); loadStatus();
  }), true));
}

/* ---------- home ---------- */
// First screen of a project: the basin if it accounts for volumetric benefits
const landing = () => hasFramework("vwba") ? "basin" : "wqb";
function home() {
  const open = (name, ...args) => e => busy(e.currentTarget, "Opening…", async () => {
    const state = await api(name, ...args);
    if (state) { setState(state); go(landing()); }
  });
  const tile = (title, text, action, disabled, hint) => el("button", { class: "card tile", type: "button", disabled, onclick: action }, el("b", {}, title), el("span", { class: "note" }, text), hint ? el("span", { class: "hint" }, hint) : null);
  const recent = S.recent ?? [];
  return el("div", { class: "home" },
    el("div", {}, el("h1", {}, "Water Benefit Accounting"), el("p", { class: "sub" }, "Volumetric (VWBA) and water quality (WQBA) benefits of water stewardship projects.")),
    databaseCard(),
    el("div", { class: "tiles" },
      el("button", { class: "card tile", type: "button", id: "open-folder", onclick: e => { const target = e.currentTarget; target.disabled = true; api("choose_project").then(state => { if (state) { setState(state); go(landing()); } }).catch(report_error).finally(() => { target.disabled = false; }); } },
        el("b", {}, "Open project folder…"), el("span", { class: "note" }, "Projects of this app or of its earlier version.")),
      tile("＋ New project", "Volumetric benefits: delineate the basin and prepare its data. Water quality benefits: only the values you enter.", () => { newWizard(); go("new"); }, false,
        databaseReady() ? null : "Volumetric benefits need the global database (above)."),
      tile("Wiki: methods and data", "How each volumetric indicator and water quality method is calculated, and where each dataset comes from. No project needed.", () => go("wiki"))),
    recent.length ? el("h2", {}, "Recent") : null,
    recent.length ? el("div", { class: "tiles" }, ...recent.map(r => el("button", { class: "card tile", type: "button", title: r.folder, onclick: open("open_project", r.folder) },
      el("b", {}, r.name), frameworkBadges(r.frameworks), el("span", { class: "note path" }, r.folder)))) : null);
}

/* ---------- new basin project ---------- */
const WORLD = [-170, -55, 180, 75];
const FAR_OUTLET_M = 5000;   // warn when the point is moved farther than this to reach a river
function newWizard() {
  UI.wizard = { step: 0, info: { name: "", author: "", company: "", year: String(new Date().getFullYear()), description: "", frameworks: databaseReady() ? ["vwba", "wqba"] : ["wqba"] },
    folder: "", lat: "", lon: "", result: null, view: null, countries: null, detail: null, request: 0, job: null };
}
// Edit the basin of the open project: the delineation is only a draft until "Save and clip database"
async function editBasin() {
  const saved = await api("saved_basin");
  const [lon, lat] = saved.point ?? ["", ""];
  UI.wizard = { edit: true, step: 1, info: { ...S.project.info, name: S.project.name }, folder: S.project.folder,
    lat: lat === "" ? "" : Number(lat).toFixed(5), lon: lon === "" ? "" : Number(lon).toFixed(5), saved,
    result: null, view: saved.bounds, countries: null, detail: null, request: 0, job: null };
  go("new");
}
function newProject() {
  if (!UI.wizard) newWizard();
  const w = UI.wizard;
  const basinSteps = !w.edit && !w.info.frameworks.includes("vwba");
  const steps = w.edit ? ["1  Outlet and basin", "2  Save and clip database"] : basinSteps ? ["1  Project"] : ["1  Project", "2  Outlet and basin", "3  Save and clip database"];
  const stepper = el("div", { class: "stepper" }, steps.map((n, i) => el("span", { class: i === w.step - (w.edit ? 1 : 0) ? "on" : "" }, n)));
  const body = [wizardInfo, wizardOutlet, wizardProgress][w.step](w);
  const close = w.step < 2 ? button(w.edit ? "Discard and close" : "Close", () => { UI.wizard = null; go(S.project ? landing() : "home"); }) : null;
  return el("div", {}, w.edit
    ? head(`${S.project.has_basin ? "Edit basin" : "Delineate basin"} · ${S.project.name}`, "Try other outlets freely: nothing is saved until you press Save and clip database.", close)
    : head("New project", "Choose the benefits to account for. Volumetric benefits start from a point on a river.", close), stepper, body);
}
function wizardInfo(w) {
  const input = (key, label, props = {}) => field(label, textInput(w.info[key], { name: key, ...props, oninput: e => { w.info[key] = e.target.value; } }));
  const description = el("textarea", { rows: 3, oninput: e => { w.info.description = e.target.value; } });
  description.value = w.info.description;
  const folder = el("input", { name: "folder", value: w.folder, placeholder: "C:\\Users\\…\\My project", oninput: e => { w.folder = e.target.value.trim(); } });
  const vwba = w.info.frameworks.includes("vwba");
  const next = button(vwba ? "Continue" : "Create project", e => {
    if (!w.info.name.trim()) return toast("Write a project name.");
    if (!w.folder) return toast("Choose the folder of the project.");
    if (!w.info.frameworks.length) return toast("Choose at least one kind of benefit.");
    if (vwba && !databaseReady()) return toast("Volumetric benefits need the global database: connect it on the Home screen.");
    if (vwba) { w.step = 1; return render(); }
    return busy(e.target, "Creating…", async () => {
      setState(await api("create_project", w.info, w.folder, w.info.frameworks));
      UI.wizard = null; toast("Project created."); go("wqb");
    });
  }, true, { id: "wizard-next" });
  return el("div", { class: "card stack", style: "max-width:660px" }, input("name", "Project name *"), input("author", "Author"), input("company", "Organization"),
    input("year", "Accounting year (report only)", { type: "number" }), field("Description", el("div", { class: "input" }, description)),
    frameworkChoice(w.info.frameworks, () => render()),
    field("Project folder * (new or empty)", el("div", { class: "row" }, el("div", { class: "input", style: "flex:1" }, folder),
      button("Browse…", e => busy(e.target, "…", async () => { const chosen = await api("choose_new_folder", w.info.name); if (chosen) { w.folder = chosen; folder.value = chosen; } })))),
    el("div", { class: "row" }, next));
}
/* The two kinds of benefit, not exclusive. list is changed in place; changed() repaints. */
function frameworkChoice(list, changed, hasBasin = false) {
  const option = (key, title, text) => el("label", { class: `framework ${list.includes(key) ? "on" : ""}` },
    el("span", { class: "row" }, el("input", { type: "checkbox", name: `framework-${key}`, checked: list.includes(key), onchange: e => {
      const at = list.indexOf(key);
      if (e.target.checked && at < 0) list.push(key);
      if (!e.target.checked && at >= 0) list.splice(at, 1);
      list.sort((a, b) => a.localeCompare(b));
      changed();
    } }), el("b", {}, title)), el("span", { class: "note" }, text));
  return field("Benefits to account for (one or both)", el("div", { class: "frameworks" },
    option("vwba", "Volumetric (VWBA)", hasBasin ? "Water volumes (m³/yr) of the basin indicators." : "Water volumes (m³/yr). Needs a basin delineated from the global database."),
    option("wqba", "Water quality (WQBA)", "Pollutant loads, concentration and temperature reductions (methods D-1 to D-7). You enter the values: no database or basin.")));
}
function wizardOutlet(w) {
  const summary = el("div", { class: "stack" });
  const note = el("span", { class: "note" }, "Zoom in until the rivers appear, then click on the river where the basin ends.");
  const coordinate = (key, label) => field(label, textInput(w[key], { name: key, type: "number", step: "any", oninput: e => { w[key] = e.target.value; w.result = null; paint(); } }, "°"));
  const lat = coordinate("lat", "Latitude"), lon = coordinate("lon", "Longitude");
  const data = { bounds: w.result?.bounds ?? w.saved?.bounds ?? WORLD, basin: [], rivers: [], saved: w.saved?.basin ?? [], countries: w.countries ?? undefined };
  const map = new MapView({ data,
    onClick: (x, y) => { w.lat = y.toFixed(5); w.lon = x.toFixed(5); w.result = null; lat.querySelector("input").value = w.lat; lon.querySelector("input").value = w.lon; paint(); },
    onView: async bounds => {
      w.view = bounds;
      const mine = ++w.request;
      // The first view of a region builds its river index (a few seconds, once per PC)
      const slow = setTimeout(() => { if (mine === w.request) note.textContent = "Loading rivers… The first time in a region takes a few seconds."; }, 700);
      try {
        const detail = await api("picker_detail", bounds);
        clearTimeout(slow);
        if (mine !== w.request) return;
        w.detail = detail;
        note.textContent = detail.rivers.length ? `Region ${detail.region}. Click on the river where the basin ends.` : "Zoom in until the rivers appear.";
        paint();
      } catch (error) { clearTimeout(slow); report_error(error); }
    } });
  const has = () => w.lat !== "" && w.lon !== "";
  const delineate = button("Delineate basin", e => busy(e.target, "Delineating…", async () => {
    w.result = await api("delineate_basin", w.lat, w.lon);
    paint();
    map.fit(around(w));
  }), true, { id: "delineate" });
  function paint() {
    data.rivers = w.detail?.rivers ?? [];
    data.basin = w.result?.basin ?? [];
    data.marker = has() ? [Number(w.lon), Number(w.lat)] : null;
    data.outlet = w.result?.outlet ?? null;
    map.set({ relief: w.detail?.relief ?? null });
    delineate.disabled = !has();
    const r = w.result;
    summary.replaceChildren(...(r ? [
      el("div", { class: "stats" }, stat(w.edit ? "New basin area" : "Basin area", fmt(r.area_km2, r.area_km2 < 100 ? 1 : 0), "km²"),
        w.edit && w.saved?.area_km2 ? stat("Saved basin", fmt(w.saved.area_km2, w.saved.area_km2 < 100 ? 1 : 0), "km²") : null, stat("Region", r.region)),
      r.moved_m > FAR_OUTLET_M
        ? el("div", { class: "alert", role: "alert" }, el("b", {}, `The nearest river is ${fmt(r.moved_m / 1000, r.moved_m < 10000 ? 1 : 0)} km from your point.`),
            el("span", {}, "The basin may not be the one you want (for example, if the point is in the sea or far from a mapped river). Check the black outlet on the map, or click closer to a river and delineate again."))
        : el("p", { class: "note" }, `The outlet (black) is the river cell closest to your point (pink): ${fmt(r.moved_m)} m away.`),
      el("p", { class: "note" }, "If this is not the basin you expect, click on the river further downstream or upstream and delineate again."),
      el("p", { class: "note" }, "Draft only: the project does not change until you save."),
      button("Save and clip database", e => w.edit && S.project.has_basin ? confirmReplace(w) : busy(e.target, "Starting…", async () => {
        if (w.edit) { await api("replace_basin"); w.job = null; w.step = 2; return render(); }
        await api("create_basin", w.info, w.folder);
        w.job = null; w.step = 2; render();
      }), true, { id: "create" }),
    ] : []));
  }
  paint();
  const goTo = button("Show on map", () => { if (has()) { const x = Number(w.lon), y = Number(w.lat); map.fit([x - .25, y - .25, x + .25, y + .25]); } });
  if (w.countries === null) {
    w.countries = [];
    api("picker_countries").then(lines => { w.countries = lines; data.countries = lines; map.draw(); }).catch(report_error);
  }
  requestAnimationFrame(() => map.fit(w.result || w.saved?.bounds ? around(w) : w.view ?? (has() ? [Number(w.lon) - .25, Number(w.lat) - .25, Number(w.lon) + .25, Number(w.lat) + .25] : WORLD)));
  UI.currentMap = map;
  return el("div", { class: "split left" }, el("div", { class: "card stack" }, el("h2", {}, "Outlet (WGS 84)"), lat, lon,
    el("div", { class: "row" }, delineate, goTo), note, summary, w.edit ? null : button("← Back", () => { w.step = 0; render(); })), map.node);
}
function confirmReplace(w) {
  const n = counts(), calculated = n.ok + n.stale;
  const body = el("div", { class: "stack" },
    el("p", {}, `This overwrites the basin of «${S.project.name}» and clips the database again.`),
    el("p", { class: "warn" }, calculated
      ? `The ${calculated} calculated indicator${calculated === 1 ? "" : "s"}, the portfolios and the entered values will be cleared, because they depend on the basin.`
      : "The portfolios and the entered values will be cleared, because they depend on the basin."),
    el("p", { class: "note" }, "The project information (name, author, description) is kept. If the process fails or is cancelled, the saved basin is not touched."));
  modal("Overwrite the basin?", body, close => button("Overwrite", e => busy(e.target, "Starting…", async () => {
    await api("replace_basin");
    close(); w.job = null; w.step = 2; render();
  }), true));
}
// Draft and saved basin together, with a margin
function around(w) {
  const boxes = [w.result?.bounds, w.saved?.bounds].filter(Boolean);
  const [x0, y0, x1, y1] = [0, 1, 2, 3].map(i => (i < 2 ? Math.min : Math.max)(...boxes.map(b => b[i])));
  const margin = Math.max(x1 - x0, y1 - y0) * .25 + .01;
  return [x0 - margin, y0 - margin, x1 + margin, y1 + margin];
}
function wizardProgress(w) {
  const bar = el("i"), list = el("div", { class: "tasks" }), message = el("p", { class: "note" }, "Clipping every layer of the database to the basin.");
  const cancel = button("Cancel", e => busy(e.target, "Cancelling…", () => api("cancel_basin")));
  const back = button("← Back to the basin", () => { w.step = 1; w.job = null; render(); }, false, { hidden: true });
  const token = UI.token;
  const paint = job => {
    list.replaceChildren(...C.basin_steps.map((label, i) => {
      const done = job.done && !job.error ? true : i < job.step;
      return el("div", { class: `task ${done ? "done" : ""}` }, el("span", {}, label), el("span", {}, done ? "✓ done" : i === job.step && !job.done ? "working…" : "waiting"));
    }));
    bar.style.width = `${(job.done && !job.error ? 1 : job.step / job.total) * 100}%`;
  };
  paint(w.job ?? { step: 0, total: C.basin_steps.length, done: false });
  (async () => {
    while (token === UI.token) {
      const job = await api("basin_progress");
      w.job = job; paint(job);
      if (job.done) {
        if (job.error) { message.className = "warn"; message.textContent = job.error; cancel.hidden = true; back.hidden = false; return; }
        UI.wizard = null; setState(job.state); toast([w.edit ? "Basin saved and database clipped." : "Basin project created.", ...job.warnings].join(" · ")); go("basin"); return;
      }
      await new Promise(resolve => setTimeout(resolve, 400));
    }
  })().catch(report_error);
  return el("div", { class: "card stack", style: "max-width:660px" }, el("h2", {}, "Saving the basin and clipping the database"), el("div", { class: "progress" }, bar), list, message, el("div", { class: "row" }, cancel, back));
}

/* ---------- maps ---------- */
async function projectMap(options) {
  const revision = S.project.revision;
  UI.map ??= await api("map_data");
  if (UI.relief === undefined) {
    UI.relief = null;
    api("relief").then(relief => { if (S.project?.revision === revision && relief) { UI.relief = relief; UI.currentMap?.set({ relief }); } }).catch(report_error);
  }
  const view = new MapView({ data: UI.map, layers: C.layers, layer: "LULC", relief: UI.relief,
    loadLayer: async name => UI.layers[name] ??= await api("layer", name), ...options });
  UI.currentMap = view;
  return view;
}
/* Puts a part that needs Python in its place, if the screen is still the same. */
function later(build) {
  const token = UI.token, place = el("div", { class: "loading" }, "Loading…");
  build().then(node => { if (token === UI.token) place.replaceWith(node); })
    .catch(error => { place.textContent = error.message; });
  return place;
}

/* ---------- basin ---------- */
const BASIN_TABS = { overview: "Overview", cover: "Land cover", climate: "Climate" };
const COVER_VIEWS = { today: "Today", bau: "Business as usual", change: "Change" };
function noBasin() {
  return el("div", { class: "narrow" }, head("Basin", "The project has no basin yet."),
    el("div", { class: "card stack" },
      el("p", {}, "Volumetric benefits are calculated on a basin: choose its outlet on a river, and the app delineates it and clips the global database to it."),
      databaseReady() ? null : el("p", { class: "warn" }, "Connect the global database first (Home screen or Settings)."),
      el("div", { class: "row" }, button("Delineate the basin", e => busy(e.target, "Opening…", editBasin), true, { id: "delineate-new", disabled: !databaseReady() }))));
}
function basinScreen() {
  if (!S.project.has_basin) return noBasin();
  const info = S.project.info;
  UI.basinTab ??= "overview"; UI.cover ??= "today";
  const mapLayer = () => UI.basinTab === "climate" ? "P" : UI.basinTab === "cover" && UI.cover === "bau" ? "LULC_BaU" : "LULC";
  const tabs = el("div", { class: "tabs", role: "tablist" }), panel = el("div", {});
  const paint = () => {
    tabs.replaceChildren(...Object.entries(BASIN_TABS).map(([key, label]) => el("button", { type: "button", role: "tab", "aria-selected": String(UI.basinTab === key),
      onclick: () => { UI.basinTab = key; paint(); UI.currentMap?.show(mapLayer()); } }, label)));
    panel.replaceChildren(UI.basinTab === "overview" ? basinOverview() : later(async () => {
      UI.profile ??= await api("basin_profile");
      return UI.basinTab === "cover" ? landCover(UI.profile.land_cover, () => { paint(); UI.currentMap?.show(mapLayer()); }) : climatePanel(UI.profile.climate);
    }));
  };
  paint();
  return el("div", {},
    head(S.project.name, info.description, button("Edit basin", e => busy(e.target, "Opening…", editBasin)), button("Go to indicators →", () => go("agricultural"), true)),
    el("div", { class: "split basin" }, later(async () => (await projectMap({ layer: mapLayer() })).node),
      el("div", { class: "card basin-side" }, tabs, panel)));
}
function basinOverview() {
  const p = S.project.basin, n = counts();
  const where = el("b", {}, "—");
  const place = stat("Location", where, null, `Database zone ${p.region || "—"}`);
  (UI.profile ? Promise.resolve(UI.profile) : api("basin_profile").then(r => UI.profile = r)).then(({ location: l }) => {
    const countries = l.countries.length > 3 ? [...l.countries.slice(0, 3), `+${l.countries.length - 3}`] : l.countries;
    where.textContent = [countries.join(", "), l.continent].filter(Boolean).join(" · ") || p.region || "—";
  }).catch(report_error);
  return el("div", { class: "stack" },
    el("div", { class: "stats two" }, stat("Basin area", fmt(p.area_m2 / 1e4), "ha"), stat("Forest area", fmt(p.forest_area_m2 / 1e4), "ha"),
      stat("River length", fmt(p.river_length_km, 1), "km"), stat("Lakes and wetlands area", fmt(p.lakes_area_m2 / 1e4), "ha"),
      stat("Population", fmt(p.people), "people"), place),
    el("div", { class: "mini-progress" }, el("span", { class: "note" }, "Indicators"), el("div", { class: "progress" }, el("i", { style: `width:${n.ok / n.total * 100}%` })),
      el("span", { class: "note" }, `${n.ok} of ${n.total}${n.stale ? ` · ${n.stale} outdated` : ""}`)),
    button("See summary", () => go("summary")));
}
/* Hectares of each land cover on the UTM grid of the forest area; shares of their sum. */
function landCover(rows, repaint) {
  if (!rows.length) return el("p", { class: "note" }, "No land cover in the basin.");
  const seg = el("div", { class: "segmented" }, ...Object.entries(COVER_VIEWS).map(([key, label]) =>
    el("button", { type: "button", "aria-pressed": String(UI.cover === key), onclick: () => { UI.cover = key; repaint(); } }, label)));
  const bars = el("div", { class: "cover-bars" }), swatch = r => el("span", {}, el("span", { class: "swatch", style: `background:${r.color}` }), r.label);
  if (UI.cover === "change") {
    const max = Math.max(...rows.map(r => Math.abs(r.bau_ha - r.today_ha)), 1e-9);
    rows.forEach(r => {
      const d = r.bau_ha - r.today_ha, side = d < 0 ? "right" : "left";
      bars.append(swatch(r), el("div", { class: "track" }, el("i", { style: `${side}:50%;width:${Math.abs(d) / max * 50}%;background:var(${d < 0 ? "--dry" : "--ok"})` }), el("span", { class: "axis" })),
        el("span", { class: "num" }, `${d > 0 ? "+" : d < 0 ? "−" : ""}${fmt(Math.abs(d))} ha`, el("small", {}, `${fmt(r.today_ha)} → ${fmt(r.bau_ha)}`)));
    });
  } else {
    const key = UI.cover === "bau" ? "bau_ha" : "today_ha", total = rows.reduce((a, r) => a + r[key], 0) || 1;
    const max = Math.max(...rows.map(r => Math.max(r.today_ha, r.bau_ha)), 1e-9);
    rows.forEach(r => bars.append(swatch(r), el("div", { class: "track" }, el("i", { style: `left:0;width:${r[key] / max * 100}%;background:${r.color}` })),
      el("span", { class: "num" }, `${fmt(r[key])} ha`, el("small", {}, `${fmt(r[key] / total * 100, 1)} %`))));
  }
  const note = UI.cover === "change" ? "Business as usual minus today." : `Area of each land cover in the basin (${UI.cover === "bau" ? "business as usual scenario" : "today"}).`;
  return el("div", { class: "stack" }, seg, bars, el("p", { class: "note" }, note));
}
function climatePanel(c) {
  const aridity = c.p_mm && c.pet_mm ? c.p_mm / c.pet_mm : null;
  const kind = aridity === null ? null : aridity >= .65 ? "humid" : aridity >= .5 ? "dry sub-humid" : aridity >= .2 ? "semi-arid" : "arid";
  return el("div", { class: "stack" },
    el("div", { class: "stats two" },
      stat("Mean annual precipitation", fmt(c.p_mm), "mm/yr", "Mean of the precipitation layer in the basin"),
      stat("Mean annual PET", fmt(c.pet_mm), "mm/yr", "Potential evapotranspiration: mean of its layer in the basin"),
      stat("Aridity index (P / PET)", fmt(aridity, 2), kind, "UNEP: ≥ 0.65 humid; 0.5–0.65 dry sub-humid; 0.2–0.5 semi-arid; < 0.2 arid"),
      stat("Series period", c.start ? `${c.start}–${c.end}` : "—", null, "Full years of the daily series of the project, used in the chart")),
    c.monthly_p ? el("div", {}, el("h3", {}, "Monthly mean (daily series)"), climateChart(c.monthly_p, c.monthly_pet)) : el("p", { class: "note" }, "The project has no precipitation series."),
    el("p", { class: "note" }, "Temperature is not in the database."));
}
function editProject() {
  const info = { ...S.project.info };
  const input = (key, label, props = {}) => field(label, textInput(info[key], { ...props, oninput: e => { info[key] = e.target.value; } }));
  const description = el("textarea", { rows: 3, oninput: e => { info.description = e.target.value; } });
  description.value = info.description;
  const frameworks = [...S.project.frameworks];
  const choice = el("div", {});
  const paintChoice = () => choice.replaceChildren(frameworkChoice(frameworks, paintChoice, S.project.has_basin),
    el("p", { class: "note" }, "Turning a kind of benefit off hides it; its values stay in the project."));
  paintChoice();
  modal("Edit project", el("div", { class: "stack" }, input("name", "Project name *"), input("author", "Author"), input("company", "Organization"),
    input("year", "Accounting year (report only)", { type: "number" }), field("Description", el("div", { class: "input" }, description)), choice),
  close => button("Save", e => busy(e.target, "Saving…", async () => {
    if (!frameworks.length) return toast("Choose at least one kind of benefit.");
    setState(await api("update_info", info));
    if (frameworks.join() !== S.project.frameworks.join()) setState(await api("set_frameworks", frameworks));
    close();
    if (hasFramework("vwba") && !S.project.has_basin) { toast("Delineate the basin to calculate volumetric benefits."); go("basin"); } else render();
  }), true));
}

/* ---------- thematic block ---------- */
function block(view) {
  const b = C.blocks[view], key = UI.tab[view] ??= b.tabs[0].key, a = activity(key), kind = b.portfolio;
  const tabs = el("div", { class: "tabs", role: "tablist" });
  const paintTabs = () => tabs.replaceChildren(...b.tabs.map(tab => {
    const states = Object.keys(activity(tab.key).indicators).map(i => status(i)[0]);
    const mark = states.includes("stale") ? "stale" : states.every(s => s === "ok") ? "ok" : "todo";
    return el("button", { type: "button", role: "tab", "data-tab": tab.key, "aria-selected": String(tab.key === key), title: mark === "ok" ? "Calculated" : mark === "stale" ? "Outdated" : "Not calculated",
      onclick: () => { UI.tab[view] = tab.key; render(); } }, el("i", { class: `mark ${mark}` }), tab.name);
  }));
  paintTabs();
  // Method card: intro, equations and steps of the tab's wiki page (one source for both)
  const page = wikiOf(a.key), equations = el("div", { class: "method-equations" });
  let card = null, chosen = null;      // chosen: label of the estimation method, if the tab has a selector
  const paintEquations = label => {
    chosen = label ?? chosen;
    if (card) equations.replaceChildren(...card.equations.map(wikiBlock), ...(card.options[chosen] ?? []).map(wikiBlock));
  };
  const method = el("div", { class: "card stack method-card" }, el("h2", {}, a.method.title),
    page ? later(async () => {
      card = await api("method_card", page);
      paintEquations();
      return el("div", { class: "wiki-body method-body" }, ...card.intro.map(wikiBlock), equations,
        el("details", { class: "method-steps" }, el("summary", {}, "Calculation steps"), ...card.flow.map(wikiBlock)));
    }) : el("p", { class: "method" }, a.method.body),
    a.links.map(link => el("a", { href: "#", onclick: e => { e.preventDefault(); api("open_link", link.url).catch(report_error); } }, `Open ${link.text}`)),
    wikiOf(a.key) ? el("a", { href: "#", onclick: e => { e.preventDefault(); openWiki(wikiOf(a.key)); } }, "Open in wiki → how it is calculated") : null);
  let map = null, bar = null, form = null;
  if (kind) {
    bar = portfolioBar(kind, preview => {
      map?.set({ overlay: overlayOf(kind, preview) });
      paintTabs(); form?.paintOutputs(); form?.followPortfolio();
    });
  }
  const left = later(async () => {
    const data = await api("activity", key);
    form = activityForm(a, data, paintEquations);
    return form.node;
  });
  const mapPlace = kind ? later(async () => {
    const preview = await api("portfolio", kind, areaToPreview(kind));
    map = await projectMap({ overlay: overlayOf(kind, preview) });
    bar.show(preview);
    return map.node;
  }) : null;
  const chart = key === "cr_seasonal" ? later(async () => {
    const data = await api("activity", key);
    const charts = data.series.length ? el("div", { class: "card stack" }, seasonalCharts(data.series), el("p", { class: "note" }, "From the last calculation (TS_SWY.csv).")) : null;
    return el("div", { class: "stack" }, charts, data.balance ? balancePanel(data.balance) : null);
  }) : null;
  // With a map, the Method card is below it: a link at the top of the form takes the user there
  const toMethod = mapPlace ? el("a", { href: "#", class: "to-method", onclick: e => { e.preventDefault(); method.scrollIntoView({ behavior: "smooth", block: "start" }); } },
    `How it is calculated: ${a.method.title} ↓`) : null;
  return el("div", {}, head(b.title, b.description), bar?.node, tabs,
    el("div", { class: "split block" }, el("div", { class: "stack" }, toMethod, left), el("div", { class: "stack" }, mapPlace, method, chart)));
}
const overlayOf = (kind, preview) => ({ image: preview.image, color: C.colors[kind], label: "Selected pixels" });
/* null = the saved portfolio; a number = preview of that area */
const areaToPreview = kind => Math.abs(UI.area[kind] - S.project.portfolio[AREA_KEY[kind]]) > .01 ? UI.area[kind] : null;

function portfolioBar(kind, changed) {
  const typed = el("input", { type: "number", min: 0, step: "any", "aria-label": "Area (ha)" });
  const slider = el("input", { type: "range", min: 0, max: 1, step: "any", "aria-label": "Area slider", disabled: true });
  const pixels = el("span", { class: "note" }, "Loading the basin pixels…");
  typed.value = String(Math.round(UI.area[kind] * 100) / 100);
  let timer, request = 0, maximum = 0;
  const show = preview => {
    maximum = preview.max_area;
    slider.disabled = false;
    slider.max = String(maximum);
    slider.value = String(Math.min(UI.area[kind], maximum));
    pixels.textContent = `${fmt(preview.pixels)} pixels · maximum ${fmt(maximum)} ha`;
  };
  const preview = async () => {
    const mine = ++request;
    try {
      const data = await api("portfolio", kind, UI.area[kind] > 0 ? UI.area[kind] : null);
      if (mine === request) { show(data); changed(UI.area[kind] > 0 ? data : { ...data, image: null }); }
    } catch (error) { report_error(error); }
  };
  const choose = value => { UI.area[kind] = Math.max(0, value); clearTimeout(timer); timer = setTimeout(preview, 120); };
  slider.addEventListener("input", () => { const v = Math.round(+slider.value); typed.value = String(v); choose(v); });
  slider.addEventListener("change", rail);
  typed.addEventListener("change", () => {
    let value = Number(typed.value) || 0;
    if (maximum && value > maximum) { toast(`Only ${fmt(maximum)} ha are available.`); value = maximum; typed.value = String(value); }
    choose(value); rail();
  });
  const percent = kind === "conservation" ? field("Conservation (%)", textInput(S.project.portfolio.conservation_percent, {
    type: "number", min: 0, max: 100, onchange: e => api("set_conservation_percent", e.target.value).then(setState).catch(report_error),
  }, "%")) : null;
  return { show, node: el("div", { class: "card portfolio" },
    field("Area (ha)", el("div", { class: "input" }, typed, el("span", { class: "unit" }, "ha"))),
    el("div", { class: "stack", style: "gap:2px" }, slider, pixels), percent) };
}

/* What is wrong with a typed number, as actions.parse_inputs checks it ("" = nothing). */
function numberProblem(spec, text) {
  if (spec.type !== "number" || text === "") return "";
  const x = Number(text);
  if (!Number.isFinite(x)) return "Enter a number (decimal point)";
  const range = () => {
    const low = spec.min === null ? "" : `${spec.min_exclusive ? "greater than" : "at least"} ${spec.min}`;
    const high = spec.max === null ? "" : `at most ${spec.max}`;
    return [spec.integer ? "a whole number" : "a number", [low, high].filter(Boolean).join(" and ")].filter(Boolean).join(" ");
  };
  const bad = (spec.integer && !Number.isInteger(x)) || (spec.min !== null && (spec.min_exclusive ? x <= spec.min : x < spec.min))
    || (spec.max !== null && x > spec.max);
  return bad ? `Enter ${range()}` : "";
}
const ORIGIN = { database: ["", "From database"], edited: ["manual", "Edited by you"], user: ["manual", "You enter it"], pending: ["manual", "Pending"] };
function activityForm(a, data, paintEquations = () => {}) {
  const draft = UI.draft[a.key] ??= { raw: {}, edited: new Set(data.fields.filter(f => f.origin === "edited").map(f => f.key)) };
  const raw = {}, reloads = {}, paints = {}, nodes = {};
  // A field with "when" only applies to some options of a choice (actions.applicable_inputs)
  const applies = spec => Object.entries(spec.when ?? {}).every(([key, values]) => values.includes(raw[key]));
  const showApplicable = () => a.inputs.forEach(spec => { nodes[spec.key].hidden = !applies(spec); });
  const ruleError = el("p", { class: "rule-error", hidden: true });
  let calculate = null;
  // Same limits and rules as Python (actions.parse_inputs): Calculate waits until they hold
  function check() {
    let ok = a.inputs.filter(applies).map(spec => paints[spec.key]()).every(Boolean);
    const broken = ok && (a.rules ?? []).find(([left, , right]) => raw[left] !== "" && raw[right] !== "" && Number(raw[left]) > Number(raw[right]));
    const label = key => a.inputs.find(f => f.key === key).label;
    ruleError.hidden = !broken;
    if (broken) { ruleError.textContent = broken[3] ?? `${label(broken[0])} cannot be greater than ${label(broken[2])}`; ok = false; }
    if (calculate) calculate.disabled = !ok;
    return ok;
  }
  const inputs = a.inputs.map(spec => nodes[spec.key] = spec.type === "choice" ? choiceField(spec) : inputField(spec));
  // Estimation method: the fields and the equations of the Method card follow the option
  function choiceField(spec) {
    const loaded = data.fields.find(f => f.key === spec.key);
    raw[spec.key] = draft.raw[spec.key] ?? (loaded.value || String(spec.default));
    const paintFormula = () => paintEquations(spec.options.find(o => o.value === raw[spec.key])?.label);
    const select = el("select", { name: spec.key, "aria-label": spec.label, onchange: e => {
      raw[spec.key] = draft.raw[spec.key] = e.target.value;
      paintFormula(); showApplicable(); check();
    } }, spec.options.map(o => el("option", { value: o.value, selected: o.value === raw[spec.key] }, o.label)));
    paints[spec.key] = () => true;
    paintFormula();
    return field(spec.label, select, null, el("span", { class: "hint" }, "Its equations are shown in the Method card."));
  }
  function inputField(spec) {
    const loaded = data.fields.find(f => f.key === spec.key);
    raw[spec.key] = draft.raw[spec.key] ?? loaded.value;
    const origin = draft.raw[spec.key] !== undefined ? (spec.source ? "edited" : "user") : loaded.origin;
    const badge = el("span", {});
    const paintBadge = o => { badge.className = `badge ${ORIGIN[o][0]}`; badge.textContent = ORIGIN[o][1]; };
    paintBadge(origin);
    const error = el("span", { class: "error", hidden: true });
    const short = v => spec.type === "number" && v !== "" && origin === "database" ? String(+(+v).toFixed(4)) : v;
    const input = textInput(short(raw[spec.key]), {
      name: spec.key, inputmode: spec.type === "number" ? "decimal" : "text",
      placeholder: spec.type === "fractions" ? "e.g. 0.4; 0.6" : "",
      oninput: e => {
        raw[spec.key] = draft.raw[spec.key] = e.target.value.trim();
        if (spec.source) draft.edited.add(spec.key);
        paintBadge(spec.source ? "edited" : "user");
        check();
      },
    }, spec.unit === "-" ? "" : spec.unit);      // "-": dimensionless, no unit box
    // The error is painted here; check() of the form also blocks Calculate
    paints[spec.key] = () => { const message = numberProblem(spec, raw[spec.key] ?? ""); error.hidden = !message; error.textContent = message; return !message; };
    const fromDatabase = async () => {
      const value = await api("field_value", a.key, spec.key, raw, a.portfolio ? UI.area[a.portfolio] : null);
      raw[spec.key] = value; delete draft.raw[spec.key]; draft.edited.delete(spec.key);
      input.querySelector("input").value = spec.type === "number" ? String(+(+value).toFixed(4)) : value;
      paintBadge("database"); summary.hidden = true; check();
    };
    if (spec.source) reloads[spec.key] = fromDatabase;
    const reload = spec.source ? el("button", { class: "linkish", type: "button", title: "Take the value from the database again",
      onclick: e => busy(e.target, "…", async () => { await fromDatabase(); await canopyFollows(spec.key); }) }, "⟳ Database") : null;
    const summary = el("span", { class: "hint", hidden: true });
    // Series: a CSV with the format of the project series (02-Biophysic/P.csv), checked and copied by Python
    const choose = spec.type === "series" ? el("button", { class: "linkish", type: "button", title: "Choose a CSV file with the format of the project series (02-Biophysic/P.csv)",
      onclick: e => busy(e.target, "…", async () => {
        const chosen = await api("choose_series", a.key, spec.key);
        if (!chosen) return;
        raw[spec.key] = draft.raw[spec.key] = chosen.value;
        input.querySelector("input").value = chosen.value; check();
        if (spec.source) draft.edited.add(spec.key);
        paintBadge(spec.source ? "edited" : "user");
        summary.textContent = chosen.summary; summary.hidden = false;
        await canopyFollows(spec.key);
      }) }, "Choose CSV…") : null;
    const hint = loaded.message && origin === "pending" ? el("span", { class: "hint" }, a.portfolio ? `${loaded.message}. It is filled when you calculate.` : loaded.message) : null;
    return field(spec.label, input, el("span", { class: "row" }, choose, reload, badge), error, summary, hint);
  }
  showApplicable();
  // Values that depend on the portfolio follow the area on the map, unless the user changed them
  let following = 0;
  async function followPortfolio() {
    const mine = ++following;
    if (!(UI.area[a.portfolio] > 0)) return;          // no portfolio to follow
    for (const spec of a.inputs.filter(f => C.portfolio_sources.includes(f.source) && !draft.edited.has(f.key))) {
      if (mine !== following) return;                 // the area changed again
      try { await reloads[spec.key](); } catch (error) { if (mine === following) report_error(error); }
    }
  }
  // The canopy storage from the database is made from the precipitation of the form
  async function canopyFollows(key) {
    const canopy = a.inputs.find(f => f.source === "series_cs");
    if (key === "precipitation" && canopy && !draft.edited.has(canopy.key)) await reloads[canopy.key]?.();
  }
  const outputs = el("div", { class: "stack" });
  const paintOutputs = () => outputs.replaceChildren(...Object.entries(a.indicators).map(([key, name]) => {
    const value = S.project.indicators[key].value;
    return el("div", { class: "result-big" }, el("div", { class: "row between" }, el("span", {}, name), chip(key)), el("b", { "data-result": key }, value === null ? "—" : fmt(value)), ` ${a.unit}`);
  }));
  paintOutputs();
  const done = Object.keys(a.indicators).every(key => S.project.indicators[key].value !== null);
  const run = e => busy(e.target, "Calculating…", async () => {
    const area = a.portfolio ? UI.area[a.portfolio] : null;
    const answer = await api("calculate", a.key, raw, [...draft.edited], area);
    delete UI.draft[a.key];
    setState(answer.state);
    if (a.portfolio) UI.area[a.portfolio] = S.project.portfolio[AREA_KEY[a.portfolio]];
    toast(answer.warnings.length ? answer.warnings.join(" · ") : "Calculated.");
    render();
  });
  calculate = button(done ? "Recalculate" : "Calculate", run, true, { id: "calculate" });
  check();
  return { paintOutputs, followPortfolio, node: el("div", { class: "card stack" },
    el("dl", { class: "facts" }, el("dt", {}, "Sub-activities"), el("dd", {}, a.sub_activities), el("dt", {}, "Volumetric objective"), el("dd", {}, a.objective)),
    ...inputs, ruleError, calculate, el("h2", {}, "Outputs"), outputs) };
}

/* ---------- summary ---------- */
function summary() {
  const vwba = hasFramework("vwba") && S.project.has_basin, wqba = hasFramework("wqba");
  const n = vwba ? counts() : { ok: 0, stale: 0, total: 0 };
  // Only the indicators with a result, unless the user asks for all of them
  const all = Boolean(UI.summaryAll);
  const shown = key => all || S.project.indicators[key].value !== null;
  const rows = Object.entries(C.blocks).flatMap(([view, b]) => {
    const items = b.tabs.flatMap(tab => Object.entries(activity(tab.key).indicators).filter(([key]) => shown(key)).map(([key, name]) => {
      const value = S.project.indicators[key].value;
      return el("tr", { class: "clickable", tabindex: 0, onclick: () => openTab(tab.key), onkeydown: e => { if (e.key === "Enter") openTab(tab.key); } },
        el("td", {}, el("b", {}, name), tab.name === name ? null : el("div", { class: "note" }, tab.name)),
        el("td", {}, el("span", { class: "badge" }, indicatorInfo(key).appendix)),
        el("td", { class: "num" }, value === null ? "—" : fmt(value)),
        el("td", { class: "note" }, activity(tab.key).unit),
        el("td", {}, chip(key)));
    }));
    return items.length ? [el("tr", { class: "group-row" }, el("th", { colspan: 5 }, `${b.title} · ${counts(view).ok} of ${counts(view).total}`)), ...items] : [];
  });
  const toggle = n.total > n.ok ? button(all ? "Show only calculated" : `Show all ${n.total} indicators`, () => { UI.summaryAll = !all; render(); }) : null;
  const loads = S.project.wqb_totals ?? [];
  const cards = el("div", { class: "stats" },
    vwba ? stat("Volumetric indicators", `${n.ok} of ${n.total}`, n.stale ? `${n.stale} outdated` : "calculated") : null,
    wqba ? stat("Water quality benefits", fmt(S.project.wqb.length), S.project.wqb.length === 1 ? "benefit" : "benefits") : null,
    ...(wqba ? loads.slice(0, 2).map(t => stat(`${wqbCatalog().pollutants[t.pollutant]}${t.constituent ? ` · ${t.constituent}` : ""}, ${wqbCatalog().indicators[t.indicator].toLowerCase()}`,
      wqbValue(t.value, t.unit), t.unit)) : []));
  return el("div", {},
    head("Summary", "Results of the project. Click a row to open it.",
      button("Export CSV", e => busy(e.target, "Saving…", async () => { const path = await api("export_csv"); if (path) toast(`Saved: ${path}`); })),
      reportable() ? button("Create report →", () => go("report"), true) : null),
    el("div", { class: "stack" },
      cards,
      vwba ? el("div", { class: "row between" }, el("h2", {}, "Volumetric benefits (VWBA)"), toggle) : null,
      vwba ? (rows.length ? el("div", { class: "card table-card" }, el("table", {},
        el("thead", {}, el("tr", {}, el("th", {}, "Indicator"), el("th", {}, "Appendix"), el("th", { class: "num" }, "Result"), el("th", {}, "Unit"), el("th", {}, "Status"))),
        el("tbody", {}, rows)))
        : el("p", { class: "note" }, "No indicator calculated yet. Open a block of the Volumetric step to calculate one.")) : null,
      wqba ? wqbSummary() : null));
}

/* ---------- report: configuration only, as in MATLAB (App_4) ---------- */
// Volumetric sections: VWBA, the basin and a result; water quality: at least one benefit
// (the same rule as actions.create_report)
const reportVolumetric = () => hasFramework("vwba") && S.project.has_basin && C.indicators.some(i => S.project.indicators[i.key].value !== null);
const reportable = () => Boolean(S.project) && (reportVolumetric() || (hasFramework("wqba") && S.project.wqb.length > 0));
function reportOptions() {
  const saved = S.project.report ?? {};
  const available = key => S.project.indicators[key].value !== null;
  UI.report ??= {
    metrics: false, metric: [false, false, false, false], endowment: DEFAULT_ENDOWMENT, own_total: false, total: "", bio: false, carbon: false, ...saved,
    // As in MATLAB, an indicator is included by default when it has a result
    include: Object.fromEntries(C.indicators.map(i => [i.key, available(i.key) && saved.include?.[i.key] !== false])),
  };
  // Water quality benefits: included unless they were left out last time (new ones are included)
  UI.report.wqb = Object.fromEntries(S.project.wqb.map(b => [b.id, (UI.report.wqb ?? saved.wqb)?.[b.id] !== false]));
  return UI.report;
}
// People who benefit = volume / (consumption × 365). Default and its reference: wiki "Method parameters"
const DEFAULT_ENDOWMENT = "150";
function endowmentField(r) {
  const reset = button(`Use ${DEFAULT_ENDOWMENT}`, () => { r.endowment = DEFAULT_ENDOWMENT; render(); }, false,
    { hidden: Number(r.endowment) === Number(DEFAULT_ENDOWMENT), title: "Back to the default value" });
  const input = textInput(r.endowment, { type: "number", min: 0, oninput: e => { r.endowment = e.target.value; reset.hidden = Number(r.endowment) === Number(DEFAULT_ENDOWMENT); } }, "L/day");
  return field("Per capita water consumption", el("div", { class: "row" }, input, reset), null,
    el("span", { class: "hint" }, `Default ${DEFAULT_ENDOWMENT} L/person/day: WHO considers about 100 enough for basic needs and usual domestic use is 150–300. `,
      el("a", { href: "#", onclick: e => { e.preventDefault(); openWiki("data-parameters"); } }, "Why this value")));
}
function report() {
  const r = reportOptions();
  const box = (label, checked, change, props = {}) => el("input", { type: "checkbox", checked, "aria-label": label, onchange: e => change(e.target.checked), ...props });
  const option = (label, checked, change, strong) => el("label", { class: "check" }, box(label, checked, change), el("span", {}, strong ? el("b", {}, label) : label));
  const indicators = el("div", { class: "card table-card" }, el("table", {},
    el("thead", {}, el("tr", {}, el("th", {}, "Activity"), el("th", {}, "Indicator"), el("th", { class: "center" }, "Result available"), el("th", { class: "center" }, "Include in report"))),
    el("tbody", {}, C.indicators.map(i => el("tr", {},
      el("td", {}, i.activity), el("td", {}, i.name),
      el("td", { class: "center" }, S.project.indicators[i.key].value === null ? "—" : isStale(i.key) ? el("span", { class: "chip stale" }, "Outdated") : "✓"),
      el("td", { class: "center" }, box(`Include ${i.name}`, r.include[i.key] && S.project.indicators[i.key].value !== null, v => { r.include[i.key] = v; },
        // Only indicators with a result can enter the report
        { "data-include": i.key, disabled: S.project.indicators[i.key].value === null, title: S.project.indicators[i.key].value === null ? "Calculate this indicator to include it" : "" })))))));
  const metrics = el("fieldset", { class: "stack", disabled: !r.metrics },
    el("p", { class: "note" }, "Freshwater metrics are estimated using the global databases recommended by the Freshwater Metrics Guidance for 2030 Goals."),
    endowmentField(r),
    el("table", {}, el("thead", {}, el("tr", {}, el("th", {}, "Metric"), el("th", { class: "center" }, "Include in report"))),
      el("tbody", {}, C.metrics.map((m, i) => el("tr", {}, el("td", {}, m), el("td", { class: "center" }, box(m, r.metric[i], v => { r.metric[i] = v; })))))),
    option("Enter the volume of water with which you want to estimate the metric (m³/year)", r.own_total, v => { r.own_total = v; render(); }),
    textInput(r.total, { type: "number", min: 0, disabled: !r.own_total, "aria-label": "Own total volume", oninput: e => { r.total = e.target.value; } }, "m³/yr"));
  const create = (format, label, primary) => button(label, e => busy(e.target, "Creating…", async () => { const path = await api("report", r, format); toast(`Report created: ${path}`); }), primary, { id: `export-${format}` });
  const stale = C.indicators.filter(i => isStale(i.key)).length;
  const volumetric = reportVolumetric(), quality = hasFramework("wqba");
  const benefits = quality ? el("div", { class: "card table-card" }, el("table", {},
    el("thead", {}, el("tr", {}, el("th", {}, "Activity"), el("th", {}, "Pollutant"), el("th", {}, "Indicator"), el("th", { class: "num" }, "Result"), el("th", { class: "center" }, "Include in report"))),
    el("tbody", {}, S.project.wqb.length ? S.project.wqb.map(b => el("tr", {},
      el("td", {}, b.names.activity), el("td", {}, wqbPollutant(b)), el("td", {}, b.names.indicator),
      el("td", { class: "num" }, `${wqbValue(b.value, b.unit)} ${b.unit}`),
      el("td", { class: "center" }, box(`Include ${b.names.activity}`, r.wqb[b.id], v => { r.wqb[b.id] = v; }, { "data-include-wqb": b.id }))))
      : el("tr", {}, el("td", { colspan: 5, class: "note" }, "No water quality benefits yet."))))) : null;
  const sections = [volumetric ? "watershed description, location, volumetric benefits, metrics for rivers, wetlands and people, and areas important for biodiversity" : null,
    quality ? "water quality benefits and their total loads" : null].filter(Boolean).join("; ");
  return el("div", { class: "narrow" },
    head("Report", `Select what goes into the report: ${sections}.`),
    el("div", { class: "stack" },
      volumetric && stale ? el("div", { class: "card warn" }, `${stale} results are outdated. Recalculate them before sharing the report.`) : null,
      volumetric && quality ? el("h2", {}, "Volumetric benefits (VWBA)") : null,
      !volumetric && hasFramework("vwba") ? el("div", { class: "card note" }, "The volumetric sections (indicators, freshwater metrics, biodiversity and carbon) appear here when at least one indicator is calculated.") : null,
      volumetric ? indicators : null,
      volumetric ? el("div", { class: "card stack" }, option("The Nature Conservancy - Impact Metrics", r.metrics, v => { r.metrics = v; render(); }, true), metrics) : null,
      volumetric ? el("div", { class: "card stack" },
        option("Areas of biodiversity importance", r.bio, v => { r.bio = v; }, true),
        el("p", { class: "hint" }, "Adds a table with the share of the basin in five classes of global importance for conserving terrestrial biodiversity (Jung et al. 2021): from very high (top 20 % of the world) to very low."),
        option("Total carbon equivalent storage", r.carbon, v => { r.carbon = v; }, true),
        el("p", { class: "hint" }, "Adds the climate mitigation (t CO₂e/yr) of the portfolio areas: conservation, reforestation and agricultural practices, each area times the factor of Naturebase (TNC) for the countries of the basin, weighted by their share of the basin area.")) : null,
      quality && volumetric ? el("h2", {}, "Water quality benefits (WQBA)") : null,
      benefits,
      quality ? el("p", { class: "hint" }, "The report lists each benefit with its result, and the total load of each pollutant and indicator. Percent reductions are not added.") : null,
      el("a", { href: "#", onclick: e => { e.preventDefault(); openWiki("report"); } }, "Open in wiki → how the report is made"),
      el("div", { class: "export-bar" }, el("span", { class: "note" }, "The report is saved in the folder 04-Report of the project."),
        create("html", "Export HTML"), create("pdf", "Export PDF", true))));
}

/* ---------- wiki: pages of config/wiki, as blocks from Python (core/wiki.py) ---------- */
const wikiOf = key => C.wiki.find(p => p.activity === key)?.id;
const openWiki = id => { UI.wikiPage = id; go("wiki"); };
/* LaTeX drawn by KaTeX (vendor/katex); only the wiki's own .md reach it, with trust off. */
function wikiMath(tex, display) {
  const node = el(display ? "div" : "span", { class: display ? "wiki-equation-scroll" : "wiki-math" });
  tex = tex.replace(/(\d),(?=\d{3}\b)/g, "$1{,}");    // 1,234: thousands separator without a space
  katex.render(tex, node, { displayMode: display, throwOnError: false, trust: false });
  return display ? el("div", { class: "wiki-equation" }, node) : node;   // the grid item must not scroll (see estilos.css)
}
function wikiSpans(spans) {
  return spans.map(([kind, text, target]) => {
    if (kind === "b") return el("b", {}, text);
    if (kind === "math") return wikiMath(text, false);
    if (kind === "code") return el("code", {}, text);
    if (kind === "link") return target.startsWith("wiki:")
      ? el("a", { href: "#", onclick: e => { e.preventDefault(); openWiki(target.slice(5)); } }, text)
      : el("a", { href: "#", title: target, onclick: e => { e.preventDefault(); api("open_link", target).catch(report_error); } }, `${text} ↗`);
    return text;
  });
}
function wikiBlock(b) {
  if (b.type === "heading") return el(b.level <= 1 ? "h1" : b.level === 2 ? "h2" : "h3", {}, wikiSpans(b.text));
  if (b.type === "paragraph") return el("p", {}, wikiSpans(b.text));
  if (b.type === "note") return el("p", { class: "wiki-note" }, wikiSpans(b.text));
  if (b.type === "list") return el(b.ordered ? "ol" : "ul", {}, b.items.map(item => el("li", {}, wikiSpans(item))));
  if (b.type === "equation") return wikiMath(b.tex, true);
  if (b.type === "table") return el("div", { class: "wiki-table" }, el("div", { class: "wiki-table-scroll" }, el("table", {},
    el("thead", {}, el("tr", {}, b.header.map(c => el("th", {}, wikiSpans(c))))),
    el("tbody", {}, b.rows.map(r => el("tr", {}, r.map(c => el("td", {}, wikiSpans(c)))))))));   // overflow only in the child (see estilos.css)
  if (b.type === "flow") return el("ol", { class: "wiki-flow" }, b.steps.map(step => el("li", {}, el("b", {}, wikiSpans(step.title)), el("span", {}, wikiSpans(step.text)))));
  return null;
}
function wikiScreen() {
  const id = UI.wikiPage ??= C.wiki[0].id;
  const groups = [...new Set(C.wiki.map(p => p.group))];
  // Each column scrolls on its own; the index keeps its position when another page opens
  // Groups fold; the group of the page shown is always open, the others stay as the user left them
  const here = C.wiki.find(p => p.id === id)?.group;
  UI.wikiOpen ??= new Set(["Overview"]);
  UI.wikiOpen.add(here);
  const index = el("nav", { class: "card wiki-index", onscroll: e => { UI.wikiIndexScroll = e.currentTarget.scrollTop; } }, groups.map(g => el("details", {
      open: UI.wikiOpen.has(g), ontoggle: e => { if (e.currentTarget.open) UI.wikiOpen.add(g); else UI.wikiOpen.delete(g); } },
    el("summary", { class: "project-kicker" }, g),
    C.wiki.filter(p => p.group === g).map(p => el("button", { class: "nav", type: "button", "aria-current": p.id === id ? "page" : undefined, onclick: () => openWiki(p.id) }, el("span", { class: "label" }, p.title))))));
  // The card is fixed and only its content loads, so the layout does not jump between pages
  const article = el("article", { class: "card wiki-page" }, later(async () => {
    const page = await api("wiki_page", id);
    const blocks = page.blocks.map(wikiBlock);
    const activity = page.activity && S.project ? button("Go to this calculation →", () => openTab(page.activity), true) : null;
    return el("div", { class: "wiki-body" }, ...blocks, activity);
  }));
  requestAnimationFrame(() => { index.scrollTop = UI.wikiIndexScroll ?? 0; });
  return el("div", { class: "split left wiki" }, index, article);
}

/* ---------- start ---------- */
const SCREENS = { home, new: newProject, basin: basinScreen, summary, report, wiki: wikiScreen, wqb: wqbScreen, "wqb-edit": wqbEditor };
function render() {
  let name = route();
  if ((!SCREENS[name] && !C.blocks[name]) || (!S.project && name !== "new" && name !== "wiki")) name = "home";
  // Screens of a framework the project does not account for, or that need the basin
  if (S.project && (C.blocks[name] || name === "basin") && !hasFramework("vwba")) name = "summary";
  if (S.project && C.blocks[name] && !S.project.has_basin) name = "basin";
  if (S.project && name === "report" && !reportable()) name = "summary";
  if (S.project && name.startsWith("wqb") && !hasFramework("wqba")) name = "summary";
  // A water quality benefit calculated but not saved: ask before leaving the editor
  if (UI.wqbPending && name !== "wqb-edit") {
    const target = name;
    location.hash = "wqb-edit";
    modal("Leave without saving?", el("p", {}, "The water quality benefit was calculated but not saved. If you leave, it is lost."),
      close => button("Leave without saving", () => { close(); UI.wqbPending = false; UI.wqb = null; go(target); }, true));
    return;
  }
  const isBlock = Boolean(C.blocks[name]);
  const main = document.getElementById("main");
  const scroll = main.dataset.route === name ? main.scrollTop : 0;
  UI.token += 1;
  UI.currentMap = null;
  tip(null);
  rail();
  main.replaceChildren(isBlock && S.project ? block(name) : SCREENS[name]());
  main.dataset.route = name;
  main.scrollTop = scroll;
  assistant.context(name);
}
async function start() {
  try {
    C = await api("boot");
    setState(C.state);
  } catch (error) {
    document.getElementById("main").textContent = `The app could not start: ${error.message}`;
    return;
  }
  addEventListener("hashchange", render);
  render();
  loadStatus();
}
if (window.pywebview?.api?.boot) start();
else addEventListener("pywebviewready", start, { once: true });
