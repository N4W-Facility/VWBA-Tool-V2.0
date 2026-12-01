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

/* ---------- map ---------- */
const images = new Map();
function image(url, onload) {
  let item = images.get(url);
  if (!item) {
    item = new Image();
    item.src = url;
    if (images.size > 60) images.delete(images.keys().next().value);
    images.set(url, item);
  }
  if (!item.complete) item.addEventListener("load", onload, { once: true });
  return item.complete && item.naturalWidth ? item : null;
}

class MapView {
  /* options: data (map_data), layer, layers {name: label}, loadLayer(name) -> Promise,
     relief -> {image, bounds}, overlay -> {image, color, label} */
  constructor(options) {
    this.o = options;
    this.layer = null;
    this.timer = null;
    this.canvas = el("canvas", { "aria-label": "Map" });
    this.legend = el("div", { class: "map-box legend", hidden: true });
    this.readout = el("div", { class: "map-box readout" }, "Move over the map");
    const tool = (title, text, action) => el("button", { class: "btn", type: "button", title, onclick: action }, text);
    const tools = el("div", { class: "map-tools" }, tool("Zoom in", "+", () => this.zoom(1.4)),
      tool("Zoom out", "−", () => this.zoom(1 / 1.4)), tool("Fit basin", "⤢", () => this.fit()));
    this.node = el("div", { class: "map" }, this.canvas, tools, this.legend, this.readout);
    if (options.layers) {
      const select = el("select", { "aria-label": "Layer", onchange: e => this.show(e.target.value) },
        options.data.layers.map(name => el("option", { value: name }, options.layers[name])));
      select.value = options.layer;
      this.node.append(el("div", { class: "map-box layers" }, "Layer ", select));
    }
    this.bind();
    new ResizeObserver(() => { if (!this.view) this.fit(); else this.draw(); }).observe(this.node);
    if (options.layer) this.show(options.layer);
  }
  async show(name) {
    this.wanted = name;
    try {
      const layer = await this.o.loadLayer(name);
      if (this.wanted === name) { this.layer = layer; this.draw(); }
    } catch (error) { report_error(error); }
  }
  set(changes) { Object.assign(this.o, changes); this.draw(); }
  size() { return [this.node.clientWidth, this.node.clientHeight]; }
  fit(bounds = this.o.data.bounds) {
    const [w, h] = this.size();
    if (!w || !h) return;
    const k = Math.cos((bounds[1] + bounds[3]) / 2 * Math.PI / 180);
    const scale = .84 * Math.min(w / ((bounds[2] - bounds[0]) * k), h / (bounds[3] - bounds[1]));
    this.view = { lon: (bounds[0] + bounds[2]) / 2, lat: (bounds[1] + bounds[3]) / 2, scale, k };
    this.draw();
    this.moved();
  }
  xy(lon, lat) {
    const [w, h] = this.size(), v = this.view;
    return [w / 2 + (lon - v.lon) * v.scale * v.k, h / 2 - (lat - v.lat) * v.scale];
  }
  lonlat(x, y) {
    const [w, h] = this.size(), v = this.view;
    return [v.lon + (x - w / 2) / (v.scale * v.k), v.lat - (y - h / 2) / v.scale];
  }
  cell(lon, lat) {
    const { rows, cols, bounds } = this.o.data;
    const c = Math.floor((lon - bounds[0]) / (bounds[2] - bounds[0]) * cols);
    const r = Math.floor((bounds[3] - lat) / (bounds[3] - bounds[1]) * rows);
    return c >= 0 && c < cols && r >= 0 && r < rows ? r * cols + c : null;
  }
  /* Tells the screen where the map is looking, once it stops moving. */
  moved() {
    if (!this.o.onView || !this.view) return;
    clearTimeout(this.timer);
    this.timer = setTimeout(() => {
      if (!this.node.isConnected) return;
      const [w, h] = this.size();
      this.o.onView([...this.lonlat(0, h), ...this.lonlat(w, 0)]);
    }, 350);
  }
  zoom(factor, x, y) {
    if (!this.view) return;
    const [w, h] = this.size();
    x ??= w / 2; y ??= h / 2;
    const before = this.lonlat(x, y);
    this.view.scale *= factor;
    const after = this.lonlat(x, y);
    this.view.lon += before[0] - after[0];
    this.view.lat += before[1] - after[1];
    this.draw();
    this.moved();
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
    let drag = null;
    const c = this.canvas;
    c.addEventListener("wheel", e => { e.preventDefault(); this.zoom(e.deltaY < 0 ? 1.2 : 1 / 1.2, e.offsetX, e.offsetY); }, { passive: false });
    c.addEventListener("pointerdown", e => { drag = { x: e.clientX, y: e.clientY, far: 0 }; try { c.setPointerCapture(e.pointerId); } catch { /* synthetic event */ } });
    c.addEventListener("pointermove", e => {
      if (!this.view) return;
      if (drag) {
        this.view.lon -= (e.clientX - drag.x) / (this.view.scale * this.view.k);
        this.view.lat += (e.clientY - drag.y) / this.view.scale;
        drag = { x: e.clientX, y: e.clientY, far: drag.far + Math.abs(e.clientX - drag.x) + Math.abs(e.clientY - drag.y) };
        this.draw();
        this.moved();
      }
      this.readout.textContent = this.describe(...this.lonlat(e.offsetX, e.offsetY));
    });
    c.addEventListener("pointerup", e => {
      // A click without dragging chooses a point
      if (drag && drag.far < 5 && this.o.onClick) this.o.onClick(...this.lonlat(e.offsetX, e.offsetY));
      drag = null;
    });
  }
  paint(ctx, url, bounds, alpha = 1, smooth = false) {
    const picture = image(url, () => this.draw());
    if (!picture) return;
    const [x0, y0] = this.xy(bounds[0], bounds[3]), [x1, y1] = this.xy(bounds[2], bounds[1]);
    ctx.globalAlpha = alpha;
    ctx.imageSmoothingEnabled = smooth;
    ctx.drawImage(picture, x0, y0, x1 - x0, y1 - y0);
    ctx.globalAlpha = 1;
  }
  path(ctx, parts, close) {
    ctx.beginPath();
    for (const part of parts) {
      part.forEach(([lon, lat], i) => { const p = this.xy(lon, lat); if (i) ctx.lineTo(...p); else ctx.moveTo(...p); });
      if (close) ctx.closePath();
    }
    ctx.stroke();
  }
  draw() {
    if (!this.view || !this.node.isConnected) return;
    const [w, h] = this.size(), ratio = devicePixelRatio || 1;
    this.canvas.width = w * ratio; this.canvas.height = h * ratio;
    const ctx = this.canvas.getContext("2d");
    ctx.scale(ratio, ratio);
    const { data, relief, overlay } = this.o;
    if (data.countries) { ctx.strokeStyle = "#8a9499"; ctx.lineWidth = .8; this.path(ctx, data.countries, false); }
    if (relief) this.paint(ctx, relief.image, relief.bounds, this.o.layers ? .55 : .85, true);
    if (this.layer) this.paint(ctx, this.layer.image, data.bounds, overlay ? .5 : .88);
    if (overlay?.image) this.paint(ctx, overlay.image, data.bounds);
    ctx.lineJoin = "round";
    ctx.strokeStyle = "#2a78d6"; ctx.lineWidth = 1.6; this.path(ctx, data.rivers, false);
    if (data.saved?.length) {                       // basin saved in the project, while editing
      ctx.setLineDash([6, 4]);
      ctx.strokeStyle = "#ffffff"; ctx.lineWidth = 3.5; this.path(ctx, data.saved, true);
      ctx.strokeStyle = "#6b6b6b"; ctx.lineWidth = 1.6; this.path(ctx, data.saved, true);
      ctx.setLineDash([]);
    }
    ctx.strokeStyle = "#ffffff"; ctx.lineWidth = 4; this.path(ctx, data.basin, true);
    ctx.strokeStyle = "#111111"; ctx.lineWidth = 1.8; this.path(ctx, data.basin, true);
    for (const [at, color] of [[data.marker, "#c2255c"], [data.outlet, "#111111"]]) {
      if (!at) continue;
      ctx.beginPath(); ctx.arc(...this.xy(...at), 6, 0, 7);
      ctx.fillStyle = color; ctx.fill();
      ctx.lineWidth = 2; ctx.strokeStyle = "#ffffff"; ctx.stroke();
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
function frame(height, min, max, series) {
  const W = 640, m = { l: 62, r: 8, t: 8, b: 20 };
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
  const spi = frame(170, -spiMax, spiMax, s);
  s.forEach((r, i) => {
    if (r[2] === null) return;
    const top = spi.y(Math.max(r[2], 0)), bottom = spi.y(Math.min(r[2], 0));
    spi.root.append(svg("rect", { x: spi.x(i) - spi.step * .4, y: top, width: spi.step * .8, height: Math.max(bottom - top, .5), fill: `var(${r[2] < 0 ? "--dry" : "--wet"})` }));
  });
  hover(spi, s, r => `${label(r)}\nSPI ${fmt(r[2], 2)}`);
  const max = Math.max(...s.map(r => Math.max(r[3], r[4])), 1);
  const rec = frame(170, 0, max * 1.05, s);
  for (const [col, color] of [[3, "--s1"], [4, "--s2"]]) {
    rec.root.append(svg("polyline", { fill: "none", "stroke-width": 2, stroke: `var(${color})`, points: s.map((r, i) => `${rec.x(i)},${rec.y(r[col])}`).join(" ") }));
  }
  hover(rec, s, r => `${label(r)}\nWithout project ${fmt(r[3])} m³\nWith project ${fmt(r[4])} m³`);
  const key = (color, text) => el("span", {}, el("span", { class: "swatch", style: `background:var(${color})` }), text);
  return el("div", { class: "stack chart" },
    el("div", {}, el("h2", {}, "Monthly SPI"), el("div", { class: "legend-row" }, key("--wet", "Wet month (SPI ≥ 0)"), key("--dry", "Dry month (SPI < 0)")), spi.root),
    el("div", {}, el("h2", {}, "Monthly recharge (m³)"), el("div", { class: "legend-row" }, key("--s1", "Without project"), key("--s2", "With project")), rec.root));
}
