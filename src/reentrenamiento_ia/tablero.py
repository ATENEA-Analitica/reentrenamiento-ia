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
    for bloque in ("descriptivo", "cualitativo", "contraste", "fuentes", "ia", "prospectiva", "masivo"):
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
    return salida
