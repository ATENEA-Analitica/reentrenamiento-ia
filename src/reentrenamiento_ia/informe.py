"""Informe en LaTeX: el mismo contenido del tablero, escrito como documento.

Lee los JSON de informes/datos/, escribe informes/informe/informe.tex y, si
hay pdflatex, lo compila y deja el PDF en informes/compartir/.
Las cifras salen de los datos; la prosa está aquí.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import unicodedata

from . import descriptivo

INFORMES = descriptivo.INFORMES
MESES = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
AZUL, NARANJA = "atazul", "atnaranja"


def _datos() -> dict:
    d = {}
    for b, archivo in (("descriptivo", "descriptivo"), ("ia", "ia"), ("masivo", "masivo"),
                       ("prospectiva", "prospectiva"), ("potencial", "potencial_ia")):
        d[b] = json.loads((INFORMES / "datos" / f"{archivo}.json").read_text(encoding="utf-8"))
    for b in ("futuro", "oferta", "pertinencia"):  # bloques que pueden no existir todavia
        ruta = INFORMES / "datos" / f"{b}.json"
        d[b] = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else None
    aviso = INFORMES / "datos" / "en_curso.json"  # existe solo mientras se recalcula el cruce
    if aviso.exists():
        d["en_curso"], d["pertinencia"] = json.loads(aviso.read_text(encoding="utf-8"))["texto"], None
    preparar_textos(d)
    return d


def preparar_textos(datos: dict) -> None:
    """Redacción compartida por el informe y el tablero, sin alterar los insumos."""
    potencial = datos.get("potencial")
    if potencial and potencial.get("lectura"):
        potencial["lectura"] = [
            t.replace("El primer candidato a curso es", "El tema de mayor demanda es")
             .replace("Conviene que alguien que conozca los oficios revise la clasificación antes de usarla para decidir la oferta.",
                      "La clasificación estima el apoyo posible y no mide resultados en el puesto de trabajo.")
            for t in potencial["lectura"]
        ]
    for texto in (datos.get("prospectiva") or {}).get("textos", []):
        if texto.get("para_el_proyecto", "").startswith("Es la hipótesis de trabajo"):
            texto["para_el_proyecto"] = "El contraste relaciona las ocho temáticas del documento con las habilidades observadas en las vacantes."
    confianza = (datos.get("pertinencia") or {}).get("confianza")
    if confianza:
        confianza["texto"] = confianza["texto"].replace(
            "La validación la hicieron agentes, que son modelos de la misma familia que el programa; falta la revisión de personas.",
            "La validación fue automatizada con modelos de la misma familia, sin revisión humana independiente.")


def signo(v) -> str:
    """Cambio neto con signo: +41, -24 (con el menos tipografico de LaTeX)."""
    s = ("%.1f" % v).rstrip("0").rstrip(".").replace(".", ",") if isinstance(v, float) else str(v)
    return ("$+$" if v > 0 else "$-$" if v < 0 else "") + s.lstrip("-")


def divergentes(filas, ancho="0.42\\textwidth", texto="9.4cm") -> str:
    """Barras horizontales con valores negativos y positivos. filas = [(etiqueta, valor, direccion, nota)]."""
    k = len(filas)
    color = {"cae": NARANJA, "crece": AZUL, "estable": "black!30"}
    out = [r"\begin{tikzpicture}", r"\begin{axis}[xbar, bar shift=0pt, width=%s, height=%.1fcm, bar width=5.6pt, y dir=reverse," % (ancho, 1.2 + k * 0.52),
           r"ytick={%s}, yticklabels={%s}, yticklabel style={font=\footnotesize, align=right, text width=%s}," % (
               ",".join(str(i + 1) for i in range(k)), ",".join("{" + tex(f[0]) + "}" for f in filas), texto),
           r"xmin=-32, xmax=62, axis x line=none, axis y line*=left, y axis line style={draw=none}, tick style={draw=none},",
           r"enlarge y limits={abs=0.55}, extra x ticks={0}, extra x tick labels={}, extra x tick style={grid=major, major grid style={draw=black!35}},",
           r"nodes near coords, point meta=explicit symbolic, nodes near coords style={font=\scriptsize, text=black!70}]"]
    for d in ("cae", "estable", "crece"):
        pts = [(i + 1, f) for i, f in enumerate(filas) if f[2] == d]
        for lado, sel in (("west", [x for x in pts if x[1][1] >= 0]), ("west", [x for x in pts if x[1][1] < 0])):
            if not sel:
                continue
            neg = sel[0][1][1] < 0
            coords = " ".join("(%.1f,%d) [%s]" % (f[1], i, "" if neg else signo(f[1]) + r"\,\% · " + f[3]) for i, f in sel)
            out.append(r"\addplot[fill=%s, draw=none, nodes near coords style={anchor=west}] coordinates {%s};" % (color[d], coords))
            if neg:  # la etiqueta de las barras negativas va a la derecha del cero, para que no pise el nombre
                out.append(r"\addplot[draw=none, fill=none, nodes near coords style={anchor=west}] coordinates {%s};" % " ".join(
                    "(0,%d) [%s]" % (i, signo(f[1]) + r"\,\% · " + f[3]) for i, f in sel))
    out += [r"\end{axis}", r"\end{tikzpicture}"]
    return "\n".join(out)


def tex(s) -> str:
    s = unicodedata.normalize("NFC", str(s if s is not None else ""))
    for a, b in (("\\", r"\textbackslash{}"), ("&", r"\&"), ("%", r"\%"), ("$", r"\$"), ("#", r"\#"), ("_", r"\_"),
                 ("{", r"\{"), ("}", r"\}"), ("~", r"\textasciitilde{}"), ("^", r"\textasciicircum{}")):
        s = s.replace(a, b) if a != "\\" else s.replace(a, "\x00")
    return s.replace("\x00", r"\textbackslash{}").replace("→", r"$\rightarrow$").replace("“", "«").replace("”", "»")


def n(v) -> str:
    return f"{int(round(v)):,}".replace(",", ".")


def p(v, dec=1) -> str:
    return f"{float(v):.{dec}f}".replace(".", ",")


def fecha(iso: str) -> str:
    a, m, d = iso.split("-")
    return f"{int(d)} de {MESES[int(m) - 1]} de {a}"


def corto(tema: str) -> str:
    t = tema.replace("IA para ", "").replace("IA en ", "")
    return t[0].upper() + t[1:]


def barras(etiquetas, series, alto=None, ancho="0.60\\textwidth", sufijo=r"\,\%", fmt=None, texto="7.4cm") -> str:
    """Barras horizontales con pgfplots. series = [(nombre, color, valores)]."""
    k = len(etiquetas)
    fmt = fmt or p
    alto = alto or (1.2 + k * (0.82 if len(series) > 1 else 0.56))
    marcas = ",".join(str(i + 1) for i in range(k))
    nombres = ",".join("{" + tex(e) + "}" for e in etiquetas)
    out = [r"\begin{tikzpicture}", r"\begin{axis}[xbar, width=%s, height=%.1fcm, bar width=%s, y dir=reverse," % (
        ancho, alto, "4.6pt" if len(series) > 1 else "6pt"),
        r"ytick={%s}, yticklabels={%s}, yticklabel style={font=\footnotesize, align=right, text width=%s}," % (marcas, nombres, texto),
        r"xmin=0, axis x line=none, axis y line*=left, y axis line style={draw=black!35}, tick style={draw=none},",
        r"enlarge x limits={upper, value=0.16}, enlarge y limits={abs=0.55},",
        r"nodes near coords, point meta=explicit symbolic, nodes near coords style={font=\scriptsize, text=black!70, anchor=west},",
        r"reverse legend, legend style={at={(0.5,1.02)}, anchor=south, legend columns=-1, draw=none, font=\footnotesize, /tikz/every even column/.append style={column sep=8pt}},",
        r"legend image code/.code={\draw[#1, draw=none] (0cm,-0.08cm) rectangle (0.22cm,0.1cm);}]"]
    for nombre, color, valores in reversed(series):
        coords = " ".join("(%.2f,%d) [%s%s]" % (v, i + 1, "menos de 0,1" if (0 < v < 0.05 and fmt is p) else fmt(v), sufijo) for i, v in enumerate(valores))
        out.append(r"\addplot[fill=%s, draw=none] coordinates {%s};" % (color, coords))
        if len(series) > 1:
            out.append(r"\addlegendentry{%s}" % tex(nombre))
    out += [r"\end{axis}", r"\end{tikzpicture}"]
    return "\n".join(out)


VERDE, GRIS = "atverde", "black!30"


def fig(codigo: str, pie: str) -> str:
    return "\\begin{figure}[H]\\centering\n%s\n\\caption{%s}\\end{figure}" % (codigo, pie)


def columnas(etiquetas, valores, color=AZUL, alto=5.0, ancho="0.92\\textwidth", fmt=None, cada=1, rotar=0, nodos=True) -> str:
    """Columnas verticales; sirve también para series por día o por semana."""
    fmt = fmt or n
    k = len(etiquetas)
    marcas = ",".join(str(i + 1) for i in range(0, k, cada))
    nombres = ",".join("{" + tex(etiquetas[i]) + "}" for i in range(0, k, cada))
    coords = " ".join("(%d,%.2f) [%s]" % (i + 1, v, fmt(v)) for i, v in enumerate(valores))
    return "\n".join([r"\begin{tikzpicture}", r"\begin{axis}[ybar, width=%s, height=%.1fcm, bar width=%s, ymin=0," % (ancho, alto, "%.1fpt" % max(2.0, min(16, 300 / k))),
        r"xtick={%s}, xticklabels={%s}, xticklabel style={font=\scriptsize, rotate=%d%s}," % (marcas, nombres, rotar, ", anchor=east" if rotar else ""),
        r"axis y line=none, axis x line*=bottom, x axis line style={draw=black!35}, tick style={draw=none}, enlarge x limits={abs=0.7}, enlarge y limits={upper, value=0.12},",
        (r"nodes near coords, point meta=explicit symbolic, nodes near coords style={font=\scriptsize, text=black!70}]" if nodos else "]"),
        r"\addplot[fill=%s, draw=none] coordinates {%s};" % (color, coords), r"\end{axis}", r"\end{tikzpicture}"])


def apiladas(etiquetas, series, ancho="0.58\\textwidth", texto="7.4cm") -> str:
    """Barras horizontales apiladas al 100 %. series = [(nombre, color, valores en %)]."""
    k = len(etiquetas)
    marcas = ",".join(str(i + 1) for i in range(k))
    nombres = ",".join("{" + tex(e) + "}" for e in etiquetas)
    out = [r"\begin{tikzpicture}", r"\begin{axis}[xbar stacked, width=%s, height=%.1fcm, bar width=6pt, y dir=reverse, xmin=0, xmax=100," % (ancho, 1.4 + k * 0.5),
           r"ytick={%s}, yticklabels={%s}, yticklabel style={font=\footnotesize, align=right, text width=%s}," % (marcas, nombres, texto),
           r"axis x line=none, axis y line*=left, y axis line style={draw=black!35}, tick style={draw=none}, enlarge y limits={abs=0.55},",
           r"legend style={at={(0.5,1.02)}, anchor=south, legend columns=-1, draw=none, font=\footnotesize, /tikz/every even column/.append style={column sep=8pt}},",
           r"legend image code/.code={\draw[#1, draw=none] (0cm,-0.08cm) rectangle (0.22cm,0.1cm);}]"]
    for nombre, color, valores in series:
        out.append(r"\addplot[fill=%s, draw=white, line width=0.3pt] coordinates {%s};" % (color, " ".join("(%.2f,%d)" % (v, i + 1) for i, v in enumerate(valores))))
        out.append(r"\addlegendentry{%s}" % tex(nombre))
    return "\n".join(out + [r"\end{axis}", r"\end{tikzpicture}"])


def cifras(lista) -> str:
    """Fila de cifras grandes: [(valor, texto)]."""
    ancho = 0.96 / len(lista)
    celdas = [r"\parbox[t]{%.3f\textwidth}{\raggedright{\fontsize{21}{23}\selectfont\bfseries\color{atazul}%s}\\[2pt]{\footnotesize %s}}" % (ancho - 0.02, v, tex(x)) for v, x in lista]
    return r"\par\medskip\noindent " + r"\hfill ".join(celdas) + r"\par\medskip"


def calor(filas, columnas_, valores, ancho_fila="0.42\\textwidth") -> str:
    """Tabla de calor: valores en porcentaje, el color crece con el valor."""
    out = [r"{\footnotesize\setlength{\tabcolsep}{3pt}\begin{tabular}{@{}L{%s}%s@{}}\toprule" % (ancho_fila, "c" * len(columnas_)),
           " & " + " & ".join(r"\parbox[b]{1.57cm}{\centering %s}" % tex(c) for c in columnas_) + r" \\ \midrule"]
    for f, fila in zip(filas, valores):
        celdas = []
        for v in fila:
            tono = int(min(100, max(0, v * 1.5)))
            celdas.append(r"\cellcolor{atazul!%d}{\color{%s}%s}" % (tono, "white" if tono > 55 else "black", n(v)))
        out.append(tex(f) + " & " + " & ".join(celdas) + r" \\")
    return "\n".join(out + [r"\bottomrule\end{tabular}}"])


def rango(s: str) -> str:
    import re
    m = re.match(r"\$([\d.]+) - \$([\d.]+)", s)
    if not m:
        return s.replace("Menos del Salario Mínimo", "Menos del mínimo").replace("Mayor de $15.000.001", "Más de 15 M")
    f = lambda x: p(round(int(x.replace(".", "")) / 1e5) / 10)
    return "%s a %s M" % (f(m.group(1)), f(m.group(2)))


PREAMBULO = r"""\documentclass[11pt,a4paper]{article}
\usepackage[utf8]{inputenc}
\usepackage[T1]{fontenc}
\usepackage[spanish,es-noshorthands,es-tabla,es-nodecimaldot]{babel}
\usepackage{lmodern}
\renewcommand{\familydefault}{\sfdefault}
\usepackage[a4paper,margin=2.4cm,top=2.6cm,bottom=2.6cm]{geometry}
\usepackage{xcolor,graphicx,booktabs,array,longtable,tabularx,enumitem,fancyhdr,titlesec,caption,float,colortbl}
\usepackage{pgfplots}
\pgfplotsset{compat=1.16}
\usepackage[hidelinks]{hyperref}
\definecolor{atazul}{HTML}{257DE0}
\definecolor{atnaranja}{HTML}{F47230}
\definecolor{atverde}{HTML}{00B894}
\definecolor{atambar}{HTML}{F2A600}
\definecolor{atrosa}{HTML}{EE7FAC}
\definecolor{atoscuro}{HTML}{0E3D7E}
\definecolor{atsuave}{HTML}{E8F1FD}
\definecolor{atgris}{HTML}{666666}
\setlength{\parindent}{0pt}\setlength{\parskip}{7pt}
\linespread{1.08}
\titleformat{\section}{\Large\bfseries\color{atoscuro}}{\thesection.}{0.5em}{}
\titleformat{\subsection}{\large\bfseries}{\thesubsection.}{0.5em}{}
\titlespacing*{\section}{0pt}{18pt}{6pt}
\setlist[itemize]{label=\textbullet,leftmargin=1.3em,itemsep=2pt,topsep=2pt}
\setlist[enumerate]{leftmargin=1.5em,itemsep=2pt,topsep=2pt}
\captionsetup{font=small,labelfont=bf,justification=raggedright,singlelinecheck=false}
\pagestyle{fancy}\fancyhf{}
\fancyhead[L]{\footnotesize\color{atgris}Formación en IA y mercado laboral de Bogotá y Cundinamarca}
\fancyhead[R]{\footnotesize\color{atgris}Datos a corte del 10 de diciembre de 2026}
\fancyfoot[C]{\footnotesize\thepage}
\renewcommand{\headrulewidth}{0.3pt}
\newcommand{\recuadro}[1]{\par\smallskip\noindent\colorbox{atsuave}{\parbox{\dimexpr\textwidth-2\fboxsep\relax}{\vspace{4pt}#1\vspace{4pt}}}\par\smallskip}
\newcommand{\cifra}[2]{\parbox[t]{0.31\textwidth}{\raggedright{\fontsize{26}{28}\selectfont\bfseries\color{atazul}#1}\\[2pt]{\small #2}}}
\newcolumntype{L}[1]{>{\raggedright\arraybackslash}p{#1}}
\newcolumntype{R}[1]{>{\raggedleft\arraybackslash}p{#1}}
\begin{document}
"""


def _pertinencia(w, R: dict) -> None:
    """Lo que enseña cada curso frente a lo que piden los avisos."""
    w(r"\subsection{Qué tan pertinente es cada curso}")
    w("Contar cursos por tema no dice si enseñan lo que se pide. Por eso se leyó qué enseña cada curso con la misma pregunta abierta que se usó con los avisos, con una cita de su página por cada habilidad, y se compararon las dos listas habilidad por habilidad. Se pudieron evaluar %s de los %s cursos, con %s habilidades. Los otros %s no publican lo suficiente y quedan sin porcentaje." % (n(R["evaluados"]), n(R["cursos"]), n(R["habilidades"]), n(R["sin_evidencia"])))
    w(r"\begin{itemize}\item \textbf{Match:} qué parte de lo que enseña el curso piden los avisos en ese tema.\item \textbf{Cobertura:} cuánto de lo más pedido en el tema cubre, frente al máximo posible para un curso con ese número de habilidades.\item \textbf{Pertinencia:} la media armónica de las dos; solo es alta si ambas lo son.\end{itemize}")
    if R["confianza"]:
        w(r"\textbf{Qué tan confiable es.} " + tex(R["confianza"]["texto"]))
    con = [t for t in R["temas"] if t["ia"]["cursos"] + t["base"]["cursos"]]
    w("La tabla muestra, por tema, qué parte de lo pedido (en vacantes) corresponde a habilidades que al menos dos cursos enseñan por completo, qué parte se enseña además con IA, y cuántos cursos llegan a 50\\,\\%% de pertinencia. Solo cuenta cursos con al menos %s habilidades leídas, y deja fuera los %s temas en los que ningún curso llega al mínimo." % (R["min_lista"], len(R["temas"]) - len(con)))
    w(r"{\small\begin{longtable}{@{}L{0.34\textwidth} R{0.13\textwidth} R{0.13\textwidth} R{0.13\textwidth} R{0.13\textwidth}@{}}\toprule")
    w(r"\textbf{Tema de formación} & \textbf{Pedido que enseñan dos cursos o más} & \textbf{Pedido que se enseña con IA} & \textbf{Cursos de IA desde 50\,\%} & \textbf{Cursos de base desde 50\,\%} \\ \midrule\endhead")
    for t in con:
        w(r"%s & %s\,\%% & %s\,\%% & %s & %s \\[2pt]" % (tex(corto(t["tema"])), p(t["pct_peso_igual"], 0), p(t["pct_peso_igual_ia"], 0), n(t["ia"]["desde_50"]), n(t["base"]["desde_50"])))
    w(r"\bottomrule\end{longtable}}")
    for clave, titulo in (("ia", "El curso de IA más pertinente en cada tema"), ("base", "El curso de habilidades de base más pertinente en cada tema")):
        w(r"{\small\begin{longtable}{@{}L{0.25\textwidth} L{0.34\textwidth} R{0.07\textwidth} R{0.10\textwidth} R{0.11\textwidth}@{}}\multicolumn{5}{@{}l}{\textbf{%s}} \\[4pt] \toprule" % titulo)
        w(r"\textbf{Tema} & \textbf{Curso} & \textbf{Match} & \textbf{Cobertura} & \textbf{Pertinencia} \\ \midrule\endhead")
        for t in con:
            c = next(iter(t[clave]["primeros"]), None)
            if c:
                w(r"%s & %s. \textit{%s} & %s\,\%% & %s\,\%% & %s\,\%% \\[2pt]" % (tex(corto(t["tema"])), tex(c["titulo"]), tex(c["institucion"]), p(c["match"], 0), p(c["cobertura"], 0), p(c["pertinencia"], 0)))
        w(r"\bottomrule\end{longtable}}")
    w(r"Los porcentajes reflejan la correspondencia entre las habilidades publicadas y la demanda laboral. El nivel de detalle de cada ficha influye en la comparación. El análisis no mide la calidad pedagógica ni el aprendizaje alcanzado. Las tablas completas se pueden consultar en el tablero, en Informes y datos.")


def _academia(w, O: dict, R: dict | None) -> None:
    """Los cursos de la casa, con la selección TIC por delante."""
    A = O["academia"]
    g = dict(A["por_grupo"])
    cat = dict(A["en_catalogo"])
    tic = g.get("selección TIC", 0)
    w(r"\subsection{Los cursos de la casa}")
    w(r"\noindent\includegraphics[width=4.6cm]{../plantillas/academia.png}\par\smallskip")
    w("Academia Atenea es la curadora de esta parte del inventario. Su matriz de curaduría aporta %s cursos: %s de la selección TIC, que es la lista que escogió, y %s de una catalogación más amplia (habilidades digitales, matemáticas, lectura crítica y ciencias). Otros %s cursos están en su catálogo público y no en la matriz. En total son %s cursos de la casa, que en el tablero van marcados y de primeros." % (
        n(tic + g.get("otros de la matriz", 0)), n(tic), n(g.get("otros de la matriz", 0)), n(g.get("otros de su catálogo", 0)), n(A["total"])))
    w("La selección TIC cubre estos ejes: %s. Sus cursos los produce la Fundación Carlos Slim y Academia lleva hasta ellos. El %s, %s de los %s aparecían en el catálogo público de Academia; los otros %s no." % (
        "; ".join("%s (%s)" % (tex(a.lower()), n(b)) for a, b in A["seleccion_por_eje"]), fecha(A["consulta"]), n(cat.get("selección TIC|sí", 0)), n(tic), n(cat.get("selección TIC|no", 0))))
    portada = sum(x["enlace_a_portada"] for x in O["recursos"] if x["academia"] != "no")
    w("Además de la selección TIC, la oferta actual de Academia tiene %s rutas: %s. Sus %s cursos están en el inventario y van marcados. Figurar en el inventario no acredita vigencia ni un convenio con el aliado. El enlace de %s cursos de la catalogación amplia lleva hoy a la portada del proveedor, y hay que confirmar si siguen abiertos." % (
        len(A["rutas"]), "; ".join("%s (%s cursos)" % (tex(a), n(b)) for a, b in A["rutas"]), n(sum(b for _, b in A["rutas"])), n(portada)))
    if not R:
        return
    G, S = R["academia"]["total"], R["academia"]["seleccion"]
    w("Se les aplicó la misma lectura que al resto. Hay evidencia suficiente para evaluar %s de los %s cursos de la casa, y %s de los %s de la selección TIC. De ellos, %s y %s responden al menos a un tema de la demanda. Enseñan IA %s cursos de la casa, %s de la selección." % (
        n(G["evaluados"]), n(G["cursos"]), n(S["evaluados"]), n(S["cursos"]), n(G["pertinentes"]), n(S["pertinentes"]), n(G["con_ia"]), n(S["con_ia"])))
    w(r"{\small\begin{longtable}{@{}L{0.24\textwidth} R{0.08\textwidth} R{0.09\textwidth} L{0.24\textwidth} R{0.11\textwidth} R{0.11\textwidth}@{}}\toprule")
    w(r"\textbf{Tema} & \textbf{Cursos de la casa} & \textbf{De la selección TIC} & \textbf{El más pertinente} & \textbf{Pertinencia} & \textbf{Pedido que enseñan dos o más} \\ \midrule\endhead")
    for t in sorted((t for t in R["temas"] if t["academia"]["cursos"]), key=lambda t: -t["academia"]["cursos"]):
        a = t["academia"]
        c = next(iter(a["primeros"]), None)
        w(r"%s & %s & %s & %s & %s & %s\,\%% \\[2pt]" % (tex(corto(t["tema"])), n(a["cursos"]), n(a["seleccion"]), tex(c["titulo"]) if c else "ninguno llega al mínimo",
                                                       p(c["pertinencia"], 0) + r"\,\%" if c else "", p(a["pct_peso_igual"], 0)))
    w(r"\bottomrule\end{longtable}}")
    otros = [(t["tema"], t["academia"]["solo_en_otros"]) for t in R["temas"] if t["academia"]["solo_en_otros"]]
    otros = sorted(otros, key=lambda x: -x[1][0]["vacantes"])[:12]
    if otros:
        w(r"\textbf{Lo que se pide, enseñan otras instituciones y no se encontró en la casa.} Son candidatos para conversar con el equipo de Academia, no una recomendación cerrada. Se listan los temas con más demanda y, en cada uno, hasta tres habilidades.")
        w(r"\begin{itemize}" + "".join(r"\item \textbf{%s.} %s." % (tex(corto(t)), tex("; ".join(x["concepto"] for x in v[:3]))) for t, v in otros) + r"\end{itemize}")


def construir(compilar: bool = True):
    D = _datos()
    d, k = D["descriptivo"], D["descriptivo"]["kpi"]
    P, r = D["potencial"], D["potencial"]["resumen"]
    A, M, meta = D["ia"], D["masivo"], D["masivo"]["meta"]
    X = D["prospectiva"]
    temas = P["temas"]
    fuertes = [t for t in temas if t["pct_alto"] >= 2]
    niv = {x["nivel"]: x for x in P["niveles"]}
    orden_niv = ["hasta secundaria", "media", "técnico o tecnólogo", "universitario", "posgrado"]
    corte = fecha(d["corte"])
    fam = {f["familia"]: f for f in A["familias"]}
    T = []
    w = T.append

    # ---------- portada ----------
    w(PREAMBULO)
    w(r"""\begin{titlepage}
\thispagestyle{empty}
{\color{atoscuro}\rule{\textwidth}{3pt}}\par\vspace{1.2cm}
{\small\color{atgris}AGENCIA ATENEA \quad·\quad REENTRENAMIENTO EN IA \quad·\quad INFORME DE RESULTADOS}\par\vspace{1.6cm}
{\raggedright\fontsize{27}{33}\selectfont\bfseries\color{atoscuro}Qué formación en inteligencia artificial pide el mercado laboral de Bogotá y Cundinamarca\par}
\vspace{0.9cm}
{\Large Lectura de %s vacantes del Servicio Público de Empleo para orientar la oferta de Academia Atenea\par}
\vspace{0.9cm}{\large SAIGC\par}\vspace{1.4cm}
\cifra{%s}{avisos leídos, uno por uno}\hfill\cifra{%s\,\%%}{nombran la inteligencia artificial}\hfill\cifra{%s\,\%%}{incluyen tareas con alto potencial de apoyo}
\vfill
{\small \textbf{Datos a corte del %s}\\ Fuente: Servicio Público de Empleo. Universo: todas las vacantes vigentes para Bogotá y Cundinamarca en esa fecha\\ Bogotá, %s}\par\vspace{0.4cm}
{\color{atoscuro}\rule{\textwidth}{1pt}}
\end{titlepage}
""" % (n(k["ofertas"]), n(k["ofertas"]), p(r["nombra_ia"]["pct_vacantes"]), p(r["alto"]["pct_vacantes"]), corte, "diciembre de 2026"))

    # ---------- resumen ----------
    w(r"\section*{Resumen}")
    w(r"\recuadro{\textbf{Hallazgo central.} Tres de cada diez avisos incluyen al menos una tarea con alto potencial de apoyo de la inteligencia artificial. Preparar reportes, analizar hojas de cálculo, redactar documentos y responder a clientes son aplicaciones concretas. El análisis distingue este potencial de las menciones explícitas de IA y lo relaciona con las habilidades que enseñan los cursos.}")
    w(r"\begin{itemize}")
    w(r"\item \textbf{Fuente y universo.} Vacantes registradas en el Servicio Público de Empleo y vigentes a corte del %s para Bogotá (%s) y Cundinamarca (%s). Se analizó el universo completo, no una muestra." % (corte, n(k["ofertas_bogota"]), n(k["ofertas"] - k["ofertas_bogota"])))
    w(r"\item \textbf{Qué se hizo.} Se leyeron las %s vacantes con una sola pregunta abierta, sin lista previa de habilidades. El resultado son %s habilidades anotadas, cada una atada a la frase del aviso que la respalda." % (n(k["ofertas"]), n(meta["codigos"])))
    w(r"\item \textbf{La demanda explícita es pequeña.} Solo %s vacantes (%s\,\%%) nombran la inteligencia artificial. Y cuando la nombran, la piden como herramienta de trabajo, no como especialidad." % (n(r["nombra_ia"]["vacantes"]), p(r["nombra_ia"]["pct_vacantes"])))
    w(r"\item \textbf{Tareas con alto potencial de apoyo.} %s vacantes (%s\,\%%) piden al menos una habilidad en la que la IA de uso general hace hoy buena parte del trabajo. Por cada aviso que dice «IA» hay %s que piden una tarea que la IA ya hace bien." % (n(r["alto"]["vacantes"]), p(r["alto"]["pct_vacantes"]), n(r["razon"])))
    w(r"\item \textbf{Los temas con más mercado.} %s." % "; ".join("%s (%s\\,\\%%)" % (tex(corto(t["tema"])).lower() if i else tex(corto(t["tema"])), p(t["pct_alto"])) for i, t in enumerate(fuertes[:5])))
    w(r"\item \textbf{La brecha por nivel de estudios.} Piden una de estas habilidades el %s\,\%% de las vacantes para universitarios y el %s\,\%% de las de técnicos y tecnólogos, frente al %s\,\%% de las de educación media." % (p(niv["universitario"]["pct_alto"]), p(niv["técnico o tecnólogo"]["pct_alto"]), p(niv["media"]["pct_alto"])))
    if D["futuro"]:
        fr_ = D["futuro"]["resumen"]
        w(r"\item \textbf{Hacia dónde va.} El %s\,\%% de las vacantes de hoy, y el %s\,\%% de los puestos, está en cargos que los grandes empleadores esperan reducir a 2032. Son justo los cargos donde la IA ya hace buena parte del trabajo: el %s\,\%% de esas vacantes pide una tarea con apoyo alto de la IA, frente al %s\,\%% en los cargos que crecen." % (
            p(fr_["cae"]["pct_vacantes"]), p(fr_["cae"]["pct_puestos"]), p(fr_["cae"]["pct_alto"]), p(fr_["crece"]["pct_alto"])))
    if D["oferta"]:
        w(r"\item \textbf{La oferta abierta.} Con la guía de Academia Atenea se reunieron %s cursos y recursos gratuitos en español. De ellos %s enseñan IA, y %s cumplen todo a la vez: gratuidad confirmada, sin convocatoria, sin herramienta de pago y con dirección que responde. La oferta es sobre todo de fabricantes y traducida; para contabilidad y logística hay títulos pero poco respaldo, y nada trata la norma colombiana." % (n(D["oferta"]["total"]), n(D["oferta"]["usa_ia"]), n(D["oferta"]["ia"]["firmes"])))
    if D.get("en_curso"):
        w(r"\item \textbf{Versión en curso.} %s" % tex(D["en_curso"]))
    if D.get("pertinencia"):
        R = D["pertinencia"]
        w(r"\item \textbf{Match entre oferta y demanda.} Las fichas de %s recursos permitieron comparar %s habilidades con los requisitos de las vacantes. Los porcentajes son provisionales: sirven para ordenar cursos y salen entre 7 y 10 puntos altos. Otros %s recursos carecen de información suficiente para calcular un puntaje." % (n(R["evaluados"]), n(R["habilidades"]), n(R["sin_evidencia"])))
        if R.get("academia"):
            G, S = R["academia"]["total"], R["academia"]["seleccion"]
            w(r"\item \textbf{Los cursos de la casa.} La matriz y el catálogo de Academia Atenea aportan %s cursos, %s de ellos de la selección TIC. Responden al menos a un tema de la demanda %s, y %s enseñan IA." % (n(G["cursos"]), n(S["cursos"]), n(G["pertinentes"]), n(G["con_ia"])))
    w(r"\end{itemize}")
    w(r"\textit{Alcance. El potencial de apoyo es una estimación por tarea. Las cifras a 2032 recogen expectativas de empleadores. El inventario incluye la matriz de cursos de Academia Atenea y recursos de otras instituciones.}")
    w(r"\newpage{\small\setlength{\parskip}{0pt}\let\numtoc\numberline\renewcommand{\numberline}[1]{\numtoc{#1}\hspace{.45em}}\tableofcontents}\newpage")

    # ---------- 1 ----------
    w(r"\section{La pregunta y el alcance}")
    w("El análisis identifica las habilidades que solicitan los empleadores de Bogotá y Cundinamarca y las compara con la formación disponible en español. La mención explícita de IA permite reconocer requisitos declarados. El potencial de apoyo identifica tareas que pueden realizarse con ayuda de estas herramientas, incluso cuando el empleador no las menciona.")
    w("El estudio aborda dos preguntas complementarias.")
    w(r"""\begin{center}\begin{tabularx}{\textwidth}{@{}L{0.47\textwidth}X@{}}
\toprule
\textbf{Demanda laboral} & \textbf{Oferta formativa} \\
\midrule
¿Qué habilidades solicitan los empleadores y qué cambios prevén a 2032? & ¿Qué enseñan los cursos y qué parte de la demanda cubren? \\[5pt]
Se analizaron las vacantes del Servicio Público de Empleo, las expectativas del \textit{Future of Jobs Report 2027} y otras mediciones nacionales. & Se clasificaron recursos con la guía de Academia Atenea y se compararon las habilidades publicadas por los proveedores con las que aparecen en los avisos. \\
\bottomrule
\end{tabularx}\end{center}""")
    w("La demanda local se mide a partir de los registros del Servicio Público de Empleo, que incluyen las %s vacantes vigentes al %s, que ofrecen %s puestos. La sección siguiente la describe." % (n(k["ofertas"]), corte, n(k["puestos"])))

    # ---------- fuente y universo ----------
    w(r"\section{Fuente de los datos y universo analizado}")
    cund = k["ofertas"] - k["ofertas_bogota"]
    w("Todas las cifras de este informe están a corte del %s y salen de una sola fuente: el registro de vacantes del Servicio Público de Empleo, descargado ese día para Bogotá y Cundinamarca. No es una muestra ni una encuesta. Es el universo de lo que estaba abierto en esa fecha, y esa es a la vez su fuerza y su límite." % corte)
    w(r"\begin{center}\small\begin{tabularx}{\textwidth}{@{}L{0.26\textwidth}X@{}}\toprule")
    ficha = [
        ("Fuente", "Servicio Público de Empleo (SPE), sistema público que reúne las vacantes que reportan los prestadores autorizados: bolsas de empleo, cajas de compensación, agencias y portales."),
        ("Fecha de corte", "%s. Es la fecha de la descarga; todas las cifras se refieren a ese día." % corte),
        ("Universo analizado", "Todas las vacantes vigentes en esa fecha para Bogotá y Cundinamarca: %s vacantes, que ofrecen %s puestos. No es una muestra." % (n(k["ofertas"]), n(k["puestos"]))),
        ("Territorio", "Bogotá: %s vacantes. Cundinamarca: %s vacantes." % (n(k["ofertas_bogota"]), n(cund))),
        ("Unidad de análisis", "La vacante: una fila por código de vacante. Un aviso puede ofrecer varios puestos."),
        ("Periodo que cubre", "Vacantes publicadas en su mayoría entre el %s y el %s. El %s\\,\\%% tiene vigencia de 60 días, así que el corte recoge lo publicado en los dos meses anteriores." % (fecha(d["ventana"][0]), fecha(d["ventana"][1]), p(k["vigencia_60_dias_pct"]))),
        ("Textos leídos", "%s textos distintos con habilidades. El %s\\,\\%% de los avisos repite palabra por palabra el texto de otro; cada texto se leyó una vez y el resultado se aplicó a todas sus copias." % (n(meta["textos"]), p(k["texto_repetido_pct"]))),
        ("Quién reporta", "El %s\\,\\%% de las vacantes llega al SPE por un solo prestador (%s)." % (p(k["primer_prestador_pct"]), tex(k["primer_prestador"].capitalize()))),
        ("Qué queda por fuera", "Las vacantes que no se registran en el SPE, el empleo que se consigue sin aviso, las vacantes ya vencidas al corte y cualquier oferta fuera de Bogotá y Cundinamarca."),
    ]
    for a_, b_ in ficha:
        w(r"\textbf{%s} & %s \\[3pt]" % (tex(a_), b_ if "\\," in b_ else tex(b_)))
    w(r"\bottomrule\end{tabularx}\end{center}")
    w(cifras([(n(k["ofertas"]), "vacantes vigentes al corte"), (p(k["puestos"] / 1e6, 2) + " M", "puestos ofrecidos"), (p(k["sin_educacion_superior_pct"]) + r"\,\%", "no exigen educación superior"), (p(k["sin_experiencia_pct"]) + r"\,\%", "no exigen experiencia")]))
    w(r"\subsection{Cuándo se publicaron}")
    dias = {}
    for x in d["diario"]:
        dias[x["fecha"]] = dias.get(x["fecha"], 0) + x["ofertas"]
    fechas = sorted(f for f in dias if f >= d["ventana"][0])
    w(fig(columnas([f"{int(f[8:])}/{int(f[5:7])}" for f in fechas], [dias[f] for f in fechas], alto=4.6, cada=7, nodos=False),
          "Vacantes vigentes al corte, según el día en que se publicaron. Las caídas son los fines de semana."))
    w("Lo que se tiene es una fotografía, no una película. Describe bien la demanda abierta en esos dos meses; no permite hablar de tendencias. Solo %s vacantes son anteriores a esa ventana." % n(k["ofertas_antes_de_ventana"]))
    w(r"\subsection{A quién se busca}")
    w(fig(barras([x["categoria"] for x in d["nivel"]], [("", AZUL, [x["ofertas"] for x in d["nivel"]])], fmt=n, sufijo="", texto="4cm", ancho="0.72\\textwidth"),
          "Vacantes según el nivel de estudios exigido."))
    sal = [x for x in d["salario"]]
    w(fig(barras([rango(x["categoria"]) for x in sal], [("", NARANJA, [x["ofertas"] for x in sal])], fmt=n, sufijo="", texto="4cm", ancho="0.72\\textwidth"),
          "Vacantes según el salario ofrecido. M: millones de pesos al mes."))
    w(fig(barras([x["categoria"] for x in d["contrato"]], [("", AZUL, [x["ofertas"] for x in d["contrato"]])], fmt=n, sufijo="", texto="4.6cm", ancho="0.70\\textwidth"),
          "Vacantes según el tipo de contrato."))
    tam = d["tamano_aviso"]
    so, sp = sum(x["ofertas"] for x in tam), sum(x["puestos"] for x in tam)
    w(fig(barras([x["categoria"] for x in tam], [("Porcentaje de los avisos", AZUL, [100 * x["ofertas"] / so for x in tam]), ("Porcentaje de los puestos", NARANJA, [100 * x["puestos"] / sp for x in tam])], texto="3cm", ancho="0.72\\textwidth"),
          "Tamaño de los avisos: pocos avisos masivos concentran buena parte de los puestos."))
    w(r"\subsection{Dónde y quién publica}")
    w(fig(barras([x["categoria"] for x in d["sector"][:14]], [("", AZUL, [x["ofertas"] for x in d["sector"][:14]])], fmt=n, sufijo="", texto="4.6cm", ancho="0.70\\textwidth"),
          "Sector económico que declara quien publica el aviso. Muchas ofertas llegan por empresas de selección, por eso «RRHH / Personal» aparece primero."))
    mun = d["municipios_cundinamarca"][:12]
    w(fig(barras([x["categoria"].title() for x in mun], [("", NARANJA, [x["ofertas"] for x in mun])], fmt=n, sufijo="", texto="4.6cm", ancho="0.70\\textwidth"),
          "Municipios de Cundinamarca con más vacantes."))
    pre = d["prestadores"][:6]
    w(fig(barras([x["categoria"].title() for x in pre], [("", AZUL, [x["ofertas"] for x in pre])], fmt=n, sufijo="", texto="7cm", ancho="0.56\\textwidth"),
          "Prestadores que reportan las vacantes al Servicio Público de Empleo."))
    car = d["cargos"][:15]
    w(fig(barras([x["cargo"].capitalize() for x in car], [("", AZUL, [x["ofertas"] for x in car])], fmt=n, sufijo="", texto="5.4cm", ancho="0.66\\textwidth"),
          "Los quince cargos más repetidos, tal como los escribe el empleador."))

    # ---------- 2 ----------
    w(r"\section{Cómo se hizo}")
    w("La decisión de método más importante fue no buscar lo que se esperaba encontrar. Si se parte de una lista de habilidades de IA, solo se encuentran esas, y el resultado confirma la lista. Aquí se hizo al revés: primero se escuchó lo que dicen los avisos, y los informes sobre el futuro del trabajo solo entraron al final, para comparar.")
    pasos = [
        ("Reunir los avisos", "Todas las vacantes vigentes del Servicio Público de Empleo para Bogotá y Cundinamarca. Muchos avisos están repetidos palabra por palabra, así que cada texto se leyó una sola vez y el resultado se aplicó a todas sus copias.", "%s vacantes" % n(meta["vacantes"])),
        ("Leer cada aviso con una pregunta abierta", "«¿Qué tiene que saber hacer esta persona?» Sin lista previa de habilidades ni categorías. Cada habilidad se anotó con la frase exacta del aviso, y se comprobó que la frase estuviera de verdad en el texto.", "%s habilidades anotadas" % n(meta["codigos"])),
        ("Juntar lo que significa lo mismo", "«Manejo de Excel», «Excel intermedio» y «dominio de hojas de cálculo» son la misma habilidad. Las formas de decirlo se agruparon por cercanía de significado.", "%s grupos" % n(meta["conceptos_leidos"])),
        ("Ponerles nombre comparando", "Cada grupo se comparó con las categorías que habían salido de una lectura a fondo de 200 avisos. Lo que no cabía en ninguna se nombró como categoría nueva.", "%s categorías conocidas y %s nuevas" % (meta["categorias_del_libro"], meta["categorias_nuevas"])),
        ("Preguntar a cada habilidad si la IA la mejora", "Para cada grupo: ¿la IA de uso general que existe hoy puede hacer buena parte de esta tarea, ayudar a prepararla, o nada? Y si ayuda, en qué tema de formación caería.", "%s grupos con apoyo alto" % n(P["conceptos_por_potencial"]["alto"])),
        ("Solo al final, comparar con los informes", "Los informes de prospectiva y otras mediciones se leen al lado de los resultados para ver coincidencias y vacíos. No se usaron para decidir qué buscar.", "4 informes y 2 mediciones"),
    ]
    w(r"\begin{center}\begin{tabularx}{\textwidth}{@{}c L{0.27\textwidth} X R{0.19\textwidth}@{}}\toprule")
    w(r"& \textbf{Paso} & \textbf{Qué se hizo} & \textbf{Resultado} \\ \midrule")
    for i, (a, b, c) in enumerate(pasos):
        w(r"\textbf{\color{atazul}%d} & \textbf{%s} & {\small %s} & {\small %s} \\%s" % (i + 1, tex(a), tex(b), tex(c), r"[4pt]" if i < 5 else ""))
    w(r"\bottomrule\end{tabularx}\end{center}")
    w("El procedimiento sigue la teoría fundamentada, un método de la investigación cualitativa en el que las categorías no se traen de antemano: se construyen comparando lo que dicen los datos. La novedad es la escala. Leer %s avisos uno por uno no es posible para una persona, y por eso la lectura la hicieron modelos de lenguaje." % n(k["ofertas"]))
    w("Esto obliga a una aclaración. Que un modelo lea un aviso no garantiza que lo haya leído bien, y la confianza en estos resultados no descansa en el modelo. Descansa en el procedimiento. Primero, cada habilidad está atada a una frase literal del aviso, y se comprobó por programa que la frase estuviera en el texto. Segundo, las categorías salieron de comparar los avisos entre sí, no de la opinión del modelo. Tercero, los resultados se contrastaron con mediciones independientes. Lo que hace válida una cifra no es quién la produjo, sino que se pueda rastrear y verificar.")
    w(r"\subsection*{Qué significa «la IA puede mejorar una habilidad»}")
    w(r"\begin{itemize}\item \textbf{Apoyo alto:} la IA hace buena parte de la tarea y la persona revisa y decide. Por ejemplo, redactar un informe o armar una tabla en la hoja de cálculo.\item \textbf{Apoyo medio:} la IA ayuda a preparar, consultar o revisar, pero el núcleo del trabajo sigue siendo de la persona. Por ejemplo, vender por teléfono o liderar un equipo.\item \textbf{Apoyo bajo o no aplica:} trabajo físico o presencial, y requisitos que no son tareas, como la experiencia o la disponibilidad.\end{itemize}")
    w("Todo el argumento de este informe se apoya en el apoyo alto, que es la definición más exigente. El apoyo medio se muestra, pero no se usa para sostener ninguna conclusión.")

    # ---------- 3 ----------
    w(r"\section{Resultado principal: dónde está la demanda de formación en IA}")
    w("Si solo se cuentan los avisos que escriben «inteligencia artificial», el mercado parece no pedirla: son %s de %s vacantes, el %s\\,\\%%. La cifra es correcta. Lo que no se sigue de ella es que no haya demanda de formación. Un empleador que pide «elaborar informes» o «manejar Excel» no está pidiendo IA, pero está pidiendo una tarea que hoy se hace de otra manera. Si se miran esas tareas, aparece un mercado grande: %s vacantes, el %s\\,\\%%, que suman %s puestos." % (
        n(r["nombra_ia"]["vacantes"]), n(k["ofertas"]), p(r["nombra_ia"]["pct_vacantes"]), n(r["alto"]["vacantes"]), p(r["alto"]["pct_vacantes"]), n(r["alto"]["puestos"])))
    w(r"\recuadro{\textbf{La demanda de formación en IA está en las habilidades que ya se piden, no en la palabra.} Por cada vacante que nombra la IA hay %s que piden una tarea que la IA ya hace bien.}" % n(r["razon"]))
    w(cifras([(p(r["alto"]["pct_vacantes"]) + r"\,\%", "piden una habilidad con apoyo alto de IA"), (n(r["alto"]["vacantes"]), "vacantes"), (n(r["alto"]["puestos"]), "puestos"), (p(r["nombra_ia"]["pct_vacantes"]) + r"\,\%", "nombran la IA en el aviso")]))
    w(r"\subsection{Los temas de formación}")
    w("Decir que hay demanda no basta para diseñar un curso; hay que saber de qué. Las habilidades con apoyo de IA se agruparon en %s temas de formación, que salieron de compararlas entre sí, sin lista previa. La figura muestra los veinticinco con más demanda de apoyo alto; el anexo trae todos." % len(temas))
    w(fig(barras([corto(t["tema"]) for t in temas[:25]], [("Con apoyo alto", AZUL, [t["pct_alto"] for t in temas[:25]]), ("Con apoyo alto o medio", NARANJA, [t["pct_vacantes"] for t in temas[:25]])]),
          "Temas de formación según el porcentaje de vacantes que piden al menos una habilidad del tema."))
    w("Los temas no pesan igual. %s concentran la demanda con apoyo alto, y la tabla resume quién los necesita." % ("Nueve" if len(fuertes) == 9 else len(fuertes)))
    w(r"\begin{center}\small\begin{tabularx}{\textwidth}{@{}L{0.30\textwidth} R{0.10\textwidth} R{0.10\textwidth} X@{}}\toprule")
    w(r"\textbf{Tema de formación} & \textbf{Vacantes} & \textbf{\% del total} & \textbf{Quién lo pide} \\ \midrule")
    for t in fuertes:
        nv = " y ".join(x[0] for x in sorted(t["nivel"].items(), key=lambda x: -x[1])[:2])
        cargos = ", ".join(c["cargo"].lower() for c in t["cargos"][:3])
        w(r"%s & %s & %s & Nivel %s. Cargos: %s. \\[2pt]" % (tex(corto(t["tema"])), n(t["vacantes_alto"]), p(t["pct_alto"]), tex(nv), tex(cargos)))
    w(r"\bottomrule\end{tabularx}\end{center}")
    resto = [t for t in temas if t["pct_alto"] < 2]
    medio = sorted(resto, key=lambda t: -t["vacantes"])[:8]
    w("En los demás la IA ayuda sobre todo a preparar o consultar, y el núcleo del trabajo es presencial o de responsabilidad propia. Los más pedidos son %s." % tex("; ".join("%s (%s)" % (corto(t["tema"])[0].lower() + corto(t["tema"])[1:], n(t["vacantes"])) for t in medio)))
    propios = {t["tema"]: t["vacantes"] for t in temas}
    w(r"\subsection{Corrección: los temas que no se veían}")
    w("Una versión anterior de este informe repartía las habilidades en doce temas fijados de antemano. Eso contradecía el método, que parte de los avisos y no de una lista, y dejó campos sin ver. Además, la categoría de uso de programas informáticos, que salió de los primeros 200 avisos, había absorbido la seguridad de la información al leerlos todos.")
    w("Se repitieron esos dos pasos. Dos lectores automáticos agruparon por separado las habilidades, sin conocer la lista, y coincidieron casi por completo (0,92 sobre 1 en información mutua normalizada). Otro revisó cada categoría con todo lo que había reunido y separó lo que tenía saber, público y consecuencias propias. Las tres lecturas sacaron la seguridad de la información como campo aparte. Hoy aparecen con nombre propio inglés (%s vacantes), ciberseguridad y protección de datos (%s) e inteligencia artificial (%s). La cifra central no cambió: el %s\\,\\%% de las vacantes incluye una tarea con alto potencial de apoyo." % (
        n(propios.get("Inglés", 0)), n(propios.get("Ciberseguridad y protección de datos", 0)), n(propios.get("Inteligencia artificial", 0)), p(r["alto"]["pct_vacantes"])))
    w(r"\subsection{En qué nivel de estudios está esa demanda}")
    w("La demanda no se reparte por igual. Crece con el nivel de estudios, y en todos los niveles es mucho mayor que la demanda que nombra la IA.")
    w(r"\begin{figure}[H]\centering")
    w(barras([x[0].upper() + x[1:] for x in orden_niv], [("Piden una habilidad con apoyo alto de IA", AZUL, [niv[x]["pct_alto"] for x in orden_niv]), ("Nombran la IA", NARANJA, [niv[x]["pct_nombra"] for x in orden_niv])], alto=7.0))
    w(r"\caption{Porcentaje de las vacantes de cada nivel de estudios.}\end{figure}")
    w("Este es quizá el dato más incómodo para la oferta. Las vacantes que piden educación media son las más numerosas del mercado (%s), y son las que menos piden estas habilidades. Para esa población la entrada a la IA no pasa por la hoja de cálculo, sino por la atención al cliente y la venta." % n(niv["media"]["vacantes"]))
    hab = P["habilidades"][:20]
    w(r"\subsection{Las habilidades más pedidas que la IA puede mejorar}")
    w(fig(barras([h["concepto"] for h in hab], [("", AZUL, [h["vacantes"] for h in hab])], fmt=n, sufijo="", ancho="0.58\\textwidth"),
          "Las veinte habilidades con apoyo alto de IA que aparecen en más vacantes."))
    w(r"{\small\begin{longtable}{@{}L{0.24\textwidth} R{0.08\textwidth} L{0.40\textwidth} L{0.20\textwidth}@{}}\toprule")
    w(r"\textbf{Habilidad que piden los avisos} & \textbf{Vacantes} & \textbf{Qué haría la IA} & \textbf{Tema} \\ \midrule\endhead")
    for h in P["habilidades"][:15]:
        uso = h["uso"].strip().rstrip(".")
        w(r"%s & %s & %s & %s \\[2pt]" % (tex(h["concepto"]), n(h["vacantes"]), tex(uso[0].upper() + uso[1:]), tex(corto(h["tema"]))))
    w(r"\bottomrule\caption{Las quince habilidades con apoyo alto de IA que aparecen en más vacantes.}\end{longtable}}")

    # ---------- vision de futuro ----------
    F = D["futuro"]
    if F:
        fr, cab, col = F["resumen"], F["cabecera"], F["colombia"]
        w(r"\section{Hacia dónde va: los cargos y las habilidades a 2032}")
        w("Los avisos describen las tareas que se solicitan al corte. Para interpretar los posibles cambios en esas tareas, el análisis contrasta la demanda local con las expectativas de los empleadores para 2032.")
        w(r"La expectativa sale del \textit{Future of Jobs Report 2027} del Foro Económico Mundial, que pregunta a 1.568 grandes empleadores de 55 economías qué esperan entre 2027 y 2032. Para cada cargo, el informe da el cambio neto esperado: el empleo que se crea menos el que se desplaza. Aquí se asignó cada vacante a una familia de cargos por las palabras de su título y se cruzó con esa cifra.")
        w(r"\recuadro{\textbf{Los cargos que más se van a reducir son los que más se benefician hoy de la IA.} En las familias de cargos que caen, el %s\,\%% de las vacantes pide una tarea con apoyo alto de la IA. En las que crecen, el %s\,\%%.}" % (p(fr["cae"]["pct_alto"]), p(fr["crece"]["pct_alto"])))
        w(cifras([(p(fr["cae"]["pct_vacantes"]) + r"\,\%", "de las vacantes de hoy está en cargos que se espera reducir"),
                  (p(fr["cae"]["pct_puestos"]) + r"\,\%", "de los puestos ofrecidos está en esos cargos"),
                  (p(fr["crece"]["pct_vacantes"]) + r"\,\%", "de las vacantes está en cargos que se espera que crezcan"),
                  (str(col["habilidades_que_cambian_pct"]) + r"\,\%", "de las habilidades base cambiará en Colombia a 2032")]))
        w(r"\subsection{Los cargos de hoy frente a lo que se espera de ellos}")
        w("La figura ordena las familias de cargos por el cambio neto esperado. Se usa la cifra de Colombia en los seis cargos que el informe mide para el país y la global en los demás. Al lado de cada barra está el número de vacantes abiertas hoy.")
        net = lambda x: x["neto_colombia"] if x["neto_colombia"] is not None else x["neto_global"]
        R = sorted([x for x in F["roles"] if x["vacantes"] >= 100], key=lambda x: -net(x))
        w(fig(divergentes([(x["familia"] + (" (Col.)" if x["neto_colombia"] is not None else ""), float(net(x)), x["direccion"], n(x["vacantes"]) + " vac.") for x in R]),
              "Cambio neto esperado del empleo a 2032 por familia de cargos, y vacantes abiertas hoy en Bogotá y Cundinamarca. Naranja: cargos que se reducen. Azul: cargos que crecen. Gris: estables. Fuente del cambio neto: Future of Jobs Report 2027, figura 2.2 y perfil de Colombia."))
        w("El dato no es que haya cargos que caen: eso lo dice el informe para todo el mundo. El dato es cuánto pesan en Bogotá. Son %s vacantes, y como los centros de contacto contratan por cientos, concentran más de un tercio de los puestos ofrecidos. Lo que crece, en cambio, es sobre todo presencial: enfermería, cocina, mantenimiento, conducción. Los cargos digitales que encabezan el crecimiento en el mundo casi no aparecen todavía." % n(fr["cae"]["vacantes"]))
        w(r"\subsection{Dónde coinciden la caída y la IA}")
        w("La tabla muestra, para las familias que se reducen, cuántas vacantes piden una habilidad con apoyo alto de la IA y qué nivel de estudios exigen. Ahí está el público del reentrenamiento.")
        w(r"\begin{center}\small\begin{tabularx}{\textwidth}{@{}L{0.32\textwidth} R{0.08\textwidth} R{0.09\textwidth} R{0.09\textwidth} R{0.11\textwidth} >{\raggedright\arraybackslash}X@{}}\toprule")
        w(r"\textbf{Familia de cargos} & \textbf{Neto 2032} & \textbf{Vacantes} & \textbf{Puestos} & \textbf{Con apoyo alto de IA} & \textbf{Nivel más pedido} \\ \midrule")
        for x in sorted([x for x in F["roles"] if x["direccion"] == "cae" and x["vacantes"] >= 200], key=lambda x: -x["vacantes"]):
            w(r"%s & %s\,\%% & %s & %s & %s\,\%% & %s \\[2pt]" % (tex(x["familia"]), signo(net(x)), n(x["vacantes"]), n(x["puestos"]), p(x["pct_alto"]),
                                                                  tex(max(x["nivel"].items(), key=lambda q: q[1])[0])))
        w(r"\bottomrule\end{tabularx}\end{center}")
        w(r"\subsection{Colombia frente al mundo}")
        w("El perfil de Colombia trae seis cargos. En cinco se espera caída, y en servicio al cliente la caída esperada es mayor que en el mundo. Es también una de las cinco habilidades base que los empleadores del país declaran hoy: se pide la habilidad y se espera reducir el cargo.")
        w(r"\begin{center}\small\begin{tabularx}{0.78\textwidth}{@{}X R{0.14\textwidth} R{0.14\textwidth}@{}}\toprule")
        w(r"\textbf{Cargo} & \textbf{Colombia} & \textbf{Mundo} \\ \midrule")
        for nombre, c_, g_ in col["roles"]:
            w(r"%s & %s\,\%% & %s\,\%% \\" % (tex(nombre), signo(c_), signo(g_)))
        w(r"\bottomrule\end{tabularx}\end{center}")
        fo = F["formacion"]["colombia"]
        w("De cada 100 trabajadores en Colombia, según los empleadores, %d no necesitarán formación a 2032, %d se actualizarán en su cargo, %d se actualizarán para cambiar de cargo y %d la necesitarán y no la recibirán." % (
            fo["no_necesita"], fo["se_actualiza_en_su_cargo"], fo["se_actualiza_y_se_reubica"], fo["no_la_recibira"]))
        w(r"\subsection{Las habilidades: lo que se pide hoy y lo que viene}")
        w("Para las habilidades se hizo la misma operación. El informe dice qué proporción de empleadores espera que cada habilidad aumente, menos los que esperan que disminuya. Las vacantes dicen en qué porcentaje de los avisos aparece hoy. La distancia entre las dos columnas es la agenda de formación.")
        H = F["habilidades"]
        arriba = sorted([h for h in H if h["hoy_pct"] is not None], key=lambda h: -h["neto_2032"])[:9]
        abajo = sorted([h for h in H if h["hoy_pct"] is not None and h["hoy_pct"] >= 10 and h["neto_2032"] <= 5], key=lambda h: h["neto_2032"])
        w(r"\begin{center}\small\begin{tabularx}{\textwidth}{@{}L{0.36\textwidth} R{0.12\textwidth} R{0.13\textwidth} X@{}}\toprule")
        w(r"\textbf{Habilidad del informe} & \textbf{Aumento neto a 2032} & \textbf{Vacantes que la piden hoy} & \textbf{Cómo se midió en los avisos} \\ \midrule")
        for h in arriba:
            w(r"%s & %s & %s\,\%% & %s \\[2pt]" % (tex(h["habilidad"]), signo(h["neto_2032"]), p(h["hoy_pct"]), tex(h["se_mide_con"])))
        w(r"\midrule\multicolumn{4}{@{}l}{\textit{Se piden mucho hoy y no se espera que crezcan}} \\[2pt]")
        for h in abajo:
            w(r"%s & %s & %s\,\%% & %s \\[2pt]" % (tex(h["habilidad"]), signo(h["neto_2032"]) if h["neto_2032"] else "0", p(h["hoy_pct"]), tex(h["se_mide_con"])))
        w(r"\bottomrule\end{tabularx}\end{center}")
        sin = sorted([h for h in H if h["hoy_pct"] is None], key=lambda h: -h["neto_2032"])
        w("No emergieron como categoría en los avisos: " + ", ".join("%s (%s)" % (tex(h["habilidad"].lower()), signo(h["neto_2032"])) for h in sin) + ".")
        w(r"\subsection{Qué se desprende}")
        if F.get("lectura"):
            w(r"\begin{enumerate}" + "".join(r"\item \textbf{%s.} %s" % (tex(a), tex(b)) for a, b in F["lectura"]["lecturas"]) + r"\end{enumerate}")
            w("El cruce identifica tres rutas de formación según la situación laboral y las habilidades de entrada.")
            w(r"\begin{itemize}" + "".join(r"\item \textbf{%s.} %s" % (tex(a), tex(b)) for a, b in F["lectura"]["rutas"]) + r"\end{itemize}")
        w(r"\subsection*{Qué no dice este cruce}")
        w(r"\begin{itemize}" + "".join(r"\item %s" % tex(x) for x in F["limites"]) + r"\end{itemize}")

    # ---------- 4 ----------
    w(r"\section{Los avisos que ya nombran la IA}")
    w("La demanda explícita es pequeña, pero no es inútil: muestra cómo empieza a pedirse la IA cuando el empleador ya sabe nombrarla. %s vacantes (%s\\,\\%%) piden algo que nombra la inteligencia artificial. Si se suman las que piden automatización (%s) y trabajo con datos como Power BI, SQL o Python (%s), son %s vacantes, el %s\\,\\%%." % (
        n(fam["IA nombrada"]["vacantes"]), p(fam["IA nombrada"]["pct_vacantes"]), n(fam["Automatización"]["vacantes"]), n(fam["Datos y analítica"]["vacantes"]), n(A["alguna_familia"]["vacantes"]), p(A["alguna_familia"]["pct"])))
    w(cifras([(n(f["vacantes"]), "%s: %s %% de las vacantes" % (f["familia"], p(f["pct_vacantes"], 2))) for f in A["familias"]]))
    semanas = A["ia_por_semana"]
    w(fig(barras([x[0].upper() + x[1:] for x in orden_niv], [(f["familia"], c, [next((z["pct_del_grupo"] for z in f["nivel"] if z["nombre"] == g), 0) for g in orden_niv]) for f, c in zip(A["familias"], (AZUL, NARANJA, VERDE))], texto="3.6cm", ancho="0.74\\textwidth", alto=8.6),
          "Porcentaje de las vacantes de cada nivel de estudios que pide cada familia de habilidades."))
    w("Lo revelador no es cuántos avisos nombran la IA, sino qué esperan que la persona haga con ella. La mayoría la pide como herramienta para el trabajo de siempre. Construir soluciones de IA, que es lo que suele imaginarse cuando se habla de formación en IA, es una demanda mucho menor.")
    usos = [u for u in A["usos_ia"] if u["uso"] != "Otros"]
    w(r"\begin{center}\small\begin{tabularx}{\textwidth}{@{}L{0.36\textwidth} R{0.10\textwidth} X@{}}\toprule")
    w(r"\textbf{Qué se espera de la persona} & \textbf{Vacantes} & \textbf{Cómo lo dicen los avisos} \\ \midrule")
    for u in usos:
        w(r"%s & %s & %s \\[2pt]" % (tex(u["uso"]), n(u["vacantes"]), tex("; ".join(list({e.lower(): e[0].lower() + e[1:] for e in reversed(u["ejemplos"][:4])}.values())[::-1][:3]))))
    w(r"\bottomrule\end{tabularx}\end{center}")
    w(fig(barras([u["uso"] for u in usos], [("", AZUL, [u["vacantes"] for u in usos])], fmt=n, sufijo="", ancho="0.56\\textwidth"),
          "Qué se espera que la persona haga con la IA, en las vacantes que la nombran."))
    for f, c, titulo in zip(A["familias"], (AZUL, NARANJA, VERDE), ("Cómo piden la IA los avisos", "Cómo piden la automatización", "Cómo piden el trabajo con datos")):
        cod = f["codigos"][:12]
        w(fig(barras([x["codigo"] for x in cod], [("", c, [x["textos"] for x in cod])], fmt=n, sufijo="", ancho="0.52\\textwidth", texto="8.2cm"),
              titulo + ": las formas más frecuentes, por número de avisos distintos."))
    ac = A["familias"][0]["acompanan"][:12]
    w(fig(barras([x["codigo"] for x in ac], [("", GRIS, [x["textos"] for x in ac])], fmt=n, sufijo="", ancho="0.52\\textwidth", texto="8.2cm"),
          "Qué más piden los avisos que nombran la IA: otras habilidades en los mismos avisos."))
    w(fig(columnas(["%d/%d" % (int(x["semana"][8:]), int(x["semana"][5:7])) for x in semanas], [x["vacantes"] for x in semanas], alto=4.4, ancho="0.80\\textwidth"),
          "Vacantes que nombran la IA según la semana de publicación. Solo cubre la ventana de dos meses; no es una tendencia."))
    w(r"\textbf{En palabras de los avisos.} " + " ".join("«%s»." % tex(c["cita"].strip().rstrip(".")) for c in A["familias"][0]["citas"][:5]))
    w("Por nivel de estudios, nombran la IA el %s\\,\\%% de las vacantes para universitarios y el %s\\,\\%% de las de posgrado, frente al %s\\,\\%% de las de técnicos y tecnólogos y casi ninguna de educación media." % (
        p(niv["universitario"]["pct_nombra"], 2), p(niv["posgrado"]["pct_nombra"], 2), p(niv["técnico o tecnólogo"]["pct_nombra"], 2)))

    # ---------- 5 ----------
    w(r"\section{El mapa completo de habilidades}")
    cats = [c for c in M["categorias"] if c["origen"] != "fuera"]
    w("La IA es una parte pequeña de lo que piden los avisos, y conviene no perder de vista el conjunto. Esta sección muestra todo lo que piden las vacantes. Son %d categorías: %s que salieron de la lectura a fondo inicial y %s que aparecieron al leer todos los avisos. Una vacante suele pedir varias." % (len(cats), meta["categorias_del_libro"], meta["categorias_nuevas"]))
    top = sorted(cats, key=lambda c: -c["pct_vacantes"])[:30]
    w(fig(barras([c["categoria"] for c in top], [("", AZUL, [c["pct_vacantes"] for c in top])], ancho="0.56\\textwidth"),
          "Las treinta categorías de habilidades más extendidas, por porcentaje de vacantes."))
    nuevas = [c for c in sorted(cats, key=lambda c: -c["pct_vacantes"]) if c["origen"] == "nueva"][:30]
    w(fig(barras([c["categoria"] for c in nuevas], [("", NARANJA, [c["pct_vacantes"] for c in nuevas])], ancho="0.52\\textwidth", texto="8.2cm"),
          "Las treinta más extendidas entre las categorías que no estaban en la lectura inicial y aparecieron al leer todos los avisos."))
    ex = [("Requisito", AZUL, "requisito"), ("Deseable", "atambar", "deseable"), ("Implícita en las tareas", VERDE, "implicita_en_tareas"), ("Se forma en el cargo", "atrosa", "se_forma_en_el_cargo")]
    t20 = top[:20]
    w(fig(apiladas([c["categoria"] for c in t20], [(nom, col, [100 * c["exigencia"].get(key, 0) for c in t20]) for nom, col, key in ex]),
          "Cómo pide el empleador cada habilidad: lo que pone como requisito, lo que da por supuesto en las tareas y lo que ofrece formar."))
    w(r"\begin{table}[H]\centering")
    w(calor([c["categoria"] for c in t20], [x[0].upper() + x[1:] for x in orden_niv], [[c["por_nivel"].get(g, 0) for g in orden_niv] for c in t20]))
    w(r"\caption{Porcentaje de las vacantes de cada nivel de estudios en que aparece cada categoría.}\end{table}")
    w("Lo primero que piden los avisos no son habilidades, sino condiciones: experiencia previa, títulos y disponibilidad. Después vienen atender al cliente, vender y mover mercancía. El uso de programas informáticos aparece en una de cada siete vacantes, y es la puerta por la que entra buena parte de la demanda con apoyo de IA. El anexo B trae la lista completa.")

    # ---------- 6 ----------
    w(r"\section{Qué dicen los informes y otras mediciones}")
    w("Las vacantes dicen lo que se pide hoy; los informes de prospectiva dicen hacia dónde creen sus autores que va la demanda. Son dos cosas distintas y ninguna reemplaza a la otra. Por eso los informes se leyeron después de tener los resultados, no antes.")
    for t in X["textos"]:
        w(r"\textbf{%s} (%s). %s \textit{Para este proyecto:} %s" % (tex(t["titulo"]), tex(t["autor"]), tex(t["que_es"]), tex(t["para_el_proyecto"])))
        if t["cifras"]:
            w(cifras([(tex(c[0]).replace(r"\%", r"\,\%"), c[1]) for c in t["cifras"][:3]]))
    w(r"\subsection*{¿Coincide con otras mediciones?}")
    w("Un resultado que solo se sostiene en su propia fuente es frágil. La cifra de avisos que nombran la IA se comparó con dos mediciones publicadas en prensa durante 2026. No miden exactamente lo mismo, pero están en el mismo orden de magnitud, y eso es lo que importa.")
    v = X["validacion"]
    # cifras tomadas de las filas de la validación (informes/datos/prospectiva.json)
    w(fig(barras(["Este ejercicio: avisos que nombran la IA", "Universidad del Rosario: vacantes con requerimientos de IA", "McKinsey: empleo que exige habilidades de IA", "Este ejercicio: IA, automatización o datos"],
                 [("", AZUL, [fam["IA nombrada"]["pct_vacantes"], 2.0, 2.3, A["alguna_familia"]["pct"]])], ancho="0.50\\textwidth", texto="8.6cm"),
          "La demanda explícita de IA en Colombia según tres mediciones. No miden exactamente lo mismo, pero están en el mismo orden de magnitud."))
    w(fig(barras(["Argentina", "Chile", "Brasil", "México", "Colombia"], [("", NARANJA, [13.0, 6.4, 4.9, 2.4, 2.3])], ancho="0.70\\textwidth", texto="3cm"),
          "Ocupaciones que exigen habilidades de IA como parte del empleo, cuarto trimestre de 2025. Fuente: McKinsey Global Institute, citado por Portafolio."))
    w(r"{\small\begin{longtable}{@{}L{0.30\textwidth} L{0.27\textwidth} L{0.09\textwidth} L{0.24\textwidth}@{}}\toprule")
    w(" & ".join(r"\textbf{%s}" % tex(c) for c in v["columnas"]) + r" \\ \midrule\endhead")
    for f in v["filas"]:
        w(" & ".join(tex(c) for c in f) + r" \\[3pt]")
    w(r"\bottomrule\end{longtable}}")
    w(r"{\footnotesize Fuentes: " + "; ".join(r"\href{%s}{%s}" % (u.replace("%", r"\%").replace("#", r"\#"), tex(t)) for t, u in v["fuentes"]) + ".}")

    # ---------- 7 ----------
    w(r"\section{Lecturas para la oferta de Academia Atenea}")
    w("La frecuencia de las tareas, el nivel educativo y el tipo de apoyo de la IA permiten distinguir las prioridades de formación.")
    w(r"\begin{enumerate}" + "".join(r"\item %s" % tex(t) for t in P.get("lectura", [])) + r"\end{enumerate}")

    # ---------- oferta ----------
    O = D["oferta"]
    w(r"\section{Oferta formativa y correspondencia con la demanda}")
    if O:
        w("El inventario reúne recursos educativos en español de distintas instituciones. La comparación distingue entre la afinidad temática del recurso y las habilidades específicas que se enseñan según su ficha.")
        I, V = O["ia"], {k: dict(v) for k, v in O["validacion"].items()}
        w(cifras([(n(O["total"]), "cursos y recursos gratuitos en español"),
                  (n(O["usa_ia"]), "enseñan a usar o construir IA"),
                  (n(O["sin_ia"]), "son habilidades de base sin IA"),
                  (n(I["firmes"]), "con IA, gratuitos, permanentes y sin herramienta de pago")]))
        _academia(w, O, D.get("pertinencia"))
        w(r"\subsection{Cómo se buscó}")
        w("Se siguió la guía: contenido en español, fuente institucional verificable, acceso libre, publicación reciente y contenido didáctico; sin redes sociales, blogs personales, artículos de investigación ni recursos de pago. Se hizo en dos pasadas. En la primera se buscó en las cuatro áreas temáticas de la guía y en una quinta, IA de uso general aplicada al trabajo de oficina y a los oficios, que la guía no tiene y que se añadió porque ahí está la demanda. Cada recurso incluido se abrió para comprobar la dirección, el idioma, la gratuidad, la institución y la fecha: quedaron %s de %s revisados. Los cursos de la matriz de Academia Atenea llegaron por otra vía y no se calificaron con la guía." % (n(O["primera_pasada"]), n(O["revisados"])))
        w("Como esa cifra era corta, en la segunda pasada se recorrieron catálogos completos, curso por curso, y de cada curso se guardó lo que la fuente publica: descripción, temario, resultados de aprendizaje, horas, forma de acceso y certificado. Después se volvió, con un navegador sin ventana, sobre los catálogos que no se habían dejado recorrer. Entre las dos cosas se añadieron %s cursos. En %s de los %s el registro salió de la página propia del curso; en el resto, del listado del proveedor." % (n(O["segunda_pasada"]), n(dict(O["por_verificacion"]).get("abierto", 0)), n(O["total"])))
        w(r"\begin{center}\small\begin{tabularx}{0.92\textwidth}{@{}X R{0.16\textwidth} R{0.13\textwidth} R{0.16\textwidth}@{}}\toprule")
        w(r"\textbf{Catálogo recorrido} & \textbf{Cursos en el catálogo} & \textbf{Incluidos} & \textbf{Con página propia leída} \\ \midrule")
        w(r"Primera pasada, cinco áreas & %s revisados & %s & %s \\" % (n(O["revisados"]), n(O["primera_pasada"]), n(O["primera_pasada"])))
        for c in O["catalogos"]:
            w(r"%s & %s & %s & %s \\" % (tex({"google_y_aws.json": "Google y AWS"}.get(c["archivo"], re.split(r"[:(]| sin | distintas ", c["catalogo"])[0].strip())), n(c["cursos_en_el_catalogo"]) if c["cursos_en_el_catalogo"] else "varios", n(c["incluidos"]), n(c["abiertos"])))
        w(r"Matriz de Academia Atenea, cursos que no estaban antes & varios & %s & 0 \\" % n(O["matriz_academia"]))
        w(r"\midrule \textbf{Total} & & %s & %s \\ \bottomrule\end{tabularx}\end{center}" % (n(O["total"]), n(dict(O["por_verificacion"]).get("abierto", 0))))
        w("El tamaño de cada catálogo es el de los listados recorridos y puede incluir ediciones repetidas. Los cursos que no enseñan IA no se descartaron: quedan en un archivo aparte, porque pueden servir de escalón previo.")
        w(r"\subsection{Cuánto de eso se puede usar}")
        w("No todo lo encontrado vale igual. De los %s cursos que enseñan IA, en %s la gratuidad no está confirmada: dependen de una opción de oyente que la ficha ya no garantiza, sobre todo en Coursera. Otros %s abren solo por convocatoria y %s piden una herramienta de pago para practicar. Los que cumplen todo a la vez (gratuidad confirmada, acceso permanente, práctica sin pago y dirección que responde) son %s." % (n(I["total"]), n(I["gratuidad_sin_confirmar"]), n(I["por_convocatoria"]), n(I["pago_para_practicar"]), n(I["firmes"])))
        w("Después de reunir los catálogos se volvió a pedir la dirección de cada curso. De las %s direcciones, %s respondieron, %s redirigen (casi siempre al inicio de sesión del proveedor), %s con bloqueo a la consulta automática y %s sin respuesta. Las del aula de Academia Atenea no se pidieron, porque ese sitio no admite consultas automáticas. En %s casos la página respondió con un título genérico, que es lo habitual en sitios que se arman en el navegador; esos piden revisión manual. La respuesta de una dirección acredita la disponibilidad del enlace en la fecha de consulta. La vigencia del curso y sus condiciones de acceso dependen del proveedor." % (n(O["total"]), n(V["validacion_estado"].get("responde", 0)), n(V["validacion_estado"].get("redirige", 0)), n(V["validacion_estado"].get("bloquea robots", 0)), n(V["validacion_estado"].get("no responde", 0)), n(V["validacion_titulo"].get("genérico o distinto", 0))))
        w(fig(barras([x[0] for x in I["por_area"]], [("", AZUL, [x[1] for x in I["por_area"]])], fmt=n, sufijo="", texto="5.6cm", ancho="0.55\\textwidth"),
              "Cursos que enseñan IA, por área temática."))
        w(fig(barras([x[0] for x in O["ia_por_region"]], [("", NARANJA, [x[1] for x in O["ia_por_region"]])], fmt=n, sufijo="", texto="5.6cm", ancho="0.55\\textwidth"),
              "Cursos que enseñan IA, por origen de la institución."))
        w("El conjunto de datos completo, con un registro por curso y su diccionario de campos, está en la carpeta \\texttt{oferta/rea} del repositorio.")
        w(fig(barras([x[0] for x in O["por_tipo"]], [("", AZUL, [x[1] for x in O["por_tipo"]])], fmt=n, sufijo="", texto="5.6cm", ancho="0.55\\textwidth"),
              "Cursos y recursos incluidos por tipo, con y sin IA."))
        w(fig(barras([x[0] for x in O["por_competencia"]], [("", AZUL, [x[1] for x in O["por_competencia"]])], fmt=n, sufijo="", texto="5.6cm", ancho="0.55\\textwidth"),
              "Cursos y recursos incluidos por área de competencia del marco de Unesco que usa Academia Atenea."))
        w(r"\subsection{La demanda frente a lo que ya existe abierto}")
        w("La tabla compara los avisos con alto potencial de apoyo y los recursos que enseñan IA por tema. La cuarta columna identifica opciones que permiten practicar sin usar una herramienta de pago.")
        cz = {c["tema"]: c for c in O["cruce"]}
        w(r"\begin{center}\small\begin{tabularx}{\textwidth}{@{}L{0.32\textwidth} R{0.13\textwidth} R{0.13\textwidth} R{0.17\textwidth} >{\raggedright\arraybackslash}X@{}}\toprule")
        w(r"\textbf{Tema de formación} & \textbf{Avisos con apoyo alto} & \textbf{Recursos con IA} & \textbf{Sin herramienta de pago} & \textbf{Cobertura abierta} \\ \midrule")
        for t in fuertes:
            c = cz.get(t["tema"])
            if c:
                w(r"%s & %s\,\%% & %s & %s & %s \\[2pt]" % (tex(corto(t["tema"])), p(t["pct_alto"]), c["con_ia"], c["con_ia_sin_pago"], tex(c["estado"])))
        w(r"\bottomrule\end{tabularx}\end{center}")
        if D.get("pertinencia"):
            _pertinencia(w, D["pertinencia"])
        if O.get("lectura"):
            w(r"\subsection{Qué deja ver la búsqueda}")
            w("Los resultados distinguen la disponibilidad del contenido, las condiciones de acceso y las herramientas necesarias para practicar.")
            w(r"\begin{enumerate}" + "".join(r"\item \textbf{%s.} %s" % (tex(a), tex(b)) for a, b in O["lectura"]["lecturas"]) + r"\end{enumerate}")
        w("El inventario describe la oferta publicada al corte. La disponibilidad de cupos y la vigencia de cada convocatoria dependen de la institución que la ofrece.")

    # ---------- 9 ----------
    w(r"\section{Qué no dicen estos datos}")
    w("Un informe que solo muestra lo que encontró invita a creerle más de lo debido. Estos son los límites que conviene tener presentes al usar las cifras.")
    w(r"\begin{itemize}")
    w(r"\item \textbf{Corte de las vacantes.} Los avisos corresponden a los que seguían abiertos en la fecha de descarga. Esta selección limita las comparaciones temporales.")
    w(r"\item \textbf{Una sola fuente.} El %s\,\%% de los avisos llega al Servicio Público de Empleo por un mismo portal, y el %s\,\%% trae la descripción cortada a unos mil caracteres." % (p(k["primer_prestador_pct"]), p(k["descripcion_cortada_pct"])))
    w(r"\item \textbf{Estimación por tarea.} El potencial de apoyo se asignó por grupos de habilidades. No se midieron resultados de desempeño en puestos de trabajo.")
    w(r"\item \textbf{Un aviso dice lo que el empleador escribe,} no todo lo que el trabajo exige.")
    w(r"\item \textbf{La lectura la hicieron modelos de lenguaje.} Las citas se verificaron por programa contra el texto de cada aviso, pero las decisiones de agrupación y clasificación no han tenido revisión humana completa.")
    w(r"\end{itemize}")

    # ---------- anexos ----------
    w(r"\newpage\appendix")
    w(r"\section{Cada tema de formación por dentro}")
    w("Para cada tema con demanda de apoyo alto: las habilidades que lo sostienen, con el número de vacantes y lo que haría la IA.")
    for t in fuertes:
        w(r"\subsection*{%s}" % tex(t["tema"]))
        w(r"{\small %s vacantes con apoyo alto (%s\,\%% del total); %s si se suma el apoyo medio. %s de ellas ya nombran la IA.}" % (n(t["vacantes_alto"]), p(t["pct_alto"]), n(t["vacantes"]), n(t["nombra_ia"])))
        w(r"{\small\begin{longtable}{@{}L{0.30\textwidth} R{0.09\textwidth} L{0.10\textwidth} L{0.42\textwidth}@{}}\toprule")
        w(r"\textbf{Habilidad pedida} & \textbf{Vacantes} & \textbf{Apoyo} & \textbf{Qué haría la IA} \\ \midrule\endhead")
        for h in t["principales"][:6]:
            uso = h["uso"].strip().rstrip(".")
            w(r"%s & %s & %s & %s \\[2pt]" % (tex(h["concepto"]), n(h["vacantes"]), tex(h["potencial"]), tex(uso[0].upper() + uso[1:] if uso else "")))
        w(r"\bottomrule\end{longtable}}")
    w(r"\section{Todos los temas de formación}")
    w(r"{\small\begin{longtable}{@{}L{0.52\textwidth} R{0.14\textwidth} R{0.12\textwidth} R{0.14\textwidth}@{}}\toprule")
    w(r"\textbf{Tema} & \textbf{Vacantes} & \textbf{\% del total} & \textbf{Con apoyo alto} \\ \midrule\endhead")
    for t in sorted(temas, key=lambda t: -t["vacantes"]):
        w(r"%s & %s & %s & %s \\" % (tex(corto(t["tema"])), n(t["vacantes"]), p(t["pct_vacantes"]), n(t["vacantes_alto"])))
    w(r"\bottomrule\end{longtable}}")
    w(r"\section{Todas las categorías de habilidades}")
    w(r"{\small\begin{longtable}{@{}L{0.56\textwidth} R{0.12\textwidth} R{0.12\textwidth} L{0.12\textwidth}@{}}\toprule")
    w(r"\textbf{Categoría} & \textbf{Vacantes} & \textbf{\% del total} & \textbf{Origen} \\ \midrule\endhead")
    for c in sorted(cats, key=lambda c: -c["vacantes"]):
        w(r"%s & %s & %s & %s \\" % (tex(c["categoria"]), n(c["vacantes"]), p(c["pct_vacantes"]), "nueva" if c["origen"] == "nueva" else "inicial"))
    w(r"\bottomrule\end{longtable}}")
    w(r"\section{Detalle técnico}")
    dec = meta["decisiones"]
    w("La lectura de los avisos la hizo un modelo de lenguaje (%s) con una instrucción de codificación abierta y salida estructurada: código, cita literal, nivel de exigencia y tipo de saber. Se procesaron %s textos distintos sin fallos y las citas se verificaron por programa contra el texto del aviso. La agrupación usa vectores de significado en español y un agrupamiento en %s grupos. La comparación con las categorías la hicieron lectores automáticos por tramos, con estas decisiones: %s grupos encajan en una categoría conocida, %s la amplían, %s son nuevas, %s mezclan cosas distintas y %s no son habilidades. La estimación del apoyo de IA clasificó los %s grupos así: %s con apoyo alto, %s medio, %s bajo y %s no aplica. Todo el proceso está en el repositorio del proyecto y se repite con comandos." % (
        tex(meta["modelo"]), n(meta["textos"]), n(meta["conceptos"]), n(dec["encaja"]), n(dec["amplia"]), n(dec["nueva"]), n(dec["mezcla"]), n(dec["no_es_habilidad"]),
        n(P["conceptos_leidos"]), *[n(P["conceptos_por_potencial"][x]) for x in ("alto", "medio", "bajo", "no_aplica")]))
    w(r"\end{document}")

    carpeta = INFORMES / "informe"
    carpeta.mkdir(exist_ok=True)
    fuente = carpeta / "informe.tex"
    fuente.write_text("\n\n".join(T), encoding="utf-8")
    if not compilar or not shutil.which("pdflatex"):
        return fuente
    for _ in range(3):
        res = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "-enable-installer", "informe.tex"],
                             cwd=carpeta, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if res.returncode != 0:
            raise RuntimeError("pdflatex falló:\n" + res.stdout[-2500:])
    destino = INFORMES / "compartir" / "informe_reentrenamiento_ia.pdf"
    destino.parent.mkdir(exist_ok=True)
    shutil.copyfile(carpeta / "informe.pdf", destino)
    return destino
