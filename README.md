# Reentrenamiento IA

Identificación de necesidades de formación para reentrenamiento en inteligencia
artificial. El proyecto estudia las vacantes del Servicio Público de Empleo y
los informes disponibles para orientar a Academia Atenea sobre qué cursos se
alinean mejor con la demanda laboral de Bogotá y Cundinamarca.

## Tres lecturas, en este orden

| Lectura | Qué hace | Dónde |
|---|---|---|
| 1. Descriptiva | Describe las vacantes tal como vienen, empezando por las fechas | `reia descriptivo`, tablero |
| 2. Cualitativa | Agentes lectores codifican avisos sin categorías previas (teoría fundamentada) para ver qué habilidades emergen | [docs/metodo_cualitativo.md](docs/metodo_cualitativo.md), `cualitativo/` |
| 3. Contraste | Solo al final, lo que emergió se compara con los informes y con las temáticas del borrador | [docs/informes.md](docs/informes.md), `reia clasificar`, `reia resumen`, `reia alinear` |

El orden importa: los informes no entran en la codificación, para que no
decidan de antemano lo que se va a encontrar.

Sobre esas tres lecturas se montan dos piezas más:

| Pieza | Qué hace | Dónde |
|---|---|---|
| Visión de futuro | Cruza las vacantes de hoy con el Future of Jobs Report 2027: qué cargos se espera que crezcan o se reduzcan a 2032 y qué habilidades van en aumento | `reia prospectiva`, [conf/prospectiva.yaml](conf/prospectiva.yaml), [conf/marco_wef.yaml](conf/marco_wef.yaml) |
| Oferta | Aplica la guía de búsqueda de recursos educativos abiertos de Academia Atenea y pone cada recurso al lado de la demanda | `reia oferta`, [docs/guia_rea.md](docs/guia_rea.md), [oferta/rea/](oferta/rea/) |

La visión de futuro es un contraste, no un pronóstico: la expectativa viene de
una encuesta a grandes empleadores. La oferta incluye la
matriz de cursos de Academia Atenea, marcada en todos los archivos.

El resultado se lee en [informes/tablero.html](informes/tablero.html), que se
abre con doble clic y no necesita conexión.

### El conjunto de datos de cursos

`oferta/rea/cursos.csv` (y `cursos.json`) tiene un registro por curso: 1.552,
de los que 652 enseñan IA. Los 314 de Academia Atenea llevan el campo
`academia_atenea`, y los 125 que escogió Academia están marcados como
«selección TIC». Los demás vienen de las dos pasadas de búsqueda. Su ficha y su
diccionario de campos están en [oferta/rea/DICCIONARIO.md](oferta/rea/DICCIONARIO.md)
y en `cursos_metadatos.json`: cada campo con su tipo, de dónde sale, sus
valores permitidos y qué porcentaje tiene dato. Los que enseñan IA y los de
habilidades de base sin IA van además en dos archivos separados con las once
columnas de la guía. Qué agentes hicieron cada búsqueda está en
[oferta/rea/AGENTES.md](oferta/rea/AGENTES.md).

## Cómo corre

```bash
pip install -e .[dev]

reia insumos      # extrae los adjuntos de los correos a ref/
reia vacantes     # une y depura las descargas del SPE
reia descriptivo  # análisis descriptivo con lectura de fechas

reia muestrear    # saca lotes de 25 avisos para la codificación abierta
                  # (un agente codificador-abierto por lote)
reia axial        # reúne los códigos para el agente codificador-axial
reia cualitativo  # categorías, saturación y libro de códigos

reia extraer               # extracción masiva con un modelo local (Ollama); se reanuda sola
reia lotes enviar --limite 200   # extracción con Claude Haiku 5.5 por lotes (cuesta dinero)
reia lotes estado          # cómo van los lotes enviados
reia lotes recoger         # baja resultados y calcula el costo real
reia conceptos             # agrupa los códigos en conceptos (vectores locales con Ollama)
reia integrar              # une conceptos y decisiones de los agentes lectores; escribe data/salida/habilidades.json

reia clasificar   # contraste: herramientas y temáticas del borrador por palabras clave
reia resumen      # contraste: tablas de demanda por temática
reia alinear      # contraste: puntúa un catálogo de cursos
reia revisar      # comparación de vuelta: separa lo que una categoría absorbió y arma los temas
reia prospectiva  # visión de futuro: vacantes frente al Future of Jobs Report 2027
reia oferta       # une las dos pasadas de búsqueda, separa los que no enseñan IA y escribe el conjunto de datos
reia academia     # lee la matriz de cursos de Academia Atenea y la funde con el resto
reia etiquetar    # asigna a cada curso los temas que surgieron de los avisos
reia validar      # vuelve a pedir la dirección de cada curso y anota si responde
reia verificar    # comprueba los datos publicados y el CSV de recursos
reia tablero      # arma informes/tablero.html
reia informe      # escribe el informe en LaTeX y lo compila a PDF

python -m pytest  # pruebas sobre vacantes sintéticas
```

En cada push, la integración continua ([.github/workflows/ci.yml](.github/workflows/ci.yml))
corre las pruebas en Python 3.10 y 3.12, verifica los datos publicados y
comprueba que el tablero y el informe se arman desde `informes/datos/`. Los
pasos que necesitan las vacantes (`data/`, que no se versiona) solo corren en
local.

Es pandas puro, sin base de datos, para que pueda llevarse a Databricks sin
reescribirlo.

## Sobre las fechas

La descarga trae solo las vacantes vigentes el día del corte (10 de diciembre
de 2026) y nueve de cada diez duran 60 días. La ventana real va del 12 de
octubre al 8 de diciembre de 2026. Es el inventario abierto ese día, no una
serie histórica: sirve para describir la demanda del momento, no tendencias.
Las opciones para tener historia están en
[docs/fuentes_bogota.md](docs/fuentes_bogota.md).

## Insumos

Ningún insumo se versiona. Se copian a `data/entrada/` y el proceso los lee de
ahí. El detalle de cada uno está en [docs/insumos.md](docs/insumos.md).

| Carpeta | Contenido |
|---|---|
| `data/entrada/vacantes/` | Descargas `BUE-*.csv` del buscador de empleo del SPE |
| `data/entrada/correos/` | Correos `.eml` con los informes y documentos de trabajo |
| `data/entrada/cursos/` | Catálogo de cursos a evaluar (pendiente de recibir) |

## Método del contraste por palabras clave

Las herramientas de [conf/herramientas.yaml](conf/herramientas.yaml) se buscan
en título, cargo y descripción. Cada vacante se asigna por su oficio a las
temáticas de [conf/tematicas.yaml](conf/tematicas.yaml), que vienen del
borrador del Programa Talento Capital Formación del 5 de diciembre de 2026 y
son candidatas en revisión. El puntaje de alineación de cursos (mitad por
temáticas, mitad por herramientas) es una primera versión por validar. Esta
lectura es deductiva: mide lo que ya se decidió buscar.

## Límites conocidos

| Límite | Efecto |
|---|---|
| La descripción llega cortada a unos 1.000 caracteres | Se subestiman las herramientas que se nombran al final del aviso |
| Las descargas cubren sobre todo octubre a diciembre de 2026 | Es una foto de las vacantes vigentes, no una serie anual |
| La clasificación es por palabras clave | Hay algunos falsos positivos (por ejemplo, empresas con «IA» en el nombre) y cerca de la mitad de las ofertas no cae en ninguna temática |
| Los puestos dependen de lo que declara el prestador | Avisos masivos de 100 o más puestos pesan mucho en call center y ventas |

## Estructura

```
.claude/agents/        definición de los agentes codificadores
conf/                  herramientas, temáticas del borrador, marco WEF (solo contraste)
cualitativo/           lotes, codificación abierta y axial, libro de códigos
docs/                  insumos, método cualitativo, informes, fuentes para Bogotá
informes/              tablero.html, plantilla, datos y biblioteca de gráficos
src/reentrenamiento_ia/
  vacantes.py          lectura y depuración
  descriptivo.py       lectura descriptiva y de fechas
  cualitativo.py       muestreo, reunión de códigos, saturación
  clasificar.py, resumen.py, cursos.py    contraste por palabras clave
  tablero.py, cli.py   tablero y comando reia
tests/                 pruebas con datos sintéticos
data/, ref/            insumos, intermedios y salidas (no versionados)
```
