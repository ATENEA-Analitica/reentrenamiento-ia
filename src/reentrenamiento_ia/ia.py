"""Lectura dirigida: que piden las vacantes en torno a la inteligencia artificial.

Es un paso de contraste, posterior a la extraccion. Los codigos ya emergieron
de los avisos sin buscar nada; aqui se filtran los que nombran IA,
automatizacion o trabajo con datos, para responder la pregunta del proyecto:
que formacion en IA tiene demanda visible en las vacantes.

Las familias se definen por las palabras del propio codigo. "Capacidad
analitica" como cualidad personal no cuenta como trabajo con datos.
"""
from __future__ import annotations

import json
import re

import pandas as pd

from . import config, consolidar, descriptivo, extraer
from .cualitativo import GRUPO_NIVEL

FAMILIAS = {
    "IA nombrada": r"inteligencia artificial|\bia\b|\bai\b|machine learning|aprendizaje automatico|aprendizaje de maquina|"
                   r"\bllms?\b|chatgpt|copilot|\bgemini\b|\bclaude\b|prompt|generativa|\bgpt\b|modelos? de lenguaje|deep learning|"
                   r"aprendizaje profundo|vision por computador|vision artificial|\bnlp\b|lenguaje natural|redes neuronales|chatbot|"
                   r"agentes? inteligentes?|agentes? conversacional",
    "Automatización": r"automatiz|\brpa\b|power automate|\bmacros?\b|\bvba\b|\bn8n\b|zapier|\bmake\b|uipath|robotizacion|bots?\b",
    "Datos y analítica": r"power bi|\bsql\b|python|\btableau\b|looker|ciencia de datos|analitica de datos|analisis de datos|"
                         r"visualizacion de datos|big data|\betl\b|bases? de datos (con )?(sql|oracle|relacional)|administrar bases? de datos|data ?warehouse|modelos? estadistic|"
                         r"mineria de datos|dashboards?|tableros? de control|\bdax\b|databricks|\br\b y python|cientifico de datos",
}
# dentro de "IA nombrada": que se espera que la persona haga con la IA
USOS_IA = {
    "Usar herramientas de IA en el trabajo": r"\busar\b|\butilizar\b|\bmanejar\b|\bmanejo\b|\baplicar\b|\bapoyarse\b|\baprovechar\b|herramientas|"
                                             r"\bcon (inteligencia artificial|ia)\b|\bcon apoyo de\b|generar|crear|redactar|editar",
    "Construir o entrenar soluciones de IA": r"desarrollar|construir|entrenar|disenar|implementar|programar|modelos?|machine learning|"
                                             r"aprendizaje automatico|deep learning|integrar|desplegar|arquitectura",
    "Enseñar o acompañar a otros en IA": r"ensenar|formar|capacitar|orientar|docen|dictar|instruir",
    "Conocer o interesarse por la IA": r"conocer|conocimiento|interes|curiosidad|entender|comprender|nociones",
}


def _vacantes() -> pd.DataFrame:
    v = pd.read_parquet(config.INTERMEDIO / "vacantes.parquet")
    v["clave"] = [extraer.clave(t, d) for t, d in zip(v["titulo_vacante"].fillna(""), v["descripcion_vacante"].fillna(""))]
    v["grupo"] = v["nivel_estudios"].map(GRUPO_NIVEL).fillna("otro")
    return v


def _tabla(v: pd.DataFrame, col: str, total: pd.Series | None = None, n: int = 12) -> list[dict]:
    g = v.groupby(col).agg(vacantes=("codigo_vacante", "size"), puestos=("puestos", "sum")).sort_values("vacantes", ascending=False)
    if total is not None:
        g["pct_del_grupo"] = (100 * g["vacantes"] / total.reindex(g.index)).round(2)
    return [{"nombre": str(i), **{k: (float(x) if k == "pct_del_grupo" else int(x)) for k, x in f.items()}} for i, f in g.head(n).iterrows()]


def construir(modelo: str = consolidar.MODELO) -> dict:
    c = consolidar.codigos(modelo)
    c = c[c["cita_literal"]]
    v = _vacantes()
    for fam, patron in FAMILIAS.items():
        c[fam] = c["norma"].str.contains(patron, regex=True)
    c.loc[c["norma"].str.contains(r"capacidad analitica|pensar analitic|pensamiento analitic|habilidades analiticas"), "Datos y analítica"] = False
    c.loc[c["Automatización"] & c["norma"].str.contains(r"automatizacion industrial|automatismos|\bplc\b"), "Automatización"] = True
    total_v, total_p = len(v), int(v["puestos"].sum())
    por_nivel, por_sector = v["grupo"].value_counts(), v["sector_economico"].value_counts()
    r = {"total_vacantes": total_v, "total_puestos": total_p, "textos_leidos": int(c["clave"].nunique()),
         "codigos": int(len(c)), "familias": []}
    claves_fam = {}
    for fam in FAMILIAS:
        cf = c[c[fam]]
        claves = set(cf["clave"])
        claves_fam[fam] = claves
        vf = v[v["clave"].isin(claves)]
        top = cf.groupby("norma").agg(codigo=("codigo", lambda s: s.mode().iat[0]), textos=("clave", "nunique")) \
                .sort_values("textos", ascending=False).head(25)
        otros = c[c["clave"].isin(claves) & ~c[fam] & (c["tipo"] != "condicion")]
        acomp = otros.groupby("norma").agg(codigo=("codigo", "first"), textos=("clave", "nunique")).sort_values("textos", ascending=False).head(15)
        citas = cf.drop_duplicates("norma").sample(min(8, cf["norma"].nunique()), random_state=1)[["codigo", "cita"]].to_dict("records")
        r["familias"].append({
            "familia": fam, "vacantes": int(len(vf)), "puestos": int(vf["puestos"].sum()),
            "pct_vacantes": round(100 * len(vf) / total_v, 2),
            "exigencia": cf["exigencia"].value_counts(normalize=True).round(3).to_dict(),
            "codigos": [{"codigo": f.codigo, "textos": int(f.textos)} for f in top.itertuples()],
            "acompanan": [{"codigo": f.codigo, "textos": int(f.textos)} for f in acomp.itertuples()],
            "nivel": _tabla(vf, "grupo", por_nivel), "sector": _tabla(vf, "sector_economico", por_sector, 10),
            "cargos": _tabla(vf, "cargo", n=15), "salario": _tabla(vf, "rango_salarial", n=12),
            "teletrabajo_pct": round(100 * float(vf["teletrabajo"].mean()), 1) if len(vf) else 0,
            "citas": citas,
        })
    alguna = set().union(*claves_fam.values())
    r["alguna_familia"] = {"vacantes": int(v["clave"].isin(alguna).sum()), "pct": round(100 * float(v["clave"].isin(alguna).mean()), 2)}
    r["cruces"] = {f"{a} + {b}": int(v["clave"].isin(claves_fam[a] & claves_fam[b]).sum())
                   for i, a in enumerate(FAMILIAS) for b in list(FAMILIAS)[i + 1:]}
    ia = c[c["IA nombrada"]]
    usos = []
    resto = pd.Series(True, index=ia.index)
    for uso, patron in USOS_IA.items():
        m = ia["norma"].str.contains(patron, regex=True) & resto
        resto &= ~m
        sub = ia[m]
        usos.append({"uso": uso, "textos": int(sub["clave"].nunique()), "vacantes": int(v["clave"].isin(set(sub["clave"])).sum()),
                     "ejemplos": sub["codigo"].value_counts().head(6).index.tolist()})
    sub = ia[resto]
    usos.append({"uso": "Otros", "textos": int(sub["clave"].nunique()), "vacantes": int(v["clave"].isin(set(sub["clave"])).sum()),
                 "ejemplos": sub["codigo"].value_counts().head(6).index.tolist()})
    r["usos_ia"] = usos
    vi = v[v["clave"].isin(claves_fam["IA nombrada"])]
    sem = vi.assign(semana=vi["fecha_publicacion"].dt.to_period("W").dt.start_time.dt.strftime("%Y-%m-%d")).groupby("semana").size()
    tot = v.assign(semana=v["fecha_publicacion"].dt.to_period("W").dt.start_time.dt.strftime("%Y-%m-%d")).groupby("semana").size()
    r["ia_por_semana"] = [{"semana": s, "vacantes": int(sem.get(s, 0)), "pct": round(100 * float(sem.get(s, 0)) / float(n), 2)} for s, n in tot.items() if n >= 500]
    lectura = descriptivo.INFORMES / "datos" / "ia_lectura.json"  # interpretacion escrita a mano, candidata
    if lectura.exists():
        r["lectura"] = json.loads(lectura.read_text(encoding="utf-8"))
    ruta = descriptivo.INFORMES / "datos" / "ia.json"
    ruta.write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    return r
