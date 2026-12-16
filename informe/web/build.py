"""Construye el generador web de informes (página de oficina).
Uso:  python3 informe/web/build.py
- Junta src.html + generador.js + ../informe.css + logos en docs/informe/index.html (GitHub Pages).
- Copia Paged.js (vendor/paged.polyfill.min.js, licencia MIT) a docs/informe/.
La lógica del informe está en generador.js (port de generar.py / analisis.py): si cambias una, cambia la otra
y comprueba con:  node informe/web/probar.js <paquete.zip>   (compara el HTML de ambas versiones).
"""
import base64, json, os, re, shutil
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
DEST = os.path.join(RAIZ, "docs", "informe")
leer = lambda *p: open(os.path.join(*p), encoding="utf-8").read()
b64 = lambda p: "data:image/png;base64," + base64.b64encode(open(p, "rb").read()).decode()

src = leer(AQUI, "src.html")
gen = leer(AQUI, "generador.js")
css = leer(AQUI, "..", "informe.css")
out = (src.replace("__GENERADOR__", gen.replace("</script", "<\\/script"))
          .replace("__CSS_INFORME__", json.dumps(css, ensure_ascii=False).replace("</", "<\\/"))
          .replace("__LOGO_INFORME__", b64(os.path.join(RAIZ, "proyecto", "logo_bch_azul_1200px.png")))
          .replace("__LOGO__", b64(os.path.join(RAIZ, "proyecto", "logo_bch_azul.png"))))
# clave de acceso: la misma de la app (se cambia con app/cambiar_clave.py y luego se corren ambos build)
m = re.search(r"const ACCESO = (\{[^}]*\});", leer(RAIZ, "app", "src.html"))
out = out.replace("__ACCESO__", m.group(1))
os.makedirs(DEST, exist_ok=True)
open(os.path.join(DEST, "index.html"), "w", encoding="utf-8").write(out)
shutil.copy(os.path.join(AQUI, "vendor", "paged.polyfill.min.js"), DEST)
shutil.copy(os.path.join(AQUI, "vendor", "PAGEDJS-LICENSE.md"), DEST)
print("Listo: docs/informe/")
