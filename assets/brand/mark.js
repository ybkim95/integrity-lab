/* Integrity Lab — "Seven Strata".
 * Seven precision isometric slabs stacked into a crystalline verification column,
 * hovering above a hairline isometric reference grid. Each stratum is one of the
 * 7 NIST AI RMF pillars, tinted across a smooth cobalt->emerald->amber->coral prism.
 * At rest the column is in razor-sharp alignment; in the launch film a reversal wave
 * shears the strata apart mid-flight and they settle back into equilibrium.
 *
 * One pure module draws the live web mark, the static SVG/favicon, and the 4200ms
 * frame-exact launch animation. Works in the browser (window.IntegrityMark) and in
 * Node/Playwright (module.exports). */
(function (root) {
  "use strict";

  // --- isometric projection: ground (x,y) + height z -> screen (sx, sy) ---
  const C = Math.cos(Math.PI / 6), S = 0.5;          // 30deg iso
  const P = (x, y, z) => [(x - y) * C, (x + y) * S - z];

  // --- column geometry (units are arbitrary; the viewBox is fit around them) ---
  const N = 7;                                        // 7 NIST pillars
  const HS = 0.50;                                    // slab half-footprint
  const TH = 0.165;                                   // slab thickness
  const GAP = 0.052;                                  // vertical air between strata
  const FLOAT = 0.14;                                 // how far the stack hovers
  const STEP = TH + GAP;
  const zBase = k => FLOAT + k * STEP;

  // --- prism palette: a smooth optical spectrum sampled at the 7 strata ---
  const toLin = hex => { const n = parseInt(hex.slice(1), 16); return [(n >> 16) & 255, (n >> 8) & 255, n & 255].map(v => (v / 255) ** 2.2); };
  const STOPS = [                                     // cohesive optical spectrum: cool base -> warm crown
    [0.00, toLin("#2F6BF3")],                         // cobalt
    [0.30, toLin("#1E8FD0")],                         // azure
    [0.56, toLin("#17A79A")],                         // teal
    [0.80, toLin("#2FA85A")],                         // emerald
    [1.00, toLin("#F2B01E")],                         // amber crown
  ];
  function spectrum(u) {                              // u in [0,1] -> sRGB [0..255]
    u = Math.max(0, Math.min(1, u));
    let a = STOPS[0], b = STOPS[STOPS.length - 1];
    for (let i = 0; i < STOPS.length - 1; i++) if (u >= STOPS[i][0] && u <= STOPS[i + 1][0]) { a = STOPS[i]; b = STOPS[i + 1]; break; }
    const f = b[0] === a[0] ? 0 : (u - a[0]) / (b[0] - a[0]);
    return a[1].map((v, i) => 255 * ((v + (b[1][i] - v) * f) ** (1 / 2.2)));
  }
  const mix = (c, k) => "rgb(" + c.map(v => Math.round(k > 0 ? v + (255 - v) * k : v * (1 + k))).join(",") + ")";

  // --- perturbation: a per-stratum horizontal screen shear (column stays vertical) ---
  const smooth = (x, a, b) => { const t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
  // one-shot launch shear for stratum k at time ms: enters, reverses mid-flight, settles to 0
  function filmShear(k, ms) {
    if (ms <= 0 || ms >= 4200) return 0;
    const amp = 0.46 * smooth(ms, 280, 1300) * (1 - smooth(ms, 2650, 3950));
    const rev = Math.tanh((ms - 2180) / 170);        // policy reversal: sign flips mid-flight
    const travel = ms / 405;
    const settle = ms > 3500 ? 0.05 * Math.exp(-(ms - 3500) / 320) * Math.sin((ms - 3500) / 85) : 0;
    return amp * rev * Math.sin(k * 0.95 - travel) + settle * (k - (N - 1) / 2);
  }
  // perpetual, calm shear for the live web mark
  const liveShear = (k, t) => 0.11 * Math.sin(k * 0.8 - t * 1.35) * (0.6 + 0.4 * Math.sin(t * 0.4));
  // ground displacement that moves a slab purely sideways on screen by H
  const slide = H => [H / (2 * C), -H / (2 * C)];

  // --- build the painter-ordered face list for one frame ---
  function faces(shearOf, opts) {
    const n = opts.n, out = [];
    for (let k = 0; k < n; k++) {
      const [ox, oy] = slide(shearOf(k));
      const zt = zBase(k) + TH, zb = zBase(k);
      const g = (sx, sy) => [ox + sx, oy + sy];
      const A = g(HS, -HS), B = g(HS, HS), Cc = g(-HS, HS), D = g(-HS, -HS);
      const At = P(A[0], A[1], zt), Bt = P(B[0], B[1], zt), Ct = P(Cc[0], Cc[1], zt), Dt = P(D[0], D[1], zt);
      const Ab = P(A[0], A[1], zb), Bb = P(B[0], B[1], zb), Cb = P(Cc[0], Cc[1], zb);
      const base = spectrum(k / (n - 1));
      const d = pts => "M" + pts.map(p => p[0].toFixed(4) + " " + p[1].toFixed(4)).join("L") + "Z";
      // left face (dark), right face (mid), top face (bright) — drawn far->near within the slab
      out.push({ d: d([Bt, Ct, Cb, Bb]), g: [Ct[0], Ct[1], Bb[0], Bb[1]], c: [mix(base, -0.12), mix(base, -0.30)] });
      out.push({ d: d([At, Bt, Bb, Ab]), g: [At[0], At[1], Bb[0], Bb[1]], c: [mix(base, 0.02), mix(base, -0.16)] });
      out.push({ d: d([At, Bt, Ct, Dt]), g: [Dt[0], Dt[1], Bt[0], Bt[1]], c: [mix(base, 0.24), mix(base, 0.05)] });
    }
    return out;                                       // bottom stratum first, top last
  }

  function gridLines(G, m) {
    const out = [];
    for (let i = 0; i <= m; i++) { const u = -G + 2 * G * i / m; out.push([P(u, -G, 0), P(u, G, 0)], [P(-G, u, 0), P(G, u, 0)]); }
    return out;
  }

  function bounds(frames, opts) {
    let minx = 1e9, miny = 1e9, maxx = -1e9, maxy = -1e9;
    const hit = p => { minx = Math.min(minx, p[0]); maxx = Math.max(maxx, p[0]); miny = Math.min(miny, p[1]); maxy = Math.max(maxy, p[1]); };
    if (opts.grid) gridLines(opts.G, 6).forEach(([a, b]) => { hit(a); hit(b); });
    frames.forEach(fs => fs.forEach(f => f.d.slice(1).split(/[ML]/).forEach(s => {
      const xy = s.replace("Z", "").trim().split(" "); if (xy.length === 2) hit([+xy[0], +xy[1]]);
    })));
    return [minx - opts.pad, miny - opts.pad, maxx - minx + 2 * opts.pad, maxy - miny + 2 * opts.pad];
  }
  // tight box around the resting mark (static logos / favicon)
  const restBox = opts => bounds([faces(() => 0, opts)], opts);
  // wide fixed box across the whole 4200ms film, so the mark never shifts (mount / makeLogo / frames)
  function box(opts) {
    const frames = [];
    for (let ms = 0; ms <= 4200; ms += 60) frames.push(faces(k => filmShear(k, ms), opts));
    return bounds(frames, opts);
  }

  function theme(t) {
    return t === "dark"
      ? { ink: "#060810", grid: "#242a35", gridW: 0.007 }
      : { ink: "#0b0d13", grid: "#c3c7cf", gridW: 0.007 };
  }

  function resolve(o) {
    o = Object.assign({ theme: "light", favicon: false, film: false, grid: true, n: N, pad: 0.12, sw: 0.0075, G: 0.64 }, o);
    if (o.favicon) { o.grid = false; o.sw = 0.022; o.pad = 0.07; }   // crisp at 16-32px: bolder edges, no grid
    return o;
  }

  // --- static standalone SVG string (favicon + social cards; film:true for sheared frames) ---
  function svgText(t, opts) {
    const o = resolve(opts || {}), th = theme(o.theme);
    const vb = o.film ? box(o) : restBox(o);
    const fs = faces(k => (o.film ? filmShear(k, t || 0) : 0), o);
    let s = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${vb.map(v => v.toFixed(3)).join(" ")}">`;
    s += "<defs>";
    fs.forEach((f, i) => { s += `<linearGradient id="il${i}" gradientUnits="userSpaceOnUse" x1="${f.g[0].toFixed(3)}" y1="${f.g[1].toFixed(3)}" x2="${f.g[2].toFixed(3)}" y2="${f.g[3].toFixed(3)}"><stop offset="0" stop-color="${f.c[0]}"/><stop offset="1" stop-color="${f.c[1]}"/></linearGradient>`; });
    s += "</defs>";
    if (o.grid) s += `<g stroke="${th.grid}" stroke-width="${th.gridW}" stroke-linecap="round">` + gridLines(o.G, 6).map(([a, b]) => `<line x1="${a[0].toFixed(3)}" y1="${a[1].toFixed(3)}" x2="${b[0].toFixed(3)}" y2="${b[1].toFixed(3)}"/>`).join("") + "</g>";
    s += `<g stroke="${th.ink}" stroke-width="${o.sw}" stroke-linejoin="round">` + fs.map((f, i) => `<path d="${f.d}" fill="url(#il${i})"/>`).join("") + "</g></svg>";
    return s;
  }

  // --- live animated mark mounted into an <svg> host ---
  const NS = "http://www.w3.org/2000/svg"; let uid = 0;
  function build(host, o) {
    const th = theme(o.theme), id = "m" + (++uid) + "-";
    const mk = (tag, a, p) => { const e = document.createElementNS(NS, tag); for (const k in a) e.setAttribute(k, a[k]); if (p) p.appendChild(e); return e; };
    while (host.firstChild) host.removeChild(host.firstChild);
    host.setAttribute("viewBox", box(o).join(" "));
    const defs = mk("defs", {}, host);
    if (o.grid) { const g = mk("g", { stroke: th.grid, "stroke-width": th.gridW, "stroke-linecap": "round" }, host); for (const [a, b] of gridLines(o.G, 6)) mk("line", { x1: a[0], y1: a[1], x2: b[0], y2: b[1], "vector-effect": "non-scaling-stroke" }, g); }
    const tg = mk("g", { stroke: th.ink, "stroke-width": o.sw, "stroke-linejoin": "round" }, host);
    const first = faces(() => 0, o);
    const parts = first.map((f, i) => {
      const lg = mk("linearGradient", { id: id + i, gradientUnits: "userSpaceOnUse" }, defs);
      return { lg, s0: mk("stop", { offset: 0 }, lg), s1: mk("stop", { offset: 1 }, lg), path: mk("path", { fill: `url(#${id + i})`, "vector-effect": "non-scaling-stroke" }, tg) };
    });
    return function draw(shearOf) {
      faces(shearOf, o).forEach((f, i) => {
        const p = parts[i];
        p.path.setAttribute("d", f.d);
        p.lg.setAttribute("x1", f.g[0]); p.lg.setAttribute("y1", f.g[1]); p.lg.setAttribute("x2", f.g[2]); p.lg.setAttribute("y2", f.g[3]);
        p.s0.setAttribute("stop-color", f.c[0]); p.s1.setAttribute("stop-color", f.c[1]);
      });
    };
  }

  function mount(host, opts) {
    const o = resolve(opts || {}), draw = build(host, o);
    const reduce = typeof matchMedia !== "undefined" && matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (o.still || reduce) { draw(() => 0); return; }
    let on = true, raf = 0, last = 0, t = 0;
    const loop = now => {
      raf = 0; if (!on || (typeof document !== "undefined" && document.hidden)) return;
      if (last) t += Math.min(now - last, 50) / 1000; last = now;
      draw(k => liveShear(k, t));
      raf = requestAnimationFrame(loop);
    };
    const go = () => { if (!raf && on && !(typeof document !== "undefined" && document.hidden)) { last = 0; raf = requestAnimationFrame(loop); } };
    if (typeof IntersectionObserver !== "undefined") new IntersectionObserver(es => { on = es[0].isIntersecting; go(); }).observe(host);
    if (typeof document !== "undefined") document.addEventListener("visibilitychange", go);
    draw(() => 0); go();
  }

  // --- deterministic frame-exact driver for the 60fps Playwright launch film ---
  function makeLogo(rootEl, opts) {
    const o = resolve(opts || {});
    const host = rootEl.tagName && rootEl.tagName.toLowerCase() === "svg" ? rootEl : (() => { const s = document.createElementNS(NS, "svg"); s.setAttribute("width", "100%"); s.setAttribute("height", "100%"); rootEl.appendChild(s); return s; })();
    const draw = build(host, o);
    draw(() => 0);                                    // settle to the resting mark
    return { at: ms => draw(k => (ms <= 0 || ms >= 4200) ? 0 : filmShear(k, ms)) };
  }

  const api = { svgText, mount, makeLogo, faces, spectrum, box };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.IntegrityMark = api;
})(typeof window !== "undefined" ? window : globalThis);
