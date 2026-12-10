"""Soporte del análisis cualitativo (teoría fundamentada) de las vacantes.

La lectura y la codificación la hacen agentes (ver .claude/agents/). Este
modulo solo hace lo mecanico: sacar los lotes de muestreo, reunir lo que los
agentes escriben y medir la saturacion.

Muestreo de la primera iteracion: maxima variacion, sin usar ninguna variable
sustantiva. Se quitan los textos repetidos y se reparte por igual entre
niveles de estudio, para que no dominen los avisos masivos de nivel medio.
Las iteraciones siguientes son muestreo teorico: se dirigen con el memo axial.
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from . import config

CUALI = config.RAIZ / "cualitativo"
LOTES, ABIERTA, AXIAL = CUALI / "lotes", CUALI / "abierta", CUALI / "axial"

GRUPO_NIVEL = {
    "Primaria": "hasta secundaria", "Básica Secundaria": "hasta secundaria",
    "Media": "media", "Técnico": "técnico o tecnólogo", "Tecnológico": "técnico o tecnólogo",
    "Universitarios": "universitario", "Especialización": "posgrado",
    "Maestría": "posgrado", "Doctorado": "posgrado",
}
CAMPOS = ["codigo_vacante", "titulo_vacante", "cargo", "descripcion_vacante", "nivel_estudios",
          "rango_salarial", "sector_economico", "meses_experiencia", "municipio", "fecha_publicacion"]


def _ya_muestreadas() -> set[str]:
    return {v["codigo_vacante"] for f in LOTES.glob("lote_*.json") for v in json.loads(f.read_text(encoding="utf-8"))}


def muestrear(n_lotes: int = 8, por_lote: int = 25, semilla: int = 20261210, filtro: str | None = None) -> list[Path]:
    """Escribe n_lotes nuevos. `filtro` es una expresion de pandas.query para
    el muestreo teorico (por ejemplo: "nivel_estudios == 'Primaria'")."""
    d = pd.read_parquet(config.INTERMEDIO / "vacantes.parquet")
    d = d.drop_duplicates(["titulo_vacante", "descripcion_vacante"]).drop_duplicates("descripcion_vacante")
    d = d[d["descripcion_vacante"].str.len() >= 150]
    d = d[~d["codigo_vacante"].isin(_ya_muestreadas())]
    if filtro:
        d = d.query(filtro)
    d = d.assign(grupo=d["nivel_estudios"].map(GRUPO_NIVEL).fillna("otro"))
    total = n_lotes * por_lote
    grupos = [g for g in d["grupo"].unique() if g != "otro"] or ["otro"]
    cuota = -(-total // len(grupos))
    m = pd.concat([
        d[d["grupo"] == g].sample(min(cuota, (d["grupo"] == g).sum()), random_state=semilla) for g in grupos
    ]).sample(frac=1, random_state=semilla).head(total)
    m["fecha_publicacion"] = m["fecha_publicacion"].dt.strftime("%Y-%m-%d")
    LOTES.mkdir(parents=True, exist_ok=True)
    inicio = len(list(LOTES.glob("lote_*.json")))
    rutas = []
    for i in range(n_lotes):
        parte = m.iloc[i * por_lote:(i + 1) * por_lote]
        if parte.empty:
            break
        ruta = LOTES / f"lote_{inicio + i + 1:03d}.json"
        ruta.write_text(parte[CAMPOS].to_json(orient="records", force_ascii=False, indent=1), encoding="utf-8")
        rutas.append(ruta)
    return rutas


def reunir() -> pd.DataFrame:
    """Una fila por codigo abierto, con el contexto de su vacante."""
    contexto = {v["codigo_vacante"]: v for f in LOTES.glob("lote_*.json") for v in json.loads(f.read_text(encoding="utf-8"))}
    filas = []
    for f in sorted(ABIERTA.glob("lote_*.json")):
        for v in json.loads(f.read_text(encoding="utf-8"))["vacantes"]:
            c = contexto.get(str(v["codigo_vacante"]), {})
            for k, h in enumerate(v.get("habilidades", []), 1):
                filas.append({
                    "id": f'{v["codigo_vacante"]}-{k}', "lote": f.stem, "codigo_vacante": str(v["codigo_vacante"]),
                    "cargo": c.get("cargo", ""), "nivel_estudios": c.get("nivel_estudios", ""),
                    "sector_economico": c.get("sector_economico", ""), "fecha_publicacion": c.get("fecha_publicacion", ""),
                    **{x: h.get(x, "") for x in ("codigo", "cita", "propiedades", "exigencia", "dimension", "subcategoria_sugerida")},
                })
    return pd.DataFrame(filas)


def preparar_axial() -> Path:
    d = reunir()
    AXIAL.mkdir(parents=True, exist_ok=True)
    ruta = AXIAL / "codigos_para_axial.json"
    cols = ["id", "codigo", "cita", "propiedades", "exigencia", "dimension", "subcategoria_sugerida", "cargo", "nivel_estudios"]
    ruta.write_text(d[cols].to_json(orient="records", force_ascii=False, indent=1), encoding="utf-8")
    return ruta


def saturacion() -> pd.DataFrame:
    """Por lote, en orden: cuantas categorias axiales aparecen por primera vez."""
    d = reunir()
    asign = json.loads((AXIAL / "categorias.json").read_text(encoding="utf-8"))["asignaciones"]
    d["categoria"] = d["id"].map(asign).fillna("sin_categoria")
    vistas: set[str] = set()
    filas = []
    for lote, g in d.groupby("lote", sort=True):
        cats = set(g["categoria"]) - {"sin_categoria"}
        nuevas = cats - vistas
        vistas |= cats
        filas.append({"lote": lote, "vacantes": g["codigo_vacante"].nunique(), "codigos": len(g),
                      "categorias_en_lote": len(cats), "categorias_nuevas": len(nuevas),
                      "categorias_acumuladas": len(vistas), "sin_categoria": int((g["categoria"] == "sin_categoria").sum())})
    return pd.DataFrame(filas)


def exportar() -> dict:
    """Reune la codificacion abierta y la axial en informes/datos/cualitativo.json."""
    d = reunir()
    ax = json.loads((AXIAL / "categorias.json").read_text(encoding="utf-8"))
    d["categoria"] = d["id"].map(ax["asignaciones"]).fillna("sin_categoria")
    d["grupo"] = d["nivel_estudios"].map(GRUPO_NIVEL).fillna("otro")
    niveles = ["hasta secundaria", "media", "técnico o tecnólogo", "universitario", "posgrado"]
    por_nivel = d.drop_duplicates("codigo_vacante")["grupo"].value_counts().to_dict()
    incipientes = set(ax.get("incipientes", []))
    cats = []
    for c in ax["categorias"]:
        g = d[d["categoria"] == c["categoria"]]
        if g.empty:
            continue
        cats.append({
            **{k: c.get(k) for k in ("categoria", "definicion", "dimensiones", "paradigma", "codigos_representativos", "cita_ejemplar")},
            "codigos": len(g), "vacantes": int(g["codigo_vacante"].nunique()),
            "exigencia": g["exigencia"].value_counts().to_dict(),
            "por_nivel": g.drop_duplicates("codigo_vacante")["grupo"].value_counts().to_dict(),
            "incipiente": c["categoria"] in incipientes,
        })
    in_vivo = []
    for f in sorted(ABIERTA.glob("lote_*.json")):
        for v in json.loads(f.read_text(encoding="utf-8"))["vacantes"]:
            in_vivo.extend(v.get("codigos_in_vivo", [])[:1])
    sat = saturacion()
    r = {
        "n_vacantes": int(d["codigo_vacante"].nunique()), "n_codigos": len(d), "fases_hechas": 3,
        "sin_categoria": int((d["categoria"] == "sin_categoria").sum()),
        "niveles": niveles, "vacantes_por_nivel": {n: int(por_nivel.get(n, 0)) for n in niveles},
        "categorias": cats, "relaciones": ax.get("relaciones", []), "memo_axial": ax.get("memo_axial", ""),
        "saturacion": sat.to_dict("records"), "in_vivo": in_vivo[:60],
        "nota_saturacion": ax.get("nota_saturacion", "") + " Ojo con la curva: las categorías se construyeron después de leer"
                           " los ocho lotes, así que mide qué tan pronto aparece cada una, no si aparecerían otras con más avisos.",
    }
    prox = AXIAL / "proximo_muestreo.json"
    r["proximo"] = json.loads(prox.read_text(encoding="utf-8")) if prox.exists() else []
    ruta = config.RAIZ / "informes" / "datos" / "cualitativo.json"
    ruta.write_text(json.dumps(r, ensure_ascii=False), encoding="utf-8")
    d.to_csv(CUALI / "libro_codigos.csv", index=False, encoding="utf-8-sig")
    return r
