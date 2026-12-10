# Reentrenamiento IA

Identificación de necesidades de formación para reentrenamiento en inteligencia
artificial. El proyecto estudia las vacantes del Servicio Público de Empleo y
los informes disponibles para orientar a Academia Atenea sobre qué cursos se
alinean mejor con la demanda laboral de Bogotá y Cundinamarca.

## Qué responde

| Pregunta | Tabla de salida |
|---|---|
| ¿Cuánta demanda hay detrás de cada temática candidata? | `demanda_por_tematica.csv` |
| ¿Qué herramientas piden las vacantes? | `herramientas.csv` |
| ¿Qué herramientas pide cada oficio? | `herramientas_por_tematica.csv` |
| ¿Qué vacantes ya mencionan IA? | `vacantes_que_mencionan_ia.csv` |
| ¿Cómo son las vacantes (nivel, salario, sector)? | `perfil_vacantes.csv` |
| ¿Qué cargos quedan por fuera de las temáticas? | `cargos_frecuentes.csv` |
| ¿Qué cursos del catálogo responden mejor a esa demanda? | `cursos_alineados.csv` |

Todas las tablas traen dos medidas: **ofertas** (vacantes publicadas, una por
código) y **puestos** (suma de los puestos que ofrece cada vacante).

## Cómo corre

```bash
pip install -e .[dev]

reia insumos      # extrae los adjuntos de los correos a ref/
reia vacantes     # une y depura las descargas del SPE
reia clasificar   # marca herramientas y temáticas en cada vacante
reia resumen      # escribe las tablas de demanda en data/salida/
reia alinear      # puntúa el catálogo de cursos contra la demanda
reia todo         # la cadena completa

python -m pytest  # pruebas sobre vacantes sintéticas
```

La cadena completa tarda cerca de un minuto con 113 mil filas. Es pandas puro,
sin base de datos, para que pueda llevarse a Databricks sin reescribirla.

## Insumos

Ningún insumo se versiona. Se copian a `data/entrada/` y el proceso los lee de
ahí. El detalle de cada uno está en [docs/insumos.md](docs/insumos.md).

| Carpeta | Contenido |
|---|---|
| `data/entrada/vacantes/` | Descargas `BUE-*.csv` del buscador de empleo del SPE |
| `data/entrada/correos/` | Correos `.eml` con los informes y documentos de trabajo |
| `data/entrada/cursos/` | Catálogo de cursos a evaluar (pendiente de recibir) |

## Método

1. **Depurar.** Las descargas repiten filas; se deja una por `CODIGO_VACANTE`.
2. **Herramientas.** Se buscan en título, cargo y descripción con los patrones
   de [conf/herramientas.yaml](conf/herramientas.yaml): ofimática, gestión
   empresarial, datos, desarrollo, inteligencia artificial y ciberseguridad.
3. **Temáticas.** Cada vacante se asigna por su oficio (título y cargo) a las
   temáticas de [conf/tematicas.yaml](conf/tematicas.yaml). Una vacante puede
   contar en varias. La temática 1, alfabetización en IA, es transversal y se
   mide por las vacantes que mencionan IA.
4. **Alinear.** Cada curso del catálogo recibe un puntaje de 0 a 100: la mitad
   por las temáticas que trata, según su peso en los puestos ofrecidos, y la
   otra mitad por las herramientas que enseña, según su peso en las ofertas.

Las ocho temáticas vienen del borrador del Programa Talento Capital Formación
del 5 de diciembre de 2026. Son candidatas en revisión, no una decisión: si el
borrador cambia, se ajusta el archivo de configuración y se vuelve a correr.
El puntaje de alineación también es una primera versión por validar.

## Límites conocidos

| Límite | Efecto |
|---|---|
| La descripción llega cortada a unos 1.000 caracteres | Se subestiman las herramientas que se nombran al final del aviso |
| Las descargas cubren sobre todo octubre a diciembre de 2026 | Es una foto de las vacantes vigentes, no una serie anual |
| La clasificación es por palabras clave | Hay algunos falsos positivos (por ejemplo, empresas con «IA» en el nombre) y cerca de la mitad de las ofertas no cae en ninguna temática |
| Los puestos dependen de lo que declara el prestador | Avisos masivos de 100 o más puestos pesan mucho en call center y ventas |

## Estructura

```
conf/                  temáticas, herramientas y plantilla del catálogo
src/reentrenamiento_ia/
  correos.py           adjuntos de los .eml
  vacantes.py          lectura y depuración
  clasificar.py        herramientas y temáticas por vacante
  resumen.py           tablas de demanda
  cursos.py            alineación del catálogo
  cli.py               comando reia
tests/                 pruebas con datos sintéticos
data/, ref/            insumos, intermedios y salidas (no versionados)
```
