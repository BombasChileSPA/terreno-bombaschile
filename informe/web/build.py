"""Construye el generador web de informes (página de oficina).
Uso:  python3 informe/web/build.py
- Junta src.html + generador.js + ../informe.css + logos en docs/informe/index.html (GitHub Pages).
- Copia Paged.js (vendor/paged.polyfill.min.js, licencia MIT) a docs/informe/.
La lógica del informe está en generador.js (port de generar.py / analisis.py): si cambias una, cambia la otra
y comprueba con:  node informe/web/probar.js <paquete.zip>   (compara el HTML de ambas versiones).
"""
import base64, json, os, re, shutil, time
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
# acceso por usuario (app/acceso.js) con la misma configuración de Firebase que la app
m = re.search(r"const FIREBASE = (\{[^}]*\});", leer(RAIZ, "app", "src.html"))
out = out.replace("__FIREBASE__", m.group(1)).replace("__ACCESO_JS__", leer(RAIZ, "app", "acceso.js").replace("</script", "<\\/script"))
os.makedirs(DEST, exist_ok=True)
open(os.path.join(DEST, "index.html"), "w", encoding="utf-8").write(out)
shutil.copy(os.path.join(AQUI, "vendor", "paged.polyfill.min.js"), DEST)
shutil.copy(os.path.join(AQUI, "vendor", "PAGEDJS-LICENSE.md"), DEST)
# instalable como app en el notebook (Chrome/Edge → Instalar), con su propio service worker (scope /informe/)
json.dump({"name": "Informes Bombas Chile", "short_name": "Informes BCH", "lang": "es", "start_url": "./", "scope": "./",
           "display": "standalone", "background_color": "#F5F4ED", "theme_color": "#003F94",
           "icons": [{"src": "../icon-192.png", "sizes": "192x192", "type": "image/png"},
                     {"src": "../icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"}]},
          open(os.path.join(DEST, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
ver = time.strftime("%Y%m%d%H%M%S")
open(os.path.join(DEST, "sw.js"), "w", encoding="utf-8").write(f"""// Generado por informe/web/build.py. Primero la red; sin conexión usa la última versión guardada.
const CACHE = "bch-informe-{ver}";
const FILES = ["./", "index.html", "manifest.json", "paged.polyfill.min.js"];
self.addEventListener("install", e => {{ e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES)).then(() => self.skipWaiting())); }});
self.addEventListener("activate", e => {{ e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith("bch-informe-") && k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim())); }});
self.addEventListener("fetch", e => {{
  const u = new URL(e.request.url);
  if (e.request.method !== "GET" || u.origin !== location.origin) return;
  e.respondWith(fetch(e.request.url, {{cache: "no-cache"}}).then(r => {{ const copy = r.clone(); caches.open(CACHE).then(c => c.put(e.request, copy)); return r; }})
    .catch(() => caches.match(e.request, {{ignoreSearch: true}})));
}});
""")
print("Listo: docs/informe/")
