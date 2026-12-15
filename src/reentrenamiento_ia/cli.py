"""Linea de comandos: reia <paso>."""
from __future__ import annotations

import argparse
import sys

from . import academia, informe, clasificar, config, consolidar, correos, cualitativo, ia, cursos, descriptivo, extraer, lotes_api, pertinencia, potencial, prospectiva, rea, resumen, tablero, temarios, vacantes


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


def _descriptivo(_):
    r = descriptivo.construir()
    print(f"Corte {r['corte']}, ventana {r['ventana'][0]} a {r['ventana'][1]}")


def _muestrear(a):
    rutas = cualitativo.muestrear(a.lotes, a.por_lote, filtro=a.filtro)
    print(f"{len(rutas)} lotes nuevos: {', '.join(r.name for r in rutas)}")


def _axial(_):
    print(cualitativo.preparar_axial())


def _cualitativo(_):
    r = cualitativo.exportar()
    print(f"{r['n_vacantes']} vacantes, {r['n_codigos']} codigos, {len(r['categorias'])} categorias")


def _extraer(a):
    r = extraer.correr(modelo=a.modelo, hilos=a.hilos, limite=a.limite)
    print(f"{r['hechos']:,} de {r['total_textos']:,} textos en {r['ruta']} ({r['errores']} errores, {r['seg_por_texto']} s por texto)")


def _lotes(a):
    if a.accion == "enviar":
        nuevos = lotes_api.enviar(limite=a.limite)
        print(f"{len(nuevos)} lotes creados con {sum(l['n'] for l in nuevos):,} textos: {', '.join(l['id'] for l in nuevos)}")
    elif a.accion == "estado":
        for f in lotes_api.estado():
            print(f)
        print(f"{len(lotes_api.pendientes()):,} textos sin enviar")
    else:
        r = lotes_api.recoger()
        print(f"{r['textos']:,} textos recogidos, {r['fallidos']} fallidos; {r['entrada'] + r['cache_escritura'] + r['cache_lectura']:,} tokens de entrada, "
              f"{r['salida']:,} de salida; {r['usd']} USD; a este ritmo el total costaria {r['usd_proyectado_total']} USD")


def _conceptos(_):
    print(consolidar.conceptos(k=1200))


def _informe(_):
    print(informe.construir())


def _integrar(_):
    ia.construir()
    if any(potencial.LECTURA.glob("tramo_*.json")):
        potencial.construir()
    print(consolidar.integrar())


def _revisar(_):
    print("comparación de vuelta:", consolidar.revisar())


def _etiquetar(_):
    print("temas por curso:", pertinencia.etiquetar())
    _oferta(_)


def _tablero(_):
    print(tablero.construir())


def _prospectiva(_):
    r = prospectiva.construir()
    print(f"prospectiva: {len(r['roles'])} familias de cargos cruzadas con el Future of Jobs Report 2027")


def _oferta(_):
    s = rea.construir()
    print(f"oferta: {s['total']} cursos; {s['usa_ia']} enseñan IA y {s['sin_ia']} son habilidades de base sin IA")


def _academia(_):
    print("matriz de Academia Atenea:", academia.preparar())
    _oferta(_)


def _validar(_):
    print("validación de direcciones:", rea.validar())
    _oferta(_)


def _temarios(_):
    print("páginas de cursos:", temarios.completar())


def _pertinencia(_):
    print("pertinencia:", pertinencia.puntuar())
    pertinencia.resumen()


def _muestras(a):
    print("muestras ciegas:", pertinencia.muestras(ronda=a.ronda, casa=a.casa))


def _medir(a):
    r = pertinencia.medir(ronda=a.ronda)
    if "falta" not in r:
        r["sensibilidad"] = pertinencia.sensibilidad(ronda=a.ronda)
    for k, v in r.items():
        print(f"  {k}: {v}")


def _verificar(_):
    errores = rea.verificar()
    for e in errores:
        print("ERROR", e)
    print("datos publicados: sin errores" if not errores else f"{len(errores)} errores")
    return 1 if errores else 0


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
    "descriptivo": (_descriptivo, "analisis descriptivo con lectura de fechas"),
    "muestrear": (_muestrear, "saca lotes nuevos para la codificacion abierta"),
    "axial": (_axial, "reune los codigos abiertos para la codificacion axial"),
    "cualitativo": (_cualitativo, "exporta categorias, saturacion y libro de codigos"),
    "extraer": (_extraer, "extraccion masiva de habilidades con un modelo local (Ollama); se reanuda sola"),
    "lotes": (_lotes, "extraccion con Claude Haiku 5.5 por lotes: enviar, estado, recoger"),
    "conceptos": (_conceptos, "agrupa los codigos de la extraccion masiva en conceptos y arma los tramos de lectura"),
    "informe": (_informe, "escribe el informe en LaTeX y lo compila a PDF en informes/compartir"),
    "integrar": (_integrar, "une conceptos y decisiones de los agentes; escribe data/salida/habilidades.json"),
    "revisar": (_revisar, "aplica la comparacion de vuelta de categorias y los temas que hicieron los agentes; falla si algo queda sin tema"),
    "prospectiva": (_prospectiva, "cruza las vacantes con el Future of Jobs Report 2027: que crece y que cae a 2032"),
    "oferta": (_oferta, "une las busquedas de recursos educativos abiertos y las cruza con la demanda"),
    "academia": (_academia, "lee la matriz de cursos de Academia Atenea y su catalogo publico; despues rehace la oferta"),
    "validar": (_validar, "vuelve a pedir la direccion de cada curso y anota si responde; despues rehace la oferta"),
    "etiquetar": (_etiquetar, "asigna a cada curso los temas que surgieron de los avisos; usa la API de Claude"),
    "temarios": (_temarios, "lee la pagina publica de los cursos sin temario completo; el texto queda solo en data/"),
    "pertinencia": (_pertinencia, "extrae lo que ensena cada curso y lo cruza con la demanda; usa la API de Claude"),
    "muestras": (_muestras, "saca las parejas que juzgan a ciegas los agentes validadores"),
    "medir": (_medir, "compara al modelo con los validadores; si hay desacuerdos los deja listos para el arbitro"),
    "verificar": (_verificar, "comprueba que los datos publicados se leen y que el CSV de recursos cumple la guia"),
    "tablero": (_tablero, "arma informes/tablero.html"),
    "todo": (_todo, "corre la cadena completa"),
}


def main(argv=None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="reia", description=__doc__)
    sub = p.add_subparsers(dest="paso", required=True)
    for nombre, (_, ayuda) in PASOS.items():
        sp = sub.add_parser(nombre, help=ayuda)
        if nombre == "muestrear":
            sp.add_argument("--lotes", type=int, default=8)
            sp.add_argument("--por-lote", type=int, default=25, dest="por_lote")
            sp.add_argument("--filtro", default=None, help="expresion de pandas.query para muestreo teorico")
        if nombre in ("muestras", "medir"):
            sp.add_argument("--casa", action="store_true", help="solo cursos de la matriz de Academia Atenea")
            sp.add_argument("--ronda", type=int, default=2, help="numero de la ronda de validacion; usar uno nuevo cada vez que cambie la instruccion")
        if nombre == "extraer":
            sp.add_argument("--modelo", default=extraer.MODELO)
            sp.add_argument("--hilos", type=int, default=4)
            sp.add_argument("--limite", type=int, default=None, help="cuantos textos nuevos leer en esta corrida")
        if nombre == "lotes":
            sp.add_argument("accion", choices=["enviar", "estado", "recoger"])
            sp.add_argument("--limite", type=int, default=None, help="cuantos textos enviar (sin limite: todos los que faltan)")
    a = p.parse_args(argv)
    return PASOS[a.paso][0](a) or 0


if __name__ == "__main__":
    raise SystemExit(main())
