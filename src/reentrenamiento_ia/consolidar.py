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


def revisar() -> dict:
    """Aplica la comparación de vuelta, encima de las lecturas y sin borrarlas.

    cualitativo/masivo/revision/ trae lo que decidieron los agentes:
      categorias.json         lo que creció dentro de una categoría y se separa
      recodificacion_*.json   campos que el agrupamiento dejó regados, reunidos en conceptos nuevos
    cualitativo/masivo/temas.json, los temas de formación que salieron de las habilidades.

    Deja un tramo 99 en lectura/ y en ia/: como es el último, manda sobre los anteriores.
    """
    rev = MASIVO / "revision"
    doc = json.loads((MASIVO / "conceptos.json").read_text(encoding="utf-8"))
    fichas = {f["id"]: f for f in doc["conceptos"]}
    ruta = config.INTERMEDIO / "extraccion" / "codigos_conceptos.parquet"
    cc = pd.read_parquet(ruta)
    if "concepto_original" not in cc:
        cc["concepto_original"] = cc["concepto"]
    cc["concepto"] = cc["concepto_original"]
    dec, ia = {}, {}
    for r in sorted((MASIVO / "lectura").glob("tramo_*.json")):
        if r.stem != "tramo_99":
            dec |= {d["id"]: d for d in json.loads(r.read_text(encoding="utf-8"))["decisiones"]}
    for r in sorted((MASIVO / "ia").glob("tramo_*.json")):
        if r.stem != "tramo_99":
            ia |= {d["id"]: d for d in json.loads(r.read_text(encoding="utf-8"))["lectura"]}
    cambian, cambian_ia = {}, {}

    # 1. campos reunidos
    nuevos, tocados = [], set()
    for r in sorted(rev.glob("recodificacion_*.json")):
        campo = json.loads(r.read_text(encoding="utf-8"))
        for c in campo["conceptos"]:
            m = cc["norma"].isin(set(c["codigos"]))
            tocados |= set(cc.loc[m, "concepto"])
            cc.loc[m, "concepto"] = int(c["id"][1:])
            if c.get("ya_existe"):  # los códigos pasan a una habilidad que ya estaba leída
                tocados.add(int(c["id"][1:]))
                continue
            nuevos.append(c["id"])
            cambian[c["id"]] = {"id": c["id"], "nombre": c["nombre"], "decision": "nueva", "categoria": c.get("categoria", campo["categoria"]),
                                "nota": c["definicion"], "incipiente": False}
            if "categoria" in c:
                cambian[c["id"]]["decision"] = "encaja"
            cambian_ia[c["id"]] = {"id": c["id"], "potencial": c["potencial"], "uso": c["uso"], "tema": "ninguno", "ya_la_nombra": False}
        for i in campo["deja_sin_nucleo"]:  # lo que queda del grupo ya no nombra una habilidad
            cambian[i] = {**dec[i], "decision": "mezcla", "categoria": "", "nota": f"Su núcleo pasó a {campo['campo'].lower()}."}
            cambian_ia[i] = {**ia[i], "potencial": "no_aplica", "uso": "", "tema": "ninguno"}
    ctx = _contexto()
    d = cc.join(ctx, on="clave")
    for i in [*nuevos, *(f"c{t:04d}" for t in tocados)]:
        fichas[i] = _medir(i, d[d["concepto"] == int(i[1:])], ctx, fichas.get(i))

    # 2. categorías que crecieron dentro de otras
    cat = json.loads((rev / "categorias.json").read_text(encoding="utf-8"))
    defs = {}
    for c in cat["separar"]:
        defs[c["categoria_nueva"]] = {"categoria": c["categoria_nueva"], "definicion": c["definicion"], "cita_ejemplar": c["cita_ejemplar"],
                                      "sale_de": c["sale_de"], "por_que": c["por_que"], "seguridad": c["seguridad"], "alias": []}
        for i in c["conceptos"]:
            if cambian.get(i, {}).get("decision") != "mezcla":
                cambian[i] = {**dec[i], "decision": "nueva", "categoria": c["categoria_nueva"]}
    for j in cat["juntar_nuevas"]:
        defs.setdefault(j["categoria"], {"categoria": j["categoria"], "alias": []})["alias"] = [n.removeprefix("nueva: ") for n in j["nombres"]]

    # 3. temas que salieron de las habilidades
    temas = json.loads((MASIVO / "temas.json").read_text(encoding="utf-8"))
    de_campo = {c: t["tema"] for t in temas["temas"] for c in t["campos"]}
    for campo, x in temas["campos"].items():
        for i in x["ids"]:
            base = cambian_ia.get(i) or ia[i]
            if base["potencial"] in ("alto", "medio"):
                cambian_ia[i] = {**base, "tema": de_campo[campo], "campo": campo}
    for i, motivo in temas["sin_tema"].items():
        base = cambian_ia.get(i) or ia[i]
        cambian_ia[i] = {**base, "tema": "ninguno", "motivo": motivo}
    todos = {**ia, **cambian_ia}
    ids_dec = {**dec, **cambian}
    sueltos = [i for i, x in todos.items() if x["potencial"] in ("alto", "medio") and x["tema"] not in set(de_campo.values())
               and i not in temas["sin_tema"] and ids_dec[i]["decision"] != "mezcla"]
    if sueltos:
        raise ValueError(f"habilidades con potencial y sin tema: {sueltos[:8]}")
    # los grupos mezclados no nombran una habilidad: conservan su potencial y quedan sin tema
    for i, x in todos.items():
        if x["tema"] not in ("ninguno", "", None) and x["tema"] not in set(de_campo.values()):
            cambian_ia[i] = {**x, "tema": "ninguno"}

    def escribir(destino, x):
        destino.write_text(json.dumps(x, ensure_ascii=False, indent=1), encoding="utf-8")

    doc["conceptos"] = sorted(fichas.values(), key=lambda f: -f["vacantes"])
    escribir(MASIVO / "conceptos.json", doc)
    cc.to_parquet(ruta, index=False)
    escribir(MASIVO / "lectura" / "tramo_99.json", {"tramo": "revision", "decisiones": list(cambian.values()), "memo": cat["memo"]})
    escribir(MASIVO / "ia" / "tramo_99.json", {"tramo": "revision", "lectura": list(cambian_ia.values()), "memo": temas["memo"]})
    previas = json.loads((MASIVO / "categorias_nuevas.json").read_text(encoding="utf-8"))
    escribir(MASIVO / "categorias_nuevas.json", [{**c, **{k: v for k, v in defs.pop(c["categoria"], {}).items() if v}} for c in previas] + list(defs.values()))
    return {"conceptos_nuevos": len(nuevos), "conceptos_recategorizados": sum(x["decision"] == "nueva" for x in cambian.values()),
            "temas": len(temas["temas"]), "campos": len(temas["campos"]), "sin_tema": len(temas["sin_tema"])}


def _medir(i: str, g: pd.DataFrame, ctx: pd.DataFrame, previa: dict | None) -> dict:
    """La ficha de un concepto cuyos códigos cambiaron."""
    por = g.drop_duplicates("clave")
    cod = g.groupby("norma").agg(codigo=("codigo", lambda s: s.mode().iat[0]), textos=("clave", "nunique")).sort_values("textos", ascending=False)
    if previa is None or not previa.get("mas_centrales"):
        v = _vectores(cod["codigo"].tolist())
        centro = v.mean(axis=0) / np.linalg.norm(v.mean(axis=0))
        cerca = v @ centro
        previa = {"mas_centrales": [cod["codigo"].iat[int(k)] for k in np.argsort(-cerca)[:3]], "cohesion": round(float(cerca.mean()), 3)}
    rec, vac = por["recientes"].sum(), por["vacantes"].sum()
    total_v, total_rec = ctx["vacantes"].sum(), ctx["recientes"].sum()
    return {"id": i, "codigos": [f"{f.codigo} ({f.textos})" for f in cod.head(10).itertuples()], "mas_centrales": previa["mas_centrales"],
            "codigos_distintos": int(len(cod)), "cohesion": previa["cohesion"], "textos": int(len(por)), "vacantes": int(vac),
            "puestos": int(por["puestos"].sum()), "pct_vacantes": round(100 * vac / total_v, 2),
            "tipo": g["tipo"].value_counts(normalize=True).round(2).to_dict(), "exigencia": g["exigencia"].value_counts(normalize=True).round(2).to_dict(),
            "nivel": por.groupby("grupo")["vacantes"].sum().div(vac).round(2).to_dict(),
            "razon_reciente": round(float((rec / total_rec) / max((vac - rec) / (total_v - total_rec), 1e-9)), 2),
            "cargos": por["cargo"].value_counts().head(5).index.tolist(),
            "citas": g.sort_values("vacantes", ascending=False).drop_duplicates("norma")["cita"].head(4).tolist()}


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
