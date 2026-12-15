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

Las cifras son las que quedaron después de quitar repetidos entre catálogos.
Con la primera pasada sumaban 819 cursos, 455 de ellos con IA.

Dos ajustes hechos al reunir los catálogos, anotados en cada archivo: los 37
cursos de Capacítate para el Empleo pasaron de `abierto` a `catalogo`, porque
se leyeron por la interfaz de datos del proveedor y no por la página del
curso; y a dos cursos de Talento Capital se les quitó un ancla que el agente
había añadido a la dirección para distinguirlos.

Lo que no se pudo recorrer en esta pasada se retomó en la tanda siguiente. El
detalle, con la dirección exacta, está en la clave `no_se_pudo_recorrer` de
cada archivo.

## Catálogos que habían faltado (14 de diciembre de 2026)

Agente `catalogador-rea`, una instancia por grupo. Esta vez con un navegador
sin ventana para los sitios que se arman con JavaScript, y con la orden de no
iniciar sesión ni saltar controles contra robots.

| Catálogo | Archivo | Qué recorre | Incluidos | Enseñan IA |
|---|---|---|---|---|
| España, segunda tanda | `catalogos/espana_2.json` | Fundae Digitalízate (1.491 recursos) e INTEF | 191 | 62 |
| Colombia, segunda tanda | `catalogos/colombia_2.json` | Resto del SENA, tarjetas públicas de Academia Atenea, Cámara de Comercio, UNAD, Colombia Aprende, CiberPaz, DANE | 152 | 20 |
| Empresas de tecnología, segunda tanda | `catalogos/empresas_de_tecnologia_2.json` | AWS Skill Builder, HubSpot Academy completo, Salesforce, Cisco | 105 | 73 |
| Plataformas abiertas, segunda tanda | `catalogos/plataformas_abiertas_2.json` | Edutin, edX con filtro de idioma, freeCodeCamp, Khan Academy, Saturdays.AI | 55 | 42 |
| Organismos regionales | `catalogos/organismos_regionales.json` | BID en edX, CAF, CLAD, OEA, Agesic, UIT, Unesco | 21 | 4 |

Con esto el conjunto llega a 1.339 cursos: 653 enseñan IA y 686 son
habilidades de base sin IA.

Correcciones a registros anteriores que salieron de esta tanda, anotadas en
cada archivo: se retiraron dos cursos de Saturdays.AI que pasaron a privados y
dos de Cisco que no tienen versión en español; nueve direcciones de AWS
pasaron a la versión en español de Latinoamérica; se actualizó la dirección de
un curso de HubSpot; se vació el campo de horas de 27 cursos de Edutin, cuya
cifra declarada no cuadra con el esfuerzo que estima la ficha; y un curso de
Tableau en edX quedó con calidad C porque hoy figura archivado.

Siguen sin recorrerse: el portal de oportunidades de Bogotá TIC (su
`robots.txt` prohíbe la interfaz de datos y el cortafuegos bloqueó el
navegador), los cursos propios del BID (el sitio respondió «no disponible»),
CAF y Acelera pyme (control contra robots), Sofía Plus (certificado revocado)
y datos.gob.es más allá de lo ya tomado. MiríadaX no resuelve y Conecta Empleo
de Fundación Telefónica fue retirado.

La tanda de España clasificó con reglas sobre el título y no curso por curso:
es la que más necesita revisión.

## Validación de direcciones (14 de diciembre de 2026)

No la hace un agente: `reia validar` vuelve a pedir la dirección de cada
curso, una vez y sin iniciar sesión, y guarda el resultado en
`validacion.json`. De 1.339 registros, 1.182 responden, 150 redirigen (casi
todos al inicio de sesión del proveedor), uno bloquea la consulta automática
y seis no respondieron. En 242 la página responde con un título genérico y
pide revisión con navegador.

## Pertinencia: lo que enseñan los cursos frente a lo que piden los avisos (15 de diciembre de 2026)

La extracción de habilidades y la decisión de parejas no las hacen agentes: las
hace Claude Haiku 5.5 llamado por el programa (`reia pertinencia`), con las
instrucciones que están en `src/reentrenamiento_ia/pertinencia.py` (`ENSENA`,
`DECIDE` y `PUREZA`). Los agentes revisan su trabajo. Todos reciben la orden de
no abrir más archivos que los suyos y de no lanzar otros agentes.

### Primera ronda: encontró que la decisión de parejas no servía

| Agente | Encargo | Resultado |
|---|---|---|
| `validador-de-parejas`, instancia 1 | Juzgar a ciegas 200 parejas, de la 1 a la 200 | 52 iguales, 72 en parte, 76 sin relación |
| `validador-de-parejas`, instancia 2 | Las mismas 200, de la 200 a la 1 | 54 iguales, 78 en parte, 68 sin relación |
| `arbitro-de-parejas` | Resolver los 16 desacuerdos, con los motivos barajados | 1 igual, 7 en parte, 8 sin relación |
| `auditor-de-extraccion`, revisión A | Comparar 228 habilidades de 30 cursos con el texto de cada curso | 211 correctas, 17 exageradas, ninguna ajena; 23 omitidas |
| `auditor-de-extraccion`, revisión B | Decir si 200 códigos de los avisos pertenecen a su concepto | 170 sí, 30 no |

Los dos validadores coincidieron en el 92 % de las parejas; con el modelo,
solo en el 63 %. Se cambió la instrucción: una habilidad por llamada, con la cita
a la vista y el motivo antes del grado. Sobre esas mismas 200 parejas el acuerdo
subió a 76 %. Los porcentajes de la primera corrida se descartaron.

### Segunda ronda: 200 parejas nuevas, sobre el cruce corregido

| Agente | Encargo | Resultado |
|---|---|---|
| `validador-de-parejas`, instancia 1 | Juzgar a ciegas las 200, de la 1 a la 200 | 55 iguales, 77 en parte, 68 sin relación |
| `validador-de-parejas`, instancia 2 | Las mismas, de la 200 a la 1 | 41 iguales, 81 en parte, 78 sin relación |
| `arbitro-de-parejas` | Resolver los 26 desacuerdos | 4 iguales, 13 en parte, 9 sin relación |

Los validadores coincidieron en el 87 % y el modelo con su decisión final en el
71,5 %, sin errores graves (ningún 0 por 1 ni al revés). Se equivoca más por
encima (44) que por debajo (13). `reia medir` calcula cuánto mueve eso los
puntajes: están entre 2 y 6 puntos altos, con un margen de 5 a 7, y el orden de
los cursos casi no cambia. Los datos están en
`informes/datos/pertinencia_confianza.json`.

Pendiente que dejó el árbitro: aclarar en la instrucción que, si cambia la
acción, el grado es 0 aunque el objeto sea el mismo. De esta ronda salió también
quitar de la comparación los 37 grupos de la demanda marcados como mezcla.

### Tercera ronda: 200 parejas nuevas, solo de la matriz de Academia

| Agente | Encargo | Resultado |
|---|---|---|
| `validador-de-parejas`, instancia 1 | Juzgar a ciegas las 200, de la 1 a la 200 | 51 iguales, 54 en parte, 95 sin relación |
| `validador-de-parejas`, instancia 2 | Las mismas, de la 200 a la 1 | 40 iguales, 61 en parte, 99 sin relación |
| `arbitro-de-parejas` | Resolver los 17 desacuerdos | 11 en parte, 6 sin relación |

Los validadores coincidieron en el 91,5 % y el modelo con su decisión final en el
66,5 %, con 5 errores graves. Se equivoca hacia arriba en 61 parejas y hacia abajo
en 6. Los puntajes salen entre 7 y 10 puntos altos. De aquí salió `CONFIRMA`, una
segunda lectura que revisa cada pareja aceptada.

### Cuarta ronda: 200 parejas nuevas de toda la oferta, ya con la segunda lectura

| Agente | Encargo | Resultado |
|---|---|---|
| `validador-de-parejas`, instancia 1 | Juzgar a ciegas las 200, de la 1 a la 200 | 43 iguales, 95 en parte, 62 sin relación |
| `validador-de-parejas`, instancia 2 | Las mismas, de la 200 a la 1 | 51 iguales, 96 en parte, 53 sin relación |
| `arbitro-de-parejas` | Resolver los 19 desacuerdos | 2 iguales, 8 en parte, 9 sin relación |

Los validadores coincidieron en el 90,5 % y el modelo con su decisión final en el
73,5 %, con 1 error grave. Se equivoca hacia arriba en 35 parejas y hacia abajo en
18. Corregir esos errores movería los promedios menos de 2 puntos; el puntaje de
un curso puede variar entre 6 y 8. Todavía da por igual lo que solo corresponde en
parte (24 de 60). Después de medir se repartió el concepto que mezclaba PLC, CNC y
lenguajes de software y se volvieron a juzgar las parejas afectadas.

## Matriz de Academia Atenea y temas que surgen de los avisos (15 de diciembre de 2026)

| Agente | Encargo | Resultado |
|---|---|---|
| `clasificador-de-academia`, dos instancias | Clasificar curso por curso la matriz de Academia | 344 cursos, 125 de la selección TIC |
| `axial-de-temas`, dos instancias | Agrupar a ciegas las habilidades con potencial | 84 y 72 campos; las dos separan seguridad de la información, inglés e IA |
| `revisor-de-categorias` | Volver a comparar cada categoría con todo lo que reunió | 41 entradas separadas, 32 campos nuevos |
| `recodificador` | Repartir los códigos de conceptos mezclados | 686 de 778 códigos en 19 conceptos |
| `integrador-de-temas` | Unir las dos lecturas | 66 temas |

El tema de cada curso lo asigna Claude Haiku 5.5 (`reia etiquetar`) con los temas
que surgieron de los avisos. Con la matriz, el conjunto queda en 1.603 cursos:
656 enseñan IA y 365 son de Academia Atenea. Los conteos de las secciones
anteriores son los de su momento.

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
