# Búsqueda de recursos educativos abiertos (REA)

Resumen operativo de la «Guía de búsqueda y evaluación de recursos educativos
abiertos» de Academia Atenea (2026). El documento original es un insumo de
trabajo y queda en `ref/`, que no se versiona; aquí está lo necesario para
repetir la búsqueda.

## Para qué

Identificar y evaluar recursos abiertos de inteligencia artificial para
jóvenes y adultos de 15 a 45 años, de modo que puedan integrar la IA en los
procesos de distintos oficios.

Las competencias que Academia Atenea quiere promover vienen del marco de
Unesco y la Comisión de la Banda Ancha (2022):

1. Planificación y diseño digital.
2. Gobernanza y uso de los datos.
3. Gestión y ejecución digital.

## Áreas temáticas

| Área | De la guía |
|---|---|
| Ciencia y análisis de datos | sí |
| Machine learning y modelado | sí |
| Programación y sistemas | sí |
| Ciberseguridad y privacidad | sí |
| IA de uso general aplicada al trabajo de oficina y a los oficios | no: ampliación en prueba |

La quinta área no está en la guía. Se añadió porque las vacantes muestran que
la demanda está en tareas de oficina que la IA ya ayuda a hacer. Es una
propuesta para discutir con el equipo, no una decisión.

## Criterios obligatorios

1. Contenido en español.
2. Fuente institucional verificable: universidad acreditada, plataforma
   educativa reconocida o entidad pública.
3. Publicado o actualizado en los últimos cinco años. La guía dice «2020 a
   2025» y está fechada en 2026; aquí se aceptó 2020 a 2026. Por validar.
4. Acceso libre o abierto; puede pedir registro gratuito.
5. Se prefiere contenido interactivo, audiovisual, con simuladores, ejercicios
   resueltos y material descargable. Se valora la licencia Creative Commons.

## Exclusiones

Redes sociales; wikis sin respaldo institucional; blogs personales; sitios sin
organización identificable; artículos de investigación; libros completos en
PDF que no hagan parte de un curso abierto institucional; todo lo que exija
pago o suscripción.

## Protocolo

1. Mínimo de ocho a diez búsquedas por solicitud, variando los términos.
2. Primero por área temática, luego por institución.
3. Verificar siempre la fecha.
4. Abrir y leer completo cada recurso prometedor.
5. Ir a la fuente original, no a agregadores.
6. Priorizar Colombia y América Latina a igual calidad; España es válida.
7. Comprobar que el contenido sea didáctico y no solo teórico.
8. Tasa de validación esperada: 40 a 70 % de incluidos sobre revisados.

## Entregables

`reia oferta` los escribe en `oferta/rea/`:

| Archivo | Qué es |
|---|---|
| `rea_inteligencia_artificial.csv` | El CSV de la guía, con sus once columnas en orden: URL, Título, Institución, País, Tipo_Recurso, Temas_Específicos, Idioma, Fecha_Publicación, Calidad, Fecha_Búsqueda, Observaciones |
| `documento_ejecutivo.txt` | Resumen ejecutivo, hallazgos por categoría, análisis de calidad, observaciones y metodología |
| `rea_clasificacion.csv` | Añadido de este proyecto: área, nivel, horas, tema de demanda, competencia y si enseña a usar IA |
| `busquedas/*.json` | Lo que dejó cada buscador: términos, incluidos y excluidos con su motivo |

El cruce con la demanda queda en `informes/datos/oferta.json` y se ve en el
tablero y en el informe.

## Cómo se repite

Un agente `buscador-rea` por área (definido en `.claude/agents/`), luego
`reia oferta` y `reia verificar`.

## Límites

La búsqueda y la clasificación las hicieron agentes de IA. Cada recurso se
abrió para comprobarlo, pero falta la revisión del equipo pedagógico. Que
exista un recurso abierto no significa que Academia Atenea ya lo ofrezca: el
catálogo propio sigue siendo la pieza que falta para medir la brecha.
