"""Lee las descargas de vacantes del Servicio Publico de Empleo y las deja
en una sola tabla depurada.

Cada descarga (BUE-*.csv) trae 20 columnas y repite filas: la misma vacante
aparece varias veces con el mismo CODIGO_VACANTE. Se conserva una fila por
codigo. La descripcion viene cortada a unos 1.000 caracteres desde el origen.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from . import config

COLUMNAS = [
    "CODIGO_VACANTE", "TITULO_VACANTE", "DESCRIPCION_VACANTE", "NIVEL_ESTUDIOS",
    "RANGO_SALARIAL", "NOMBRE_PRESTADOR", "DEPARTAMENTO", "MUNICIPIO",
    "TIPO_CONTRATO", "URL_DETALLE_VACANTE", "CANTIDAD_VACANTES", "CARGO",
    "FECHA_PUBLICACION", "FECHA_VENCIMIENTO", "SECTOR_ECONOMICO", "TELETRABAJO",
    "DISCAPACIDAD", "MESES_EXPERIENCIA_CARGO", "HIDROCARBUROS", "PLAZA_PRACTICA",
]

# Erratas del origen en el nivel de estudios
NIVELES = {
    "Tecnólogico": "Tecnológico",
    "Especilización": "Especialización",
    "Maestria": "Maestría",
}
ORDEN_NIVEL = [
    "Primaria", "Básica Secundaria", "Media", "Técnico", "Tecnológico",
    "Universitarios", "Especialización", "Maestría", "Doctorado", "Otro", "No Aplica",
]


def leer(origen: Path | None = None) -> pd.DataFrame:
    origen = origen or config.VACANTES_CSV
    rutas = sorted(origen.glob("*.csv"))
    if not rutas:
        raise FileNotFoundError(f"No hay CSV de vacantes en {origen}")
    partes = []
    for ruta in rutas:
        d = pd.read_csv(ruta, dtype=str, encoding="utf-8")
        faltan = set(COLUMNAS) - set(d.columns)
        if faltan:
            raise ValueError(f"{ruta.name}: faltan columnas {sorted(faltan)}")
        d = d[COLUMNAS].copy()
        d["archivo"] = ruta.name
        partes.append(d)
    return pd.concat(partes, ignore_index=True)


def depurar(crudo: pd.DataFrame) -> pd.DataFrame:
    d = crudo.drop_duplicates("CODIGO_VACANTE", keep="first").copy()
    d.columns = [c.lower() for c in d.columns]
    d["nivel_estudios"] = d["nivel_estudios"].replace(NIVELES)
    d["puestos"] = pd.to_numeric(d["cantidad_vacantes"], errors="coerce").fillna(1).astype(int)
    d["meses_experiencia"] = pd.to_numeric(d["meses_experiencia_cargo"], errors="coerce")
    for c in ("fecha_publicacion", "fecha_vencimiento"):
        d[c] = pd.to_datetime(d[c], errors="coerce", utc=True).dt.tz_localize(None).dt.normalize()
    for c in ("teletrabajo", "discapacidad", "hidrocarburos", "plaza_practica"):
        d[c] = d[c].eq("1")
    d["territorio"] = d["departamento"].str.title().where(~d["departamento"].str.startswith("BOGOT"), "Bogotá")
    d = d.drop(columns=["cantidad_vacantes", "meses_experiencia_cargo"])
    return d.reset_index(drop=True)


def construir() -> pd.DataFrame:
    crudo = leer()
    d = depurar(crudo)
    config.INTERMEDIO.mkdir(parents=True, exist_ok=True)
    d.to_parquet(config.INTERMEDIO / "vacantes.parquet", index=False)
    d.attrs["filas_crudas"] = len(crudo)
    return d
