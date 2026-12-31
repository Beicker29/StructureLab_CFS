"""Spanish words of the report: names of checks, states and data, number format, and the messages of the engine."""
import math
import re
from typing import Any

STATUS_TEXT = {"PASS": "CUMPLE", "FAIL": "NO CUMPLE", "INCOMPLETE": "INCOMPLETO", "NOT_APPLICABLE": "NO APLICA",
               "OUT_OF_METHOD_SCOPE": "FUERA DEL ALCANCE DEL MÉTODO"}

# check -> (name, unit of the demand, symbol of the demand); an interaction has no unit: its demand is a left-hand side
CHECKS = {
    "compression": ("Compresión axial", "kN", "Pu"),
    "tension": ("Tracción axial", "kN", "Tu"),
    "flexure_x": ("Flexión sobre x (M3)", "kN·m", "Mux"),
    "flexure_y": ("Flexión sobre y (M2)", "kN·m", "Muy"),
    "shear_y": ("Cortante en el alma (V2)", "kN", "Vuy"),
    "shear_x": ("Cortante en las alas (V3)", "kN", "Vux"),
    "web_crippling": ("Web crippling (carga concentrada en el alma)", "kN", "Pw"),
    "torsion": ("Torsión: bimomento", "kN·m²", "Bu"),
    "interaction_H1": ("Interacción H1: axial y flexión", "–", ""),
    "interaction_H2_web": ("Interacción H2: M3 y V2", "–", ""),
    "interaction_H2_flanges": ("Interacción H2: M2 y V3", "–", ""),
    "interaction_H3": ("Interacción H3: flexión y web crippling", "–", ""),
    "interaction_H4": ("Interacción H4: flexión y torsión", "–", ""),
    "interaction_PMB": ("Axial, flexión y torsión (criterio del proyecto)", "–", ""),
}
SHAPES = {"C_LIPPED": "C con labio", "Z_LIPPED": "Z con labio"}
ELEMENTS = {"lip": "Labio", "flange": "Ala", "web": "Alma", "web_strip": "Franja de alma junto a la perforación"}
MODES = {"flexural_x": "flexión sobre x", "flexural_y": "flexión sobre y", "flexural_torsional": "flexotorsión",
         "torsional": "torsión", "flexural_minor_principal": "flexión sobre el eje principal menor"}
BENDING = {"flexure_x": "flexión sobre x", "flexure_y_tips_compression": "flexión sobre y con los labios en compresión",
           "flexure_y_web_compression": "flexión sobre y con el alma en compresión"}
NO_DISTORTIONAL = ("No ocurre: los modos distorsionales puros no tienen carga crítica positiva en ninguna semionda (franjas finitas). "
                   "No limita la resistencia (M8-10; Commentary del Apéndice 2, p. 2-2).")
Z_BIMOMENT = ("Bn = By no considera el pandeo (M8-8). En una Z, si el bimomento comprime los labios, la resistencia real puede ser menor. "
              "Un estudio preliminar del proyecto, sin contrastar, dio con las Ecs. G8.1-3 a G8.1-6 (p. 68), que la norma permite y no "
              "exige, menos que By en 21 de las 49 Z del catálogo, hasta 31 % menos (Fy = 340 MPa).")
CAPPED_FCRD = ("Con el espesor reducido tr, Fcrd saldría mayor que sin perforaciones: tr baja la rigidez elástica del alma y también la "
               "geométrica, que divide. Se toma el valor sin perforaciones (M9-11). El tope es del proyecto: 2.3.3.3 no lo da.")
HOLE_SHAPES = {"circular": "circulares", "slotted": "alargadas con extremos redondos", "rectangular": "rectangulares"}
HALF_WAVELENGTHS = {"minimum": "mínimo de la curva de pandeo", "input": "declarada en la plantilla",
                    "lower_bound": "cota inferior: sin mínimo local hasta la mayor dimensión",
                    "constrained": "modos distorsionales puros (método restringido)",
                    "hole": "la longitud de la perforación: sin mínimo menor que ella"}
LOAD_CASES = {"EOF": "extremo, un ala (EOF)", "IOF": "interior, un ala (IOF)", "ETF": "extremo, dos alas (ETF)",
              "ITF": "interior, dos alas (ITF)"}
STATES = {
    "D2": "D2, fluencia de la sección bruta", "D3": "D3, rotura de la sección neta",
    "E2": "E2, fluencia y pandeo global", "E3": "E3, pandeo local", "E4": "E4, pandeo distorsional",
    "F2": "F2, fluencia y pandeo global", "F3": "F3, pandeo local", "F4": "F4, pandeo distorsional",
}
LIMITS = {  # rows of Table B4.1-1 and of the tables of G5
    "w_t": ("w/t", "alma comprimida"), "b_t": ("b/t", "ala con labio, comprimida"), "d_t": ("d/t", "labio comprimido"),
    "h_t": ("h/t", "alma en flexión"), "h_t_shear": ("h/t", "alma sin rigidizar, en cortante"), "R_t": ("R/t", "radio interior"),
    "do_bo": ("do/bo", "labio respecto al ala"), "Fy": ("Fy (MPa)", "fluencia nominal"), "N_t": ("N/t", "longitud de apoyo"),
    "N_h": ("N/h", "longitud de apoyo"), "N_mm": ("N (mm)", "longitud de apoyo"), "depth_mm": ("H (mm)", "altura del perfil"),
    "D_w": ("D/w", "labio respecto al ancho plano del ala"), "theta": ("θ (°)", "ángulo del labio"),
    "end_distance_h": ("distancia al extremo / h", "apoyo interior sobre dos alas"),
    # web holes: G3, G6, 1.1.1 and 1.1.3
    "dh_h": ("dh/h", "perforación respecto al alma plana"), "dh_H": ("dh/wo", "perforación respecto a la altura total"),
    "dh_mm": ("dh (mm)", "profundidad de la perforación"), "Lh_mm": ("Lh (mm)", "longitud de la perforación"),
    "Lh_dh": ("Lh/dh", "proporción de la perforación"), "Lh_a": ("Lh/a", "longitud respecto a a"),
    "hole_clear_mm": ("s − Lh (mm)", "separación libre entre perforaciones"), "hole_s_mm": ("s (mm)", "separación entre centros"),
    "hole_radius_t": ("radio/t", "radio de esquina de la perforación"), "hole_end_mm": ("distancia al extremo (mm)", "primera perforación"),
}
SECTION_PROPERTIES = (  # (key, symbol, unit, name)
    ("A", "Ag", "mm²", "Área bruta"), ("Ix", "Ix", "mm⁴", "Inercia sobre x"), ("Iy", "Iy", "mm⁴", "Inercia sobre y"),
    ("Ixy", "Ixy", "mm⁴", "Producto de inercia"), ("I2", "I2", "mm⁴", "Inercia principal menor"),
    ("Sx", "Sx", "mm³", "Módulo elástico sobre x"),
    ("Sy_tip", "Sy,labio", "mm³", "Módulo elástico sobre y, fibra de los labios"),
    ("Sy_web", "Sy,alma", "mm³", "Módulo elástico sobre y, fibra del alma"), ("Zx", "Zx", "mm³", "Módulo plástico sobre x"),
    ("Zy", "Zy", "mm³", "Módulo plástico sobre y"), ("rx", "rx", "mm", "Radio de giro sobre x"),
    ("ry", "ry", "mm", "Radio de giro sobre y"), ("ro", "ro", "mm", "Radio polar de giro, centro de cortante"),
    ("xcent", "xc", "mm", "Centroide desde el alma (en la Z, a la fibra extrema)"),
    ("xo", "xo", "mm", "Centro de cortante desde el centroide"), ("j_asym", "j", "mm", "Propiedad de asimetría"),
    ("J", "J", "mm⁴", "Constante de torsión"), ("Cw", "Cw", "mm⁶", "Constante de alabeo"),
    ("wn_max", "ωn,máx", "mm²", "Coordenada sectorial normalizada máxima"),
)

# message of the engine or of the importer (regular expression) -> Spanish; the groups keep their numbers and names
MESSAGES: tuple[tuple[str, str], ...] = (
    (r"elastic buckling is not available", "No hay cargas críticas elásticas."),
    (r"elastic (global|local|distortional) buckling is not available", r"No hay carga crítica de pandeo \1."),
    (r"elastic web_at_hole buckling is not available", "No hay cortante crítico en la perforación."),
    (r"elastic buckling needs (.+)", r"Al pandeo elástico le falta: \1."),
    (r"Mcrd with the web in compression is outside Appendix 2\.3\.3\.2\(b\) \(D8\)",
     "El Apéndice 2.3.3.2(b) no cubre el distorsional con el alma en compresión (D8)."),
    (r"Mcrd of the Z about the y-axis is outside Appendix 2\.3\.3\.2 \(D8\)",
     "El Apéndice 2.3.3.2 no cubre el distorsional de la Z sobre y (D8); sí con franjas finitas."),
    (r"Mcre of the Z about the y-axis needs .+", "El pandeo global de la Z sobre y necesita una solución numérica (D8)."),
    (r"Mcrl of the Z about the y-axis is not implemented \(D8\)",
     "El pandeo local de la Z sobre y solo se calcula con franjas finitas (D8)."),
    (r"lip under stress gradient with tension is not implemented", "No está implementado el labio con gradiente y tracción."),
    (r"finite strip buckling needs the optional extra \[fsm\]: .+", "Las franjas finitas necesitan el extra opcional [fsm] (M8-1)."),
    (r"the finite strip analysis finds no distortional mode",
     "Las franjas finitas no encuentran un modo distorsional: ni la curva ni los modos distorsionales puros tienen mínimo (M8-3)."),
    (r"Appendix 1 does not give the effective width of a flange with a lip under stress gradient: .+",
     "El Apéndice 1 no da el ancho efectivo de un ala con labio bajo gradiente de esfuerzos: el ancho efectivo no cubre la flexión "
     "sobre y (M7-1). La resistencia sale por DSM."),
    (r"the edge stiffener is outside Table 1\.3-1 \(p\. 1-13\)", "El labio está fuera de la Tabla 1.3-1 (p. 1-13)."),
    (r"the neutral axis of the effective section did not converge", "El eje neutro de la sección efectiva no convergió."),
    (r"flexure of the Z about the y-axis is outside the analytical scope \(D8\)",
     "La flexión de la Z sobre y está fuera de las soluciones analíticas (D8)."),
    (r"which side of the C a positive ETABS M2 compresses is not declared",
     "Falta declarar qué lado de la C comprime un M2 positivo de ETABS (ET-2)."),
    (r"Chapter F needs the member loaded through the shear center .+",
     "Falta declarar que el miembro se carga por el centro de cortante o tiene la torsión impedida (capítulo F, p. 48)."),
    (r"the member is not restrained against twisting: bending needs the bimoment of the case .+",
     "El miembro puede girar: la flexión necesita el bimomento del caso (H4, p. 73; M8-15)."),
    (r"the member can twist and the case has no bimoment: .+",
     "El miembro puede girar y la tabla de bimomentos no tiene este caso (M8-7). Un bimomento nulo se escribe como 0."),
    (r"G8\.2 \(torsion shear strength\) is reserved: .+",
     "G8.2 está reservado: falta declarar que los cortantes de la torsión se comprobaron por separado (A1.2.6, p. 2; M8-16)."),
    (r"([EF]3\.[12]) needs (Pne|Mne|Fn) from ([EF]2(?:\.[12])?)", r"\1 necesita \2 de \3."),
    (r"(λ[ℓd]) > 5: Eq\. (\S+) does not apply .+", r"\1 > 5: la Ec. \2 no aplica y no se extrapola (D13)."),
    (r"member outside Table B4\.1-1 for the Direct Strength Method; .+",
     "El miembro no cumple la Tabla B4.1-1 para DSM; B4.2 no se automatiza (D12)."),
    (r"member outside Table B4\.1-1 for the Effective Width Method; .+",
     "El miembro no cumple la Tabla B4.1-1 para ancho efectivo; B4.2 no se automatiza (D12)."),
    (r"D3 needs the net area.+", "Falta el área neta para D3 (M5-3)."),
    (r"B1 needs the unbraced length in the plane of bending, (L[xy])", r"B1 necesita la longitud \1, en el plano de flexión (M6-1)."),
    (r"compression with bending needs second-order moments .+",
     "Falta declarar si el análisis de ETABS incluye P-Δ y P-δ o solo P-Δ (M6-1)."),
    (r"the interaction needs component strengths that are not available", "Falta la resistencia de una de sus componentes."),
    (r"a component of the interaction is outside the scope of the method", "Una de sus componentes está fuera del alcance del método."),
    (r"the points where loads or reactions bear on the flange are not declared.+",
     "Faltan los puntos donde una carga o reacción se apoya sobre el ala (M5-2)."),
    (r"Pw cannot be read from ETABS at the bearing point", "No se puede leer Pw de ETABS en el punto de apoyo (M5-1)."),
    (r"bearing point outside the limits of Table (G5-\d) \((p\. \d+)\)",
     r"El punto de apoyo no cumple los límites de la Tabla \1 (\2; M5-7)."),
    (r"AISI S100-24 chapter (\S+) is not implemented yet \(milestone (M\d)\)", r"El capítulo \1 no está implementado (hito \2)."),
    (r"section '(.+)' has no t_design_mm in Sections\.xlsx", r"El perfil \1 no tiene espesor de diseño en el catálogo."),
    (r"shape (\S+) is outside the current scope .+", r"La forma \1 está fuera del alcance actual (DC-9)."),
    (r"([CZ]_LIPPED) needs (.+)", r"A la sección \1 le falta: \2."),
    (r"material '(.+)' cannot be validated against A3\.1\.1", r"El acero \1 no se puede validar contra A3.1.1: faltan datos (D15)."),
    (r"material '(.+)' is outside A3\.1\.1; .+",
     r"El acero \1 no cumple A3.1.1; las restricciones de A3.1.2 y A3.1.3 no están automatizadas."),
    # web holes
    (r"web hole outside the limits of (.+)", r"La perforación no cumple los límites de \1 (M9-2)."),
    (r"the corner radius of the rectangular holes is needed: .+", "Falta el radio de esquina de las perforaciones rectangulares."),
    (r"the distance from the end of the member to the first hole is needed: .+",
     "Falta la distancia del extremo del miembro a la primera perforación."),
    (r"G3 needs the distance from the end of the member to the first hole, .+",
     "G3 necesita la distancia del extremo del miembro a la primera perforación (p. 58)."),
    (r"G3 covers the shear strength of C-section webs with holes, not of Z-sections \(M9-1\)",
     "G3 cubre el cortante de las C con perforaciones, no el de las Z (M9-1)."),
    (r"Appendix 1\.1\.3 covers C-section webs with holes, .+",
     "1.1.3 cubre el alma con perforaciones de las C, no de las Z: sin flexión por ancho efectivo (M9-1). La resistencia sale por DSM."),
    (r"G6 covers C-section webs with holes, not Z-sections \(M9-1\)", "G6 cubre las C con perforaciones, no las Z (M9-1)."),
    (r"G6 \(p\. 65\) only covers one-flange loading: .+",
     "G6 (p. 65) solo cubre la carga sobre un ala: no hay factor de reducción para dos alas (M9-1)."),
    (r"G6 needs the distance from the bearing edge to the nearest hole: .+",
     "G6 necesita la distancia del borde del apoyo a la perforación más cercana."),
    (r"a web hole within the bearing length requires a bearing stiffener .+",
     "Una perforación dentro de la longitud de apoyo exige un rigidizador de apoyo (G6, p. 65), que no está cubierto (M5-5)."),
    (r"the hole is longer than the distortional half-wavelength .+",
     "La perforación es más larga que la semionda distorsional (tr = 0, 2.3.3.3): las franjas finitas sin alma no están cubiertas; usar la "
     "solución analítica (M9-8)."),
    (r"the neutral axis of the effective section is in the compressed strip of the web, next to the hole",
     "El eje neutro de la sección efectiva cae en la franja comprimida del alma, junto a la perforación: 1.1.3 no cubre el caso."),
    # warnings of etabs.py
    (r"Combinations with a Condicion that AISI S100-24 LRFD does not treat here are skipped: (.+)\.",
     r"Se omiten combinaciones con una condición que el repositorio no trata: \1."),
    (r"(\d+) chosen combinations have no rows of the declared Unique Names .+",
     r"\1 combinaciones elegidas no tienen filas de estos elementos (son de otros miembros): se omiten."),
    (r"ETABS combinations not chosen \(.+?\)\): (.+)\.",
     r"Combinaciones de ETABS no elegidas (no son Última con Usar Sí y Condición Última): \1."),
    (r"ETABS combinations not chosen \(.+?\): (.+)\.",
     r"Combinaciones de ETABS no elegidas (no son Última con Usar Sí y Condición Última): \1."),
    (r"The declared Unique Names do not have the same length in ETABS \(last station: (.+)\); .+",
     r"Los elementos no tienen la misma longitud en ETABS (última estación: \1). El analista garantiza que forman un mismo miembro."),
    (r"ETABS shows concentrated loads or reactions along the web that web_crippling does not declare: (.+)\. Declare them .+",
     r"ETABS muestra cargas concentradas o reacciones que la plantilla no declara: \1. Declararlas si se apoyan sobre el ala (G1, p. 56)."),
    (r"(\d+) ETABS rows carry torsion T \(max \|T\| = (\S+) kN·m\), which no check uses: torsion enters .+",
     r"\1 filas de ETABS traen torsión T (máx. |T| = \2 kN·m), que ninguna comprobación usa: la torsión entra con el bimomento, y su "
     "cortante es el que la plantilla declara comprobado por separado (M8-16)."),
    (r"(\d+) ETABS rows carry torsion T \(max \|T\| = (\S+) kN·m\), which no check uses: the template .+",
     r"\1 filas de ETABS traen torsión T (máx. |T| = \2 kN·m), que ninguna comprobación usa: la plantilla no declara que el miembro puede "
     "girar (flexure.twisting_prevented: false; M8-15)."),
    (r"The bimoment table has combinations that are not evaluated: (.+)\.",
     r"La tabla de bimomentos trae combinaciones que no se evalúan: \1."),
    (r"(\d+) of (\d+) ETABS rows have no bimoment in the table: .+",
     r"\1 de \2 filas de ETABS no tienen bimomento en la tabla: su torsión queda INCOMPLETA. Un bimomento nulo se escribe como 0 (M8-13)."),
    (r"(\d+) combinations come as Max and Min envelopes: .+",
     r"\1 combinaciones vienen como envolventes Max y Min. Cada fila se comprueba con sus propios P, M y V, sin cruzarlas (M6-2). ETABS "
     "envuelve cada fuerza por separado, así que los valores de una misma fila pueden no ser simultáneos."),
)
_WORDS = {"global": "global", "local": "local", "distortional": "distorsional"}


def translate(message: str) -> str:
    """The message in Spanish; one without translation is shown as the engine wrote it, never dropped."""
    for pattern, spanish in MESSAGES:
        match = re.fullmatch(pattern, message)
        if match:
            text = match.expand(spanish)
            return re.sub(r"\bdistortional\b", _WORDS["distortional"], text)
    return message


def reason(error: dict[str, Any]) -> str:
    """Why a check has no result: the message and what its details name (missing data, component, violated limit)."""
    details = error.get("details", {})
    parts = [translate(error["message"])]
    if "buckling" in details:
        parts.append(reason(details["buckling"]))
    if "components" in details:
        parts.append("Sin resultado: " + ", ".join(CHECKS[name][0] for name in details["components"]) + ".")
    for item in details.get("violations", []):
        sign, limit = (">", item["limit"]) if "limit" in item else ("<", item["minimum"])
        parts.append(f"{LIMITS[item['variable']][0]} = {num(item['value'])} {sign} {num(limit)}.")
    missing = details.get("missing")
    if missing and not error["message"].startswith("elastic buckling needs"):
        parts.append("Dato que falta: " + (missing if isinstance(missing, str) else ", ".join(missing)) + ".")
    return " ".join(parts)


def num(value: float) -> str:
    """Five significant digits, without trailing zeros."""
    if value == 0:
        return "0"
    size = abs(value)
    if size >= 1e8 or size < 1e-4:
        return f"{value:.4e}"
    text = f"{value:.{max(0, 4 - math.floor(math.log10(size)))}f}"
    return text.rstrip("0").rstrip(".") if "." in text else text


def fmt(value: Any) -> str:
    """A table cell."""
    if value is None:
        return "–"
    if isinstance(value, bool):
        return "sí" if value else "no"
    return num(value) if isinstance(value, float) else str(value)
