# Segunda pasada: recorrido de catálogos

La primera pasada (`../busquedas/`) siguió la guía al pie de la letra: pocas
búsquedas por área, cada recurso abierto y verificado, y las plataformas
contadas como un solo recurso. Dio 68 recursos.

Esta segunda pasada cambia dos cosas, a pedido del equipo, para acercarse a un
inventario de cursos:

1. Cuenta curso por curso, no plataforma por plataforma.
2. Recorre el catálogo completo de cada proveedor. Un curso puede entrar con la
   información de la ficha del catálogo, sin abrir su aula.

Todo lo demás de la guía se mantiene: español, fuente institucional
verificable, gratuito (puede pedir registro), vigente, didáctico, sin redes
sociales, blogs personales, artículos de investigación ni recursos de pago.

## Qué cursos entran

Cursos que sirvan a jóvenes y adultos de 15 a 45 años para integrar la IA en
su oficio. En orden de prioridad:

1. IA de uso general aplicada al trabajo: asistentes de IA para hojas de
   cálculo y reportes, redacción y documentos, contabilidad y nómina, ventas y
   mercadeo, atención al cliente, docencia, pequeñas empresas.
2. Alfabetización en IA y redacción de instrucciones para no técnicos.
3. Datos: hojas de cálculo, análisis y visualización de datos, bases de datos.
4. Aprendizaje automático y modelos de lenguaje.
5. Programación y automatización (Python, flujos sin código, asistentes para
   programar).
6. Ciberseguridad, privacidad y protección de datos, ética de la IA.

No entran: cursos en otro idioma sin versión en español, cursos de pago,
cursos de más de 2020 hacia atrás sin actualización, ni cursos de temas ajenos
(ofimática sin datos ni IA solo entra si es hoja de cálculo).

## Un archivo JSON por catálogo

```json
{"catalogo": "nombre del proveedor o grupo",
 "como_se_recorrio": "API, listado paginado, buscador del sitio, etc.",
 "cursos_en_el_catalogo": 0,
 "busquedas": ["consultas o direcciones recorridas"],
 "minutos": 0,
 "cursos": [{
   "URL": "dirección del curso, no de la portada",
   "Título": "", "Institución": "", "País": "",
   "Tipo_Recurso": "curso en línea, ruta, módulo, video, libro web, simulador",
   "Temas_Específicos": "", "Idioma": "español | traducción del inglés | traducción automática",
   "Fecha_Publicación": "año o fecha de última actualización, o N/D",
   "Calidad": "A, B o C", "Fecha_Búsqueda": "2026-12-15",
   "Observaciones": "por qué se incluye y qué requisitos tiene",
   "plataforma": "", "area_guia": "una de las seis prioridades de arriba, en pocas palabras",
   "descripcion": "qué enseña, en dos o tres frases propias (no copiar más de 25 palabras seguidas)",
   "contenidos": ["módulos o temas del temario"],
   "resultados_aprendizaje": ["qué sabrá hacer quien lo termine"],
   "herramientas": ["Excel", "Python", "Copilot"],
   "publico": "a quién va dirigido", "requisitos": "conocimientos previos o ninguno",
   "nivel": "inicial | intermedio | avanzado", "horas": null,
   "modalidad": "a ritmo propio | con tutor | sincrónico",
   "acceso": "libre | registro gratuito | oyente | convocatoria",
   "certificado": "gratuito | de pago | no | sin dato",
   "pago_para_practicar": false, "licencia": "Creative Commons u otra, o sin dato",
   "tema_demanda": ["temas de demanda, ver abajo"],
   "competencia_unesco": "Planificación y diseño digital | Gobernanza y uso de los datos | Gestión y ejecución digital",
   "usa_ia": true,
   "verificacion": "abierto | catalogo"}],
 "descartados": [{"Título": "", "URL": "", "motivo": ""}],
 "no_se_pudo_recorrer": ["sitios o secciones que no abrieron"],
 "notas": "lo que el equipo debe saber de este catálogo"}
```

`verificacion` es `abierto` si se abrió la página propia del curso y
`catalogo` si los datos vienen solo del listado o de la API. `usa_ia` es
verdadero solo si el curso enseña a usar o construir IA. Los campos que la
fuente no dé quedan en `null`, lista vacía o «sin dato»: no se inventan.

Temas de demanda (salen de las vacantes): hojas de cálculo, datos y reportes;
redactar, resumir y manejar documentos; contabilidad, nómina y gestión de
personal; vender, mercadear y crear contenido; atender y responder a clientes;
programar, automatizar y dar soporte técnico; enseñar y formar; normas,
calidad y cumplimiento; logística, compras e inventarios; general:
alfabetización en IA; ninguno.

Calidad: A si es de fuente sólida, vigente, práctico y sin costo para
practicar; B si le falta alguna de esas; C si es aceptable con reservas.
