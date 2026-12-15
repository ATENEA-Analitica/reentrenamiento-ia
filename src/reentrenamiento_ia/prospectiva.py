"""Vision de futuro: las vacantes de hoy frente al Future of Jobs Report 2027.

El informe del Foro Economico Mundial dice hacia donde esperan los grandes
empleadores que vayan los cargos y las habilidades entre 2027 y 2032. Las
vacantes dicen que se pide hoy en Bogota y Cundinamarca. Este modulo pone las
dos cosas en el mismo plano:

  1. Cargos: cuantas vacantes de hoy estan en familias de cargos que el
     informe espera que crezcan o que caigan, y cuantas de ellas piden tareas
     que la IA ya apoya.
  2. Habilidades: que tanto se pide hoy cada habilidad del informe y cuanto
     esperan los empleadores que aumente a 2032.

Es un contraste, no un pronostico propio. La expectativa es de una encuesta a
grandes empleadores; las vacantes son la foto de dos meses. La asignacion de
cargos a familias es por palabras del titulo (conf/prospectiva.yaml) y la
equivalencia de habilidades es de lectura (conf/marco_wef.yaml).
"""
from __future__ import annotations

import json
import re

import pandas as pd
import yaml

from . import config, consolidar, potencial
from .texto import normalizar_serie

DATOS = config.RAIZ / "informes" / "datos"


def _conf() -> dict:
    return yaml.safe_load((config.CONF / "prospectiva.yaml").read_text(encoding="utf-8"))


def _alto_por_texto() -> pd.Series:
    """Por texto de aviso: si pide al menos una habilidad con apoyo alto de la IA."""
    lec = potencial.lectura()
    cc = pd.read_parquet(config.INTERMEDIO / "extraccion" / "codigos_conceptos.parquet", columns=["clave", "concepto"])
    d = cc.merge(lec[["concepto", "potencial"]], on="concepto", how="left")
    return d.assign(alto=d["potencial"].eq("alto")).groupby("clave")["alto"].max()


def roles(conf: dict) -> tuple[list[dict], dict]:
    v = pd.read_parquet(config.INTERMEDIO / "vacantes.parquet",
                        columns=["codigo_vacante", "titulo_vacante", "descripcion_vacante", "cargo", "puestos", "nivel_estudios"])
    v["clave"] = [consolidar.extraer.clave(t, d) for t, d in zip(v["titulo_vacante"].fillna(""), v["descripcion_vacante"].fillna(""))]
    v["alto"] = v["clave"].map(_alto_por_texto()).fillna(False).astype(bool)
    v["grupo"] = v["nivel_estudios"].map(consolidar.GRUPO_NIVEL).fillna("otro")
    titulo = normalizar_serie(v["titulo_vacante"].fillna("") + " | " + v["cargo"].fillna(""))
    total_v, total_p = len(v), int(v["puestos"].sum())

    v["familia"] = None
    for f in conf["familias"]:  # la primera familia que coincide se queda con el aviso
        m = titulo.str.contains(re.sub(r"\((?!\?)", "(?:", f["patron"]), regex=True) & v["familia"].isna()
        v.loc[m, "familia"] = f["familia"]

    filas = []
    for f in conf["familias"]:
        t = v[v["familia"] == f["familia"]]
        if t.empty:
            continue
        nombres = t.drop_duplicates("clave")["cargo"].str.strip().str.capitalize()
        filas.append({
            "familia": f["familia"], "rol_informe": f["rol_informe"], "original": f.get("original"),
            "neto_colombia": f.get("neto_colombia"), "neto_global": f.get("neto_global"),
            "direccion": f["direccion"], "fuente": f.get("fuente"),
            "vacantes": len(t), "pct_vacantes": round(100 * len(t) / total_v, 1),
            "puestos": int(t["puestos"].sum()), "pct_puestos": round(100 * t["puestos"].sum() / total_p, 1),
            "pct_alto": round(100 * t["alto"].mean(), 1), "vacantes_alto": int(t["alto"].sum()),
            "nivel": (t["grupo"].value_counts(normalize=True).round(3)).to_dict(),
            "cargos": [{"cargo": k, "avisos": int(n)} for k, n in nombres.value_counts().head(5).items()],
        })

    def suma(direccion: str) -> dict:
        t = v[v["familia"].isin([f["familia"] for f in filas if f["direccion"] == direccion])]
        return {"vacantes": len(t), "pct_vacantes": round(100 * len(t) / total_v, 1), "puestos": int(t["puestos"].sum()),
                "pct_puestos": round(100 * t["puestos"].sum() / total_p, 1),
                "pct_alto": round(100 * t["alto"].mean(), 1) if len(t) else None}

    sin = v[v["familia"].isna()]
    resumen = {"total_vacantes": total_v, "total_puestos": total_p,
               "cae": suma("cae"), "crece": suma("crece"), "estable": suma("estable"),
               "sin_familia": {"vacantes": len(sin), "pct_vacantes": round(100 * len(sin) / total_v, 1),
                               "pct_alto": round(100 * sin["alto"].mean(), 1)},
               "pct_alto_total": round(100 * v["alto"].mean(), 1)}
    return filas, resumen


def habilidades() -> list[dict]:
    marco = yaml.safe_load((config.CONF / "marco_wef.yaml").read_text(encoding="utf-8"))
    cats = {c["categoria"]: c for c in json.loads((DATOS / "masivo.json").read_text(encoding="utf-8"))["categorias"]}
    ia = json.loads((DATOS / "ia.json").read_text(encoding="utf-8"))
    especial = {"ia_nombrada": (ia["familias"][0]["pct_vacantes"], "avisos que escriben «inteligencia artificial»"),
                "ia_amplia": (ia["alguna_familia"]["pct"], "avisos que nombran IA, automatización o trabajo con datos")}
    filas = []
    for h in marco["habilidades"]:
        e = marco["equivalencias"].get(h["nombre"], {})
        if e.get("especial"):
            hoy, con = especial[e["especial"]]
        elif e.get("categoria"):
            hoy, con = cats[e["categoria"]]["pct_vacantes"], e["categoria"]
        else:
            hoy, con = None, None
        filas.append({"habilidad": re.sub(r"\s*\(\*\)$", "", h["nombre"]), "grupo": h["grupo"],
                      "base_2027": h["base_2027"], "neto_2032": h["neto_2032"], "dificil": h["dificil"],
                      "hoy_pct": hoy, "se_mide_con": con, "nota": e.get("nota")})
    return filas


def construir() -> dict:
    conf = _conf()
    filas, resumen = roles(conf)
    salida = {
        "nota": ("Contraste entre lo que se pide hoy en Bogotá y Cundinamarca y lo que los grandes empleadores esperan a "
                 "2032. No es un pronóstico propio: la expectativa viene de una encuesta y las vacantes son la foto de "
                 "dos meses. La asignación de cargos y la equivalencia de habilidades son lecturas por revisar."),
        "fuente": conf["fuente"], "horizonte": conf["horizonte"],
        "cabecera": conf.get("cabecera", {}), "colombia": conf.get("colombia", {}),
        "formacion": conf.get("formacion", {}), "horas": conf.get("horas", []),
        "macrotendencias": conf.get("macrotendencias", []), "citas": conf.get("citas", []),
        "limites": conf.get("limites", []),
        "resumen": resumen, "roles": filas, "habilidades": habilidades(),
    }
    lec = DATOS / "futuro_lectura.json"
    if lec.exists():
        salida["lectura"] = json.loads(lec.read_text(encoding="utf-8"))
    (DATOS / "futuro.json").write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
    return salida
