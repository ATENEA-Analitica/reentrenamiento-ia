"""Linea de comandos: reia <paso>."""
from __future__ import annotations

import argparse
import sys

from . import clasificar, config, correos, cursos, resumen, vacantes


def _insumos(_):
    t = correos.extraer()
    print(f"{t['correo'].nunique()} correos, {len(t)} adjuntos en {config.REF}")
    for f in t.itertuples():
        print(f"  {f.correo}: {f.adjunto} ({f.bytes:,} bytes)")


def _vacantes(_):
    d = vacantes.construir()
    print(f"{d.attrs['filas_crudas']:,} filas leidas, {len(d):,} vacantes unicas, {d['puestos'].sum():,} puestos")
    print(d["territorio"].value_counts().to_string())


def _clasificar(_):
    d = clasificar.construir()
    print(f"{len(d):,} vacantes clasificadas; {int(d['menciona_ia'].sum()):,} mencionan IA")


def _resumen(_):
    tablas = resumen.construir()
    for nombre, t in tablas.items():
        print(f"  {nombre}.csv: {len(t):,} filas")
    print(tablas["demanda_por_tematica"][["id", "tematica", "ofertas", "puestos", "pct_menciona_ia"]].to_string(index=False))


def _alinear(_):
    try:
        r = cursos.construir()
    except FileNotFoundError as e:
        print(e)
        return 1
    print(f"{len(r):,} cursos puntuados en {config.SALIDA / 'cursos_alineados.csv'}")


def _todo(a):
    for paso in (_insumos, _vacantes, _clasificar, _resumen):
        paso(a)
    if any(config.CURSOS.glob("*.csv")):
        _alinear(a)
    else:
        print("Sin catalogo de cursos: se omite alinear.")


PASOS = {
    "insumos": (_insumos, "extrae los adjuntos de los correos a ref/"),
    "vacantes": (_vacantes, "une y depura las descargas del SPE"),
    "clasificar": (_clasificar, "marca herramientas y tematicas en cada vacante"),
    "resumen": (_resumen, "escribe las tablas de demanda en data/salida/"),
    "alinear": (_alinear, "puntua el catalogo de cursos contra la demanda"),
    "todo": (_todo, "corre la cadena completa"),
}


def main(argv=None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="reia", description=__doc__)
    sub = p.add_subparsers(dest="paso", required=True)
    for nombre, (_, ayuda) in PASOS.items():
        sub.add_parser(nombre, help=ayuda)
    a = p.parse_args(argv)
    return PASOS[a.paso][0](a) or 0


if __name__ == "__main__":
    raise SystemExit(main())
