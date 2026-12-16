import sys, datetime
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.formatting.rule import FormulaRule
from openpyxl.drawing.image import Image as XLImage
from openpyxl.chart import ScatterChart, Reference, Series
from openpyxl.comments import Comment

OUT = sys.argv[1]
EXAMPLE = len(sys.argv) > 2 and sys.argv[2] == "ejemplo"
import os
LOGO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "proyecto", "logo_horizontal.png")

AZUL = "003F94"
F = "Arial"
f_norm = Font(name=F, size=10)
f_bold = Font(name=F, size=10, bold=True)
f_head = Font(name=F, size=11, bold=True, color="FFFFFF")
f_input = Font(name=F, size=10, color="0000FF")
f_small = Font(name=F, size=9, italic=True, color="666666")
f_title = Font(name=F, size=14, bold=True, color=AZUL)
fill_head = PatternFill("solid", fgColor=AZUL)
fill_input = PatternFill("solid", fgColor="FFF2CC")
fill_calc = PatternFill("solid", fgColor="EDEDED")
fill_sub = PatternFill("solid", fgColor="DCE3F5")
thin = Side(style="thin", color="BFBFBF")
box = Border(left=thin, right=thin, top=thin, bottom=thin)
wrap = Alignment(wrap_text=True, vertical="center")

wb = Workbook()

def name(n, ref):
    wb.defined_names[n] = DefinedName(n, attr_text=ref)

# ---------------- Listas ----------------
L = wb.active
L.title = "Listas"
listas = {
    "lst_tipo": ["INFORME DE PUESTA EN MARCHA", "INFORME DE INSPECCIÓN"],
    "lst_objetivo": ["Instalación nueva", "Reemplazo de motor", "Reemplazo de bomba", "Reemplazo de motobomba",
                     "Mantención", "Inspección eléctrica", "Inspección general", "Prueba de bombeo", "Otro"],
    "lst_region": ["Arica y Parinacota", "Tarapacá", "Antofagasta", "Atacama", "Coquimbo", "Valparaíso",
                   "Metropolitana", "O'Higgins", "Maule", "Ñuble", "Biobío", "La Araucanía", "Los Ríos",
                   "Los Lagos", "Aysén", "Magallanes"],
    "lst_huso": ["19H", "19J", "19K", "18H", "18G", "19G", "18F", "19F"],
    "lst_marca": ["Franklin Electric", "KSB", "STAIRS", "Grundfos", "Pedrollo", "Vogt", "Caprari", "Lowara", "WEG", "Otra"],
    "lst_pulg": ['2"', '2 1/2"', '3"', '4"', '5"', '6"', '8"', '10"', '12"', '14"', '16"'],
    "lst_matcol": ["Acero galvanizado", "Acero negro", "PVC", "HDPE", "Manguera flexible", "Acero inoxidable"],
    "lst_tension": [220, 380, 400, 440, 660],
    "lst_arranque": ["Directo", "Estrella-Triángulo", "Partidor suave", "Variador de frecuencia"],
    "lst_seccion": ["3x2,5 mm²", "3x4 mm²", "3x6 mm²", "3x10 mm²", "3x16 mm²", "3x25 mm²", "3x35 mm²",
                    "3x50 mm²", "3x70 mm²", "3x95 mm²", "3x120 mm²", "3x14 AWG", "3x12 AWG", "3x10 AWG",
                    "3x8 AWG", "3x6 AWG", "3x4 AWG", "3x2 AWG", "3x1/0 AWG", "3x2/0 AWG",
                    "4x4 mm²", "4x6 mm²", "4x10 mm²", "4x16 mm²", "4x25 mm²", "4x35 mm²", "4x50 mm²", "4x70 mm²", "4x95 mm²",
                    "4x12 AWG", "4x10 AWG", "4x8 AWG", "4x6 AWG", "4x4 AWG", "4x2 AWG", "4x1/0 AWG"],
    "lst_cable": ["Plano drincable", "RV-K", "Goma H07RN-F"],
    "lst_mufa": ["BCH", "Termocontraíble", "Resina", "Kit comercial", "Otra"],
    "lst_nivel": ["Electrodos", "Peras de nivel", "Transductor de nivel", "No tiene"],
    "lst_sino": ["Sí", "No"],
    "lst_megger": [500, 1000, 2500, 5000],
    "lst_aforo": ["Medidor electromagnético", "Medidor mecánico (Woltman)", "Caudalímetro ultrasónico",
                  "Volumétrico (estanque)", "Vertedero", "Estimado"],
    "lst_agua": ["Clara", "Turbia que aclara", "Turbia persistente", "Con arena", "Con olor o color"],
    "lst_prioridad": ["Alta", "Media", "Baja"],
}
for c, (k, vals) in enumerate(listas.items(), start=1):
    col = L.cell(row=1, column=c).column_letter
    L.cell(row=1, column=c, value=k).font = f_bold
    for r, v in enumerate(vals, start=2):
        L.cell(row=r, column=c, value=v)
    name(k, f"Listas!${col}$2:${col}${len(vals)+1}")
L.sheet_state = "hidden"

# ---------------- Datos ----------------
D = wb.create_sheet("Datos", 0)
D.column_dimensions["A"].width = 34
D.column_dimensions["B"].width = 26
D.column_dimensions["C"].width = 7
D.column_dimensions["D"].width = 48
D.column_dimensions["E"].hidden = True
D.sheet_properties.tabColor = AZUL
img = XLImage(LOGO); img.width, img.height = 151, 40
D.add_image(img, "A1")
D["A3"] = "PLANILLA DE TERRENO"; D["A3"].font = f_title
D["A4"] = "Llene solo las celdas amarillas. Las marcadas con * son obligatorias y se ponen rojas si están vacías."
D["A4"].font = f_small
D.merge_cells("A4:D4")

# key, label, unit, validation, help, required
S = "section"
campos = [
    (S, "1. IDENTIFICACIÓN"),
    ("tipo", "Tipo de informe", "", ("list", "lst_tipo"), "Cambia el título del informe", 1),
    ("n_informe", "N° de informe", "", None, "Correlativo, ej.: BCH-2026-56. En la app se asigna solo", 0),
    ("fecha", "Fecha de puesta en marcha / inspección", "", ("date",), "dd-mm-aaaa", 1),
    ("hora", "Hora de inicio de la prueba", "", ("time",), "hh:mm", 0),
    ("objetivo", "Tipo de trabajo", "", ("list", "lst_objetivo"), "Define el texto del objetivo", 1),
    ("cliente", "Cliente (razón social)", "", None, "Como debe aparecer en el informe", 1),
    ("pozo", "Nombre del pozo", "", None, "Ej.: Pozo N°1", 1),
    ("sector", "Campo / sector", "", None, "", 0),
    ("comuna", "Comuna", "", None, "", 1),
    ("region", "Región", "", ("list", "lst_region"), "", 1),
    ("huso", "Huso UTM (WGS 84)", "", ("list", "lst_huso"), "Zona central: 19H", 0),
    ("utm_e", "Coordenada Este", "m", ("decimal", 100000, 900000), "6 dígitos, sin puntos", 0),
    ("utm_n", "Coordenada Norte", "m", ("decimal", 3500000, 8100000), "7 dígitos, sin puntos", 0),
    ("tecnico1", "Técnico responsable", "", None, "", 1),
    ("tecnico2", "Técnico de apoyo", "", None, "", 0),
    ("recibe", "Recibe por el cliente (nombre y cargo)", "", None, "Quien recibe conforme", 0),
    ("q_req", "Caudal requerido por el cliente", "L/s", ("decimal", 0, 1000), "", 0),
    ("horas_dia", "Horas de operación al día (estimadas)", "h", ("decimal", 0, 24), "Para estimar el consumo mensual", 0),
    ("tarifa", "Tarifa eléctrica", "$/kWh", ("decimal", 0, 10000), "Opcional, de la boleta del cliente", 0),
    (S, "2. BOMBA"),
    ("b_marca", "Marca bomba", "", ("listw", "lst_marca"), "Puede escribir otra", 1),
    ("b_modelo", "Modelo bomba", "", None, "", 1),
    ("b_serie", "N° de serie bomba", "", None, "Desde la placa", 1),
    ("b_etapas", "N° de etapas", "", ("whole", 1, 50), "", 1),
    ("b_q", "Caudal de diseño", "L/s", ("decimal", 0.1, 1000), "Punto de operación", 1),
    ("b_h", "Altura de diseño", "m.c.a.", ("decimal", 1, 800), "Punto de operación", 1),
    ("col_diam", "Diámetro de columna, tramo 1", "pulg", ("listw", "lst_pulg"), "Si toda la columna es de un diámetro, use solo el tramo 1", 1),
    ("col_largo", "Largo de columna, tramo 1", "m", ("decimal", 1, 800), "", 1),
    ("col_diam2", "Diámetro de columna, tramo 2", "pulg", ("listw", "lst_pulg"), "Solo si la columna cambia de diámetro (ej.: 4\" y luego 3\")", 0),
    ("col_largo2", "Largo de columna, tramo 2", "m", ("decimal", 1, 800), "", 0),
    ("col_mat", "Material de columna", "", ("listw", "lst_matcol"), "", 0),
    (S, "3. MOTOR"),
    ("m_marca", "Marca motor", "", ("listw", "lst_marca"), "", 1),
    ("m_modelo", "Modelo motor", "", None, "", 1),
    ("m_serie", "N° de serie motor", "", None, "Desde la placa", 1),
    ("m_hp", "Potencia", "HP", ("decimal", 0.5, 2000), "", 1),
    ("m_kw", "Potencia", "kW", ("decimal", 0.3, 1500), "", 1),
    ("m_rpm", "Velocidad", "rpm", ("whole", 500, 3600), "", 1),
    ("m_v", "Tensión nominal", "V", ("listw", "lst_tension"), "", 1),
    ("m_in", "Corriente nominal (placa)", "A", ("decimal", 0.5, 2000), "Corriente de línea a plena carga", 1),
    ("arranque", "Tipo de arranque", "", ("list", "lst_arranque"), "", 1),
    (S, "4. CABLES"),
    ("cab_lineas", "N° de líneas de cable", "", ("whole", 1, 4), "1 o 2 normalmente", 1),
    ("cab_largo", "Largo de cada línea", "m", ("decimal", 1, 1000), "", 1),
    ("cab_tipo", "Tipo de cable", "", ("listw", "lst_cable"), "", 1),
    ("cab_seccion", "Sección línea 1", "", ("listw", "lst_seccion"), "Puede escribir otra", 1),
    ("cab_seccion2", "Sección línea 2", "", ("listw", "lst_seccion"), "Obligatoria si hay 2 o más líneas; si es igual a la línea 1, repítala (ej.: 3x10 AWG y 4x10 AWG)", "2l"),
    ("mufa", "Tipo de mufa", "", ("listw", "lst_mufa"), "", 1),
    (S, "5. TABLERO Y PROTECCIONES"),
    ("int_aut", "Interruptor automático", "A", ("decimal", 1, 5000), "", 1),
    ("rele_t", "Regulación relé térmico", "A", ("decimal", 0.1, 3000), "No aplica con variador de frecuencia", "novdf"),
    ("rele_asim", "Relé de asimetría", "%", ("decimal", 0, 30), "", 1),
    ("temporizador", "Temporizador estrella-triángulo", "s", ("decimal", 0, 60), "Solo con partida estrella-triángulo", "et"),
    ("prot_nivel", "Protección por nivel", "", ("list", "lst_nivel"), "", 1),
    ("vdf", "Variador: marca y modelo", "", None, "Solo con variador de frecuencia", "vdf"),
    ("hz", "Frecuencia de operación", "Hz", ("decimal", 10, 70), "Solo con variador de frecuencia", "vdf"),
    ("horometro", "Horómetro", "h", ("decimal", 0, 1000000), "", 1),
    ("r_tierra", "Resistencia de puesta a tierra", "Ω", ("decimal", 0, 1000), "", 1),
    (S, "6. MEDICIONES ELÉCTRICAS (en operación)"),
    ("v12", "Voltaje L1-L2", "V", ("decimal", 100, 800), "", 1),
    ("v23", "Voltaje L2-L3", "V", ("decimal", 100, 800), "", 1),
    ("v31", "Voltaje L3-L1", "V", ("decimal", 100, 800), "", 1),
    ("v1n", "Voltaje L1-N", "V", ("decimal", 50, 500), "", 1),
    ("v2n", "Voltaje L2-N", "V", ("decimal", 50, 500), "", 1),
    ("v3n", "Voltaje L3-N", "V", ("decimal", 50, 500), "", 1),
    ("i1", "Corriente L1", "A", ("decimal", 0, 3000), "", 1),
    ("i2", "Corriente L2", "A", ("decimal", 0, 3000), "", 1),
    ("i3", "Corriente L3", "A", ("decimal", 0, 3000), "", 1),
    ("kw_med", "Potencia activa medida", "kW", ("decimal", 0, 2000), "Opcional", 0),
    ("fp", "Factor de potencia", "", ("decimal", 0, 1), "Opcional. Entre 0 y 1, del analizador o pinza de potencia", 0),
    ("giro", "Sentido de giro verificado", "", ("list", "lst_sino"), "", 1),
    (S, "7. AISLACIÓN (megger, motor + cable desde tablero)"),
    ("megger_v", "Voltaje de prueba del megger", "V", ("listw", "lst_megger"), "", 1),
    ("megger_max", "Escala máxima del megger", "MΩ", ("decimal", 1, 1000000), "Valor tope del instrumento a ese voltaje", 1),
    ("a12", "Aislación L1-L2", "MΩ", ("megohm",), "Número, o INF si el megger marca infinito", 1),
    ("a23", "Aislación L2-L3", "MΩ", ("megohm",), "Número o INF", 1),
    ("a31", "Aislación L3-L1", "MΩ", ("megohm",), "Número o INF", 1),
    ("a1t", "Aislación L1-Tierra", "MΩ", ("megohm",), "Número o INF", 1),
    ("a2t", "Aislación L2-Tierra", "MΩ", ("megohm",), "Número o INF", 1),
    ("a3t", "Aislación L3-Tierra", "MΩ", ("megohm",), "Número o INF", 1),
    (S, "8. POZO Y PRUEBA DE BOMBEO"),
    ("prof_pozo", "Profundidad del pozo", "m", ("decimal", 1, 1500), "", 0),
    ("diam_pozo", "Diámetro del pozo", "pulg", ("listw", "lst_pulg"), "", 0),
    ("constructor", "Constructor del pozo", "", None, "", 0),
    ("n_est", "Nivel estático inicial", "m", ("decimal", 0, 800), "Medido antes de partir la bomba", 0),
    ("q_final", "Caudal final de operación", "L/s", ("decimal", 0, 1000), "Caudal con que queda operando", 0),
    ("aforo", "Método de medición del caudal", "", ("list", "lst_aforo"), "", 0),
    ("aforo_diam", "Diámetro del medidor", "pulg", ("listw", "lst_pulg"), "", 0),
    ("p_desc", "Presión de descarga final", "bar", ("decimal", 0, 60), "Opcional. Si no hay manómetro, dejar vacío", 0),
    ("z_desc", "Altura de la descarga sobre la boca del pozo", "m", ("decimal", -100, 500), "Desnivel hasta el tranque o estanque. Solo si no hay manómetro", 0),
    ("imp_largo", "Largo de la impulsión hasta la descarga", "m", ("decimal", 0, 20000), "Solo si no hay manómetro", 0),
    ("imp_diam", "Diámetro de la impulsión", "pulg", ("listw", "lst_pulg"), "Solo si no hay manómetro", 0),
    ("imp_mat", "Material de la impulsión", "", ("listw", "lst_matcol"), "Solo si no hay manómetro", 0),
    ("agua", "Aspecto del agua", "", ("list", "lst_agua"), "", 0),
    (S, "9. OBSERVACIONES"),
    ("obs", "Observaciones del técnico", "", None, "Texto libre", 0),
    (S, "10. DATOS DE INGENIERÍA (los completa la oficina, no el técnico)"),
    ("sumer_min", "Sumergencia mínima requerida por el fabricante", "m", ("decimal", 0, 100), "Del catálogo de la bomba o motor. Si queda vacío se usa 5 m", 0),
    ("curva_q1", "Curva del fabricante: caudal punto 1", "L/s", ("decimal", 0, 1000), "Del catálogo, de menor a mayor caudal (mínimo 3 puntos)", 0),
    ("curva_h1", "Curva del fabricante: altura punto 1", "m", ("decimal", 0, 1000), "", 0),
    ("curva_q2", "Curva del fabricante: caudal punto 2", "L/s", ("decimal", 0, 1000), "", 0),
    ("curva_h2", "Curva del fabricante: altura punto 2", "m", ("decimal", 0, 1000), "", 0),
    ("curva_q3", "Curva del fabricante: caudal punto 3", "L/s", ("decimal", 0, 1000), "", 0),
    ("curva_h3", "Curva del fabricante: altura punto 3", "m", ("decimal", 0, 1000), "", 0),
    ("curva_q4", "Curva del fabricante: caudal punto 4", "L/s", ("decimal", 0, 1000), "", 0),
    ("curva_h4", "Curva del fabricante: altura punto 4", "m", ("decimal", 0, 1000), "", 0),
    ("curva_q5", "Curva del fabricante: caudal punto 5", "L/s", ("decimal", 0, 1000), "", 0),
    ("curva_h5", "Curva del fabricante: altura punto 5", "m", ("decimal", 0, 1000), "", 0),
]

r = 6
dvs = {}
def dv_for(spec):
    key = str(spec)
    if key in dvs:
        return dvs[key]
    t = spec[0]
    if t in ("list", "listw"):
        dv = DataValidation(type="list", formula1=f"={spec[1]}", allow_blank=True)
        if t == "listw":
            dv.errorStyle = "warning"
            dv.error = "El valor no está en la lista. ¿Desea dejarlo igual?"
        else:
            dv.error = "Elija un valor de la lista."
    elif t == "decimal":
        dv = DataValidation(type="decimal", operator="between", formula1=str(spec[1]), formula2=str(spec[2]), allow_blank=True)
        dv.error = f"Ingrese un número entre {spec[1]} y {spec[2]} (use coma o punto según su Excel, sin unidad)."
    elif t == "whole":
        dv = DataValidation(type="whole", operator="between", formula1=str(spec[1]), formula2=str(spec[2]), allow_blank=True)
        dv.error = f"Ingrese un número entero entre {spec[1]} y {spec[2]}."
    elif t == "megohm":
        dv = DataValidation(type="custom", formula1=f'OR(ISNUMBER({spec[1]}),UPPER({spec[1]})="INF")', allow_blank=True)
        dv.error = "Ingrese un número en MΩ, o INF si el megger marca infinito."
    elif t == "date":
        dv = DataValidation(type="date", operator="greaterThan", formula1="43831", allow_blank=True)
        dv.error = "Ingrese una fecha válida."
    elif t == "time":
        dv = DataValidation(type="time", operator="between", formula1="0", formula2="0.999988", allow_blank=True)
        dv.error = "Ingrese una hora (hh:mm)."
    dv.errorTitle = "Valor no válido"
    dv.showErrorMessage = True
    D.add_data_validation(dv)
    dvs[key] = dv
    return dv

req_rows = []
# obligatorios condicionales: la app usa la misma regla (reqCond en app/src.html)
REQ_COND = {
    "vdf": '=IF(arranque="Variador de frecuencia",1,0)',
    "novdf": '=IF(arranque="Variador de frecuencia",0,1)',
    "et": '=IF(arranque="Estrella-Triángulo",1,0)',
    "2l": '=IF(N(cab_lineas)>=2,1,0)',
}
for c in campos:
    if c[0] == S:
        r += 1 if r > 6 else 0
        D.cell(row=r, column=1, value=c[1])
        for col in range(1, 5):
            D.cell(row=r, column=col).fill = fill_head
            D.cell(row=r, column=col).font = f_head
        r += 1
        continue
    key, label, unit, val, hlp, req = c
    a = D.cell(row=r, column=1, value=label + (" *" if req == 1 else " (*)" if req else ""))
    a.font = f_norm; a.alignment = wrap; a.border = box
    b = D.cell(row=r, column=2)
    b.fill = fill_input; b.font = f_input; b.border = box
    b.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
    D.cell(row=r, column=3, value=unit).font = f_norm
    D.cell(row=r, column=3).border = box
    h = D.cell(row=r, column=4, value=hlp); h.font = f_small; h.alignment = wrap; h.border = box
    D.cell(row=r, column=5, value=REQ_COND[req] if isinstance(req, str) else req)
    if val and val[0] == "date":
        b.number_format = "dd-mm-yyyy"
    elif val and val[0] == "time":
        b.number_format = "hh:mm"
    elif unit in ("m", "A", "V", "L/s", "MΩ", "kW", "bar", "Hz", "Ω", "%", "s", "m.c.a.", "h"):
        b.number_format = "General"
    if key == "utm_e" or key == "utm_n":
        b.number_format = "#,##0"
    if val:
        dv_for((val[0], b.coordinate) if val[0] == "megohm" else val).add(b.coordinate)
    name(key, f"Datos!$B${r}")
    if req:
        req_rows.append(r)
    if key == "obs":
        D.row_dimensions[r].height = 90
        b.alignment = Alignment(wrap_text=True, vertical="top")
    r += 1
D_LAST = r - 1
for rr in req_rows:
    D.conditional_formatting.add(f"B{rr}", FormulaRule(formula=[f"AND($E${rr}=1,ISBLANK($B${rr}))"], fill=PatternFill("solid", fgColor="F8CBAD")))
D.freeze_panes = "B6"
name("dat_req", f"Datos!$E$6:$E${D_LAST}")
name("dat_val", f"Datos!$B$6:$B${D_LAST}")

# ---------------- Prueba ----------------
P = wb.create_sheet("Prueba de bombeo", 1)
P.sheet_properties.tabColor = "2E75B6"
P["A1"] = "PRUEBA DE BOMBEO: DESCENSO"; P["A1"].font = f_title
P["A2"] = "Anote el nivel en cada tiempo. El caudal y la presión por lectura son opcionales, pero anótelos si mueve la válvula. Puede cambiar los tiempos."
P["A2"].font = f_small
heads = ["Tiempo (min)", "Nivel (m)", "Caudal (L/s)", "Presión (bar)", "Observación", "Revisión automática"]
widths = [11, 11, 11, 11, 26, 26]
for i, (hd, w) in enumerate(zip(heads, widths), start=1):
    c = P.cell(row=4, column=i, value=hd); c.font = f_head; c.fill = fill_head; c.alignment = wrap; c.border = box
    P.column_dimensions[c.column_letter].width = w
tiempos = list(range(0, 11)) + list(range(15, 61, 5)) + list(range(70, 121, 10)) + [150, 180, 240, 300, 360, 420, 480, 600, 720, 960, 1200, 1440]
P0 = 5
for k, t in enumerate(tiempos):
    rr = P0 + k
    P.cell(row=rr, column=1, value=t).fill = fill_input
    for col in range(1, 7):
        P.cell(row=rr, column=col).border = box
        P.cell(row=rr, column=col).font = f_input if col <= 5 else f_norm
    for col in (2, 3, 4, 5):
        P.cell(row=rr, column=col).fill = fill_input
    for col in (2, 3, 4):
        P.cell(row=rr, column=col).number_format = "0.00"
    if k == 0:
        P.cell(row=rr, column=2, value='=IF(n_est="","",n_est)').fill = fill_calc
        P.cell(row=rr, column=2).font = f_norm
        P.cell(row=rr, column=5, value="Nivel estático (desde Datos)").font = f_small
    else:
        P.cell(row=rr, column=6, value=(f'=IF(B{rr}="","",IF(AND(prof_pozo<>"",B{rr}>prof_pozo),"Nivel mayor que el pozo",'
                                         f'IF(AND(n_est<>"",B{rr}<n_est),"Nivel sobre el estático: revisar",' +
                                         (f'IF(AND(B{rr-1}<>"",ABS(B{rr}-B{rr-1})>5),"Salto mayor a 5 m: revisar","")' if k>1 else '""')+')))'))
P_LAST = P0 + len(tiempos) - 1
dv = DataValidation(type="decimal", operator="between", formula1="0", formula2="1500", allow_blank=True)
dv.error = "Ingrese un número en metros o L/s, sin unidad."; dv.showErrorMessage = True
P.add_data_validation(dv); dv.add(f"B{P0+1}:C{P_LAST}")
dvp = DataValidation(type="decimal", operator="between", formula1="0", formula2="60", allow_blank=True)
dvp.error = "Presión en bar, entre 0 y 60."; dvp.showErrorMessage = True
P.add_data_validation(dvp); dvp.add(f"D{P0}:D{P_LAST}")
P.conditional_formatting.add(f"F{P0}:F{P_LAST}", FormulaRule(formula=[f'F{P0}<>""'], fill=PatternFill("solid", fgColor="F8CBAD")))
name("pr_t", f"'Prueba de bombeo'!$A${P0}:$A${P_LAST}")
name("pr_n", f"'Prueba de bombeo'!$B${P0}:$B${P_LAST}")
name("pr_q", f"'Prueba de bombeo'!$C${P0}:$C${P_LAST}")
P.freeze_panes = "A5"

# ---------------- Recuperación ----------------
R = wb.create_sheet("Recuperación", 2)
R.sheet_properties.tabColor = "2E75B6"
R["A1"] = "PRUEBA DE BOMBEO: RECUPERACIÓN"; R["A1"].font = f_title
R["A2"] = "Obligatoria al menos hasta los 10 minutos. Tiempo contado desde que se apaga la bomba."; R["A2"].font = f_small
for i, (hd, w) in enumerate(zip(["Tiempo (min)", "Nivel (m)", "Observación", "Revisión automática"], [11, 11, 26, 30]), start=1):
    c = R.cell(row=4, column=i, value=hd); c.font = f_head; c.fill = fill_head; c.alignment = wrap; c.border = box
    R.column_dimensions[c.column_letter].width = w
rt = list(range(0, 11)) + list(range(15, 61, 5))
for k, t in enumerate(rt):
    rr = 5 + k
    R.cell(row=rr, column=1, value=t)
    for col in range(1, 5):
        R.cell(row=rr, column=col).border = box
        R.cell(row=rr, column=col).font = f_input if col <= 3 else f_norm
        if col <= 3:
            R.cell(row=rr, column=col).fill = fill_input
    R.cell(row=rr, column=2).number_format = "0.00"
    R.cell(row=rr, column=4, value=f'=IF(OR(B{rr}="",n_est=""),"",IF(B{rr}<n_est-0.05,"Sobre el nivel estático: revisar",""))')
R_LAST = 5 + len(rt) - 1
dv2 = DataValidation(type="decimal", operator="between", formula1="0", formula2="1500", allow_blank=True)
dv2.error = "Ingrese el nivel en metros, sin unidad."; dv2.showErrorMessage = True
R.add_data_validation(dv2); dv2.add(f"B5:B{R_LAST}")
R.conditional_formatting.add("B5:B15", FormulaRule(formula=['ISBLANK(B5)'], fill=PatternFill("solid", fgColor="F8CBAD")))
R.conditional_formatting.add(f"D5:D{R_LAST}", FormulaRule(formula=['D5<>""'], fill=PatternFill("solid", fgColor="F8CBAD")))
name("rc_t", f"Recuperación!$A$5:$A${R_LAST}")
name("rc_n", f"Recuperación!$B$5:$B${R_LAST}")
R.freeze_panes = "A5"

# chart on Prueba
ch = ScatterChart()
ch.title = "Nivel dinámico"
ch.style = 13
ch.x_axis.title = "Tiempo (min)"
ch.y_axis.title = "Nivel (m)"
ch.y_axis.scaling.orientation = "maxMin"
ch.x_axis.delete = False; ch.y_axis.delete = False
ch.roundedCorners = False
ch.legend = None
xs = Reference(P, min_col=1, min_row=P0, max_row=P0 + 20)
ys = Reference(P, min_col=2, min_row=P0, max_row=P0 + 20)
s = Series(ys, xs, title="Descenso")
s.marker.symbol = "circle"; s.marker.size = 5
s.graphicalProperties.line.solidFill = AZUL
s.marker.graphicalProperties.solidFill = AZUL
ch.series.append(s)
ch.width, ch.height = 16, 9
P.add_chart(ch, "H4")

# ---------------- Bitácora / Hallazgos / Fotos ----------------
def tabla(title, ws_name, heads, widths, nrows, note, dvcol=None):
    W = wb.create_sheet(ws_name)
    W.sheet_properties.tabColor = "7F7F7F"
    W["A1"] = title; W["A1"].font = f_title
    W["A2"] = note; W["A2"].font = f_small
    for i, (hd, w) in enumerate(zip(heads, widths), start=1):
        c = W.cell(row=4, column=i, value=hd); c.font = f_head; c.fill = fill_head; c.border = box; c.alignment = wrap
        W.column_dimensions[c.column_letter].width = w
    for rr in range(5, 5 + nrows):
        for col in range(1, len(heads) + 1):
            c = W.cell(row=rr, column=col); c.fill = fill_input; c.font = f_input; c.border = box
            c.alignment = Alignment(wrap_text=True, vertical="top")
    W.freeze_panes = "A5"
    return W

B = tabla("BITÁCORA DE TRABAJOS", "Bitácora", ["Fecha", "Actividad realizada"], [12, 70], 20,
          "Una fila por día de trabajo. Escriba qué se hizo, con frases cortas.")
for rr in range(5, 25):
    B.cell(row=rr, column=1).number_format = "dd-mm-yyyy"
dvd = DataValidation(type="date", operator="greaterThan", formula1="43831", allow_blank=True); dvd.error = "Ingrese una fecha válida."; dvd.showErrorMessage = True
B.add_data_validation(dvd); dvd.add("A5:A24")

H = tabla("HALLAZGOS (inspecciones)", "Hallazgos", ["N°", "Hallazgo", "Prioridad", "Acción recomendada"], [5, 40, 10, 40], 15,
          "Úselo en inspecciones o si en la puesta en marcha aparece algo que el cliente deba corregir.")
for rr in range(5, 20):
    H.cell(row=rr, column=1, value=f'=IF(B{rr}="","",ROW()-4)').font = f_norm
    H.cell(row=rr, column=1).fill = fill_calc
dvh = DataValidation(type="list", formula1="=lst_prioridad", allow_blank=True); dvh.showErrorMessage = True
H.add_data_validation(dvh); dvh.add("C5:C19")

FT = tabla("REGISTRO FOTOGRÁFICO", "Fotos", ["N°", "Descripción (pie de foto)", "Nombre del archivo"], [5, 50, 24], 20,
           "Mínimo sugerido: placa de bomba, placa de motor, salida del pozo, tablero exterior e interior, medidor en operación.")
for rr in range(5, 25):
    FT.cell(row=rr, column=1, value=f'=IF(B{rr}="","",ROW()-4)').font = f_norm
    FT.cell(row=rr, column=1).fill = fill_calc

# ---------------- Resultados ----------------
Rs = wb.create_sheet("Resultados", 1)
Rs.sheet_properties.tabColor = "00B050"
for col, w in zip("ABCDE", [36, 14, 30, 16, 50]):
    Rs.column_dimensions[col].width = w
img2 = XLImage(LOGO); img2.width, img2.height = 151, 40
Rs.add_image(img2, "A1")
Rs["A3"] = "RESULTADOS Y CHEQUEOS AUTOMÁTICOS"; Rs["A3"].font = f_title
Rs["A4"] = "Esta hoja no se llena: se calcula sola con los datos ingresados."; Rs["A4"].font = f_small

def sec(row, text):
    for col in range(1, 6):
        Rs.cell(row=row, column=col).fill = fill_head
    Rs.cell(row=row, column=1, value=text).font = f_head

def put(row, vals, fmt=None):
    for i, v in enumerate(vals, start=1):
        c = Rs.cell(row=row, column=i, value=v)
        c.font = f_norm; c.border = box; c.alignment = wrap
    if fmt:
        Rs.cell(row=row, column=2).number_format = fmt

# Cálculos intermedios
sec(6, "CÁLCULOS")
calc = [
    ("Lecturas de nivel registradas", '=COUNT(pr_n)-IF(n_est="",0,1)', "0", "calc_nlect"),
    ("Tiempo de la última lectura (min)", '=IFERROR(INDEX(pr_t,MATCH(9.99E+307,pr_n)),"")', "0", "calc_tfin"),
    ("Nivel dinámico final (m)", '=IF(calc_nlect<1,"",INDEX(pr_n,MATCH(9.99E+307,pr_n)))', "0.00", "calc_nd"),
    ("Abatimiento (m)", '=IF(OR(calc_nd="",n_est=""),"",calc_nd-n_est)', "0.00", "calc_abat"),
    ("Caudal final (L/s)", '=IF(q_final<>"",q_final,IFERROR(INDEX(pr_q,MATCH(9.99E+307,pr_q)),""))', "0.0", "calc_q"),
    ("Caudal específico (L/s/m)", '=IF(OR(calc_q="",calc_abat="",N(calc_abat)<=0),"",calc_q/calc_abat)', "0.00", "calc_qesp"),
    ("Variación del nivel en las últimas 3 lecturas (m)",
     '=IF(calc_nlect<3,"",MAX(INDEX(pr_n,MATCH(9.99E+307,pr_n)-2):INDEX(pr_n,MATCH(9.99E+307,pr_n)))-MIN(INDEX(pr_n,MATCH(9.99E+307,pr_n)-2):INDEX(pr_n,MATCH(9.99E+307,pr_n))))', "0.00", "calc_var"),
    ("Profundidad de la bomba usada (m)", '=IF(col_largo<>"",col_largo+N(col_largo2),"")', "0.0", "calc_pb"),
    ("Voltaje promedio L-L (V)", '=IF(COUNT(v12,v23,v31)<3,"",AVERAGE(v12,v23,v31))', "0.0", "calc_vavg"),
    ("Corriente promedio (A)", '=IF(COUNT(i1,i2,i3)<3,"",AVERAGE(i1,i2,i3))', "0.0", "calc_iavg"),
    ("Corriente de referencia para el relé (A)", '=IF(OR(m_in="",arranque=""),"",IF(arranque="Estrella-Triángulo",m_in/SQRT(3),m_in))', "0.0", "calc_iref"),
    ("Aislación mínima (MΩ)", '=IF(COUNTA(a12,a23,a31,a1t,a2t,a3t)=0,"",IF(COUNT(a12,a23,a31,a1t,a2t,a3t)=0,IF(megger_max<>"",megger_max,"INF"),MIN(a12,a23,a31,a1t,a2t,a3t)))', "General", "calc_amin"),
    ("Diámetro de columna (pulg)", '=IF(col_diam="","",IFERROR(VALUE(SUBSTITUTE(col_diam,CHAR(34),"")),""))', "0.0", "calc_dcol"),
    ("Diámetro de columna tramo 2 (pulg)", '=IF(col_diam2="","",IFERROR(VALUE(SUBSTITUTE(col_diam2,CHAR(34),"")),""))', "0.0", "calc_dcol2"),
    ("Pérdidas de carga en la columna, Hazen-Williams + 10 % singulares (m)", '=IF(OR(calc_q="",calc_dcol="",calc_pb=""),"",1.1*10.67*(calc_q/1000)^1.852/IFERROR(INDEX({120,120,150,150,140,140},MATCH(col_mat,{"Acero galvanizado","Acero negro","PVC","HDPE","Manguera flexible","Acero inoxidable"},0)),120)^1.852*(IF(col_largo<>"",col_largo,calc_pb)/(calc_dcol*0.0254)^4.87+IF(AND(calc_dcol2<>"",col_largo2<>""),col_largo2/(N(calc_dcol2)*0.0254)^4.87,0)))', "0.0", "calc_hfcol"),
    ("Diámetro de impulsión (pulg)", '=IF(imp_diam="","",IFERROR(VALUE(SUBSTITUTE(imp_diam,CHAR(34),"")),""))', "0.0", "calc_dimp"),
    ("Pérdidas de carga en la impulsión, Hazen-Williams + 10 % singulares (m)", '=IF(OR(calc_q="",calc_dimp="",imp_largo=""),"",1.1*10.67*imp_largo*(calc_q/1000)^1.852/(IFERROR(INDEX({120,120,150,150,140,140},MATCH(imp_mat,{"Acero galvanizado","Acero negro","PVC","HDPE","Manguera flexible","Acero inoxidable"},0)),120)^1.852*(calc_dimp*0.0254)^4.87))', "0.0", "calc_hfimp"),
    ("Altura dinámica total estimada (m)", '=IF(calc_nd="","",IF(p_desc<>"",calc_nd+p_desc*10.197+N(calc_hfcol),IF(z_desc<>"",calc_nd+N(calc_hfcol)+z_desc+N(calc_hfimp),"")))', "0.0", "calc_h"),
    ("Campos obligatorios vacíos", '=SUMPRODUCT((dat_req=1)*(dat_val=""))+IF(INDEX(rc_n,11)="",1,0)', "0", "calc_falta"),
]
row = 7
for lab, f, fmt, nm in calc:
    put(row, [lab, f], fmt)
    Rs.cell(row=row, column=2).fill = fill_calc
    name(nm, f"Resultados!$B${row}")
    row += 1
Rs.cell(row=row - 1, column=3, value='=IF(calc_falta>0,"Complete las celdas rojas en Datos"&IF(INDEX(rc_n,11)=""," y la recuperación hasta los 10 min",""),"")').font = Font(name=F, size=10, bold=True, color="C00000")

row += 1
sec(row, "CHEQUEOS"); row += 1
put(row, ["Indicador", "Valor", "Criterio", "Estado", "Comentario"])
for col in range(1, 6):
    Rs.cell(row=row, column=col).font = f_bold; Rs.cell(row=row, column=col).fill = fill_sub
row += 1
ck0 = row
checks = [
    ("Caudal entregado / requerido", '=IF(OR(calc_q="",q_req=""),"",calc_q/q_req)', "0%", "≥ 98 %",
     '=IF(B{r}="","Falta dato",IF(B{r}>=0.98,"Cumple",IF(B{r}>=0.9,"Observación","No cumple")))',
     '=IF(D{r}="Falta dato","Falta caudal final o requerido",IF(D{r}="Cumple","Entrega el caudal requerido","Caudal bajo lo requerido: revisar"))'),
    ("Voltaje promedio vs nominal", '=IF(OR(calc_vavg="",m_v=""),"",calc_vavg/m_v-1)', "+0.0%;-0.0%;0.0%", "± 5 % (máx. ± 10 %)",
     '=IF(B{r}="","Falta dato",IF(ABS(B{r})<=0.05,"Cumple",IF(ABS(B{r})<=0.1,"Observación","No cumple")))',
     '=IF(D{r}="Observación","Voltaje fuera de ±5 %: informar al cliente",IF(D{r}="No cumple","Voltaje fuera de ±10 %: riesgo para el motor",""))'),
    ("Desbalance de voltaje", '=IF(calc_vavg="","",MAX(ABS(v12-calc_vavg),ABS(v23-calc_vavg),ABS(v31-calc_vavg))/calc_vavg)', "0.0%", "< 2 % (NEMA MG-1)",
     '=IF(B{r}="","Falta dato",IF(B{r}<0.02,"Cumple",IF(B{r}<0.03,"Observación","No cumple")))',
     '=IF(D{r}="No cumple","Desbalance de red alto: informar a la eléctrica o al cliente",IF(D{r}="Observación","Desbalance de voltaje cerca del límite",""))'),
    ("Desbalance de corriente", '=IF(OR(calc_iavg="",N(calc_iavg)=0),"",MAX(ABS(i1-calc_iavg),ABS(i2-calc_iavg),ABS(i3-calc_iavg))/calc_iavg)', "0.0%", "< 5 % (Franklin / KSB)",
     '=IF(B{r}="","Falta dato",IF(B{r}<0.05,"Cumple",IF(B{r}<0.1,"Observación","No cumple")))',
     '=IF(D{r}="Cumple","",IF(D{r}="Falta dato","","Rotar conexiones (L1→L2→L3) y repetir medición; si sigue, revisar cable, mufa y motor"))'),
    ("Corriente máxima / nominal", '=IF(OR(m_in="",COUNT(i1,i2,i3)<3),"",MAX(i1,i2,i3)/m_in)', "0%", "≤ 100 %",
     '=IF(B{r}="","Falta dato",IF(B{r}<=1,"Cumple",IF(B{r}<=1.1,"Observación","No cumple")))',
     '=IF(D{r}="Cumple",IF(B{r}>0.95,"Cerca de la corriente nominal",""),IF(D{r}="Falta dato","","Motor sobre su corriente nominal: revisar punto de operación"))'),
    ("Relé térmico / corriente de referencia", '=IF(arranque="Variador de frecuencia","",IF(OR(rele_t="",calc_iref=""),"",rele_t/calc_iref))', "0%", "95 % a 105 %",
     '=IF(arranque="Variador de frecuencia","No aplica",IF(B{r}="","Falta dato",IF(AND(B{r}>=0.95,B{r}<=1.05),"Cumple",IF(AND(B{r}>=0.85,B{r}<=1.15),"Observación","No cumple"))))',
     '=IF(arranque="Estrella-Triángulo","Referencia = In/√3 por ser estrella-triángulo",IF(D{r}="No aplica","Protección térmica en el variador",""))'),
    ("Aislación mínima (motor + cable)", '=calc_amin', "General", "≥ 2 MΩ (Franklin AIM)",
     '=IF(B{r}="","Falta dato",IF(B{r}>=2,"Cumple",IF(B{r}>=0.5,"Observación","No cumple")))',
     '=IF(B{r}="","",IF(AND(megger_max<>"",B{r}>=megger_max),"Sobre la escala del instrumento (>"&megger_max&" MΩ"&IF(megger_v<>""," a "&megger_v&" V","")&")",IF(D{r}="No cumple","Aislación dañada: no energizar","")))'),
    ("Sumergencia (bomba − nivel dinámico)", '=IF(OR(calc_pb="",calc_nd=""),"",calc_pb-calc_nd)', "0.0", '="≥ "&IF(sumer_min<>"",sumer_min,5)&" m"',
     '=IF(B{r}="","Falta dato",IF(B{r}>=IF(sumer_min<>"",sumer_min,5),"Cumple",IF(B{r}>=IF(sumer_min<>"",sumer_min,5)-2,"Observación","No cumple")))',
     '=TRIM(IF(sumer_min="","Sin dato del fabricante: se usa 5 m. ",""))'),
    ("Estabilización del nivel (últimas 3 lecturas)", '=calc_var', "0.00", "≤ 0,30 m",
     '=IF(B{r}="","Falta dato",IF(B{r}<=0.3,"Cumple","Observación"))',
     '=IF(D{r}="Observación","Nivel no estabilizado: extender la prueba o revisar si se movió la válvula","")'),
    ("Altura total estimada / altura de diseño", '=IF(OR(calc_h="",b_h=""),"",calc_h/b_h)', "0%", "85 % a 115 %",
     '=IF(B{r}="","No medido",IF(AND(B{r}>=0.85,B{r}<=1.15),"Cumple","Observación"))',
     '=IF(D{r}="No medido","Sin presión de descarga ni desnivel hasta la descarga no se verifica el punto de operación","Altura dinámica total "&FIXED(calc_h,1)&" m"&IF(calc_hfcol<>"","; incluye "&FIXED(calc_hfcol,1)&" m de pérdidas en la columna","; falta diámetro de columna para sus pérdidas"))'),
]
for lab, fv, fmt, crit, fe, fc in checks:
    put(row, [lab, fv, crit, fe.format(r=row), fc.format(r=row)], fmt)
    Rs.cell(row=row, column=4).font = f_bold
    Rs.cell(row=row, column=4).alignment = Alignment(horizontal="center", vertical="center")
    row += 1
ck1 = row - 1
rng = f"D{ck0}:D{ck1}"
for txt, color in [("Cumple", "C6EFCE"), ("Observación", "FFEB9C"), ("No cumple", "FFC7CE"), ("Falta dato", "D9D9D9")]:
    Rs.conditional_formatting.add(rng, FormulaRule(formula=[f'D{ck0}="{txt}"'], fill=PatternFill("solid", fgColor=color)))
row += 1
Rs.cell(row=row, column=1, value="ESTADO GENERAL").font = Font(name=F, size=12, bold=True)
g = Rs.cell(row=row, column=2, value=f'=IF(COUNTIF({rng},"No cumple")>0,"NO CONFORME",IF(calc_falta>0,"INCOMPLETO: faltan "&calc_falta&" datos",IF(COUNTIF({rng},"Observación")>0,"CONFORME CON OBSERVACIONES","CONFORME")))')
g.font = Font(name=F, size=12, bold=True)
Rs.merge_cells(start_row=row, start_column=2, end_row=row, end_column=3)
Rs.conditional_formatting.add(f"B{row}", FormulaRule(formula=[f'B{row}="CONFORME"'], fill=PatternFill("solid", fgColor="C6EFCE")))
Rs.conditional_formatting.add(f"B{row}", FormulaRule(formula=[f'B{row}="NO CONFORME"'], fill=PatternFill("solid", fgColor="FFC7CE")))
Rs.conditional_formatting.add(f"B{row}", FormulaRule(formula=[f'B{row}="CONFORME CON OBSERVACIONES"'], fill=PatternFill("solid", fgColor="FFEB9C")))
Rs.conditional_formatting.add(f"B{row}", FormulaRule(formula=[f'LEFT(B{row},10)="INCOMPLETO"'], fill=PatternFill("solid", fgColor="D9D9D9")))
name("estado_general", f"Resultados!$B${row}")
row += 2
Rs.cell(row=row, column=1, value="Nombre sugerido del archivo").font = f_bold
Rs.cell(row=row, column=2, value='=IF(fecha="","",YEAR(fecha)&TEXT(MONTH(fecha),"00")&TEXT(DAY(fecha),"00")&" - "&IF(tipo="INFORME DE INSPECCIÓN","INSPECCIÓN","PUESTA EN MARCHA")&" - "&UPPER(cliente)&" - "&UPPER(pozo))').font = f_norm
Rs.merge_cells(start_row=row, start_column=2, end_row=row, end_column=5)
row += 2
Rs.cell(row=row, column=1, value="Criterios: NEMA MG-1 (desbalance de voltaje), manuales de instalación Franklin Electric (AIM) y KSB para motores sumergibles. Criterios aceptados por Bombas Chile (03-12-2026).").font = f_small
Rs.merge_cells(start_row=row, start_column=1, end_row=row, end_column=5)

# ---------------- Instrucciones ----------------
I = wb.create_sheet("Instrucciones", 0)
I.column_dimensions["A"].width = 100
img3 = XLImage(LOGO); img3.width, img3.height = 151, 40
I.add_image(img3, "A1")
lines = [
    ("PLANILLA DE TERRENO: PUESTA EN MARCHA E INSPECCIÓN", f_title),
    ("Versión 2.0, diciembre 2026", f_small),
    ("", None),
    ("Cómo llenarla", f_bold),
    ("1. Datos: llene las celdas amarillas, de arriba hacia abajo. Las que tienen * son obligatorias y se ponen rojas mientras estén vacías.", f_norm),
    ("2. Escriba solo números en las mediciones, sin unidad (la unidad está en la columna de al lado). Ej.: 392,6 y no '392,6 V'.", f_norm),
    ("3. Aislación: si el megger marca infinito, escriba INF. Anote siempre la escala máxima del instrumento (ej. 2000) y su voltaje de prueba.", f_norm),
    ("4. Prueba de bombeo: anote el nivel en cada tiempo. Si mueve la válvula, anote también el caudal de esa lectura.", f_norm),
    ("5. Recuperación: obligatoria al menos hasta los 10 minutos. Bitácora, Hallazgos y Fotos ayudan a armar el informe sin preguntar después.", f_norm),
    ("6. Revise la hoja Resultados antes de irse del pozo: si algo sale en rojo o amarillo, vuelva a medir o anótelo en Observaciones.", f_norm),
    ("", None),
    ("Colores", f_bold),
    ("Amarillo: se llena. Gris: se calcula solo. Rojo: falta un dato obligatorio o un valor que conviene revisar.", f_norm),
    ("", None),
    ("En el celular", f_bold),
    ("Funciona en la app de Excel (Android o iPhone). Las listas desplegables aparecen al tocar la celda. Use la hoja Datos en vertical.", f_norm),
    ("", None),
    ("Título del informe", f_bold),
    ("Se elige en Datos > Tipo de informe: INFORME DE PUESTA EN MARCHA o INFORME DE INSPECCIÓN.", f_norm),
]
for k, (t, fnt) in enumerate(lines, start=3):
    c = I.cell(row=k, column=1, value=t)
    if fnt: c.font = fnt
    c.alignment = Alignment(wrap_text=True, vertical="top")

wb.move_sheet("Resultados", offset=-(wb.sheetnames.index("Resultados") - 2))
# order: Instrucciones, Datos, Resultados, Prueba, Recuperación, Bitácora, Hallazgos, Fotos, Listas

wb.move_sheet('Listas', offset=len(wb.sheetnames)-1-wb.sheetnames.index('Listas'))
wb.active = 1
for ws in wb.worksheets:
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.page_setup.orientation = "portrait"
# ---------------- Ejemplo ----------------
if EXAMPLE:
    ej = {
        "tipo": "INFORME DE PUESTA EN MARCHA", "fecha": datetime.date(2026, 11, 24), "objetivo": "Instalación nueva",
        "cliente": "EJEMPLO · Cliente de prueba", "pozo": "Pozo de prueba", "comuna": "Talca", "region": "Maule",
        "huso": "19H", "tecnico1": "Técnico de ejemplo",
        "b_marca": "KSB", "b_modelo": "UPA 300 94/1", "b_serie": "EJEMPLO-0001", "b_etapas": 1, "b_q": 102, "b_h": 31.46,
        "col_diam": '8"', "col_largo": 58,
        "m_marca": "KSB", "m_modelo": "UMA S 45/21", "m_serie": "EJEMPLO-0002", "m_hp": 60, "m_kw": 45, "m_rpm": 2894,
        "m_v": 380, "m_in": 93.7, "arranque": "Estrella-Triángulo",
        "cab_lineas": 2, "cab_largo": 64, "cab_tipo": "Plano drincable", "cab_seccion": "3x16 mm²", "cab_seccion2": "3x16 mm²", "mufa": "BCH",
        "int_aut": 140, "rele_t": 54, "rele_asim": 5, "temporizador": 5, "prot_nivel": "Electrodos", "horometro": 0, "r_tierra": 4.2, "giro": "Sí",
        "v12": 390.5, "v23": 392.3, "v31": 398.8, "v1n": 228.8, "v2n": 224.8, "v3n": 229.4,
        "i1": 80.9, "i2": 81.5, "i3": 92.9,
        "megger_v": 1000, "megger_max": 2000, "a12": "INF", "a23": 2000, "a31": 2000, "a1t": 2000, "a2t": 2000, "a3t": 2000,
        "prof_pozo": 73, "diam_pozo": '12"', "n_est": 1.30, "aforo_diam": '8"', "agua": "Turbia que aclara",
        "obs": "Al inicio agua turbia, aclaró con el tiempo.",
    }
    pos = {}
    for rr in range(6, D_LAST + 1):
        pass
    for k, v in ej.items():
        ref = wb.defined_names[k].attr_text.split("!")[1].replace("$", "")
        D[ref] = v
    D[wb.defined_names["a12"].attr_text.split("!")[1].replace("$", "")].comment = Comment(
        "Ejemplo: si el megger marca infinito se escribe INF (sobre la escala del instrumento).", "Bombas Chile")
    niveles = [13.02, 13.09, 13.15, 13.2, 13.26, 13.22, 13.28, 13.34, 13.39, 13.39, 13.38, 13.41]
    niveles = [11.11, 12.91] + niveles
    # times 1..10, 15,20,25,30
    for k, n in enumerate(niveles):
        P.cell(row=P0 + 1 + k, column=2, value=n)
    for k, n in enumerate([13.41, 6.10, 4.20, 3.05, 2.40, 2.02, 1.80, 1.66, 1.55, 1.48, 1.43]):   # 0..10 min
        R.cell(row=5 + k, column=2, value=n)
    B["A5"] = datetime.date(2026, 11, 24); B["B5"] = "Puesta en marcha del equipo y prueba de bombeo de 30 minutos."

# ---------------- Protección ----------------
from openpyxl.styles import Protection
from openpyxl.workbook.protection import WorkbookProtection
PWD = "bombaschile"
L.sheet_state = "veryHidden"
for ws in wb.worksheets:
    for row_ in ws.iter_rows():
        for c in row_:
            if c.fill is not None and c.fill.fgColor is not None and str(c.fill.fgColor.rgb).endswith("FFF2CC"):
                c.protection = Protection(locked=False)
    ws.protection.sheet = True
    ws.protection.password = PWD
    ws.protection.selectLockedCells = False
    ws.protection.selectUnlockedCells = False
wb.security = WorkbookProtection(workbookPassword=PWD, lockStructure=True)
wb.save(OUT)
print("ok", OUT)
