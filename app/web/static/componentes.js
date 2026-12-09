/* Utilities, Python bridge, map (canvas) and charts. All text goes through text nodes. */
"use strict";

/* ---------- Python ---------- */
async function api(name, ...args) {
  const answer = await window.pywebview.api[name](...args);
  if (!answer.ok) throw new Error(answer.error);
  return answer.data;
}

/* ---------- DOM ---------- */
function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (value === undefined || value === null || value === false) continue;
    if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else if (key === "class") node.className = value;
    else if (key === "style") node.style.cssText = value;
    else if (key in node && typeof value !== "string") node[key] = value;
    else node.setAttribute(key, value);
  }
  node.append(...children.flat(Infinity).filter(c => c !== null && c !== undefined && c !== false));
  return node;
}
const fmt = (v, digits = 0) => v === null || v === undefined || v === "" || Number.isNaN(+v) ? "—"
  : (+v).toLocaleString("en-US", { maximumFractionDigits: digits, minimumFractionDigits: digits });

let toastTimer;
function toast(text) {
  const box = document.getElementById("toast");
  box.textContent = text;
  box.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { box.hidden = true; }, Math.max(5000, 60 * String(text).length));
}
const report_error = error => toast(error.message || String(error));
function tip(event, text) {
  const box = document.getElementById("tip");
  if (!text) { box.hidden = true; return; }
  box.textContent = text;
  box.hidden = false;
  box.style.left = Math.min(event.clientX + 14, innerWidth - box.offsetWidth - 8) + "px";
  box.style.top = Math.max(event.clientY - box.offsetHeight - 10, 8) + "px";
}
/* Disables a button while an action runs; errors are shown to the user. */
async function busy(button, text, action) {
  const label = button.textContent;
  button.disabled = true;
  button.textContent = text;
  try { return await action(); } catch (error) { report_error(error); return undefined; }
  finally { button.disabled = false; button.textContent = label; }
}

/* ---------- map: Leaflet with base maps; our layers are drawn on top ---------- */
// Tile base maps (Web Mercator), all from Esri: free with attribution and no key.
// Not used: Google (its terms need a paid key), OpenStreetMap's servers (they reject
// pages opened from a file, without Referer) and CARTO (now asks for an API key).
const BASEMAPS = {
  satellite: { label: "Satellite (Esri)", url: "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    attribution: "Tiles &copy; Esri &mdash; Esri, Maxar, Earthstar Geographics, GIS User Community", maxNativeZoom: 18 },
  hybrid: { label: "Satellite with labels (Esri)", url: "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    labels: "https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}",
    attribution: "Tiles &copy; Esri &mdash; Esri, Maxar, Earthstar Geographics, GIS User Community", maxNativeZoom: 18 },
  topo: { label: "Topographic (Esri)", url: "https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}",
    attribution: "Tiles &copy; Esri &mdash; Esri, HERE, Garmin, FAO, NOAA, USGS, OpenStreetMap contributors", maxNativeZoom: 18 },
  streets: { label: "Streets (Esri)", url: "https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}",
    attribution: "Tiles &copy; Esri &mdash; Esri, HERE, Garmin, USGS, NGA, OpenStreetMap contributors", maxNativeZoom: 18 },
  light: { label: "Light gray (Esri)", url: "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}",
    labels: "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Reference/MapServer/tile/{z}/{y}/{x}",
    attribution: "Tiles &copy; Esri &mdash; Esri, HERE, Garmin, OpenStreetMap contributors", maxNativeZoom: 16 },
  relief: { label: "Relief (offline)" },          // shaded relief from the database, no internet needed
};
const DEFAULT_BASEMAP = "satellite";
function savedBasemap() {
  try { const v = localStorage.getItem("vwba.basemap"); return BASEMAPS[v] ? v : DEFAULT_BASEMAP; } catch { return DEFAULT_BASEMAP; }
}
function saveBasemap(name) { try { localStorage.setItem("vwba.basemap", name); } catch { /* storage off */ } }
let offlineNoticed = false;

/* Our images are on a latitude/longitude grid; the base maps are Web Mercator.
   Each image is warped row by row (nearest row) so its pixels fall in place. */
const MAX_LAT = 85.05;
const mercY = lat => Math.log(Math.tan(Math.PI / 4 + Math.max(-MAX_LAT, Math.min(MAX_LAT, lat)) * Math.PI / 360));
const warped = new Map();
function warp(url, bounds) {
  const key = `${bounds.join(",")}|${url}`;
  if (!warped.has(key)) {
    warped.set(key, new Promise((resolve, reject) => {
      const picture = new Image();
      picture.onerror = () => reject(new Error("The map image could not be read"));
      picture.onload = () => {
        const [, south, , north] = bounds, w = picture.naturalWidth, h = picture.naturalHeight;
        const top = mercY(north), bottom = mercY(south);
        const canvas = document.createElement("canvas");
        canvas.width = w; canvas.height = h;
        const ctx = canvas.getContext("2d");
        ctx.imageSmoothingEnabled = false;
        for (let j = 0; j < h; j++) {
          const y = top - (j + .5) / h * (top - bottom);
          const lat = (2 * Math.atan(Math.exp(y)) - Math.PI / 2) * 180 / Math.PI;
          const row = Math.min(h - 1, Math.max(0, Math.floor((north - lat) / (north - south) * h)));
          ctx.drawImage(picture, 0, row, w, 1, 0, j, w, 1);
        }
        canvas.toBlob(blob => resolve(URL.createObjectURL(blob)));
      };
      picture.src = url;
    }));
    if (warped.size > 40) warped.delete(warped.keys().next().value);
  }
  return warped.get(key);
}
const box = ([west, south, east, north]) => [[Math.max(-MAX_LAT, south), west], [Math.min(MAX_LAT, north), east]];
const latlngs = parts => (parts ?? []).map(part => part.map(([lon, lat]) => [lat, lon]));

class MapView {
  /* options: data (map_data: bounds, rows, cols, basin, rivers, outlet, saved, marker, countries),
     layer, layers {name: label}, loadLayer(name) -> Promise, relief -> {image, bounds},
     overlay -> {image, color, label}, onClick(lon, lat), onView([west, south, east, north]) */
  constructor(options) {
    this.o = options;
    this.layer = null;
    this.timer = null;
    this.images = {};                                   // slot -> {url, layer}
    // inline position: Leaflet sets "relative" on a container it cannot measure yet (not in the page)
    this.holder = el("div", { class: "map-canvas", "aria-label": "Map", style: "position:absolute;inset:0" });
    this.legend = el("div", { class: "map-box legend", hidden: true });
    this.readout = el("div", { class: "map-box readout" }, "Move over the map");
    const tool = (title, text, action) => el("button", { class: "btn", type: "button", title, onclick: action }, text);
    const tools = el("div", { class: "map-tools" }, tool("Zoom in", "+", () => this.map.zoomIn()),
      tool("Zoom out", "−", () => this.map.zoomOut()), tool("Fit basin", "⤢", () => { this.touched = false; this.fit(); }));
    const base = el("select", { "aria-label": "Base map", onchange: e => { saveBasemap(e.target.value); this.base(e.target.value); } },
      Object.entries(BASEMAPS).map(([key, b]) => el("option", { value: key }, b.label)));
    base.value = savedBasemap();
    this.baseSelect = base;
    const boxes = [el("label", {}, "Base map ", base)];
    if (options.layers) {
      const select = el("select", { "aria-label": "Layer", onchange: e => this.show(e.target.value) },
        options.data.layers.map(name => el("option", { value: name }, options.layers[name])));
      select.value = options.layer;
      this.layerSelect = select;
      boxes.push(el("label", {}, "Layer ", select));
    }
    this.node = el("div", { class: "map" }, this.holder, tools, el("div", { class: "map-box layers" }, ...boxes), this.legend, this.readout);
    this.map = L.map(this.holder, { zoomControl: false, attributionControl: true, preferCanvas: true, worldCopyJump: false,
      zoomSnap: .25, wheelPxPerZoomLevel: 90, minZoom: 1,
      fadeAnimation: false });   // tiles appear at once (lighter on PCs without a GPU)
    this.map.attributionControl.setPrefix(false);
    this.vectors = L.layerGroup().addTo(this.map);
    this.map.createPane("images").style.zIndex = 350;      // above tiles, below vectors
    this.bind();
    this.base(base.value);
    new ResizeObserver(() => {
      const [w, h] = this.size();
      if (!w || !h) return;
      this.map.invalidateSize({ pan: false });
      // Until the user moves the map, keep the chosen extent in view when the layout changes
      if (!this.touched) this.fit(this.pending ?? this.extent);
    }).observe(this.node);
    if (options.layer) this.show(options.layer);
    this.draw();
  }
  size() { return [this.holder.clientWidth, this.holder.clientHeight]; }
  base(name) {
    for (const layer of this.tiles ?? []) layer.remove();
    this.tiles = [];
    this.basemap = name;
    const b = BASEMAPS[name];
    if (b.url) {
      const options = { attribution: b.attribution, subdomains: b.subdomains ?? "abc", maxNativeZoom: b.maxNativeZoom, maxZoom: 21, detectRetina: false };
      const tiles = L.tileLayer(b.url, options).addTo(this.map);
      let loaded = 0, failed = 0;
      tiles.on("tileload", () => { loaded += 1; });
      tiles.on("tileerror", () => {
        failed += 1;
        // No internet (or a proxy that blocks the server): use the offline relief instead
        if (failed >= 6 && !loaded && this.basemap === name) {
          this.baseSelect.value = "relief"; this.base("relief");
          if (!offlineNoticed) { offlineNoticed = true; toast("The base map could not be downloaded (no internet?). Showing the offline relief."); }
        }
      });
      this.tiles.push(tiles);
      if (b.labels) this.tiles.push(L.tileLayer(b.labels, { ...options, attribution: "" }).addTo(this.map));
    }
    this.draw();
  }
  async show(name) {
    this.wanted = name;
    if (this.layerSelect) this.layerSelect.value = name;
    try {
      const layer = await this.o.loadLayer(name);
      if (this.wanted === name) { this.layer = layer; this.draw(); }
    } catch (error) { report_error(error); }
  }
  set(changes) { Object.assign(this.o, changes); this.draw(); }
  fit(bounds = this.o.data.bounds) {
    const [w, h] = this.size();
    if (!w || !h || !bounds) { this.pending = bounds; return; }
    this.pending = null;
    this.extent = bounds;
    // room for the boxes: base map and layer (top left), legend and readout (bottom)
    this.map.fitBounds(box(bounds), { paddingTopLeft: [24, 90], paddingBottomRight: [24, 56], animate: false });
  }
  cell(lon, lat) {
    const { rows, cols, bounds } = this.o.data;
    if (!rows || !bounds) return null;
    const c = Math.floor((lon - bounds[0]) / (bounds[2] - bounds[0]) * cols);
    const r = Math.floor((bounds[3] - lat) / (bounds[3] - bounds[1]) * rows);
    return c >= 0 && c < cols && r >= 0 && r < rows ? r * cols + c : null;
  }
  describe(lon, lat) {
    let text = `${lat.toFixed(4)}°, ${lon.toFixed(4)}°`;
    const i = this.cell(lon, lat), layer = this.layer;
    const value = i === null ? null : layer?.values?.[i];
    if (value === null || value === undefined) return text;
    const found = layer.legend.classes?.find(c => c.value === value);
    return `${text} · ${found ? found.label : fmt(value)}`;
  }
  bind() {
    this.map.on("mousemove", e => { const p = e.latlng.wrap(); this.readout.textContent = this.describe(p.lng, p.lat); });
    this.map.on("click", e => { const p = e.latlng.wrap(); this.o.onClick?.(p.lng, p.lat); });
    // Tells the screen where the map is looking, once it stops moving
    this.map.on("moveend", () => {
      if (!this.o.onView) return;
      clearTimeout(this.timer);
      this.timer = setTimeout(() => {
        if (!this.node.isConnected) return;
        const b = this.map.getBounds();
        this.o.onView([b.getWest(), b.getSouth(), b.getEast(), b.getNorth()]);
      }, 350);
    });
    if (this.o.onClick) this.holder.classList.add("picking");
    for (const event of ["pointerdown", "wheel"]) this.holder.addEventListener(event, () => { this.touched = true; }, { passive: true });
  }
  /* One image per slot (relief, layer, overlay), replaced only when it changes */
  image(slot, url, bounds, opacity, crisp) {
    const old = this.images[slot];
    if (!url || !bounds) { old?.layer?.remove(); delete this.images[slot]; return; }
    if (old && old.url === url && old.bounds === bounds.join()) { old.layer?.setOpacity(opacity); return; }
    old?.layer?.remove();
    const item = { url, bounds: bounds.join(), layer: null };
    this.images[slot] = item;
    warp(url, bounds).then(warpedUrl => {
      if (this.images[slot] !== item) return;
      item.layer = L.imageOverlay(warpedUrl, box(bounds), { pane: "images", opacity, className: crisp ? "crisp" : "", interactive: false }).addTo(this.map);
      item.layer.getElement().style.zIndex = { relief: 1, layer: 2, overlay: 3 }[slot];
    }).catch(report_error);
  }
  draw() {
    if (!this.map) return;
    const { data, relief, overlay } = this.o, offline = this.basemap === "relief";
    this.image("relief", offline ? relief?.image : null, relief?.bounds, this.o.layers ? .55 : .85, false);
    this.image("layer", this.layer?.image, data.bounds, overlay ? .5 : .82, true);
    this.image("overlay", overlay?.image, data.bounds, 1, true);
    const v = this.vectors;
    v.clearLayers();
    // Country borders help only without a base map (the base maps already show them)
    if (offline && data.countries) L.polyline(latlngs(data.countries), { color: "#8a9499", weight: .8, interactive: false }).addTo(v);
    if (data.rivers?.length) L.polyline(latlngs(data.rivers), { color: "#4aa3ff", weight: 1.6, interactive: false }).addTo(v);
    if (data.saved?.length) {                       // basin saved in the project, while editing
      L.polygon(latlngs(data.saved), { color: "#ffffff", weight: 3.5, dashArray: "6 4", fill: false, interactive: false }).addTo(v);
      L.polygon(latlngs(data.saved), { color: "#6b6b6b", weight: 1.6, dashArray: "6 4", fill: false, interactive: false }).addTo(v);
    }
    if (data.basin?.length) {
      L.polygon(latlngs(data.basin), { color: "#ffffff", weight: 4, fill: false, interactive: false }).addTo(v);
      L.polygon(latlngs(data.basin), { color: "#111111", weight: 1.8, fill: false, interactive: false }).addTo(v);
    }
    for (const [at, color] of [[data.marker, "#c2255c"], [data.outlet, "#111111"]]) {
      if (at) L.circleMarker([at[1], at[0]], { radius: 6, color: "#ffffff", weight: 2, fillColor: color, fillOpacity: 1, interactive: false }).addTo(v);
    }
    this.drawLegend();
  }
  drawLegend() {
    const key = (color, label) => el("span", {}, el("span", { class: "swatch", style: `background:${color}` }), label);
    const items = [], legend = this.layer?.legend;
    if (legend?.classes) items.push(...legend.classes.map(c => key(c.color, c.label)));
    else if (legend) items.push(el("span", {}, this.layer.label), el("span", {}, fmt(legend.min)),
      el("span", { class: "ramp", style: `background:linear-gradient(90deg,${legend.ramp})` }), el("span", {}, fmt(legend.max)));
    if (this.o.overlay) items.push(key(this.o.overlay.color, this.o.overlay.label));
    this.legend.hidden = !items.length;
    this.legend.replaceChildren(...items);
  }
}

/* ---------- charts: monthly SPI and recharge ---------- */
const SVG = "http://www.w3.org/2000/svg";
function svg(tag, attrs = {}, text) {
  const node = document.createElementNS(SVG, tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  if (text !== undefined) node.textContent = text;
  return node;
}
function niceTicks(min, max, count = 4) {
  const step0 = (max - min) / count || 1, mag = 10 ** Math.floor(Math.log10(step0));
  const step = [1, 2, 5, 10].map(m => m * mag).find(s => s >= step0);
  const ticks = [];
  for (let v = Math.ceil(min / step) * step; v <= max + 1e-9; v += step) ticks.push(+v.toFixed(6));
  return ticks;
}
/* A chart drawn at the real width of its box, so its text keeps the same size at any window size
   (an SVG scaled as a whole made the text 11 px in a small window and 40 px in a large one).
   draw(width) returns the <svg>; it is drawn again when the box changes width. */
function fitted(draw) {
  const box = el("div", { class: "fit" });
  let width = 0;
  const paint = w => { width = w; box.replaceChildren(draw(w)); };
  paint(640);
  new ResizeObserver(([entry]) => {
    const w = Math.round(entry.contentRect.width);
    if (w > 0 && Math.abs(w - width) > 4) paint(w);
  }).observe(box);
  return box;
}
function frame(height, min, max, series, W = 640) {
  const m = { l: 62, r: 8, t: 8, b: 20 };
  const root = svg("svg", { viewBox: `0 0 ${W} ${height}`, role: "img" });
  const x = i => m.l + (i + .5) * (W - m.l - m.r) / series.length;
  const y = v => m.t + (max - v) * (height - m.t - m.b) / (max - min || 1);
  for (const t of niceTicks(min, max)) {
    root.append(svg("line", { class: "grid", x1: m.l, x2: W - m.r, y1: y(t), y2: y(t) }),
      svg("text", { x: m.l - 6, y: y(t) + 4, "text-anchor": "end" }, fmt(t, Math.abs(max) < 10 ? 1 : 0)));
  }
  const years = new Set(series.map(r => r[0])).size, every = Math.max(1, Math.ceil(years / 8));
  series.forEach(([year, month], i) => {
    if (month === 1 && (year - series[0][0]) % every === 0) root.append(svg("text", { x: x(i), y: height - 5, "text-anchor": "middle" }, year));
  });
  return { root, x, y, step: (W - m.l - m.r) / series.length, height };
}
function hover(chart, series, text) {
  series.forEach((row, i) => {
    const hit = svg("rect", { x: chart.x(i) - chart.step / 2, y: 0, width: chart.step, height: chart.height, fill: "transparent" });
    hit.addEventListener("pointermove", e => tip(e, text(row)));
    hit.addEventListener("pointerleave", () => tip(null));
    chart.root.append(hit);
  });
}
function seasonalCharts(s) {
  const label = r => `${r[0]}-${String(r[1]).padStart(2, "0")}`;
  const spiMax = Math.max(1, Math.ceil(Math.max(...s.map(r => Math.abs(r[2] ?? 0)))));
  const spi = fitted(w => {
    const c = frame(170, -spiMax, spiMax, s, w);
    s.forEach((r, i) => {
      if (r[2] === null) return;
      const top = c.y(Math.max(r[2], 0)), bottom = c.y(Math.min(r[2], 0));
      c.root.append(svg("rect", { x: c.x(i) - c.step * .4, y: top, width: c.step * .8, height: Math.max(bottom - top, .5), fill: `var(${r[2] < 0 ? "--dry" : "--wet"})` }));
    });
    hover(c, s, r => `${label(r)}\nSPI ${fmt(r[2], 2)}`);
    return c.root;
  });
  const max = Math.max(...s.map(r => Math.max(r[3], r[4])), 1);
  const rec = fitted(w => {
    const c = frame(170, 0, max * 1.05, s, w);
    for (const [col, color] of [[3, "--s1"], [4, "--s2"]]) {
      c.root.append(svg("polyline", { fill: "none", "stroke-width": 2, stroke: `var(${color})`, points: s.map((r, i) => `${c.x(i)},${c.y(r[col])}`).join(" ") }));
    }
    hover(c, s, r => `${label(r)}\nWithout project ${fmt(r[3])} m³\nWith project ${fmt(r[4])} m³`);
    return c.root;
  });
  const key = (color, text) => el("span", {}, el("span", { class: "swatch", style: `background:var(${color})` }), text);
  return el("div", { class: "stack chart" },
    el("div", {}, el("h2", {}, "Monthly SPI"), el("div", { class: "legend-row" }, key("--wet", "Wet month (SPI ≥ 0)"), key("--dry", "Dry month (SPI < 0)")), spi),
    el("div", {}, el("h2", {}, "Monthly recharge (m³)"), el("div", { class: "legend-row" }, key("--s1", "Without project"), key("--s2", "With project")), rec));
}

/* Water balance of both scenarios (CR tab): annual table and monthly chart of a chosen variable.
   b: balance_summary of the core (flows in mm/yr; monthly rows [y, m, SPI, P, CS, PET, Q0, Q1, ETa0, ETa1, R0, R1, SW0, SW1]). */
const BALANCE_VARIABLES = {
  q: ["Runoff (Q), mm/month", 6], eta: ["Actual evapotranspiration from the soil (ETa), mm/month", 8],
  r: ["Recharge (R), mm/month", 10], sw: ["Soil water (SW), mean mm", 12],
};
function balancePanel(b) {
  const state = { period: "all", variable: "r" }, body = el("div", { class: "stack" });
  const toM3 = b.area_m2 / 1000;
  const segmented = (options, key) => el("div", { class: "segmented" }, ...options.map(([value, label]) =>
    el("button", { type: "button", "aria-pressed": String(state[key] === value), onclick: () => { state[key] = value; paint(); } }, label)));
  const row = (cells, cls) => el("tr", { class: cls || "" }, ...cells.map((c, i) => el(i ? "td" : "th", { class: i ? "num" : "" }, c)));
  function table(p) {
    const head = el("tr", {}, ...["Variable (mm/yr)", "Without project", "With project", "Difference", "Difference (m³/yr)"].map((h, i) => el("th", { class: i ? "num" : "" }, h)));
    const flows = p.flows.map(([name, a, c], i) => row([name, fmt(a, 1), fmt(c, 1), fmt(c - a, 2), fmt((c - a) * toM3)], i === p.flows.length - 1 ? "group-row" : ""));
    const stocks = p.stocks.map(([name, a, c]) => row([name, fmt(a, 1), fmt(c, 1), fmt(c - a, 2), "—"]));
    return el("div", { class: "table-card" }, el("table", {}, el("thead", {}, head), el("tbody", {}, ...flows,
      stocks.length ? row([p === b.periods.dry ? "Over the dry days" : "Over the whole series", "", "", "", ""], "group-row") : null, ...stocks)));
  }
  function chart() {
    const s = b.monthly, col = BALANCE_VARIABLES[state.variable][1];
    const values = s.flatMap(r => [r[col], r[col + 1]]), max = Math.max(...values, 1e-9), min = Math.min(0, ...values);
    const plot = fitted(w => {
      const c = frame(190, min, max * 1.05, s, w);
      s.forEach((r, i) => { if (r[2] < 0) c.root.prepend(svg("rect", { x: c.x(i) - c.step / 2, y: 0, width: c.step, height: c.height - 20, fill: "var(--dry)", opacity: .08 })); });
      for (const [k, color] of [[0, "--s1"], [1, "--s2"]]) {
        c.root.append(svg("polyline", { fill: "none", "stroke-width": 2, stroke: `var(${color})`, points: s.map((r, i) => `${c.x(i)},${c.y(r[col + k])}`).join(" ") }));
      }
      hover(c, s, r => `${r[0]}-${String(r[1]).padStart(2, "0")}${r[2] < 0 ? " (dry month)" : ""}\nP ${fmt(r[3], 1)} mm, PET ${fmt(r[5], 1)} mm\nWithout project ${fmt(r[col], 2)}\nWith project ${fmt(r[col + 1], 2)}\nDifference ${fmt(r[col + 1] - r[col], 2)}`);
      return c.root;
    });
    const key = (color, text, style) => el("span", {}, el("span", { class: "swatch", style: style || `background:var(${color})` }), text);
    const select = el("select", { "aria-label": "Variable", onchange: e => { state.variable = e.target.value; paint(); } },
      ...Object.entries(BALANCE_VARIABLES).map(([v, [label]]) => el("option", { value: v, selected: v === state.variable }, label)));
    return el("div", { class: "stack chart" }, select,
      el("div", { class: "legend-row" }, key("--s1", "Without project"), key("--s2", "With project"), key(null, "Dry month (SPI < 0)", "background:var(--dry);opacity:.25")), plot);
  }
  function paint() {
    const p = b.periods[state.period];
    body.replaceChildren(
      segmented([["all", "Whole year"], ["dry", "Dry days only"]], "period"),
      el("p", { class: "note" }, state.period === "dry"
        ? `Only the days of the months with SPI < 0 (${fmt(p.days)} days in ${b.years} years), as mm per year: the days the indicators count. The change of soil water is that of those days.`
        : `Mean of the ${b.years} years of the series. Each day P = CS + Q + ETa + R + ΔSW, so the closure is 0.`),
      table(p), chart());
  }
  paint();
  return el("div", { class: "card stack" }, el("h2", {}, "Water balance of both scenarios"), body,
    el("p", { class: "note" }, "From the last calculation (Balance.csv in 02-Biophysic, every daily variable in mm). The scenarios differ only in the Curve Number: less runoff leaves more water for the soil, evapotranspiration and recharge."));
}

/* Monthly means of the basin: precipitation (bars) and PET (line), in mm. */
function climateChart(rain, pet) {
  return el("div", { class: "chart" }, climateLegend(pet), fitted(W => climatePlot(rain, pet, W)));
}
function climateLegend(pet) {
  const key = (color, text) => el("span", {}, el("span", { class: "swatch", style: `background:var(${color})` }), text);
  return el("div", { class: "legend-row" }, key("--wet", "Precipitation (mm)"), pet ? key("--dry", "PET (mm)") : null);
}
function climatePlot(rain, pet, W) {
  const H = 180, m = { l: 34, r: 6, t: 8, b: 20 }, months = "JFMAMJJASOND";
  const ticks = niceTicks(0, Math.max(...rain, ...(pet ?? []), 1)), top = ticks[ticks.length - 1];
  const root = svg("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "Monthly precipitation and PET" });
  const step = (W - m.l - m.r) / 12, x = i => m.l + (i + .5) * step, y = v => m.t + (1 - v / top) * (H - m.t - m.b);
  for (const t of ticks) root.append(svg("line", { class: "grid", x1: m.l, x2: W - m.r, y1: y(t), y2: y(t) }),
    svg("text", { x: m.l - 5, y: y(t) + 4, "text-anchor": "end" }, fmt(t)));
  rain.forEach((v, i) => root.append(svg("rect", { x: x(i) - step * .3, y: y(v), width: step * .6, height: y(0) - y(v), rx: 1.5, fill: "var(--wet)" }),
    svg("text", { x: x(i), y: H - 5, "text-anchor": "middle" }, months[i])));
  if (pet) {
    root.append(svg("polyline", { fill: "none", "stroke-width": 2, stroke: "var(--dry)", points: pet.map((v, i) => `${x(i)},${y(v)}`).join(" ") }));
    pet.forEach((v, i) => root.append(svg("circle", { cx: x(i), cy: y(v), r: 2.5, fill: "var(--dry)" })));
  }
  const names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  rain.forEach((v, i) => {
    const hit = svg("rect", { x: x(i) - step / 2, y: 0, width: step, height: H, fill: "transparent" });
    hit.addEventListener("pointermove", e => tip(e, `${names[i]}\nPrecipitation ${fmt(v)} mm${pet ? `\nPET ${fmt(pet[i])} mm` : ""}`));
    hit.addEventListener("pointerleave", () => tip(null));
    root.append(hit);
  });
  return root;
}
