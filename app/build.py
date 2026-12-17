"""Construye la app de terreno.
Uso:  python3 app/build.py
- Regenera app/spec.json desde planilla/build_planilla.py (campos y listas: una sola fuente de verdad).
- Escribe docs/ (sitio para GitHub Pages: index.html, sw.js, manifest.json, íconos).
- Escribe app/artifact.html (versión para publicar como Artifact de Claude, sin <head>).
"""
import json, base64, os, shutil, time
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DOCS = os.path.join(ROOT, "docs")

def extraer_spec():
    s = open(os.path.join(ROOT, "planilla", "build_planilla.py"), encoding="utf-8").read()
    a = s.index("listas = {"); b = s.index("}\n", a) + 2
    c = s.index("campos = ["); d = s.index("\n]\n", c) + 3
    ns = {"S": "section"}
    exec(s[a:b], ns); exec(s[c:d], ns)
    campos = []
    for x in ns["campos"]:
        if x[0] == "section":
            campos.append({"sec": x[1]})
        else:
            k, l, u, v, h, r = x
            campos.append({"k": k, "l": l, "u": u, "v": list(v) if v else None, "h": h, "r": r})
    spec = {"listas": ns["listas"], "campos": campos}
    json.dump(spec, open(os.path.join(HERE, "spec.json"), "w", encoding="utf-8"), ensure_ascii=False)
    return spec

spec = extraer_spec()
src = open(os.path.join(HERE, "src.html"), encoding="utf-8").read()
logo = "data:image/png;base64," + base64.b64encode(open(os.path.join(HERE, "logo.png"), "rb").read()).decode()
acceso_js = open(os.path.join(HERE, "acceso.js"), encoding="utf-8").read()
body = src.replace("__ACCESO_JS__", acceso_js).replace("__SPEC__", json.dumps(spec, ensure_ascii=False).replace("<", "\\u003c")).replace("__LOGO__", logo).replace("__LOGO_CLARO__", "data:image/png;base64," + base64.b64encode(open(os.path.join(HERE, "logo_claro.png"), "rb").read()).decode())
open(os.path.join(HERE, "artifact.html"), "w", encoding="utf-8").write(body)

os.makedirs(DOCS, exist_ok=True)
head = ('<!doctype html><html lang="es"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
        '<meta name="theme-color" content="#003F94"><link rel="manifest" href="manifest.json">'
        '<link rel="icon" href="icon-192.png"><link rel="apple-touch-icon" href="icon-192.png">'
        '<meta name="apple-mobile-web-app-capable" content="yes"><meta name="mobile-web-app-capable" content="yes">'
        '<style>:root{padding-top:env(safe-area-inset-top,0px)}body{margin:0}img{max-width:100%}[hidden]{display:none!important}</style>'
        '</head><body>')
open(os.path.join(DOCS, "index.html"), "w", encoding="utf-8").write(head + body + "</body></html>")
ver = time.strftime("%Y%m%d%H%M%S")
open(os.path.join(DOCS, "sw.js"), "w", encoding="utf-8").write(f'''// Generado por app/build.py. La versión cambia en cada build para que los teléfonos tomen la app nueva.
const CACHE = "bch-terreno-{ver}";
const FILES = ["./", "index.html", "manifest.json", "icon-192.png", "icon-512.png"];
self.addEventListener("install", e => {{ e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES)).then(() => self.skipWaiting())); }});
self.addEventListener("activate", e => {{ e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim())); }});
self.addEventListener("fetch", e => {{
  if (e.request.method !== "GET" || new URL(e.request.url).origin !== location.origin) return;   // solo archivos del sitio (no Firestore)
  e.respondWith(fetch(e.request.url, {{cache: "no-cache"}}).then(r => {{ const copy = r.clone(); caches.open(CACHE).then(c => c.put(e.request, copy)); return r; }})
    .catch(() => caches.match(e.request, {{ignoreSearch: true}}).then(r => r || caches.match("index.html"))));
}});
''')
json.dump({"name": "Terreno Bombas Chile", "short_name": "Terreno BCH", "lang": "es", "start_url": "./", "scope": "./",
           "display": "standalone", "background_color": "#F5F4ED", "theme_color": "#003F94",
           "icons": [{"src": "icon-192.png", "sizes": "192x192", "type": "image/png"},
                     {"src": "icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"}]},
          open(os.path.join(DOCS, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for f in ("icon-192.png", "icon-512.png"):
    shutil.copy(os.path.join(HERE, f), os.path.join(DOCS, f))
open(os.path.join(DOCS, ".nojekyll"), "w").write("")
print("Listo: docs/ y app/artifact.html")
