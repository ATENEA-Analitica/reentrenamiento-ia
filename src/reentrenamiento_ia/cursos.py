"""Alinea un catalogo de cursos con la demanda que muestran las vacantes.

El catalogo es un CSV en data/entrada/cursos/. Sirve la plantilla de
conf/catalogo_plantilla.csv y tambien el CSV que produce la guia de busqueda
de recursos educativos abiertos (URL, Titulo, Institucion, Pais, Tipo_Recurso,
Temas_Especificos, ...). Se lee el texto de las columnas de titulo, temas,
descripcion y observaciones.

Puntaje de cada curso (0 a 100), primera version y sujeta a revision:
  mitad por las tematicas que trata, segun la participacion de esas tematicas
  en los puestos ofrecidos; mitad por las herramientas que ensena, segun la
  participacion de esas herramientas en las ofertas. Cada mitad se escala
  contra el mejor valor posible, para que el puntaje ordene y no se lea como
  una probabilidad.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from . import config
from .texto import normalizar, normalizar_serie

COLS_TEXTO = ("titulo", "curso", "nombre", "temas", "temas_especificos", "descripcion", "observaciones")


def leer_catalogo(origen: Path | None = None) -> pd.DataFrame:
    origen = origen or config.CURSOS
    rutas = sorted(origen.glob("*.csv"))
    if not rutas:
        raise FileNotFoundError(
            f"No hay catalogo de cursos en {origen}. Copie alli un CSV con las columnas de conf/catalogo_plantilla.csv."
        )
    partes = []
    for ruta in rutas:
        c = pd.read_csv(ruta, dtype=str, encoding="utf-8-sig").fillna("")
        c.columns = [normalizar(x).replace(" ", "_") for x in c.columns]
        c["archivo"] = ruta.name
        partes.append(c)
    return pd.concat(partes, ignore_index=True).fillna("")


def alinear(catalogo: pd.DataFrame, dem_tematicas: pd.DataFrame, dem_herramientas: pd.DataFrame) -> pd.DataFrame:
    cols = [c for c in COLS_TEXTO if c in catalogo.columns]
    if not cols:
        raise ValueError(f"El catalogo no tiene ninguna columna de texto: {COLS_TEXTO}")
    texto = normalizar_serie(catalogo[cols].agg(" ".join, axis=1))

    peso_t = dem_tematicas.set_index("id")["pct_puestos"].to_dict()
    peso_h = dem_herramientas.set_index("herramienta")["pct_ofertas"].to_dict()
    tems = config.tematicas()
    herr = config.herramientas()
    max_t = max(peso_t.values(), default=0) or 1
    max_h = max(peso_h.values(), default=0) or 1

    filas = []
    for txt in texto:
        ts = [t for t in tems if t["contenido"].search(txt)]
        hs = [h["herramienta"] for h in herr if h["patron"].search(txt)]
        dt = sum(peso_t.get(t["id"], 0) for t in ts)
        dh = sum(peso_h.get(h, 0) for h in hs)
        filas.append(
            {
                "tematicas": "; ".join(f'{t["id"]}. {t["nombre"]}' for t in ts),
                "herramientas": "; ".join(hs),
                "demanda_tematicas_pct_puestos": round(dt, 1),
                "demanda_herramientas_pct_ofertas": round(dh, 1),
                "puntaje": round(50 * min(dt / max_t, 1) + 50 * min(dh / max_h, 1), 1),
            }
        )
    r = pd.concat([catalogo.reset_index(drop=True), pd.DataFrame(filas)], axis=1)
    return r.sort_values("puntaje", ascending=False, ignore_index=True)


def construir() -> pd.DataFrame:
    catalogo = leer_catalogo()
    r = alinear(
        catalogo,
        pd.read_csv(config.SALIDA / "demanda_por_tematica.csv", encoding="utf-8-sig"),
        pd.read_csv(config.SALIDA / "herramientas.csv", encoding="utf-8-sig"),
    )
    r.to_csv(config.SALIDA / "cursos_alineados.csv", index=False, encoding="utf-8-sig")
    return r
