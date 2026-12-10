"""Tablas de demanda a partir de las vacantes clasificadas.

Dos medidas en todas las tablas:
- ofertas: vacantes publicadas (una por codigo).
- puestos: suma de la cantidad de puestos que ofrece cada vacante.
"""
from __future__ import annotations

import pandas as pd

from . import config
from .clasificar import GRUPO_IA, col_h, col_t
from .vacantes import ORDEN_NIVEL

SIN_SUPERIOR = ["Primaria", "Básica Secundaria", "Media", "Técnico"]
OFIMATICA = ["Excel", "Word", "PowerPoint", "Office / Microsoft 365", "Outlook", "Google Workspace"]


def _pct(a, b) -> float:
    return round(100 * a / b, 1) if b else 0.0


def perfil(d: pd.DataFrame) -> pd.DataFrame:
    partes = []
    for variable in ("territorio", "nivel_estudios", "rango_salarial", "tipo_contrato", "sector_economico"):
        g = d.groupby(variable).agg(ofertas=("codigo_vacante", "size"), puestos=("puestos", "sum")).reset_index()
        g = g.rename(columns={variable: "categoria"})
        g.insert(0, "variable", variable)
        g["pct_ofertas"] = (100 * g["ofertas"] / len(d)).round(1)
        g["pct_puestos"] = (100 * g["puestos"] / d["puestos"].sum()).round(1)
        if variable == "nivel_estudios":
            g["_o"] = g["categoria"].map({n: i for i, n in enumerate(ORDEN_NIVEL)})
            g = g.sort_values("_o").drop(columns="_o")
        else:
            g = g.sort_values("ofertas", ascending=False)
        partes.append(g)
    return pd.concat(partes, ignore_index=True)


def herramientas(d: pd.DataFrame) -> pd.DataFrame:
    filas = []
    for h in config.herramientas():
        m = d[col_h(h["herramienta"])]
        filas.append(
            {
                "grupo": h["grupo"],
                "herramienta": h["herramienta"],
                "ofertas": int(m.sum()),
                "puestos": int(d.loc[m, "puestos"].sum()),
                "pct_ofertas": _pct(m.sum(), len(d)),
                "pct_sin_educacion_superior": _pct(d.loc[m, "nivel_estudios"].isin(SIN_SUPERIOR).sum(), m.sum()),
            }
        )
    return pd.DataFrame(filas).sort_values("ofertas", ascending=False, ignore_index=True)


def tematicas(d: pd.DataFrame) -> pd.DataFrame:
    ofim = d[[col_h(h) for h in OFIMATICA]].any(axis=1)
    filas = []
    for t in config.tematicas():
        m = d["menciona_ia"] if t["ocupacion"] is None else d[col_t(t["id"])]
        s = d[m]
        filas.append(
            {
                "id": t["id"],
                "nivel": t["nivel"],
                "tematica": t["nombre"],
                "medida": "vacantes que mencionan IA" if t["ocupacion"] is None else "vacantes del oficio",
                "ofertas": len(s),
                "puestos": int(s["puestos"].sum()),
                "pct_ofertas": _pct(len(s), len(d)),
                "pct_puestos": _pct(s["puestos"].sum(), d["puestos"].sum()),
                "pct_sin_educacion_superior": _pct(s["nivel_estudios"].isin(SIN_SUPERIOR).sum(), len(s)),
                "pct_menciona_ia": _pct(s["menciona_ia"].sum(), len(s)),
                "pct_pide_ofimatica": _pct(ofim[m].sum(), len(s)),
                "salario_mas_frecuente": s["rango_salarial"].mode().iat[0] if len(s) else "",
            }
        )
    return pd.DataFrame(filas)


def herramientas_por_tematica(d: pd.DataFrame) -> pd.DataFrame:
    filas = []
    for t in config.tematicas():
        if t["ocupacion"] is None:
            continue
        s = d[d[col_t(t["id"])]]
        for h in config.herramientas():
            n = int(s[col_h(h["herramienta"])].sum())
            if n:
                filas.append(
                    {
                        "id": t["id"],
                        "tematica": t["nombre"],
                        "grupo": h["grupo"],
                        "herramienta": h["herramienta"],
                        "ofertas": n,
                        "pct_de_la_tematica": _pct(n, len(s)),
                    }
                )
    r = pd.DataFrame(filas)
    return r.sort_values(["id", "ofertas"], ascending=[True, False], ignore_index=True)


def menciones_ia(d: pd.DataFrame) -> pd.DataFrame:
    cols = {col_h(h["herramienta"]): h["herramienta"] for h in config.herramientas() if h["grupo"] == GRUPO_IA}
    s = d[d["menciona_ia"]].copy()
    s["terminos_ia"] = s[list(cols)].apply(lambda f: "; ".join(cols[c] for c in cols if f[c]), axis=1)
    return s[
        ["codigo_vacante", "titulo_vacante", "cargo", "territorio", "municipio", "sector_economico",
         "nivel_estudios", "rango_salarial", "puestos", "fecha_publicacion", "terminos_ia", "url_detalle_vacante"]
    ].sort_values("puestos", ascending=False, ignore_index=True)


def cargos_frecuentes(d: pd.DataFrame, n: int = 200) -> pd.DataFrame:
    cols_t = [c for c in d.columns if c.startswith("t__")]
    g = (
        d.assign(sin_tematica=~d[cols_t].any(axis=1))
        .groupby("cargo")
        .agg(ofertas=("codigo_vacante", "size"), puestos=("puestos", "sum"),
             sin_tematica=("sin_tematica", "first"), menciona_ia=("menciona_ia", "sum"))
        .sort_values("ofertas", ascending=False)
        .head(n)
        .reset_index()
    )
    return g


def construir() -> dict[str, pd.DataFrame]:
    d = pd.read_parquet(config.INTERMEDIO / "vacantes_clasificadas.parquet")
    tablas = {
        "perfil_vacantes": perfil(d),
        "demanda_por_tematica": tematicas(d),
        "herramientas": herramientas(d),
        "herramientas_por_tematica": herramientas_por_tematica(d),
        "vacantes_que_mencionan_ia": menciones_ia(d),
        "cargos_frecuentes": cargos_frecuentes(d),
    }
    config.SALIDA.mkdir(parents=True, exist_ok=True)
    for nombre, t in tablas.items():
        t.to_csv(config.SALIDA / f"{nombre}.csv", index=False, encoding="utf-8-sig")
    return tablas
