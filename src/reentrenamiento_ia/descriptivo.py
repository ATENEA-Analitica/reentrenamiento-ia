"""Analisis descriptivo de las vacantes, leido desde los datos y sin marcos
externos. Escribe informes/datos/descriptivo.json, que alimenta el tablero.

Sobre las fechas: la descarga trae solo vacantes vigentes en la fecha de
corte y casi todas duran 60 dias. Por eso la ventana util empieza unos 60 dias
antes del corte; lo anterior son pocas vacantes de vigencia larga. No es una
serie historica: es el inventario abierto ese dia, ordenado por fecha de
publicacion.
"""
from __future__ import annotations

import json
import re
from collections import Counter

import pandas as pd

from . import config
from .texto import normalizar_serie
from .vacantes import ORDEN_NIVEL

INFORMES = config.RAIZ / "informes"
ORDEN_SALARIO = [
    "Menos del Salario Mínimo", "$589.500 - $884.250", "$884.251 - $1.000.000", "$1.000.001 - $1.500.000",
    "$1.500.001 - $2.000.000", "$2.000.001 - $3.000.000", "$3.000.001 - $4.000.000", "$4.000.001 - $6.000.000",
    "$6.000.001 - $8.000.000", "$8.000.001 - $10.000.000", "$10.000.001 - $12.000.000",
    "$12.000.001 - $15.000.000", "Mayor de $15.000.001", "A Convenir",
]
VACIAS = set("""a al ante bajo con contra de del desde durante e el ella en entre es esta este esto estamos hacia hasta la las
lo los mas me mi no nos nuestra nuestro o para por que se sea ser si sin sobre su sus te tu un una uno y ya como son tiene
tener muy tambien cada todo toda todos todas le les esta estan somos busca buscamos requiere requerimos importante empresa
sector cargo persona personas vacante oferta empleo trabajo trabajar equipo unete nuestro nuestra ti eres quieres hacer parte
oportunidad compania organizacion encuentra busqueda solicita necesita tu tus asi cual donde cuando mas minimo minima ano anos
meses mes dia dias experiencia lunes martes miercoles jueves viernes sabado sabados domingo domingos horario salario contrato
funciones requisitos conocimiento conocimientos manejo area areas etc entre otros otras debe deben contar cuenta ofrecemos
beneficios ley prestaciones laboral laborales pago indefinido obra labor termino fijo tipo bogota 000 smlv smmlv""".split())


def _tabla(d, col, orden=None, top=None):
    g = d.groupby(col).agg(ofertas=("puestos", "size"), puestos=("puestos", "sum")).reset_index()
    if orden:
        g["_o"] = g[col].map({v: i for i, v in enumerate(orden)}).fillna(99)
        g = g.sort_values("_o").drop(columns="_o")
    else:
        g = g.sort_values("ofertas", ascending=False)
    if top:
        g = g.head(top)
    return g.rename(columns={col: "categoria"}).to_dict("records")


def _cargo_limpio(s: pd.Series) -> pd.Series:
    t = normalizar_serie(s).str.replace(r"\([^)]*\)|/a\b|\(a\)|[^a-z0-9 ]", " ", regex=True)
    return t.str.replace(r"\s+", " ", regex=True).str.strip()


def _lexico(titulos: pd.Series, n: int = 60):
    uni, bi = Counter(), Counter()
    for t in normalizar_serie(titulos):
        p = [w for w in re.findall(r"[a-z]{3,}", t) if w not in VACIAS]
        uni.update(set(p))
        bi.update({f"{a} {b}" for a, b in zip(p, p[1:])})
    return ([{"termino": k, "ofertas": v} for k, v in uni.most_common(n)],
            [{"termino": k, "ofertas": v} for k, v in bi.most_common(n)])


def construir() -> dict:
    d = pd.read_parquet(config.INTERMEDIO / "vacantes.parquet")
    corte = d["fecha_vencimiento"].min()            # no hay vencidas: el minimo es el dia de la descarga
    d["vigencia"] = (d["fecha_vencimiento"] - d["fecha_publicacion"]).dt.days
    d["restan"] = (d["fecha_vencimiento"] - corte).dt.days
    inicio = corte - pd.Timedelta(days=59)
    v = d[d["fecha_publicacion"] >= inicio].copy()   # ventana util
    v["semana"] = v["fecha_publicacion"].dt.to_period("W-SUN").dt.start_time
    total_o, total_p = len(d), int(d["puestos"].sum())

    diario = (v.groupby(["fecha_publicacion", "territorio"]).agg(ofertas=("puestos", "size"), puestos=("puestos", "sum"))
              .reset_index())
    diario["fecha"] = diario.pop("fecha_publicacion").dt.strftime("%Y-%m-%d")
    dias = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
    por_dia = v.groupby(v["fecha_publicacion"].dt.dayofweek).agg(ofertas=("puestos", "size"), fechas=("fecha_publicacion", "nunique"))
    semana_nivel = pd.crosstab(v["semana"].dt.strftime("%Y-%m-%d"), v["nivel_estudios"])
    semana_nivel = semana_nivel[[c for c in ORDEN_NIVEL if c in semana_nivel.columns]]
    vence = d[d["restan"] <= 60].groupby(d["fecha_vencimiento"].dt.to_period("W-SUN").dt.start_time).agg(
        ofertas=("puestos", "size"), puestos=("puestos", "sum")).reset_index()
    vence["semana"] = vence.pop("fecha_vencimiento").dt.strftime("%Y-%m-%d")

    exp = pd.cut(d["meses_experiencia"].fillna(0), [-1, 0, 6, 12, 24, 36, 60, 10_000],
                 labels=["Sin experiencia", "1 a 6 meses", "7 a 12", "13 a 24", "25 a 36", "37 a 60", "Más de 60"])
    nivel_exp = pd.crosstab(d["nivel_estudios"], exp).reindex([n for n in ORDEN_NIVEL if n in set(d["nivel_estudios"])])
    nivel_sal = pd.crosstab(d["nivel_estudios"], d["rango_salarial"]).reindex(
        index=[n for n in ORDEN_NIVEL if n in set(d["nivel_estudios"])], columns=ORDEN_SALARIO, fill_value=0)

    d["cargo_limpio"] = _cargo_limpio(d["cargo"])
    cargos = (d.groupby("cargo_limpio").agg(ofertas=("puestos", "size"), puestos=("puestos", "sum"),
                                             nivel=("nivel_estudios", lambda s: s.mode().iat[0]),
                                             salario=("rango_salarial", lambda s: s.mode().iat[0]))
              .sort_values("ofertas", ascending=False).head(40).reset_index().rename(columns={"cargo_limpio": "cargo"}))
    tam = pd.cut(d["puestos"], [0, 1, 5, 20, 99, 10_000], labels=["1 puesto", "2 a 5", "6 a 20", "21 a 99", "100 o más"])
    tamano = (d.assign(categoria=tam.astype(str)).groupby("categoria", sort=False)
              .agg(ofertas=("puestos", "size"), puestos=("puestos", "sum")).reindex(list(tam.cat.categories)).reset_index())
    prest = d["nombre_prestador"].str.split(",").str[0].str.strip()
    uni, bi = _lexico(d["titulo_vacante"])
    largo = d["descripcion_vacante"].str.len()

    r = {
        "corte": corte.strftime("%Y-%m-%d"),
        "ventana": [inicio.strftime("%Y-%m-%d"), d["fecha_publicacion"].max().strftime("%Y-%m-%d")],
        "kpi": {
            "ofertas": total_o, "puestos": total_p,
            "ofertas_bogota": int((d["territorio"] == "Bogotá").sum()),
            "puestos_bogota": int(d.loc[d["territorio"] == "Bogotá", "puestos"].sum()),
            "ofertas_en_ventana": len(v), "ofertas_antes_de_ventana": total_o - len(v),
            "vigencia_60_dias_pct": round(100 * (d["vigencia"] == 60).mean(), 1),
            "mediana_dias_restantes": int(d["restan"].median()),
            "sin_educacion_superior_pct": round(100 * d["nivel_estudios"].isin(["Primaria", "Básica Secundaria", "Media"]).mean(), 1),
            "sin_experiencia_pct": round(100 * (d["meses_experiencia"].fillna(0) == 0).mean(), 1),
            "salario_a_convenir_pct": round(100 * (d["rango_salarial"] == "A Convenir").mean(), 1),
            "hasta_2_millones_pct": round(100 * d["rango_salarial"].isin(ORDEN_SALARIO[:5]).sum() / (d["rango_salarial"] != "A Convenir").sum(), 1),
            "teletrabajo_pct": round(100 * d["teletrabajo"].mean(), 2),
            "practica_pct": round(100 * d["plaza_practica"].mean(), 2),
            "discapacidad_pct": round(100 * d["discapacidad"].mean(), 2),
            "puestos_en_avisos_de_100_o_mas_pct": round(100 * d.loc[d["puestos"] >= 100, "puestos"].sum() / total_p, 1),
            "avisos_de_100_o_mas_pct": round(100 * (d["puestos"] >= 100).mean(), 1),
            "descripcion_cortada_pct": round(100 * (largo >= 990).mean(), 1),
            "texto_repetido_pct": round(100 * d["descripcion_vacante"].duplicated().mean(), 1),
            "primer_prestador_pct": round(100 * prest.value_counts(normalize=True).iat[0], 1),
            "primer_prestador": prest.value_counts().index[0],
        },
        "diario": diario.to_dict("records"),
        "por_dia_semana": [{"dia": dias[i], "promedio_ofertas": round(f.ofertas / f.fechas, 0)} for i, f in por_dia.iterrows()],
        "semana_nivel": {"semanas": list(semana_nivel.index), "niveles": list(semana_nivel.columns),
                         "valores": semana_nivel.values.tolist()},
        "vencimientos": vence.to_dict("records"),
        "nivel": _tabla(d, "nivel_estudios", ORDEN_NIVEL),
        "salario": _tabla(d, "rango_salarial", ORDEN_SALARIO),
        "contrato": _tabla(d, "tipo_contrato"),
        "sector": _tabla(d, "sector_economico", top=18),
        "municipios_cundinamarca": _tabla(d[d["territorio"] != "Bogotá"], "municipio", top=15),
        "prestadores": _tabla(d.assign(p=prest), "p", top=10),
        "tamano_aviso": tamano.to_dict("records"),
        "nivel_experiencia": {"niveles": list(nivel_exp.index), "tramos": [str(c) for c in nivel_exp.columns],
                              "valores": nivel_exp.values.tolist()},
        "nivel_salario": {"niveles": list(nivel_sal.index), "rangos": list(nivel_sal.columns),
                          "valores": nivel_sal.values.tolist()},
        "cargos": cargos.to_dict("records"),
        "lexico_titulos": uni, "lexico_pares": bi,
    }
    (INFORMES / "datos").mkdir(parents=True, exist_ok=True)
    (INFORMES / "datos" / "descriptivo.json").write_text(json.dumps(r, ensure_ascii=False), encoding="utf-8")
    return r
