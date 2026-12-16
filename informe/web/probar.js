// Comprueba que el generador web (generador.js) produce el mismo informe que generar.py.
// Uso: node informe/web/probar.js <paquete.zip> [--oficina datos.json] [--anterior otro.zip]
// Compara el HTML de ambos (números redondeados a 1 decimal, para ignorar diferencias de formato en los SVG).
const fs = require("fs"), os = require("os"), path = require("path"), {execFileSync} = require("child_process");
require(path.join(__dirname, "generador.js"));
(async () => {
  const a = process.argv.slice(2), opt = k => { const i = a.indexOf(k); return i >= 0 ? a.splice(i, 2)[1] : null; };
  const ofi = opt("--oficina"), ant = opt("--anterior"), zip = a[0];
  if (!zip) { console.log("Uso: node informe/web/probar.js <paquete.zip> [--oficina datos.json] [--anterior otro.zip]"); process.exit(2); }
  const tmp = path.join(os.tmpdir(), "bch-probar.html");
  execFileSync("python3", [path.join(__dirname, "..", "generar.py"), zip, tmp, "--ingeniero", "Prueba",
    ...(ofi ? ["--oficina", ofi] : []), ...(ant ? ["--anterior", ant] : [])]);
  const P = await BCHInforme.paquete(fs.readFileSync(zip));
  const r = BCHInforme.generar(P, {ingeniero: "Prueba", logo: "",
    oficina: ofi ? JSON.parse(fs.readFileSync(ofi, "utf8")) : null, anterior: ant ? await BCHInforme.paquete(fs.readFileSync(ant)) : null});
  const ref = fs.readFileSync(tmp, "utf8").replace(/data:image\/png;base64,[A-Za-z0-9+/=]+/g, "");
  const cuerpo = ref.slice(ref.indexOf("</script>") + 9, ref.indexOf("<template"));
  const hoja = ref.slice(ref.indexOf('<template id="hoja">') + 20, ref.lastIndexOf("</template>"));
  const norm = s => s.replace(/-?\d+(\.\d+)?/g, m => String(Math.round(parseFloat(m) * 10) / 10));
  let ok = true;
  for (const [nom, x, y] of [["informe", r.cuerpo, cuerpo], ["hoja de datos", r.hoja, hoja]]) {
    const A = norm(x), B = norm(y);
    if (A === B) { console.log(nom + ": igual"); continue; }
    ok = false;
    let i = 0; while (A[i] === B[i]) i++;
    console.log(nom + ": DISTINTO\n  web   : …" + A.slice(Math.max(0, i - 120), i + 120) + "\n  python: …" + B.slice(Math.max(0, i - 120), i + 120));
  }
  process.exit(ok ? 0 : 1);
})();
