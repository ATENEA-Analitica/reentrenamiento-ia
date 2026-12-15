# Agentes usados en la oferta y en la visión de futuro

Las definiciones están en `.claude/agents/`. Aquí queda a quién se llamó, con
qué encargo y qué dejó, para poder repetirlo.

## Primera pasada: la guía al pie de la letra (14 de diciembre de 2026)

Agente `buscador-rea`, una instancia por área. Cada recurso se abrió.

| Área | Archivo | Incluidos | Revisados |
|---|---|---|---|
| Ciencia y análisis de datos | `busquedas/1_datos.json` | 14 | 43 |
| Machine learning y modelado | `busquedas/2_aprendizaje_automatico.json` | 14 | 39 |
| Programación y sistemas | `busquedas/3_programacion.json` | 15 | 39 |
| Ciberseguridad y privacidad | `busquedas/4_seguridad.json` | 13 | 41 |
| IA aplicada al trabajo de oficina y a los oficios (ampliación en prueba) | `busquedas/5_ia_aplicada.json` | 14 | 57 |

Al unirlos quedan 68, porque dos recursos aparecieron en dos áreas.

## Segunda pasada: recorrido de catálogos (14 de diciembre de 2026)

Agente `catalogador-rea`, una instancia por catálogo. Cuenta curso por curso
y acepta la ficha del catálogo. La especificación está en
`catalogos/LEEME.md`.

| Catálogo | Archivo | Qué recorre | Incluidos | Con página propia leída |
|---|---|---|---|---|
| Microsoft Learn | `catalogos/microsoft_learn.json` | API pública del catálogo en español (4.654 entradas) | 118 | 118 |
| Coursera | `catalogos/coursera.json` | API del catálogo: 1.630 cursos con español como idioma principal | 99 | 99 |
| edX y plataformas universitarias hispanas | `catalogos/edx_y_mooc_hispanos.json` | edX por mapa del sitio; UPV[X], UNED Abierta y aprendeMX por su API; OCW de la Carlos III, UPM y Aprendo+ | 82 | 81 |
| Google y AWS | `catalogos/google_y_aws.json` | Google Skills, Google for Developers, Google Actívate, AWS Skill Builder (parcial) | 77 | 65 |
| Empresas de tecnología | `catalogos/empresas_de_tecnologia.json` | IBM SkillsBuild, Salesforce, Santander, Cisco, OpenAI, Hugging Face, HubSpot, SAP | 84 | 48 |
| Colombia | `catalogos/colombia.json` | SENA (Betowa), MinTIC, Academia Atenea, Sapiencia, Cámara de Comercio, SIC, universidades | 96 | 70 |
| América Latina | `catalogos/america_latina.json` | Fundación Carlos Slim, México, Perú, Argentina, Chile, Uruguay, CAF, Unesco | 71 | 21 |
| España | `catalogos/espana.json` | CATEDU, datos.gob.es, INTEF, INCIBE, Fundación Orange, AESIA | 52 | 45 |
| Plataformas abiertas | `catalogos/plataformas_abiertas.json` | Edutin, Código Facilito, freeCodeCamp, Programming Historian, The Carpentries, Khan Academy y otras | 72 | 65 |

Las cifras son las que quedan después de quitar repetidos entre catálogos. Con
la primera pasada suman 819 cursos: 455 enseñan IA y 364 son habilidades de
base sin IA.

Dos ajustes hechos al reunir los catálogos, anotados en cada archivo: los 37
cursos de Capacítate para el Empleo pasaron de `abierto` a `catalogo`, porque
se leyeron por la interfaz de datos del proveedor y no por la página del
curso; y a dos cursos de Talento Capital se les quitó un ancla que el agente
había añadido a la dirección para distinguirlos.

No se pudieron recorrer: Fundae Digitalízate, los cursos del BID, MiríadaX,
Khan Academy, Kaggle, Sofía Plus y Conecta Empleo de Fundación Telefónica.
AWS Skill Builder y HubSpot Academy quedaron a medias. El detalle, con la
dirección exacta, está en la clave `no_se_pudo_recorrer` de cada archivo.

## Validación de direcciones (14 de diciembre de 2026)

No la hace un agente: `reia validar` vuelve a pedir la dirección de cada
curso, una vez y sin iniciar sesión, y guarda el resultado en
`validacion.json`. De 819 registros, 763 responden, 54 redirigen (casi todos
al inicio de sesión del proveedor), uno bloquea la consulta automática y uno
no respondió. En 97 la página responde con un título genérico y pide revisión
con navegador.

El detalle de cada catálogo queda en `informes/datos/oferta.json` (bloque
`catalogos`) después de correr `reia oferta`. El conjunto de datos y su
diccionario están en `cursos.csv` y `DICCIONARIO.md`.

## Visión de futuro

Agente `extractor-prospectiva`, una instancia sobre
`ref/WEF_Future_of_Jobs_Report_2027.pdf`. Sus cifras se pasaron a
`conf/prospectiva.yaml` y `conf/marco_wef.yaml`, cada una con su página.

## Lectura de las vacantes

Los agentes de la codificación (`codificador-abierto`, `codificador-axial`,
`lector-de-conceptos`, `lector-ia`) están documentados en
`docs/metodo_cualitativo.md`.

## Límites comunes

Los agentes son modelos de lenguaje. Verifican direcciones y citas, pero su
clasificación (tema, nivel, calidad) es una lectura que no ha tenido revisión
del equipo pedagógico. Las páginas que no pudieron abrir quedan anotadas para
revisión manual.
