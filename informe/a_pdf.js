// Convierte el HTML del informe a PDF (Chromium / Playwright) con el encabezado y pie tradicionales de Bombas Chile.
// Uso: node informe/a_pdf.js informe.html informe.pdf
// La portada se imprime aparte (sin encabezado ni pie) y reemplaza la página 1, así la numeración queda "Página N de M" contando la portada.
const {chromium} = require("playwright");
const {execFileSync} = require("child_process");
const fs = require("fs"), os = require("os"), path = require("path");

const AZUL = "#003F94";
const esc = s => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;");

(async () => {
  const [, , inp, out] = process.argv;
  const b = await chromium.launch();
  const p = await b.newPage();
  await p.goto("file://" + path.resolve(inp), {waitUntil: "load"});
  const meta = JSON.parse(await p.$eval("#meta", el => el.textContent));

  const header = `<div style="width:100%;font-size:10pt;-webkit-print-color-adjust:exact;position:relative;height:27mm;margin:0">
    <div style="position:absolute;left:0;top:0;width:100%;height:3.2mm;background:${AZUL}"></div>
    <img src="${meta.logo}" style="position:absolute;left:25mm;top:7mm;height:11mm">
    <div style="position:absolute;left:80mm;top:6.6mm;font-family:Calibri,Carlito,Arial,sans-serif;font-size:9.5pt;line-height:1.3;color:#000">
      <div><span style="display:inline-block;width:31mm">Nombre del Cliente</span>: ${esc(meta.cliente)}</div>
      <div><span style="display:inline-block;width:31mm">Pozo</span>: ${esc(meta.pozo)}</div>
      <div><span style="display:inline-block;width:31mm">Ubicación</span>: ${esc(meta.ubicacion || "–")}</div>
    </div></div>`;
  const footer = `<div style="width:100%;-webkit-print-color-adjust:exact;position:relative;height:26mm;margin:0;font-family:Calibri,Carlito,Arial,sans-serif">
    <div style="position:absolute;left:0;right:0;top:7mm;text-align:center;font-style:italic;font-size:8pt;line-height:1.5;color:#7F7F7F">
      Bombas Chile – Captación, Depuración y Distribución de Aguas.<br>
      Camino Público San Pedro 9610 - Pudahuel - Santiago – Chile – Fono: +562 28988350</div>
    <div style="position:absolute;left:0;right:0;bottom:0;height:8mm;background:${AZUL};color:#fff">
      <div style="position:absolute;left:0;right:0;top:1.6mm;text-align:center;font-size:10pt">www.bombaschile.cl</div>
      <div style="position:absolute;right:24mm;top:2.2mm;font-style:italic;font-size:8pt">Página <span class="pageNumber"></span> de <span class="totalPages"></span></div>
    </div></div>`;

  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "bch-"));
  const cuerpo = path.join(tmp, "cuerpo.pdf"), portada = path.join(tmp, "portada.pdf");
  await p.pdf({path: cuerpo, format: "Letter", preferCSSPageSize: true, printBackground: true,
    displayHeaderFooter: true, headerTemplate: header, footerTemplate: footer});
  await p.pdf({path: portada, format: "Letter", preferCSSPageSize: true, printBackground: true, pageRanges: "1"});
  // hoja de datos de terreno (formato planilla Excel): página aparte, sin encabezado ni pie
  const hoja = path.join(tmp, "hoja.pdf");
  const tieneHoja = await p.evaluate(() => {
    const t = document.getElementById("hoja"); if (!t) return false;
    const css = document.querySelector("style").textContent;
    document.head.innerHTML = "<meta charset='utf-8'><style>" + css + "@page{size:Letter;margin:10mm 14mm}@page:first{margin:10mm 14mm}</style>";
    document.body.innerHTML = t.innerHTML; return true;
  });
  if (tieneHoja) await p.pdf({path: hoja, format: "Letter", preferCSSPageSize: true, printBackground: true});
  await b.close();

  // reemplazar la página 1 (portada) por la versión sin encabezado ni pie
  execFileSync("python3", ["-c", `
import sys
from pypdf import PdfReader, PdfWriter
c = PdfReader(sys.argv[1]); po = PdfReader(sys.argv[2]); w = PdfWriter()
w.add_page(po.pages[0])
for pg in c.pages[1:]: w.add_page(pg)
import os
if os.path.exists(sys.argv[5]):
    hj = PdfReader(sys.argv[5])
    if len(hj.pages) > 1: print("AVISO: la hoja de datos ocupa", len(hj.pages), "páginas", file=sys.stderr)
    for pg in hj.pages: w.add_page(pg)
w.add_metadata({"/Title": sys.argv[4], "/Author": "Bombas Chile SpA"})
w.write(sys.argv[3])`, cuerpo, portada, out, meta.cliente + " – " + meta.pozo, hoja]);
  fs.rmSync(tmp, {recursive: true, force: true});
  console.log("PDF:", out);
})();
