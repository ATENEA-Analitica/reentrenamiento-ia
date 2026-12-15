# Método cualitativo: habilidades que emergen de las vacantes

El análisis de habilidades sigue la teoría fundamentada de Strauss y Corbin,
con el mismo esquema de fases que el proyecto de análisis de imágenes del
doctorado (microanálisis, codificación abierta, axial, selectiva e integración
teórica al final). La diferencia es el material: allá imágenes, acá el texto de
cada aviso de vacante.

## Principio

Los códigos salen de los avisos. Ningún agente recibe marcos de competencias,
listas de habilidades del futuro ni las temáticas del borrador, y tiene
prohibido leer `conf/`, `docs/` y `ref/`. Los informes (WEF, Unesco, borrador
de Talento Capital) entran solo en la última fase, como contraste.

## Fases

| Fase | Quién | Entrada | Salida |
|---|---|---|---|
| 0. Muestreo | `reia muestrear` | Vacantes depuradas | `cualitativo/lotes/lote_NNN.json` |
| 1. Microanálisis | Agente `codificador-abierto` | Un lote de 25 avisos | Tareas, medios, requisitos, oferta e interpelación de cada aviso |
| 2. Codificación abierta | El mismo agente | El mismo lote | Códigos de habilidad con cita literal, propiedades, exigencia y dimensión; códigos in vivo; memos |
| 3. Codificación axial | `reia axial` y agente `codificador-axial` | Todos los códigos abiertos | `cualitativo/axial/categorias.json`: categorías, paradigma, relaciones, memo axial |
| 4. Saturación y muestreo teórico | `reia cualitativo`, `reia muestrear --filtro` | Memo axial | Nuevos lotes dirigidos a lo que falta saturar |
| 5. Codificación selectiva y contraste | Agente integrador (por definir) | Categorías saturadas e informes | Categoría central, habilidades emergentes, contraste con los informes |

Las definiciones de los agentes están en `.claude/agents/`. Cada lote lo lee un
agente distinto, que no ve los demás lotes.

## Muestreo

La primera iteración busca máxima variación y no usa ninguna variable
sustantiva: quita los textos repetidos (cerca de un tercio de los avisos copia
el texto de otro), descarta descripciones de menos de 150 caracteres y reparte
por igual entre cinco grupos de nivel de estudios, para que los avisos masivos
de nivel medio no dominen. Por eso los porcentajes de la muestra no son
porcentajes del mercado.

Las iteraciones siguientes son muestreo teórico: el memo axial dice qué
categorías están frágiles y dónde habría que buscar, y eso se traduce en un
filtro, por ejemplo:

```bash
reia muestrear --lotes 4 --filtro "nivel_estudios == 'Primaria'"
```

## Saturación

Por cada lote, en orden, se cuenta cuántas categorías axiales aparecen por
primera vez. Se considera que hay saturación cuando varios lotes seguidos no
aportan categorías nuevas ni cambian las propiedades de las existentes. La
curva está en el tablero.

## Comparación de vuelta (corrección del 15 de diciembre de 2026)

La primera versión tenía dos fallas. Los temas de formación se escogían de una
lista cerrada de doce, escrita a mano, lo que contradice el principio de este
método. Y las categorías de los primeros 200 avisos absorbieron campos que solo
se distinguen al leerlos todos: la seguridad de la información quedó dentro del
uso de programas informáticos.

| Paso | Quién | Qué hace | Salida |
|---|---|---|---|
| Revisar categorías | Agente `revisor-de-categorias` | Lee todo lo que reunió cada categoría y separa lo que tiene saber, público y consecuencias propias | `cualitativo/masivo/revision/categorias.json` |
| Recodificar | Agente `recodificador` | Reparte los códigos de los conceptos que mezclaban seguridad de la información con otras cosas | `cualitativo/masivo/revision/recodificacion_seguridad.json` |
| Repartir «programar» | Lectura código por código | Separa PLC, CNC, lenguajes de software y macros de Excel, que el agrupamiento había juntado | `cualitativo/masivo/revision/recodificacion_programacion.json` |
| Agrupar en temas | Dos agentes `axial-de-temas`, por separado | Agrupan las habilidades con potencial sin conocer ninguna lista | `cualitativo/masivo/revision/` |
| Integrar | Agente `integrador-de-temas` | Compara las dos lecturas y arma un solo conjunto de temas | `cualitativo/masivo/temas.json` |
| Aplicar | `reia revisar` | Aplica las decisiones y se detiene si una habilidad con potencial queda sin tema | Conceptos, categorías y potencial |

Las dos lecturas de temas coincidieron (información mutua normalizada 0,92;
índice de Rand ajustado 0,71). Salieron 66 temas y 80 categorías (30 de la
lectura inicial y 50 nuevas). El porcentaje de vacantes con apoyo alto de la IA
casi no cambió: pasó de 30,6 % a 30,4 %, al separar PLC de los lenguajes de software.

Reglas que quedan: ningún paso recibe una lista cerrada, toda categoría se
vuelve a comparar con el corpus completo y un tema pequeño no se descarta por
tener pocos avisos.

## Qué significa «habilidad emergente»

Dos sentidos que conviene no mezclar. Emergente por método: toda categoría que
sale del dato y no de un marco previo. Emergente por novedad: habilidades
incipientes, con pocos casos pero con rasgos que no comparten las demás; el
agente axial las señala en su memo. Como los datos cubren ocho semanas, lo
incipiente se identifica por contraste entre avisos, no por crecimiento en el
tiempo.

## Límites

| Límite | Efecto |
|---|---|
| La descripción llega cortada a unos 1.000 caracteres | Algunas ausencias son del corte y no del aviso |
| La ventana es de ocho semanas | No se puede observar la aparición de habilidades en el tiempo |
| La codificación la hacen agentes de lenguaje | Hace falta revisión humana de una muestra de códigos antes de usar los resultados |
| La primera iteración son 200 avisos de más de 60 mil textos distintos | Es una base, no un resultado saturado |

## Para escalar

Cuando el libro de categorías esté saturado, cada categoría se puede convertir
en reglas o en un clasificador y aplicarse a las 90 mil vacantes, y a descargas
futuras, para medir cuánto pesa cada una. Ese paso es deductivo y va después.
