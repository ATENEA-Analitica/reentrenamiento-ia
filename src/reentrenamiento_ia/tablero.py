"""Arma informes/tablero.html: plantilla mas los datos disponibles.

Cada bloque es un JSON en informes/datos/. Si un bloque no existe todavia
(cualitativo, contraste, fuentes), el tablero lo muestra como pendiente.
"""
from __future__ import annotations

import json
from base64 import b64encode

from . import descriptivo, informe

INFORMES = descriptivo.INFORMES


def _agregar_puntajes(datos: dict) -> None:
    """Asocia por ID los puntajes del inventario a las fichas, sin duplicar los contenidos."""
    resumen = datos.get("pertinencia")
    archivo = INFORMES.parent / "oferta/rea/pertinencia/cursos.json"
    if not resumen or not datos.get("oferta") or not archivo.is_file():
        return
    catalogo = {r["id"]: r for r in datos["oferta"]["recursos"]}
    temas = {t["tema"]: i for i, t in enumerate(resumen["temas"])}
    for curso in json.loads(archivo.read_text(encoding="utf-8")):
        recurso = catalogo.get(curso["_id"])
        if recurso is None or curso["estado"] != "evaluado":
            continue
        recurso["habilidades_leidas"] = len(curso["habilidades"])
        recurso["puntajes"] = {}
        for p in curso["puntajes"]:
            if p["tema"] not in temas:
                continue
            datos_tema = {k: p[k] for k in ("match", "cobertura", "pertinencia")}
            if p["pertinencia"] >= resumen["min_pertinencia"] and len(curso["habilidades"]) >= resumen["min_lista"]:
                pares = []
                for habilidad in curso["habilidades"]:
                    opciones = [c for c in habilidad["correspondencias"] if c["tema"] == p["tema"]]
                    if opciones:
                        mejor = max(opciones, key=lambda c: c["grado"])
                        pares.append([habilidad["habilidad"], mejor["nombre"], mejor["grado"]])
                datos_tema["parejas"] = sorted(pares, key=lambda v: -v[2])[:4]
            recurso["puntajes"][temas[p["tema"]]] = datos_tema


def construir():
    datos = {}
    for bloque in ("descriptivo", "cualitativo", "contraste", "fuentes", "ia", "prospectiva", "masivo", "futuro", "oferta", "pertinencia"):
        ruta = INFORMES / "datos" / f"{bloque}.json"
        datos[bloque] = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else None
    aviso = INFORMES / "datos" / "en_curso.json"  # existe solo mientras se recalcula el cruce
    if aviso.exists():
        datos["en_curso"], datos["pertinencia"] = json.loads(aviso.read_text(encoding="utf-8"))["texto"], None
    pot = INFORMES / "datos" / "potencial_ia.json"
    datos["potencial"] = json.loads(pot.read_text(encoding="utf-8")) if pot.exists() else None
    if datos["descriptivo"] is None:
        datos["descriptivo"] = descriptivo.construir()
    informe.preparar_textos(datos)
    if oferta := datos.get("oferta"):
        # El tablero usa los totales por área, sin las notas de trabajo de la búsqueda.
        oferta["areas"] = [{k: a[k] for k in ("area", "incluidos")} for a in oferta["areas"]]
        oferta.pop("excluidos", None)
    _agregar_puntajes(datos)
    html = (INFORMES / "plantillas" / "tablero.html").read_text(encoding="utf-8")
    plantillas = INFORMES / "plantillas"
    html = html.replace("/*ESTILO*/", (plantillas / "atenea.css").read_text(encoding="utf-8"))
    html = html.replace("/*EXPLORADOR*/", (plantillas / "explorador.js").read_text(encoding="utf-8"))
    # Ambas versiones conservan los recursos visuales para lectura sin conexión.
    for ruta, mime in [
        ("plantillas/bogota.webp", "image/webp"),
        ("plantillas/stickers.webp", "image/webp"),
        ("plantillas/areas.webp", "image/webp"),
        ("plantillas/formatos.webp", "image/webp"),
        ("plantillas/analisis.webp", "image/webp"),
        ("plantillas/atenea.png", "image/png"),
        ("plantillas/academia.png", "image/png"),
        ("plantillas/favicon.png", "image/png"),
        ("vendor/dm-sans.woff2", "font/woff2"),
        ("vendor/bricolage.woff2", "font/woff2"),
    ]:
        contenido = b64encode((INFORMES / ruta).read_bytes()).decode("ascii")
        html = html.replace("{{" + ruta + "}}", f"data:{mime};base64,{contenido}")
    licencia = "\n".join(
        (INFORMES / f"vendor/{fuente}-LICENSE.txt").read_text(encoding="utf-8")
        for fuente in ("dm-sans", "bricolage")
    )
    html = html.replace("/*LICENCIA*/", f"/* {licencia} */")
    incrustado = json.dumps(datos, ensure_ascii=False).replace("</", "<\\/")
    salida = INFORMES / "tablero.html"
    salida.write_text(html.replace("/*DATOS*/null", incrustado), encoding="utf-8")
    # copia de un solo archivo para compartir: la librería de gráficos va dentro
    libreria = (INFORMES / "vendor" / "echarts.min.js").read_text(encoding="utf-8").replace("</script", "<\\/script")
    etiqueta = '<script src="vendor/echarts.min.js"></script>'
    assert etiqueta in html
    unico = html.replace(etiqueta, "<script>" + libreria + "</script>").replace("/*DATOS*/null", incrustado)
    (INFORMES / "compartir").mkdir(exist_ok=True)
    (INFORMES / "compartir" / "tablero_reentrenamiento_ia.html").write_text(unico, encoding="utf-8")
    return salida
