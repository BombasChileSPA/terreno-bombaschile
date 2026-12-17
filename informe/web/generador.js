/* Generador del informe de puesta en marcha / inspección (versión web).
   Port a JavaScript de informe/generar.py + informe/analisis.py: produce el mismo HTML del informe,
   a partir del paquete .zip que exporta la app de terreno (formato bch-terreno/1).
   Funciona en el navegador (docs/informe/) y en Node (pruebas: informe/web/probar.js).
   Si cambias la lógica del informe, cámbiala aquí y en generar.py / analisis.py. */
(function (G) {
"use strict";

const MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"];
const TRABAJOS = {
  "Instalación nueva": "la instalación del grupo motobomba sumergible, de las piezas especiales de descarga, canalización eléctrica, tablero y puesta en marcha del sistema",
  "Reemplazo de bomba": "el retiro de la bomba existente, la instalación de la nueva bomba y la puesta en marcha del sistema",
  "Reemplazo de motor": "el retiro del motor existente, la instalación del nuevo motor sumergible y la puesta en marcha del sistema",
  "Reemplazo de bomba y motor": "el retiro del equipo existente, la instalación del nuevo grupo motobomba sumergible y la puesta en marcha del sistema",
  "Mantención": "la mantención del equipo de bombeo y su posterior puesta en marcha",
};
const AZUL = "#003F94", MARINO = "#0C1A48", CLARO = "#DDE3F0", GRIS = "#6B6B6B";

// ---------------------------------------------------------------- utilidades
const vacio = x => x === undefined || x === null || x === "";
const esc = x => (x === undefined || x === null ? "" : String(x)).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#x27;");
const esInf = s => ["inf", "∞", "infinito"].includes(String(s || "").trim().toLowerCase());
const t1 = v => v.toFixed(1);
const maxA = a => Math.max(...a), minA = a => Math.min(...a);
const esMayus = s => s === s.toUpperCase() && s !== s.toLowerCase();

function num(s) {
  if (vacio(s)) return null;
  if (typeof s === "number") return s;
  if (typeof s === "boolean") return s ? 1 : 0;
  let t = String(s).trim().replace(/ /g, "");
  if (t.includes(",")) t = t.replace(/\./g, "").replace(/,/g, ".");
  if (!t || !/^[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?$/.test(t)) return null;
  return Number(t);
}

function fmt(v, dec = 1) {
  if (v === null || v === undefined) return "–";
  let s = Number(v).toFixed(dec), neg = s[0] === "-";
  if (neg) s = s.slice(1);
  let [e, f] = s.split(".");
  e = e.replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  return (neg ? "-" : "") + e + (f !== undefined ? "," + f : "");
}
const fmtQ = v => fmt(v, v !== null && v !== undefined && Number.isInteger(Number(v)) ? 0 : 1);

function isoFecha(iso) {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(iso || ""));
  if (!m) return null;
  const y = +m[1], mo = +m[2], d = +m[3], dt = new Date(Date.UTC(y, mo - 1, d));
  return dt.getUTCMonth() === mo - 1 && dt.getUTCDate() === d ? {y, mo, d} : null;
}
const p2 = x => String(x).padStart(2, "0");
const fechaLarga = iso => { const f = isoFecha(iso); return f ? `${p2(f.d)} de ${MESES[f.mo - 1]} de ${f.y}` : (iso || "–"); };
const fechaCorta = iso => { const f = isoFecha(iso); return f ? `${p2(f.d)}-${p2(f.mo)}-${String(f.y).padStart(4, "0")}` : (iso || "–"); };
const sinPar = t => (t || "").replace(/\s*\([^)]*\)/g, "").trim();
function minus(t) {
  t = (t || "").trim().replace(/\.+$/, "");
  const c = t.slice(1, 2);
  return c && c === c.toLowerCase() && c !== c.toUpperCase() ? t.slice(0, 1).toLowerCase() + t.slice(1) : t;
}

// ---------------------------------------------------------------- análisis (analisis.py)
const _f = (v, dec = 1) => fmt(v, dec);
function _paso(rango, objetivo = 6) {
  for (const x of [0.5, 1, 2, 5, 10, 20, 25, 50, 100, 200, 500]) if (rango / x <= objetivo) return x;
  return 1000;
}
const C_HW = {"Acero galvanizado": 120, "Acero negro": 120, "PVC": 150, "HDPE": 150, "Manguera flexible": 140, "Acero inoxidable": 140};

function pulg(s) {
  const t = String(s || "").replace(/"/g, "").replace(/″/g, "").replace(/,/g, ".").trim();
  if (!t) return null;
  const partes = t.split(/\s+/);
  const nn = x => (/^[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?$/.test(x) ? Number(x) : NaN);
  let v = nn(partes[0]);
  if (isNaN(v)) return null;
  if (partes.length > 1 && partes[1].includes("/")) {
    const [a, b] = partes[1].split("/"), A = nn(a), B = nn(b);
    if (isNaN(A) || isNaN(B) || B === 0 || partes[1].split("/").length !== 2) return null;
    v += A / B;
  }
  return v;
}

function perdidaHw(q, d, largo, material) {
  if (!(q && d && largo)) return null;
  const c = C_HW[material] || 120;
  return 1.10 * 10.67 * largo * Math.pow(q / 1000, 1.852) / (Math.pow(c, 1.852) * Math.pow(d * 0.0254, 4.87));
}

function calcular(d, n, res) {
  const nd = res.nivel_dinamico_final ?? null, qf = res.caudal_final ?? null;
  const abat = res.abatimiento ?? null, qesp = res.caudal_especifico ?? null;
  const p = n("p_desc");
  const lcol = n("col_largo") !== null ? n("col_largo") + (n("col_largo2") || 0) : null;
  const pb = n("prof_bomba") !== null ? n("prof_bomba") : lcol;
  let hfCol = perdidaHw(qf, pulg(d("col_diam")), n("col_largo") || pb, d("col_mat"));
  if (hfCol !== null && n("col_largo2") && pulg(d("col_diam2"))) hfCol += perdidaHw(qf, pulg(d("col_diam2")), n("col_largo2"), d("col_mat"));
  const hfImp = perdidaHw(qf, pulg(d("imp_diam")), n("imp_largo"), d("imp_mat"));
  const z = n("z_desc");
  let hdin = null, modoH = null;
  if (nd !== null && p !== null) { hdin = nd + p * 10.197 + (hfCol || 0); modoH = "presion"; }
  else if (nd !== null && z !== null) { hdin = nd + (hfCol || 0) + z + (hfImp || 0); modoH = "desnivel"; }
  const V = ["v12", "v23", "v31"].map(n), I = ["i1", "i2", "i3"].map(n);
  const suma = a => a.reduce((x, y) => x + y, 0);
  const vavg = V.every(x => x !== null) ? suma(V) / 3 : null;
  const iavg = I.every(x => x !== null) ? suma(I) / 3 : null;
  const fp = n("fp");
  const pelCalc = (vavg && iavg && fp) ? Math.sqrt(3) * vavg * iavg * fp / 1000 : null;
  const pel = n("kw_med") || pelCalc;
  const phid = (qf && hdin) ? 9.81 * (qf / 1000) * hdin : null;
  const efic = (phid && pel) ? phid / pel : null;
  const carga = (iavg && n("m_in")) ? iavg / n("m_in") : null;
  const kwhM3 = (pel && qf) ? pel / (qf * 3.6) : null;
  const horas = n("horas_dia");
  const kwhMes = (pel && horas) ? pel * horas * 30 : null;
  const costo = (kwhMes && n("tarifa")) ? kwhMes * n("tarifa") : null;
  const curva = [];
  for (let i = 1; i <= 5; i++) if (n("curva_q" + i) !== null && n("curva_h" + i) !== null) curva.push([n("curva_q" + i), n("curva_h" + i)]);
  curva.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const sc = k => d(k).replace(/"/g, "").trim();
  return {nd, qf, abat, qesp, p, hdin, hf_col: hfCol, hf_imp: hfImp, z, modo_h: modoH, V, I, vavg, iavg, fp, pel,
    pel_medida: !!n("kw_med"), phid, efic, carga, kwh_m3: kwhM3, kwh_mes: kwhMes, costo,
    horas, pb, curva, n_est: n("n_est"), prof_pozo: n("prof_pozo"), sumer_min: n("sumer_min"),
    diam_pozo: sc("diam_pozo"), col_diam: [sc("col_diam"), n("col_largo2") ? sc("col_diam2") : ""].filter(x => x).join(" / ")};
}

function graficoNiveles(prueba, rec, nEst, pb, ancho = 620, alto = 250) {
  const pts = prueba.filter(([, v]) => v !== null);
  if (pts.length < 2) return "";
  const tFin = pts[pts.length - 1][0];
  const rp = rec.filter(([, v]) => v !== null).map(([t, v]) => [tFin + t, v]);
  const todos = pts.concat(rp);
  const ml = 46, mr = 112, mt = 12, mb = 34, W = ancho - ml - mr, H = alto - mt - mb;
  const tmax = maxA(todos.map(x => x[0])) || 1;
  const ys = todos.map(x => x[1]).concat([nEst, pb].filter(x => x !== null));
  const paso = _paso(maxA(ys) - 0);
  const y0 = 0, y1 = Math.ceil(maxA(ys) * 1.04 / paso) * paso;
  const X = t => ml + W * t / tmax, Y = v => mt + H * (v - y0) / (y1 - y0);
  const g = [`<svg viewBox="0 0 ${ancho} ${alto}" class="graf">`];
  for (let v = y0; v <= y1 + 1e-9; v += paso)
    g.push(`<line x1="${ml}" x2="${ml + W}" y1="${t1(Y(v))}" y2="${t1(Y(v))}" stroke="#d0d0d0" stroke-width=".5"/><text x="${ml - 5}" y="${t1(Y(v) + 3.5)}" text-anchor="end">${_f(v, paso >= 1 ? 0 : 1)}</text>`);
  if (rp.length) {
    g.push(`<rect x="${t1(X(tFin))}" y="${mt}" width="${t1(ml + W - X(tFin))}" height="${H}" fill="#F3F5FA"/>`);
    g.push(`<line x1="${t1(X(tFin))}" x2="${t1(X(tFin))}" y1="${mt}" y2="${mt + H}" stroke="${GRIS}" stroke-width=".7" stroke-dasharray="3 3"/>`);
    g.push(`<text x="${t1((X(0) + X(tFin)) / 2)}" y="${mt + H - 6}" text-anchor="middle" fill="${GRIS}">Bombeo</text>`);
    g.push(`<text x="${t1((X(tFin) + ml + W) / 2)}" y="${mt + H - 6}" text-anchor="middle" fill="${GRIS}">Recuperación</text>`);
  }
  g.push(`<rect x="${ml}" y="${mt}" width="${W}" height="${H}" fill="none" stroke="#000" stroke-width=".6"/>`);
  const pt = _paso(tmax, 8);
  for (let t = 0; t <= tmax; t += pt) g.push(`<text x="${t1(X(t))}" y="${mt + H + 14}" text-anchor="middle">${_f(t, 0)}</text>`);
  g.push(`<text x="${ml + W / 2}" y="${alto - 3}" text-anchor="middle">Tiempo desde el inicio de la prueba (min)</text>`);
  g.push(`<text x="11" y="${mt + H / 2}" text-anchor="middle" transform="rotate(-90 11 ${mt + H / 2})">Profundidad (m)</text>`);
  for (const [val, nom, dash] of [[nEst, "Nivel estático", "4 3"], [pb, "Bomba", "1.5 2.5"]])
    if (val !== null)
      g.push(`<line x1="${ml}" x2="${ml + W}" y1="${t1(Y(val))}" y2="${t1(Y(val))}" stroke="${GRIS}" stroke-width=".9" stroke-dasharray="${dash}"/><text x="${ml + W + 5}" y="${t1(Y(val) + 3.5)}">${nom} ${_f(val, 1)} m</text>`);
  const camino = a => a.map(([t, v], i) => `${i === 0 ? "M" : "L"}${t1(X(t))},${t1(Y(v))}`).join(" ");
  g.push(`<path d="${camino(pts)}" fill="none" stroke="${AZUL}" stroke-width="1.8"/>`);
  for (const [t, v] of pts) g.push(`<circle cx="${t1(X(t))}" cy="${t1(Y(v))}" r="2.2" fill="${AZUL}"/>`);
  if (rp.length) {
    g.push(`<path d="${camino(rp)}" fill="none" stroke="${MARINO}" stroke-width="1.8" stroke-dasharray="5 2"/>`);
    for (const [t, v] of rp) g.push(`<rect x="${t1(X(t) - 2)}" y="${t1(Y(v) - 2)}" width="4" height="4" fill="${MARINO}"/>`);
  }
  const vl = pts[pts.length - 1][1];
  g.push(`<text x="${ml + W + 5}" y="${t1(Y(vl) + 3.5)}" font-weight="700">Nivel dinámico ${_f(vl, 2)} m</text>`);
  g.push("</svg>");
  return g.join("");
}

function esquemaPozo(a, ancho = 300, alto = 446) {
  const prof = a.prof_pozo || maxA([a.pb, a.nd, a.n_est, 10].filter(x => x !== null)) * 1.2;
  const ml = 52, mt = 34, mb = 32, H = alto - mt - mb;
  const Y = v => mt + H * v / prof;
  const x0 = ml + 40, x1 = ml + 120, cx = (x0 + x1) / 2;
  const g = [`<svg viewBox="0 0 ${ancho} ${alto}" class="graf esquema">`];
  g.push(`<rect x="${ml}" y="${mt - 10}" width="${x0 - ml}" height="10" fill="#C8B79A"/><rect x="${x1}" y="${mt - 10}" width="${ml + 160 - x1}" height="10" fill="#C8B79A"/>`);
  g.push(`<line x1="${ml}" x2="${ml + 160}" y1="${mt}" y2="${mt}" stroke="#000" stroke-width=".8"/>`);
  if (a.nd !== null) g.push(`<rect x="${x0}" y="${t1(Y(a.nd))}" width="${x1 - x0}" height="${t1(Y(prof) - Y(a.nd))}" fill="${CLARO}"/>`);
  g.push(`<line x1="${x0}" x2="${x0}" y1="${mt}" y2="${t1(Y(prof))}" stroke="#000" stroke-width="1.4"/><line x1="${x1}" x2="${x1}" y1="${mt}" y2="${t1(Y(prof))}" stroke="#000" stroke-width="1.4"/>`);
  g.push(`<line x1="${x0}" x2="${x1}" y1="${t1(Y(prof))}" y2="${t1(Y(prof))}" stroke="#000" stroke-width="1.4"/>`);
  const paso = _paso(prof, 8);
  for (let v = 0; v <= prof + 1e-9; v += paso)
    g.push(`<line x1="${ml - 4}" x2="${ml}" y1="${t1(Y(v))}" y2="${t1(Y(v))}" stroke="#000" stroke-width=".6"/><text x="${ml - 6}" y="${t1(Y(v) + 3.5)}" text-anchor="end">${_f(v, 0)}</text>`);
  g.push(`<line x1="${ml}" x2="${ml}" y1="${mt}" y2="${t1(Y(prof))}" stroke="#000" stroke-width=".6"/>`);
  g.push(`<text x="12" y="${mt + H / 2}" text-anchor="middle" transform="rotate(-90 12 ${mt + H / 2})">Profundidad (m)</text>`);
  if (a.pb !== null) {
    g.push(`<line x1="${cx}" x2="${cx}" y1="${mt - 14}" y2="${t1(Y(a.pb))}" stroke="${MARINO}" stroke-width="3"/>`);
    g.push(`<rect x="${cx - 9}" y="${t1(Y(a.pb))}" width="18" height="16" fill="${AZUL}"/>`);
    g.push(`<rect x="${cx - 8}" y="${t1(Y(a.pb) + 16)}" width="16" height="16" fill="${MARINO}"/>`);
  }
  if (a.col_diam && a.pb !== null) g.push(`<text x="${cx - 6}" y="${mt - 16}" text-anchor="end">Columna Ø ${a.col_diam.replace(/ \/ /g, "″ / ")}″</text>`);
  if (a.diam_pozo) {
    const yb = Y(prof) + 12;
    g.push(`<line x1="${x0}" x2="${x1}" y1="${t1(yb)}" y2="${t1(yb)}" stroke="#000" stroke-width=".6" marker-start="url(#fl)" marker-end="url(#fl)"/>`
      + `<defs><marker id="fl" viewBox="0 0 8 8" refX="4" refY="4" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0,0 L8,4 L0,8 z" fill="#000"/></marker></defs>`
      + `<text x="${cx}" y="${t1(yb + 13)}" text-anchor="middle">Pozo Ø ${a.diam_pozo}″</text>`);
  }
  const marcas = [];
  if (a.n_est !== null) {
    g.push(`<line x1="${x0}" x2="${x1}" y1="${t1(Y(a.n_est))}" y2="${t1(Y(a.n_est))}" stroke="${AZUL}" stroke-width="1" stroke-dasharray="4 3"/>`);
    marcas.push([Y(a.n_est), `Nivel estático: ${_f(a.n_est, 2)} m`]);
  }
  if (a.nd !== null) {
    g.push(`<line x1="${x0}" x2="${x1}" y1="${t1(Y(a.nd))}" y2="${t1(Y(a.nd))}" stroke="${AZUL}" stroke-width="1.6"/>`);
    marcas.push([Y(a.nd), `Nivel dinámico: ${_f(a.nd, 2)} m`]);
  }
  if (a.pb !== null) marcas.push([Y(a.pb) + 8, `Bomba: ${_f(a.pb, 1)} m`]);
  marcas.push([Y(prof) - 2, a.prof_pozo ? `Fondo del pozo: ${_f(prof, 0)} m` : "Fondo (sin dato)"]);
  marcas.sort((p, q) => p[0] - q[0] || (p[1] < q[1] ? -1 : p[1] > q[1] ? 1 : 0));
  let ult = -99;
  for (const [y, txt] of marcas) {
    const yy = Math.max(y, ult + 13);
    g.push(`<line x1="${x1 + 2}" x2="${x1 + 12}" y1="${t1(y)}" y2="${t1(yy)}" stroke="${GRIS}" stroke-width=".5"/><text x="${x1 + 14}" y="${t1(yy + 3.5)}">${txt}</text>`);
    ult = yy;
  }
  if (a.pb !== null && a.nd !== null && a.pb > a.nd) {
    const xs = x0 - 10;
    g.push(`<line x1="${xs}" x2="${xs}" y1="${t1(Y(a.nd))}" y2="${t1(Y(a.pb))}" stroke="${MARINO}" stroke-width=".8"/>`
      + `<line x1="${xs - 3}" x2="${xs + 3}" y1="${t1(Y(a.nd))}" y2="${t1(Y(a.nd))}" stroke="${MARINO}" stroke-width=".8"/>`
      + `<line x1="${xs - 3}" x2="${xs + 3}" y1="${t1(Y(a.pb))}" y2="${t1(Y(a.pb))}" stroke="${MARINO}" stroke-width=".8"/>`
      + `<text transform="translate(${xs - 5},${t1((Y(a.nd) + Y(a.pb)) / 2)}) rotate(-90)" text-anchor="middle">Sumergencia <tspan font-weight="700">${_f(a.pb - a.nd, 1)} m</tspan></text>`);
  }
  g.push("</svg>");
  return g.join("");
}

function graficoCurva(curva, qOp, hOp, qDis, hDis, ancho = 620, alto = 250) {
  if (curva.length < 3) return ["", null];
  const xs = curva.map(c => c[0]), ys = curva.map(c => c[1]);
  const S = k => xs.reduce((s, x) => s + x ** k, 0);
  const T = k => xs.reduce((s, x, i) => s + (x ** k) * ys[i], 0);
  const M = [[xs.length, S(1), S(2)], [S(1), S(2), S(3)], [S(2), S(3), S(4)]];
  const B = [T(0), T(1), T(2)];
  const det = m => m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1]) - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0]) + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]);
  const D0 = det(M);
  if (D0 === 0) return ["", null];
  const coef = [0, 1, 2].map(i => det(M.map((row, r) => row.map((x, j) => (j === i ? B[r] : x)))) / D0);
  const fh = q => coef[0] + coef[1] * q + coef[2] * q * q;
  const qmax = maxA(xs.concat([qOp, qDis].filter(x => x))) * 1.1;
  const hmax = maxA(ys.concat([hOp, hDis].filter(x => x))) * 1.15;
  const ml = 46, mr = 16, mt = 12, mb = 34, W = ancho - ml - mr, H = alto - mt - mb;
  const X = q => ml + W * q / qmax, Y = h => mt + H * (1 - h / hmax);
  const g = [`<svg viewBox="0 0 ${ancho} ${alto}" class="graf">`];
  const ph = _paso(hmax), pq = _paso(qmax, 8);
  for (let v = 0; v <= hmax; v += ph) g.push(`<line x1="${ml}" x2="${ml + W}" y1="${t1(Y(v))}" y2="${t1(Y(v))}" stroke="#d0d0d0" stroke-width=".5"/><text x="${ml - 5}" y="${t1(Y(v) + 3.5)}" text-anchor="end">${_f(v, 0)}</text>`);
  for (let v = 0; v <= qmax; v += pq) g.push(`<text x="${t1(X(v))}" y="${mt + H + 14}" text-anchor="middle">${_f(v, 0)}</text>`);
  g.push(`<rect x="${ml}" y="${mt}" width="${W}" height="${H}" fill="none" stroke="#000" stroke-width=".6"/>`);
  g.push(`<text x="${ml + W / 2}" y="${alto - 3}" text-anchor="middle">Caudal (L/s)</text>`);
  g.push(`<text x="11" y="${mt + H / 2}" text-anchor="middle" transform="rotate(-90 11 ${mt + H / 2})">Altura (m.c.a.)</text>`);
  const qHi = maxA(xs), qLo = minA(xs);
  const pts = Array.from({length: 61}, (_, i) => qLo + (qHi - qLo) * i / 60);
  const dd = pts.map((q, i) => [q, i]).filter(([q]) => fh(q) >= 0).map(([q, i]) => `${i === 0 ? "M" : "L"}${t1(X(q))},${t1(Y(fh(q)))}`).join(" ");
  g.push(`<path d="${dd}" fill="none" stroke="${AZUL}" stroke-width="1.8"/>`);
  for (const [q, hh] of curva) g.push(`<circle cx="${t1(X(q))}" cy="${t1(Y(hh))}" r="2" fill="${AZUL}"/>`);
  g.push(`<text x="${t1(X(qLo) + 4)}" y="${t1(Y(fh(qLo)) - 6)}" fill="${AZUL}">Curva del fabricante</text>`);
  if (qDis && hDis)
    g.push(`<circle cx="${t1(X(qDis))}" cy="${t1(Y(hDis))}" r="5" fill="#fff" stroke="${MARINO}" stroke-width="1.4"/>`
      + `<text x="${t1(X(qDis) - 9)}" y="${t1(Y(hDis) + (!(qOp && hOp) || hDis > hOp ? -9 : 17))}" text-anchor="end" paint-order="stroke" stroke="#fff" stroke-width="3">Diseño: ${_f(qDis, 1)} L/s · ${_f(hDis, 1)} m</text>`);
  if (qOp && hOp)
    g.push(`<path d="M${t1(X(qOp))},${t1(Y(hOp) - 6)} L${t1(X(qOp) + 6)},${t1(Y(hOp))} L${t1(X(qOp))},${t1(Y(hOp) + 6)} L${t1(X(qOp) - 6)},${t1(Y(hOp))} Z" fill="${MARINO}"/>`
      + `<text x="${t1(X(qOp) - 9)}" y="${t1(Y(hOp) + (!(qDis && hDis) || hOp >= hDis ? -9 : 17) - (qDis && hDis && hOp >= hDis ? 5 : 0))}" text-anchor="end" font-weight="700" paint-order="stroke" stroke="#fff" stroke-width="3">Operación medida: ${_f(qOp, 1)} L/s · ${_f(hOp, 1)} m</text>`);
  g.push("</svg>");
  return [g.join(""), fh];
}

function barrasFase(titulo, etiquetas, valores, nominal, unidad, ancho = 300, alto = 200) {
  if (valores.some(v => v === null)) return "";
  const ml = 40, mr = 10, mt = 22, mb = 26, W = ancho - ml - mr, H = alto - mt - mb;
  let tope = maxA(valores.concat(nominal ? [nominal] : [])) * 1.15;
  const paso = _paso(tope, 5);
  tope = Math.ceil(tope / paso) * paso;
  const Y = v => mt + H * (1 - v / tope);
  const g = [`<svg viewBox="0 0 ${ancho} ${alto}" class="graf">`, `<text x="${ml}" y="12" font-weight="700">${titulo}</text>`];
  for (let v = 0; v <= tope; v += paso) g.push(`<line x1="${ml}" x2="${ml + W}" y1="${t1(Y(v))}" y2="${t1(Y(v))}" stroke="#e0e0e0" stroke-width=".5"/><text x="${ml - 5}" y="${t1(Y(v) + 3.5)}" text-anchor="end">${_f(v, 0)}</text>`);
  const bw = W / valores.length * 0.5;
  valores.forEach((v, i) => {
    const cx = ml + W * (i + 0.5) / valores.length;
    g.push(`<rect x="${t1(cx - bw / 2)}" y="${t1(Y(v))}" width="${t1(bw)}" height="${t1(Y(0) - Y(v))}" fill="${AZUL}"/>`
      + `<text x="${t1(cx)}" y="${t1(Y(v) - 4)}" text-anchor="middle" font-weight="700">${_f(v, 1)}</text>`
      + `<text x="${t1(cx)}" y="${mt + H + 14}" text-anchor="middle">${etiquetas[i]}</text>`);
  });
  if (nominal)
    g.push(`<line x1="${ml}" x2="${ml + W}" y1="${t1(Y(nominal))}" y2="${t1(Y(nominal))}" stroke="${MARINO}" stroke-width="1" stroke-dasharray="5 3"/>`
      + `<line x1="${ml + W - 18}" x2="${ml + W}" y1="8" y2="8" stroke="${MARINO}" stroke-width="1" stroke-dasharray="5 3"/><text x="${ml + W - 22}" y="12" text-anchor="end">Nominal ${_f(nominal, 1)} ${unidad}</text>`);
  g.push(`<line x1="${ml}" x2="${ml + W}" y1="${t1(Y(0))}" y2="${t1(Y(0))}" stroke="#000" stroke-width=".6"/>`);
  g.push("</svg>");
  return g.join("");
}

function notaEficiencia(e) {
  if (e === null) return "";
  if (e >= 0.60) return "eficiencia adecuada para un conjunto motobomba sumergible";
  if (e >= 0.45) return "eficiencia aceptable; conviene seguir su evolución en próximas mediciones";
  return "eficiencia baja; se recomienda revisar desgaste de la bomba, selección del equipo o pérdidas en la descarga";
}

function mantencion(chequeos, a, d) {
  const est = chequeos.map(c => c.estado);
  const plazo = est.includes("No cumple")
    ? "Antes de dejar el equipo en operación normal se deben corregir los parámetros fuera de rango indicados en este informe; luego, realizar una revisión de control a los 30 días"
    : est.includes("Observación") ? "Se recomienda una revisión de control en 3 meses, para verificar la evolución de las observaciones indicadas"
    : "Se recomienda una revisión preventiva en 6 meses";
  const medir = ["voltajes y corrientes por fase", "aislación del motor y cable"];
  if (a.n_est !== null) medir.push("nivel estático y dinámico");
  medir.push("caudal entregado");
  if (d("horometro")) medir.push("horas de operación (horómetro)");
  return `${plazo}. En esa visita se debe medir ${medir.slice(0, -1).join(", ")} y ${medir[medir.length - 1]}, y compararlos con los valores de este informe.`;
}

// ---------------------------------------------------------------- informe (generar.py)
function recalcularSumergencia(D, res) {
  const smin = num(D.sumer_min);
  if (smin === null) return;
  for (const c of res.chequeos || []) {
    if (!c.indicador.startsWith("Sumergencia")) continue;
    const v = c.valor ?? null;
    c.criterio = `≥ ${fmt(smin, smin % 1 ? 1 : 0)} m`;
    if (v !== null) c.estado = v >= smin ? "Cumple" : v >= smin - 2 ? "Observación" : "No cumple";
    c.comentario = (c.comentario || "").split(". ").filter(x => !x.includes("Sin dato del fabricante")).join(" ").trim();
  }
}

// leer con own(): la clave "constructor" (dato del pozo) chocaba con Object.prototype
const own = (o, k) => (Object.prototype.hasOwnProperty.call(o, k) ? o[k] : undefined);
const accesores = D => [k => (vacio(own(D, k)) ? "" : String(own(D, k)).trim()), k => num(own(D, k))];

/* P: {j: datos.json ya leído, foto(nombre) → data URL o null}
   op: {anterior: otro P o null, ingeniero, oficina: {…}, logo: data URL del logo azul, css: texto de informe.css}
   Devuelve {cuerpo, hoja, meta, titulo, archivo} */
function generar(P, op = {}) {
  const J = JSON.parse(JSON.stringify(P.j));
  const inf = J.informe, res = J.resultados;
  const D = inf.datos;
  if (op.oficina) {
    for (const [k, v] of Object.entries(op.oficina)) if (!k.startsWith("_") && !vacio(v)) D[k] = v;
    recalcularSumergencia(D, res);
  }
  if (op.ingeniero) D.ingeniero = op.ingeniero;
  const [d, n] = accesores(D);

  const tipo = d("tipo") || "INFORME DE PUESTA EN MARCHA";
  const esInsp = tipo.toUpperCase().includes("INSPECC");
  const cliente = d("cliente") || "–", pozo = d("pozo") || "–";
  const lugar = d("sector") || d("comuna");
  const pozoLugar = pozo + (d("sector") ? `, ${d("sector")}` : "") + (d("comuna") ? ` – ${d("comuna")}` : "");
  const ubicacion = [d("sector"), d("comuna"), d("region")].filter(x => x).join(", ");
  const logo = op.logo || "";

  const V = {};
  for (const k of ["v12", "v23", "v31", "v1n", "v2n", "v3n"]) V[k] = n(k);
  const I = ["i1", "i2", "i3"].map(n);
  const mmax = n("megger_max");
  const pruebaRows = inf.prueba || [];
  const prueba = pruebaRows.map(r => [r.t, num(r.n)]);
  if (prueba.length && prueba[0][1] === null && n("n_est") !== null) prueba[0] = [0, n("n_est")];
  const lect = prueba.filter(([, v]) => v !== null);
  const recup = inf.recup || [];
  const rec = recup.filter(r => num(r.n) !== null).map(r => [r.t, num(r.n)]);
  const nd = res.nivel_dinamico_final ?? null, qf = res.caudal_final ?? null;
  const tfin = lect.length ? lect[lect.length - 1][0] : null;
  const chequeos = res.chequeos || [];
  const P_ = arr => arr.map(x => `<p>${x}</p>`).join("");

  const h = [];
  // ===== PORTADA =====
  let utm = "";
  if (n("utm_e") && n("utm_n"))
    utm = `<div class="c-utm">COORDENADAS UTM WGS '84 ${esc(d("huso"))}</div>
<div class="c-utm2"><span>E: ${fmt(n("utm_e"), 0)}m</span><span>N: ${fmt(n("utm_n"), 0)}m</span></div>`;
  h.push(`<section class="portada">
<svg class="franjas" viewBox="0 0 216 279" preserveAspectRatio="none">
  <polygon points="126,0 216,0 216,126" fill="#DDE3F0"/><polygon points="158,0 216,0 216,81" fill="#003F94"/>
  <polygon points="90,279 0,279 0,153" fill="#DDE3F0"/><polygon points="58,279 0,279 0,198" fill="#003F94"/>
</svg>
<div class="c-cuerpo">
  <img class="c-logo" src="${logo}" alt="Bombas Chile">
  <div class="c-titulo">${esc(tipo.toUpperCase())}</div>
  <div class="c-cliente">${esc(cliente)}</div>
  <div class="c-pozo">${esc(pozoLugar)}</div>
  ${utm}
  <div class="c-fecha">${fechaLarga(d("fecha"))}</div>
</div></section>`);

  // ===== 1. OBJETIVO =====
  let sec = 1;
  const ubic = lugar ? `, ubicado en ${esc(lugar)}` : "";
  let obj;
  if (esInsp) {
    obj = [`A solicitud del cliente, se ejecutó la inspección eléctrica del sistema de bombeo del ${esc(pozo)}${ubic}.`,
      "Los trabajos contemplaron la revisión del tablero eléctrico, protecciones, cables y motor, con el fin de evaluar su estado y entregar las recomendaciones correspondientes."];
  } else {
    const trab = TRABAJOS[d("objetivo")] || TRABAJOS["Instalación nueva"];
    const q = n("q_req") ? ` de ${fmtQ(n("q_req"))} L/s` : "";
    obj = [`A solicitud del cliente, se ejecutó la habilitación del sistema de bombeo del ${esc(pozo)}${ubic}.`,
      `Los trabajos contemplaron ${trab}. Esta última con el fin de verificar la entrega del caudal de diseño${q} requerido por el cliente.`];
  }
  h.push(`<section class="pag"><h2>${sec}. OBJETIVO DEL PROYECTO</h2>` + P_(obj));
  sec++;

  // ===== 2. ANTECEDENTES =====
  let partes = [];
  if (d("b_marca")) {
    let s = `El sistema de bombeo está compuesto por una bomba sumergible ${esc(d("b_marca"))}` + (d("b_modelo") ? `, modelo ${esc(d("b_modelo"))}` : "");
    if (d("m_marca"))
      s += `, acoplada a un motor ${esc(d("m_marca"))}` + (d("m_modelo") ? `, modelo ${esc(d("m_modelo"))}` : "") + (d("m_hp") ? `, de ${esc(d("m_hp"))} HP` : "");
    s += ".";
    if (d("b_q") && d("b_h")) s += ` El equipo fue dimensionado para un punto de operación de ${esc(d("b_q"))} L/s a ${esc(d("b_h"))} m.c.a.`;
    partes.push(s);
  }
  const s2 = [];
  if (d("col_largo")) {
    const diam = d("col_diam").replace(/"/g, "");
    const mat = esc(d("col_mat").toLowerCase() || "acero");
    const prof = d("prof_bomba") ? `, quedando la bomba a ${esc(d("prof_bomba"))} m de profundidad` : ", que corresponde a la profundidad de instalación de la bomba";
    if (d("col_largo2")) {
      const diam2 = d("col_diam2").replace(/"/g, "");
      const tot = fmt((n("col_largo") || 0) + (n("col_largo2") || 0), 1).replace(/,0/g, "");
      s2.push(`El grupo motobomba se instaló con columna de ${mat} en dos tramos: ${esc(diam)}" en ${esc(d("col_largo"))} m y luego ${esc(diam2)}" en ${esc(d("col_largo2"))} m, `
        + `con una longitud total de ${tot} m${prof}.`);
    } else {
      s2.push(`El grupo motobomba se instaló con columna de ${mat}` + (diam ? ` de ${esc(diam)}"` : "") + `, con una longitud total de ${esc(d("col_largo"))} m${prof}.`);
    }
  }
  if (d("cab_largo")) {
    const lin = d("cab_lineas");
    const secTxt = !d("cab_seccion2") || d("cab_seccion2") === d("cab_seccion") ? `con sección de ${esc(d("cab_seccion"))}`
      : `una línea de ${esc(d("cab_seccion"))} y la otra de ${esc(d("cab_seccion2"))}`;
    const tipoC = d("cab_tipo") ? ` tipo ${esc(d("cab_tipo"))}` : "";
    s2.push(`El cable de fuerza${tipoC} se dispuso en ${lin === "" || lin === "1" ? "una línea" : esc(lin) + " líneas"} de ${esc(d("cab_largo"))} m de longitud, ${secTxt}`
      + (d("mufa") ? ` y mufa ${esc(d("mufa"))}` : "") + ".");
  }
  if (s2.length) partes.push(s2.join(" "));
  const arr = d("arranque");
  if (arr === "Variador de frecuencia" || d("vdf")) {
    partes.push(`En cuanto a los equipos de control, el sistema cuenta con un variador de frecuencia ${esc(d("vdf"))}`.trimEnd() + (d("hz") ? `, operando a ${esc(d("hz"))} Hz` : "") + ".");
  } else if (arr) {
    let s3 = `El tablero eléctrico cuenta con partida ${esc(arr.toLowerCase())}` + (d("int_aut") ? `, interruptor automático de ${esc(d("int_aut"))} A` : "");
    s3 += d("rele_t") ? ` y relé térmico regulado en ${esc(d("rele_t"))} A` : "";
    partes.push(s3 + ".");
  }
  h.push(`<h2>${sec}. ANTECEDENTES DEL EQUIPO</h2>` + P_(partes));
  sec++;

  // ===== 3. BITÁCORA =====
  const porFecha = new Map();
  for (const b of inf.bitacora || []) {
    if ((b.a || "").trim()) {
      const f = b.f || "";
      if (!porFecha.has(f)) porFecha.set(f, []);
      porFecha.get(f).push(b.a.trim().replace(/\.+$/, ""));
    }
  }
  const parr = [];
  for (const [f, acts] of porFecha) {
    const cuerpo = [minus(acts[0])].concat(acts.slice(1).map(a => a.slice(0, 1).toUpperCase() + a.slice(1))).join(". ");
    parr.push(`El ${fechaLarga(f)}, ${esc(cuerpo)}.`);
  }
  h.push(`<h2>${sec}. BITÁCORA DE TRABAJOS</h2>` + (P_(parr) || '<p class="pend">[Completar bitácora de trabajos]</p>'));
  sec++;

  // ===== 4. PUESTA EN MARCHA / MEDICIONES =====
  const ais = k => {
    if (esInf(own(D, k))) return "∞";
    const v = n(k);
    if (v === null) return "–";
    return (mmax && v >= mmax) ? "∞" : `${fmt(v, v < 10 ? 2 : 0)} MΩ`;
  };
  const tri = filas => '<table class="tri">' + filas.map(fila => "<tr>" + fila.map(([a, b]) => `<td><span>${a}:</span>${b}</td>`).join("") + "</tr>").join("") + "</table>";
  const vv = k => (V[k] !== null ? `${fmt(V[k], 1)} V` : "–");
  const ii = x => (x !== null ? `${fmt(x, 1)} A` : "–");
  let titulo4, intro;
  if (esInsp) { titulo4 = "MEDICIONES ELÉCTRICAS"; intro = "En la inspección se registraron los siguientes parámetros eléctricos:"; }
  else {
    titulo4 = "PUESTA EN MARCHA";
    intro = `La puesta en marcha se efectuó el ${fechaLarga(d("fecha"))}` + (d("hora") ? ` a las ${esc(d("hora"))} h` : "") + ", registrándose los siguientes parámetros eléctricos:";
  }
  const meg = d("megger_v") ? ` (megger a ${esc(d("megger_v"))} V)` : "";
  h.push(`<h2 class="salto">${sec}. ${titulo4}</h2><p>${intro}</p>
<div class="bloque"><div class="rot">Tensiones:</div>${tri([[["L1-L2", vv("v12")], ["L2-L3", vv("v23")], ["L3-L1", vv("v31")]], [["L1-N", vv("v1n")], ["L2-N", vv("v2n")], ["L3-N", vv("v3n")]]])}</div>
<div class="bloque"><div class="rot">Resistencia de aislamiento${meg}:</div>${tri([[["L1-L2", ais("a12")], ["L2-L3", ais("a23")], ["L3-L1", ais("a31")]], [["L1-Tierra", ais("a1t")], ["L2-Tierra", ais("a2t")], ["L3-Tierra", ais("a3t")]]])}</div>
<div class="bloque"><div class="rot">Corrientes:</div>${tri([[["L1", ii(I[0])], ["L2", ii(I[1])], ["L3", ii(I[2])]]])}</div>`);

  if (lect.length < 2) {
    const ne = num(d("n_est"));
    const t_ = (qf ? `El equipo quedó operando con un caudal de ${fmtQ(qf)} L/s. ` : "")
      + (ne !== null ? `El nivel estático inicial fue de ${fmt(ne, 2)} m. ` : "")
      + '<span class="pend">[No se registró el nivel dinámico durante la prueba de bombeo.]</span>';
    h.push(`<p>${t_}</p>`);
  }
  if (lect.length >= 2) {
    const qtxt = qf ? `Operando a un caudal de ${fmtQ(qf)} L/s, se` : "Durante la prueba de bombeo se";
    const filas = lect.map(([t, v]) => `<tr><td>${t}</td><td>${fmt(v, 2)}</td></tr>`).join("");
    h.push(`<div class="junto"><p class="antes-tabla">${qtxt} registró la siguiente evolución del nivel dinámico del pozo:</p>
<table class="niv"><thead><tr><th>Tiempo (min)</th><th>Nivel del agua (m)</th></tr></thead><tbody>${filas}</tbody></table></div>`);
    const A0 = calcular(d, n, res);
    if (A0.abat !== null) {
      let t_ = `El nivel bajó desde ${fmt(A0.n_est, 2)} m hasta ${fmt(nd, 2)} m, con un abatimiento de ${fmt(A0.abat, 2)} m`;
      t_ += A0.qesp ? `, lo que da un caudal específico de ${fmt(A0.qesp, 2)} L/s por metro de abatimiento.` : ".";
      h.push(`<p>${t_}</p>`);
    }
  }
  if (rec.length > 1) {
    const filas = rec.map(([t, v]) => `<tr><td>${t}</td><td>${fmt(v, 2)}</td></tr>`).join("");
    h.push(`<div class="junto"><p class="antes-tabla">Detenido el equipo, se registró la siguiente recuperación del nivel del pozo:</p>
<table class="niv"><thead><tr><th>Tiempo (min)</th><th>Nivel del agua (m)</th></tr></thead><tbody>${filas}</tbody></table></div>`);
  }

  const A = calcular(d, n, res);
  let ngraf = 0;
  const gr = (lect.length >= 3 || rec.length >= 3) ? graficoNiveles(prueba, rec, A.n_est, A.pb) : "";
  if (gr) {
    ngraf++;
    h.push(`<div class="fig-graf">${gr}<div class="leyenda"><b>Gráfico ${ngraf}.</b> Nivel del agua durante la prueba de bombeo y la recuperación posterior.</div></div>`);
  }
  sec++;

  // ===== ANÁLISIS DEL SISTEMA =====
  h.push(`<h2 class="salto">${sec}. ANÁLISIS DEL SISTEMA</h2>`);
  let sub = 0;
  sub++; ngraf++;
  const sumer = (A.pb !== null && A.nd !== null) ? A.pb - A.nd : null;
  const txt = [];
  if (sumer !== null)
    txt.push(`Con el equipo operando, la bomba queda ${fmt(sumer, 1)} m bajo el nivel dinámico` + (A.sumer_min ? `, sobre la sumergencia mínima de ${fmt(A.sumer_min, 1)} m indicada por el fabricante.` : "."));
  if (A.prof_pozo && A.pb !== null)
    txt.push(`La bomba está instalada a ${fmt(A.pb, 1)} m, quedando ${fmt(A.prof_pozo - A.pb, 1)} m sobre el fondo del pozo.`);
  if (A.diam_pozo || A.col_diam) {
    partes = (A.diam_pozo ? [`el pozo tiene un diámetro de ${A.diam_pozo}″`] : []).concat(A.col_diam ? [`la bomba está montada con columna de ${A.col_diam}″`] : []);
    const t = partes.join(" y ") + ".";
    txt.push(t[0].toUpperCase() + t.slice(1));
  }
  h.push(`<h3>${sec}.${sub} Esquema del pozo</h3>
<div class="esq"><div class="fig-graf">${esquemaPozo(A)}<div class="leyenda"><b>Gráfico ${ngraf}.</b> Esquema del pozo en operación (a escala).</div></div><div>${P_(txt)}</div></div>`);
  sub++;
  h.push(`<h3>${sec}.${sub} Punto de operación de la bomba</h3>`);
  if (A.hdin !== null) {
    const mat = k => (d(k) ? " " + (esMayus(d(k)) ? d(k) : d(k).toLowerCase()) : "");
    const dia = k => d(k).replace(/"/g, "″");
    const filasH = [["Nivel dinámico", A.nd, "con la bomba operando"]];
    if (A.modo_h === "presion") filasH.push(["Presión en la boca del pozo", A.p * 10.197, `${fmt(A.p, 1)} bar; ya incluye la impulsión hasta el estanque`]);
    if (A.hf_col !== null) {
      const tramo2 = (n("col_largo2") && d("col_diam2")) ? ` y ${fmt(n("col_largo2"), 0)} m de ${dia("col_diam2")}` : "";
      filasH.push(["Pérdidas de carga en la columna", A.hf_col, `${fmt(n("col_largo") || A.pb, 0)} m de ${dia("col_diam")}${tramo2}${mat("col_mat")} + 10 % por codos y válvulas`]);
    } else filasH.push(["Pérdidas de carga en la columna", null, "falta diámetro o largo de la columna"]);
    if (A.modo_h === "desnivel") {
      filasH.push(["Desnivel hasta la descarga", A.z, "altura del tranque o estanque sobre la boca del pozo"]);
      filasH.push(["Pérdidas de carga en la impulsión", A.hf_imp, A.hf_imp !== null ? `${fmt(n("imp_largo"), 0)} m de ${dia("imp_diam")}${mat("imp_mat")} + 10 % por codos y válvulas` : "falta largo o diámetro de la impulsión"]);
    }
    let trH = filasH.map(([a, b, c]) => `<tr><td class="izq">${a}</td><td>${b !== null ? fmt(b, 1) + " m" : "–"}</td><td class="izq">${c}</td></tr>`).join("");
    trH += n("b_h") ? `<tr><td class="izq"><b>Altura dinámica total</b></td><td><b>${fmt(A.hdin, 1)} m</b></td><td class="izq">diseño: ${fmt(n("b_h"), 1)} m</td></tr>`
      : `<tr><td class="izq"><b>Altura dinámica total</b></td><td><b>${fmt(A.hdin, 1)} m</b></td><td></td></tr>`;
    h.push(`<div class="junto"><p class="antes-tabla">La altura dinámica total que entrega la bomba se estimó como sigue; las pérdidas de carga se calcularon con Hazen-Williams:</p>
<table class="niv verif"><colgroup><col style="width:31%"><col style="width:11%"><col></colgroup><tr><th>Componente</th><th>Valor</th><th>Comentario</th></tr>${trH}</table></div>`);
  } else {
    h.push('<p class="pend">[Sin presión de descarga ni desnivel hasta la descarga no se puede estimar la altura dinámica total.]</p>');
  }
  const [gcur, fh] = graficoCurva(A.curva, A.qf, A.hdin, n("b_q"), n("b_h"));
  if (gcur) {
    ngraf++;
    let t_ = "";
    if (A.qf && A.hdin) {
      const hc = fh(A.qf);
      t_ = `Con ${fmt(A.qf, 1)} L/s y ${fmt(A.hdin, 1)} m de altura dinámica total, el punto de operación queda `
        + `${A.hdin >= hc ? "sobre" : "bajo"} la curva del fabricante, que para ese caudal indica ${fmt(hc, 1)} m `
        + `(${fmt(Math.abs(A.hdin / hc - 1) * 100, 0)} % de diferencia).`;
    }
    h.push(`<p>${t_}</p><div class="fig-graf">${gcur}<div class="leyenda"><b>Gráfico ${ngraf}.</b> Curva caudal-altura del fabricante con el punto de diseño y el punto de operación medido.</div></div>`);
  } else {
    h.push('<p class="pend">[No se ingresó la curva del fabricante (mínimo 3 puntos caudal-altura), por lo que no se grafica el punto de operación.]</p>');
  }
  sub++;
  const gv = barrasFase("Voltaje entre fases (V)", ["L1-L2", "L2-L3", "L3-L1"], A.V, n("m_v"), "V");
  const gi = barrasFase("Corriente por fase (A)", ["L1", "L2", "L3"], A.I, n("m_in"), "A");
  if (gv || gi) {
    ngraf++;
    h.push(`<h3>${sec}.${sub} Mediciones por fase</h3>
<div class="fig-graf"><div class="dos-g">${gv}${gi}</div><div class="leyenda"><b>Gráfico ${ngraf}.</b> Voltajes y corrientes medidos por fase, comparados con los valores nominales del motor.</div></div>`);
  }
  sub++;
  let filas = [
    ["Potencia eléctrica absorbida", A.pel ? `${fmt(A.pel, 1)} kW` : "–", A.pel_medida ? "medida con analizador" : (A.pel ? "√3 · V · I · cos φ" : "falta factor de potencia")],
    ["Potencia hidráulica entregada", A.phid ? `${fmt(A.phid, 1)} kW` : "–", A.phid ? "ρ · g · Q · H" : "falta presión de descarga"],
    ["Eficiencia del conjunto motobomba", A.efic ? `${fmt(A.efic * 100, 0)} %` : "–", notaEficiencia(A.efic)],
    ["Carga del motor (corriente / nominal)", A.carga ? `${fmt(A.carga * 100, 0)} %` : "–", A.carga ? (A.carga > 1 ? "sobre la corriente nominal" : "dentro de la corriente nominal") : ""],
    ["Energía por m³ bombeado", A.kwh_m3 ? `${fmt(A.kwh_m3, 3)} kWh/m³` : "–", ""],
    ["Consumo mensual estimado", A.kwh_mes ? `${fmt(A.kwh_mes, 0)} kWh` : "–", A.kwh_mes ? `${fmt(A.horas, 0)} h/día, 30 días` : "falta horas de operación"],
    ["Costo mensual estimado", A.costo ? `$ ${fmt(A.costo, 0)}` : "–", A.costo ? `tarifa $ ${esc(d("tarifa"))}/kWh` : "falta tarifa eléctrica"],
  ];
  h.push(`<div class="junto"><h3>${sec}.${sub} Potencia, eficiencia y consumo</h3>
<table class="niv verif"><thead><tr><th>Indicador</th><th>Valor</th><th>Comentario</th></tr></thead><tbody>${filas.map(([a, b, c]) => `<tr><td class="izq">${a}</td><td>${b}</td><td class="izq">${c}</td></tr>`).join("")}</tbody></table></div>`);
  if (chequeos.length) {
    sub++;
    const fl = chequeos.map(c => `<tr><td class="izq">${esc(sinPar(c.indicador))}</td><td>${esc(c.texto)}</td><td>${esc(sinPar(c.criterio))}</td><td>${esc(c.estado)}</td></tr>`).join("");
    h.push(`<div class="junto"><h3>${sec}.${sub} Parámetros verificados</h3>
<table class="niv verif"><thead><tr><th>Parámetro</th><th>Valor</th><th>Criterio</th><th>Resultado</th></tr></thead><tbody>${fl}</tbody></table></div>`);
  }
  sec++;

  // ===== HISTORIAL DEL POZO =====
  if (op.anterior) { h.push(historial(sec, op.anterior, d, n, A, D)); sec++; }

  // ===== HALLAZGOS =====
  const hall = (inf.hallazgos || []).filter(x => (x.h || "").trim());
  if (esInsp || hall.length) {
    const fl = hall.map(x => `<tr><td class="izq">${esc(x.h)}</td><td>${esc(x.p)}</td><td class="izq">${esc(x.a)}</td></tr>`).join("") || '<tr><td colspan="3">Sin hallazgos.</td></tr>';
    h.push(`<h2>${sec}. HALLAZGOS</h2><table class="niv verif"><thead><tr><th>Hallazgo</th><th>Prioridad</th><th>Acción recomendada</th></tr></thead><tbody>${fl}</tbody></table>`);
    sec++;
  }

  // ===== CONCLUSIÓN =====
  const concl = [];
  if (!esInsp) {
    let s = "Los resultados de la puesta en marcha permiten verificar el cumplimiento del objetivo del proyecto";
    const qr = n("q_req");
    if (qf && qr) s += qf >= 0.98 * qr ? `: el sistema entrega el caudal requerido de ${fmtQ(qr)} L/s` : `: el sistema entrega ${fmtQ(qf)} L/s, frente a los ${fmtQ(qr)} L/s requeridos`;
    if (nd !== null && tfin) s += ` y el nivel dinámico se estabiliza a los ${fmt(nd, 2)} metros a los ${tfin} minutos de operación`;
    concl.push(s + ".");
  }
  for (const c of chequeos)
    if ((c.estado === "Observación" || c.estado === "No cumple") && c.comentario)
      concl.push(`Respecto del ${esc(minus(sinPar(c.indicador)))}, que alcanzó un ${esc(c.texto)}, con un criterio de ${esc(sinPar(c.criterio))}, se recomienda ${esc(minus(c.comentario))}.`);
  if (d("obs")) concl.push(esc(d("obs")));
  concl.push("<b>Próxima mantención:</b> " + esc(mantencion(chequeos, A, d)));
  h.push(`<div class="junto"><h2>${sec}. CONCLUSIÓN</h2>` + P_(concl)
    + `<div class="firma"><div class="linea"></div>${esc(d("ingeniero")) || '<span class="pend">[Ingeniero a cargo]</span>'}<br>Departamento de Ingeniería<br>Bombas Chile SpA</div></div></section>`);
  sec++;

  // ===== ANEXO FOTOS =====
  const fotos = (J.fotos || []).filter(f => f.archivo).map(f => [f, P.foto(f.archivo)]).filter(([, s]) => s);
  if (fotos.length) {
    const celdas = fotos.map(([f, s], i) => `<td><img src="${s}" alt=""><div class="leyenda"><b>Figura ${i + 1}.</b> ${esc(f.descripcion)}</div></td>`);
    if (celdas.length % 2) celdas.push("<td></td>");
    const fl = [];
    for (let i = 0; i < celdas.length; i += 2) fl.push("<tr>" + celdas[i] + celdas[i + 1] + "</tr>");
    h.push(`<section class="pag"><h2>${sec}. ANEXO: REGISTRO FOTOGRÁFICO</h2><table class="fotos">${fl.join("")}</table></section>`);
  }

  const hoja = planilla(d, pruebaRows, recup, logo, tipo, qf);
  const f = isoFecha(d("fecha"));
  const archivo = (f ? `${f.y}${p2(f.mo)}${p2(f.d)} - ` : "") + `${esInsp ? "INSPECCION" : "PUESTA EN MARCHA"} - ${cliente} - ${pozo}`;
  return {cuerpo: h.join(""), hoja, meta: {pozo, ubicacion, cliente, logo},
    titulo: `${titleCase(tipo)} – ${cliente} – ${pozo}`, archivo: archivo.replace(/[\\/:*?"<>|]+/g, "-").toUpperCase(),
    estado: res.estado || "", chequeos};
}

// str.title() de Python (primera letra de cada palabra en mayúscula, el resto en minúscula)
const titleCase = s => s.toLowerCase().replace(/(^|[^\p{L}])(\p{L})/gu, (m, a, b) => a + b.toUpperCase());

function historial(sec, Pant, d, n, A, D) {
  const Jp = Pant.j, Dp = Jp.informe.datos, Rp = Jp.resultados;
  const [dp, np_] = accesores(Dp);
  const Ap = calcular(dp, np_, Rp);
  const amin = (nn, raw) => {
    const xs = ["a12", "a23", "a31", "a1t", "a2t", "a3t"].map(k => (esInf(own(raw, k)) ? nn("megger_max") : nn(k))).filter(x => x !== null);
    return xs.length ? minA(xs) : null;
  };
  const desb = I => {
    if (I.some(x => x === null)) return null;
    const m = (I[0] + I[1] + I[2]) / 3;
    return maxA(I.map(x => Math.abs(x - m))) / m;
  };
  const pc = I => (desb(I) !== null ? desb(I) * 100 : null);
  const filas = [
    ["Nivel estático (m)", Ap.n_est, A.n_est, 2, "m"],
    ["Nivel dinámico (m)", Ap.nd, A.nd, 2, "m"],
    ["Caudal (L/s)", Ap.qf, A.qf, 1, "L/s"],
    ["Caudal específico (L/s/m)", Ap.qesp, A.qesp, 2, "%"],
    ["Corriente promedio (A)", Ap.iavg, A.iavg, 1, "%"],
    ["Desbalance de corriente (%)", pc(Ap.I), pc(A.I), 1, "pp"],
    ["Aislación mínima (MΩ)", amin(np_, Dp), amin(n, D), 0, "%"],
  ];
  const vr = (a, b, modo) => {
    if (a === null || b === null) return "–";
    if (["m", "L/s", "pp"].includes(modo)) {
      const dl = b - a;
      return (dl >= 0 ? "+" : "−") + fmt(Math.abs(dl), modo === "m" ? 2 : 1) + (modo === "m" ? " m" : modo === "L/s" ? " L/s" : " pp");
    }
    if (a === 0) return "–";
    const dl = (b / a - 1) * 100;
    return (dl >= 0 ? "+" : "−") + fmt(Math.abs(dl), 0) + " %";
  };
  const tr = filas.map(([nom, a, b, dec, modo]) => `<tr><td class="izq">${nom}</td><td>${fmt(a, dec)}</td><td>${fmt(b, dec)}</td><td>${vr(a, b, modo)}</td></tr>`).join("");
  const coment = [];
  if (Ap.n_est !== null && A.n_est !== null && Math.abs(A.n_est - Ap.n_est) >= 0.5)
    coment.push(`El nivel estático ${A.n_est > Ap.n_est ? "bajó" : "subió"} ${fmt(Math.abs(A.n_est - Ap.n_est), 2)} m respecto de la medición anterior.`);
  if (Ap.qesp && A.qesp && A.qesp < Ap.qesp * 0.9)
    coment.push(`El caudal específico disminuyó ${fmt((1 - A.qesp / Ap.qesp) * 100, 0)} %, lo que puede indicar colmatación del pozo o desgaste de la bomba.`);
  const a0 = amin(np_, Dp), a1 = amin(n, D);
  if (a0 && a1 && a1 < a0 * 0.5) coment.push("La aislación bajó a menos de la mitad del valor anterior; se recomienda seguimiento cercano.");
  if (!coment.length) coment.push("No se observan cambios relevantes respecto de la medición anterior.");
  return `<div class="junto"><h2>${sec}. HISTORIAL DEL POZO</h2><p>Comparación con el informe anterior del mismo pozo, de fecha ${fechaLarga(dp("fecha"))}:</p>`
    + `<table class="niv verif"><thead><tr><th>Parámetro</th><th>Anterior (${fechaCorta(dp("fecha"))})</th><th>Actual (${fechaCorta(d("fecha"))})</th><th>Variación</th></tr></thead><tbody>${tr}</tbody></table>`
    + coment.map(c => `<p>${c}</p>`).join("") + "</div>";
}

function planilla(d, pruebaRows, recup, logo, tipo, qf) {
  const v = (k, u = "") => (d(k) ? `${esc(d(k))} ${u}`.trim() : "");
  const _pb = num(d("prof_bomba")) !== null ? num(d("prof_bomba")) : (num(d("col_largo")) !== null ? (num(d("col_largo")) || 0) + (num(d("col_largo2")) || 0) : null);
  const profB = _pb !== null ? `${fmt(_pb, 1).replace(/,0/g, "")} m` : "";
  const hora = esc(d("hora"));
  const L = t => `<td class="l">${t}</td>`;
  const Vc = (t, c = 1) => (c > 1 ? `<td class="v" colspan="${c}">${t}</td>` : `<td class="v">${t}</td>`);
  const j = (arr, sep) => arr.filter(x => x).join(sep);
  const sup = [
    `<tr><td class="l" colspan="2">Propietario :</td>${Vc(esc(d("cliente")), 3)}<td class="l">Fecha :</td>${Vc(d("fecha") ? fechaCorta(d("fecha")) : "")}</tr>`,
    `<tr><td class="l" colspan="2">Ubicación :</td>${Vc(esc(j([d("sector"), d("comuna"), d("region")], ", ")), 3)}<td class="l">N° informe :</td>${Vc(v("n_informe"))}</tr>`,
    `<tr><td class="l chico" colspan="2">Personal Responsable :</td>${Vc(esc(j([d("tecnico1"), d("tecnico2")], " - ")), 3)}<td class="l">Ingeniero :</td>${Vc(v("ingeniero"))}</tr>`,
    `<tr><td class="l b" colspan="2">Bomba Sumergible</td>${Vc(v("b_marca"))}${L("Modelo")}${Vc(v("b_modelo"))}${L("N° serie")}${Vc(v("b_serie"))}</tr>`,
    `<tr><td class="l" colspan="2">Nº Etapas</td>${Vc(v("b_etapas"))}${L("Q óptimo (l/seg)")}${Vc(v("b_q"))}${L("H ópt. (mts)")}${Vc(v("b_h"))}</tr>`,
    `<tr><td class="l" colspan="2">Diámetro Columna</td>${Vc(esc(j([d("col_diam"), d("col_largo2") ? d("col_diam2") : ""], " / ")))}${L("Largo Columna")}${Vc(d("col_largo") ? esc(j([d("col_largo"), d("col_largo2")], " + ") + " m") : "")}${L("Prof. bomba")}${Vc(profB)}</tr>`,
    `<tr><td class="l b" colspan="2">Motor Marca</td>${Vc(v("m_marca"))}${L("Modelo")}${Vc(v("m_modelo"))}${L("N° serie")}${Vc(v("m_serie"))}</tr>`,
    `<tr><td class="l" colspan="2">Hp</td>${Vc(v("m_hp"))}${L("Kw")}${Vc(v("m_kw"))}${L("R.P.M.")}${Vc(v("m_rpm"))}</tr>`,
    `<tr><td class="l" colspan="2">Tensión (Volt)</td>${Vc(v("m_v"))}${L("Corriente Nominal (A)")}${Vc(v("m_in"))}${L("Arranque")}${Vc(v("arranque"))}</tr>`,
    `<tr><td class="l" colspan="2">Cables</td>${Vc(d("cab_largo") ? v("cab_lineas") + "x" + v("cab_largo", "m") : "")}${L("Sección cables")}${Vc(esc(j([d("cab_seccion"), d("cab_seccion2")], " / ") + (d("cab_tipo") ? " " + d("cab_tipo") : "")))}${L("Tipo Mufa")}${Vc(v("mufa"))}</tr>`,
    `<tr class="t"><td class="b">Parámetros</td>${L("Voltaje L1-L2")}${Vc(v("v12", "V"))}${L("L2-L3")}${Vc(v("v23", "V"))}${L("L3-L1")}${Vc(v("v31", "V"))}</tr>`,
    `<tr><td class="b">Eléctricos</td>${L("L1-N")}${Vc(v("v1n", "V"))}${L("L2-N")}${Vc(v("v2n", "V"))}${L("L3-N")}${Vc(v("v3n", "V"))}</tr>`,
    `<tr><td></td>${L("Amperaje L1")}${Vc(v("i1", "A"))}${L("L2")}${Vc(v("i2", "A"))}${L("L3")}${Vc(v("i3", "A"))}</tr>`,
    `<tr><td></td>${L("Aislación L1-L2")}${Vc(v("a12"))}${L("L2-L3")}${Vc(v("a23"))}${L("L3-L1")}${Vc(v("a31"))}</tr>`,
    `<tr><td></td>${L("L1-T")}${Vc(v("a1t"))}${L("L2-T")}${Vc(v("a2t"))}${L("L3-T")}${Vc(v("a3t"))}</tr>`,
    `<tr class="t"><td class="b" colspan="2">Tablero Eléctrico</td><td></td>${L("Relé Asimetría")}${Vc(v("rele_asim", "%"))}${L("Variador")}${Vc(v("vdf"))}</tr>`,
    `<tr><td class="l" colspan="2">Regul. Relé Térmico:</td>${Vc(v("rele_t", "A"))}${L("Int. Automático")}${Vc(v("int_aut", "A"))}${L("Temporizador")}${Vc(v("temporizador", "s"))}</tr>`,
    `<tr class="t"><td class="b izq" colspan="7">Prueba de Bombeo</td></tr>`,
    `<tr><td class="izq" colspan="2">Profundidad del pozo :</td>${Vc(v("prof_pozo", "m"))}<td></td>${L("Nivel estático inicial :")}${Vc(v("n_est", "m"), 2)}</tr>`,
    `<tr><td class="izq" colspan="2">Diámetro del pozo :</td>${Vc(v("diam_pozo"))}<td></td>${L("Constructor :")}${Vc(v("constructor"), 2)}</tr>`,
    `<tr><td class="izq" colspan="2">Aforador :</td>${Vc(esc((d("aforo") + " " + d("aforo_diam")).trim()), 2)}${L("Sumergencia mín. :")}${Vc(v("sumer_min", "m"), 2)}</tr>`,
    `<tr><td class="izq chico" colspan="2">Coordenadas UTM WGS '84 (${esc(d("huso"))})</td>${L("Este :")}${Vc(v("utm_e"))}${L("Norte :")}${Vc(v("utm_n"), 2)}</tr>`,
  ];
  const izq = pruebaRows.slice(0, 27), der = pruebaRows.slice(27);
  const filas = [];
  for (let k = 0; k < Math.max(27, recup.length); k++) {
    const a = k < izq.length ? izq[k] : null, b = k < der.length ? der[k] : null, r = k < recup.length ? recup[k] : null;
    const fh = (k === 0 && d("fecha")) ? fechaCorta(d("fecha")) : (k === 1 ? hora : "");
    const cel = (x, key) => (x ? (esc(x[key]) || ((x === a && x.t === 0 && key === "n") ? esc(d("n_est")) : "") || "-") : "");
    filas.push(`<tr><td class="v c">${fh}</td><td class="n">${a ? a.t : ""}</td><td class="v c">${cel(a, "n")}</td>`
      + `<td class="n">${b ? b.t : ""}</td><td class="c">${cel(b, "n")}</td>`
      + `<td class="n">${r ? r.t : ""}</td><td class="v c">${cel(r, "n")}</td></tr>`);
  }
  const q = qf ? esc(fmtQ(qf)) + " L/s" : "-";
  return `<div class="hoja">
<div class="h-cab"><div class="h-izq"><img src="${logo}" alt="Bombas Chile"><div>VENTA Y SERVICIO DE BOMBAS<br>DE POZO PROFUNDO<br>MONTAJES - ASESORÍAS</div></div>
<div class="h-der"><div class="h-tit">${esc(tipo.toUpperCase())}</div><div class="h-pozo">${esc(d("pozo"))}</div></div></div>
<table class="hs">${sup.join("")}</table>
<table class="hp"><colgroup><col style="width:16%"><col style="width:14%"><col style="width:14%"><col style="width:14%"><col style="width:14%"><col style="width:14%"><col style="width:14%"></colgroup>
<tr class="t"><td></td><td class="b izq">Caudal:</td><td class="v c">${q}</td><td class="b izq">Caudal:</td><td class="v c">-</td><td class="b c" colspan="2">Recuperación</td></tr>
<tr><td class="b c">Fecha</td><td class="c peq">Tiempo</td><td class="c peq">Nivel</td><td class="c peq">Tiempo</td><td class="c peq">Nivel</td><td class="c peq">Tiempo</td><td class="c peq">Nivel</td></tr>
<tr class="u"><td class="b c">Hora</td><td class="c peq">Minutos</td><td class="c peq">Agua</td><td class="c peq">Minutos</td><td class="c peq">Agua</td><td class="c peq">Minutos</td><td class="c peq">Agua</td></tr>
${filas.join("")}</table>
<table class="ho"><tr><td class="b" style="width:18%">Observaciones:</td><td class="v">${esc(d("obs"))}</td></tr><tr><td colspan="2" class="firmab">Bombas Chile</td></tr></table>
</div>`;
}

// ---------------------------------------------------------------- lectura del .zip (sin librerías)
// Lee zip "stored" (los que arma la app) y "deflate" (si alguien lo vuelve a comprimir en Windows).
async function leerZip(buf) {
  const u8 = new Uint8Array(buf), dv = new DataView(u8.buffer, u8.byteOffset, u8.byteLength);
  let eocd = -1;
  for (let i = u8.length - 22; i >= Math.max(0, u8.length - 65557); i--) if (dv.getUint32(i, true) === 0x06054b50) { eocd = i; break; }
  if (eocd < 0) throw new Error("El archivo no es un .zip válido.");
  const total = dv.getUint16(eocd + 10, true);
  let p = dv.getUint32(eocd + 16, true);
  const dec = new TextDecoder("utf-8"), archivos = {};
  for (let k = 0; k < total; k++) {
    if (dv.getUint32(p, true) !== 0x02014b50) throw new Error("El .zip está dañado.");
    const metodo = dv.getUint16(p + 10, true), tam = dv.getUint32(p + 20, true);
    const ln = dv.getUint16(p + 28, true), lx = dv.getUint16(p + 30, true), lc = dv.getUint16(p + 32, true);
    const loc = dv.getUint32(p + 42, true);
    const nombre = dec.decode(u8.subarray(p + 46, p + 46 + ln));
    p += 46 + ln + lx + lc;
    if (nombre.endsWith("/")) continue;
    const ini = loc + 30 + dv.getUint16(loc + 26, true) + dv.getUint16(loc + 28, true);
    const datos = u8.subarray(ini, ini + tam);
    if (metodo === 0) archivos[nombre] = datos;
    else if (metodo === 8) {
      const ds = new DecompressionStream("deflate-raw");
      archivos[nombre] = new Uint8Array(await new Response(new Blob([datos]).stream().pipeThrough(ds)).arrayBuffer());
    }
  }
  return archivos;
}

function b64(u8) {
  if (typeof Buffer !== "undefined") return Buffer.from(u8).toString("base64");
  let s = "";
  for (let i = 0; i < u8.length; i += 0x8000) s += String.fromCharCode.apply(null, u8.subarray(i, i + 0x8000));
  return btoa(s);
}

// Paquete desde un .zip (ArrayBuffer). Acepta el datos.json en la raíz o dentro de una carpeta.
async function paquete(buf) {
  const arch = await leerZip(buf);
  const kj = Object.keys(arch).find(k => k === "datos.json") || Object.keys(arch).find(k => k.endsWith("/datos.json"));
  if (!kj) throw new Error("El .zip no trae datos.json: no parece un paquete de la app de terreno.");
  const base = kj.slice(0, -"datos.json".length);
  const j = JSON.parse(new TextDecoder("utf-8").decode(arch[kj]));
  if (!j.informe || !j.resultados) throw new Error("datos.json no tiene el formato de la app de terreno (bch-terreno/1).");
  return {j, foto: nombre => { const x = arch[base + nombre]; return x ? "data:image/jpeg;base64," + b64(x) : null; }};
}

G.BCHInforme = {generar, paquete, leerZip, num, fmt, fechaLarga, fechaCorta, esc, calcular};
})(typeof window !== "undefined" ? window : globalThis);
