"""Rutas del proyecto y lectura de la configuracion."""
from __future__ import annotations

import os
import re
from pathlib import Path

import yaml

RAIZ = Path(os.environ.get("REIA_RAIZ", Path(__file__).resolve().parents[2]))
CONF = RAIZ / "conf"
ENTRADA = RAIZ / "data" / "entrada"
VACANTES_CSV = ENTRADA / "vacantes"
CORREOS = ENTRADA / "correos"
CURSOS = ENTRADA / "cursos"
INTERMEDIO = RAIZ / "data" / "intermedio"
SALIDA = RAIZ / "data" / "salida"
REF = RAIZ / "ref"


def herramientas() -> list[dict]:
    """Lista plana: grupo, herramienta, patron compilado."""
    crudo = yaml.safe_load((CONF / "herramientas.yaml").read_text(encoding="utf-8"))
    return [
        {"grupo": grupo, "herramienta": nombre, "patron": re.compile(patron)}
        for grupo, items in crudo.items()
        for nombre, patron in items.items()
    ]


def tematicas() -> list[dict]:
    crudo = yaml.safe_load((CONF / "tematicas.yaml").read_text(encoding="utf-8"))
    for t in crudo:
        t["ocupacion"] = re.compile(t["ocupacion"]) if t.get("ocupacion") else None
        t["contenido"] = re.compile(t["contenido"])
    return crudo
