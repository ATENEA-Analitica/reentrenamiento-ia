"""Los cursos de la casa: la matriz de Academia Atenea dentro del conjunto de cursos.

  preparar()   matriz_tic.xlsx y catálogo público de Academia -> oferta/rea/academia/matriz.json
  rutas()      las cuatro rutas de la oferta actual, de la presentación de Academia -> oferta/rea/academia/rutas.json
  integrar()   funde cada curso de la matriz con la ficha que ya hubiera de él

La matriz trae el contenido; el catálogo público, la dirección en Academia y si el
curso se ofrece hoy. Un curso que ya estaba en el inventario, como ficha de Academia
o por el catálogo de su aliado, no se repite: queda uno solo, marcado como de la casa.
"""
from __future__ import annotations

import difflib
import json
import re
import urllib.request
from datetime import date

from . import config
from .texto import normalizar

MATRIZ = config.RAIZ / "data" / "entrada" / "academia" / "matriz_tic.xlsx"
PRESENTACION = MATRIZ.with_name("ppt_academia.pptx")
PUBLICO = config.INTERMEDIO / "academia" / "cursos.html"
DIR = config.RAIZ / "oferta" / "rea" / "academia"
SITIO = "https://academia.agenciaatenea.gov.co/cursos/"
INSTITUCION = "Academia Atenea"
# la clasificación (enseña IA, tema, área) la hace un agente catalogador, curso por curso
CLASIFICACION = "clasificacion.json"
HOJAS = {"TIC": 1, "Digitales": 0, "Lectura Critica": 0, "Matemáticas": 0, "Ciencia y Tecnología": 0}  # fila del encabezado
PAIS = {"Fundación Carlos Slim": "México", "Aprende.Org": "México", "Khan Academy": "Estados Unidos", "IBM - Skills Build": "Estados Unidos",
        "Amazon Web Services - AWS": "Estados Unidos", "Fundación Telefónica - Conecta Empleo": "España"}

ERRATAS = {"Alfabatización Digital": "Alfabetización digital", "Análitica de Datos y Big Data": "Analítica de datos y big data",
           "Desarrollo Tecnológico": "Desarrollo tecnológico", "Seguridad Digital": "Seguridad digital",
           "Inteligencia Artificial": "Inteligencia artificial", "Gestión en la nube": "Gestión en la nube"}


def _clave(t: str) -> str:
    """Título sin insignias, prefijos de materia ni signos, para comparar."""
    t = re.sub(r"\([^)]*(credencial|insignia|badge)[^)]*\)", "", str(t), flags=re.I)
    t = re.sub(r"^\s*estad[ií]s?tica\s*:", "", t, flags=re.I)
    return " ".join(re.findall(r"\w+", normalizar(t)))


def _nivel(t: str) -> str:
    t = normalizar(t)
    return "inicial" if re.match(r"b.{0,2}sico|nivelacion", t) else "intermedio" if t.startswith("intermedio") else "avanzado" if t.startswith("avanzado") else "sin dato"


def _horas(t: str) -> float | None:
    """«1 hora 15 minutos» son 1,25 horas; un número solo ya viene en horas."""
    h = re.search(r"(\d+(?:[.,]\d+)?)\s*h", t)
    m = re.search(r"(\d+)\s*min", t)
    solo = re.fullmatch(r"\s*(\d+(?:[.,]\d+)?)\s*", t)
    total = float((h or solo).group(1).replace(",", ".")) if h or solo else 0
    total += int(m.group(1)) / 60 if m else 0
    return (int(total) if total == int(total) else round(total, 2)) if total else None


def _partir(texto: str) -> tuple[str, list[str], list[str]]:
    """Separa la descripción de «Lo que aprenderá» y «Lecciones», como las escribe IBM."""
    trozos = re.split(r"\n\s*(Lo que aprenderá[s]?|Lecciones|Contenidos?|Temario|Módulos)\s*:?\s*\n", "\n" + texto)
    res, cont = [], []
    for titulo, cuerpo in zip(trozos[1::2], trozos[2::2]):
        lineas = [re.sub(r"^\s*(?:[•\-·]|\d+[.)])\s*", "", x).strip() for x in cuerpo.splitlines()]
        lineas = [x for x in lineas if len(x) > 3 and not re.match(r"(Después|Al finalizar|Al terminar).*:$", x)]
        (res if titulo.startswith("Lo que") else cont).extend(lineas)
    return " ".join(trozos[0].split()), cont, res


def publico(descargar: bool = False) -> list[dict]:
    from bs4 import BeautifulSoup

    if descargar or not PUBLICO.exists():
        PUBLICO.parent.mkdir(parents=True, exist_ok=True)
        pet = urllib.request.Request(SITIO, headers={"User-Agent": "Mozilla/5.0 (compatible; validador-de-enlaces)"})
        PUBLICO.write_bytes(urllib.request.urlopen(pet, timeout=60).read())
    sal = {}
    for c in BeautifulSoup(PUBLICO.read_text(encoding="utf-8"), "html.parser").select("div.card"):
        a = c.select_one("a.card-link")
        if a and "academialms" in a["href"] and c.h3:
            f = re.search(r"(\d\d)/(\d\d)/(\d{4})", c.get_text(" "))
            sal[a["href"]] = {"url": a["href"], "titulo": c.h3.get_text(" ", strip=True), "fecha": "-".join(f.groups()[::-1]) if f else "N/D"}
    return list(sal.values())


def rutas() -> list[dict]:
    """Las rutas de la oferta actual y sus componentes. De la presentación solo se toma eso."""
    destino = DIR / "rutas.json"
    if not PRESENTACION.exists():
        return json.loads(destino.read_text(encoding="utf-8"))["rutas"] if destino.exists() else []
    from pptx import Presentation

    def textos(formas):
        for f in formas:
            if f.shape_type == 6:
                yield from textos(f.shapes)
            elif f.has_text_frame and f.text_frame.text.strip():
                yield " ".join(f.text_frame.text.split())

    sal = []
    for lamina in Presentation(PRESENTACION).slides:
        t = list(textos(lamina.shapes))
        nombre = next((x for x in t if re.match(r"Ruta \d+ ·", x)), None)
        if nombre:
            comp = [re.sub(r"\*.*", "", a) for a, b in zip(t, t[1:]) if re.match(r"\d+ ?(h|min)", b)]
            sal.append({"ruta": nombre.split("·", 1)[1].strip(), "aliado": next(x for x in t if "Duración de ruta" in x).split("·")[0].strip(), "componentes": comp})
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps({"fuente": "Presentación de la oferta de Academia Atenea, diciembre de 2026", "rutas": sal}, ensure_ascii=False, indent=1), encoding="utf-8")
    return sal


def preparar(descargar: bool = False) -> dict:
    import pandas as pd

    fichas = {}
    for c in publico(descargar):
        fichas.setdefault(_clave(c["titulo"]), c)
    sal = []
    for hoja, encabezado in HOJAS.items():
        d = pd.read_excel(MATRIZ, sheet_name=hoja, header=encabezado, dtype=str).dropna(how="all").fillna("")
        d.columns = [normalizar(" ".join(str(x).split())) for x in d.columns]
        for f in d.to_dict("records"):
            def v(*inicios):
                return next((str(x).strip() for i in inicios for k, x in f.items() if k.startswith(i) and str(x).strip()), "")

            titulo = " ".join(v("nombre del curso", "curso").split())
            if not titulo:
                continue
            k = _clave(titulo)
            cerca = [k] if k in fichas else difflib.get_close_matches(k, list(fichas), 1, 0.96)
            ficha = fichas.get(cerca[0]) if cerca else None
            aliado, url_aliado = " ".join(v("portal").split()), v("url del curso")
            if "academialms" in url_aliado:  # lectura crítica: la columna trae la dirección en Academia
                ficha, url_aliado = ficha or {"url": url_aliado, "fecha": "N/D", "sin_publicar": True}, ""
            desc, cont, res = _partir(v("descripcion del curso"))
            if hoja not in ("TIC", "Digitales"):
                # en TIC el ítem y la habilidad son el mismo texto para todos los cursos: no dicen qué enseña cada uno
                cont = cont or [x.strip() for x in re.split(r",|\n", v("descripcion del item")) if len(x.strip()) > 3]
                res = res or [" ".join(v("habilidades especificas").split())]
            codigo = next((x for c, x in f.items() if c.startswith("codigo alfanumerico de")), "").strip()
            sal.append({
                "id_matriz": f"{normalizar(hoja).replace(' ', '_')}-{len(sal) + 1:03d}", "hoja": hoja, "titulo": titulo, "aliado": aliado,
                "pais": PAIS.get(aliado, "Colombia"), "url_academia": ficha["url"] if ficha else "", "url_aliado": url_aliado,
                "codigo": codigo, "en_catalogo": "sí" if ficha and not ficha.get("sin_publicar") else "no",
                "fecha_publicacion": ficha["fecha"] if ficha else "N/D", "acceso": v("tipo de acceso"), "eje": ERRATAS.get(v("eje tematico", "grupo de competencias"), v("eje tematico", "grupo de competencias")),
                "cualificacion": v("codigo cualificacion") if hoja == "TIC" else "", "nivel": _nivel(v("nivel de complejidad")),
                "horas": _horas(v("duracion")), "publico": v("poblacion objetivo") if "mayores" in normalizar(v("poblacion objetivo")) else "",
                "descripcion": desc, "contenidos": cont, "resultados_aprendizaje": [x for x in res if x]})
    de_ruta = {_clave(x): r["ruta"] for r in rutas() for x in r["componentes"]}
    for c in sal:  # el mismo título puede ser de otro aliado
        c["ruta"] = de_ruta.get(_clave(c["titulo"]), "") if re.match("IBM|Amazon", c["aliado"]) else ""
    DIR.mkdir(parents=True, exist_ok=True)
    (DIR / "matriz.json").write_text(json.dumps({"fuente": MATRIZ.name, "catalogo_publico": SITIO, "fecha": date.today().isoformat(),
                                                 "cursos_en_el_catalogo_publico": len(publico()), "cursos": sal,
                                                 "publico": [{"url": c["url"], "titulo": c["titulo"]} for c in publico()]}, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"cursos": len(sal), "en_rutas": sum(bool(c["ruta"]) for c in sal), "en_catalogo": sum(c["en_catalogo"] == "sí" for c in sal), "con_resultados": sum(bool(c["resultados_aprendizaje"]) for c in sal)}


SELECCION, MATRIZ_OTROS, CATALOGO, NO = "selección TIC", "otros de la matriz", "otros de su catálogo", "no"


def integrar(recursos: list[dict]) -> list[dict]:
    """Cada curso de la matriz queda una sola vez, fundido con las fichas que ya hubiera de él.

    La ficha previa aporta calidad, temario y pasada; la matriz, lo demás. Los cursos de
    la casa van primero, y entre ellos la selección TIC, que es la que curó Academia.
    """
    from . import rea
    from .rea import _registro, _url

    ruta = rea.REA / "academia" / "matriz.json"
    doc = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {"cursos": []}
    clase = json.loads((rea.REA / "academia" / CLASIFICACION).read_text(encoding="utf-8")) if doc["cursos"] else {}
    propias = {i for i, r in enumerate(recursos) if "academia.agenciaatenea" in r["URL"] or "academialms" in r["URL"]
               or "atenea" in normalizar(r["Institución"])}
    por_url, por_titulo = {}, {}
    for i, r in enumerate(recursos):
        por_url.setdefault(_url(r["URL"]), []).append(i)
        if i in propias:
            por_titulo.setdefault(_clave(r["Título"]), []).append(i)
    usadas, casa = set(), []
    for m in doc["cursos"]:
        previas = [i for u in (m["url_academia"], m["url_aliado"]) if u for i in por_url.get(_url(u), [])]
        previas += por_titulo.get(_clave(m["titulo"]), [])
        previas = [i for i in dict.fromkeys(previas) if i not in usadas]
        usadas.update(previas)
        base = max((recursos[i] for i in previas), key=lambda r: len(r["contenidos"]) + len(r["resultados_aprendizaje"]), default=None)
        c = clase[m["id_matriz"]]
        url = m["url_academia"] or m["url_aliado"] or f"{SITIO}#{m['codigo'] or m['id_matriz']}"
        nuevo = _registro({
            "URL": url, "Título": m["titulo"], "Institución": INSTITUCION, "País": "Colombia", "Tipo_Recurso": "curso en línea",
            "Temas_Específicos": m["eje"], "Idioma": "español", "Fecha_Publicación": m["fecha_publicacion"], "Calidad": "",
            "Fecha_Búsqueda": doc["fecha"], "Observaciones": "", "area_guia": c["area_guia"], "competencia_unesco": c["competencia_unesco"],
            "tema_demanda": c["tema_demanda"], "usa_ia": c["usa_ia"], "nivel": m["nivel"], "horas": m["horas"], "publico": m["publico"],
            "acceso": "registro gratuito", "verificacion": "catalogo", "plataforma": m["aliado"], "descripcion": m["descripcion"],
            "contenidos": m["contenidos"], "resultados_aprendizaje": m["resultados_aprendizaje"], "pago_para_practicar": False,
        }, "Matriz de Academia Atenea", 3, "academia/matriz.json")
        if base:
            for k in ("Calidad", "Observaciones", "pasada", "origen", "archivo", "verificacion", "certificado", "pago_para_practicar",
                      "modalidad", "requisitos", "licencia", "herramientas", "Idioma"):
                nuevo[k] = base[k] or nuevo[k]
            for k in ("contenidos", "resultados_aprendizaje"):
                nuevo[k] = nuevo[k] or base[k]
            nuevo["descripcion"] = max(nuevo["descripcion"], base["descripcion"], key=len)
            if base["contenidos"]:  # se clasificó con el temario a la vista
                nuevo.update({k: base[k] for k in ("usa_ia", "temas_demanda", "area", "competencia")})
        nuevo.update(academia=SELECCION if m["hoja"] == "TIC" else MATRIZ_OTROS, en_catalogo=m["en_catalogo"], aliado=m["aliado"],
                     url_aliado=m["url_aliado"], eje=m["eje"], ruta=m.get("ruta", ""))
        casa.append(nuevo)
    casa.sort(key=lambda r: (r["academia"] != SELECCION, not r["ruta"]))
    resto = [(i, r) for i, r in enumerate(recursos) if i not in usadas]
    publicos = {_url(c["url"]) for c in doc.get("publico", [])}
    otras = [{**r, "academia": CATALOGO, "en_catalogo": "sí" if _url(r["URL"]) in publicos else "no", "aliado": "", "url_aliado": "", "eje": "", "ruta": ""}
             for i, r in resto if i in propias]
    fuera = [{**r, "academia": NO, "en_catalogo": "no aplica", "aliado": "", "url_aliado": "", "eje": "", "ruta": ""} for i, r in resto if i not in propias]
    return casa + otras + fuera
