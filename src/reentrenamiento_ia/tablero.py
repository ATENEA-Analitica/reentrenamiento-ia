"""Arma informes/tablero.html: plantilla mas los datos disponibles.

Cada bloque es un JSON en informes/datos/. Si un bloque no existe todavia
(cualitativo, contraste, fuentes), el tablero lo muestra como pendiente.
"""
from __future__ import annotations

import json
from base64 import b64encode

from . import descriptivo

INFORMES = descriptivo.INFORMES


def construir():
    datos = {}
    for bloque in ("descriptivo", "cualitativo", "contraste", "fuentes", "ia", "prospectiva", "masivo", "futuro", "oferta", "pertinencia"):
        ruta = INFORMES / "datos" / f"{bloque}.json"
        datos[bloque] = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else None
    pot = INFORMES / "datos" / "potencial_ia.json"
    datos["potencial"] = json.loads(pot.read_text(encoding="utf-8")) if pot.exists() else None
    if datos["descriptivo"] is None:
        datos["descriptivo"] = descriptivo.construir()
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
