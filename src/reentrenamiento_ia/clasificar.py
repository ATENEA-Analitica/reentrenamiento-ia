"""Marca en cada vacante las herramientas que pide y las tematicas a las que
corresponde su oficio.

Dos lecturas distintas:
- herramientas: se buscan en titulo, cargo y descripcion (que pide la vacante).
- tematicas: se buscan solo en titulo y cargo (a que oficio pertenece).

Una vacante puede caer en varias tematicas (un asesor comercial de call
center cuenta en atencion al cliente y en ventas).
"""
from __future__ import annotations

import warnings

import pandas as pd

from . import config
from .texto import normalizar_serie

# Los patrones usan grupos solo para alternar; no se extraen.
warnings.filterwarnings("ignore", message="This pattern is interpreted as a regular expression")

GRUPO_IA = "inteligencia_artificial"


def col_h(nombre: str) -> str:
    return "h__" + nombre


def col_t(id_: int) -> str:
    return f"t__{id_}"


def clasificar(vac: pd.DataFrame) -> pd.DataFrame:
    oficio = normalizar_serie(vac["titulo_vacante"] + " " + vac["cargo"])
    todo = oficio + " " + normalizar_serie(vac["descripcion_vacante"])
    marcas = {}
    herr = config.herramientas()
    for h in herr:
        marcas[col_h(h["herramienta"])] = todo.str.contains(h["patron"], regex=True)
    cols_ia = [col_h(h["herramienta"]) for h in herr if h["grupo"] == GRUPO_IA]
    for t in config.tematicas():
        if t["ocupacion"] is not None:
            marcas[col_t(t["id"])] = oficio.str.contains(t["ocupacion"], regex=True)
    m = pd.DataFrame(marcas, index=vac.index)
    m["menciona_ia"] = m[cols_ia].any(axis=1)
    m["n_herramientas"] = m[[c for c in m.columns if c.startswith("h__")]].sum(axis=1)
    return pd.concat([vac, m], axis=1)


def construir() -> pd.DataFrame:
    vac = pd.read_parquet(config.INTERMEDIO / "vacantes.parquet")
    d = clasificar(vac)
    d.to_parquet(config.INTERMEDIO / "vacantes_clasificadas.parquet", index=False)
    return d
