"use strict";
/*
 * CROWD PILOT twin playground: plays back SIMULATED nights of the NIBIRU digital twin one after the
 * other on the team's 2D map, then clears the map and starts the next night. The map is the repo's
 * hackstage-brain/05-Tech/nibiru-map/map.svg as it is (served at /map.svg), drawn in its own metre
 * frame (its viewBox), the frame of map.json, so the crowds sit on its walkways. Dark theme: a dark copy
 * of the map, made in the browser, where only the light neutral colours change (background, walkways,
 * areas, ground labels); shapes, building class colours and labels on buildings stay. M shows the map's
 * own colours. The nights come from
 * HACK_DATA/replays/ (scripts/export_replays.py); scripts/serve_playground.py serves them with this page.
 * PedNStream simulates crowd flows, not individuals: each dot stands for CFG.peoplePerDot people,
 * and where a dot sits on its walkway is illustrative.
 * URL options: ?nights=12,30,55 (only these) &tested=1 (only nights a forecaster never saw, with its AI alerts)
 *              &start=30 &speed=16 &at=23:40 &pause=1 &ai=0 (hide AI alerts) &map=original (the map's own colours)
 *              &debug=1 (errors and fps on screen)
 */

const CFG = {
  peoplePerDot: 20,
  speeds: [1, 2, 4, 8, 16, 32, 60],  // simulated minutes per second of playback
  speed: 8,
  walkGain: 18,     // dots walk this many times faster than the simulated speed, so flows read at any playback speed
  introMs: 4500,
  outroMs: 7000,
  fadeMs: 1000,
  pollMs: 4000,
  leadMin: 30,      // an AI alert claims "amber within 30 min" (params.txt [alerts] lead_min)
  feedSize: 7,
  cachedNights: 3,
  glowFrom: 1.5,    // walkways get a density colour from this many people/m² (below it only the dots show)
  basemap: "/map.svg",
};
const COL = {
  page: "#060b17", shadow: "rgba(0, 0, 0, 0.6)",
  green: "#22c55e", yellow: "#eab308", amber: "#f59e0b", red: "#ef4444", ai: "#22d3ee", set: "#a78bfa",
  muted: "#8a97b2", ink: "#06121f", white: "#ffffff",
};
const MAPS = {  // M switches between the dark copy of map.svg and its own colours; the dots follow
  dark: { walker: "#f1f5f9", crowd: "#7fb2ff", queue: "#ffb454" },
  original: { walker: "#0f172a", crowd: "#2563eb", queue: "#ea580c" },
};
const DARK_SVG = {  // the dark copy changes only map.svg's light neutrals: class colours, labels on buildings and shapes stay
  fill: { "#FFFFFF": "#0a1222", "#E2E8F0": "#243350", "#EDF2FF": "#15264b", "#E3F8F3": "#0f2f2d", "#F6F8FC": "#0d172b" },
  stroke: { "#334155": "#0a1222", "#9CB0D7": "#40609e", "#7DBFAF": "#2f8070", "#CAD4E4": "#26344e", "#D5DDEA": "#26344e",
            "#C5D0DF": "#3b4d6c" },
  text: { "#101828": "#e2e8f0", "#495D78": "#94a3b8", "#334155": "#b6c2d4", "#2344A2": "#8fb0ff", "#0E594E": "#5eead4",
          "#354D88": "#a9bdf0", "#526A9E": "#8ea3d1" },  // ground labels only: a label on a building keeps its colour
  site: { fill: "#0f1b33", stroke: "#56698f" },
};
const TAU = Math.PI * 2;
const Q = new URLSearchParams(location.search);
const DEBUG = Q.has("debug");

const S = {
  canvas: null, ctx: null, layer: document.createElement("canvas"), view: null, base: null,
  geo: null, manifest: null, playlist: [], cache: new Map(),
  night: null, idx: 0, phase: "loading", phaseT: 0, T: 0, paused: false, busy: false,
  speed: CFG.speed, showAI: Q.get("ai") !== "0", played: new Set(), mapMode: Q.get("map") === "original" ? "original" : "dark",
  evT: -1, feed: [], feedDirty: true, lastHud: 0, last: 0, fps: 60,
  seekOnce: Q.get("at"), pauseOnce: Q.get("pause") === "1",
};

// --- small helpers ------------------------------------------------------------------------------
const $ = (id) => document.getElementById(id);
const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
const fmt = (n) => Math.round(n).toLocaleString("en-GB");
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const X = (x) => S.view.ox + x * S.view.s;
const Y = (y) => S.view.oy + y * S.view.s;

function clock(min) {
  const t = (18 * 60 + Math.floor(min)) % 1440;
  return `${String(Math.floor(t / 60)).padStart(2, "0")}:${String(t % 60).padStart(2, "0")}`;
}
function minuteOf(hhmm) {
  const [h, m] = hhmm.split(":").map(Number);
  return (h * 60 + m - 18 * 60 + 1440) % 1440;
}
function median(v) {
  const s = [...v].sort((a, b) => a - b);
  return s.length ? s[Math.floor((s.length - 1) / 2)] : null;
}
function rng(seed) {  // mulberry32: the same night always gets the same dot layout
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
async function getJSON(url) {
  const r = await fetch(url, { cache: "no-store" });
  if (!r.ok) throw new Error(`${url}: HTTP ${r.status}`);
  return r.json();
}
function at(arr) {  // a per-minute series at the current (fractional) minute; null stays null
  const i = Math.floor(S.T), j = Math.min(i + 1, arr.length - 1), a = arr[i], b = arr[j];
  if (a === null || b === null) return a;
  return a + (b - a) * (S.T - i);
}

// --- geometry (metres, x right, y down) ---------------------------------------------------------
function polyline(pts) {
  const cum = [0];
  for (let i = 1; i < pts.length; i++) cum.push(cum[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
  return { pts, cum, len: cum[cum.length - 1] || 1 };
}
function along(pl, d, out) {  // point at distance d and the right-hand normal there (y down: right of (dx, dy) is (-dy, dx))
  const { pts, cum } = pl;
  let i = 1;
  while (i < cum.length - 1 && cum[i] < d) i++;
  const seg = cum[i] - cum[i - 1] || 1, f = clamp((d - cum[i - 1]) / seg, 0, 1);
  const [x0, y0] = pts[i - 1], [x1, y1] = pts[i];
  out[0] = x0 + (x1 - x0) * f;
  out[1] = y0 + (y1 - y0) * f;
  out[2] = -(y1 - y0) / seg;
  out[3] = (x1 - x0) / seg;
  return out;
}
function insidePoly(poly, x, y) {
  let c = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, yi] = poly[i], [xj, yj] = poly[j];
    if (yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) c = !c;
  }
  return c;
}
function centroid(poly) {
  return [poly.reduce((s, p) => s + p[0], 0) / poly.length, poly.reduce((s, p) => s + p[1], 0) / poly.length];
}
function samplePolygon(poly, n, rand) {
  const xs = poly.map((p) => p[0]), ys = poly.map((p) => p[1]);
  const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
  const out = [];
  for (let tries = 0; out.length < n && tries < n * 80; tries++) {
    const x = x0 + (x1 - x0) * rand(), y = y0 + (y1 - y0) * rand();
    if (insidePoly(poly, x, y)) out.push([x, y]);
  }
  if (!out.length) out.push(centroid(poly));
  for (let k = 0; out.length < n; k++) out.push(out[k]);
  return out;
}
function queuePoints(gate, n) {  // a growing blob outside the gate, nearest places first
  const pts = [], golden = Math.PI * (3 - Math.sqrt(5)), [ux, uy] = gate.out;
  const cx = gate.x + ux * 6, cy = gate.y + uy * 6;
  for (let j = 0; pts.length < n && j < n * 4 + 40; j++) {
    const r = 1.5 * Math.sqrt(j + 0.5), a = j * golden, x = cx + r * Math.cos(a), y = cy + r * Math.sin(a);
    if ((x - gate.x) * ux + (y - gate.y) * uy > 1.5) pts.push([x, y]);
  }
  return pts;
}

function prepareMap(map) {
  const geo = { map, dir: {}, zones: {}, gates: {} };
  for (const L of map.links) {
    geo.dir[`${L.a}_${L.b}`] = { ...polyline(L.path), w: L.w };
    geo.dir[`${L.b}_${L.a}`] = { ...polyline([...L.path].reverse()), w: L.w };
  }
  for (const z of map.zones) geo.zones[z.id] = z;
  const node = Object.fromEntries(map.nodes.map((n) => [n.id, n]));
  for (const n of map.nodes) {
    if (n.kind !== "gate" || !n.zone) continue;
    const L = map.links.find((l) => l.a === n.id || l.b === n.id);
    const o = node[L.a === n.id ? L.b : L.a], dx = n.x - o.x, dy = n.y - o.y, d = Math.hypot(dx, dy) || 1;
    geo.gates[n.zone] = { x: n.x, y: n.y, out: [dx / d, dy / d] };
  }
  return geo;
}

function prepareNight(raw) {
  const rand = rng(raw.id * 7919 + 17), ppd = CFG.peoplePerDot, geo = S.geo;
  const walk = [], byKey = {};
  for (const [key, w] of Object.entries(raw.walkways)) {
    const g = geo.dir[key];
    if (!g) continue;
    const slots = Array.from({ length: Math.ceil(Math.max(...w.p) / ppd) + 1 },
      () => ({ s0: rand(), off: (0.12 + 0.33 * rand()) * g.w, k: 0.8 + 0.4 * rand() }));
    const item = { key, p: w.p, s: w.s, g, slots, phase: 0 };
    walk.push(item);
    byKey[key] = item;
  }
  const zones = [];
  for (const [id, z] of Object.entries(raw.zones)) {
    const zg = geo.zones[id];
    if (!zg) continue;
    zones.push({
      id, z: zg, p: z.p, q: z.q, lv: z.lv,
      crowd: zg.links.length ? null : samplePolygon(zg.poly, Math.ceil(Math.max(...z.p) / ppd) + 1, rand),
      queue: geo.gates[id] ? queuePoints(geo.gates[id], Math.ceil(Math.max(...z.q) / ppd) + 1) : null,
    });
  }
  const amber = geo.map.bands.amber, n = raw.minutes;
  const site = raw.site.walking.map((w, i) => w + raw.site.inside[i]);
  const hotCount = new Array(n).fill(0);
  for (const z of zones) if (z.z.scored) z.lv.forEach((v, i) => { if (v !== null && v >= amber) hotCount[i]++; });
  const lead = (raw.ai && raw.ai.lead_min) || CFG.leadMin;
  const alerts = prepareAlerts(raw, lead);
  return { raw, id: raw.id, n, walk, byKey, zones, site, hotCount, siteMax: Math.max(...site, 1), alerts, lead,
           sets: raw.lineup.filter((s) => geo.zones[s.zone]), events: buildEvents(raw, alerts) };
}

function prepareAlerts(raw, lead) {
  // hit: the hotspot an alert warned about, by ml/evaluate.match's rule (it starts 1 to lead min later).
  // Of several alerts before one hotspot only the first is drawn (that is the warning time counted);
  // an alert's ring ends when its hotspot is under way, its lead time is over, or a newer alert replaces it.
  const alerts = (raw.ai ? raw.ai.alerts : []).map((a) => ({ ...a })).sort((x, y) => x.t - y.t), byZone = {};
  for (const a of alerts) {
    a.hit = raw.hotspots.find((h) => h.zone === a.zone && h.start - a.t >= 1 && h.start - a.t <= lead) || null;
    (byZone[a.zone] = byZone[a.zone] || []).push(a);
  }
  for (const list of Object.values(byZone)) {
    list.forEach((a, i) => {
      const next = list[i + 1];
      a.dup = !!a.hit && list.slice(0, i).some((b) => b.hit === a.hit);
      a.end = a.hit ? a.hit.start + 6 : Math.min(a.t + lead + 4, next ? next.t : Infinity);
    });
  }
  return alerts;
}

function zoneName(id) { return (S.geo.zones[id] || {}).name || id; }

function buildEvents(raw, alerts) {
  const ev = [];
  for (const a of alerts) {
    ev.push({ t: a.t, kind: "ai", text: `AI alert · ${zoneName(a.zone)}: amber ${a.eta ? `in ~${a.eta} min` : "likely within 30 min"}` });
  }
  for (const h of raw.hotspots) {
    const warn = raw.ai ? (h.warning !== null ? ` · AI warned ${h.warning} min ahead` : " · no AI warning") : "";
    ev.push({ t: h.start, kind: h.peak >= S.geo.map.bands.red ? "red" : "amber", text: `Hotspot · ${zoneName(h.zone)} (peak ${h.peak.toFixed(1)})${warn}` });
  }
  for (const s of raw.lineup) {
    if (s.tier !== "headliner") continue;
    ev.push({ t: s.start, kind: "set", text: `${s.act} starts on ${s.stage}` });
    ev.push({ t: s.end, kind: "set", text: `${s.act} ends on ${s.stage}` });
  }
  return ev.sort((x, y) => x.t - y.t);
}

// --- drawing ------------------------------------------------------------------------------------
function poly(ctx, pts, close) {
  ctx.beginPath();
  pts.forEach(([x, y], i) => (i ? ctx.lineTo(X(x), Y(y)) : ctx.moveTo(X(x), Y(y))));
  if (close) ctx.closePath();
}
function dots(ctx, xy, colour, r) {
  if (!xy.length) return;
  ctx.fillStyle = colour;
  ctx.beginPath();
  for (let i = 0; i < xy.length; i += 2) {
    ctx.moveTo(xy[i] + r, xy[i + 1]);
    ctx.arc(xy[i], xy[i + 1], r, 0, TAU);
  }
  ctx.fill();
}
function faint(ctx, list, colour, r) {  // [x, y, alpha] dots that are fading in or out
  const base = ctx.globalAlpha;
  ctx.fillStyle = colour;
  for (let i = 0; i < list.length; i += 3) {
    ctx.globalAlpha = base * list[i + 2];
    ctx.beginPath();
    ctx.arc(list[i], list[i + 1], r, 0, TAU);
    ctx.fill();
  }
  ctx.globalAlpha = base;
}
function pill(ctx, x, y, text, fg, bg) {
  ctx.font = "600 11px 'Segoe UI', sans-serif";
  const w = ctx.measureText(text).width + 14;
  ctx.fillStyle = bg;
  ctx.beginPath();
  if (ctx.roundRect) ctx.roundRect(x - w / 2, y - 9, w, 18, 9); else ctx.rect(x - w / 2, y - 9, w, 18);
  ctx.fill();
  ctx.fillStyle = fg;
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillText(text, x, y + 0.5);
}
function band(d) {
  const b = S.geo.map.bands;
  return d >= b.red ? COL.red : d >= b.amber ? COL.amber : d >= b.green ? COL.yellow : COL.green;
}
const dotR = () => clamp(S.view.s, 1.6, 3.2);

function drawStatic() {  // the repo's map.svg (its dark copy unless M chose its own colours) on the page colour
  const v = S.view, c = S.layer, [bx, by, bw, bh] = S.base.box;
  const x = X(bx), y = Y(by), w = bw * v.s, h = bh * v.s;
  c.width = S.canvas.width;
  c.height = S.canvas.height;
  const ctx = c.getContext("2d");
  ctx.setTransform(v.dpr, 0, 0, v.dpr, 0, 0);
  ctx.fillStyle = COL.page;
  ctx.fillRect(0, 0, v.w, v.h);
  ctx.save();
  ctx.shadowColor = COL.shadow;
  ctx.shadowBlur = 28;
  ctx.fillRect(x, y, w, h);
  ctx.restore();
  ctx.drawImage(S.base[S.mapMode], x, y, w, h);
}

async function loadBasemap(url) {  // the SVG as it is, its dark copy, and its viewBox (the metre box it covers)
  const r = await fetch(url, { cache: "no-store" });
  if (!r.ok) throw new Error(`${url}: HTTP ${r.status}`);
  const text = await r.text();
  const vb = /viewBox="([^"]+)"/.exec(text);
  if (!vb) throw new Error(`${url} has no viewBox`);
  const [original, dark] = await Promise.all([svgImage(text), svgImage(darkSvg(text))]);
  return { original, dark, box: vb[1].trim().split(/[\s,]+/).map(Number) };
}

async function svgImage(text) {
  const img = new Image();
  img.src = URL.createObjectURL(new Blob([text], { type: "image/svg+xml" }));
  await img.decode();
  return img;
}

function darkSvg(text) {  // recolour by DARK_SVG; the drawing itself is untouched
  const doc = new DOMParser().parseFromString(text, "image/svg+xml"), D = DARK_SVG;
  if (doc.querySelector("parsererror")) throw new Error("map.svg does not parse");
  const swap = (el, attr, table) => {
    const c = table[(el.getAttribute(attr) || "").toUpperCase()];
    if (c) el.setAttribute(attr, c);
  };
  const solid = [];  // polygons that keep a class colour
  for (const el of doc.querySelectorAll("rect, polygon, line")) {
    const fill = (el.getAttribute("fill") || "").toUpperCase();
    if (el.tagName === "polygon" && fill.startsWith("#") && !D.fill[fill]) solid.push(svgPoints(el.getAttribute("points")));
    swap(el, "fill", D.fill);
    swap(el, "stroke", D.stroke);
  }
  const site = doc.querySelector("#site-boundary polygon");
  if (site) { site.setAttribute("fill", D.site.fill); site.setAttribute("stroke", D.site.stroke); }
  for (const t of doc.querySelectorAll("text")) {  // (x, y) is the label's centre; rotations turn about it
    const x = +t.getAttribute("x"), y = +t.getAttribute("y");
    if (!solid.some((p) => inPoly(x, y, p))) swap(t, "fill", D.text);
  }
  return new XMLSerializer().serializeToString(doc);
}

const svgPoints = (s) => s.trim().split(/\s+/).map((p) => p.split(",").map(Number));

function inPoly(x, y, p) {  // even-odd ray casting
  let hit = false;
  for (let i = 0, j = p.length - 1; i < p.length; j = i++) {
    const [xi, yi] = p[i], [xj, yj] = p[j];
    if (yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) hit = !hit;
  }
  return hit;
}

function drawWalkways(ctx) {
  const N = S.night, base = ctx.globalAlpha, green = S.geo.map.bands.green;
  ctx.lineCap = "round";
  ctx.lineJoin = "round";
  for (const L of S.geo.map.links) {
    const f = N.byKey[`${L.a}_${L.b}`], r = N.byKey[`${L.b}_${L.a}`];
    const d = ((f ? at(f.p) : 0) + (r ? at(r.p) : 0)) / (L.len * L.w);
    if (d < CFG.glowFrom) continue;
    ctx.globalAlpha = base * (d >= green ? 0.8 : 0.2 + (0.4 * (d - CFG.glowFrom)) / (green - CFG.glowFrom));
    ctx.strokeStyle = band(d);
    ctx.lineWidth = Math.max(L.w * S.view.s, 2.5);
    poly(ctx, L.path, false);
    ctx.stroke();
  }
  ctx.globalAlpha = base;
}

function drawHotZones(ctx, now) {
  const b = S.geo.map.bands, base = ctx.globalAlpha, pulse = 0.55 + 0.35 * Math.sin(now / 260);
  for (const z of S.night.zones) {
    const lv = z.z.scored ? at(z.lv) : null;
    if (lv === null || lv < b.amber) continue;
    const c = lv >= b.red ? COL.red : COL.amber;
    poly(ctx, z.z.poly, true);
    ctx.globalAlpha = base * 0.3;
    ctx.fillStyle = c;
    ctx.fill();
    ctx.globalAlpha = base * pulse;
    ctx.strokeStyle = c;
    ctx.lineWidth = 2.5;
    ctx.shadowColor = c;
    ctx.shadowBlur = 14;
    ctx.stroke();
    ctx.shadowBlur = 0;
  }
  ctx.globalAlpha = base;
}

function drawCrowds(ctx, now) {
  const ppd = CFG.peoplePerDot, r = dotR(), t = now / 1000;
  const full = { crowd: [], queue: [] }, part = { crowd: [], queue: [] };
  for (const z of S.night.zones) {
    for (const [kind, pts, arr] of [["crowd", z.crowd, z.p], ["queue", z.queue, z.q]]) {
      if (!pts) continue;
      const n = Math.min(pts.length, at(arr) / ppd), k = Math.floor(n);
      for (let j = 0; j < k; j++) {
        const [x, y] = pts[j];
        full[kind].push(X(x + 0.5 * Math.sin(t * 1.3 + j * 1.7)), Y(y + 0.5 * Math.cos(t * 1.1 + j * 2.3)));
      }
      if (n - k > 0.05 && k < pts.length) part[kind].push(X(pts[k][0]), Y(pts[k][1]), n - k);
    }
  }
  const m = MAPS[S.mapMode];
  dots(ctx, full.crowd, m.crowd, r);
  dots(ctx, full.queue, m.queue, r);
  faint(ctx, part.crowd, m.crowd, r);
  faint(ctx, part.queue, m.queue, r);
}

function drawWalkers(ctx) {
  const ppd = CFG.peoplePerDot, r = dotR(), full = [], part = [], p = [0, 0, 0, 0];
  for (const w of S.night.walk) {
    const n = Math.min(w.slots.length, at(w.p) / ppd);
    if (n < 0.05) continue;
    const k = Math.ceil(n);
    for (let j = 0; j < k; j++) {
      const sl = w.slots[j];
      along(w.g, ((sl.s0 + w.phase * sl.k) % 1) * w.g.len, p);
      const x = X(p[0] + p[2] * sl.off), y = Y(p[1] + p[3] * sl.off);
      if (j === k - 1 && n < k) part.push(x, y, n - j); else full.push(x, y);
    }
  }
  dots(ctx, full, MAPS[S.mapMode].walker, r);
  faint(ctx, part, MAPS[S.mapMode].walker, r);
}

function drawSets(ctx) {
  for (const s of S.night.sets) {
    if (S.T < s.start || S.T >= s.end) continue;
    const z = S.geo.zones[s.zone], top = Math.min(...z.poly.map((p) => p[1]));   // inside the top edge, clear of the map's own label
    pill(ctx, X(z.x), Y(top) + 11, `♪ ${s.act}`, COL.ink, COL.set);
  }
}

function drawAlerts(ctx, now) {
  const base = ctx.globalAlpha, lead = S.night.lead;
  for (const a of S.night.alerts) {
    if (S.T < a.t) break;
    const z = S.geo.zones[a.zone];
    if (!z || a.dup || S.T > a.end) continue;
    let text, colour = COL.ai;
    if (a.hit && S.T >= a.hit.start) text = `✓ AI warned ${a.hit.start - a.t} min ahead`;
    else if (!a.hit && S.T >= a.t + lead) {
      text = a.ok ? "AI alert: amber came" : "✗ false alert: no hotspot";
      colour = COL.muted;
    } else text = a.eta ? `AI: amber in ~${Math.max(1, Math.round(a.eta - (S.T - a.t)))} min` : `AI: hotspot within ${lead} min`;
    ctx.setLineDash([6, 5]);
    ctx.lineDashOffset = -now / 40;
    poly(ctx, z.poly, true);
    ctx.strokeStyle = colour;
    ctx.lineWidth = 2.2;
    ctx.stroke();
    ctx.setLineDash([]);
    pill(ctx, X(z.x), Y(z.y) - 22, text, COL.ink, colour);
  }
  ctx.globalAlpha = base;
}

function drawHotLabels(ctx) {
  const b = S.geo.map.bands;
  for (const z of S.night.zones) {
    const lv = z.z.scored ? at(z.lv) : null;
    if (lv === null || lv < b.amber) continue;
    pill(ctx, X(z.z.x), Y(z.z.y), `${z.z.name} · ${lv.toFixed(1)}`, COL.ink, lv >= b.red ? COL.red : COL.amber);
  }
}

function render(now) {
  const ctx = S.ctx, v = S.view, N = S.night;
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.globalAlpha = 1;
  ctx.drawImage(S.layer, 0, 0);
  ctx.setTransform(v.dpr, 0, 0, v.dpr, 0, 0);
  if (!N || S.phase === "loading") return;
  ctx.globalAlpha = S.phase === "fade" ? clamp(1 - S.phaseT / CFG.fadeMs, 0, 1) : 1;
  drawWalkways(ctx);
  drawHotZones(ctx, now);
  drawCrowds(ctx, now);
  drawWalkers(ctx);
  drawSets(ctx);
  if (S.showAI) drawAlerts(ctx, now);
  drawHotLabels(ctx);
  ctx.globalAlpha = 1;
}

// --- panels -------------------------------------------------------------------------------------
function legend() {
  const b = S.geo.map.bands, m = MAPS[S.mapMode], sw = (c) => `<i class="sw" style="background:${c}"></i>`;
  const dot = (c) => `<i class="dot" style="background:${c}"></i>`;
  $("legend").innerHTML =
    `<span>${dot(m.walker)}${CFG.peoplePerDot} people walking</span>` +
    `<span>${dot(m.crowd)}at a stage, bar or WC</span>` +
    `<span>${dot(m.queue)}queuing outside a gate</span>` +
    `<span>busy walkway, people/m²: ${sw(COL.green)}${CFG.glowFrom}–${b.green} ${sw(COL.yellow)}${b.green}–${b.amber} ${sw(COL.amber)}${b.amber}–${b.red} ${sw(COL.red)}${b.red}+</span>` +
    `<span><i class="ring"></i>hotspot: level ${b.amber}+ amber, ${b.red}+ red (people/m² or queue-wait equivalent)</span>` +
    `<span><i class="ring ai"></i>AI alert</span><span>${sw(COL.set)}set playing</span>`;
  $("dot-note").textContent = `each dot ≈ ${CFG.peoplePerDot} people; where it sits on a walkway is illustrative`;
}

function sizeChart() {
  const c = $("chart");
  c.width = Math.round(c.clientWidth * S.view.dpr);
  c.height = Math.round(c.clientHeight * S.view.dpr);
}

function chart() {
  const c = $("chart"), ctx = c.getContext("2d"), N = S.night, w = c.width, h = c.height, dpr = S.view.dpr;
  ctx.clearRect(0, 0, w, h);
  const last = Math.floor(S.T), x = (i) => (i / (N.n - 1)) * w, y = (v) => h - 2 - (v / N.siteMax) * (h * 0.85);
  ctx.beginPath();
  ctx.moveTo(0, h);
  for (let i = 0; i <= last; i++) ctx.lineTo(x(i), y(N.site[i]));
  ctx.lineTo(x(last), h);
  ctx.closePath();
  ctx.fillStyle = "rgba(127, 166, 255, 0.28)";
  ctx.fill();
  ctx.fillStyle = COL.red;
  const bw = Math.max(1, w / N.n);
  for (let i = 0; i <= last; i++) if (N.hotCount[i]) ctx.fillRect(x(i), h - N.hotCount[i] * 4 * dpr, bw, N.hotCount[i] * 4 * dpr);
  ctx.fillStyle = COL.white;
  ctx.fillRect(x(S.T), 0, 1.5 * dpr, h);
}

function showFeed() {
  if (!S.feedDirty) return;
  S.feedDirty = false;
  $("feed").innerHTML = S.feed
    .filter((e) => S.showAI || e.kind !== "ai")
    .map((e) => `<div class="${e.kind}"><span class="t">${clock(e.t)}</span>${esc(e.text)}</div>`)
    .join("");
}

function fireEvents() {
  const N = S.night;
  if (!N || S.T === S.evT) return;
  for (const e of N.events) if (e.t > S.evT && e.t <= S.T) { S.feed.unshift(e); S.feedDirty = true; }
  S.feed.length = Math.min(S.feed.length, CFG.feedSize);
  S.evT = S.T;
}

function dataset() {
  const m = S.manifest, N = S.night, done = S.played.has(N.id);
  const rows = S.played.size * m.rows_per_night + (done ? 0 : Math.floor(S.T + 1) * Object.keys(N.raw.zones).length);
  $("dataset").innerHTML = `the forecaster's dataset grows night by night: <b>${fmt(rows)}</b> rows (zone × minute) from ` +
    `<b>${S.played.size}</b> finished night${S.played.size === 1 ? "" : "s"}${done ? "" : " and this one"} · ` +
    `each night adds <b>${fmt(m.rows_per_night)}</b> · replays ready <b>${m.nights.length}</b> of ${m.total_nights}`;
}

function heat(h) { return h >= 7 ? COL.red : h >= 4 ? COL.amber : h >= 1 ? "#a16207" : "#334155"; }

function tiles() {
  const m = S.manifest;
  if (!m) return;
  const box = $("tiles"), byId = new Map(m.nights.map((n) => [n.id, n]));
  const total = Math.max(m.total_nights, ...m.nights.map((n) => n.id));
  if (box.childElementCount !== total) {
    box.innerHTML = "";
    for (let id = 1; id <= total; id++) {
      const d = document.createElement("div");
      d.className = "tile";
      d.dataset.id = id;
      d.onclick = () => jump(id);
      box.appendChild(d);
    }
  }
  for (const d of box.children) {
    const id = Number(d.dataset.id), e = byId.get(id);
    d.classList.toggle("avail", !!e);
    d.classList.toggle("played", S.played.has(id));
    d.classList.toggle("now", !!S.night && S.night.id === id);
    if (e) {
      d.style.setProperty("--c", heat(e.hotspots));
      d.title = `night ${id}: ${e.hotspots} hotspots · ${fmt(e.attendance)} people`;
    }
  }
}

function hud() {
  const N = S.night;
  $("clock").textContent = N ? clock(S.T) : "--:--";
  $("speed").textContent = (S.paused ? "❚❚ paused" : `▶ ${S.speed} simulated minutes per second`) +
    (DEBUG ? ` · ${Math.round(S.fps)} fps` : "");
  if (!N || S.phase === "loading") return;
  const walking = at(N.raw.site.walking), inside = at(N.raw.site.inside), hot = N.hotCount[Math.floor(S.T)];
  $("s-site").textContent = fmt(walking + inside);
  $("s-walk").textContent = fmt(walking);
  $("s-queue").textContent = fmt(at(N.raw.site.queuing));
  $("s-hot").textContent = hot;
  $("s-hot").classList.toggle("on", hot > 0);
  const begun = N.raw.hotspots.filter((h) => h.start <= S.T);
  $("s-night").textContent = begun.length;
  $("ai-row").style.display = N.raw.ai && S.showAI ? "" : "none";
  $("s-ai").textContent = `${begun.filter((h) => h.warning !== null).length} of ${begun.length}`;
  chart();
  showFeed();
  dataset();
}

function titles() {
  const r = S.night.raw;
  $("night-no").textContent = `Night ${r.id}`;
  $("night-of").textContent = `of ${S.manifest.total_nights}`;
  $("night-info").textContent = `${fmt(r.attendance)} people · arrivals peak ${r.arrival_profile} · ${r.headliner.act} on ` +
    `${r.headliner.stage} at ${r.headliner.start}` + (r.ai ? " · AI alerts from a forecaster that never saw this night" : "");
}

function introCard() {
  const r = S.night.raw, stages = {};
  for (const s of r.lineup) stages[s.stage] = (stages[s.stage] || 0) + 1;
  const ai = r.ai
    ? `<p class="ai-line">AI alerts tonight come from a forecaster that never saw this night (a test night of split ${r.ai.seed}).</p>`
    : `<p class="muted">No AI alerts tonight: this night helped train or tune every forecaster, so alerts here would not be a fair test.</p>`;
  return `<h1>Night ${r.id}</h1><h2>one of ${S.manifest.total_nights} SIMULATED nights · 18:00 to 03:30</h2>` +
    `<p class="big">${fmt(r.attendance)} people · arrivals peak ${esc(r.arrival_profile)}</p>` +
    `<p>Top of the bill: <b>${esc(r.headliner.act)}</b> on ${esc(r.headliner.stage)} at ${esc(r.headliner.start)}</p>` +
    `<p class="muted">${Object.entries(stages).map(([k, v]) => `${esc(k)}: ${v} sets`).join(" · ")}</p>${ai}`;
}

function outroCard() {
  const r = S.night.raw, hs = r.hotspots;
  const peak = hs.reduce((m, h) => (!m || h.peak > m.peak ? h : m), null);
  let ai = "";
  if (r.ai) {
    const warned = hs.filter((h) => h.warning !== null), wrong = r.ai.alerts.filter((a) => !a.ok).length;
    ai = `<p class="ai-line">AI warned ${warned.length} of ${hs.length} hotspots ahead` +
      (warned.length ? ` · median ${median(warned.map((h) => h.warning))} min` : "") +
      ` · ${wrong} false alert${wrong === 1 ? "" : "s"}</p>`;
  }
  const check = r.check.same_as_training_data
    ? "This replay matches, minute by minute, the night the forecaster learned from or was tested on."
    : "Warning: this re-run differs from the stored night table.";
  return `<h1>Night ${r.id} done</h1><h2>18:00 to 03:30, SIMULATED</h2>` +
    `<p class="big">${hs.length} hotspot${hs.length === 1 ? "" : "s"}` +
    (peak ? ` · peak ${peak.peak.toFixed(1)} at ${esc(zoneName(peak.zone))} from ${clock(peak.start)}` : "") + `</p>${ai}` +
    `<p class="rows">+${fmt(S.manifest.rows_per_night)} rows for the forecaster's dataset</p><p class="muted">${check}</p>`;
}

function card(html) {
  const c = $("card");
  if (html) { c.innerHTML = html; c.classList.remove("hidden"); } else c.classList.add("hidden");
}

// --- playback -----------------------------------------------------------------------------------
function setPhase(p) {
  S.phase = p;
  S.phaseT = 0;
  card(p === "intro" ? introCard() : p === "outro" ? outroCard() : null);
}

function step(dt) {
  const N = S.night;
  if (!N || S.phase === "loading" || S.paused) return;
  S.phaseT += dt;
  if (S.phase === "intro" && S.phaseT >= CFG.introMs) setPhase("play");
  else if (S.phase === "play") {
    S.T = Math.min(N.n - 1, S.T + (dt / 1000) * S.speed);
    if (S.T >= N.n - 1) { S.played.add(N.id); tiles(); setPhase("outro"); }
  } else if (S.phase === "outro" && S.phaseT >= CFG.outroMs) setPhase("fade");
  else if (S.phase === "fade" && S.phaseT >= CFG.fadeMs) { advance(+1); return; }
  for (const w of N.walk) w.phase += (Math.max(0.05, at(w.s)) * CFG.walkGain * (dt / 1000)) / w.g.len;
  fireEvents();
}

function fetchNight(id) {
  if (!S.cache.has(id)) {
    const entry = S.manifest.nights.find((n) => n.id === id);
    S.cache.set(id, getJSON(`/replays/${entry.file}`));
    while (S.cache.size > CFG.cachedNights) S.cache.delete(S.cache.keys().next().value);
  }
  return S.cache.get(id);
}

async function loadNight(i) {
  S.busy = true;
  setPhase("loading");
  try {
    S.idx = i;
    const raw = await fetchNight(S.playlist[i]);
    S.night = prepareNight(raw);
    S.T = 0;
    S.evT = -1;
    S.feed = [];
    S.feedDirty = true;
    titles();
    tiles();
    if (S.playlist.length > 1) fetchNight(S.playlist[(i + 1) % S.playlist.length]).catch(() => {});
    if (S.seekOnce) {
      S.T = clamp(minuteOf(S.seekOnce), 0, S.night.n - 1);
      S.seekOnce = null;
      setPhase("play");
      fireEvents();
      if (S.pauseOnce) { S.paused = true; S.pauseOnce = false; }
    } else setPhase("intro");
  } finally {
    S.busy = false;
  }
}

async function advance(delta) {
  if (S.busy || !S.playlist.length) return;
  S.busy = true;
  setPhase("loading");
  if (S.idx + delta >= S.playlist.length) await refreshManifest().catch(() => {});
  S.busy = false;
  const n = S.playlist.length;
  await loadNight((((S.idx + delta) % n) + n) % n);
}

function jump(id) {
  const i = S.playlist.indexOf(id);
  if (i >= 0 && !S.busy) loadNight(i);
}

async function refreshManifest() {
  const m = await getJSON("/replays/manifest.json");
  S.manifest = m;
  const ids = m.nights.filter((n) => !Q.has("tested") || n.ai_seed !== null).map((n) => n.id).sort((a, b) => a - b);
  const want = (Q.get("nights") || "").split(",").map(Number).filter((n) => n > 0);
  const current = S.playlist[S.idx];
  S.playlist = want.length ? want.filter((id) => ids.includes(id)) : ids;
  if (S.playlist.includes(current)) S.idx = S.playlist.indexOf(current);
  tiles();
}

function layout() {
  const dpr = window.devicePixelRatio || 1, w = innerWidth, h = innerHeight;
  S.canvas.width = Math.round(w * dpr);
  S.canvas.height = Math.round(h * dpr);
  const panels = !document.body.classList.contains("no-panels");
  const box = panels ? { l: 24, r: 324, t: 104, b: 150 } : { l: 20, r: 20, t: 20, b: 40 };
  const [bx, by, bw, bh] = S.base.box, aw = w - box.l - box.r, ah = h - box.t - box.b;
  const s = Math.max(0.1, Math.min(aw / bw, ah / bh));          // px per metre: the whole map.svg fits
  const left = box.l + (aw - bw * s) / 2, top = box.t + (ah - bh * s) / 2;
  S.view = { dpr, w, h, s, ox: left - bx * s, oy: top - by * s };  // X(bx) = left: the SVG's viewBox corner
  drawStatic();
  sizeChart();
  if (S.night) hud();   // resizing a canvas clears it: redraw the chart now, not at the next panel update
}

function onKey(e) {
  const k = e.key.toLowerCase();
  if (k === " ") { S.paused = !S.paused; e.preventDefault(); }
  else if (k === "arrowright") advance(+1);
  else if (k === "arrowleft") advance(-1);
  else if (k === "arrowup" || k === "arrowdown") {
    const i = Math.max(0, CFG.speeds.indexOf(S.speed));
    S.speed = CFG.speeds[clamp(i + (k === "arrowup" ? 1 : -1), 0, CFG.speeds.length - 1)];
  } else if (k === "a") { S.showAI = !S.showAI; S.feedDirty = true; }
  else if (k === "m") { S.mapMode = S.mapMode === "dark" ? "original" : "dark"; drawStatic(); legend(); }
  else if (k === "h") { document.body.classList.toggle("no-panels"); layout(); }
  else if (k === "f") { if (document.fullscreenElement) document.exitFullscreen(); else document.documentElement.requestFullscreen(); }
  else if (k === "s" && (S.phase === "intro" || S.phase === "outro")) S.phaseT = 1e9;
}

function showError(err) {
  console.error(err);
  if (!DEBUG) return;
  const el = $("error");
  el.textContent = String((err && err.stack) || err);
  el.classList.remove("hidden");
}

function frame(now) {
  const dt = Math.min(100, now - (S.last || now));
  S.last = now;
  if (dt > 0) S.fps = 0.95 * S.fps + 0.05 * (1000 / dt);
  try {
    step(dt);
    render(now);
    if (now - S.lastHud > 100) { hud(); S.lastHud = now; }
  } catch (err) {
    showError(err);
  }
  requestAnimationFrame(frame);
}

async function boot() {
  S.canvas = $("map");
  S.ctx = S.canvas.getContext("2d");
  const sp = Number(Q.get("speed"));
  if (sp > 0) S.speed = sp;
  addEventListener("error", (ev) => showError(ev.error || ev.message));
  addEventListener("unhandledrejection", (ev) => showError(ev.reason));
  for (;;) {
    try {
      S.base = S.base || (await loadBasemap(CFG.basemap));
      S.geo = prepareMap(await getJSON("/replays/map.json"));
      await refreshManifest();
      if (S.playlist.length) break;
    } catch (err) {
      if (DEBUG) console.warn(err);
    }
    card("<h1>Waiting for the twin</h1><p>No nights yet. On this laptop, run:</p><p class='muted'>python -m scripts.export_replays</p>");
    await sleep(3000);
  }
  legend();
  layout();
  addEventListener("resize", layout);
  addEventListener("keydown", onKey);
  setInterval(() => refreshManifest().catch(() => {}), CFG.pollMs);
  await loadNight(Math.max(0, S.playlist.indexOf(Number(Q.get("start")))));
  requestAnimationFrame(frame);
}

boot();
