"""Genera el informe de puesta en marcha / inspección con el formato tradicional de Bombas Chile
(el mismo de los informes Word: portada con franjas, encabezado Pozo / Cliente, secciones numeradas,
tablas simples, registro fotográfico y planilla de terreno al final), desde el paquete que exporta
la app de terreno (formato bch-terreno/1).

Uso:  python3 informe/generar.py <carpeta o .zip del paquete> [salida.html] [--anterior <paquete del informe anterior del mismo pozo>]
          [--ingeniero "Nombre del ingeniero a cargo, que firma"] [--oficina datos_oficina.json]
      --oficina: datos que completa el ingeniero y no el técnico (sumer_min, curva_q1..5, curva_h1..5, ingeniero, etc.).
                 Ejemplo en informe/oficina_ejemplo.json. Reemplazan a los del paquete.
Luego: node informe/a_pdf.js salida.html salida.pdf
"""
import base64, html, json, math, os, sys, zipfile, datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analisis as AN

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]

TRABAJOS = {
    "Instalación nueva": "la instalación del grupo motobomba sumergible, de las piezas especiales de descarga, canalización eléctrica, tablero y puesta en marcha del sistema",
    "Reemplazo de bomba": "el retiro de la bomba existente, la instalación de la nueva bomba y la puesta en marcha del sistema",
    "Reemplazo de motor": "el retiro del motor existente, la instalación del nuevo motor sumergible y la puesta en marcha del sistema",
    "Reemplazo de bomba y motor": "el retiro del equipo existente, la instalación del nuevo grupo motobomba sumergible y la puesta en marcha del sistema",
    "Mantención": "la mantención del equipo de bombeo y su posterior puesta en marcha",
}


# ---------- utilidades ----------
def esc(x):
    return html.escape("" if x is None else str(x))


def es_inf(s):
    """El megger marca INF: la aislación está sobre la escala del instrumento."""
    return str(s or "").strip().lower() in ("inf", "∞", "infinito")


def num(s):
    if s is None or s == "":
        return None
    if isinstance(s, (int, float)):
        return float(s)
    t = str(s).strip().replace(" ", "")
    if "," in t:
        t = t.replace(".", "").replace(",", ".")
    try:
        return float(t)
    except ValueError:
        return None


def fmt(v, dec=1):
    if v is None:
        return "–"
    s = f"{v:,.{dec}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def fmt_q(v):
    return fmt(v, 0 if v is not None and float(v).is_integer() else 1)


def fecha_larga(iso):
    try:
        d = datetime.date.fromisoformat(iso)
        return f"{d.day:02d} de {MESES[d.month - 1]} de {d.year}"
    except Exception:
        return iso or "–"


def fecha_corta(iso):
    try:
        return datetime.date.fromisoformat(iso).strftime("%d-%m-%Y")
    except Exception:
        return iso or "–"


def b64(path, mime="image/png"):
    with open(path, "rb") as f:
        return f"data:{mime};base64," + base64.b64encode(f.read()).decode()


def sin_par(t):
    """Quita los paréntesis explicativos (ej. "< 5 % (Franklin / KSB)" → "< 5 %")."""
    import re
    return re.sub(r"\s*\([^)]*\)", "", t or "").strip()


def minus(t):
    t = (t or "").strip().rstrip(".")
    return t[:1].lower() + t[1:] if t[1:2].islower() else t


class Paquete:
    def __init__(self, ruta):
        self.zip = zipfile.ZipFile(ruta) if ruta.lower().endswith(".zip") else None
        self.dir = None if self.zip else ruta
        self.j = json.loads(self.leer("datos.json").decode("utf-8"))

    def leer(self, nombre):
        if self.zip:
            return self.zip.read(nombre)
        with open(os.path.join(self.dir, nombre), "rb") as f:
            return f.read()

    def foto(self, nombre):
        try:
            return "data:image/jpeg;base64," + base64.b64encode(self.leer(nombre)).decode()
        except Exception:
            return None


# ---------- gráfico sobrio, mismo estilo de las tablas ----------
def grafico(puntos, titulo_x, ancho=600, alto=210, ref=None):
    pts = [(t, n) for t, n in puntos if n is not None]
    if len(pts) < 2:
        return ""
    ml, mr, mt, mb = 46, 14, 10, 32
    W, H = ancho - ml - mr, alto - mt - mb
    tmax = max(t for t, _ in pts) or 1
    ys = [n for _, n in pts] + ([ref] if ref is not None else [])
    rango = max(ys) - min(ys)
    paso = next((x for x in [0.5, 1, 2, 5, 10, 20, 50] if rango / x <= 7), 100)
    y0 = math.floor(min(ys) / paso) * paso
    y1 = math.ceil(max(ys) / paso) * paso + (paso if max(ys) % paso == 0 else 0)
    X = lambda t: ml + W * t / tmax
    Y = lambda n: mt + H * (n - y0) / (y1 - y0)
    g = [f'<svg viewBox="0 0 {ancho} {alto}" class="graf">']
    v = y0
    while v <= y1:
        g.append(f'<line x1="{ml}" x2="{ml+W}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="#d0d0d0" stroke-width=".5"/><text x="{ml-5}" y="{Y(v)+3.5:.1f}" text-anchor="end">{fmt(v, 0 if paso >= 1 else 1)}</text>')
        v += paso
    g.append(f'<rect x="{ml}" y="{mt}" width="{W}" height="{H}" fill="none" stroke="#000" stroke-width=".6"/>')
    pt = next((p for p in [1, 2, 5, 10, 15, 30, 60, 120, 240] if tmax / p <= 8), 480)
    t = 0
    while t <= tmax:
        g.append(f'<text x="{X(t):.1f}" y="{mt+H+14}" text-anchor="middle">{t}</text>')
        t += pt
    g.append(f'<text x="{ml+W/2}" y="{alto-3}" text-anchor="middle">{esc(titulo_x)}</text>')
    g.append(f'<text x="11" y="{mt+H/2}" text-anchor="middle" transform="rotate(-90 11 {mt+H/2})">Nivel del agua (m)</text>')
    if ref is not None:
        g.append(f'<line x1="{ml}" x2="{ml+W}" y1="{Y(ref):.1f}" y2="{Y(ref):.1f}" stroke="#666" stroke-width=".8" stroke-dasharray="4 3"/><text x="{ml+W-4}" y="{Y(ref)-4:.1f}" text-anchor="end">Nivel estático</text>')
    d = " ".join(f"{'M' if i == 0 else 'L'}{X(t):.1f},{Y(n):.1f}" for i, (t, n) in enumerate(pts))
    g.append(f'<path d="{d}" fill="none" stroke="#003F94" stroke-width="1.6"/>')
    g += [f'<circle cx="{X(t):.1f}" cy="{Y(n):.1f}" r="2.2" fill="#003F94"/>' for t, n in pts]
    g.append("</svg>")
    return "".join(g)


# ---------- armado ----------
def recalcular_sumergencia(D, res):
    """Con la sumergencia mínima del fabricante (dato de oficina) se rehace ese chequeo, que la app calcula con 5 m."""
    smin = num(D.get("sumer_min"))
    if smin is None:
        return
    for c in res.get("chequeos", []):
        if c["indicador"].startswith("Sumergencia"):
            v = c.get("valor")
            c["criterio"] = f"≥ {fmt(smin, 1 if smin % 1 else 0)} m"
            if v is not None:
                c["estado"] = "Cumple" if v >= smin else "Observación" if v >= smin - 2 else "No cumple"
            c["comentario"] = " ".join(x for x in (c.get("comentario") or "").split(". ") if "Sin dato del fabricante" not in x).strip()


def generar(ruta, anterior=None, ingeniero=None, oficina=None):
    P = Paquete(ruta)
    J = P.j
    inf, res = J["informe"], J["resultados"]
    D = inf["datos"]
    if oficina:     # datos de ingeniería que agrega la oficina
        D.update({k: v for k, v in oficina.items() if not k.startswith("_") and v not in (None, "")})
        recalcular_sumergencia(D, res)
    if ingeniero:   # lo define la oficina al generar (el técnico no lo llena)
        D["ingeniero"] = ingeniero
    d = lambda k: (str(D.get(k)).strip() if D.get(k) not in (None, "") else "")
    n = lambda k: num(D.get(k))

    tipo = d("tipo") or "INFORME DE PUESTA EN MARCHA"
    es_insp = "INSPECC" in tipo.upper()
    cliente, pozo = d("cliente") or "–", d("pozo") or "–"
    lugar = d("sector") or d("comuna")
    pozo_lugar = pozo + (f", {d('sector')}" if d("sector") else "") + (f" – {d('comuna')}" if d("comuna") else "")
    ubicacion = ", ".join(x for x in (d("sector"), d("comuna"), d("region")) if x)
    logo = b64(os.path.join(RAIZ, "proyecto", "logo_bch_azul_1200px.png"))

    V = {k: n(k) for k in ("v12", "v23", "v31", "v1n", "v2n", "v3n")}
    I = [n(k) for k in ("i1", "i2", "i3")]
    mmax = n("megger_max")
    prueba_rows = inf.get("prueba", [])
    prueba = [(r["t"], num(r.get("n"))) for r in prueba_rows]
    if prueba and prueba[0][1] is None and n("n_est") is not None:
        prueba[0] = (0, n("n_est"))
    lect = [(t, v) for t, v in prueba if v is not None]
    recup = inf.get("recup", [])
    rec = [(r["t"], num(r.get("n"))) for r in recup if num(r.get("n")) is not None]
    nd, qf = res.get("nivel_dinamico_final"), res.get("caudal_final")
    tfin = lect[-1][0] if lect else None
    chequeos = res.get("chequeos", [])

    h = []
    # ===== PORTADA =====
    utm = ""
    if n("utm_e") and n("utm_n"):
        utm = f'''<div class="c-utm">COORDENADAS UTM WGS '84 {esc(d("huso"))}</div>
<div class="c-utm2"><span>E: {fmt(n("utm_e"),0)}m</span><span>N: {fmt(n("utm_n"),0)}m</span></div>'''
    h.append(f'''<section class="portada">
<svg class="franjas" viewBox="0 0 216 279" preserveAspectRatio="none">
  <polygon points="126,0 216,0 216,126" fill="#DDE3F0"/><polygon points="158,0 216,0 216,81" fill="#003F94"/>
  <polygon points="90,279 0,279 0,153" fill="#DDE3F0"/><polygon points="58,279 0,279 0,198" fill="#003F94"/>
</svg>
<div class="c-cuerpo">
  <img class="c-logo" src="{logo}" alt="Bombas Chile">
  <div class="c-titulo">{esc(tipo.upper())}</div>
  <div class="c-cliente">{esc(cliente)}</div>
  <div class="c-pozo">{esc(pozo_lugar)}</div>
  {utm}
  <div class="c-fecha">{fecha_larga(d("fecha"))}</div>
</div></section>''')

    # ===== 1. OBJETIVO =====
    sec = 1
    ubic = f", ubicado en {esc(lugar)}" if lugar else ""
    if es_insp:
        obj = [f"A solicitud del cliente, se ejecutó la inspección eléctrica del sistema de bombeo del {esc(pozo)}{ubic}.",
               "Los trabajos contemplaron la revisión del tablero eléctrico, protecciones, cables y motor, con el fin de evaluar su estado y entregar las recomendaciones correspondientes."]
    else:
        trab = TRABAJOS.get(d("objetivo"), TRABAJOS["Instalación nueva"])
        q = f" de {fmt_q(n('q_req'))} L/s" if n("q_req") else ""
        obj = [f"A solicitud del cliente, se ejecutó la habilitación del sistema de bombeo del {esc(pozo)}{ubic}.",
               f"Los trabajos contemplaron {trab}. Esta última con el fin de verificar la entrega del caudal de diseño{q} requerido por el cliente."]
    h.append(f'<section class="pag"><h2>{sec}. OBJETIVO DEL PROYECTO</h2>' + "".join(f"<p>{x}</p>" for x in obj))
    sec += 1

    # ===== 2. ANTECEDENTES =====
    partes = []
    if d("b_marca"):
        s = f"El sistema de bombeo está compuesto por una bomba sumergible {esc(d('b_marca'))}" + (f", modelo {esc(d('b_modelo'))}" if d("b_modelo") else "")
        if d("m_marca"):
            s += f", acoplada a un motor {esc(d('m_marca'))}" + (f", modelo {esc(d('m_modelo'))}" if d("m_modelo") else "") + (f", de {esc(d('m_hp'))} HP" if d("m_hp") else "")
        s += "."
        if d("b_q") and d("b_h"):
            s += f" El equipo fue dimensionado para un punto de operación de {esc(d('b_q'))} L/s a {esc(d('b_h'))} m.c.a."
        partes.append(s)
    s2 = []
    if d("col_largo"):
        diam = d("col_diam").replace('"', "")
        mat = esc(d('col_mat').lower() or 'acero')
        prof = f", quedando la bomba a {esc(d('prof_bomba'))} m de profundidad" if d("prof_bomba") else ", que corresponde a la profundidad de instalación de la bomba"
        if d("col_largo2"):
            diam2 = d("col_diam2").replace('"', "")
            tot = fmt((n("col_largo") or 0) + (n("col_largo2") or 0), 1).replace(",0", "")
            s2.append(f"El grupo motobomba se instaló con columna de {mat} en dos tramos: {esc(diam)}\" en {esc(d('col_largo'))} m y luego {esc(diam2)}\" en {esc(d('col_largo2'))} m, "
                      f"con una longitud total de {tot} m{prof}.")
        else:
            s2.append(f"El grupo motobomba se instaló con columna de {mat}" + (f" de {esc(diam)}\"" if diam else "")
                      + f", con una longitud total de {esc(d('col_largo'))} m{prof}.")
    if d("cab_largo"):
        lin = d("cab_lineas")
        sec_txt = f"con sección de {esc(d('cab_seccion'))}" if not d("cab_seccion2") or d("cab_seccion2") == d("cab_seccion") else \
            f"una línea de {esc(d('cab_seccion'))} y la otra de {esc(d('cab_seccion2'))}"
        tipo_c = f" tipo {esc(d('cab_tipo'))}" if d("cab_tipo") else ""
        s2.append(f"El cable de fuerza{tipo_c} se dispuso en {'una línea' if lin in ('', '1') else esc(lin) + ' líneas'} de {esc(d('cab_largo'))} m de longitud, {sec_txt}"
                  + (f" y mufa {esc(d('mufa'))}" if d("mufa") else "") + ".")
    if s2:
        partes.append(" ".join(s2))
    arr = d("arranque")
    if arr == "Variador de frecuencia" or d("vdf"):
        partes.append(f"En cuanto a los equipos de control, el sistema cuenta con un variador de frecuencia {esc(d('vdf'))}".rstrip() + (f", operando a {esc(d('hz'))} Hz" if d("hz") else "") + ".")
    elif arr:
        s3 = f"El tablero eléctrico cuenta con partida {esc(arr.lower())}" + (f", interruptor automático de {esc(d('int_aut'))} A" if d("int_aut") else "")
        s3 += f" y relé térmico regulado en {esc(d('rele_t'))} A" if d("rele_t") else ""
        partes.append(s3 + ".")
    h.append(f'<h2>{sec}. ANTECEDENTES DEL EQUIPO</h2>' + "".join(f"<p>{x}</p>" for x in partes))
    sec += 1

    # ===== 3. BITÁCORA =====
    por_fecha = {}
    for b in inf.get("bitacora") or []:
        if (b.get("a") or "").strip():
            por_fecha.setdefault(b.get("f") or "", []).append(b["a"].strip().rstrip("."))
    parr = []
    for f, acts in por_fecha.items():
        cuerpo = ". ".join([minus(acts[0])] + [a[:1].upper() + a[1:] for a in acts[1:]])
        parr.append(f"El {fecha_larga(f)}, {esc(cuerpo)}.")
    h.append(f'<h2>{sec}. BITÁCORA DE TRABAJOS</h2>' + ("".join(f"<p>{x}</p>" for x in parr) or '<p class="pend">[Completar bitácora de trabajos]</p>'))
    sec += 1

    # ===== 4. PUESTA EN MARCHA / MEDICIONES =====
    def ais(k):
        if es_inf(D.get(k)):
            return "∞"
        v = n(k)
        if v is None:
            return "–"
        return "∞" if (mmax and v >= mmax) else f"{fmt(v, 2 if v < 10 else 0)} MΩ"

    def tri(filas):
        return '<table class="tri">' + "".join("<tr>" + "".join(f"<td><span>{a}:</span>{b}</td>" for a, b in fila) + "</tr>" for fila in filas) + "</table>"

    vv = lambda k: f"{fmt(V[k],1)} V" if V[k] is not None else "–"
    ii = lambda x: f"{fmt(x,1)} A" if x is not None else "–"
    if es_insp:
        titulo4, intro = "MEDICIONES ELÉCTRICAS", "En la inspección se registraron los siguientes parámetros eléctricos:"
    else:
        titulo4 = "PUESTA EN MARCHA"
        intro = f"La puesta en marcha se efectuó el {fecha_larga(d('fecha'))}" + (f" a las {esc(d('hora'))} h" if d("hora") else "") + ", registrándose los siguientes parámetros eléctricos:"
    meg = f" (megger a {esc(d('megger_v'))} V)" if d("megger_v") else ""
    h.append(f'''<h2 class="salto">{sec}. {titulo4}</h2><p>{intro}</p>
<div class="bloque"><div class="rot">Tensiones:</div>{tri([[("L1-L2", vv("v12")), ("L2-L3", vv("v23")), ("L3-L1", vv("v31"))], [("L1-N", vv("v1n")), ("L2-N", vv("v2n")), ("L3-N", vv("v3n"))]])}</div>
<div class="bloque"><div class="rot">Resistencia de aislamiento{meg}:</div>{tri([[("L1-L2", ais("a12")), ("L2-L3", ais("a23")), ("L3-L1", ais("a31"))], [("L1-Tierra", ais("a1t")), ("L2-Tierra", ais("a2t")), ("L3-Tierra", ais("a3t"))]])}</div>
<div class="bloque"><div class="rot">Corrientes:</div>{tri([[("L1", ii(I[0])), ("L2", ii(I[1])), ("L3", ii(I[2]))]])}</div>''')

    if len(lect) < 2:
        ne = num(d("n_est"))
        t_ = (f"El equipo quedó operando con un caudal de {fmt_q(qf)} L/s. " if qf else "") + \
             (f"El nivel estático inicial fue de {fmt(ne,2)} m. " if ne is not None else "") + \
             '<span class="pend">[No se registró el nivel dinámico durante la prueba de bombeo.]</span>'
        h.append(f"<p>{t_}</p>")
    if len(lect) >= 2:
        qtxt = f"Operando a un caudal de {fmt_q(qf)} L/s, se" if qf else "Durante la prueba de bombeo se"
        filas = "".join(f"<tr><td>{t}</td><td>{fmt(v,2)}</td></tr>" for t, v in lect)
        h.append(f'''<div class="junto"><p class="antes-tabla">{qtxt} registró la siguiente evolución del nivel dinámico del pozo:</p>
<table class="niv"><thead><tr><th>Tiempo (min)</th><th>Nivel del agua (m)</th></tr></thead><tbody>{filas}</tbody></table></div>''')
        A0 = AN.calcular(d, n, res, chequeos)
        if A0["abat"] is not None:
            t_ = f"El nivel bajó desde {fmt(A0['n_est'],2)} m hasta {fmt(nd,2)} m, con un abatimiento de {fmt(A0['abat'],2)} m"
            t_ += f", lo que da un caudal específico de {fmt(A0['qesp'],2)} L/s por metro de abatimiento." if A0["qesp"] else "."
            h.append(f"<p>{t_}</p>")
    if len(rec) > 1:
        filas = "".join(f"<tr><td>{t}</td><td>{fmt(v,2)}</td></tr>" for t, v in rec)
        h.append(f'''<div class="junto"><p class="antes-tabla">Detenido el equipo, se registró la siguiente recuperación del nivel del pozo:</p>
<table class="niv"><thead><tr><th>Tiempo (min)</th><th>Nivel del agua (m)</th></tr></thead><tbody>{filas}</tbody></table></div>''')

    A = AN.calcular(d, n, res, chequeos)
    ngraf = 0
    # con menos de 3 lecturas de nivel el gráfico sugeriría una curva que no se midió
    gr = AN.grafico_niveles(prueba, rec, A["n_est"], A["pb"]) if (len(lect) >= 3 or len(rec) >= 3) else ""
    if gr:
        ngraf += 1
        h.append(f'<div class="fig-graf">{gr}<div class="leyenda"><b>Gráfico {ngraf}.</b> Nivel del agua durante la prueba de bombeo y la recuperación posterior.</div></div>')
    sec += 1

    # ===== ANÁLISIS DEL SISTEMA (v1.1) =====
    h.append(f'<h2 class="salto">{sec}. ANÁLISIS DEL SISTEMA</h2>')
    sub = 0
    # esquema del pozo
    sub += 1
    ngraf += 1
    sumer = (A["pb"] - A["nd"]) if (A["pb"] is not None and A["nd"] is not None) else None
    txt = []
    if sumer is not None:
        txt.append(f"Con el equipo operando, la bomba queda {fmt(sumer,1)} m bajo el nivel dinámico" + (f", sobre la sumergencia mínima de {fmt(A['sumer_min'],1)} m indicada por el fabricante." if A["sumer_min"] else "."))
    if A["prof_pozo"] and A["pb"] is not None:
        txt.append(f"La bomba está instalada a {fmt(A['pb'],1)} m, quedando {fmt(A['prof_pozo']-A['pb'],1)} m sobre el fondo del pozo.")
    if A["diam_pozo"] or A["col_diam"]:
        partes = ([f"el pozo tiene un diámetro de {A['diam_pozo']}″"] if A["diam_pozo"] else []) + ([f"la bomba está montada con columna de {A['col_diam']}″"] if A["col_diam"] else [])
        t = " y ".join(partes) + "."
        txt.append(t[0].upper() + t[1:])
    h.append(f'''<h3>{sec}.{sub} Esquema del pozo</h3>
<div class="esq"><div class="fig-graf">{AN.esquema_pozo(A)}<div class="leyenda"><b>Gráfico {ngraf}.</b> Esquema del pozo en operación (a escala).</div></div><div>{"".join(f"<p>{x}</p>" for x in txt)}</div></div>''')
    # curva de la bomba
    sub += 1
    h.append(f'<h3>{sec}.{sub} Punto de operación de la bomba</h3>')
    # altura dinámica total: desglose
    if A["hdin"] is not None:
        mat = lambda k: (" " + (d(k) if d(k).isupper() else d(k).lower())) if d(k) else ""
        dia = lambda k: d(k).replace('"', "″")
        filas_h = [("Nivel dinámico", A["nd"], "con la bomba operando")]
        if A["modo_h"] == "presion":
            filas_h.append(("Presión en la boca del pozo", A["p"] * 10.197, f"{fmt(A['p'],1)} bar; ya incluye la impulsión hasta el estanque"))
        if A["hf_col"] is not None:
            tramo2 = f" y {fmt(n('col_largo2'),0)} m de {dia('col_diam2')}" if (n("col_largo2") and d("col_diam2")) else ""
            filas_h.append(("Pérdidas de carga en la columna", A["hf_col"], f"{fmt(n('col_largo') or A['pb'],0)} m de {dia('col_diam')}{tramo2}{mat('col_mat')} + 10 % por codos y válvulas"))
        else:
            filas_h.append(("Pérdidas de carga en la columna", None, "falta diámetro o largo de la columna"))
        if A["modo_h"] == "desnivel":
            filas_h.append(("Desnivel hasta la descarga", A["z"], "altura del tranque o estanque sobre la boca del pozo"))
            filas_h.append(("Pérdidas de carga en la impulsión", A["hf_imp"], f"{fmt(n('imp_largo'),0)} m de {dia('imp_diam')}{mat('imp_mat')} + 10 % por codos y válvulas" if A["hf_imp"] is not None else "falta largo o diámetro de la impulsión"))
        tr_h = "".join(f'<tr><td class="izq">{a}</td><td>{fmt(b,1) + " m" if b is not None else "–"}</td><td class="izq">{c}</td></tr>' for a, b, c in filas_h)
        tr_h += f'<tr><td class="izq"><b>Altura dinámica total</b></td><td><b>{fmt(A["hdin"],1)} m</b></td><td class="izq">diseño: {fmt(n("b_h"),1)} m</td></tr>' if n("b_h") else f'<tr><td class="izq"><b>Altura dinámica total</b></td><td><b>{fmt(A["hdin"],1)} m</b></td><td></td></tr>'
        h.append(f'''<div class="junto"><p class="antes-tabla">La altura dinámica total que entrega la bomba se estimó como sigue; las pérdidas de carga se calcularon con Hazen-Williams:</p>
<table class="niv verif"><colgroup><col style="width:31%"><col style="width:11%"><col></colgroup><tr><th>Componente</th><th>Valor</th><th>Comentario</th></tr>{tr_h}</table></div>''')
    else:
        h.append('<p class="pend">[Sin presión de descarga ni desnivel hasta la descarga no se puede estimar la altura dinámica total.]</p>')
    gcur, fh = AN.grafico_curva(A["curva"], A["qf"], A["hdin"], n("b_q"), n("b_h"))
    if gcur:
        ngraf += 1
        t_ = ""
        if A["qf"] and A["hdin"]:
            hc = fh(A["qf"])
            t_ = (f"Con {fmt(A['qf'],1)} L/s y {fmt(A['hdin'],1)} m de altura dinámica total, el punto de operación queda "
                  f"{'sobre' if A['hdin'] >= hc else 'bajo'} la curva del fabricante, que para ese caudal indica {fmt(hc,1)} m "
                  f"({fmt(abs(A['hdin']/hc-1)*100,0)} % de diferencia).")
        h.append(f'<p>{t_}</p><div class="fig-graf">{gcur}<div class="leyenda"><b>Gráfico {ngraf}.</b> Curva caudal-altura del fabricante con el punto de diseño y el punto de operación medido.</div></div>')
    else:
        h.append('<p class="pend">[No se ingresó la curva del fabricante (mínimo 3 puntos caudal-altura), por lo que no se grafica el punto de operación.]</p>')
    # mediciones por fase
    sub += 1
    gv = AN.barras_fase("Voltaje entre fases (V)", ["L1-L2", "L2-L3", "L3-L1"], A["V"], n("m_v"), "V")
    gi = AN.barras_fase("Corriente por fase (A)", ["L1", "L2", "L3"], A["I"], n("m_in"), "A")
    if gv or gi:
        ngraf += 1
        h.append(f'''<h3>{sec}.{sub} Mediciones por fase</h3>
<div class="fig-graf"><div class="dos-g">{gv}{gi}</div><div class="leyenda"><b>Gráfico {ngraf}.</b> Voltajes y corrientes medidos por fase, comparados con los valores nominales del motor.</div></div>''')
    # potencia, eficiencia y consumo
    sub += 1
    filas = [
        ("Potencia eléctrica absorbida", f"{fmt(A['pel'],1)} kW" if A["pel"] else "–", "medida con analizador" if A["pel_medida"] else ("√3 · V · I · cos φ" if A["pel"] else "falta factor de potencia")),
        ("Potencia hidráulica entregada", f"{fmt(A['phid'],1)} kW" if A["phid"] else "–", "ρ · g · Q · H" if A["phid"] else "falta presión de descarga"),
        ("Eficiencia del conjunto motobomba", f"{fmt(A['efic']*100,0)} %" if A["efic"] else "–", AN.nota_eficiencia(A["efic"])),
        ("Carga del motor (corriente / nominal)", f"{fmt(A['carga']*100,0)} %" if A["carga"] else "–", ("sobre la corriente nominal" if A["carga"] and A["carga"] > 1 else "dentro de la corriente nominal") if A["carga"] else ""),
        ("Energía por m³ bombeado", f"{fmt(A['kwh_m3'],3)} kWh/m³" if A["kwh_m3"] else "–", ""),
        ("Consumo mensual estimado", f"{fmt(A['kwh_mes'],0)} kWh" if A["kwh_mes"] else "–", f"{fmt(A['horas'],0)} h/día, 30 días" if A["kwh_mes"] else "falta horas de operación"),
        ("Costo mensual estimado", f"$ {fmt(A['costo'],0)}" if A["costo"] else "–", f"tarifa $ {esc(d('tarifa'))}/kWh" if A["costo"] else "falta tarifa eléctrica"),
    ]
    h.append(f'''<div class="junto"><h3>{sec}.{sub} Potencia, eficiencia y consumo</h3>
<table class="niv verif"><thead><tr><th>Indicador</th><th>Valor</th><th>Comentario</th></tr></thead><tbody>{"".join(f'<tr><td class="izq">{a}</td><td>{b}</td><td class="izq">{c}</td></tr>' for a, b, c in filas)}</tbody></table></div>''')
    # parámetros verificados
    if chequeos:
        sub += 1
        filas = "".join(f'<tr><td class="izq">{esc(sin_par(c["indicador"]))}</td><td>{esc(c["texto"])}</td><td>{esc(sin_par(c["criterio"]))}</td><td>{esc(c["estado"])}</td></tr>' for c in chequeos)
        h.append(f'''<div class="junto"><h3>{sec}.{sub} Parámetros verificados</h3>
<table class="niv verif"><thead><tr><th>Parámetro</th><th>Valor</th><th>Criterio</th><th>Resultado</th></tr></thead><tbody>{filas}</tbody></table></div>''')
    sec += 1

    # ===== HISTORIAL DEL POZO (v1.1) =====
    if anterior:
        h.append(historial(sec, anterior, d, n, res, A, D))
        sec += 1

    # ===== HALLAZGOS (inspección) =====
    hall = [x for x in (inf.get("hallazgos") or []) if (x.get("h") or "").strip()]
    if es_insp or hall:
        filas = "".join(f'<tr><td class="izq">{esc(x.get("h"))}</td><td>{esc(x.get("p"))}</td><td class="izq">{esc(x.get("a"))}</td></tr>' for x in hall) or '<tr><td colspan="3">Sin hallazgos.</td></tr>'
        h.append(f'<h2>{sec}. HALLAZGOS</h2><table class="niv verif"><thead><tr><th>Hallazgo</th><th>Prioridad</th><th>Acción recomendada</th></tr></thead><tbody>{filas}</tbody></table>')
        sec += 1

    # ===== CONCLUSIÓN =====
    concl = []
    if not es_insp:
        s = "Los resultados de la puesta en marcha permiten verificar el cumplimiento del objetivo del proyecto"
        qr = n("q_req")
        if qf and qr:
            s += f": el sistema entrega el caudal requerido de {fmt_q(qr)} L/s" if qf >= 0.98 * qr else f": el sistema entrega {fmt_q(qf)} L/s, frente a los {fmt_q(qr)} L/s requeridos"
        if nd is not None and tfin:
            s += f" y el nivel dinámico se estabiliza a los {fmt(nd,2)} metros a los {tfin} minutos de operación"
        concl.append(s + ".")
    for c in chequeos:
        if c["estado"] in ("Observación", "No cumple") and c.get("comentario"):
            concl.append(f"Respecto del {esc(minus(sin_par(c['indicador'])))}, que alcanzó un {esc(c['texto'])}, con un criterio de {esc(sin_par(c['criterio']))}, se recomienda {esc(minus(c['comentario']))}.")
    if d("obs"):
        concl.append(esc(d("obs")))
    concl.append("<b>Próxima mantención:</b> " + esc(AN.mantencion(chequeos, A, d)))
    h.append(f'<div class="junto"><h2>{sec}. CONCLUSIÓN</h2>' + "".join(f"<p>{x}</p>" for x in concl) +
             f'<div class="firma"><div class="linea"></div>{esc(d("ingeniero")) or '<span class="pend">[Ingeniero a cargo]</span>'}<br>Departamento de Ingeniería<br>Bombas Chile SpA</div></div></section>')
    sec += 1

    # ===== ANEXO FOTOS =====
    fotos = [(f, P.foto(f["archivo"])) for f in J.get("fotos", []) if f.get("archivo")]
    fotos = [(f, s) for f, s in fotos if s]
    if fotos:
        celdas = [f'<td><img src="{s}" alt=""><div class="leyenda"><b>Figura {i}.</b> {esc(f["descripcion"])}</div></td>' for i, (f, s) in enumerate(fotos, 1)]
        if len(celdas) % 2:
            celdas.append("<td></td>")
        filas = ["<tr>" + celdas[i] + celdas[i + 1] + "</tr>" for i in range(0, len(celdas), 2)]
        h.append(f'<section class="pag"><h2>{sec}. ANEXO: REGISTRO FOTOGRÁFICO</h2><table class="fotos">{"".join(filas)}</table></section>')

    # ===== PLANILLA DE TERRENO =====
    hoja = planilla(d, prueba_rows, recup, logo, tipo, qf)

    css = open(os.path.join(AQUI, "informe.css"), encoding="utf-8").read()
    meta = json.dumps({"pozo": pozo, "ubicacion": ubicacion, "cliente": cliente, "logo": logo}, ensure_ascii=False)
    return f'''<!doctype html><html lang="es-CL"><head><meta charset="utf-8"><title>{esc(tipo.title())} – {esc(cliente)} – {esc(pozo)}</title>
<style>{css}</style></head><body><script type="application/json" id="meta">{meta}</script>{"".join(h)}<template id="hoja">{hoja}</template></body></html>'''


def historial(sec, ruta_ant, d, n, res, A, D):
    """Compara con el informe anterior del mismo pozo (otro paquete .zip o carpeta de la app)."""
    Jp = Paquete(ruta_ant).j
    Dp, Rp = Jp["informe"]["datos"], Jp["resultados"]
    dp = lambda k: (str(Dp.get(k)).strip() if Dp.get(k) not in (None, "") else "")
    np_ = lambda k: num(Dp.get(k))
    Ap = AN.calcular(dp, np_, Rp, Rp.get("chequeos", []))
    def amin(nn, raw):   # INF = sobre la escala: se toma la escala del megger de ese informe
        xs = [nn("megger_max") if es_inf(raw.get(k)) else nn(k) for k in ("a12", "a23", "a31", "a1t", "a2t", "a3t")]
        xs = [x for x in xs if x is not None]
        return min(xs) if xs else None
    def desb(I):
        if any(x is None for x in I): return None
        m = sum(I) / 3
        return max(abs(x - m) for x in I) / m
    filas = [
        ("Nivel estático (m)", Ap["n_est"], A["n_est"], 2, "m"),
        ("Nivel dinámico (m)", Ap["nd"], A["nd"], 2, "m"),
        ("Caudal (L/s)", Ap["qf"], A["qf"], 1, "L/s"),
        ("Caudal específico (L/s/m)", Ap["qesp"], A["qesp"], 2, "%"),
        ("Corriente promedio (A)", Ap["iavg"], A["iavg"], 1, "%"),
        ("Desbalance de corriente (%)", (desb(Ap["I"]) or 0) * 100 if desb(Ap["I"]) is not None else None, (desb(A["I"]) or 0) * 100 if desb(A["I"]) is not None else None, 1, "pp"),
        ("Aislación mínima (MΩ)", amin(np_, Dp), amin(n, D), 0, "%"),
    ]
    def var(a, b, modo):
        if a is None or b is None: return "–"
        if modo in ("m", "L/s", "pp"):
            dlt = b - a
            return ("+" if dlt >= 0 else "−") + fmt(abs(dlt), 2 if modo == "m" else 1) + (" m" if modo == "m" else " L/s" if modo == "L/s" else " pp")
        if a == 0: return "–"
        dlt = (b / a - 1) * 100
        return ("+" if dlt >= 0 else "−") + fmt(abs(dlt), 0) + " %"
    tr = "".join(f'<tr><td class="izq">{nom}</td><td>{fmt(a, dec)}</td><td>{fmt(b, dec)}</td><td>{var(a, b, modo)}</td></tr>' for nom, a, b, dec, modo in filas)
    coment = []
    if Ap["n_est"] is not None and A["n_est"] is not None and abs(A["n_est"] - Ap["n_est"]) >= 0.5:
        coment.append(f"El nivel estático {'bajó' if A['n_est'] > Ap['n_est'] else 'subió'} {fmt(abs(A['n_est']-Ap['n_est']),2)} m respecto de la medición anterior.")
    if Ap["qesp"] and A["qesp"] and A["qesp"] < Ap["qesp"] * 0.9:
        coment.append(f"El caudal específico disminuyó {fmt((1-A['qesp']/Ap['qesp'])*100,0)} %, lo que puede indicar colmatación del pozo o desgaste de la bomba.")
    a0, a1 = amin(np_, Dp), amin(n, D)
    if a0 and a1 and a1 < a0 * 0.5:
        coment.append("La aislación bajó a menos de la mitad del valor anterior; se recomienda seguimiento cercano.")
    if not coment:
        coment.append("No se observan cambios relevantes respecto de la medición anterior.")
    return (f'<div class="junto"><h2>{sec}. HISTORIAL DEL POZO</h2><p>Comparación con el informe anterior del mismo pozo, de fecha {fecha_larga(dp("fecha"))}:</p>'
            f'<table class="niv verif"><thead><tr><th>Parámetro</th><th>Anterior ({fecha_corta(dp("fecha"))})</th><th>Actual ({fecha_corta(d("fecha"))})</th><th>Variación</th></tr></thead><tbody>{tr}</tbody></table>'
            + "".join(f"<p>{c}</p>" for c in coment) + "</div>")


def planilla(d, prueba_rows, recup, logo, tipo, qf):
    """Hoja de datos de terreno con el mismo formato de la planilla Excel original (última página, sin encabezado ni pie)."""
    v = lambda k, u="": (f"{esc(d(k))} {u}".strip() if d(k) else "")
    _pb = num(d("prof_bomba")) if num(d("prof_bomba")) is not None else ((num(d("col_largo")) or 0) + (num(d("col_largo2")) or 0) if num(d("col_largo")) is not None else None)
    prof_b = f"{fmt(_pb, 1).replace(',0', '')} m" if _pb is not None else ""
    hora = esc(d("hora"))
    L = lambda t: f'<td class="l">{t}</td>'
    V = lambda t, c=1: f'<td class="v" colspan="{c}">{t}</td>' if c > 1 else f'<td class="v">{t}</td>'
    sup = [
        f'<tr><td class="l" colspan="2">Propietario :</td>{V(esc(d("cliente")), 3)}<td class="l">Fecha :</td>{V(fecha_corta(d("fecha")) if d("fecha") else "")}</tr>',
        f'<tr><td class="l" colspan="2">Ubicación :</td>{V(esc(", ".join(x for x in [d("sector"), d("comuna"), d("region")] if x)), 3)}<td class="l">N° informe :</td>{V(v("n_informe"))}</tr>',
        f'<tr><td class="l chico" colspan="2">Personal Responsable :</td>{V(esc(" - ".join(x for x in [d("tecnico1"), d("tecnico2")] if x)), 3)}<td class="l">Ingeniero :</td>{V(v("ingeniero"))}</tr>',
        f'<tr><td class="l b" colspan="2">Bomba Sumergible</td>{V(v("b_marca"))}{L("Modelo")}{V(v("b_modelo"))}{L("N° serie")}{V(v("b_serie"))}</tr>',
        f'<tr><td class="l" colspan="2">Nº Etapas</td>{V(v("b_etapas"))}{L("Q óptimo (l/seg)")}{V(v("b_q"))}{L("H ópt. (mts)")}{V(v("b_h"))}</tr>',
        f'<tr><td class="l" colspan="2">Diámetro Columna</td>{V(esc(" / ".join(x for x in (d("col_diam"), d("col_diam2") if d("col_largo2") else "") if x)))}{L("Largo Columna")}{V(esc(" + ".join(x for x in (d("col_largo"), d("col_largo2")) if x) + " m") if d("col_largo") else "")}{L("Prof. bomba")}{V(prof_b)}</tr>',
        f'<tr><td class="l b" colspan="2">Motor Marca</td>{V(v("m_marca"))}{L("Modelo")}{V(v("m_modelo"))}{L("N° serie")}{V(v("m_serie"))}</tr>',
        f'<tr><td class="l" colspan="2">Hp</td>{V(v("m_hp"))}{L("Kw")}{V(v("m_kw"))}{L("R.P.M.")}{V(v("m_rpm"))}</tr>',
        f'<tr><td class="l" colspan="2">Tensión (Volt)</td>{V(v("m_v"))}{L("Corriente Nominal (A)")}{V(v("m_in"))}{L("Arranque")}{V(v("arranque"))}</tr>',
        f'<tr><td class="l" colspan="2">Cables</td>{V((v("cab_lineas") + "x" + v("cab_largo","m")) if d("cab_largo") else "")}{L("Sección cables")}{V(esc(" / ".join(x for x in (d("cab_seccion"), d("cab_seccion2")) if x) + (" " + d("cab_tipo") if d("cab_tipo") else "")))}{L("Tipo Mufa")}{V(v("mufa"))}</tr>',
        f'<tr class="t"><td class="b">Parámetros</td>{L("Voltaje L1-L2")}{V(v("v12","V"))}{L("L2-L3")}{V(v("v23","V"))}{L("L3-L1")}{V(v("v31","V"))}</tr>',
        f'<tr><td class="b">Eléctricos</td>{L("L1-N")}{V(v("v1n","V"))}{L("L2-N")}{V(v("v2n","V"))}{L("L3-N")}{V(v("v3n","V"))}</tr>',
        f'<tr><td></td>{L("Amperaje L1")}{V(v("i1","A"))}{L("L2")}{V(v("i2","A"))}{L("L3")}{V(v("i3","A"))}</tr>',
        f'<tr><td></td>{L("Aislación L1-L2")}{V(v("a12"))}{L("L2-L3")}{V(v("a23"))}{L("L3-L1")}{V(v("a31"))}</tr>',
        f'<tr><td></td>{L("L1-T")}{V(v("a1t"))}{L("L2-T")}{V(v("a2t"))}{L("L3-T")}{V(v("a3t"))}</tr>',
        f'<tr class="t"><td class="b" colspan="2">Tablero Eléctrico</td><td></td>{L("Relé Asimetría")}{V(v("rele_asim","%"))}{L("Variador")}{V(v("vdf"))}</tr>',
        f'<tr><td class="l" colspan="2">Regul. Relé Térmico:</td>{V(v("rele_t","A"))}{L("Int. Automático")}{V(v("int_aut","A"))}{L("Temporizador")}{V(v("temporizador","s"))}</tr>',
        f'<tr class="t"><td class="b izq" colspan="7">Prueba de Bombeo</td></tr>',
        f'<tr><td class="izq" colspan="2">Profundidad del pozo :</td>{V(v("prof_pozo","m"))}<td></td>{L("Nivel estático inicial :")}{V(v("n_est","m"), 2)}</tr>',
        f'<tr><td class="izq" colspan="2">Diámetro del pozo :</td>{V(v("diam_pozo"))}<td></td>{L("Constructor :")}{V(v("constructor"), 2)}</tr>',
        f'<tr><td class="izq" colspan="2">Aforador :</td>{V(esc((d("aforo") + " " + d("aforo_diam")).strip()), 2)}{L("Sumergencia mín. :")}{V(v("sumer_min","m"), 2)}</tr>',
        f'<tr><td class="izq chico" colspan="2">Coordenadas UTM WGS \'84 ({esc(d("huso"))})</td>{L("Este :")}{V(v("utm_e"))}{L("Norte :")}{V(v("utm_n"), 2)}</tr>',
    ]
    pr = list(prueba_rows)
    izq, der = pr[:27], pr[27:]
    rec = list(recup)
    filas = []
    for k in range(max(27, len(rec))):
        a = izq[k] if k < len(izq) else None
        b = der[k] if k < len(der) else None
        r = rec[k] if k < len(rec) else None
        fh = fecha_corta(d("fecha")) if k == 0 and d("fecha") else (hora if k == 1 else "")
        cel = lambda x, key: ((esc(x.get(key)) or (esc(d("n_est")) if (x is a and x["t"] == 0 and key == "n") else "") or "-") if x else "")
        filas.append(f'<tr><td class="v c">{fh}</td><td class="n">{a["t"] if a else ""}</td><td class="v c">{cel(a,"n")}</td>'
                     f'<td class="n">{b["t"] if b else ""}</td><td class="c">{cel(b,"n")}</td>'
                     f'<td class="n">{r["t"] if r else ""}</td><td class="v c">{cel(r,"n")}</td></tr>')
    q = esc(fmt_q(qf)) + " L/s" if qf else "-"
    return f'''<div class="hoja">
<div class="h-cab"><div class="h-izq"><img src="{logo}" alt="Bombas Chile"><div>VENTA Y SERVICIO DE BOMBAS<br>DE POZO PROFUNDO<br>MONTAJES - ASESORÍAS</div></div>
<div class="h-der"><div class="h-tit">{esc(tipo.upper())}</div><div class="h-pozo">{esc(d("pozo"))}</div></div></div>
<table class="hs">{"".join(sup)}</table>
<table class="hp"><colgroup><col style="width:16%"><col style="width:14%"><col style="width:14%"><col style="width:14%"><col style="width:14%"><col style="width:14%"><col style="width:14%"></colgroup>
<tr class="t"><td></td><td class="b izq">Caudal:</td><td class="v c">{q}</td><td class="b izq">Caudal:</td><td class="v c">-</td><td class="b c" colspan="2">Recuperación</td></tr>
<tr><td class="b c">Fecha</td><td class="c peq">Tiempo</td><td class="c peq">Nivel</td><td class="c peq">Tiempo</td><td class="c peq">Nivel</td><td class="c peq">Tiempo</td><td class="c peq">Nivel</td></tr>
<tr class="u"><td class="b c">Hora</td><td class="c peq">Minutos</td><td class="c peq">Agua</td><td class="c peq">Minutos</td><td class="c peq">Agua</td><td class="c peq">Minutos</td><td class="c peq">Agua</td></tr>
{"".join(filas)}</table>
<table class="ho"><tr><td class="b" style="width:18%">Observaciones:</td><td class="v">{esc(d("obs"))}</td></tr><tr><td colspan="2" class="firmab">Bombas Chile</td></tr></table>
</div>'''


if __name__ == "__main__":
    args = sys.argv[1:]
    ant = None
    if "--anterior" in args:
        i = args.index("--anterior"); ant = args[i + 1]; del args[i:i + 2]
    ing = None
    if "--ingeniero" in args:
        i = args.index("--ingeniero"); ing = args[i + 1]; del args[i:i + 2]
    ofi = None
    if "--oficina" in args:
        i = args.index("--oficina"); ofi = json.load(open(args[i + 1], encoding="utf-8")); del args[i:i + 2]
    if not args:
        sys.exit(__doc__)
    salida = args[1] if len(args) > 1 else "informe.html"
    with open(salida, "w", encoding="utf-8") as f:
        f.write(generar(args[0], ant, ing, ofi))
    print("Listo:", salida)
