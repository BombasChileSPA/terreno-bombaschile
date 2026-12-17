"""Construye la página de administración (perfiles de usuario y correlativos).
Uso:  python3 admin/build.py   →  docs/admin/index.html
Inserta app/acceso.js, la configuración de Firebase de app/src.html y el logo."""
import base64, os, re
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
leer = lambda *p: open(os.path.join(*p), encoding="utf-8").read()
logo = "data:image/png;base64," + base64.b64encode(open(os.path.join(RAIZ, "proyecto", "logo_bch_azul.png"), "rb").read()).decode()
fb = re.search(r"const FIREBASE = (\{[^}]*\});", leer(RAIZ, "app", "src.html")).group(1)
out = (leer(AQUI, "src.html").replace("__ACCESO_JS__", leer(RAIZ, "app", "acceso.js").replace("</script", "<\\/script"))
       .replace("__FIREBASE__", fb).replace("__LOGO__", logo))
os.makedirs(os.path.join(RAIZ, "docs", "admin"), exist_ok=True)
open(os.path.join(RAIZ, "docs", "admin", "index.html"), "w", encoding="utf-8").write(out)
print("Listo: docs/admin/")
