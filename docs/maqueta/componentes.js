/* Utilidades, mapa (canvas) y gráficas de la maqueta. */
"use strict";
const D = window.DATA;

/* ---------- utilidades ---------- */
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
  node.append(...children.flat().filter(c => c !== null && c !== undefined && c !== false));
  return node;
}
const fmt = (v, digits = 0) => v === null || v === undefined || Number.isNaN(+v) ? "—"
  : (+v).toLocaleString("en-US", { maximumFractionDigits: digits, minimumFractionDigits: digits });
const cssVar = name => getComputedStyle(document.documentElement).getPropertyValue(name).trim();

let toastTimer;
function toast(text) {
  const box = document.getElementById("toast");
  box.textContent = text;
  box.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { box.hidden = true; }, 3800);
}
function tip(event, text) {
  const box = document.getElementById("tip");
  if (!text) { box.hidden = true; return; }
  box.textContent = text;
  box.hidden = false;
  box.style.left = Math.min(event.clientX + 14, innerWidth - box.offsetWidth - 8) + "px";
  box.style.top = Math.max(event.clientY - box.offsetHeight - 10, 8) + "px";
}

/* ---------- mapa ---------- */
const LAND = {
  1: ["Water", "#4a90d9"], 2: ["Forest", "#2f6b3a"], 3: ["Grassland", "#b7d77a"],
  4: ["Agriculture", "#e8c45a"], 5: ["Urban", "#c0504d"], 6: ["Bare areas", "#c9b8a6"],
  7: ["Shrublands", "#7a9a55"], 8: ["Sparse vegetation", "#cfd8a8"],
};
const LAYERS = {
  LULC: { label: "Land cover (today)", land: true },
  LULC_BaU: { label: "Land cover (business as usual)", land: true },
  CN: { label: "Curve number", ramp: ["#eef5fb", "#0d366b"] },
  P: { label: "Precipitation (mm/yr)", ramp: ["#eef7f5", "#0b5e6e"] },
  ETP: { label: "Potential evapotranspiration (mm/yr)", ramp: ["#fdf3e7", "#8a3c0e"] },
  DEM: { label: "Elevation (m)", ramp: ["#eef3e6", "#5a4630"] },
};
const hex = c => [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16));
const range = values => {
  const v = values.filter(x => x !== null);
  return [Math.min(...v), Math.max(...v)];
};
function layerColor(name, value, limits) {
  const spec = LAYERS[name];
  if (spec.land) return LAND[value]?.[1] ?? "#999999";
  const t = (value - limits[0]) / (limits[1] - limits[0] || 1);
  const [a, b] = spec.ramp.map(hex);
  return `rgb(${a.map((x, i) => Math.round(x + (b[i] - x) * t))})`;
}

const reliefImage = new Image();
reliefImage.src = "img/relieve.png";

class MapView {
  /* options: bounds, relief, rivers, basin, outlet, layer, picks() -> Map(index -> color),
     marker, onClick(lon, lat), selector */
  constructor(options) {
    this.o = options;
    this.canvas = el("canvas", { "aria-label": "Map" });
    this.legend = el("div", { class: "map-box legend", hidden: true });
    this.readout = el("div", { class: "map-box readout" }, "Move over the map");
    const tools = el("div", { class: "map-tools" },
      el("button", { class: "btn", type: "button", title: "Zoom in", onclick: () => this.zoom(1.4) }, "+"),
      el("button", { class: "btn", type: "button", title: "Zoom out", onclick: () => this.zoom(1 / 1.4) }, "−"),
      el("button", { class: "btn", type: "button", title: "Fit basin", onclick: () => this.fit() }, "⤢"));
    this.node = el("div", { class: "map" }, this.canvas, tools, this.legend, this.readout);
    if (options.selector) {
      const select = el("select", { "aria-label": "Layer", onchange: e => { this.o.layer = e.target.value; this.draw(); } },
        Object.entries(LAYERS).map(([key, spec]) => el("option", { value: key }, spec.label)));
      select.value = options.layer;
      this.node.append(el("div", { class: "map-box layers" }, "Layer ", select));
    }
    this.bind();
    new ResizeObserver(() => { if (!this.view) this.fit(); else this.draw(); }).observe(this.node);
    reliefImage.addEventListener("load", () => this.draw());
  }
  size() { return [this.node.clientWidth, this.node.clientHeight]; }
  fit(bounds = this.o.bounds) {
    const [w, h] = this.size();
    if (!w || !h) return;
    const k = Math.cos((bounds[1] + bounds[3]) / 2 * Math.PI / 180);
    const scale = .84 * Math.min(w / ((bounds[2] - bounds[0]) * k), h / (bounds[3] - bounds[1]));
    this.view = { lon: (bounds[0] + bounds[2]) / 2, lat: (bounds[1] + bounds[3]) / 2, scale, k };
    this.draw();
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
    const { rows, cols, bounds } = D.grid;
    const c = Math.floor((lon - bounds[0]) / (bounds[2] - bounds[0]) * cols);
    const r = Math.floor((bounds[3] - lat) / (bounds[3] - bounds[1]) * rows);
    return c >= 0 && c < cols && r >= 0 && r < rows ? r * cols + c : null;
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
  }
  bind() {
    let drag = null;
    const c = this.canvas;
    c.addEventListener("wheel", e => { e.preventDefault(); this.zoom(e.deltaY < 0 ? 1.2 : 1 / 1.2, e.offsetX, e.offsetY); }, { passive: false });
    c.addEventListener("pointerdown", e => { drag = { x: e.clientX, y: e.clientY, moved: false }; try { c.setPointerCapture(e.pointerId); } catch { /* sin puntero real */ } });
    c.addEventListener("pointermove", e => {
      if (!this.view) return;
      if (drag) {
        const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
        if (drag.moved || Math.hypot(dx, dy) > 3) {
          this.view.lon -= dx / (this.view.scale * this.view.k);
          this.view.lat += dy / this.view.scale;
          drag = { x: e.clientX, y: e.clientY, moved: true };
          this.draw();
        }
      }
      const [lon, lat] = this.lonlat(e.offsetX, e.offsetY);
      let text = `${lat.toFixed(4)}°, ${lon.toFixed(4)}°`;
      const i = this.cell(lon, lat);
      if (this.o.layer && i !== null && D.layers[this.o.layer][i] !== null) {
        const value = D.layers[this.o.layer][i];
        text += ` · ${LAYERS[this.o.layer].land ? LAND[value]?.[0] : fmt(value)}`;
      }
      this.readout.textContent = text;
    });
    c.addEventListener("pointerup", e => {
      if (drag && !drag.moved && this.o.onClick) this.o.onClick(...this.lonlat(e.offsetX, e.offsetY));
      drag = null;
    });
  }
  path(ctx, parts, close) {
    ctx.beginPath();
    for (const part of parts) {
      part.forEach(([lon, lat], i) => { const p = this.xy(lon, lat); i ? ctx.lineTo(...p) : ctx.moveTo(...p); });
      if (close) ctx.closePath();
    }
    ctx.stroke();
  }
  pixel(ctx, index, color) {
    const { rows, cols, bounds } = D.grid;
    const dx = (bounds[2] - bounds[0]) / cols, dy = (bounds[3] - bounds[1]) / rows;
    const c = index % cols, r = Math.floor(index / cols);
    const [x0, y0] = this.xy(bounds[0] + c * dx, bounds[3] - r * dy);
    const [x1, y1] = this.xy(bounds[0] + (c + 1) * dx, bounds[3] - (r + 1) * dy);
    ctx.fillStyle = color;
    ctx.fillRect(x0, y0, x1 - x0 + .6, y1 - y0 + .6);
  }
  draw() {
    if (!this.view || !this.node.isConnected) return;
    const [w, h] = this.size(), ratio = devicePixelRatio || 1;
    this.canvas.width = w * ratio; this.canvas.height = h * ratio;
    const ctx = this.canvas.getContext("2d");
    ctx.scale(ratio, ratio);
    const o = this.o;
    if (reliefImage.complete && reliefImage.naturalWidth) {
      const b = D.relief.bounds, [x0, y0] = this.xy(b[0], b[3]), [x1, y1] = this.xy(b[2], b[1]);
      ctx.globalAlpha = o.layer ? .55 : 1;
      ctx.drawImage(reliefImage, x0, y0, x1 - x0, y1 - y0);
      ctx.globalAlpha = 1;
    }
    this.legend.hidden = true;
    if (o.layer) {
      const values = D.layers[o.layer], limits = range(values);
      ctx.globalAlpha = o.picks ? .5 : .88;
      values.forEach((v, i) => { if (v !== null) this.pixel(ctx, i, layerColor(o.layer, v, limits)); });
      ctx.globalAlpha = 1;
      this.drawLegend(values, limits);
    }
    if (o.picks) for (const [i, color] of o.picks()) this.pixel(ctx, i, color);
    ctx.lineJoin = "round";
    if (o.rivers) {
      const b = o.clip ?? o.bounds, [x0, y0] = this.xy(b[0], b[3]), [x1, y1] = this.xy(b[2], b[1]);
      ctx.save();
      if (o.clip) { ctx.beginPath(); ctx.rect(x0, y0, x1 - x0, y1 - y0); ctx.clip(); }
      ctx.strokeStyle = "#2a78d6"; ctx.lineWidth = 1.6; this.path(ctx, o.rivers, false);
      ctx.restore();
    }
    if (o.basin?.()) {
      ctx.strokeStyle = "#ffffff"; ctx.lineWidth = 4; this.path(ctx, D.basin, true);
      ctx.strokeStyle = "#111111"; ctx.lineWidth = 1.8; this.path(ctx, D.basin, true);
    }
    for (const point of [o.marker?.(), o.outlet?.()]) {
      if (!point) continue;
      const [x, y] = this.xy(...point.at);
      ctx.beginPath(); ctx.arc(x, y, 6, 0, 7);
      ctx.fillStyle = point.color; ctx.fill();
      ctx.lineWidth = 2; ctx.strokeStyle = "#ffffff"; ctx.stroke();
    }
  }
  drawLegend(values, limits) {
    const spec = LAYERS[this.o.layer];
    this.legend.hidden = false;
    const key = (color, label) => el("span", {}, el("span", { class: "swatch", style: `background:${color}` }), label);
    let items;
    if (spec.land) items = [...new Set(values.filter(v => v !== null))].sort().map(v => key(LAND[v][1], LAND[v][0]));
    else items = [el("span", {}, spec.label), el("span", {}, fmt(limits[0])),
      el("span", { class: "ramp", style: `background:linear-gradient(90deg,${spec.ramp})` }), el("span", {}, fmt(limits[1]))];
    this.legend.replaceChildren(...items, ...(this.o.legendExtra?.() ?? []).map(([color, label]) => key(color, label)));
  }
}

/* ---------- gráficas (SPI mensual y recarga) ---------- */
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
  const W = 640, m = { l: 52, r: 8, t: 8, b: 20 };
  const root = svg("svg", { viewBox: `0 0 ${W} ${height}`, role: "img" });
  const x = i => m.l + (i + .5) * (W - m.l - m.r) / series.length;
  const y = v => m.t + (max - v) * (height - m.t - m.b) / (max - min || 1);
  for (const t of niceTicks(min, max)) {
    root.append(svg("line", { class: "grid", x1: m.l, x2: W - m.r, y1: y(t), y2: y(t) }),
      svg("text", { x: m.l - 6, y: y(t) + 4, "text-anchor": "end" }, fmt(t, Math.abs(max) < 10 ? 1 : 0)));
  }
  series.forEach(([year, month], i) => {
    if (month === 1 && (series.length < 80 || year % 2 === 1)) root.append(svg("text", { x: x(i), y: height - 5, "text-anchor": "middle" }, year));
  });
  return { root, x, y, step: (W - m.l - m.r) / series.length };
}
function hover(chart, series, text) {
  series.forEach((row, i) => {
    const hit = svg("rect", { x: chart.x(i) - chart.step / 2, y: 0, width: chart.step, height: 200, fill: "transparent" });
    hit.addEventListener("pointermove", e => tip(e, text(row)));
    hit.addEventListener("pointerleave", () => tip(null));
    chart.root.append(hit);
  });
}
function seasonalCharts() {
  const s = D.series, label = r => `${r[0]}-${String(r[1]).padStart(2, "0")}`;
  const spiMax = Math.ceil(Math.max(...s.map(r => Math.abs(r[2] ?? 0))));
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
    el("div", {}, el("h2", {}, "Monthly recharge (m³)"), el("div", { class: "legend-row" }, key("--s1", "Without project"), key("--s2", "With project")), rec.root),
    el("p", { class: "note" }, "Both recharge lines are almost on top of each other: the difference between scenarios is small."));
}
