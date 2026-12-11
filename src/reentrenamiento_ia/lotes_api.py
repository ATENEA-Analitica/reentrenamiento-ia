"""Extraccion masiva con Claude Haiku 5.5 por la API de lotes (Message Batches).

Misma instruccion, mismo esquema y misma comprobacion de citas que la
extraccion local (extraer.py); cambia solo quien lee. Los lotes cuestan la
mitad del precio normal y suelen terminar en menos de un dia.

Tres pasos, cada uno se puede repetir sin duplicar trabajo:
  enviar   arma las peticiones de los textos que faltan y crea los lotes
  estado   consulta como van
  recoger  baja los resultados terminados al JSONL y calcula el costo

Las credenciales salen del entorno: `ant auth login` o ANTHROPIC_API_KEY.
Enviar un lote gasta dinero y manda el texto de los avisos a la API.
"""
from __future__ import annotations

import copy
import json

import pandas as pd

from . import extraer

MODELO = "claude-haiku-5-5"
POR_LOTE = 10_000
MAX_TOKENS = 4000  # incluye el razonamiento del modelo; se paga lo usado, no el tope
PRECIO = {"entrada": 0.10, "salida": 0.50, "cache_escritura": 0.125, "cache_lectura": 0.01}  # USD por millon, precio normal
DESCUENTO_LOTE = 0.5
REGISTRO = extraer.DIR / "lotes_api.json"


def _esquema() -> dict:
    """El esquema de la extraccion local, en la forma que pide la API."""
    e = copy.deepcopy(extraer.ESQUEMA)

    def limpiar(n):
        if isinstance(n, dict):
            n.pop("maxItems", None)
            if n.get("type") == "object":
                n["additionalProperties"] = False
            for v in n.values():
                limpiar(v)
        elif isinstance(n, list):
            for v in n:
                limpiar(v)

    limpiar(e)
    return e


def _parametros(aviso: str, modelo: str) -> dict:
    return {
        "model": modelo,
        "max_tokens": MAX_TOKENS,
        "system": [{"type": "text", "text": extraer.SISTEMA, "cache_control": {"type": "ephemeral"}}],
        "messages": [{"role": "user", "content": aviso}],
        "output_config": {"effort": "low", "format": {"type": "json_schema", "schema": _esquema()}},
    }


def _cliente():
    import anthropic

    return anthropic.Anthropic()


def _leer_registro() -> list[dict]:
    return json.loads(REGISTRO.read_text(encoding="utf-8")) if REGISTRO.exists() else []


def _guardar_registro(reg: list[dict]) -> None:
    REGISTRO.parent.mkdir(parents=True, exist_ok=True)
    REGISTRO.write_text(json.dumps(reg, ensure_ascii=False, indent=1), encoding="utf-8")


def pendientes(modelo: str = MODELO) -> pd.DataFrame:
    """Textos que no estan leidos ni viajando en un lote sin recoger."""
    t = extraer.textos()
    fuera = extraer.hechos(extraer.ruta_salida(modelo))
    for lote in _leer_registro():
        if lote["modelo"] == modelo and not lote.get("recogido"):
            fuera |= set(lote["claves"])
    return t[~t["clave"].isin(fuera)]


def enviar(limite: int | None = None, modelo: str = MODELO, por_lote: int = POR_LOTE, saltar: int = 0,
           reenviar: bool = False) -> list[dict]:
    """`reenviar` manda tambien textos que ya viajan en un lote sin recoger (para adelantar una muestra)."""
    from anthropic.types.message_create_params import MessageCreateParamsNonStreaming
    from anthropic.types.messages.batch_create_params import Request

    if reenviar:
        t = extraer.textos()
        falta = t[~t["clave"].isin(extraer.hechos(extraer.ruta_salida(modelo)))].iloc[saltar:]
    else:
        falta = pendientes(modelo).iloc[saltar:]
    if limite:
        falta = falta.head(limite)
    cliente, reg, nuevos = _cliente(), _leer_registro(), []
    for i in range(0, len(falta), por_lote):
        trozo = falta.iloc[i:i + por_lote]
        lote = cliente.messages.batches.create(requests=[
            Request(custom_id=f.clave, params=MessageCreateParamsNonStreaming(**_parametros(extraer._aviso(f), modelo)))
            for f in trozo.itertuples()
        ])
        item = {"id": lote.id, "modelo": modelo, "n": len(trozo), "claves": trozo["clave"].tolist(),
                "creado": str(lote.created_at), "recogido": False}
        reg.append(item)
        nuevos.append(item)
        _guardar_registro(reg)  # tras cada lote: si algo falla no se pierde el identificador
    return nuevos


def estado() -> list[dict]:
    cliente, filas = _cliente(), []
    for lote in _leer_registro():
        b = cliente.messages.batches.retrieve(lote["id"])
        c = b.request_counts
        filas.append({"id": lote["id"], "n": lote["n"], "estado": b.processing_status, "en_proceso": c.processing,
                      "bien": c.succeeded, "error": c.errored, "vencidos": c.expired, "recogido": lote.get("recogido", False)})
    return filas


def costo(uso: dict) -> float:
    usd = (uso.get("entrada", 0) * PRECIO["entrada"] + uso.get("salida", 0) * PRECIO["salida"]
           + uso.get("cache_escritura", 0) * PRECIO["cache_escritura"] + uso.get("cache_lectura", 0) * PRECIO["cache_lectura"])
    return usd / 1e6 * DESCUENTO_LOTE


def recoger() -> dict:
    """Baja los lotes terminados. Lo que fallo queda fuera y vuelve a salir en `pendientes`."""
    cliente, reg = _cliente(), _leer_registro()
    avisos = {f.clave: extraer._aviso(f) for f in extraer.textos().itertuples()}
    total = {"textos": 0, "fallidos": 0, "entrada": 0, "salida": 0, "cache_escritura": 0, "cache_lectura": 0}
    for lote in reg:
        if lote.get("recogido"):
            continue
        if cliente.messages.batches.retrieve(lote["id"]).processing_status != "ended":
            continue
        ruta = extraer.ruta_salida(lote["modelo"])
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ya = extraer.hechos(ruta)  # un texto leido dos veces se guarda una sola
        with ruta.open("a", encoding="utf-8") as fh:
            for r in cliente.messages.batches.results(lote["id"]):
                if r.custom_id in ya:
                    continue
                fila = {"clave": r.custom_id, "modelo": lote["modelo"]}
                if r.result.type != "succeeded":
                    fila["error"] = r.result.type
                else:
                    m = r.result.message
                    u = m.usage
                    uso = {"entrada": u.input_tokens, "salida": u.output_tokens,
                           "cache_escritura": u.cache_creation_input_tokens or 0, "cache_lectura": u.cache_read_input_tokens or 0}
                    for k, v in uso.items():
                        total[k] += v
                    fila["tokens_entrada"] = uso["entrada"] + uso["cache_escritura"] + uso["cache_lectura"]
                    fila["tokens_salida"] = uso["salida"]
                    try:
                        if m.stop_reason != "end_turn":
                            raise ValueError(m.stop_reason)
                        salida = json.loads(next(b.text for b in m.content if b.type == "text"))
                        for h in salida.get("habilidades", []):
                            h["cita_literal"] = extraer.cita_literal(h.get("cita", ""), avisos.get(r.custom_id, ""))
                        fila.update(salida)
                    except (ValueError, StopIteration) as e:
                        fila["error"] = f"{type(e).__name__}: {e}"[:200]
                total["fallidos" if "error" in fila else "textos"] += 1
                fh.write(json.dumps(fila, ensure_ascii=False) + "\n")
        lote["recogido"] = True
        _guardar_registro(reg)
    total["usd"] = round(costo(total), 4)
    n = max(total["textos"] + total["fallidos"], 1)
    total["usd_proyectado_total"] = round(total["usd"] / n * len(avisos), 2)
    return total
