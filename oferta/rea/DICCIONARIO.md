# Cursos gratuitos en español para integrar la IA en el trabajo

Inventario de cursos y recursos educativos gratuitos en español, reunido para orientar la oferta de Academia Atenea frente a lo que piden las vacantes de Bogotá y Cundinamarca.

Registros: 819. Enseñan IA: 455. Habilidades de base sin IA: 364. Fecha de corte: 2026-12-15.

Unidad de observación: Un curso o recurso, identificado por la dirección de su página propia.

Método: Dos pasadas hechas por agentes de IA con la guía de búsqueda de Academia Atenea. La primera abre cada recurso. La segunda recorre catálogos completos, curso por curso. Después se vuelve a pedir cada dirección para comprobar que responde (campos validacion).

## Archivos

| Archivo | Contenido |
|---|---|
| `cursos.csv` | Todos los registros, con todos los campos. UTF-8 con marca de orden, separado por comas; las listas van separadas por punto y coma. |
| `cursos.json` | Lo mismo, con las listas como listas. |
| `rea_inteligencia_artificial.csv` | Solo los que enseñan IA, con las once columnas de la guía. |
| `rea_habilidades_de_base.csv` | Solo los que no enseñan IA, con las once columnas de la guía. |
| `cursos_metadatos.json` | Esta ficha y el diccionario de campos. |
| `DICCIONARIO.md` | El diccionario, para leer. |

## De dónde sale cada campo

| Fuente | Qué quiere decir |
|---|---|
| guía | Columna que pide la guía de búsqueda de Academia Atenea. |
| fuente | Dato que publica el proveedor del curso. |
| catálogo | Dato del listado del proveedor. |
| clasificación | Lectura de quien revisó el curso. No ha tenido revisión del equipo pedagógico. |
| redactado | Texto escrito por quien revisó, no copiado de la fuente. |
| calculado | Se deriva de otros campos con una regla fija. |
| proceso | Cómo y cuándo llegó el registro. |
| validación | Comprobación automática de la dirección. |

## Campos

| Campo | Tipo | Fuente | Descripción | Valores | Con dato |
|---|---|---|---|---|---|
| `id` | texto | calculado | Identificador estable del curso: huella de su dirección y su título. No cambia entre corridas. | texto libre | 100.0 % |
| `url` | texto | guía | Dirección de la página propia del curso, no de la portada del proveedor. Unos pocos cursos comparten dirección porque el proveedor los publica en una sola página. | texto libre | 100.0 % |
| `titulo` | texto | guía | Título del curso tal como lo publica la fuente. | texto libre | 100.0 % |
| `institucion` | texto | guía | Entidad que ofrece o firma el curso. | texto libre | 100.0 % |
| `pais` | texto | guía | País de la institución. | texto libre | 96.6 % |
| `region` | categoría | calculado | Agrupación del país. | Colombia (137); Resto de América Latina (176); España (133); Internacional (373) | 100.0 % |
| `plataforma` | texto | catálogo | Sitio donde se toma el curso, cuando es distinto de la institución. | texto libre | 91.6 % |
| `tipo_recurso` | categoría | calculado | Tipo de recurso, normalizado a partir del texto de la guía. | Simulador (3); Video (15); Ruta o módulo interactivo (142); Curso en línea (498); Tutorial o ejercicios con código (5); Libro web (33); Guía o material descargable (8); Otro (115) | 100.0 % |
| `idioma` | categoría | calculado | Cómo está en español. El texto original de la fuente va en idioma_detalle. | original en español (496); traducción (224); traducción automática (99); sin dato (0) | 100.0 % |
| `idioma_detalle` | texto | guía | Idioma tal como lo anotó quien revisó el curso. | texto libre | 100.0 % |
| `fecha_publicacion` | texto | guía | Fecha de publicación o de última actualización que declara la fuente. N/D si no la publica. | texto libre | 66.9 % |
| `ensena_ia` | sí o no | clasificación | Sí cuando el curso enseña a usar o a construir IA. No cuando es una habilidad de base (hojas de cálculo, contabilidad, ventas, programación) sin IA. | sí (455); no (364) | 100.0 % |
| `area_tematica` | categoría | calculado | Área del curso, normalizada. El texto original va en area_detalle. | Habilidades de base sin IA (18); Alfabetización en IA (90); IA aplicada al trabajo (200); Ciberseguridad, privacidad y ética (125); Aprendizaje automático (73); Programación y automatización (112); Datos (199); sin clasificar (2) | 100.0 % |
| `area_detalle` | texto | clasificación | Área tal como la anotó quien revisó el curso. | texto libre | 100.0 % |
| `temas_demanda` | lista | clasificación | Temas de la demanda (vacantes) a los que responde. Separados por punto y coma. | texto libre | 100.0 % |
| `competencia_unesco` | categoría | clasificación | Competencia del marco de Unesco que más trabaja. | Planificación y diseño digital (150); Gobernanza y uso de los datos (279); Gestión y ejecución digital (390); sin dato (0) | 100.0 % |
| `nivel` | categoría | clasificación | Nivel de entrada. | inicial (621); intermedio (159); avanzado (25); sin dato (14) | 98.3 % |
| `horas` | número | fuente | Horas que declara la fuente. Vacío si no las publica. | texto libre | 72.2 % |
| `modalidad` | categoría | fuente | Cómo se cursa. | a ritmo propio (698); con tutor (42); sincrónico (11); sin dato (68) | 91.7 % |
| `acceso` | categoría | fuente | Qué hay que hacer para entrar. Convocatoria quiere decir que solo abre por temporadas. | libre (223); registro gratuito (289); oyente (162); convocatoria (77); sin dato (68) | 91.7 % |
| `gratuidad` | categoría | calculado | confirmada cuando la fuente deja entrar sin pagar (libre, registro gratuito o convocatoria pública). sin confirmar cuando depende de una opción de oyente que la ficha no garantiza, o cuando no hay dato de acceso. | confirmada (657); sin confirmar (162) | 100.0 % |
| `certificado` | categoría | fuente | Si entrega certificado y si cuesta. | gratuito (263); de pago (200); no (262); sin dato (94) | 88.5 % |
| `pago_para_practicar` | sí o no | clasificación | Sí cuando leer es gratis pero practicar exige una herramienta o licencia de pago. | sí (86); no (733) | 100.0 % |
| `licencia` | texto | fuente | Licencia de uso que declara la fuente. La mayoría son gratuitos pero no abiertos. | texto libre | 7.2 % |
| `publico` | texto | fuente | A quién se dirige. | texto libre | 86.3 % |
| `requisitos` | texto | fuente | Conocimientos o condiciones previas, incluido el país de residencia si lo exige. | texto libre | 75.0 % |
| `herramientas` | lista | fuente | Herramientas que se usan en el curso. | texto libre | 59.3 % |
| `descripcion` | texto | redactado | De qué trata, con palabras propias de quien revisó. | texto libre | 91.7 % |
| `contenidos` | lista | fuente | Temario: módulos o unidades. | texto libre | 79.4 % |
| `resultados_aprendizaje` | lista | fuente | Lo que la persona sabrá hacer al terminar. | texto libre | 64.3 % |
| `calidad` | categoría | guía | Calificación de la guía de Academia Atenea. | A (199); B (484); C (136) | 100.0 % |
| `observaciones` | texto | guía | Justificación de la calidad y advertencias. | texto libre | 100.0 % |
| `pasada` | categoría | proceso | 1: búsqueda con la guía, recurso por recurso. 2: recorrido de catálogos. | 1 (68); 2 (751) | 100.0 % |
| `origen` | texto | proceso | Área de la búsqueda o catálogo del que salió el registro. | texto libre | 100.0 % |
| `archivo_origen` | texto | proceso | Archivo del repositorio donde está el registro original. | texto libre | 100.0 % |
| `verificacion` | categoría | proceso | abierto: quien lo registró abrió la página propia del curso. catalogo: los datos salen del listado del proveedor. | abierto (680); catalogo (139) | 100.0 % |
| `fecha_busqueda` | texto | guía | Día en que se registró. | texto libre | 100.0 % |
| `validacion_estado` | categoría | validación | Resultado de volver a pedir la dirección después de reunir los catálogos. | responde (763); redirige (54); bloquea robots (1); no responde (1); sin validar (0) | 100.0 % |
| `validacion_titulo` | categoría | validación | Si el título de la página que respondió comparte palabras con el título del curso. genérico o distinto es frecuente en sitios que se arman con JavaScript y no prueba que el curso falte; pide revisión con navegador. | coincide (658); genérico o distinto (97); sin comparar (64) | 92.2 % |
| `validacion_titulo_pagina` | texto | validación | Título de la página que respondió. | texto libre | 98.8 % |
| `validacion_codigo` | número | validación | Código de respuesta del servidor. | texto libre | 99.9 % |
| `validacion_fecha` | texto | validación | Día de la validación. | texto libre | 100.0 % |
| `validacion_detalle` | texto | validación | Dirección final si redirige, o el error. | texto libre | 6.8 % |

## Límites

1. La clasificación (enseña IA, área, nivel, calidad) la hicieron modelos de lenguaje y falta la revisión del equipo pedagógico.
2. Gratuito no es lo mismo que abierto: pocos cursos declaran una licencia que permita reutilizarlos.
3. Los cursos por convocatoria pueden estar cerrados el día en que se consulte.
4. Que una dirección responda no prueba que el curso siga vigente ni que sea gratuito.
5. Que un curso exista no significa que Academia Atenea ya lo ofrezca.

Este archivo lo escribe `reia oferta`. No se edita a mano.
