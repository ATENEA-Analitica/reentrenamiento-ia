"""Arma informes/tablero.html: plantilla mas los datos disponibles.

Cada bloque es un JSON en informes/datos/. Si un bloque no existe todavia
(cualitativo, contraste, fuentes), el tablero lo muestra como pendiente.
"""
from __future__ import annotations

import json

from . import descriptivo

INFORMES = descriptivo.INFORMES


def construir():
    datos = {}
    for bloque in ("descriptivo", "cualitativo", "contraste", "fuentes", "ia", "prospectiva", "masivo", "futuro", "oferta"):
        ruta = INFORMES / "datos" / f"{bloque}.json"
        datos[bloque] = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else None
    pot = INFORMES / "datos" / "potencial_ia.json"
    datos["potencial"] = json.loads(pot.read_text(encoding="utf-8")) if pot.exists() else None
    if datos["descriptivo"] is None:
        datos["descriptivo"] = descriptivo.construir()
    html = (INFORMES / "plantillas" / "tablero.html").read_text(encoding="utf-8")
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
