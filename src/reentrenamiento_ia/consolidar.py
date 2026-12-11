"""De los codigos libres de la extraccion masiva a conceptos comparables.

La extraccion deja cientos de miles de codigos escritos con palabras
distintas para lo mismo. Aqui se hace la parte mecanica de la comparacion
constante: se juntan los codigos que dicen casi lo mismo en "conceptos"
(vecindad de significado, sin ninguna lista previa) y se arma una ficha de
cada concepto para que la lean los agentes axiales. Que categoria es cada
concepto, y cuales son nuevos frente al libro de la primera iteracion, lo
deciden los agentes leyendo las fichas; este modulo no nombra nada.

Pasos:
  codigos()    tabla larga codigo x texto, con el peso de cada texto
  conceptos()  agrupa los codigos distintos y escribe las fichas
  salida()     reune todo en un solo JSON (data/salida/habilidades.json)
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request

import numpy as np
import pandas as pd

from . import config, extraer
from .cualitativo import CUALI, GRUPO_NIVEL
from .texto import normalizar

MASIVO = CUALI / "masivo"
MODELO = "claude-haiku-5-5"
EMBEDDINGS = "jina/jina-embeddings-v2-base-es"
SEMILLA = 20261210


def codigos(modelo: str = MODELO) -> pd.DataFrame:
    """Un renglon por codigo y texto. Solo entran los codigos con cita literal."""
    filas = []
    with extraer.ruta_salida(modelo).open(encoding="utf-8") as fh:
        for linea in fh:
            r = json.loads(linea)
            for h in r.get("habilidades", []):
                filas.append({"clave": r["clave"], "codigo": " ".join(h["codigo"].split()), "cita": h["cita"],
                              "exigencia": h["exigencia"], "tipo": h["tipo"], "cita_literal": h.get("cita_literal", False)})
    d = pd.DataFrame(filas)
    d["norma"] = d["codigo"].map(normalizar)
    return d.drop_duplicates(["clave", "norma"])


def _pedir(textos: list[str], servidor: str) -> list:
    cuerpo = json.dumps({"model": EMBEDDINGS, "input": textos, "truncate": True}).encode()
    pet = urllib.request.Request(f"{servidor}/api/embed", data=cuerpo, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(pet, timeout=600) as r:
            return json.loads(r.read())["embeddings"]
    except urllib.error.HTTPError:
        if len(textos) == 1:  # un texto que el servicio rechaza: se reemplaza por uno neutro
            return _pedir(["sin texto"], servidor)
        m = len(textos) // 2
        return _pedir(textos[:m], servidor) + _pedir(textos[m:], servidor)


def _vectores(textos: list[str], servidor: str = extraer.SERVIDOR, tanda: int = 256) -> np.ndarray:
    textos = [(t.strip() or "sin texto")[:300] for t in textos]
    partes = []
    for i in range(0, len(textos), tanda):
        partes.append(np.asarray(_pedir(textos[i:i + tanda], servidor), dtype=np.float32))
        if (i // tanda) % 100 == 0:
            print(f"  vectores: {i:,} de {len(textos):,}", flush=True)
    v = np.vstack(partes)
    return v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-9)


def _contexto() -> pd.DataFrame:
    """Por texto: cuantas vacantes y puestos pesa, nivel de estudios y mitad de la ventana."""
    v = pd.read_parquet(config.INTERMEDIO / "vacantes.parquet")
    v["clave"] = [extraer.clave(t, d) for t, d in zip(v["titulo_vacante"].fillna(""), v["descripcion_vacante"].fillna(""))]
    corte = v["fecha_publicacion"].median()
    v["reciente"] = v["fecha_publicacion"] > corte
    v["grupo"] = v["nivel_estudios"].map(GRUPO_NIVEL).fillna("otro")
    c = v.groupby("clave").agg(vacantes=("codigo_vacante", "size"), puestos=("puestos", "sum"),
                               recientes=("reciente", "sum"), grupo=("grupo", "first"), cargo=("cargo", "first"))
    c.attrs["corte"] = str(corte.date())
    return c


def conceptos(k: int | None = None, modelo: str = MODELO) -> dict:
    from sklearn.cluster import MiniBatchKMeans

    d = codigos(modelo)
    d = d[d["cita_literal"]]
    ctx = _contexto()
    d = d.join(ctx, on="clave")
    dist = d.groupby("norma").agg(etiqueta=("codigo", lambda s: s.mode().iat[0]), textos=("clave", "nunique"),
                                  vacantes=("vacantes", "sum")).reset_index()
    print(f"{len(d):,} codigos con cita literal, {len(dist):,} distintos", flush=True)
    vec = _vectores(dist["etiqueta"].tolist())
    k = k or int(min(2000, max(20, len(dist) // 100)))
    km = MiniBatchKMeans(n_clusters=k, random_state=SEMILLA, batch_size=8192, n_init=3)
    dist["concepto"] = km.fit_predict(vec, sample_weight=dist["textos"].to_numpy())
    centros = km.cluster_centers_ / np.linalg.norm(km.cluster_centers_, axis=1, keepdims=True)
    dist["cercania"] = (vec * centros[dist["concepto"]]).sum(axis=1)

    d = d.merge(dist[["norma", "concepto"]], on="norma")
    total_v, total_rec = ctx["vacantes"].sum(), ctx["recientes"].sum()
    fichas = []
    for cid, g in d.groupby("concepto"):
        porc = g.drop_duplicates("clave")
        cod = dist[dist["concepto"] == cid]
        tope = cod.sort_values("textos", ascending=False).head(10)
        centro = cod.sort_values("cercania", ascending=False).head(3)
        rec, vac = porc["recientes"].sum(), porc["vacantes"].sum()
        fichas.append({
            "id": f"c{cid:04d}",
            "codigos": [f"{e} ({n})" for e, n in zip(tope["etiqueta"], tope["textos"])],
            "mas_centrales": centro["etiqueta"].tolist(),
            "codigos_distintos": int(len(cod)),
            "cohesion": round(float(cod["cercania"].mean()), 3),
            "textos": int(len(porc)), "vacantes": int(vac), "puestos": int(porc["puestos"].sum()),
            "pct_vacantes": round(100 * vac / total_v, 2),
            "tipo": g["tipo"].value_counts(normalize=True).round(2).to_dict(),
            "exigencia": g["exigencia"].value_counts(normalize=True).round(2).to_dict(),
            "nivel": porc.groupby("grupo")["vacantes"].sum().div(vac).round(2).to_dict(),
            # >1: pesa mas en la mitad reciente de la ventana que en la anterior
            "razon_reciente": round(float((rec / total_rec) / max((vac - rec) / (total_v - total_rec), 1e-9)), 2),
            "cargos": porc["cargo"].value_counts().head(5).index.tolist(),
            "citas": g.sort_values("vacantes", ascending=False).drop_duplicates("norma")["cita"].head(4).tolist(),
        })
    fichas.sort(key=lambda f: -f["vacantes"])
    MASIVO.mkdir(parents=True, exist_ok=True)
    (config.INTERMEDIO / "extraccion").mkdir(parents=True, exist_ok=True)
    d[["clave", "codigo", "norma", "cita", "exigencia", "tipo", "concepto"]].to_parquet(
        config.INTERMEDIO / "extraccion" / "codigos_conceptos.parquet", index=False)
    meta = {"modelo": modelo, "textos": int(d["clave"].nunique()), "codigos": int(len(d)),
            "codigos_distintos": int(len(dist)), "conceptos": k, "corte_ventana": ctx.attrs["corte"]}
    (MASIVO / "conceptos.json").write_text(json.dumps({"meta": meta, "conceptos": fichas}, ensure_ascii=False, indent=1),
                                           encoding="utf-8")
    return meta


def integrar(modelo: str = MODELO) -> dict:
    """Une las fichas, las decisiones de los agentes lectores y el peso real en las vacantes.

    Escribe informes/datos/masivo.json (para el tablero) y data/salida/habilidades.json.
    Si existe cualitativo/masivo/categorias_nuevas.json (lista de {categoria, definicion,
    alias}), unifica con ella los nombres de las categorias nuevas que propusieron los agentes.
    """
    from . import descriptivo

    fichas = {f["id"]: f for f in json.loads((MASIVO / "conceptos.json").read_text(encoding="utf-8"))["conceptos"]}
    libro = json.loads((CUALI / "axial" / "categorias.json").read_text(encoding="utf-8"))["categorias"]
    del_libro = {c["categoria"]: c for c in libro}
    canon, defs = {}, {}
    ruta_nuevas = MASIVO / "categorias_nuevas.json"
    if ruta_nuevas.exists():
        for c in json.loads(ruta_nuevas.read_text(encoding="utf-8")):
            defs[c["categoria"]] = c
            for a in [c["categoria"], *c.get("alias", [])]:
                canon[normalizar(a)] = c["categoria"]
    dec, memos = {}, []
    for ruta in sorted((MASIVO / "lectura").glob("tramo_*.json")):
        t = json.loads(ruta.read_text(encoding="utf-8"))
        memos.append({"tramo": t.get("tramo", ruta.stem), "memo": t.get("memo", "")})
        for c in t.get("categorias_nuevas", []):
            defs.setdefault(canon.get(normalizar(c["categoria"]), c["categoria"]), c)
        for d in t["decisiones"]:
            dec[d["id"]] = d
    libro_norm = {normalizar(k): k for k in del_libro}

    def categoria(d: dict) -> tuple[str, str]:
        if d["decision"] in ("mezcla", "no_es_habilidad"):
            return ("Sin categoría (grupo mezclado)" if d["decision"] == "mezcla" else "No es habilidad"), "fuera"
        nombre = d.get("categoria") or ""
        if normalizar(nombre) in libro_norm and d["decision"] != "nueva":
            return libro_norm[normalizar(nombre)], "libro"
        return canon.get(normalizar(nombre), nombre or "Sin categoría (grupo mezclado)"), "nueva"

    cc = pd.read_parquet(config.INTERMEDIO / "extraccion" / "codigos_conceptos.parquet")
    cc["id"] = cc["concepto"].map(lambda x: f"c{x:04d}")
    cc = cc[cc["id"].isin(dec)]
    asign = {i: categoria(d) for i, d in dec.items()}
    cc["categoria"] = cc["id"].map(lambda i: asign[i][0])
    ctx = _contexto()
    total_v = int(ctx["vacantes"].sum())
    por_nivel = ctx.groupby("grupo")["vacantes"].sum()
    cc = cc.join(ctx[["vacantes", "puestos", "grupo"]], on="clave")
    cats = []
    for nombre, g in cc.groupby("categoria"):
        u = g.drop_duplicates("clave")
        origen = next(asign[i][1] for i in g["id"].unique())
        ids = g["id"].unique().tolist()
        con = sorted(({"id": i, "nombre": dec[i]["nombre"], "vacantes": fichas[i]["vacantes"], "decision": dec[i]["decision"],
                       "nota": dec[i].get("nota", ""), "incipiente": bool(dec[i].get("incipiente"))} for i in ids),
                     key=lambda x: -x["vacantes"])
        base = del_libro.get(nombre) or defs.get(nombre) or {}
        cats.append({
            "categoria": nombre, "origen": origen, "definicion": base.get("definicion", ""),
            "cita_ejemplar": base.get("cita_ejemplar", ""),
            "vacantes": int(u["vacantes"].sum()), "pct_vacantes": round(100 * float(u["vacantes"].sum()) / total_v, 1),
            "puestos": int(u["puestos"].sum()), "codigos": int(len(g)), "conceptos": len(ids),
            "exigencia": g["exigencia"].value_counts(normalize=True).round(3).to_dict(),
            "tipo": g["tipo"].value_counts(normalize=True).round(3).to_dict(),
            "por_nivel": (100 * u.groupby("grupo")["vacantes"].sum() / por_nivel).round(1).dropna().to_dict(),
            "amplia": [c["nota"] for c in con if c["decision"] == "amplia"][:6],
            "conceptos_top": con[:12],
        })
    cats.sort(key=lambda c: -c["vacantes"])
    conceptos = [{"id": i, "nombre": d["nombre"], "decision": d["decision"], "categoria": asign[i][0], "origen": asign[i][1],
                  "incipiente": bool(d.get("incipiente")), "nota": d.get("nota", ""),
                  **{k: fichas[i][k] for k in ("vacantes", "puestos", "pct_vacantes", "cohesion", "razon_reciente", "exigencia", "tipo", "nivel")},
                  "codigos": fichas[i]["codigos"][:6], "citas": fichas[i]["citas"][:2], "cargos": fichas[i]["cargos"][:3]}
                 for i, d in dec.items()]
    conceptos.sort(key=lambda c: -c["vacantes"])
    meta = json.loads((MASIVO / "conceptos.json").read_text(encoding="utf-8"))["meta"]
    n_dec = pd.Series([c["decision"] for c in conceptos]).value_counts().to_dict()
    r = {
        "meta": {**meta, "vacantes": total_v, "conceptos_leidos": len(conceptos), "decisiones": n_dec,
                 "categorias_del_libro": sum(c["origen"] == "libro" for c in cats),
                 "categorias_nuevas": sum(c["origen"] == "nueva" for c in cats)},
        "niveles": ["hasta secundaria", "media", "técnico o tecnólogo", "universitario", "posgrado"],
        "categorias": cats,
        "incipientes": [c for c in conceptos if c["incipiente"]],
        "recientes": sorted((c for c in conceptos if c["vacantes"] >= 150 and c["origen"] != "fuera"),
                            key=lambda c: -c["razon_reciente"])[:20],
        "memos": memos,
    }
    (descriptivo.INFORMES / "datos" / "masivo.json").write_text(json.dumps(r, ensure_ascii=False), encoding="utf-8")
    config.SALIDA.mkdir(parents=True, exist_ok=True)
    ia_ruta = descriptivo.INFORMES / "datos" / "ia.json"
    salida = {**r, "conceptos": conceptos, "ia": json.loads(ia_ruta.read_text(encoding="utf-8")) if ia_ruta.exists() else None}
    pot_ruta = descriptivo.INFORMES / "datos" / "potencial_ia.json"
    salida["potencial_ia"] = json.loads(pot_ruta.read_text(encoding="utf-8")) if pot_ruta.exists() else None
    (config.SALIDA / "habilidades.json").write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
    # una entrada por vacante, con sus habilidades ya ubicadas en concepto y categoria
    nombre_con = {i: d["nombre"] for i, d in dec.items()}
    cc["concepto_nombre"] = cc["id"].map(nombre_con)
    por_texto = {k: g[["codigo", "cita", "exigencia", "tipo", "concepto_nombre", "categoria"]].rename(columns={"concepto_nombre": "concepto"}).to_dict("records")
                 for k, g in cc.groupby("clave")}
    v = pd.read_parquet(config.INTERMEDIO / "vacantes.parquet")
    v["clave"] = [extraer.clave(t, d) for t, d in zip(v["titulo_vacante"].fillna(""), v["descripcion_vacante"].fillna(""))]
    filas = [{"codigo_vacante": f.codigo_vacante, "titulo": f.titulo_vacante, "cargo": f.cargo, "municipio": f.municipio,
              "nivel_estudios": f.nivel_estudios, "puestos": int(f.puestos), "fecha_publicacion": str(f.fecha_publicacion)[:10],
              "habilidades": por_texto.get(f.clave, [])} for f in v.itertuples()]
    (config.SALIDA / "habilidades_por_vacante.json").write_text(json.dumps(filas, ensure_ascii=False), encoding="utf-8")
    return r["meta"]
