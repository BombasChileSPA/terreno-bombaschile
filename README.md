# Informes de terreno – Bombas Chile

Herramientas para mejorar los informes de **puesta en marcha** e **inspección eléctrica** de pozos profundos de Bombas Chile.

| Carpeta | Qué contiene |
| --- | --- |
| `app/` | Código fuente de la **app web de terreno** (un solo HTML, sin dependencias). |
| `docs/` | La app ya construida, lista para **GitHub Pages**. No editar a mano: se genera con `python3 app/build.py`. |
| `informe/` | Generador del **informe PDF**: `generar.py` (línea de comandos) y `web/` (página de oficina, se publica en `docs/informe/` con `python3 informe/web/build.py`). |
| `admin/` | Página de **administración** (perfiles de usuario y correlativo), publicada en `docs/admin/` con `python3 admin/build.py`. |
| `planilla/` | **Planilla Excel v2** (versión de respaldo de la app) y el script que la genera. |
| `proyecto/` | Plan, diagnóstico, decisiones tomadas y próximos pasos. Logos de la empresa. |

## Publicar la app con GitHub Pages
1. Settings → Pages → Build and deployment → Source: **Deploy from a branch** → Branch: `main`, carpeta **`/docs`** → Save. Marcar **Enforce HTTPS**.
2. Queda en `https://<usuario>.github.io/terreno-bombaschile/` (1–2 minutos).
3. En el celular: Android → menú ⋮ → *Instalar app*; iPhone → Compartir → *Agregar a inicio*. Abrirla una vez con señal; después funciona sin señal.

**Generador de informes (oficina):** `https://bombaschilespa.github.io/terreno-bombaschile/informe/` — arrastrar el .zip del técnico, completar los datos de oficina y Descargar PDF (Chrome o Edge → Guardar como PDF). El .zip se lee en el computador, no se sube a ningún lado.

**Repositorio público:** no subir aquí informes, planillas llenas ni datos de clientes. Los informes reales y la planilla de ejemplo se guardan aparte.

## Modificar la app
```bash
# editar app/src.html (o los campos/listas en planilla/build_planilla.py)
python3 app/build.py          # regenera docs/ y app/artifact.html
python3 -m http.server -d docs 8000   # probar en http://localhost:8000
git add -A && git commit -m "..." && git push   # GitHub Pages se actualiza solo
```

## Regenerar la planilla Excel
```bash
pip install openpyxl
python3 planilla/build_planilla.py "planilla/Planilla de terreno v2 - Bombas Chile.xlsx"
python3 planilla/build_planilla.py "/ruta/fuera/del/repo/Ejemplo.xlsx" ejemplo   # el ejemplo usa datos reales: no subirlo
```
Contraseña de protección de hojas: `bombaschile` (cambiar en `PWD` dentro del script).
