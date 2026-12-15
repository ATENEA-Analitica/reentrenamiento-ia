"""Pruebas de la vision de futuro y de la oferta: configuracion coherente y cruce con datos sinteticos."""
import json
import re

import yaml

from reentrenamiento_ia import config, prospectiva, rea


def test_familias_de_cargos_son_coherentes():
    conf = yaml.safe_load((config.CONF / "prospectiva.yaml").read_text(encoding="utf-8"))
    nombres = [f["familia"] for f in conf["familias"]]
    assert len(nombres) == len(set(nombres))
    for f in conf["familias"]:
        re.compile(f["patron"])
        neto = f["neto_global"]
        esperada = "cae" if neto <= -5 else "crece" if neto >= 10 else "estable"
        assert f["direccion"] == esperada, f["familia"]


def test_patrones_asignan_el_cargo_esperado():
    conf = yaml.safe_load((config.CONF / "prospectiva.yaml").read_text(encoding="utf-8"))

    def familia(titulo):
        return next((f["familia"] for f in conf["familias"] if re.search(f["patron"], titulo)), None)

    assert familia("asesor comercial call center") == "Ventas por teléfono y telemercadeo"
    assert familia("agente call center bilingue") == "Servicio al cliente y centros de contacto"
    assert familia("auxiliar contable") == "Auxiliares contables, de nómina, cartera y facturación"
    assert familia("contador publico") == "Contadores y auditores"
    assert familia("auxiliar de enfermeria") == "Enfermería"
    assert familia("auxiliar de bodega") is None  # no se asigna: es cargue, no registro de existencias


def test_equivalencias_cubren_las_habilidades_del_informe():
    marco = yaml.safe_load((config.CONF / "marco_wef.yaml").read_text(encoding="utf-8"))
    assert {h["nombre"] for h in marco["habilidades"]} == set(marco["equivalencias"])
    filas = prospectiva.habilidades()  # usa informes/datos, que esta versionado
    assert len(filas) == len(marco["habilidades"])
    ia = next(f for f in filas if f["habilidad"] == "Alfabetización en IA")
    assert ia["hoy_pct"] is not None and ia["neto_2032"] > 50


def test_la_matriz_de_academia_se_funde_sin_repetir(tmp_path, monkeypatch):
    from reentrenamiento_ia import academia

    monkeypatch.setattr(rea, "REA", tmp_path)
    (tmp_path / "academia").mkdir()
    curso = {"hoja": "TIC", "aliado": "Fundación", "codigo": "", "en_catalogo": "sí", "fecha_publicacion": "N/D", "eje": "Programación",
             "nivel": "inicial", "horas": 8, "publico": "", "descripcion": "Corta", "contenidos": [], "resultados_aprendizaje": []}
    (tmp_path / "academia" / "matriz.json").write_text(json.dumps({"fecha": "2026-12-15", "cursos": [
        {**curso, "id_matriz": "a", "titulo": "Correo", "url_academia": "https://aula/1", "url_aliado": "https://aliado/1"},
        {**curso, "id_matriz": "b", "hoja": "Digitales", "titulo": "Datos", "url_academia": "", "url_aliado": "https://aliado/2"}]}), encoding="utf-8")
    c = {"usa_ia": False, "tema_demanda": [], "area_guia": "Datos", "competencia_unesco": ""}
    (tmp_path / "academia" / "clasificacion.json").write_text(json.dumps({"a": c, "b": c}), encoding="utf-8")
    previo = {"URL": "https://aliado/1/", "Título": "Correo electrónico", "Institución": "Fundación", "Calidad": "A", "contenidos": ["Abrir la cuenta"]}
    otro = {"URL": "https://otro/9", "Título": "Otro", "Institución": "Universidad"}
    sal = academia.integrar([rea._registro(x, "Datos", 2, "c.json") for x in (previo, otro)])
    assert [r["academia"] for r in sal] == ["selección TIC", "otros de la matriz", "no"]
    assert sal[0]["Calidad"] == "A" and sal[0]["contenidos"] == ["Abrir la cuenta"] and sal[0]["URL"] == "https://aula/1"
    assert sal[1]["pasada"] == 3


def _busqueda(tmp_path):
    base = {"País": "Colombia", "Tipo_Recurso": "Curso en línea masivo", "Idioma": "español", "Fecha_Publicación": "2026",
            "Fecha_Búsqueda": "2026-12-14", "Institución": "Universidad", "Temas_Específicos": "x", "nivel": "inicial",
            "competencia_unesco": "Gobernanza y uso de los datos"}
    incluidos = [
        {**base, "URL": "https://ejemplo.org/a", "Título": "Excel con IA", "Calidad": "A", "usa_ia": True,
         "Observaciones": "Gratuito.", "tema_demanda": ["hojas de cálculo, datos y reportes"]},
        {**base, "URL": "https://ejemplo.org/a/", "Título": "Excel con IA", "Calidad": "B", "usa_ia": True,
         "Observaciones": "Es la misma dirección.", "tema_demanda": ["hojas de cálculo, datos y reportes"]},
        {**base, "URL": "https://ejemplo.org/b", "Título": "Nómina con Copilot", "Calidad": "B", "usa_ia": True,
         "País": "Estados Unidos", "Tipo_Recurso": "Módulo interactivo",
         "Observaciones": "Para practicar requiere licencia de Microsoft 365 Copilot (de pago).",
         "tema_demanda": "contabilidad, nómina y gestión de personal"},
    ]
    (tmp_path / "busquedas").mkdir()
    (tmp_path / "busquedas" / "1.json").write_text(json.dumps({
        "area": "Prueba", "busquedas": ["a", "b"], "minutos": 5, "incluidos": incluidos,
        "excluidos": [{"URL": "https://ejemplo.org/c", "Título": "De pago", "motivo": "exige suscripción"}]}), encoding="utf-8")
    (tmp_path / "potencial_ia.json").write_text(json.dumps({"temas": [
        {"tema": "IA para hojas de cálculo, datos y reportes", "pct_alto": 15.0, "vacantes_alto": 10, "nivel": {}},
        {"tema": "IA para contabilidad, nómina y gestión de personal", "pct_alto": 4.6, "vacantes_alto": 5, "nivel": {}},
        {"tema": "IA para logística, compras e inventarios", "pct_alto": 0.7, "vacantes_alto": 1, "nivel": {}}]}), encoding="utf-8")


def test_oferta_une_cruza_y_cumple_la_guia(tmp_path, monkeypatch):
    _busqueda(tmp_path)
    monkeypatch.setattr(rea, "REA", tmp_path)
    monkeypatch.setattr(rea, "BUSQUEDAS", tmp_path / "busquedas")
    monkeypatch.setattr(rea, "DATOS", tmp_path)
    monkeypatch.setattr(rea, "CATALOGOS", tmp_path / "catalogos")
    (tmp_path / "catalogos").mkdir()
    (tmp_path / "catalogos" / "c.json").write_text(json.dumps({"catalogo": "Prueba", "cursos": [
        {"url": "https://ejemplo.org/d", "titulo": "Excel básico", "institucion": "Entidad", "pais": "Colombia",
         "calidad": "B", "usa_ia": False, "verificacion": "catalogo", "observaciones": "Sin IA.",
         "URL": "https://ejemplo.org/d", "Título": "Excel básico", "Institución": "Entidad", "País": "Colombia",
         "Calidad": "B", "Observaciones": "Sin IA."}]}), encoding="utf-8")
    s = rea.construir()
    assert s["total"] == 3 and s["revisados"] == 3  # el repetido no cuenta dos veces
    assert s["usa_ia"] == 2 and s["sin_ia"] == 1
    con, sin = (len((tmp_path / n).read_text(encoding="utf-8-sig").splitlines()) - 1
                for n in ("rea_inteligencia_artificial.csv", "rea_habilidades_de_base.csv"))
    assert (con, sin) == (2, 1)  # los que no enseñan IA van en archivo aparte
    assert s["tasa_validacion"] == 66.7
    estados = {c["tema"]: c["estado"] for c in s["cruce"]}
    assert estados["IA para contabilidad, nómina y gestión de personal"] == "solo con herramienta de pago"
    assert estados["IA para logística, compras e inventarios"] == "sin recurso"
    assert dict(s["ia_por_region"]) == {"Colombia": 1, "Internacional": 1}
    encabezado = (tmp_path / "rea_inteligencia_artificial.csv").read_text(encoding="utf-8-sig").splitlines()[0]
    assert encabezado.split(",") == rea.COLUMNAS
    assert "RESUMEN EJECUTIVO" in (tmp_path / "documento_ejecutivo.txt").read_text(encoding="utf-8")
    assert rea.verificar() == []


def test_toda_habilidad_con_potencial_tiene_tema():
    """Un campo pequeño no puede volver a perderse: o tiene tema, o consta por qué no."""
    masivo = config.RAIZ / "cualitativo" / "masivo"
    final = json.loads((masivo / "temas.json").read_text(encoding="utf-8"))
    ultimo, decision = {}, {}
    for ruta in sorted((masivo / "ia").glob("tramo_*.json")):
        ultimo |= {x["id"]: x for x in json.loads(ruta.read_text(encoding="utf-8"))["lectura"]}
    for ruta in sorted((masivo / "lectura").glob("tramo_*.json")):
        decision |= {x["id"]: x["decision"] for x in json.loads(ruta.read_text(encoding="utf-8"))["decisiones"]}
    con_tema = {i for c in final["campos"].values() for i in c["ids"]}
    faltan = [i for i, x in ultimo.items() if x["potencial"] in ("alto", "medio")
              and decision[i] != "mezcla" and i not in con_tema | set(final["sin_tema"])]
    assert not faltan
    assert {c for t in final["temas"] for c in t["campos"]} == set(final["campos"])


def test_no_quedan_temas_de_lista_fija():
    """Los temas de los cursos y de las lecturas son solo los que surgieron de los avisos."""
    masivo = config.RAIZ / "cualitativo" / "masivo"
    emergen = {t["tema"] for t in json.loads((masivo / "temas.json").read_text(encoding="utf-8"))["temas"]}
    cursos = json.loads((config.RAIZ / "oferta" / "rea" / "cursos.json").read_text(encoding="utf-8"))
    assert {t for c in cursos for t in c["temas_demanda"]} <= emergen
    for ruta in (masivo / "ia").glob("tramo_*.json"):
        assert {x["tema"] for x in json.loads(ruta.read_text(encoding="utf-8"))["lectura"]} <= emergen | {"ninguno", "otro"}, ruta.name
