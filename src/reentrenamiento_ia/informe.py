"""Informe en LaTeX: el mismo contenido del tablero, escrito como documento.

Lee los JSON de informes/datos/, escribe informes/informe/informe.tex y, si
hay pdflatex, lo compila y deja el PDF en informes/compartir/.
Las cifras salen de los datos; la prosa está aquí.
"""
from __future__ import annotations

import json
import shutil
import subprocess

from . import descriptivo

INFORMES = descriptivo.INFORMES
MESES = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
AZUL, NARANJA = "atazul", "atnaranja"


def _datos() -> dict:
    d = {}
    for b, archivo in (("descriptivo", "descriptivo"), ("ia", "ia"), ("masivo", "masivo"),
                       ("prospectiva", "prospectiva"), ("potencial", "potencial_ia")):
        d[b] = json.loads((INFORMES / "datos" / f"{archivo}.json").read_text(encoding="utf-8"))
    return d


def tex(s) -> str:
    s = str(s if s is not None else "")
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


def calor(filas, columnas_, valores, ancho_fila="0.44\\textwidth") -> str:
    """Tabla de calor: valores en porcentaje, el color crece con el valor."""
    out = [r"{\footnotesize\setlength{\tabcolsep}{3pt}\begin{tabular}{@{}L{%s}%s@{}}\toprule" % (ancho_fila, "c" * len(columnas_)),
           " & " + " & ".join(r"\parbox[b]{1.5cm}{\centering %s}" % tex(c) for c in columnas_) + r" \\ \midrule"]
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
{\small\color{atgris}AGENCIA ATENEA \quad·\quad REENTRENAMIENTO EN IA \quad·\quad PRUEBA DE CONCEPTO}\par\vspace{1.6cm}
{\raggedright\fontsize{27}{33}\selectfont\bfseries\color{atoscuro}Qué formación en inteligencia artificial pide el mercado laboral de Bogotá y Cundinamarca\par}
\vspace{0.9cm}
{\Large Lectura de %s vacantes del Servicio Público de Empleo para orientar la oferta de Academia Atenea\par}
\vspace{0.9cm}{\large SAIGC\par}\vspace{1.4cm}
\cifra{%s}{avisos leídos, uno por uno}\hfill\cifra{%s\,\%%}{nombran la inteligencia artificial}\hfill\cifra{%s\,\%%}{piden una habilidad que la IA ya mejora}
\vfill
{\small \textbf{Datos a corte del %s}\\ Fuente: Servicio Público de Empleo. Universo: todas las vacantes vigentes para Bogotá y Cundinamarca en esa fecha\\ Documento de trabajo, versión preliminar. Bogotá, %s}\par\vspace{0.4cm}
{\color{atoscuro}\rule{\textwidth}{1pt}}
\end{titlepage}
""" % (n(k["ofertas"]), n(k["ofertas"]), p(r["nombra_ia"]["pct_vacantes"]), p(r["alto"]["pct_vacantes"]), corte, "11 de diciembre de 2026"))

    # ---------- resumen ----------
    w(r"\section*{Resumen}")
    w(r"\recuadro{\textbf{La tesis.} El mercado laboral de Bogotá y Cundinamarca casi no pide «inteligencia artificial», y de ahí suele concluirse que no hay demanda de formación en IA. Este informe sostiene que esa conclusión es equivocada. La demanda existe, pero no está en la palabra: está en las tareas. Tres de cada diez vacantes piden reportes, hojas de cálculo, redacción o respuestas a clientes, que son justo las tareas que hoy se hacen mejor con IA. La formación que tiene mercado no es la que enseña IA en abstracto, sino la que enseña a hacer esas tareas con IA.}")
    w(r"\begin{itemize}")
    w(r"\item \textbf{Fuente y universo.} Vacantes registradas en el Servicio Público de Empleo y vigentes a corte del %s para Bogotá (%s) y Cundinamarca (%s). Se analizó el universo completo, no una muestra." % (corte, n(k["ofertas_bogota"]), n(k["ofertas"] - k["ofertas_bogota"])))
    w(r"\item \textbf{Qué se hizo.} Se leyeron las %s vacantes con una sola pregunta abierta, sin lista previa de habilidades. El resultado son %s habilidades anotadas, cada una atada a la frase del aviso que la respalda." % (n(k["ofertas"]), n(meta["codigos"])))
    w(r"\item \textbf{La demanda explícita es pequeña.} Solo %s vacantes (%s\,\%%) nombran la inteligencia artificial. Y cuando la nombran, la piden como herramienta de trabajo, no como especialidad." % (n(r["nombra_ia"]["vacantes"]), p(r["nombra_ia"]["pct_vacantes"])))
    w(r"\item \textbf{La demanda que no la nombra es grande.} %s vacantes (%s\,\%%) piden al menos una habilidad en la que la IA de uso general hace hoy buena parte del trabajo. Por cada aviso que dice «IA» hay %s que piden una tarea que la IA ya hace bien." % (n(r["alto"]["vacantes"]), p(r["alto"]["pct_vacantes"]), n(r["razon"])))
    w(r"\item \textbf{Los temas con más mercado.} %s." % "; ".join("%s (%s\\,\\%%)" % (tex(corto(t["tema"])).lower() if i else tex(corto(t["tema"])), p(t["pct_alto"])) for i, t in enumerate(fuertes[:5])))
    w(r"\item \textbf{La brecha por nivel de estudios.} Piden una de estas habilidades el %s\,\%% de las vacantes para universitarios y el %s\,\%% de las de técnicos y tecnólogos, frente al %s\,\%% de las de educación media." % (p(niv["universitario"]["pct_alto"]), p(niv["técnico o tecnólogo"]["pct_alto"]), p(niv["media"]["pct_alto"])))
    w(r"\item \textbf{Lo que falta.} Este informe responde la mitad de la pregunta. Dice qué pide el mercado; no dice si los cursos actuales lo cubren. Esa segunda tarea necesita información de la oferta que todavía no se tiene.")
    w(r"\end{itemize}")
    w(r"\textit{Dos advertencias. Lo que la IA puede mejorar es una estimación de lectura, no una medición. Y las lecturas para la oferta que aparecen al final son propuestas para discutir, no decisiones.}")
    w(r"\newpage\tableofcontents\newpage")

    # ---------- 1 ----------
    w(r"\section{La pregunta y el alcance}")
    w("Academia Atenea quiere orientar su oferta de formación en inteligencia artificial según lo que pide el mercado laboral de Bogotá y la región. La forma habitual de responder es contar cuántos avisos de empleo mencionan la IA. El problema de ese conteo no es que esté mal hecho, sino que responde otra pregunta: mide cuántos empleadores ya saben nombrar lo que necesitan, no cuántos lo necesitan.")
    w("Este informe parte de una pregunta distinta y más útil para quien diseña cursos: de todo lo que los empleadores piden hoy, qué se puede hacer mejor con IA, quién lo necesita y en qué temas de formación se agrupa.")
    w("El trabajo completo tiene dos tareas. Este documento avanza en la primera y deja planteada la segunda.")
    w(r"""\begin{center}\begin{tabularx}{\textwidth}{@{}L{0.47\textwidth}X@{}}
\toprule
\textbf{Tarea 1. Levantar la información de afuera} & \textbf{Tarea 2. Entender los cursos} \\
\midrule
Qué pide el mercado laboral y hacia dónde va. & Qué enseña hoy la oferta y cuánto de esa demanda cubre. \\[3pt]
\textit{Estado: avanzada en esta prueba de concepto.} & \textit{Estado: por hacer; aún no hay datos de la oferta.} \\[3pt]
Vacantes del Servicio Público de Empleo leídas completas, informes de prospectiva resumidos y comparación con otras mediciones del país. & Reunir el catálogo de cursos y sus contenidos, leerlos con la misma pregunta que los avisos y cruzar oferta con demanda. \\
\bottomrule
\end{tabularx}\end{center}""")
    w("La primera tarea se apoya en una sola fuente, leída completa: las %s vacantes vigentes al %s, que ofrecen %s puestos. La sección siguiente la describe." % (n(k["ofertas"]), corte, n(k["puestos"])))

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
    w("Decir que hay demanda no basta para diseñar un curso; hay que saber de qué. Las habilidades con apoyo de IA se agruparon en doce temas de formación. La figura muestra, para cada tema, el porcentaje de vacantes que piden al menos una de sus habilidades.")
    w(fig(barras([corto(t["tema"]) for t in temas], [("Con apoyo alto", AZUL, [t["pct_alto"] for t in temas]), ("Con apoyo alto o medio", NARANJA, [t["pct_vacantes"] for t in temas])]),
          "Temas de formación según el porcentaje de vacantes que piden al menos una habilidad del tema."))
    w("Los doce temas no pesan igual. Seis concentran la demanda con apoyo alto, y la tabla resume quién los necesita.")
    w(r"\begin{center}\small\begin{tabularx}{\textwidth}{@{}L{0.30\textwidth} R{0.10\textwidth} R{0.10\textwidth} X@{}}\toprule")
    w(r"\textbf{Tema de formación} & \textbf{Vacantes} & \textbf{\% del total} & \textbf{Quién lo pide} \\ \midrule")
    for t in fuertes:
        nv = " y ".join(x[0] for x in sorted(t["nivel"].items(), key=lambda x: -x[1])[:2])
        cargos = ", ".join(c["cargo"].lower() for c in t["cargos"][:3])
        w(r"%s & %s & %s & Nivel %s. Cargos: %s. \\[2pt]" % (tex(corto(t["tema"])), n(t["vacantes_alto"]), p(t["pct_alto"]), tex(nv), tex(cargos)))
    w(r"\bottomrule\end{tabularx}\end{center}")
    resto = [t for t in temas if t["pct_alto"] < 2]
    w("Los otros seis (%s) muestran el caso contrario: muchas vacantes con apoyo medio y muy pocas con apoyo alto. Allí la IA ayuda a preparar o consultar, pero el núcleo del trabajo es presencial o de responsabilidad propia. No son un mercado para cursos aparte; son, a lo sumo, módulos dentro de otra formación." % tex(", ".join(corto(t["tema"]).lower() for t in resto)))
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
    nuevas = [c for c in sorted(cats, key=lambda c: -c["pct_vacantes"]) if c["origen"] == "nueva"]
    w(fig(barras([c["categoria"] for c in nuevas], [("", NARANJA, [c["pct_vacantes"] for c in nuevas])], ancho="0.52\\textwidth", texto="8.2cm"),
          "Categorías que no estaban en la lectura inicial y aparecieron al leer todos los avisos."))
    ex = [("Requisito", AZUL, "requisito"), ("Deseable", "atambar", "deseable"), ("Implícita en las tareas", VERDE, "implicita_en_tareas"), ("Se forma en el cargo", "atrosa", "se_forma_en_el_cargo")]
    t20 = top[:20]
    w(fig(apiladas([c["categoria"] for c in t20], [(nom, col, [100 * c["exigencia"].get(key, 0) for c in t20]) for nom, col, key in ex]),
          "Cómo pide el empleador cada habilidad: lo que pone como requisito, lo que da por supuesto en las tareas y lo que ofrece formar."))
    w(r"\begin{table}[H]\centering")
    w(calor([c["categoria"] for c in t20], [x[0].upper() + x[1:] for x in orden_niv], [[c["por_nivel"].get(g, 0) for g in orden_niv] for c in t20]))
    w(r"\caption{Porcentaje de las vacantes de cada nivel de estudios en que aparece cada categoría.}\end{table}")
    w("Lo primero que piden los avisos no son habilidades, sino condiciones: experiencia previa, títulos y disponibilidad. Después vienen atender al cliente, vender y mover mercancía. El uso de programas informáticos aparece en una de cada cinco vacantes, y es la puerta por la que entra buena parte de la demanda con apoyo de IA. El anexo B trae la lista completa.")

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
    w("De los resultados se desprenden las siguientes lecturas. Se proponen como punto de partida para la discusión, no como decisiones: la decisión sobre la oferta necesita la segunda tarea.")
    w(r"\begin{enumerate}" + "".join(r"\item %s" % tex(t) for t in P.get("lectura", [])) + r"\end{enumerate}")

    # ---------- 8 ----------
    w(r"\section{Lo que sigue: saber si los cursos cubren esta demanda}")
    w("Hasta aquí se levantó la información de afuera. Con ella se puede decir qué pide el mercado, pero no si Academia Atenea ya lo ofrece. Para eso hay que mirar hacia adentro: qué enseñan hoy los cursos y cuánto de esta demanda atienden. De eso todavía no hay datos, y sin ellos cualquier afirmación sobre brechas sería una suposición.")
    w(r"\textbf{Qué información se necesita, por cada curso de la oferta:}")
    w(r"\begin{itemize}\item nombre, contenidos y resultados de aprendizaje;\item a quién va dirigido y qué nivel de estudios supone;\item duración y modalidad;\item cupos, inscritos y personas que terminan;\item quién lo dicta y desde cuándo.\end{itemize}")
    w(r"\textbf{Qué se haría con ella:} leer cada curso con la misma pregunta abierta (¿qué enseña a hacer?), ponerlo al lado de los temas de demanda, y marcar qué demanda tiene curso, cuál no, y qué cursos no tienen demanda visible. También ver si el nivel del curso coincide con el nivel de quienes piden la habilidad.")
    w("El resultado tendría esta forma. La mitad de la tabla ya existe; la otra mitad es la segunda tarea.")
    w(r"\begin{center}\small\begin{tabularx}{\textwidth}{@{}L{0.33\textwidth} R{0.13\textwidth} X L{0.14\textwidth} L{0.12\textwidth}@{}}\toprule")
    w(r"\textbf{Tema de formación} & \textbf{Vacantes que lo piden} & \textbf{Quién lo necesita} & \textbf{Cursos que lo cubren} & \textbf{Brecha} \\ \midrule")
    for t in fuertes:
        nv = " y ".join(x[0] for x in sorted(t["nivel"].items(), key=lambda x: -x[1])[:2])
        w(r"%s & %s\,\%% & %s & \textit{\color{atgris}por levantar} & \textit{\color{atgris}por calcular} \\[2pt]" % (tex(corto(t["tema"])), p(t["pct_alto"]), tex(nv)))
    w(r"\bottomrule\end{tabularx}\end{center}")
    w(r"\textbf{Preguntas que esta segunda tarea permitiría responder:}")
    w(r"\begin{itemize}\item ¿Qué parte de la demanda de habilidades con apoyo de IA ya tiene un curso que la atienda?\item ¿Qué temas con demanda grande no tienen ningún curso?\item ¿Hay cursos de IA pensados para universitarios cuando una parte grande de la demanda es de técnicos, tecnólogos y educación media?\item ¿Conviene crear cursos nuevos o agregar un módulo de IA a cursos que ya existen, como los de Excel, contabilidad o servicio al cliente?\item ¿Qué cursos enseñan IA en abstracto, sin conectarla con una tarea que el mercado pida?\end{itemize}")

    # ---------- 9 ----------
    w(r"\section{Qué no dicen estos datos}")
    w("Un informe que solo muestra lo que encontró invita a creerle más de lo debido. Estos son los límites que conviene tener presentes al usar las cifras.")
    w(r"\begin{itemize}")
    w(r"\item \textbf{Es una foto, no una película.} Son las vacantes abiertas en dos meses; no muestran tendencias ni estacionalidad.")
    w(r"\item \textbf{Una sola fuente.} El %s\,\%% de los avisos llega al Servicio Público de Empleo por un mismo portal, y el %s\,\%% trae la descripción cortada a unos mil caracteres." % (p(k["primer_prestador_pct"]), p(k["descripcion_cortada_pct"])))
    w(r"\item \textbf{Lo que la IA puede mejorar es una estimación,} hecha grupo por grupo de habilidades. Falta que la revise alguien que conozca los oficios.")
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
