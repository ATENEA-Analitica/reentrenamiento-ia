"""Oferta: recursos educativos abiertos (REA) frente a la demanda.

Implementa la guia de busqueda y evaluacion de REA de Academia Atenea. Los
agentes buscadores (.claude/agents/buscador-rea.md) dejan un JSON por area en
oferta/rea/busquedas/. Este modulo los une y escribe los dos entregables que
pide la guia, mas el cruce con la demanda:

  oferta/rea/rea_inteligencia_artificial.csv   columnas y orden de la guia
  oferta/rea/documento_ejecutivo.txt           resumen, hallazgos, calidad, metodologia
  informes/datos/oferta.json                   cruce con los temas de demanda (tablero e informe)

La clasificacion de cada recurso (tema de demanda, competencia, nivel) es de
lectura: la hizo el buscador al abrir el recurso y no ha tenido revision del
equipo pedagogico.
"""
from __future__ import annotations

import csv
import json
import re
from collections import Counter

from . import config
from .texto import normalizar

REA = config.RAIZ / "oferta" / "rea"
BUSQUEDAS = REA / "busquedas"
DATOS = config.RAIZ / "informes" / "datos"

COLUMNAS = ["URL", "Título", "Institución", "País", "Tipo_Recurso", "Temas_Específicos", "Idioma",
            "Fecha_Publicación", "Calidad", "Fecha_Búsqueda", "Observaciones"]
AREAS_GUIA = ["Ciencia y análisis de datos", "Machine learning y modelado", "Programación y sistemas",
              "Ciberseguridad y privacidad"]
COMPETENCIAS = ["Planificación y diseño digital", "Gobernanza y uso de los datos", "Gestión y ejecución digital"]
LATAM = {"colombia", "mexico", "argentina", "chile", "peru", "brasil", "uruguay", "ecuador", "costa rica",
         "bolivia", "paraguay", "venezuela", "panama", "guatemala", "cuba", "republica dominicana",
         "el salvador", "honduras", "nicaragua", "america latina", "latinoamerica", "regional"}
GENERAL = "general: alfabetización en IA"


def _lista(v) -> list[str]:
    if v is None:
        return []
    if isinstance(v, str):
        v = re.split(r"\s*;\s*", v)
    return [str(x).strip() for x in v if str(x).strip()]


def _url(u: str) -> str:
    return re.sub(r"[#?].*$", "", (u or "").strip()).rstrip("/").lower()


def _region(pais: str) -> str:
    p = normalizar(pais or "")
    if "colombia" in p:
        return "Colombia"
    if any(x in p for x in LATAM):
        return "Resto de América Latina"
    if "espana" in p:
        return "España"
    return "Internacional"


TIPOS = [  # el primero que coincide; los buscadores describen el tipo con texto libre
    ("Simulador", r"simulador"),
    ("Video", r"^video|curso en video|en video"),
    ("Ruta o módulo interactivo", r"ruta de aprendizaje|modulo|microcurso|interactiv"),
    ("Curso en línea", r"curso|programa de formacion"),
    ("Tutorial o ejercicios con código", r"tutorial|ejercicios|repositorio"),
    ("Libro web", r"libro web"),
    ("Guía o material descargable", r"guia|pdf|paquete|caja de herramientas|unidad didactica|articulo|centro de formacion|coleccion"),
]


def _tipo(texto: str) -> str:
    n = normalizar(texto or "")
    return next((nombre for nombre, patron in TIPOS if re.search(patron, n)), "Otro")


def leer() -> dict:
    """Une las busquedas por area. Un recurso repetido se queda con su primera aparicion."""
    recursos, excluidos, busquedas, areas, vistos = [], [], [], [], set()
    for ruta in sorted(BUSQUEDAS.glob("*.json")):
        b = json.loads(ruta.read_text(encoding="utf-8"))
        area = b.get("area", ruta.stem)
        n_inc = 0
        for r in b.get("incluidos", []):
            clave = _url(r.get("URL", ""))
            if not clave or clave in vistos:
                continue
            vistos.add(clave)
            n_inc += 1
            recursos.append({
                **{c: str(r.get(c, "") or "").strip() for c in COLUMNAS},
                "area": area,
                "nivel": (r.get("nivel") or "sin dato").lower(),
                "horas": r.get("horas") if isinstance(r.get("horas"), (int, float)) else None,
                "certificado": r.get("certificado"),
                "temas_demanda": _lista(r.get("tema_demanda")),
                "competencia": r.get("competencia_unesco") or "",
                "usa_ia": bool(r.get("usa_ia")),
                "region": _region(r.get("País", "")),
                "tipo": _tipo(r.get("Tipo_Recurso", "")),
                "pago_para_practicar": bool(re.search(
                    r"(hace falta|exige[n]?|requiere[n]?|con|usuario con) (una )?(excel con )?(licencia|suscripcion)( adicional)? (de|a) (microsoft|copilot|azure)",
                    normalizar(str(r.get("Observaciones", ""))))),
            })
        exc = b.get("excluidos", [])
        excluidos += [{**e, "area": area} for e in exc]
        busquedas += b.get("busquedas", [])
        areas.append({"area": area, "archivo": ruta.name, "busquedas": len(b.get("busquedas", [])),
                      "incluidos": n_inc, "revisados": n_inc + len(exc), "minutos": b.get("minutos"),
                      "vacios": b.get("vacios", []), "notas": b.get("notas", "")})
    return {"recursos": recursos, "excluidos": excluidos, "busquedas": busquedas, "areas": areas}


def _tema_corto(tema: str) -> str:
    return normalizar(re.sub(r"^IA (para|en) ", "", tema))


def cruce(recursos: list[dict]) -> list[dict]:
    """Por cada tema de demanda (potencial_ia.json), cuantos recursos lo atienden."""
    ruta = DATOS / "potencial_ia.json"
    if not ruta.exists():
        return []
    filas = []
    for t in json.loads(ruta.read_text(encoding="utf-8"))["temas"]:
        corto = _tema_corto(t["tema"])
        suyos = [r for r in recursos if any(normalizar(x) == corto or normalizar(x) in corto or corto in normalizar(x)
                                            for x in r["temas_demanda"])]
        con_ia = [r for r in suyos if r["usa_ia"]]
        inicial = [r for r in con_ia if r["nivel"] == "inicial"]
        if not suyos:
            estado = "sin recurso"
        elif not con_ia:
            estado = "solo sin IA"
        elif all(r["pago_para_practicar"] for r in con_ia):
            estado = "solo con herramienta de pago"
        elif sum(not r["pago_para_practicar"] for r in con_ia) < 3:
            estado = "cobertura escasa"
        else:
            estado = "con cobertura"
        filas.append({
            "tema": t["tema"], "pct_alto": t.get("pct_alto"), "vacantes_alto": t.get("vacantes_alto"),
            "nivel": t.get("nivel"), "recursos": len(suyos), "con_ia": len(con_ia), "con_ia_inicial": len(inicial),
            "con_ia_sin_pago": sum(not r["pago_para_practicar"] for r in con_ia),
            "calidad_a": sum(r["Calidad"].upper().startswith("A") for r in con_ia), "estado": estado,
            "titulos": [f'{r["Título"]} ({r["Institución"]})' for r in sorted(con_ia or suyos, key=lambda r: r["Calidad"])[:4]],
        })
    return filas


def _cuenta(valores) -> list[list]:
    return [[k, v] for k, v in Counter(valores).most_common()]


def resumen(d: dict) -> dict:
    rec = d["recursos"]
    revisados = len(rec) + len(d["excluidos"])
    generales = [r for r in rec if any(normalizar(x).startswith("general") for x in r["temas_demanda"])]
    return {
        "nota": ("Primera búsqueda de recursos educativos abiertos con la guía de Academia Atenea. La clasificación "
                 "de cada recurso es de lectura y no ha sido revisada por el equipo pedagógico. Que exista un recurso "
                 "abierto no significa que Academia Atenea ya lo ofrezca."),
        "fecha_busqueda": max((r["Fecha_Búsqueda"] for r in rec), default=""),
        "total": len(rec), "revisados": revisados,
        "tasa_validacion": round(100 * len(rec) / revisados, 1) if revisados else None,
        "busquedas": len(d["busquedas"]),
        "minutos": sum(a["minutos"] or 0 for a in d["areas"]),
        "areas": d["areas"],
        "por_tipo": _cuenta(r["tipo"] for r in rec),
        "pago_para_practicar": sum(r["pago_para_practicar"] for r in rec),
        "por_region": _cuenta(r["region"] for r in rec),
        "por_pais": _cuenta(r["País"] for r in rec),
        "por_calidad": _cuenta(r["Calidad"][:1].upper() for r in rec),
        "por_nivel": _cuenta(r["nivel"] for r in rec),
        "por_competencia": [[c, sum(r["competencia"] == c for r in rec)] for c in COMPETENCIAS],
        "por_area": _cuenta(r["area"] for r in rec),
        "instituciones": _cuenta(r["Institución"] for r in rec)[:12],
        "usa_ia": sum(r["usa_ia"] for r in rec),
        "alfabetizacion_general": len(generales),
        "con_horas": sum(r["horas"] is not None for r in rec),
        "cruce": cruce(rec),
        "recursos": rec,
        "excluidos": d["excluidos"],
    }


def _csv(rec: list[dict]):
    with (REA / "rea_inteligencia_artificial.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNAS, extrasaction="ignore")
        w.writeheader()
        w.writerows(sorted(rec, key=lambda r: (r["Calidad"], r["area"], r["Título"])))
    extra = ["area", "tipo", "pago_para_practicar", "nivel", "horas", "certificado", "temas_demanda", "competencia", "usa_ia", "region"]
    with (REA / "rea_clasificacion.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["URL", "Título", *extra])
        for r in rec:
            w.writerow([r["URL"], r["Título"], *("; ".join(r[c]) if isinstance(r[c], list) else r[c] for c in extra)])


def _linea(pares) -> str:
    return "; ".join(f"{k}: {v}" for k, v in pares) or "sin datos"


def ejecutivo(s: dict) -> str:
    rec = s["recursos"]
    mejores = sorted(rec, key=lambda r: (r["Calidad"], not r["usa_ia"], r["region"] != "Colombia"))[:5]
    t = ["GUÍA DE BÚSQUEDA DE RECURSOS EDUCATIVOS ABIERTOS EN INTELIGENCIA ARTIFICIAL",
         "Documento ejecutivo. Academia Atenea, Agencia Distrital Atenea",
         f"Fecha de búsqueda: {s['fecha_busqueda']}", "",
         "RESUMEN EJECUTIVO",
         f"Total de recursos incluidos: {s['total']} de {s['revisados']} revisados.",
         f"Distribución por tipo de recurso. {_linea(s['por_tipo'])}.",
         f"Distribución por país o región. {_linea(s['por_region'])}.",
         "Recursos destacados:"]
    t += [f"  {i}. {r['Título']} ({r['Institución']}, {r['País']}). {r['Observaciones']}" for i, r in enumerate(mejores, 1)]
    t += ["", "HALLAZGOS POR CATEGORÍA"]
    for tipo, n in s["por_tipo"]:
        suyos = [r for r in rec if r["tipo"] == tipo]
        t.append(f"{tipo} ({n}). " + "; ".join(f"{r['Título']} ({r['Institución']})" for r in suyos[:6])
                 + (f"; y {n - 6} más" if n > 6 else "") + ".")
    t += ["", "ANÁLISIS DE CALIDAD",
          f"Recursos por calidad. {_linea(s['por_calidad'])}.",
          f"Instituciones más representadas. {_linea(s['instituciones'][:8])}.",
          f"Por nivel. {_linea(s['por_nivel'])}.",
          f"Por área de competencia. {_linea(s['por_competencia'])}.",
          f"Recursos que enseñan a usar o construir IA: {s['usa_ia']} de {s['total']}.",
          f"Recursos de lectura libre cuya práctica exige una herramienta de pago: {s['pago_para_practicar']}.",
          "", "COBERTURA FRENTE A LA DEMANDA LABORAL",
          "Temas de formación que salen de las 90.563 vacantes del Servicio Público de Empleo, con los recursos "
          "abiertos que enseñan a hacer esa tarea con IA:"]
    t += [f"  {c['tema']} ({c['pct_alto']} % de las vacantes): {c['con_ia']} con IA, {c['con_ia_inicial']} de nivel "
          f"inicial, {c['con_ia_sin_pago']} sin herramienta de pago. Estado: {c['estado']}." for c in s["cruce"]]
    t += ["", "OBSERVACIONES Y RECOMENDACIONES", "Por área de búsqueda:"]
    for a in s["areas"]:
        t.append(f"  {a['area']}: {a['incluidos']} incluidos de {a['revisados']} revisados. {a['notas']}".rstrip())
        t += [f"    Vacío: {v}" for v in a["vacios"]]
    t += ["", "Recursos prometedores que se excluyeron y por qué:"]
    t += [f"  {e.get('Título') or e.get('URL')}: {e.get('motivo', '')}" for e in s["excluidos"]]
    if s.get("lectura"):
        t += ["", "Lecturas candidatas, para discutir con el equipo:"]
        t += [f"  {i}. {a}. {b}" for i, (a, b) in enumerate(s["lectura"]["lecturas"], 1)]
        t += ["", "Preguntas o ambigüedades que requieren validación del equipo:"]
        t += [f"  {i}. {q}" for i, q in enumerate(s["lectura"]["preguntas"], 1)]
    t += ["", "METODOLOGÍA",
          f"Búsquedas web realizadas: {s['busquedas']}.",
          "Criterios aplicados: los de la guía (español, fuente institucional verificable, acceso libre, contenido "
          "didáctico, exclusiones estrictas). Ventana de fechas: 2020 a 2026, porque la guía dice «últimos cinco "
          "años (2020 a 2025)» y está fechada en 2026; es una ambigüedad por validar con el equipo.",
          "Además de las cuatro áreas temáticas de la guía se probó una quinta, IA de uso general aplicada al "
          "trabajo de oficina y a los oficios, porque ahí está la demanda de las vacantes. Es una ampliación "
          "propuesta, no una decisión.",
          f"Tasa de validación: {s['tasa_validacion']} % (incluidos sobre revisados).",
          f"Tiempo aproximado de búsqueda: {s['minutos']} minutos, sumando las áreas.",
          "Cada recurso incluido se abrió para comprobar URL, idioma, gratuidad, institución y fecha. La búsqueda "
          "la hicieron agentes de IA; falta la revisión del equipo pedagógico."]
    return "\n".join(t) + "\n"


def construir() -> dict:
    s = resumen(leer())
    lec = DATOS / "oferta_lectura.json"
    if lec.exists():
        s["lectura"] = json.loads(lec.read_text(encoding="utf-8"))
    REA.mkdir(parents=True, exist_ok=True)
    _csv(s["recursos"])
    (REA / "documento_ejecutivo.txt").write_text(ejecutivo(s), encoding="utf-8")
    (DATOS / "oferta.json").write_text(json.dumps(s, ensure_ascii=False, indent=1), encoding="utf-8")
    return s


def verificar() -> list[str]:
    """Comprobaciones baratas para el CI: los datos publicados se pueden leer y el CSV cumple la guia."""
    errores = []
    for ruta in sorted(DATOS.glob("*.json")) + sorted(BUSQUEDAS.glob("*.json")):
        try:
            json.loads(ruta.read_text(encoding="utf-8"))
        except ValueError as e:
            errores.append(f"{ruta.name}: no es JSON válido ({e})")
    ruta = REA / "rea_inteligencia_artificial.csv"
    if ruta.exists():
        with ruta.open(encoding="utf-8-sig", newline="") as f:
            filas = list(csv.reader(f))
        if filas[0] != COLUMNAS:
            errores.append(f"{ruta.name}: las columnas no son las de la guía, en su orden")
        for i, fila in enumerate(filas[1:], 2):
            r = dict(zip(COLUMNAS, fila))
            if not r["URL"].startswith("http"):
                errores.append(f"{ruta.name}, fila {i}: URL sin esquema")
            if r["Calidad"][:1].upper() not in {"A", "B", "C"}:
                errores.append(f"{ruta.name}, fila {i}: calidad fuera de A, B o C")
            if not r["Observaciones"]:
                errores.append(f"{ruta.name}, fila {i}: sin justificación en Observaciones")
    return errores
