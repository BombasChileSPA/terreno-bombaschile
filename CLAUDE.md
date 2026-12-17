# Contexto para Claude

Proyecto de Bombas Chile SpA (Santiago, Chile): venta, instalación y servicio de bombas de pozo profundo.
Objetivo: que los informes de **puesta en marcha** e **inspección eléctrica** de pozos salgan más rápido, sin errores de copia, más completos técnicamente y con mejor presentación. Entrega al cliente: **PDF**.
Idioma de todo (código visible, textos, informes): **español de Chile**. Decimales con coma en lo que ve el usuario.
Responsable del proyecto: Benjamín Flández (Subgerente de Ingeniería). Lee `proyecto/PLAN.md` antes de empezar.
**Este repositorio es público** (GitHub Pages gratis): nunca subir datos de clientes, informes reales ni planillas llenas.

## Estado (03-12-2026)
- [x] Paso 1 – Diagnóstico de planillas e informes actuales → `proyecto/DIAGNOSTICO.md`.
- [x] Paso 2 – Planilla Excel v2 con validaciones, hoja de resultados y protección → `planilla/`.
- [x] Paso 2b – **App web de terreno** (PWA offline) que reemplaza a la planilla en el celular → `app/`, `docs/`. Aprobada por Benjamín. Publicada con GitHub Pages desde `/docs` en la cuenta **BombasChileSPA**: https://bombaschilespa.github.io/terreno-bombaschile/ (repo transferido desde la cuenta personal el 16-12-2026).
- [ ] Paso 3 – Diseño del **informe PDF** con la imagen de Bombas Chile (estructura en `proyecto/PLAN.md`). Borrador v2 en `informe/`: **mismo diseño de los informes Word originales** (Benjamín rechazó el v1 "con cara de IA"): carta, portada con franjas azules, encabezado logo + Pozo/Nombre del Cliente, secciones numeradas en prosa (objetivo, antecedentes, bitácora, puesta en marcha con tablas simples, conclusión + firma), anexo fotográfico en grilla sin bordes y, como última página sin encabezado ni pie, la hoja de datos con el formato de la planilla Excel original (`<template id="hoja">`, se imprime aparte). Todo en Calibri. Firma: ingeniero a cargo / Departamento de Ingeniería; el técnico no lo llena: se pasa al generar con `--ingeniero "Nombre"` (si falta, queda en rojo). `generar.py` (HTML desde el .zip) + `informe.css` + `a_pdf.js` (Chromium con encabezado/pie y portada sin ellos, pypdf). v1.0 congelada en `informe/versiones/v1.0/`. **v1.1 (en revisión)** agrega `analisis.py` y la sección 5 ANÁLISIS DEL SISTEMA: gráfico combinado descenso+recuperación, esquema del pozo a escala, curva del fabricante (`curva_q1..5`/`curva_h1..5`, ajuste cuadrático) con punto de operación, barras V/I por fase, potencia/eficiencia/carga del motor, kWh/m³ y costo mensual (`horas_dia`, `tarifa`), historial del pozo (`--anterior <zip o carpeta del informe anterior>`) y próxima mantención recomendada. `fp` es opcional. **Datos de oficina** (sección 10 de la planilla, oculta en la app): `sumer_min` y curva del fabricante; al generar se pasan con `--oficina archivo.json` (`informe/oficina_ejemplo.json`). Columna en hasta 2 tramos (`col_diam2`, `col_largo2`), cable con tipo y sección por línea (`cab_tipo`, `cab_seccion2`), aislación acepta `INF`, recuperación obligatoria hasta los 10 min. Válvula de retención eliminada (siempre va). Profundidad de la bomba eliminada: es la suma de los tramos de columna. Obligatorios condicionales (`r` = "vdf", "novdf", "et", "2l" en `campos`): `REQ_COND` en la planilla y `req()` en la app, misma regla. En la app, leer datos con `D(k)`/`own()` (la clave `constructor` chocaba con Object.prototype).
- [ ] Paso 4 – **Generador** que lee el `.zip` que exporta la app (o la planilla v2) y produce el PDF; el redactor solo agrega bitácora, conclusión y revisa. **Generador web (en revisión, 16-12-2026)**: https://bombaschilespa.github.io/terreno-bombaschile/informe/ → `docs/informe/`, se arma con `python3 informe/web/build.py` desde `informe/web/src.html` (página) + `informe/web/generador.js` (port a JS de `generar.py` + `analisis.py`) + `informe/informe.css`. Se arrastra el .zip, se completan ingeniero, sumergencia mínima, curva, horas/tarifa, bitácora, observaciones y (opcional) el .zip anterior; se guarda por informe en `localStorage` (`bch_ofi_<n_informe>`). Pagina con Paged.js (`informe/web/vendor/`, MIT) y el PDF sale con Imprimir → Guardar como PDF (Chrome/Edge); encabezado/pie/numeración los pone `decorar()` igual que `a_pdf.js`. **Mantener `generador.js` y `generar.py` iguales**: `node informe/web/probar.js paquete.zip [--oficina x.json] [--anterior y.zip]` compara el HTML de ambos.

## Arquitectura de la app (`app/src.html`)
- Un solo archivo HTML + JS vanilla, sin librerías ni CDN (debe funcionar sin señal en el pozo).
- `app/build.py` inyecta `spec.json` (campos y listas) y el logo en base64, y genera `docs/` (GitHub Pages: `index.html`, `sw.js`, `manifest.json`, íconos) y `app/artifact.html` (versión para publicar como Artifact de Claude: sin `<head>`; ahí no hay GPS, cámara directa ni service worker).
- **Fuente única de campos**: las listas `listas` y `campos` de `planilla/build_planilla.py`. `build.py` las extrae a `app/spec.json`. Si se agrega un campo, se agrega ahí y quedan sincronizadas la planilla y la app.
- Guardado: `localStorage` (`bch_indice`, `bch_inf_<id>`, `bch_actual`) y fotos en IndexedDB (`bch-terreno`/`fotos`), comprimidas a 1600 px JPEG 0,82.
- Pestañas: Datos (secciones, obligatorios marcados en rojo, botón GPS → UTM WGS84 con huso), Prueba (cronómetro con aviso sonoro/vibración en cada tiempo, alertas de lectura, gráfico SVG), Fotos (8 fotos sugeridas fijas + adicionales), Notas (bitácora, hallazgos, observaciones), Resultado (chequeos, estado, exportación).
- Acceso: **usuario y contraseña por persona** (Firebase Authentication por REST, `app/acceso.js`, compartido con el generador y la página de administración) y **perfil** en Firestore `usuarios/<correo>` = `{rol, nombre}`: `tecnico` (app), `ingeniero` (app + generador), `admin` (todo + `admin/` → `docs/admin/`, `python3 admin/build.py`: perfiles y corrección del correlativo). Sin perfil no se entra. Ingreso y perfil se recuerdan en el dispositivo (`bch_sesion`); sin señal entra con lo guardado; con señal se actualiza el perfil y se renueva el token (usuario desactivado o sin perfil → fuera). Reglas en `proyecto/firestore.rules` (probadas con el emulador). Detalle en `proyecto/FIREBASE.md`.
- N° de informe correlativo `BCH-<año>-<n>` (inicio 2026: 56, `INICIO_NUM`): al crear toma el menor número libre del año desde el contador compartido en Firestore (`proyecto/FIREBASE.md`, proyecto `bombaschile-terreno`); borrar uno libera su número. Al descargar o compartir el .zip el informe queda `cerrado` y ya no se puede borrar (sí corregir y reenviar). La app abre en Mis informes.
- **Envío a la oficina por la nube** (Resultado → Enviar a la oficina): el mismo `.zip` se guarda en Firestore `envios/` en partes de 900 kB; el generador lo lista en "Recibidos desde la app", lo descarga al computador y lo abre; sobre el 70 % de 1 GiB borra los ya descargados (más antiguos primero, hasta el 60 %). Detalle en `proyecto/FIREBASE.md`. El administrador puede borrar informes enviados en Mis informes.
- Exportación: `.zip` (sin compresión, escritor propio) con `datos.json` + `fotos/NN - descripcion.jpg`. Formato `bch-terreno/1`, descrito en `proyecto/FORMATO_DATOS.md`. Ese es el insumo del generador del paso 4.

## Criterios técnicos (aceptados por Bombas Chile)
| Chequeo | Cumple | Observación | No cumple |
| --- | --- | --- | --- |
| Caudal final / requerido | ≥ 98 % | 90–98 % | < 90 % |
| Voltaje promedio vs nominal | ± 5 % | ± 10 % | fuera |
| Desbalance de voltaje (NEMA MG-1) | < 2 % | 2–3 % | ≥ 3 % |
| Desbalance de corriente (Franklin/KSB) | < 5 % | 5–10 % | ≥ 10 % |
| Corriente máx / nominal | ≤ 100 % | ≤ 110 % | > 110 % |
| Relé térmico / ref. (ref = In/√3 si estrella-triángulo; no aplica con VDF) | 95–105 % | 85–115 % | fuera |
| Aislación mínima motor+cable (Franklin AIM; INF = sobre la escala del megger) | ≥ 2 MΩ | 0,5–2 MΩ | < 0,5 MΩ |
| Sumergencia (prof. bomba o largo columna − nivel dinámico) vs mínima del fabricante (`sumer_min`, 5 m si vacío) | ≥ mín. | mín. − 2 m a mín. | < mín. − 2 m |
| Estabilización (rango últimas 3 lecturas) | ≤ 0,30 m | > 0,30 m | – |
| Altura dinámica total / H diseño. ADT = nivel din. + pérdidas en la columna (Hazen-Williams × 1,10 por singularidades, C por material, D = diámetro nominal) + P·10,197 (la presión en la boca ya incluye la impulsión al estanque); sin manómetro: + `z_desc` + pérdidas en la impulsión (`imp_largo`, `imp_diam`, `imp_mat`) | 85–115 % | fuera | – (sin presión ni desnivel: "No medido") |
Estado general: algún "No cumple" → NO CONFORME; faltan obligatorios (incluida la recuperación hasta los 10 min) → INCOMPLETO; alguna "Observación" → CONFORME CON OBSERVACIONES; si no, CONFORME.
La misma lógica está en la hoja Resultados del Excel y en `calcular()` de la app: mantenerlas iguales.

## Marca (manual en `proyecto/Manual de marca Logo BombasChile.pdf`)
- Usar **siempre el logo de la primera página del manual**: símbolo + "Bombas Chile" en azul sobre fondo claro → `proyecto/logo_bch_azul.png` (PNG transparente). Sobre fondos oscuros: `proyecto/logo_bch_claro.png`. Solo el símbolo: `proyecto/simbolo_azul.png`.
- El logo antiguo (cursiva negra con símbolo degradado) ya **no se usa**.
- Reglas completas de marca: `proyecto/MARCA - instrucciones.md`.
- Colores: azul `#003F94`, azul marino `#0C1A48`, crema `#F5F4ED`, blanco.

## Preferencias de Benjamín
- Respuestas y documentos en español, directos, con datos concretos.
- Marcas de equipos en las listas: Franklin Electric, KSB, STAIRS, Grundfos, Pedrollo, Vogt, Caprari, Lowara, WEG.
- Tipos de mufa: "BCH" y "Termocontraíble" son distintas.
- Las fotos sugeridas deben aparecer siempre (recordatorio para el técnico) y no se pueden quitar.
- Planilla Excel: solo celdas amarillas editables; hojas auxiliares ocultas.
- El técnico usa el celular en terreno; la oficina usa notebook.
