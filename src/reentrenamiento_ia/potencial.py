"""Habilidades que la IA puede mejorar: la demanda que no nombra la IA.

La lectura por palabras (ia.py) solo ve los avisos que escriben "inteligencia
artificial". Aqui la pregunta es otra: de las habilidades que el mercado si
pide hoy, cuales puede apoyar la IA de uso general y en que tema de formacion
caerian. Los lectores (.claude/agents/lector-ia.md) estiman el potencial de
cada concepto; este modulo lo cruza con las vacantes.

El potencial es una estimacion de lectura, no una medicion.
"""
from __future__ import annotations

import json
import re

import pandas as pd

from . import config, consolidar, ia

LECTURA = consolidar.MASIVO / "ia"
ORDEN = {"alto": 3, "medio": 2, "bajo": 1, "no_aplica": 0}
SIN_TEMA = {"ninguno", "otro", "", None}
# correcciones a mano sobre la lectura de los agentes: concepto -> potencial
AJUSTES = {"c0104": "no_aplica"}  # saber leer y escribir es un requisito de alfabetización, no una tarea que apoye la IA


def lectura() -> pd.DataFrame:
    filas = []
    for ruta in sorted(LECTURA.glob("tramo_*.json")):
        for f in json.loads(ruta.read_text(encoding="utf-8"))["lectura"]:
            filas.append(f)
    d = pd.DataFrame(filas).drop_duplicates("id")
    d["concepto"] = d["id"].str.lstrip("c").astype(int)
    d["potencial"] = d["potencial"].where(d["potencial"].isin(ORDEN), "no_aplica")
    for c, v in AJUSTES.items():
        d.loc[d["id"] == c, ["potencial", "tema", "uso"]] = [v, "ninguno", ""]
    d["ya_la_nombra"] = d["ya_la_nombra"].fillna(False).astype(bool)
    return d


def _nombre(ficha: dict) -> str:
    return re.sub(r"\s*\(\d+\)$", "", ficha["codigos"][0])


def construir() -> dict:
    lec = lectura()
    fichas = {int(f["id"].lstrip("c")): f
              for f in json.loads((consolidar.MASIVO / "conceptos.json").read_text(encoding="utf-8"))["conceptos"]}
    cc = pd.read_parquet(config.INTERMEDIO / "extraccion" / "codigos_conceptos.parquet")
    ctx = consolidar._contexto()
    total_v, total_p = int(ctx["vacantes"].sum()), int(ctx["puestos"].sum())

    d = cc.merge(lec[["concepto", "potencial", "tema", "uso", "ya_la_nombra"]], on="concepto", how="left")
    d["potencial"] = d["potencial"].fillna("no_aplica")
    d["orden"] = d["potencial"].map(ORDEN)
    d = d.join(ctx, on="clave", how="inner")

    # la mejor habilidad de cada texto de aviso
    mejor = d.groupby("clave")["orden"].max()
    ctx = ctx.join(mejor.rename("orden")).fillna({"orden": 0})
    nombra = set(cc.loc[cc["norma"].str.contains(ia.FAMILIAS["IA nombrada"], regex=True), "clave"])
    ctx["nombra_ia"] = ctx.index.isin(nombra)

    def parte(mascara) -> dict:
        v, p = int(ctx.loc[mascara, "vacantes"].sum()), int(ctx.loc[mascara, "puestos"].sum())
        return {"vacantes": v, "puestos": p, "pct_vacantes": round(100 * v / total_v, 1)}

    resumen = {
        "alto": parte(ctx["orden"] == 3),
        "alto_o_medio": parte(ctx["orden"] >= 2),
        "solo_medio": parte(ctx["orden"] == 2),
        "sin_apoyo_claro": parte(ctx["orden"] <= 1),
        "nombra_ia": parte(ctx["nombra_ia"]),
        "alto_sin_nombrar": parte((ctx["orden"] == 3) & ~ctx["nombra_ia"]),
    }
    v_alto, v_nombra = resumen["alto"]["vacantes"], max(resumen["nombra_ia"]["vacantes"], 1)
    resumen["razon"] = round(v_alto / v_nombra)

    # habilidades de potencial alto por aviso
    n_altas = d[d["orden"] == 3].groupby("clave")["concepto"].nunique()
    ctx = ctx.join(n_altas.rename("n_altas")).fillna({"n_altas": 0})
    resumen["altas_por_vacante"] = round(float((ctx["n_altas"] * ctx["vacantes"]).sum() / max(v_alto, 1)), 1)

    # por nivel de estudios
    niveles = []
    for g, t in ctx.groupby("grupo"):
        tv = int(t["vacantes"].sum())
        niveles.append({
            "nivel": g, "vacantes": tv,
            "pct_alto": round(100 * t.loc[t["orden"] == 3, "vacantes"].sum() / tv, 1),
            "pct_medio": round(100 * t.loc[t["orden"] == 2, "vacantes"].sum() / tv, 1),
            "pct_nombra": round(100 * t.loc[t["nombra_ia"], "vacantes"].sum() / tv, 2),
        })

    # por tema de formacion (potencial alto o medio)
    util = d[(d["orden"] >= 2) & ~d["tema"].isin(SIN_TEMA)]
    temas = []
    for tema, t in util.groupby("tema"):
        claves = ctx.loc[ctx.index.isin(t["clave"].unique())]
        claves_alto = ctx.loc[ctx.index.isin(t.loc[t["orden"] == 3, "clave"].unique())]
        v = int(claves["vacantes"].sum())
        por_nivel = (claves.groupby("grupo")["vacantes"].sum() / max(v, 1)).round(3).to_dict()
        conc = []
        por_concepto = t.drop_duplicates(["clave", "concepto"]).groupby("concepto")["vacantes"].sum().sort_values(ascending=False)
        for c, n in por_concepto.head(8).items():
            fila = lec[lec["concepto"] == c].iloc[0]
            conc.append({"concepto": _nombre(fichas[c]), "vacantes": int(n), "potencial": fila["potencial"],
                         "uso": fila["uso"], "cita": (fichas[c].get("citas") or [""])[0]})
        # por avisos distintos, para que un aviso repetido cientos de veces no domine
        nombres = claves["cargo"].str.strip().str.capitalize()
        cargos = nombres[~nombres.str.fullmatch(r"\d+", na=True)].value_counts().head(6)
        temas.append({
            "tema": tema, "vacantes": v, "puestos": int(claves["puestos"].sum()),
            "pct_vacantes": round(100 * v / total_v, 1),
            "vacantes_alto": int(claves_alto["vacantes"].sum()),
            "pct_alto": round(100 * claves_alto["vacantes"].sum() / total_v, 1),
            "nombra_ia": int(claves.loc[claves["nombra_ia"], "vacantes"].sum()),
            "conceptos": int(t["concepto"].nunique()),
            "nivel": por_nivel, "principales": conc,
            "cargos": [{"cargo": k, "vacantes": int(n)} for k, n in cargos.items()],
        })
    temas.sort(key=lambda x: (-x["vacantes_alto"], -x["vacantes"]))

    # las habilidades mas pedidas con potencial alto
    altas = d[d["orden"] == 3].drop_duplicates(["clave", "concepto"]).groupby("concepto")["vacantes"].sum()
    habilidades = []
    for c, n in altas.sort_values(ascending=False).head(25).items():
        fila = lec[lec["concepto"] == c].iloc[0]
        habilidades.append({"concepto": _nombre(fichas[c]), "vacantes": int(n), "pct_vacantes": round(100 * n / total_v, 1),
                            "tema": fila["tema"], "uso": fila["uso"]})

    conteo = lec["potencial"].value_counts().to_dict()
    salida = {
        "total_vacantes": total_v, "total_puestos": total_p,
        "conceptos_leidos": int(len(lec)), "conceptos_por_potencial": {k: int(conteo.get(k, 0)) for k in ORDEN},
        "resumen": resumen, "niveles": niveles, "temas": temas, "habilidades": habilidades,
        "nota": "El potencial es una estimación de lectura hecha concepto por concepto; no es una medición ni un pronóstico.",
    }
    lec_ruta = config.RAIZ / "informes" / "datos" / "potencial_lectura.json"
    if lec_ruta.exists():
        salida["lectura"] = json.loads(lec_ruta.read_text(encoding="utf-8"))
    ruta = config.RAIZ / "informes" / "datos" / "potencial_ia.json"
    ruta.write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
    return salida
