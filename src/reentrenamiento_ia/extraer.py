"""Extraccion masiva de habilidades con un modelo local servido por Ollama.

Lleva a todas las vacantes la misma pregunta de la codificacion abierta
(que habilidades pone en juego el aviso), con codigos libres y cita literal.
No usa ninguna taxonomia: el modelo nombra lo que el texto muestra. La
agrupacion de esos codigos es un paso posterior.

Decisiones:
- Se extrae una vez por texto distinto (titulo + descripcion normalizados) y
  el resultado se propaga a las vacantes que comparten ese texto.
- El orden es aleatorio con semilla fija: si la corrida se detiene, lo hecho
  es una muestra aleatoria del total.
- La salida es un JSONL que se reanuda solo: cada linea es un texto ya leido.
- Cada cita se comprueba contra el aviso; las que no aparecen se marcan.
"""
from __future__ import annotations

import hashlib
import json
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import pandas as pd

from . import config
from .texto import normalizar

DIR = config.INTERMEDIO / "extraccion"
SERVIDOR = "http://127.0.0.1:11434"
MODELO = "qwen4:35b-a3b-q4_K_M"
SEMILLA = 20261210
EXIGENCIAS = ["requisito", "deseable", "implicita_en_tareas", "se_forma_en_el_cargo"]

SISTEMA = """Eres un analista cualitativo que hace codificación abierta (teoría fundamentada) de avisos de vacantes de empleo de Bogotá y Cundinamarca. Tu única pregunta es: qué habilidades pone en juego esta vacante. Habilidad en sentido amplio: lo que la persona debe saber, saber hacer, saber usar o saber ser para ocupar el puesto, lo diga el aviso de forma explícita o lo deje ver en las tareas.

Reglas:
1. Los códigos emergen del texto. No uses ninguna clasificación previa de habilidades ni de ocupaciones. No busques nada en particular. Si el aviso habla de cargar bultos, el código es sobre cargar bultos.
2. Cada código es una etiqueta corta en español (de 2 a 7 palabras), que empieza por un verbo en infinitivo cuando se pueda, pegada a las palabras del aviso. Escribe los códigos con ortografía completa, con tildes y eñes, aunque el aviso no las traiga. Ejemplos de forma, no de contenido: "Operar montacargas eléctricos", "Atender clientes por teléfono".
3. Cada código lleva una cita: un fragmento copiado tal cual del aviso, de máximo 20 palabras, que lo sustenta. No parafrasees ni corrijas la cita.
4. Lo que no está en el texto no se codifica. Prefiere quedarte corto antes que inferir. Si la descripción está cortada, no completes lo que falta.
5. exigencia: "requisito" si el aviso lo exige para entrar; "deseable" si lo presenta como ventaja; "implicita_en_tareas" si solo se deja ver en lo que se hace en el puesto; "se_forma_en_el_cargo" si la empresa ofrece enseñarlo.
6. tipo: "saber_hacer" (tareas y técnicas), "saber_usar" (herramientas, programas, máquinas, vehículos), "saber" (conocimientos, normas, idiomas), "saber_ser" (cualidades y actitudes), "condicion" (lo que se pide para entrar y no es un saber: disponibilidad, título, tiempo de experiencia, licencias, documentos, medios propios).
7. De 2 a 8 códigos por aviso, según lo que el texto dé. Si el aviso no dice nada útil, devuelve la lista vacía.
8. medios: herramientas, programas, máquinas, vehículos o documentos que el aviso nombra, con sus palabras. in_vivo: de 1 a 3 expresiones copiadas del aviso que condensen cómo nombra el empleador lo que busca.

Responde solo con el JSON pedido."""

ESQUEMA = {
    "type": "object",
    "properties": {
        "habilidades": {
            "type": "array",
            "maxItems": 8,
            "items": {
                "type": "object",
                "properties": {
                    "codigo": {"type": "string"},
                    "cita": {"type": "string"},
                    "exigencia": {"type": "string", "enum": EXIGENCIAS},
                    "tipo": {"type": "string", "enum": ["saber_hacer", "saber_usar", "saber", "saber_ser", "condicion"]},
                },
                "required": ["codigo", "cita", "exigencia", "tipo"],
            },
        },
        "medios": {"type": "array", "items": {"type": "string"}, "maxItems": 10},
        "in_vivo": {"type": "array", "items": {"type": "string"}, "maxItems": 3},
    },
    "required": ["habilidades", "medios", "in_vivo"],
}


def clave(titulo: str, descripcion: str) -> str:
    return hashlib.sha1(f"{normalizar(titulo)}|{normalizar(descripcion)}".encode()).hexdigest()[:16]


def textos() -> pd.DataFrame:
    """Un renglon por texto distinto, en orden aleatorio fijo."""
    v = pd.read_parquet(config.INTERMEDIO / "vacantes.parquet")
    v["clave"] = [clave(t, d) for t, d in zip(v["titulo_vacante"].fillna(""), v["descripcion_vacante"].fillna(""))]
    t = v.groupby("clave", sort=False).agg(
        titulo=("titulo_vacante", "first"),
        cargo=("cargo", "first"),
        descripcion=("descripcion_vacante", "first"),
        vacantes=("codigo_vacante", "size"),
        puestos=("puestos", "sum"),
    ).reset_index()
    return t.sample(frac=1, random_state=SEMILLA).reset_index(drop=True)


def _aviso(f) -> str:
    return f"TITULO: {f.titulo}\nCARGO: {f.cargo}\nDESCRIPCION: {f.descripcion}"


def _llamar(aviso: str, modelo: str, servidor: str, espera: int = 300) -> tuple[dict, dict]:
    cuerpo = {
        "model": modelo,
        "messages": [{"role": "system", "content": SISTEMA}, {"role": "user", "content": aviso}],
        "format": ESQUEMA,
        "stream": False,
        "think": False,
        "keep_alive": "30m",
        "options": {"temperature": 0, "seed": SEMILLA, "num_ctx": 4096, "num_predict": 900},
    }
    pet = urllib.request.Request(
        f"{servidor}/api/chat", data=json.dumps(cuerpo).encode(), headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(pet, timeout=espera) as r:
        resp = json.loads(r.read())
    return json.loads(resp["message"]["content"]), {
        "tokens_salida": resp.get("eval_count", 0),
        "seg": round(resp.get("total_duration", 0) / 1e9, 2),
    }


def cita_literal(cita: str, aviso: str) -> bool:
    c = normalizar(cita).strip(" .,;:\"'«»“”")
    return bool(c) and c in normalizar(aviso)


def extraer_uno(f, modelo: str = MODELO, servidor: str = SERVIDOR) -> dict:
    aviso = _aviso(f)
    reg = {"clave": f.clave, "modelo": modelo}
    for intento in range(3):
        try:
            salida, medida = _llamar(aviso, modelo, servidor)
            for h in salida.get("habilidades", []):
                h["cita_literal"] = cita_literal(h.get("cita", ""), aviso)
            return {**reg, **salida, **medida}
        except Exception as e:  # el aviso queda marcado y la corrida sigue
            reg["error"] = f"{type(e).__name__}: {e}"[:200]
            time.sleep(2 * (intento + 1))
    return reg


def ruta_salida(modelo: str) -> Path:
    return DIR / f"{modelo.replace(':', '_').replace('/', '_')}.jsonl"


def hechos(ruta: Path) -> set[str]:
    if not ruta.exists():
        return set()
    listos = set()
    with ruta.open(encoding="utf-8") as fh:
        for linea in fh:
            try:
                r = json.loads(linea)
            except json.JSONDecodeError:
                continue
            if "error" not in r:
                listos.add(r["clave"])
    return listos


def correr(modelo: str = MODELO, servidor: str = SERVIDOR, hilos: int = 4, limite: int | None = None,
           salida: Path | None = None, claves: list[str] | None = None) -> dict:
    """Extrae lo que falte. Se puede interrumpir y volver a lanzar."""
    ruta = salida or ruta_salida(modelo)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    t = textos()
    if claves is not None:
        t = t[t["clave"].isin(claves)]
    listos = hechos(ruta)
    falta = t[~t["clave"].isin(listos)]
    if limite:
        falta = falta.head(limite)
    inicio, n, errores = time.time(), 0, 0
    with ruta.open("a", encoding="utf-8") as fh, ThreadPoolExecutor(hilos) as ex:
        tareas = [ex.submit(extraer_uno, f, modelo, servidor) for f in falta.itertuples()]
        for tarea in as_completed(tareas):
            r = tarea.result()
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
            fh.flush()
            n += 1
            errores += "error" in r
            if n % 100 == 0:
                paso = (time.time() - inicio) / n
                print(f"{len(listos) + n:,} de {len(t):,} textos, {paso:.2f} s por texto, "
                      f"faltan {(len(falta) - n) * paso / 3600:.1f} h, {errores} errores", flush=True)
    seg = time.time() - inicio
    return {"ruta": str(ruta), "nuevos": n, "errores": errores, "total_textos": len(t),
            "hechos": len(listos) + n - errores, "seg_por_texto": round(seg / max(n, 1), 2)}


def reunir(modelo: str = MODELO) -> pd.DataFrame:
    """Tabla larga: un renglon por codigo y texto. Queda en extraccion/codigos.parquet."""
    filas = []
    with ruta_salida(modelo).open(encoding="utf-8") as fh:
        for linea in fh:
            r = json.loads(linea)
            for h in r.get("habilidades", []):
                filas.append({"clave": r["clave"], **h})
    d = pd.DataFrame(filas).drop_duplicates(["clave", "codigo"])
    d.to_parquet(DIR / "codigos.parquet", index=False)
    return d
