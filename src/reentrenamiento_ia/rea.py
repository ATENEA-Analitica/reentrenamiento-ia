"""Oferta: recursos educativos abiertos (REA) frente a la demanda.

Implementa la guia de busqueda y evaluacion de REA de Academia Atenea. Los
agentes buscadores (.claude/agents/buscador-rea.md) dejan un JSON por area en
oferta/rea/busquedas/. Este modulo los une y escribe los dos entregables que
pide la guia, mas el cruce con la demanda:

  oferta/rea/rea_inteligencia_artificial.csv   los que enseñan IA, columnas y orden de la guia
  oferta/rea/rea_habilidades_de_base.csv       los que no enseñan IA, mismas columnas
  oferta/rea/cursos.csv, cursos.json           conjunto de datos completo, un registro por curso
  oferta/rea/cursos_metadatos.json, DICCIONARIO.md   ficha del conjunto y diccionario de campos
  oferta/rea/validacion.json                   resultado de volver a pedir cada direccion (reia validar)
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
CATALOGOS = REA / "catalogos"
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
    # la consulta se conserva: en muchos catalogos el curso se distingue por ?id=
    return re.sub(r"[?&]utm_[^&#]*", "", (u or "").strip()).rstrip("/").lower()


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


PAGO = (r"(hace falta|exige[n]?|requiere[n]?|con|usuario con) (una )?(excel con )?(licencia|suscripcion)( adicional)? "
        r"(de|a) (microsoft|copilot|azure)")
CONTENIDO = ["descripcion", "contenidos", "resultados_aprendizaje", "herramientas", "publico", "requisitos", "modalidad",
             "acceso", "licencia", "plataforma"]


def _registro(r: dict, area: str, pasada: int, archivo: str = "") -> dict:
    """Un recurso con los campos de la guia y los de clasificacion, venga de la pasada que venga."""
    pago = r.get("pago_para_practicar")
    if pago is None:
        pago = bool(re.search(PAGO, normalizar(str(r.get("Observaciones", "")))))
    cert = r.get("certificado")
    cert = {True: "gratuito", False: "no", None: "sin dato"}.get(cert, cert) if not isinstance(cert, str) else cert
    reg = {
        **{c: str(r.get(c, "") or "").strip() for c in COLUMNAS},
        "area": r.get("area_guia") or area, "pasada": pasada, "origen": area, "archivo": archivo,
        "verificacion": (r.get("verificacion") or "abierto").lower(),
        "nivel": (r.get("nivel") or "sin dato").lower(),
        "horas": r.get("horas") if isinstance(r.get("horas"), (int, float)) else None,
        "certificado": cert,
        "temas_demanda": _lista(r.get("tema_demanda")),
        "competencia": r.get("competencia_unesco") or "",
        "usa_ia": bool(r.get("usa_ia")),
        "region": _region(r.get("País", "")),
        "tipo": _tipo(r.get("Tipo_Recurso", "")),
        "pago_para_practicar": bool(pago),
    }
    from datetime import date
    if reg["Fecha_Búsqueda"] > date.today().isoformat():  # un buscador anotó el día siguiente
        reg["Fecha_Búsqueda"] = date.today().isoformat()
    for c in CONTENIDO:
        v = r.get(c)
        reg[c] = _lista(v) if c in ("contenidos", "resultados_aprendizaje", "herramientas") else (str(v).strip() if v else "")
    if not reg["acceso"]:
        reg["acceso"] = "sin dato"
    return reg


def leer() -> dict:
    """Une las dos pasadas. Un recurso repetido se queda con su primera aparicion.

    Pasada 1 (busquedas/): la guia al pie de la letra, cada recurso abierto.
    Pasada 2 (catalogos/): recorrido de catalogos, curso por curso.
    """
    recursos, excluidos, busquedas, areas, catalogos, vistos = [], [], [], [], [], {}

    def sumar(lista, area, pasada, archivo=""):
        n = 0
        for r in lista:
            clave = _url(r.get("URL", ""))
            titulo = normalizar(str(r.get("Título", "")))
            # repetido: misma direccion en otro archivo, o misma direccion y mismo titulo en este
            if not clave or (clave in vistos and (vistos[clave][0] != archivo or titulo in vistos[clave][1])):
                continue
            vistos.setdefault(clave, (archivo, set()))[1].add(titulo)
            recursos.append(_registro(r, area, pasada, archivo))
            n += 1
        return n

    for ruta in sorted(BUSQUEDAS.glob("*.json")):
        b = json.loads(ruta.read_text(encoding="utf-8"))
        area = b.get("area", ruta.stem)
        n_inc = sumar(b.get("incluidos", []), area, 1, ruta.name)
        exc = b.get("excluidos", [])
        excluidos += [{**e, "area": area} for e in exc]
        busquedas += b.get("busquedas", [])
        areas.append({"area": area, "archivo": ruta.name, "busquedas": len(b.get("busquedas", [])),
                      "incluidos": n_inc, "revisados": n_inc + len(exc), "minutos": b.get("minutos"),
                      "vacios": b.get("vacios", []), "notas": b.get("notas", "")})
    for ruta in sorted(CATALOGOS.glob("*.json")):
        b = json.loads(ruta.read_text(encoding="utf-8"))
        nombre = b.get("catalogo", ruta.stem)
        antes = len(recursos)
        n_inc = sumar(b.get("cursos", []), nombre, 2, ruta.name)
        suyos = recursos[antes:]
        catalogos.append({"catalogo": nombre, "archivo": ruta.name, "como_se_recorrio": b.get("como_se_recorrio", ""),
                          "cursos_en_el_catalogo": b.get("cursos_en_el_catalogo"), "incluidos": n_inc,
                          "abiertos": sum(r["verificacion"] == "abierto" for r in suyos),
                          "descartados": len(b.get("descartados", [])), "busquedas": len(b.get("busquedas", [])),
                          "minutos": b.get("minutos"), "no_se_pudo_recorrer": b.get("no_se_pudo_recorrer", []),
                          "notas": b.get("notas", "")})
    from . import academia

    recursos = academia.integrar(recursos)
    ruta = REA / "temas_cursos.json"
    if ruta.exists():  # los buscadores etiquetaron con una lista cerrada: mandan los temas que salieron de las vacantes
        temas = json.loads(ruta.read_text(encoding="utf-8"))
        for r in recursos:
            general = [t for t in r["temas_demanda"] if normalizar(t).startswith("general")]
            r["temas_demanda"] = temas.get(_id(r["URL"], r["Título"]), []) + general
    for c in catalogos:  # lo que quedó de cada catálogo después de fundir los cursos de la casa
        suyos = [r for r in recursos if r["archivo"] == c["archivo"]]
        c.update(incluidos=len(suyos), abiertos=sum(r["verificacion"] == "abierto" for r in suyos))
    for a in areas:
        a["incluidos"] = sum(r["archivo"] == a["archivo"] for r in recursos)
    return {"recursos": recursos, "excluidos": excluidos, "busquedas": busquedas, "areas": areas, "catalogos": catalogos}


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
            "con_ia_abiertos": sum(r["verificacion"] == "abierto" for r in con_ia),
            "calidad_a": sum(r["Calidad"].upper().startswith("A") for r in con_ia), "estado": estado,
            "titulos": [f'{r["Título"]} ({r["Institución"]})' for r in sorted(con_ia or suyos, key=lambda r: r["Calidad"])[:4]],
        })
    return filas


def _calidad(t: str) -> str:
    return t[:1].upper() if t[:1].upper() in {"A", "B", "C"} else "sin calificar"


def _cuenta(valores) -> list[list]:
    return [[k, v] for k, v in Counter(valores).most_common()]


def resumen(d: dict) -> dict:
    rec = d["recursos"]
    primera = [r for r in rec if r["pasada"] == 1]
    revisados = len(primera) + len(d["excluidos"])  # la tasa de validacion de la guia solo aplica a la primera pasada
    generales = [r for r in rec if any(normalizar(x).startswith("general") for x in r["temas_demanda"])]
    return {
        "nota": ("Recursos educativos abiertos y cursos gratuitos en español, buscados con la guía de Academia Atenea "
                 "en dos pasadas: una al pie de la letra, abriendo cada recurso, y otra recorriendo catálogos curso por "
                 "curso. La clasificación es de lectura y no ha sido revisada por el equipo pedagógico. Los cursos de "
                 "Academia Atenea se tomaron de su matriz y van marcados; los demás son de otras entidades."),
        "fecha_busqueda": max((r["Fecha_Búsqueda"] for r in rec), default=""),
        "total": len(rec), "revisados": revisados, "primera_pasada": len(primera),
        "segunda_pasada": sum(r["pasada"] == 2 for r in rec), "matriz_academia": sum(r["pasada"] == 3 for r in rec),
        "academia": {
            "consulta": max((r["Fecha_Búsqueda"] for r in rec if r["pasada"] == 3), default=""),
            "total": sum(r["academia"] != "no" for r in rec), "por_grupo": _cuenta(r["academia"] for r in rec if r["academia"] != "no"),
            "en_catalogo": _cuenta(f'{r["academia"]}|{r["en_catalogo"]}' for r in rec if r["academia"] != "no"),
            "seleccion_por_eje": _cuenta(r["eje"] for r in rec if r["academia"] == "selección TIC"),
            "rutas": _cuenta(r["ruta"] for r in rec if r["ruta"]),
            "ia": _cuenta(r["academia"] for r in rec if r["academia"] != "no" and r["usa_ia"])},
        "tasa_validacion": round(100 * len(primera) / revisados, 1) if revisados else None,
        "busquedas": len(d["busquedas"]),
        "minutos": sum(a["minutos"] or 0 for a in d["areas"]),
        "areas": d["areas"], "catalogos": d["catalogos"],
        "por_verificacion": _cuenta(r["verificacion"] for r in rec),
        "por_acceso": _cuenta(r["acceso"] for r in rec),
        "con_contenidos": sum(bool(r["contenidos"]) for r in rec),
        "por_tipo": _cuenta(r["tipo"] for r in rec),
        "pago_para_practicar": sum(r["pago_para_practicar"] for r in rec),
        "por_region": _cuenta(r["region"] for r in rec),
        "por_pais": _cuenta(r["País"] for r in rec),
        "por_calidad": _cuenta(_calidad(r["Calidad"]) for r in rec),
        "por_nivel": _cuenta(r["nivel"] for r in rec),
        "por_competencia": [[c, sum(r["competencia"] == c for r in rec)] for c in COMPETENCIAS],
        "por_area": _cuenta(r["area"] for r in rec),
        "instituciones": _cuenta(r["Institución"] for r in rec)[:12],
        "usa_ia": sum(r["usa_ia"] for r in rec),
        "sin_ia": sum(not r["usa_ia"] for r in rec),
        "ia_por_pasada": [[p, sum(r["usa_ia"] for r in rec if r["pasada"] == p),
                           sum(not r["usa_ia"] for r in rec if r["pasada"] == p)] for p in (1, 2, 3)],
        "ia_por_verificacion": _cuenta(r["verificacion"] for r in rec if r["usa_ia"]),
        "ia_por_acceso": _cuenta(r["acceso"] for r in rec if r["usa_ia"]),
        "ia_por_region": _cuenta(r["region"] for r in rec if r["usa_ia"]),
        "alfabetizacion_general": len(generales),
        "con_horas": sum(r["horas"] is not None for r in rec),
        "cruce": cruce(rec),
        "recursos": rec,
        "excluidos": d["excluidos"],
    }


def _csv(rec: list[dict]):
    # Los cursos de la matriz de Academia no pasaron por la guia y no tienen calidad: no entran aqui.
    # Dos archivos con las columnas de la guia: los que enseñan IA y, aparte, los de habilidades de base sin IA.
    for nombre, con_ia in (("rea_inteligencia_artificial.csv", True), ("rea_habilidades_de_base.csv", False)):
        with (REA / nombre).open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=COLUMNAS, extrasaction="ignore")
            w.writeheader()
            w.writerows(sorted((r for r in rec if r["usa_ia"] == con_ia and r["Calidad"]),
                               key=lambda r: (r["pasada"], r["Calidad"], r["area"], r["Título"])))
    extra = ["academia", "en_catalogo", "aliado", "url_aliado", "eje", "ruta", "pasada", "verificacion", "area", "plataforma", "tipo", "acceso", "pago_para_practicar", "nivel", "horas",
             "modalidad", "certificado", "licencia", "temas_demanda", "competencia", "usa_ia", "region", "publico",
             "requisitos", "herramientas", "descripcion", "contenidos", "resultados_aprendizaje"]
    with (REA / "rea_clasificacion.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["URL", "Título", *extra])
        for r in rec:
            w.writerow([r["URL"], r["Título"], *("; ".join(r[c]) if isinstance(r[c], list) else r[c] for c in extra)])


def _linea(pares) -> str:
    return "; ".join(f"{k}: {v}" for k, v in pares) or "sin datos"


def ejecutivo(s: dict) -> str:
    rec = s["recursos"]
    mejores = sorted(rec, key=lambda r: (_calidad(r["Calidad"]), not r["usa_ia"], r["region"] != "Colombia"))[:5]
    t = ["GUÍA DE BÚSQUEDA DE RECURSOS EDUCATIVOS ABIERTOS EN INTELIGENCIA ARTIFICIAL",
         "Documento ejecutivo. Academia Atenea, Agencia Distrital Atenea",
         f"Fecha de búsqueda: {s['fecha_busqueda']}", "",
         "RESUMEN EJECUTIVO",
         f"Total de recursos incluidos: {s['total']}. Primera pasada, con la guía al pie de la letra: {s['primera_pasada']} de "
         f"{s['revisados']} revisados. Segunda pasada, recorriendo catálogos curso por curso: {s['segunda_pasada']}. "
         f"Matriz de Academia Atenea: {s['matriz_academia']} que no estaban en las pasadas.",
         f"Cursos de la casa: {s['academia']['total']} ({_linea(s['academia']['por_grupo'])}).",
         f"Verificación. {_linea(s['por_verificacion'])} (abierto: se abrió la página del curso; catalogo: datos de la ficha del catálogo).",
         f"Acceso. {_linea(s['por_acceso'])}.",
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
    if s["catalogos"]:
        t += ["", "Por catálogo recorrido en la segunda pasada:"]
        for c in s["catalogos"]:
            t.append(f"  {c['catalogo']}: {c['incluidos']} cursos, {c['abiertos']} abiertos uno por uno. {c['notas']}".rstrip())
            t += [f"    No se pudo recorrer: {v}" for v in c["no_se_pudo_recorrer"]]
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
          f"Tasa de validación de la primera pasada: {s['tasa_validacion']} % (incluidos sobre revisados). La segunda "
          "pasada no tiene tasa comparable: cuenta curso por curso y acepta la información de la ficha del catálogo.",
          f"Tiempo aproximado de búsqueda: {s['minutos']} minutos, sumando las áreas.",
          "Cada recurso incluido se abrió para comprobar URL, idioma, gratuidad, institución y fecha. La búsqueda "
          "la hicieron agentes de IA; falta la revisión del equipo pedagógico."]
    return "\n".join(t) + "\n"


# ---------------------------------------------------------------------------
# Conjunto de datos de cursos: un registro por curso, nombres claros y diccionario
# ---------------------------------------------------------------------------

AREAS = [  # el primero que coincide, sobre el area que escribio el buscador
    ("Habilidades de base sin IA", r"no usa ia|ninguna|habilidades de base sin ia|oficio sin ia|habilidades digitales de base|fuera de las seis"),
    ("Alfabetización en IA", r"alfabet|instruccion|prompt"),
    ("IA aplicada al trabajo", r"ia aplicada|ia de uso|aplicada al trabajo"),
    ("Ciberseguridad, privacidad y ética", r"ciber|segur|privac|etica"),
    ("Aprendizaje automático", r"machine|aprendizaje autom|modelado"),
    ("Programación y automatización", r"program|automatiz|sistemas"),
    ("Datos", r"datos|hojas de calculo"),
]


def _area(texto: str) -> str:
    t = normalizar(texto)
    return next((nombre for nombre, patron in AREAS if re.search(patron, t)), "sin clasificar")


def _idioma(texto: str) -> str:
    t = normalizar(texto)
    if "automatica" in t:
        return "traducción automática"
    if "traduc" in t or "subtitul" in t:
        return "traducción"
    return "original en español" if "espanol" in t else "sin dato"


def _id(url: str, titulo: str = "") -> str:
    import hashlib
    return "c" + hashlib.sha1(f"{_url(url)}|{normalizar(titulo)}".encode("utf-8")).hexdigest()[:10]


# nombre, tipo, de donde sale, descripcion, valores permitidos (None si es texto libre)
CAMPOS = [
    ("id", "texto", "calculado", "Identificador estable del curso: huella de su dirección y su título. No cambia entre corridas.", None),
    ("url", "texto", "guía", "Dirección de la página propia del curso, no de la portada del proveedor. Unos pocos cursos comparten "
     "dirección porque el proveedor los publica en una sola página.", None),
    ("titulo", "texto", "guía", "Título del curso tal como lo publica la fuente.", None),
    ("institucion", "texto", "guía", "Entidad que ofrece o firma el curso.", None),
    ("academia_atenea", "categoría", "Academia", "Si el curso es de la casa. selección TIC: hoja TIC de la matriz, la que curó "
     "Academia Atenea. otros de la matriz: las demás hojas. otros de su catálogo: están en el catálogo público y no en la matriz.",
     ["selección TIC", "otros de la matriz", "otros de su catálogo", "no"]),
    ("en_catalogo_academia", "categoría", "Academia", "Si el curso de la casa aparecía en el catálogo público de Academia el día "
     "de la consulta.", ["sí", "no", "no aplica"]),
    ("aliado", "texto", "Academia", "Entidad que produce el curso que ofrece Academia.", None),
    ("url_aliado", "texto", "Academia", "Página del curso en el sitio del aliado.", None),
    ("eje_academia", "texto", "Academia", "Eje temático que le asigna la matriz.", None),
    ("ruta_academia", "texto", "Academia", "Ruta de formación de Academia a la que pertenece el curso, según la presentación de su oferta de diciembre de 2026.", None),
    ("pais", "texto", "guía", "País de la institución.", None),
    ("region", "categoría", "calculado", "Agrupación del país.",
     ["Colombia", "Resto de América Latina", "España", "Internacional"]),
    ("plataforma", "texto", "catálogo", "Sitio donde se toma el curso, cuando es distinto de la institución.", None),
    ("tipo_recurso", "categoría", "calculado", "Tipo de recurso, normalizado a partir del texto de la guía.",
     [t for t, _ in TIPOS] + ["Otro"]),
    ("idioma", "categoría", "calculado", "Cómo está en español. El texto original de la fuente va en idioma_detalle.",
     ["original en español", "traducción", "traducción automática", "sin dato"]),
    ("idioma_detalle", "texto", "guía", "Idioma tal como lo anotó quien revisó el curso.", None),
    ("fecha_publicacion", "texto", "guía", "Fecha de publicación o de última actualización que declara la fuente. "
     "N/D si no la publica.", None),
    ("ensena_ia", "sí o no", "clasificación", "Sí cuando el curso enseña a usar o a construir IA. No cuando es una "
     "habilidad de base (hojas de cálculo, contabilidad, ventas, programación) sin IA.", ["sí", "no"]),
    ("area_tematica", "categoría", "calculado", "Área del curso, normalizada. El texto original va en area_detalle.",
     [a for a, _ in AREAS] + ["sin clasificar"]),
    ("area_detalle", "texto", "clasificación", "Área tal como la anotó quien revisó el curso.", None),
    ("temas_demanda", "lista", "clasificación", "Temas de la demanda (vacantes) a los que responde. Separados por "
     "punto y coma.", None),
    ("competencia_unesco", "categoría", "clasificación", "Competencia del marco de Unesco que más trabaja.", COMPETENCIAS + ["sin dato"]),
    ("nivel", "categoría", "clasificación", "Nivel de entrada.", ["inicial", "intermedio", "avanzado", "sin dato"]),
    ("horas", "número", "fuente", "Horas que declara la fuente. Vacío si no las publica.", None),
    ("modalidad", "categoría", "fuente", "Cómo se cursa.", ["a ritmo propio", "con tutor", "sincrónico", "sin dato"]),
    ("acceso", "categoría", "fuente", "Qué hay que hacer para entrar. Convocatoria quiere decir que solo abre por "
     "temporadas.", ["libre", "registro gratuito", "oyente", "convocatoria", "sin dato"]),
    ("gratuidad", "categoría", "calculado", "confirmada cuando la fuente deja entrar sin pagar (libre, registro "
     "gratuito o convocatoria pública). sin confirmar cuando depende de una opción de oyente que la ficha no "
     "garantiza, o cuando no hay dato de acceso.", ["confirmada", "sin confirmar"]),
    ("certificado", "categoría", "fuente", "Si entrega certificado y si cuesta.", ["gratuito", "de pago", "no", "sin dato"]),
    ("pago_para_practicar", "sí o no", "clasificación", "Sí cuando leer es gratis pero practicar exige una "
     "herramienta o licencia de pago.", ["sí", "no"]),
    ("licencia", "texto", "fuente", "Licencia de uso que declara la fuente. La mayoría son gratuitos pero no abiertos.", None),
    ("publico", "texto", "fuente", "A quién se dirige.", None),
    ("requisitos", "texto", "fuente", "Conocimientos o condiciones previas, incluido el país de residencia si lo exige.", None),
    ("herramientas", "lista", "fuente", "Herramientas que se usan en el curso.", None),
    ("descripcion", "texto", "redactado", "De qué trata, con palabras propias de quien revisó.", None),
    ("contenidos", "lista", "fuente", "Temario: módulos o unidades.", None),
    ("resultados_aprendizaje", "lista", "fuente", "Lo que la persona sabrá hacer al terminar.", None),
    ("calidad", "categoría", "guía", "Calificación de la guía de Academia Atenea. sin calificar: llegó por la matriz y no pasó por la guía.", ["A", "B", "C", "sin calificar"]),
    ("observaciones", "texto", "guía", "Justificación de la calidad y advertencias.", None),
    ("pasada", "categoría", "proceso", "1: búsqueda con la guía, recurso por recurso. 2: recorrido de catálogos. "
     "3: matriz de Academia Atenea.", ["1", "2", "3"]),
    ("origen", "texto", "proceso", "Área de la búsqueda o catálogo del que salió el registro.", None),
    ("archivo_origen", "texto", "proceso", "Archivo del repositorio donde está el registro original.", None),
    ("verificacion", "categoría", "proceso", "abierto: quien lo registró abrió la página propia del curso. catalogo: "
     "los datos salen del listado del proveedor.", ["abierto", "catalogo"]),
    ("fecha_busqueda", "texto", "guía", "Día en que se registró.", None),
    ("validacion_estado", "categoría", "validación", "Resultado de volver a pedir la dirección después de reunir los "
     "catálogos.", ["responde", "redirige", "bloquea robots", "no responde", "sin validar"]),
    ("validacion_titulo", "categoría", "validación", "Si el título de la página que respondió comparte palabras con "
     "el título del curso. genérico o distinto es frecuente en sitios que se arman con JavaScript y no prueba que el "
     "curso falte; pide revisión con navegador.", ["coincide", "genérico o distinto", "sin comparar"]),
    ("validacion_titulo_pagina", "texto", "validación", "Título de la página que respondió.", None),
    ("validacion_codigo", "número", "validación", "Código de respuesta del servidor.", None),
    ("validacion_fecha", "texto", "validación", "Día de la validación.", None),
    ("validacion_detalle", "texto", "validación", "Dirección final si redirige, o el error.", None),
]


def _coincide(titulo: str, v: dict) -> str:
    import html
    if v.get("estado") != "responde" or not v.get("titulo_pagina"):
        return "sin comparar"
    palabras = lambda t: set(re.findall(r"[a-z0-9]{4,}", normalizar(html.unescape(t))))
    return "coincide" if palabras(titulo) & palabras(v["titulo_pagina"]) else "genérico o distinto"


def conjunto(rec: list[dict]) -> list[dict]:
    """El conjunto de datos de cursos: un registro por curso con los campos de CAMPOS, en ese orden."""
    val = {}
    ruta = REA / "validacion.json"
    if ruta.exists():
        val = json.loads(ruta.read_text(encoding="utf-8")).get("urls", {})
    sn = lambda b: "sí" if b else "no"
    filas = []
    for r in rec:
        v = val.get(r["URL"], {})
        filas.append({
            "id": _id(r["URL"], r["Título"]), "url": r["URL"], "titulo": r["Título"], "institucion": r["Institución"],
            "academia_atenea": r["academia"], "en_catalogo_academia": r["en_catalogo"], "aliado": r["aliado"], "url_aliado": r["url_aliado"],
            "eje_academia": r["eje"], "ruta_academia": r["ruta"], "pais": r["País"], "region": r["region"], "plataforma": r["plataforma"], "tipo_recurso": r["tipo"],
            "idioma": _idioma(r["Idioma"]), "idioma_detalle": r["Idioma"], "fecha_publicacion": r["Fecha_Publicación"],
            "ensena_ia": sn(r["usa_ia"]),
            "area_tematica": _area(r["area"]),
            "area_detalle": r["area"], "temas_demanda": r["temas_demanda"], "competencia_unesco": r["competencia"] if r["competencia"] in COMPETENCIAS else "sin dato",
            "nivel": r["nivel"], "horas": r["horas"], "modalidad": r["modalidad"] or "sin dato", "acceso": r["acceso"],
            "gratuidad": "sin confirmar" if r["acceso"] in ("oyente", "sin dato") and r["pasada"] == 2 else "confirmada",
            "certificado": r["certificado"], "pago_para_practicar": sn(r["pago_para_practicar"]),
            "licencia": r["licencia"] or "sin dato", "publico": r["publico"], "requisitos": r["requisitos"],
            "herramientas": r["herramientas"], "descripcion": r["descripcion"], "contenidos": r["contenidos"],
            "resultados_aprendizaje": r["resultados_aprendizaje"], "calidad": _calidad(r["Calidad"]),
            "observaciones": r["Observaciones"], "pasada": str(r["pasada"]), "origen": r["origen"],
            "archivo_origen": r["archivo"], "verificacion": r["verificacion"], "fecha_busqueda": r["Fecha_Búsqueda"],
            "validacion_estado": v.get("estado", "sin validar"), "validacion_titulo": _coincide(r["Título"], v),
            "validacion_titulo_pagina": v.get("titulo_pagina", ""), "validacion_codigo": v.get("codigo"),
            "validacion_fecha": v.get("fecha", ""), "validacion_detalle": v.get("detalle", ""),
        })
    return filas


def metadatos(filas: list[dict]) -> dict:
    """Ficha del conjunto de datos y diccionario de campos, con lo lleno que esta cada campo."""
    n = len(filas) or 1
    campos = []
    for nombre, tipo, fuente, desc, valores in CAMPOS:
        llenos = sum(f[nombre] not in ("", None, [], "sin dato", "N/D", "sin validar", "sin comparar") for f in filas)
        c = {"campo": nombre, "tipo": tipo, "fuente": fuente, "descripcion": desc, "con_dato": llenos,
             "pct_con_dato": round(100 * llenos / n, 1)}
        if valores:
            cuenta = Counter(str(f[nombre]) for f in filas)
            c["valores"] = [{"valor": v, "registros": cuenta.get(v, 0)} for v in valores]
            c["fuera_de_lista"] = sorted(set(cuenta) - set(valores))
        campos.append(c)
    return {
        "titulo": "Cursos gratuitos en español para integrar la IA en el trabajo",
        "descripcion": ("Inventario de cursos y recursos educativos gratuitos en español, reunido para orientar la "
                        "oferta de Academia Atenea frente a lo que piden las vacantes de Bogotá y Cundinamarca."),
        "productor": "SAIGC, Agencia Distrital para la Educación Superior, la Ciencia y la Tecnología (Atenea)",
        "unidad_de_observacion": "Un curso o recurso, identificado por la dirección de su página propia.",
        "registros": len(filas),
        "ensenan_ia": sum(f["ensena_ia"] == "sí" for f in filas),
        "habilidades_de_base_sin_ia": sum(f["ensena_ia"] == "no" for f in filas),
        "fecha_de_corte": max((f["fecha_busqueda"] for f in filas), default=""),
        "cobertura": "Oferta en español de Colombia, América Latina, España y proveedores internacionales.",
        "metodo": ("Cursos de la matriz de Academia Atenea y dos pasadas hechas por agentes de IA con la guía de búsqueda de Academia Atenea. La primera abre "
                   "cada recurso. La segunda recorre catálogos completos, curso por curso. Después se vuelve a pedir "
                   "cada dirección para comprobar que responde (campos validacion)."),
        "archivos": {
            "cursos.csv": "Todos los registros, con todos los campos. UTF-8 con marca de orden, separado por comas; "
                          "las listas van separadas por punto y coma.",
            "cursos.json": "Lo mismo, con las listas como listas.",
            "rea_inteligencia_artificial.csv": "Solo los que enseñan IA, con las once columnas de la guía.",
            "rea_habilidades_de_base.csv": "Solo los que no enseñan IA, con las once columnas de la guía.",
            "cursos_metadatos.json": "Esta ficha y el diccionario de campos.",
            "DICCIONARIO.md": "El diccionario, para leer.",
        },
        "fuentes_de_los_campos": {
            "Academia": "Matriz de cursos y catálogo público de Academia Atenea.",
            "guía": "Columna que pide la guía de búsqueda de Academia Atenea.",
            "fuente": "Dato que publica el proveedor del curso.",
            "catálogo": "Dato del listado del proveedor.",
            "clasificación": "Lectura de quien revisó el curso. No ha tenido revisión del equipo pedagógico.",
            "redactado": "Texto escrito por quien revisó, no copiado de la fuente.",
            "calculado": "Se deriva de otros campos con una regla fija.",
            "proceso": "Cómo y cuándo llegó el registro.",
            "validación": "Comprobación automática de la dirección.",
        },
        "limites": [
            "La clasificación (enseña IA, área, nivel, calidad) la hicieron modelos de lenguaje y falta la revisión "
            "del equipo pedagógico.",
            "Gratuito no es lo mismo que abierto: pocos cursos declaran una licencia que permita reutilizarlos.",
            "Los cursos por convocatoria pueden estar cerrados el día en que se consulte.",
            "Que una dirección responda no prueba que el curso siga vigente ni que sea gratuito.",
            "Que un curso de otra entidad exista no significa que Academia Atenea lo ofrezca: los de la casa están marcados en "
            "academia_atenea.",
        ],
        "campos": campos,
    }


def _diccionario(m: dict) -> str:
    t = [f"# {m['titulo']}", "", m["descripcion"], "",
         f"Registros: {m['registros']}. Enseñan IA: {m['ensenan_ia']}. Habilidades de base sin IA: "
         f"{m['habilidades_de_base_sin_ia']}. Fecha de corte: {m['fecha_de_corte']}.", "",
         f"Unidad de observación: {m['unidad_de_observacion']}", "", f"Método: {m['metodo']}", "",
         "## Archivos", "", "| Archivo | Contenido |", "|---|---|"]
    t += [f"| `{k}` | {v} |" for k, v in m["archivos"].items()]
    t += ["", "## De dónde sale cada campo", "", "| Fuente | Qué quiere decir |", "|---|---|"]
    t += [f"| {k} | {v} |" for k, v in m["fuentes_de_los_campos"].items()]
    t += ["", "## Campos", "", "| Campo | Tipo | Fuente | Descripción | Valores | Con dato |", "|---|---|---|---|---|---|"]
    for c in m["campos"]:
        valores = "; ".join(f"{v['valor']} ({v['registros']})" for v in c.get("valores", [])) or "texto libre"
        t.append(f"| `{c['campo']}` | {c['tipo']} | {c['fuente']} | {c['descripcion']} | {valores} | {c['pct_con_dato']} % |")
    t += ["", "## Límites", ""] + [f"{i}. {x}" for i, x in enumerate(m["limites"], 1)]
    t += ["", "Este archivo lo escribe `reia oferta`. No se edita a mano."]
    return "\n".join(t) + "\n"


def escribir_conjunto(rec: list[dict]) -> dict:
    filas = conjunto(rec)
    nombres = [c[0] for c in CAMPOS]
    with (REA / "cursos.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(nombres)
        for fila in filas:
            w.writerow(["; ".join(fila[c]) if isinstance(fila[c], list) else ("" if fila[c] is None else fila[c])
                        for c in nombres])
    (REA / "cursos.json").write_text(json.dumps(filas, ensure_ascii=False, indent=1), encoding="utf-8")
    m = metadatos(filas)
    (REA / "cursos_metadatos.json").write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
    (REA / "DICCIONARIO.md").write_text(_diccionario(m), encoding="utf-8")
    return m


def _pedir(url: str) -> dict:
    """Pide una direccion y dice que paso. Solo lee: no inicia sesion ni salta controles."""
    import urllib.error
    import urllib.request
    pedido = urllib.request.Request(url.split("#")[0], headers={
        "User-Agent": "Mozilla/5.0 (compatible; validador-de-enlaces)", "Accept-Language": "es"})
    try:
        with urllib.request.urlopen(pedido, timeout=25) as r:
            final, codigo = r.geturl(), r.status
            cuerpo = r.read(400_000).decode("utf-8", "ignore")
    except urllib.error.HTTPError as e:
        estado = "bloquea robots" if e.code in (401, 403, 405, 406, 429, 503, 999) else "no responde"
        return {"estado": estado, "codigo": e.code, "detalle": str(e.reason)[:120]}
    except Exception as e:  # sin conexion, certificado, tiempo agotado
        return {"estado": "no responde", "codigo": None, "detalle": f"{type(e).__name__}: {e}"[:160]}
    titulo = re.search(r"<title[^>]*>(.*?)</title>", cuerpo, re.S | re.I)
    pagina = re.sub(r"\s+", " ", titulo.group(1)).strip()[:140] if titulo else ""
    if _url(final) != _url(url.split("#")[0]):
        portada = len(_url(final).split("/")) <= 3 or re.search(r"login|signin|acceso|auth", final, re.I)
        return {"estado": "redirige", "codigo": codigo, "titulo_pagina": pagina,
                "detalle": ("a la portada o al inicio de sesión: " if portada else "") + final[:200]}
    return {"estado": "responde", "codigo": codigo, "titulo_pagina": pagina, "detalle": ""}


def validar(solo_faltantes: bool = False) -> dict:
    """Vuelve a pedir la direccion de cada curso y guarda el resultado en oferta/rea/validacion.json."""
    from concurrent.futures import ThreadPoolExecutor
    from datetime import date
    ruta = REA / "validacion.json"
    previo = json.loads(ruta.read_text(encoding="utf-8")).get("urls", {}) if ruta.exists() else {}
    urls = [r["URL"] for r in leer()["recursos"]]
    # el aula de Academia pide que no la recorran robots: de sus cursos vale el catálogo público del día
    pedir = [u for u in urls if "academialms" not in u and not (solo_faltantes and previo.get(u, {}).get("estado") in ("responde", "redirige"))]
    hoy = date.today().isoformat()
    with ThreadPoolExecutor(8) as ej:
        nuevos = dict(zip(pedir, ej.map(_pedir, pedir)))
    for u in pedir:  # segundo intento, de a uno, para lo que no respondio
        if nuevos[u]["estado"] == "no responde" and nuevos[u]["codigo"] is None:
            nuevos[u] = _pedir(u)
    res = {u: ({**nuevos[u], "fecha": hoy} if u in nuevos else previo[u]) for u in urls if u in nuevos or u in previo}
    cuenta = Counter(v["estado"] for v in res.values())
    ruta.write_text(json.dumps({
        "nota": ("Comprobación automática: se pide cada dirección una vez, sin iniciar sesión. Que responda no prueba "
                 "que el curso siga vigente ni que sea gratuito; que bloquee robots no quiere decir que esté caído."),
        "fecha": hoy, "resumen": dict(cuenta), "urls": res}, ensure_ascii=False, indent=1), encoding="utf-8")
    return dict(cuenta)


def a_portada(f: dict) -> bool:
    """La dirección del curso terminó en la portada de un sitio: casi siempre es que lo retiraron."""
    return f["validacion_estado"] == "redirige" and bool(re.search(r": https?://[^/\s]+/?$", f["validacion_detalle"] or ""))


def construir() -> dict:
    s = resumen(leer())
    lec = DATOS / "oferta_lectura.json"
    if lec.exists():
        s["lectura"] = json.loads(lec.read_text(encoding="utf-8"))
    REA.mkdir(parents=True, exist_ok=True)
    _csv(s["recursos"])
    m = escribir_conjunto(s["recursos"])
    s["conjunto"] = {k: v for k, v in m.items() if k != "campos"}
    filas = conjunto(s["recursos"])
    for r, f in zip(s["recursos"], filas):  # lo que el tablero necesita para filtrar
        r.update({k: f[k] for k in ("id", "gratuidad", "area_tematica", "validacion_estado", "validacion_titulo")})
        r["idioma_tipo"] = f["idioma"]
        r["enlace_a_portada"] = a_portada(f)
    ia = [f for f in filas if f["ensena_ia"] == "sí"]
    s["ia"] = {
        "total": len(ia),
        "gratuidad_sin_confirmar": sum(f["gratuidad"] == "sin confirmar" for f in ia),
        "por_convocatoria": sum(f["acceso"] == "convocatoria" for f in ia),
        "pago_para_practicar": sum(f["pago_para_practicar"] == "sí" for f in ia),
        # firmes: gratuidad confirmada, permanentes, sin herramienta de pago y con direccion que responde
        "firmes": sum(f["gratuidad"] == "confirmada" and f["acceso"] != "convocatoria"
                      and f["pago_para_practicar"] == "no" and (f["validacion_estado"] == "responde" or f["en_catalogo_academia"] == "sí") for f in ia),
        "por_area": _cuenta(f["area_tematica"] for f in ia),
        "por_idioma": _cuenta(f["idioma"] for f in ia),
    }
    s["validacion"] = {c["campo"]: [[v["valor"], v["registros"]] for v in c["valores"]]
                       for c in m["campos"] if c["campo"] in ("validacion_estado", "validacion_titulo", "gratuidad")}
    (REA / "documento_ejecutivo.txt").write_text(ejecutivo(s), encoding="utf-8")
    (DATOS / "oferta.json").write_text(json.dumps(s, ensure_ascii=False, indent=1), encoding="utf-8")
    return s


def verificar() -> list[str]:
    """Comprobaciones baratas para el CI: los datos publicados se pueden leer y el CSV cumple la guia."""
    errores = []
    for ruta in sorted(DATOS.glob("*.json")) + sorted(BUSQUEDAS.glob("*.json")) + sorted(CATALOGOS.glob("*.json")):
        try:
            json.loads(ruta.read_text(encoding="utf-8"))
        except ValueError as e:
            errores.append(f"{ruta.name}: no es JSON válido ({e})")
    for ruta in (REA / "rea_inteligencia_artificial.csv", REA / "rea_habilidades_de_base.csv"):
        if not ruta.exists():
            continue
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
    ruta = REA / "cursos_metadatos.json"
    if ruta.exists():
        for c in json.loads(ruta.read_text(encoding="utf-8"))["campos"]:
            if c.get("fuera_de_lista"):
                errores.append(f"cursos.csv, campo {c['campo']}: valores fuera de la lista {c['fuera_de_lista'][:5]}")
    from . import pertinencia

    return errores + pertinencia.verificar()
