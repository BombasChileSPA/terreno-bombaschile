"""Cambia la clave de acceso de la app de terreno.
Uso: python3 app/cambiar_clave.py   (pide la clave nueva; no la guarda en ningún archivo)
Luego: python3 app/build.py y python3 informe/web/build.py (el generador de informes usa la misma clave), commit y push. Todos los teléfonos pedirán la clave nueva."""
import base64, getpass, hashlib, os, re, secrets
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "src.html")
clave = getpass.getpass("Clave nueva: ")
if clave != getpass.getpass("Repita la clave: "): raise SystemExit("Las claves no coinciden.")
sal = secrets.token_bytes(16); it = 250000
dk = hashlib.pbkdf2_hmac("sha256", clave.encode(), sal, it)
s = open(p, encoding="utf-8").read()
s = re.sub(r'const ACCESO = \{[^}]*\};', 'const ACCESO = {sal:"%s", hash:"%s", it:%d};' % (base64.b64encode(sal).decode(), base64.b64encode(dk).decode(), it), s)
open(p, "w", encoding="utf-8").write(s)
print("Listo. Ahora ejecute: python3 app/build.py && python3 informe/web/build.py")
